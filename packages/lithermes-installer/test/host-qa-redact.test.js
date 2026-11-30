const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");

// In a container HOME can be "/": there is no home path to hide then, and the home asserts are skipped.
const hasRealHome = os.homedir().length > 1;
const redactModule = () => import("../qa/lib/redact.mjs");
const main = () => import("../qa/host-qa.mjs");

// Every sensitive value is built at run time, so no token-shaped literal, account id or e-mail sits in this file.
const sample = () => {
  const home = hasRealHome ? os.homedir() : "";
  const sessionHash = crypto.randomBytes(32).toString("hex");
  return {
    home,
    token: ["sk", "-", "Q".repeat(24)].join(""),
    github: ["gh", "p_", "R".repeat(30)].join(""),
    bearer: `Bearer ${"t".repeat(30)}`,
    email: ["person", "@", "example", ".invalid"].join(""),
    uuid: crypto.randomUUID(),
    sessionHash,
    sessionId: `local-${sessionHash}`,
    short: crypto.randomBytes(4).toString("hex"),
  };
};

test("redact replaces home paths, tokens, e-mail addresses, UUIDs and session ids", async () => {
  const { redact } = await redactModule();
  const s = sample();
  const text = [
    `path ${s.home}/.hermes/plugins/lithermes and /Users/${["some", "one"].join("")}/work`,
    `key ${s.token} and ${s.github} and Authorization: ${s.bearer}`,
    `contact ${s.email}, team ${s.uuid}`,
    `session ${s.sessionId} and Session: ${s.short}`,
    `api_key = ${"z".repeat(20)}`,
  ].join("\n");
  const out = redact(text);
  for (const secret of [s.home, s.token, s.github, s.bearer, s.email, s.uuid, s.sessionHash, s.short, "z".repeat(20), "someone"].filter(Boolean)) {
    assert.ok(!out.includes(secret), `${secret.slice(0, 6)}... is still there`);
  }
  if (hasRealHome) assert.match(out, /~\/\.hermes\/plugins\/lithermes/);
  assert.match(out, /<redacted-token>/);
  assert.match(out, /<email>/);
  assert.match(out, /<uuid>/);
  assert.match(out, /Session: <id>/);
  assert.match(out, /api_key = <redacted>/);
  assert.equal(redact("plain text, 42 tokens, a path /tmp/x"), "plain text, 42 tokens, a path /tmp/x", "ordinary text is left alone");
});

test("redacting a 2 MiB run of letters finishes quickly (no quadratic pattern)", async () => {
  const { redact } = await redactModule();
  const started = Date.now();
  redact("x".repeat(2 * 1024 * 1024));
  assert.ok(Date.now() - started < 5000, `took ${Date.now() - started} ms`);
});

test("a session id gets one stable pseudonym, so a saved proof still matches its own events", async () => {
  const { redact } = await redactModule();
  const s = sample();
  const first = redact(`sessionIds: ["${s.sessionId}"]`);
  const second = redact(`{"session_id": "${s.sessionId}"}`);
  const pseudo = /session-[0-9a-f]{8}/.exec(first)[0];
  assert.ok(second.includes(pseudo));
  assert.notEqual(redact(`x ${crypto.randomBytes(32).toString("hex")}`), redact(`x ${s.sessionHash}`));
});

