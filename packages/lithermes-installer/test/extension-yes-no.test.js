const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { PassThrough } = require("node:stream");
const { spawnSync } = require("node:child_process");
const { test } = require("node:test");
const { main, maybeOfferExtensions } = require("../src/cli");
const { RECEIPT, runExtensions } = require("../src/lib/extensions");
const { EXTENSION_IDS, STUB_IDS } = require("../src/lib/sessionNotices");

// Extensions install from one y/N answer: `extensions install|update|remove` ask at a terminal, and the end of a
// product install offers the pack once. Everything runs in a throwaway Hermes home with a stand-in shelf clone.
const bin = path.join(__dirname, "..", "bin", "lithermes.js");

function box(t, ids = EXTENSION_IDS) {
  const root = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-yesno-")));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const home = path.join(root, "hermes");
  const clone = path.join(root, "clone");
  fs.mkdirSync(home, { recursive: true });
  for (const id of ids) {
    const dir = path.join(clone, "variants", "lithermes", id);
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, "SKILL.md"), `---\nname: ${id}\ndescription: ${id} v1\n---\nbody\n`);
  }
  return { root, home, clone };
}

// Runs main() with a fake terminal. `answer` is typed after the prompt appears; null types nothing, so a run that
// asks anyway would hang and the test would time out. Returns what was printed and whether a prompt was written.
async function drive(argv, { answer = null, interactive = true, env = {}, runtime = {} } = {}) {
  const stdin = new PassThrough();
  const stdout = new PassThrough();
  let shown = "";
  stdout.on("data", (chunk) => {
    shown += chunk;
    if (answer !== null && /\[y\/N\] $/.test(shown)) stdin.write(`${answer}\n`);
  });
  const logs = [];
  const originals = [console.log, console.error];
  console.log = (message = "") => logs.push(String(message));
  console.error = (message = "") => logs.push(String(message));
  const priorExit = process.exitCode;
  process.exitCode = undefined;
  let error = null;
  try {
    await main(argv, { isInteractive: interactive, env, streams: { stdin, stdout }, ...runtime });
  } catch (caught) {
    error = caught;
  }
  const exitCode = process.exitCode ?? 0;
  process.exitCode = priorExit;
  [console.log, console.error] = originals;
  return { shown, text: `${logs.join("\n")}\n${shown}`, exitCode, error, asked: /\[y\/N\] $/.test(shown) };
}

const skill = (b, id) => path.join(b.home, "skills", id);
const ext = (b, verb, ...rest) => ["extensions", verb, ...rest, "--hermes-home", b.home];

test("B: install at a terminal shows the plan, asks Install now? [y/N], and a y runs it with no second command", async (t) => {
  const b = box(t);
  const run = await drive(ext(b, "install", "lit-pptx", "--from", b.clone), { answer: "y" });
  assert.equal(run.error, null);
  assert.ok(run.asked, run.text);
  assert.ok(run.text.includes("Install now? [y/N] "), run.text);
  assert.ok(run.text.includes(`lit-pptx: would copy ${path.join(b.clone, "variants", "lithermes", "lit-pptx")}`), "the plan comes before the question");
  assert.ok(!/dry run, nothing changes/.test(run.text), "the plan is not called a dry run when it is about to ask");
  assert.ok(fs.existsSync(path.join(skill(b, "lit-pptx"), RECEIPT)), "installed with a receipt");
  assert.ok(run.text.includes(`lit-pptx: copied: ${skill(b, "lit-pptx")}`), run.text);
  assert.equal(run.exitCode, 0);
});

test("B: a no, Enter or an unclear answer installs nothing and says so", async (t) => {
  for (const answer of ["n", "", "maybe", "nope"]) {
    const b = box(t);
    const run = await drive(ext(b, "install", "lit-pptx", "--from", b.clone), { answer });
    assert.ok(run.asked, `${JSON.stringify(answer)} was asked`);
    assert.ok(run.text.includes("Nothing was changed."), run.text);
    assert.equal(fs.existsSync(skill(b, "lit-pptx")), false, `answer ${JSON.stringify(answer)} installs nothing`);
    assert.equal(run.exitCode, 0);
  }
});

