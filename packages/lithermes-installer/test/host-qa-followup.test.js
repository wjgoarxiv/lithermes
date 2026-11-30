const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const test = require("node:test");

const script = path.resolve(__dirname, "..", "qa", "host-qa.mjs");

const PROVIDER_404 = [
  " 🔥 › lit fix the typo in hello.txt (ref qa-bare)",
  " ┊  Model 'model-x-0.1' isn't available on Provider OAuth (Premium plan). Pick a different model with",
  "    /model (or hermes model in a terminal).",
  '    Provider said: HTTP 404: {"code":"not-found","error":"The model model-x-0.1 does not exist"}',
  "    Your request was not processed. Send it again if you still want me to carry it out.",
].join("\n");

test("a provider error that says OAuth is a model failure, not a sign-in block", async () => {
  const { detectBlock, modelTurnFailure } = await import("../qa/host-qa.mjs");
  assert.equal(detectBlock(PROVIDER_404), null, "the bare word OAuth is not a prompt");
  assert.match(modelTurnFailure(PROVIDER_404).matched, /Provider said: HTTP 404|Model 'model-x-0.1' isn't available/);
  assert.equal(modelTurnFailure("the reply talks about HTTP caching and a 404 page"), null);
  assert.ok(detectBlock("Please sign in to continue"));
  assert.ok(detectBlock("Select a model  (↑/↓ to choose, Enter to confirm)"));
  assert.equal(detectBlock("end · ↑↓/jk · b/PgUp back · g top · Esc/q close (1 lines)"), null);
});

test("a failed model turn is BLOCKED even when the hook recorded its route", async () => {
  const { verdictFor } = await import("../qa/host-qa.mjs");
  const proof = {
    workspaceState: { runs: [{ id: "r", state: { command: "lit", task: "fix (ref qa-bare)" }, autopilot: null }], plans: [], goals: [] },
    events: [{ event: "litwork_trigger", mode: "litwork" }],
    messages: { available: true, toolCalls: "", suggestionNote: false },
    pane: PROVIDER_404,
  };
  const result = verdictFor("bare-lit", proof);
  assert.equal(result.verdict, "BLOCKED");
  assert.match(result.reason, /hooks fired \(route recorded\), model turn failed/);
  assert.equal(verdictFor("bare-lit", { ...proof, pane: "all good" }).verdict, "PASS");
});

test("a /start-work refusal of a plan that is in plans/ is named as the product defect", async () => {
  const { judge } = await import("../qa/host-qa.mjs");
  const proof = {
    workspaceState: { runs: [], plans: ["draft.md", "tiny.md"], goals: [] },
    events: [],
    messages: { available: true, toolCalls: "", suggestionNote: false },
    pane: "BLOCKED: /start-work is execution-only. No plan named 'plans/tiny.md' was found in /x/plans.",
  };
  assert.match(judge("plan-start-park", proof).reason, /D-HM2/);
  const wrapped = { ...proof, pane: " ║  Plugin command error: BLOCKED: No plan named 'plans/tiny.md' was\n ║   found in /x/plans." };
  assert.match(judge("plan-start-park", wrapped).reason, /D-HM2/, "the modal wraps the sentence inside its border");
});

test("--rejudge reads saved folders, starts no host and writes one result file", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-rejudge-"));
  const bare = path.join(dir, "bare-lit");
  const review = path.join(dir, "review-work");
  try {
    fs.mkdirSync(bare);
    fs.mkdirSync(review);
    fs.writeFileSync(path.join(bare, "transcript.txt"), "all done\n");
    fs.writeFileSync(path.join(bare, "proof.json"), JSON.stringify({
      workspaceState: { runs: [{ id: "r", state: { command: "lit", task: "x (ref qa-bare)" }, autopilot: null }], plans: [], goals: [] },
      events: [], messages: { available: true, toolCalls: "", suggestionNote: false },
    }));
    fs.writeFileSync(path.join(review, "transcript.txt"), PROVIDER_404);
    fs.writeFileSync(path.join(review, "proof.json"), JSON.stringify({
      workspaceState: { runs: [], plans: [], goals: [] }, sessionIds: ["own"], events: [{ event: "litwork_trigger", mode: "review-work", session_id: "own" }],
      messages: { available: false, calls: [], suggestionNote: false },
    }));
    const empty = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-nopath-"));
    const run = spawnSync(process.execPath, [script, "--rejudge", dir], { encoding: "utf8", env: { PATH: empty, HOME: empty } });
    fs.rmSync(empty, { recursive: true, force: true });
    assert.equal(run.status, 0, run.stderr);
    const lines = run.stdout.trim().split("\n");
    assert.equal(lines.length, 2);
    assert.match(lines[0], /^VERDICT bare-lit PASS .*\(rejudged from saved artifacts\)$/);
    assert.match(lines[1], /^VERDICT review-work BLOCKED .*hooks fired \(route recorded\), model turn failed.*\(rejudged from saved artifacts\)$/);
    const saved = JSON.parse(fs.readFileSync(path.join(dir, "verdicts-rejudged.json"), "utf8"));
    assert.deepEqual(saved.map((item) => item.id), ["bare-lit", "review-work"]);
    assert.deepEqual(fs.readdirSync(dir).sort(), ["bare-lit", "review-work", "verdicts-rejudged.json"]);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

function shim(kind) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-tmux-shim-"));
  fs.writeFileSync(path.join(dir, "screen.txt"), kind === "prompt" ? "Hermes\nRun this command?  [y/n]\n" : "Hermes ready\n🔥 › \n");
  fs.writeFileSync(
    path.join(dir, "tmux"),
    `#!${process.execPath}\nconst fs = require("node:fs");\nconst path = require("node:path");\nconst dir = ${JSON.stringify(dir)};\n` +
      `const args = process.argv.slice(2);\nfs.appendFileSync(path.join(dir, "calls.log"), args.join(" ") + "\\n");\n` +
      `if (args.includes("capture-pane")) process.stdout.write(fs.readFileSync(path.join(dir, "screen.txt"), "utf8"));\n`,
    { mode: 0o755 },
  );
  return dir;
}

test("typeChecked sends no key while a prompt with choices is on screen, and types once the screen is clear", async () => {
  const { typeChecked, state } = await import("../qa/host-qa.mjs");
  state.socket = "shim";
  const originalPath = process.env.PATH;
  const asking = shim("prompt");
  const clear = shim("clear");
  try {
    process.env.PATH = asking;
    const refused = await typeChecked("s", "lit hello");
    assert.equal(refused.sent, false);
    assert.ok(refused.blocked);
    assert.doesNotMatch(fs.readFileSync(path.join(asking, "calls.log"), "utf8"), /send-keys/);

    process.env.PATH = clear;
    const accepted = await typeChecked("s", "lit hello");
    assert.equal(accepted.sent, true);
    const log = fs.readFileSync(path.join(clear, "calls.log"), "utf8");
    assert.match(log, /send-keys -t s -l lit hello/);
    assert.match(log, /send-keys -t s Enter/);
  } finally {
    process.env.PATH = originalPath;
    fs.rmSync(asking, { recursive: true, force: true });
    fs.rmSync(clear, { recursive: true, force: true });
  }
});