test("saved transcripts, proofs and copied plugin state are redacted, names included", async () => {
  const { saveScenario } = await main();
  const s = sample();
  const out = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-redact-out-"));
  const workspace = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-redact-ws-"));
  try {
    const state = path.join(workspace, ".hermes", "lithermes", "litgoal", "sessions", s.sessionId);
    fs.mkdirSync(state, { recursive: true });
    fs.writeFileSync(path.join(state, "goals.json"), JSON.stringify({ owner: s.email, path: `${s.home}/proj` }));
    const transcript = `\u001b[38;5;111mLitHermes\u001b[0m\n${s.home}/.hermes\nkey ${s.token}\nteam ${s.uuid}\nSession: ${s.short}\n`;
    const proof = { sessionIds: [s.sessionId], events: [{ event: "litwork_trigger", session_id: s.sessionId }], note: s.email, pane: "dropped" };
    saveScenario(out, "bare-lit", transcript, proof, workspace);
    const folder = path.join(out, "bare-lit");
    const saved = [];
    const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).forEach((entry) => {
      const full = path.join(dir, entry.name);
      saved.push(full);
      if (entry.isDirectory()) walk(full);
      else saved.push(fs.readFileSync(full, "utf8"));
    });
    walk(folder);
    const everything = saved.join("\n");
    for (const secret of [s.home, s.token, s.uuid, s.email, s.sessionHash, s.short].filter(Boolean)) assert.ok(!everything.includes(secret), `${secret.slice(0, 6)}... was saved`);
    assert.match(fs.readFileSync(path.join(folder, "transcript.txt"), "utf8"), /LitHermes/);
    assert.match(fs.readFileSync(path.join(folder, "transcript.ansi"), "utf8"), /\u001b\[38;5;111m/);
    const proofText = JSON.parse(fs.readFileSync(path.join(folder, "proof.json"), "utf8"));
    assert.equal(proofText.sessionIds[0], proofText.events[0].session_id, "the pseudonym is the same in both places");
    assert.equal("pane" in proofText, false);
  } finally {
    fs.rmSync(out, { recursive: true, force: true });
    fs.rmSync(workspace, { recursive: true, force: true });
  }
});

const scratch = (label) => fs.mkdtempSync(path.join(os.tmpdir(), `lithermes-redact-${label}-`));
const everyFile = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
  const full = path.join(dir, entry.name);
  if (entry.isDirectory()) return everyFile(full);
  return entry.isFile() ? [full] : [];
});