test("B: --yes, --dry-run, CI and a non-terminal never wait for input", async (t) => {
  const b = box(t);
  const yes = await drive(ext(b, "install", "lit-pptx", "--from", b.clone, "--yes"));
  assert.equal(yes.asked, false);
  assert.ok(fs.existsSync(path.join(skill(b, "lit-pptx"), RECEIPT)));

  const dry = await drive(ext(b, "install", "lit-docx", "--from", b.clone, "--dry-run"));
  assert.equal(dry.asked, false);
  assert.match(dry.text, /dry run, nothing changes\. Add --yes to do it\./);
  assert.equal(fs.existsSync(skill(b, "lit-docx")), false);

  const ci = await drive(ext(b, "install", "lit-docx", "--from", b.clone), { env: { CI: "true" } });
  assert.equal(ci.asked, false);
  assert.match(ci.text, /dry run, nothing changes\. Add --yes to do it\./);

  const pipe = await drive(ext(b, "install", "lit-docx", "--from", b.clone), { interactive: false });
  assert.equal(pipe.asked, false);
  assert.match(pipe.text, /dry run, nothing changes\. Add --yes to do it\./);
  assert.equal(fs.existsSync(skill(b, "lit-docx")), false);
});

test("B: a real piped run (no terminal) prints the plan and exits at once, and --json never waits", (t) => {
  const b = box(t);
  const env = { PATH: process.env.PATH, HOME: b.root, NO_COLOR: "1", LITHERMES_NO_UPDATE_CHECK: "1", LITHERMES_NO_AUTO_UPDATE: "1" };
  const piped = spawnSync(process.execPath, [bin, ...ext(b, "install", "lit-pptx", "--from", b.clone)], { encoding: "utf8", env, input: "y\n", timeout: 20000 });
  assert.equal(piped.status, 0, piped.stderr);
  assert.match(piped.stdout, /dry run, nothing changes\. Add --yes to do it\./);
  assert.doesNotMatch(piped.stdout, /\[y\/N\]/);
  assert.equal(fs.existsSync(skill(b, "lit-pptx")), false, "a y on a pipe is not an answer");
  const json = spawnSync(process.execPath, [bin, ...ext(b, "install", "lit-pptx", "--from", b.clone, "--json")], { encoding: "utf8", env, input: "y\n", timeout: 20000 });
  assert.notEqual(json.status, 0);
  assert.doesNotMatch(json.stdout + json.stderr, /\[y\/N\]/);
  const list = spawnSync(process.execPath, [bin, ...ext(b, "list", "--json")], { encoding: "utf8", env, input: "y\n", timeout: 20000 });
  assert.equal(list.status, 0, list.stderr);
  assert.doesNotMatch(list.stdout, /\[y\/N\]/);
});

test("B: update asks Update now? and remove asks Remove now?, each with the same y/N rules", async (t) => {
  const b = box(t);
  await drive(ext(b, "install", "lit-pptx", "--from", b.clone, "--yes"));
  fs.writeFileSync(path.join(b.clone, "variants", "lithermes", "lit-pptx", "SKILL.md"), "---\nname: lit-pptx\ndescription: lit-pptx v2\n---\nbody v2\n");
  const no = await drive(ext(b, "update", "lit-pptx", "--from", b.clone), { answer: "n" });
  assert.ok(no.text.includes("Update now? [y/N] "), no.text);
  assert.match(fs.readFileSync(path.join(skill(b, "lit-pptx"), "SKILL.md"), "utf8"), /v1/);
  const yes = await drive(ext(b, "update", "lit-pptx", "--from", b.clone), { answer: "y" });
  assert.equal(yes.exitCode, 0, yes.text);
  assert.match(fs.readFileSync(path.join(skill(b, "lit-pptx"), "SKILL.md"), "utf8"), /v2/);

  const keep = await drive(ext(b, "remove", "lit-pptx"), { answer: "" });
  assert.ok(keep.text.includes("Remove now? [y/N] "), keep.text);
  assert.ok(fs.existsSync(skill(b, "lit-pptx")));
  const gone = await drive(ext(b, "remove", "lit-pptx"), { answer: "yes" });
  assert.equal(fs.existsSync(skill(b, "lit-pptx")), false);
  assert.ok(gone.text.includes("moved aside"), gone.text);
  assert.ok(fs.readdirSync(path.join(b.home, "extension-backups")).length >= 1, "remove keeps the folder, nothing is deleted");
});

