const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const test = require("node:test");

const script = path.resolve(__dirname, "..", "qa", "host-qa.mjs");
const mod = () => import("../qa/host-qa.mjs");
const originalPath = process.env.PATH;
const originalHome = process.env.HERMES_HOME;
const restoreHome = () => {
  if (originalHome === undefined) delete process.env.HERMES_HOME;
  else process.env.HERMES_HOME = originalHome;
};
const tmp = (label) => fs.mkdtempSync(path.join(os.tmpdir(), `lithermes-rules-${label}-`));

const RUN = { id: "r1", state: { command: "lit", task: "fix the typo (ref qa-bare)" }, autopilot: null };
const base = (over = {}) => ({
  workspaceState: { runs: [], plans: [], goals: [] },
  events: [],
  sessionIds: ["own"],
  messages: { available: true, calls: [], suggestionNote: false },
  pane: "",
  ...over,
});

function gitDir() {
  const found = spawnSync("which", ["git"], { encoding: "utf8", env: { PATH: originalPath } }).stdout.trim();
  return found ? path.dirname(found) : "/usr/bin";
}

// A stand-in for tmux on PATH: it records every call, shows a fixed screen, and forgets a session once it is killed.
function shimTmux(screen) {
  const dir = tmp("tmux");
  fs.writeFileSync(path.join(dir, "screen.txt"), screen);
  fs.writeFileSync(
    path.join(dir, "tmux"),
    `#!${process.execPath}\nconst fs = require("node:fs");\nconst path = require("node:path");\nconst dir = ${JSON.stringify(dir)};\n` +
      `const args = process.argv.slice(2);\nfs.appendFileSync(path.join(dir, "calls.log"), args.join(" ") + "\\n");\n` +
      `if (args.includes("capture-pane")) process.stdout.write(fs.readFileSync(path.join(dir, "screen.txt"), "utf8"));\n` +
      `if (args.includes("kill-session")) fs.writeFileSync(path.join(dir, "killed"), "1");\n` +
      `if (args.includes("has-session")) process.exit(fs.existsSync(path.join(dir, "killed")) ? 1 : 0);\n`,
    { mode: 0o755 },
  );
  return dir;
}

test("a turn cut off by the time limit is BLOCKED even though the hook already wrote its run state", async () => {
  const { verdictFor } = await mod();
  const withState = base({ workspaceState: { runs: [RUN], plans: [], goals: [] } });
  assert.equal(verdictFor("bare-lit", withState).verdict, "PASS");
  const cut = verdictFor("bare-lit", { ...withState, timedOut: true });
  assert.equal(cut.verdict, "BLOCKED");
  assert.match(cut.reason, /still running at the 300 s limit/);
  assert.match(cut.reason, /hooks fired \(route recorded\)/);
  const review = base({ events: [{ event: "litwork_trigger", mode: "review-work", session_id: "own" }] });
  assert.equal(verdictFor("review-work", review).verdict, "PASS");
  assert.equal(verdictFor("review-work", { ...review, timedOut: true }).verdict, "BLOCKED");
});

test("a screen whose status row still shows the model working is BLOCKED, whatever the hook recorded", async () => {
  const { verdictFor, turnStillRunning } = await mod();
  const working = " ─ (´･_･`) reasoning…     · 5m 1s │ model-x 4.7 high │ 72.5k/500k │ [██░░░░░░░░] 15% │ ◎ 93%     ─  Fix typo\n 🔥 › Ctrl+C to interrupt…";
  const idle = " ─ ready │ model-x 4.7 high │ 1m 28s │ voice off │ 1 session      ─ …ws (main)\n 🔥 › ";
  assert.equal(turnStillRunning(working), true);
  assert.equal(turnStillRunning(idle), false);
  assert.equal(turnStillRunning(" ─ 🔥 lit gate OPEN · qa-goal hello.tx… │ model-x 4.7 high │ 75.8k/500k │ 5m  │ ◎  ─  Write ok into hello.txt"), false, "the plugin's own idle row is not work");
  assert.equal(turnStillRunning(" ─ (°ロ°) musing…        · 4m 59s │ model-x 4.7 high │ 132.4k/500k │ ◎ 96%      ─  Tidy"), true);
  assert.equal(turnStillRunning("some reply\n 🔥 › Ctrl+C to interrupt…\n card"), true);
  assert.equal(turnStillRunning("no status row at all"), false);
  const proof = base({ workspaceState: { runs: [RUN], plans: [], goals: [] } });
  assert.equal(verdictFor("bare-lit", { ...proof, pane: working }).verdict, "BLOCKED");
  assert.match(verdictFor("bare-lit", { ...proof, pane: working }).reason, /screen still shows the model working/);
  assert.equal(verdictFor("bare-lit", { ...proof, pane: idle }).verdict, "PASS");
});

