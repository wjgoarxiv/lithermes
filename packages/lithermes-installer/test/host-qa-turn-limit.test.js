const assert = require("node:assert/strict");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const test = require("node:test");

const script = path.resolve(__dirname, "..", "qa", "host-qa.mjs");
const run = (args) => spawnSync(process.execPath, [script, ...args], { cwd: path.resolve(__dirname, ".."), encoding: "utf8", timeout: 20000 });

test("the per-turn limit defaults to 900 s and --turn-seconds changes it", () => {
  const plain = JSON.parse(run(["--dry"]).stdout);
  assert.equal(plain.turnSeconds, 900);
  const longer = JSON.parse(run(["--dry", "--turn-seconds", "1500"]).stdout);
  assert.equal(longer.turnSeconds, 1500);
});

test("--turn-seconds refuses a value that is not a positive whole number", () => {
  for (const bad of ["0", "-5", "abc", "1.5"]) {
    const result = run(["--dry", "--turn-seconds", bad]);
    assert.equal(result.status, 2, bad);
    assert.match(result.stderr, /--turn-seconds needs a positive whole number/, bad);
  }
});

test("a turn that hits the limit stays NOT-RUN and names the limit that applied", async () => {
  const { verdictFor, TURN_TIMEOUT_SECONDS } = await import("../qa/host-qa.mjs");
  assert.equal(TURN_TIMEOUT_SECONDS, 900);
  const proof = {
    workspaceState: { runs: [], plans: [], goals: [] },
    events: [],
    messages: { available: true, calls: [], suggestionNote: false, assistantReplies: 1 },
    pane: "working",
    timedOut: true,
  };
  const byDefault = verdictFor("plan-start-park", proof);
  assert.equal(byDefault.verdict, "NOT-RUN");
  assert.match(byDefault.reason, /still running at the 900 s limit/);
  const custom = verdictFor("plan-start-park", { ...proof, turnSeconds: 1500 });
  assert.equal(custom.verdict, "NOT-RUN");
  assert.match(custom.reason, /still running at the 1500 s limit/);
});