test("B: nothing to do means no question (a current extension, an unknown id)", async (t) => {
  const b = box(t);
  await drive(ext(b, "install", "lit-pptx", "--from", b.clone, "--yes"));
  const current = await drive(ext(b, "update", "lit-pptx", "--from", b.clone));
  assert.equal(current.asked, false, current.text);
  assert.match(current.text, /lit-pptx: current/);
  const absent = await drive(ext(b, "remove", "lit-docx"));
  assert.equal(absent.asked, false);
  assert.match(absent.text, /lit-docx: not installed/);
});

test("B: a failed install shows the real error, writes nothing and is never reported installed", async (t) => {
  // The plan itself fails when the source holds no such extension: no question is asked.
  const missing = box(t, ["lit-docx"]);
  const early = await drive(ext(missing, "install", "lit-pptx", "--from", missing.clone), { answer: "y" });
  assert.equal(early.asked, false);
  assert.match(early.error.message, /lit-pptx\b.*missing or holds no SKILL\.md/);
  assert.equal(fs.existsSync(skill(missing, "lit-pptx")), false);

  // A failure after the yes (here: no git to fetch the shelf) keeps its real message and installs nothing.
  const b = box(t);
  const run = await drive(ext(b, "install", "lit-pptx"), { answer: "y", env: { PATH: "", XDG_CACHE_HOME: path.join(b.root, "cache") } });
  assert.ok(run.asked, run.text);
  assert.ok(run.error, "the real error reaches the caller");
  assert.match(run.error.message, /could not fetch the extension shelf \(git is not installed or not on PATH\)\. Nothing was installed\./);
  assert.doesNotMatch(run.text, /copied:/);
  assert.equal(fs.existsSync(skill(b, "lit-pptx")), false);
  assert.deepEqual(fs.readdirSync(path.join(b.root, "cache", "lithermes")), [], "no half-made clone is left");
});

test("B: a same-name skill of the user's stops the plan before any question and is never touched", async (t) => {
  const b = box(t);
  const own = path.join(b.home, "skills", "lit-pptx");
  fs.mkdirSync(own, { recursive: true });
  fs.writeFileSync(path.join(own, "SKILL.md"), "---\nname: lit-pptx\n---\nmine\n");
  const run = await drive(ext(b, "install", "lit-pptx", "--from", b.clone), { answer: "y" });
  assert.ok(run.asked, "an old folder of that name moves aside, so the plan says so and asks");
  assert.ok(run.text.includes("moves aside") || run.text.includes("move "), run.text);
  assert.ok(run.text.includes("extension-backups"), run.text);
  const [backup] = fs.readdirSync(path.join(b.home, "extension-backups"));
  assert.equal(fs.readFileSync(path.join(b.home, "extension-backups", backup, "lit-pptx", "SKILL.md"), "utf8"), "---\nname: lit-pptx\n---\nmine\n", "the user's copy survives intact");
  const declined = box(t);
  const kept = path.join(declined.home, "skills", "lit-pptx");
  fs.mkdirSync(kept, { recursive: true });
  fs.writeFileSync(path.join(kept, "SKILL.md"), "mine\n");
  await drive(ext(declined, "install", "lit-pptx", "--from", declined.clone), { answer: "n" });
  assert.equal(fs.readFileSync(path.join(kept, "SKILL.md"), "utf8"), "mine\n");
  assert.equal(fs.existsSync(path.join(declined.home, "extension-backups", "lit-pptx")), false);
});

// ---- C: the offer at the end of a product install or update ----