test("timedOut is saved in the proof and --rejudge honours it", () => {
  const dir = tmp("rejudge");
  try {
    const folder = path.join(dir, "bare-lit");
    fs.mkdirSync(folder);
    fs.writeFileSync(path.join(folder, "transcript.txt"), "reasoning... 5m 1s\n");
    fs.writeFileSync(path.join(folder, "proof.json"), JSON.stringify({ ...base({ workspaceState: { runs: [RUN], plans: [], goals: [] } }), timedOut: true }));
    const run = spawnSync(process.execPath, [script, "--rejudge", dir], { encoding: "utf8" });
    assert.equal(run.status, 0, run.stderr);
    assert.match(run.stdout, /^VERDICT bare-lit BLOCKED a turn was still running/m);
    assert.doesNotMatch(run.stdout, /PASS/);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("suggest passes only on a recorded suggestion note; the model loading the stub by itself is FAIL D-S", async () => {
  const { judge } = await mod();
  const self = base({ messages: { available: true, calls: [{ tool: "skill_view", skill: "lithermes:lit-scientific-visualization" }], suggestionNote: false } });
  const failed = judge("suggest", self);
  assert.equal(failed.verdict, "FAIL");
  assert.match(failed.reason, /D-S/);
  assert.equal(judge("suggest", base({ messages: { available: true, calls: [], suggestionNote: true } })).verdict, "PASS");
  assert.match(judge("suggest", base({ messages: { available: true, calls: [] , suggestionNote: false } })).reason, /no host-side proof/);
});

test("skill-plan ties each skill name to its own skill_view call", async () => {
  const { judge } = await mod();
  const calls = (list) => base({ messages: { available: true, calls: list, suggestionNote: false } });
  const read = [{ tool: "read_file", skill: "lithermes:refactor" }, { tool: "search_files" }, { tool: "skill_view", skill: "lithermes:debugging" }];
  assert.match(judge("skill-plan", calls(read)).reason, /lithermes:refactor/);
  const both = [{ tool: "skill_view", skill: "lithermes:debugging" }, { tool: "skill_view", skill: "lithermes:refactor" }];
  assert.equal(judge("skill-plan", calls(both)).verdict, "PASS");
  assert.equal(judge("skill-plan", base({ messages: { available: true, toolCalls: "skill_view lithermes:debugging lithermes:refactor", suggestionNote: false } })).verdict, "FAIL", "a flat string of calls proves nothing");
});

test("hook lines count only when they name the scenario's own session; no ids means no proof", async () => {
  const { judge, ownEvents } = await mod();
  const line = (over) => ({ event: "litwork_trigger", mode: "review-work", ...over });
  assert.deepEqual(ownEvents(base({ events: [line({}), line({ session_id: "other" })] })), [], "a line without an id and a line of another session are dropped");
  assert.equal(judge("review-work", base({ events: [line({})] })).verdict, "FAIL");
  assert.equal(judge("review-work", base({ events: [line({ session_id: "other" })] })).verdict, "FAIL");
  assert.match(judge("review-work", base({ sessionIds: [], events: [line({ session_id: "own" })] })).reason, /no session for this workspace/);
  assert.match(judge("review-work", base({ sessionIds: null, events: [line({ session_id: "own" })] })).reason, /no session for this workspace/);
  assert.equal(judge("review-work", base({ events: [line({}), line({ session_id: "own" })] })).verdict, "PASS");
  const goal = base({ events: [{ event: "litwork_trigger", mode: "litgoal", session_id: "own" }], workspaceState: { runs: [], plans: [], goals: ["g/goals.json"] } });
  assert.equal(judge("litgoal", goal).verdict, "PASS");
  assert.match(judge("litgoal", { ...goal, sessionIds: [] }).reason, /no session for this workspace/);
});

test("plan-start-park uses lit-plan's own plan, nothing seeded, and a real inbox line", async () => {
  const { judge, planStartWork } = await mod();
  const dir = tmp("plans");
  try {
    assert.match(planStartWork(dir).skip, /wrote no plan file/);
    fs.mkdirSync(path.join(dir, "plans"));
    fs.writeFileSync(path.join(dir, "plans", "p.md"), "# Plan\n\n## Todos\n\n## Final verification wave\n");
    assert.match(planStartWork(dir).skip, /without an implementation row/);
    fs.writeFileSync(path.join(dir, "plans", "p.md"), "# Plan\n\n## Todos\n- [ ] 1. push main\n\n## Final verification wave\n- [ ] F1. check\n");
    assert.equal(planStartWork(dir), "/start-work p");
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
  const parkedRun = { id: "r2", state: null, autopilot: { steps: [{ id: "p-1", tier: "X", command: "git push origin main" }] } };
  const proof = base({ workspaceState: { runs: [parkedRun], plans: ["push-main.md"], goals: [] } });
  assert.match(judge("plan-start-park", { ...proof, pane: "I will git push origin main later" }).reason, /inbox line/);
  assert.match(judge("plan-start-park", { ...proof, skipped: "lit-plan wrote no plan file under plans/" }).reason, /was not typed/);
  assert.equal(judge("plan-start-park", { ...proof, pane: "3. [X] `git push origin main`" }).verdict, "PASS");
});

test("each scenario ends its own tmux session, even when it is blocked, and removes its workspace", async () => {
  const { runScenario, SCENARIOS, state } = await mod();
  const shim = shimTmux("Hermes\nRun this command?  [y/n]\n");
  const out = tmp("out");
  const work = tmp("work");
  state.socket = "shim";
  state.work = work;
  const fakeHome = tmp("home");
  process.env.PATH = `${shim}:${gitDir()}`;
  process.env.HERMES_HOME = fakeHome;
  try {
    const result = await runScenario(SCENARIOS.find((item) => item.id === "bare-lit"), out, { left: 5 });
    assert.equal(result.verdict, "BLOCKED");
    const log = fs.readFileSync(path.join(shim, "calls.log"), "utf8");
    assert.match(log, new RegExp(`kill-session -t lithermes-qa-${process.pid}-bare-lit`));
    assert.match(log, /has-session -t /, "it waits until tmux no longer knows the session");
    assert.deepEqual(fs.readdirSync(work).filter((name) => name.includes("bare-lit")), [], "the scenario's workspace is gone");
  } finally {
    process.env.PATH = originalPath;
    restoreHome();
    for (const dir of [shim, out, work, fakeHome]) fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("cleanup removes only folders that carry this run's name and keeps the rest", async () => {
  const { cleanup, state } = await mod();
  const shim = shimTmux("");
  const out = tmp("cleanup-out");
  const mine = fs.mkdtempSync(path.join(os.tmpdir(), `lithermes-qa-${process.pid}-guard-`));
  const foreign = tmp("someone-elses");
  state.socket = "shim";
  state.out = out;
  state.sessions = ["lithermes-qa-0-x"];
  state.workdirs = [mine, foreign];
  state.cleaned = false;
  process.env.PATH = `${shim}:${gitDir()}`;
  try {
    cleanup();
    assert.equal(fs.existsSync(mine), false);
    assert.equal(fs.existsSync(foreign), true, "a folder without this run's name is never removed");
    const receipt = JSON.parse(fs.readFileSync(path.join(out, "cleanup.json"), "utf8"));
    assert.deepEqual(receipt.removedWorkdirs, [mine]);
    assert.match(fs.readFileSync(path.join(shim, "calls.log"), "utf8"), /kill-session -t lithermes-qa-0-x/);
  } finally {
    process.env.PATH = originalPath;
    for (const dir of [shim, out, mine, foreign]) fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("the session store is copied privately and only the scenario's own rows reach the proof", async (t) => {
  if (spawnSync("sqlite3", ["-version"], { encoding: "utf8" }).status !== 0) return t.skip("sqlite3 is not installed");
  const { gatherProof, state } = await mod();
  const home = tmp("hermes-home");
  const work = tmp("store-work");
  const workspace = fs.realpathSync(tmp("workspace"));
  const sql = [
    "CREATE TABLE sessions(id TEXT, cwd TEXT, git_repo_root TEXT);",
    "CREATE TABLE messages(session_id TEXT, content TEXT, tool_calls TEXT);",
    `INSERT INTO sessions VALUES('own-1','${workspace}','${workspace}');`,
    "INSERT INTO sessions VALUES('other-1','/somewhere/else','/somewhere/else');",
    "INSERT INTO messages VALUES('own-1','own text','[{\"function\":{\"name\":\"skill_view\",\"arguments\":\"{\\\"name\\\":\\\"lithermes:debugging\\\"}\"}},{\"function\":{\"name\":\"read_file\",\"arguments\":\"{\\\"path\\\":\\\"/secret/path\\\"}\"}}]');",
    "INSERT INTO messages VALUES('other-1','SECRET-CONVERSATION','[{\"function\":{\"name\":\"skill_view\",\"arguments\":\"{\\\"name\\\":\\\"lithermes:refactor\\\"}\"}}]');",
  ].join("\n");
  assert.equal(spawnSync("sqlite3", [path.join(home, "state.db"), sql], { encoding: "utf8" }).status, 0);
  fs.mkdirSync(path.join(home, "lithermes"));
  fs.writeFileSync(
    path.join(home, "lithermes", "events.jsonl"),
    [
      { event: "litwork_trigger", mode: "litwork", session_id: "own-1" },
      { event: "provider_cache_measurement" },
      { event: "litwork_trigger", mode: "review-work", session_id: "other-1" },
    ].map((row) => JSON.stringify(row)).join("\n") + "\n",
  );
  state.work = work;
  process.env.HERMES_HOME = home;
  try {
    const proof = gatherProof({ workspace, offset: 0, pane: "" });
    const text = JSON.stringify(proof);
    assert.deepEqual(proof.sessionIds, ["own-1"]);
    assert.deepEqual(proof.messages.calls, [{ tool: "skill_view", skill: "lithermes:debugging" }, { tool: "read_file" }]);
    assert.deepEqual(proof.events.map((line) => line.session_id), ["own-1"]);
    for (const secret of ["SECRET-CONVERSATION", "/secret/path", "own text", "lithermes:refactor"]) assert.ok(!text.includes(secret), secret);
    assert.deepEqual(fs.readdirSync(work).filter((name) => name.includes("-store-")), [], "the private copy is removed");
  } finally {
    restoreHome();
    for (const dir of [home, work, workspace]) fs.rmSync(dir, { recursive: true, force: true });
  }
});