test("a file over 2 MiB or with a NUL byte is never kept raw: it becomes a size-and-hash note", async () => {
  const { redactTree, MAX_TEXT_BYTES } = await redactModule();
  const s = sample();
  const root = scratch("big");
  try {
    const big = `${s.token}\n`.padEnd(MAX_TEXT_BYTES + 10, "x");
    fs.writeFileSync(path.join(root, "big.log"), big);
    fs.writeFileSync(path.join(root, "bin.dat"), Buffer.concat([Buffer.from(s.token), Buffer.from([0]), Buffer.from("tail")]));
    fs.writeFileSync(path.join(root, "ok.txt"), `fine ${s.email}`);
    const { dropped } = redactTree(root);
    const expected = crypto.createHash("sha256").update(big).digest("hex");
    assert.deepEqual(dropped.map((item) => item.path).sort(), ["big.log", "bin.dat"]);
    assert.equal(dropped.find((item) => item.path === "big.log").sha256, expected);
    const text = everyFile(root).map((file) => fs.readFileSync(file, "latin1")).join("\n");
    assert.ok(!text.includes(s.token) && !text.includes(s.email), "no raw value survives anywhere in the tree");
    assert.match(fs.readFileSync(path.join(root, "big.log"), "utf8"), new RegExp(`^not kept: over 2 MiB; ${big.length} bytes; sha256 ${expected}\\n$`));
    assert.match(fs.readFileSync(path.join(root, "bin.dat"), "utf8"), /^not kept: binary \(NUL byte\); \d+ bytes; sha256 [0-9a-f]{64}\n$/);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test("a symbolic link in a copied tree is removed, never followed", async () => {
  const { redactTree } = await redactModule();
  const root = scratch("link");
  const outside = scratch("outside");
  try {
    fs.writeFileSync(path.join(outside, "real.txt"), "outside content");
    fs.symlinkSync(path.join(outside, "real.txt"), path.join(root, "pointer"));
    const { dropped } = redactTree(root);
    assert.deepEqual(dropped.map((item) => item.path), ["pointer"]);
    assert.equal(fs.readdirSync(root).length, 0);
    assert.equal(fs.readFileSync(path.join(outside, "real.txt"), "utf8"), "outside content", "the target was not touched");
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
    fs.rmSync(outside, { recursive: true, force: true });
  }
});

test("folder names that redact to the same placeholder get distinct names and nothing throws", async () => {
  const { redactTree } = await redactModule();
  const root = scratch("collide");
  try {
    const ids = [crypto.randomUUID(), crypto.randomUUID(), crypto.randomUUID()];
    for (const id of ids) {
      fs.mkdirSync(path.join(root, id));
      fs.writeFileSync(path.join(root, id, "note.txt"), `owner ${id}`);
    }
    fs.mkdirSync(path.join(root, "<uuid>"));
    assert.doesNotThrow(() => redactTree(root));
    const names = fs.readdirSync(root);
    assert.equal(new Set(names).size, 4, `four folders survive: ${names.join(", ")}`);
    assert.ok(names.every((name) => !ids.some((id) => name.includes(id))));
    for (const name of names.filter((item) => item !== "<uuid>")) assert.match(fs.readFileSync(path.join(root, name, "note.txt"), "utf8"), /owner <uuid>/);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test("saved plugin state: oversized files are noted, a throwing redaction removes the copy and says why, a missing source is silent", async () => {
  const { saveScenario, state } = await main();
  const s = sample();
  const out = scratch("save-out");
  const workspace = scratch("save-ws");
  try {
    fs.mkdirSync(path.join(workspace, ".hermes", "lithermes"), { recursive: true });
    fs.writeFileSync(path.join(workspace, ".hermes", "lithermes", "ledger.jsonl"), `${s.token}\n`.padEnd(2 * 1024 * 1024 + 5, "x"));
    fs.writeFileSync(path.join(workspace, ".hermes", "lithermes", "small.json"), JSON.stringify({ who: s.email }));
    saveScenario(out, "kept", "screen", { sessionIds: [] }, workspace);
    const kept = path.join(out, "kept");
    const note = fs.readFileSync(path.join(kept, "workspace-state.note.txt"), "utf8");
    assert.match(note, /Not kept in workspace-state:/);
    assert.match(note, /ledger\.jsonl: over 2 MiB; \d+ bytes; sha256 [0-9a-f]{64}/);
    assert.ok(everyFile(path.join(kept, "workspace-state")).every((file) => !fs.readFileSync(file, "latin1").includes(s.token)));

    const before = state.errors.length;
    saveScenario(out, "broken", "screen", { sessionIds: [] }, workspace, { redactTree: () => { throw Object.assign(new Error(`cannot read ${s.token}`), { code: "EACCES" }); } });
    const broken = path.join(out, "broken");
    assert.equal(fs.existsSync(path.join(broken, "workspace-state")), false, "a half-redacted copy is not left behind");
    const why = fs.readFileSync(path.join(broken, "workspace-state.note.txt"), "utf8");
    assert.match(why, /could not be redacted \(EACCES: cannot read /);
    assert.ok(!why.includes(s.token), "the note is redacted too");
    assert.equal(state.errors.length, before + 1);
    assert.match(state.errors.at(-1), /workspace-state of broken removed: EACCES/);

    const bare = scratch("save-bare");
    try {
      saveScenario(out, "none", "screen", { sessionIds: [] }, bare);
      assert.deepEqual(fs.readdirSync(path.join(out, "none")).sort(), ["proof.json", "transcript.ansi", "transcript.txt"], "no state and no failure note");
      assert.equal(state.errors.length, before + 1, "a missing source records no error");
    } finally {
      fs.rmSync(bare, { recursive: true, force: true });
    }
  } finally {
    fs.rmSync(out, { recursive: true, force: true });
    fs.rmSync(workspace, { recursive: true, force: true });
  }
});