async function offer(b, answer, { prompt = true, interactive = true, env = {}, flags = {} } = {}) {
  const stdin = new PassThrough();
  const stdout = new PassThrough();
  let shown = "";
  stdout.on("data", (chunk) => {
    shown += chunk;
    if (answer !== null && /\[y\/N\] $/.test(shown)) stdin.write(`${answer}\n`);
  });
  const logs = [];
  const originals = [console.log, console.error];
  console.log = (message = "") => logs.push(String(message));
  console.error = (message = "") => logs.push(String(message));
  let result;
  try {
    result = await maybeOfferExtensions(
      { "hermes-home": b.home, from: b.clone, ...flags },
      { isInteractive: interactive, env, streams: { stdin, stdout } },
      { prompt },
    );
  } finally {
    [console.log, console.error] = originals;
  }
  return { result, shown, logs: logs.join("\n"), asked: /\[y\/N\] $/.test(shown) };
}

const declinedFile = (b) => path.join(b.home, "lithermes", "extension-offer.json");

test("C: one y/N at the end of install; a y installs the pack with no second command", async (t) => {
  const b = box(t);
  const run = await offer(b, "y");
  assert.ok(run.asked, run.shown);
  assert.match(run.shown, /LitFamily extensions \(optional\): install 17 skills that make files \(decks, documents, sheets, figures, design, video covers, 3D scenes\)/);
  assert.ok(run.shown.includes("https://github.com/wjgoarxiv/wjgoarxiv-skills"), "says where it comes from");
  assert.ok(run.shown.includes(path.join(b.home, "skills")), "says where it goes");
  assert.equal(run.result, "installed");
  for (const id of EXTENSION_IDS) assert.ok(fs.existsSync(path.join(skill(b, id), RECEIPT)), id);
  assert.equal(fs.existsSync(declinedFile(b)), false);
});

test("C: `update --yes` never waits for the pack question; a plain update at a terminal asks it", async (t) => {
  for (const latest of ["999.0.0", "0.0.1"]) {
    const b = box(t);
    const runtime = { fetchLatestVersion: async () => latest, spawnSync: () => ({ status: 0 }) };
    const update = (...extra) => drive(["update", "--hermes-home", b.home, ...extra], { answer: "n", runtime });
    const yes = await update("--yes");
    assert.doesNotMatch(yes.text, /\[y\/N\]/, `${latest}: ${yes.text}`);
    assert.equal(fs.existsSync(declinedFile(b)), false, "an unasked question is not a no");
  }
  const b = box(t);
  const asked = await drive(["update", "--hermes-home", b.home], { answer: "n", runtime: { fetchLatestVersion: async () => "999.0.0", spawnSync: () => ({ status: 0 }) } });
  assert.match(asked.text, /\[y\/N\]/);
});

test("C: a no or Enter installs nothing, leaves one line on how to add it later, and is remembered", async (t) => {
  for (const answer of ["n", "", "later"]) {
    const b = box(t);
    const run = await offer(b, answer);
    assert.equal(run.result, "declined");
    assert.equal(fs.existsSync(skill(b, "lit-pptx")), false);
    assert.match(run.logs, /extensions install --all`/, "one line on how to add it later");
    assert.doesNotMatch(run.logs, /--yes/, "that line is not the typed-in install command");
    assert.equal(JSON.parse(fs.readFileSync(declinedFile(b), "utf8")).declined, true);
    const again = await offer(b, null);
    assert.equal(again.asked, false, "the next update does not ask");
    assert.equal(again.result, null);
  }
});

// A person who installed the ten earlier and never said no is offered only the seven that are missing.
function holdTen(b) {
  const done = runExtensions("install", STUB_IDS, { "hermes-home": b.home, from: b.clone, yes: true }, { env: {} });
  assert.equal(done.ok, true, done.message);
}
const THREE_D = EXTENSION_IDS.filter((id) => !STUB_IDS.includes(id));

test("C: with the ten installed and no earlier no, the offer is the seven 3D skills only, and a y leaves the ten as they were", async (t) => {
  const b = box(t);
  holdTen(b);
  const before = STUB_IDS.map((id) => fs.readFileSync(path.join(skill(b, id), RECEIPT), "utf8"));
  assert.equal(THREE_D.length, 7);
  const run = await offer(b, "y");
  assert.ok(run.asked, run.shown);
  assert.match(run.shown, /install 7 skills that make files \(3D scenes\) from https:\/\/github\.com\/wjgoarxiv\/wjgoarxiv-skills/);
  assert.doesNotMatch(run.shown, /decks|documents/, "the ten are not offered again");
  assert.equal(run.result, "installed");
  for (const id of THREE_D) assert.ok(fs.existsSync(path.join(skill(b, id), RECEIPT)), id);
  assert.deepEqual(STUB_IDS.map((id) => fs.readFileSync(path.join(skill(b, id), RECEIPT), "utf8")), before, "the ten keep their receipts");
  assert.deepEqual(fs.readdirSync(path.join(b.home, "extension-backups")).filter((name) => !name.startsWith(".")), [], "nothing was moved aside");
});

test("C: with the ten installed, a no to the seven is remembered and the next run does not ask; an earlier no is never asked again", async (t) => {
  const b = box(t);
  holdTen(b);
  const no = await offer(b, "");
  assert.equal(no.result, "declined");
  assert.match(no.logs, /extensions install --family 3dscenes/, "the later line names the 3D family, not a deck");
  assert.equal(THREE_D.some((id) => fs.existsSync(skill(b, id))), false);
  assert.equal((await offer(b, null)).asked, false);

  const earlier = box(t);
  holdTen(earlier);
  fs.mkdirSync(path.dirname(declinedFile(earlier)), { recursive: true });
  fs.writeFileSync(declinedFile(earlier), `${JSON.stringify({ schemaVersion: 1, declined: true, at: "2026-12-01T00:00:00.000Z" })}\n`);
  const quiet = await offer(earlier, null);
  assert.equal(quiet.asked, false);
  assert.equal(quiet.result, null);
});

test("C: the product's own --yes, --dry-run, --json, --offline, CI and a non-terminal are never consent and never wait", async (t) => {
  const b = box(t);
  for (const [name, options] of [
    ["prompt off (install --yes)", { prompt: false }],
    ["non-terminal", { interactive: false }],
    ["CI", { env: { CI: "1" } }],
    ["--dry-run", { flags: { "dry-run": true } }],
    ["--json", { flags: { json: true } }],
    ["--offline", { flags: { offline: true } }],
  ]) {
    const run = await offer(b, null, options);
    assert.equal(run.asked, false, name);
    assert.equal(run.result, null, name);
  }
  assert.equal(fs.existsSync(skill(b, "lit-pptx")), false);
  assert.equal(fs.existsSync(declinedFile(b)), false, "nothing was refused, so nothing is remembered");
});

test("C: a failed pack install shows the real error, is not reported installed and is not remembered as a no", async (t) => {
  const b = box(t, ["lit-docx"]);
  const run = await offer(b, "y");
  assert.equal(run.result, "failed");
  assert.match(run.logs, /missing or holds no SKILL\.md/);
  assert.doesNotMatch(run.logs, /copied:/);
  assert.equal(fs.existsSync(declinedFile(b)), false);
  assert.equal(fs.existsSync(skill(b, "lit-pptx")), false);
});

test("C: a skill of the user's with a pack name is left alone, left out of the question and named", async (t) => {
  const b = box(t);
  const own = path.join(b.home, "skills", "lit-docx");
  fs.mkdirSync(own, { recursive: true });
  fs.writeFileSync(path.join(own, "SKILL.md"), "---\nname: lit-docx\n---\nmine\n");
  const run = await offer(b, "y");
  assert.match(run.shown, /install 16 skills that make files/);
  assert.match(run.logs + run.shown, /lit-docx/);
  assert.equal(fs.readFileSync(path.join(own, "SKILL.md"), "utf8"), "---\nname: lit-docx\n---\nmine\n");
  assert.equal(fs.existsSync(path.join(b.home, "extension-backups", "lit-docx")), false);
  assert.ok(fs.existsSync(path.join(skill(b, "lit-pptx"), RECEIPT)));
});

test("C: with everything installed there is nothing to offer", async (t) => {
  const b = box(t);
  await offer(b, "y");
  const run = await offer(b, null);
  assert.equal(run.asked, false);
  assert.equal(run.result, null);
});

test("C: the one-line notice replaces the command list when no question follows, and no --yes line is shown", (t) => {
  const b = box(t);
  const env = { PATH: process.env.PATH, HOME: b.root, NO_COLOR: "1", LITHERMES_NO_UPDATE_CHECK: "1", LITHERMES_NO_AUTO_UPDATE: "1" };
  const run = spawnSync(process.execPath, [bin, "install", "--yes", "--offline", "--no-style", "--no-hud", "--no-auto-update", "--hermes-home", b.home], { encoding: "utf8", env, timeout: 60000 });
  assert.equal(run.status, 0, run.stderr);
  const block = run.stdout.split("\n").filter((line) => /LitFamily extensions/.test(line));
  assert.equal(block.length, 1, run.stdout);
  assert.ok(/extensions install --all`/.test(block[0]) && !/--yes/.test(block[0]), block[0]);
  assert.doesNotMatch(run.stdout, /extensions install --all --yes/);
  for (const id of EXTENSION_IDS) assert.equal(fs.existsSync(skill(b, id)), false, `${id} was not installed by --yes`);
  assert.equal(fs.existsSync(declinedFile(b)), false);
});

// ---- C on the real installer, on a pseudo-terminal (the cards path), with the shelf pre-cloned into the cache ----

const python = process.platform !== "win32" && spawnSync("python3", ["-c", "import pty"]).status === 0;
const ENTER = "\r";
const TRUECOLOR = { TERM: "xterm-256color", COLORTERM: "truecolor", LANG: "en_US.UTF-8" };
const strip = (text) => text.replace(/\x1b\[[0-9;?]*[A-Za-z]/g, "");

function hostBox(t) {
  const root = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-yesno-pty-")));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const write = (file, text, mode) => {
    fs.mkdirSync(path.dirname(path.join(root, file)), { recursive: true });
    fs.writeFileSync(path.join(root, file), text, { mode });
  };
  write("bin/hermes", "#!/bin/sh\necho 'Hermes Agent v0.19.0'\n", 0o700);
  const stem = ["co", "dex"].join("");
  write("repo/tools/delegate_tool.py", [
    "def _get_max_concurrent_children():", '    val = cfg.get("max_concurrent_children")', "    return max(1, int(val))",
    'configured_model = str(cfg.get("model") or "").strip() or None',
    'delegation_effort = str(delegation_cfg.get("reasoning_effort") or "").strip()', "effective_model = model or parent_agent.model",
  ].join("\n"));
  write("repo/hermes_cli/runtime_provider.py", `if provider == "openai-${stem}":\n    api_mode = "${stem}_responses"\n`);
  // The shelf as the installer's own cached clone, so the pack installs with no network.
  const cache = path.join(root, "home", ".cache", "lithermes", "extensions-src");
  for (const id of EXTENSION_IDS) {
    write(path.join("home", ".cache", "lithermes", "extensions-src", "variants", "lithermes", id, "SKILL.md"), `---\nname: ${id}\ndescription: ${id}\n---\nbody\n`);
  }
  for (const args of [["init", "-q"], ["add", "."], ["-c", "user.email=t@example.invalid", "-c", "user.name=t", "commit", "-qm", "shelf"]]) {
    assert.equal(spawnSync("git", ["-C", cache, ...args]).status, 0);
  }
  return root;
}

function onPty(root, steps) {
  const home = path.join(root, "home");
  const result = spawnSync("python3", [path.join(__dirname, "fixtures", "installer-pty.py"), process.execPath, bin, "install",
    "--no-auto-update", "--hermes-home", path.join(home, ".hermes"), "--hermes-repo", path.join(root, "repo")], {
    input: JSON.stringify({ rows: 40, cols: 100, steps }),
    encoding: "utf8",
    env: {
      PATH: `${path.join(root, "bin")}${path.delimiter}${path.dirname(process.execPath)}${path.delimiter}/usr/bin${path.delimiter}/bin`,
      HOME: home, XDG_CACHE_HOME: path.join(home, ".cache"), NO_UPDATE_NOTIFIER: "1", LITHERMES_NO_UPDATE_CHECK: "1", ...TRUECOLOR,
      NODE_OPTIONS: `--require ${JSON.stringify(path.join(__dirname, "support", "shelf-commit.js"))}`,
      LITHERMES_TEST_SHELF_COMMIT: spawnSync("git", ["-C", path.join(home, ".cache", "lithermes", "extensions-src"), "rev-parse", "HEAD"], { encoding: "utf8" }).stdout.trim(),
      TERN_EXE: path.join(root, "bin", "tern"), // not there unless a test writes one, so this computer's own Tern is never asked
    },
  });
  assert.equal(result.status, 0, result.stderr);
  const run = JSON.parse(result.stdout);
  return { ...run, text: strip(run.output) };
}

const enterThrough = (total) => [1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => [`LIT ${n}/${total}`, ENTER]);
const skillsOf = (root) => path.join(root, "home", ".hermes", "skills");
const offerOf = (root) => path.join(root, "home", ".hermes", "lithermes", "extension-offer.json");

test("C on the real installer: an eleventh card asks the pack, and one y installs it with no second command", { skip: !python && "needs python3 pty" }, (t) => {
  const root = hostBox(t);
  const run = onPty(root, [...enterThrough(11), ["LIT 11/11", "y"]]);
  assert.equal(run.status, 0, run.text.slice(-2000));
  assert.match(run.text, /LitFamily extensions \[y\/N\]/);
  assert.match(run.text, /install 17 skills that make files/);
  for (const id of EXTENSION_IDS) assert.ok(fs.existsSync(path.join(skillsOf(root), id, RECEIPT)), id);
  assert.equal(fs.existsSync(offerOf(root)), false);
  assert.doesNotMatch(run.text, /extensions install --all --yes/);
});

test("C on the real installer: Enter installs nothing, the no is remembered, and the next install asks ten questions", { skip: !python && "needs python3 pty" }, (t) => {
  const root = hostBox(t);
  const first = onPty(root, [...enterThrough(11), ["LIT 11/11", ENTER]]);
  assert.equal(first.status, 0, first.text.slice(-2000));
  assert.equal(fs.existsSync(skillsOf(root)), false, "nothing installed");
  assert.equal(JSON.parse(fs.readFileSync(offerOf(root), "utf8")).declined, true);
  const flat = first.text.replace(/[│\s]+/g, " ");
  assert.match(flat, /Add them later: ask Hermes for a deck, or run `[^`]*extensions install --all`/);
  const second = onPty(root, enterThrough(10));
  assert.equal(second.status, 0, second.text.slice(-2000));
  assert.doesNotMatch(second.text, /LitFamily extensions \[y\/N\]/);
  assert.equal(fs.existsSync(skillsOf(root)), false);
});

test("where Tern is, the real installer asks for the list in its sidebar on one more card, and Enter is a no it remembers", { skip: !python && "needs python3 pty" }, (t) => {
  const root = hostBox(t);
  const plugins = path.join(root, "tern-plugins");
  fs.writeFileSync(path.join(root, "bin", "tern"), `#!/bin/sh\n[ "$2" = dir ] && echo '${JSON.stringify({ dir: plugins })}' || mkdir -p '${plugins}/lithermes'\n`, { mode: 0o755 });
  const first = onPty(root, [...enterThrough(12), ["LIT 11/12", ENTER], ["LIT 12/12", ENTER]]);
  assert.equal(first.status, 0, first.text.slice(-2000));
  assert.match(first.text, /List in Tern \[y\/N\]/);
  assert.match(first.text.replace(/[│\s]+/g, " "), /List in Tern +not added\. Add it later with `lithermes tern on`/);
  assert.equal(fs.existsSync(plugins), false, "nothing was put into Tern");
  assert.deepEqual(JSON.parse(fs.readFileSync(path.join(root, "home", ".hermes", "lithermes", "tern-list.json"), "utf8")), { list: "off" });
  const second = onPty(root, enterThrough(10));
  assert.equal(second.status, 0, second.text.slice(-2000));
  assert.doesNotMatch(second.text, /List in Tern/);
});
