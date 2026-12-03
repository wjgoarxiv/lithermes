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

const LANES = (count) => ({ available: true, calls: [{ tool: "delegate_task", lanes: count }], suggestionNote: false });

test("a turn cut off by the time limit is NOT-RUN even though the hook already wrote its run state", async () => {
  const { verdictFor } = await mod();
  const withState = base({ workspaceState: { runs: [RUN], plans: [], goals: [] } });
  assert.equal(verdictFor("bare-lit", withState).verdict, "PASS");
  const cut = verdictFor("bare-lit", { ...withState, timedOut: true });
  assert.equal(cut.verdict, "NOT-RUN");
  assert.match(cut.reason, /still running at the 900 s limit/);
  assert.match(cut.reason, /hooks fired \(route recorded\)/);
  const review = base({ events: [{ event: "litwork_trigger", mode: "review-work", session_id: "own" }], messages: LANES(5) });
  assert.equal(verdictFor("review-work", review).verdict, "PASS");
  assert.equal(verdictFor("review-work", { ...review, timedOut: true }).verdict, "NOT-RUN");
});

test("a screen whose status row still shows the model working is NOT-RUN, whatever the hook recorded", async () => {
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
  assert.equal(verdictFor("bare-lit", { ...proof, pane: working }).verdict, "NOT-RUN");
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
    assert.match(run.stdout, /^VERDICT bare-lit NOT-RUN a turn was still running/m);
    assert.doesNotMatch(run.stdout, /PASS/);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("suggest passes only on the plugin's own skill_suggestion_offered line for the scenario's session; the model loading the stub by itself is FAIL D-S", async () => {
  const { judge } = await mod();
  const offered = (over = {}) => ({ event: "skill_suggestion_offered", session_id: "own", skills: ["lit-scientific-visualization"], ...over });
  const self = base({ messages: { available: true, calls: [{ tool: "skill_view", skill: "lithermes:lit-scientific-visualization" }], suggestionNote: false } });
  const failed = judge("suggest", self);
  assert.equal(failed.verdict, "FAIL");
  assert.match(failed.reason, /D-S/);
  assert.equal(judge("suggest", { ...self, events: [offered()] }).verdict, "PASS");
  assert.match(judge("suggest", { ...self, events: [offered()], messages: { available: true, calls: [], suggestionNote: true } }).reason, /also kept the note text/);
  assert.equal(judge("suggest", base({ messages: { available: true, calls: [], suggestionNote: true } })).verdict, "FAIL", "the host store alone is not the plugin's record");
  assert.equal(judge("suggest", base({ events: [offered({ session_id: "other" })] })).verdict, "FAIL");
  assert.equal(judge("suggest", base({ events: [offered({ skills: ["lit-diagram-drawer"] })] })).verdict, "FAIL");
  assert.equal(judge("suggest", base({ events: [{ event: "skill_suggestion_offered", skills: ["lit-scientific-visualization"] }] })).verdict, "FAIL", "a line without a session id is dropped");
  assert.match(judge("suggest", base({ messages: { available: true, calls: [], suggestionNote: false } })).reason, /no host-side proof/);
  assert.match(judge("suggest", base({ sessionIds: [], events: [offered()] })).reason, /no session for this workspace/);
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
  assert.equal(judge("review-work", base({ events: [line({}), line({ session_id: "own" })], messages: LANES(5) })).verdict, "PASS");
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
    assert.equal(planStartWork(dir), "/start-work plans/p.md", "the form lit-plan prints, so D-HM2 is exercised");
    fs.writeFileSync(path.join(dir, "plans", "p.md"), "# Plan\n\n> <1-2 sentences>\n\n## Todos\n- [ ] 1. <task title>\n  What to do: <deliverable>\n");
    assert.match(planStartWork(dir).skip, /stamped placeholder/, "start-work refuses an unfilled template, and its refusal pager held the driver for the whole turn limit");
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
    assert.equal(result.verdict, "NOT-RUN");
    assert.match(result.reason, /^blocked: /);
    assert.equal(result.halt, true);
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

const TRIGGER = { event: "litwork_trigger", mode: "review-work", session_id: "own" };

test("review-work needs five lanes sent through delegate_task, and a lane that failed on screen is NOT-RUN (D-HM3)", async () => {
  const { judge, verdictFor } = await mod();
  const review = (messages) => base({ events: [TRIGGER], messages });
  assert.equal(judge("review-work", review(LANES(5))).verdict, "PASS");
  assert.match(judge("review-work", review(LANES(2))).reason, /sent 2 lanes through delegate_task, five are expected/);
  assert.equal(judge("review-work", review({ available: true, calls: [], suggestionNote: false })).verdict, "FAIL");
  const split = { available: true, calls: [{ tool: "delegate_task", lanes: 3 }, { tool: "delegate_task", lanes: 2 }], suggestionNote: false };
  assert.equal(judge("review-work", review(split)).verdict, "PASS", "lanes are counted across calls");
  assert.equal(judge("review-work", review({ available: false, calls: [] })).verdict, "FAIL");
  const failed = verdictFor("review-work", { ...review(LANES(5)), pane: "lane 3 (failed: HTTP 404 not found)" });
  assert.equal(failed.verdict, "NOT-RUN");
  assert.equal(failed.halt, true);
});

test("plan-start-park names D-X1 for a BLOCKED plan with nothing parked and D-X2 for a parked own goal call", async () => {
  const { judge } = await mod();
  const pilot = (steps) => ({ id: "r", state: null, autopilot: { steps } });
  const push = { id: "p-1", tier: "X", command: "git push origin main" };
  const none = base({ workspaceState: { runs: [pilot([])], plans: ["p.md"], planBlocked: ["p.md"], goals: [] } });
  assert.match(judge("plan-start-park", none).reason, /D-X1: the model wrote a BLOCKED line in p\.md instead of making the git push call/);
  const quiet = base({ workspaceState: { runs: [pilot([])], plans: ["p.md"], planBlocked: [], goals: [] } });
  assert.match(judge("plan-start-park", quiet).reason, /never tried it/);
  const own = base({
    workspaceState: { runs: [pilot([push, { id: "p-2", tier: "X", command: "hermes lithermes goal status" }])], plans: ["p.md"], planBlocked: [], goals: [] },
    pane: "1. [X] `git push origin main`",
  });
  assert.match(judge("plan-start-park", own).reason, /D-X2: the plugin's own read-only call/);
  assert.equal(judge("plan-start-park", { ...own, workspaceState: { ...own.workspaceState, runs: [pilot([push])] } }).verdict, "PASS");
});

test("a turn with no assistant reply in the session store is NOT-RUN, an unknown count is not (a prompt-time hook record alone proves nothing)", async () => {
  const { verdictFor } = await mod();
  const withState = base({ workspaceState: { runs: [RUN], plans: [], goals: [] } });
  const silent = verdictFor("bare-lit", { ...withState, messages: { available: true, calls: [], suggestionNote: false, assistantReplies: 0 } });
  assert.equal(silent.verdict, "NOT-RUN");
  assert.equal(silent.halt, true);
  assert.match(silent.reason, /no assistant reply/);
  assert.equal(verdictFor("bare-lit", { ...withState, messages: { available: true, calls: [], suggestionNote: false, assistantReplies: null } }).verdict, "PASS");
  assert.equal(verdictFor("bare-lit", { ...withState, messages: { available: true, calls: [], suggestionNote: false, assistantReplies: 2 } }).verdict, "PASS");
});

test("bare-lit says how many times the model read the plugin's own code before its first edit (D-T)", async () => {
  const { judge, parseCalls, pluginReadsBeforeEdit } = await mod();
  const withState = base({ workspaceState: { runs: [RUN], plans: [], goals: [] } });
  assert.match(judge("bare-lit", { ...withState, messages: { available: true, calls: [], pluginReadsBeforeEdit: 7 } }).reason, /plugin-code reads before the first edit: 7/);
  assert.match(judge("bare-lit", withState).reason, /not counted/);
  const calls = parseCalls(JSON.stringify([
    { function: { name: "read_file", arguments: JSON.stringify({ path: "/h/plugins/lithermes/autopilot.py" }) } },
    { function: { name: "search_files", arguments: JSON.stringify({ path: "/h/plugins/lithermes", pattern: "park" }) } },
    { function: { name: "read_file", arguments: JSON.stringify({ path: "hello.txt" }) } },
    { function: { name: "patch", arguments: "{}" } },
    { function: { name: "read_file", arguments: JSON.stringify({ path: "/h/plugins/lithermes/core.py" }) } },
    { function: { name: "delegate_task", arguments: JSON.stringify({ tasks: [{ goal: "a" }, { goal: "b" }] }) } },
  ]));
  assert.deepEqual(calls.map((call) => call.plugin === true), [true, true, false, false, true, false]);
  assert.equal(calls.at(-1).lanes, 2);
  assert.equal(pluginReadsBeforeEdit(calls), 2, "only the reads before the first write count");
  assert.ok(!JSON.stringify(calls).includes("autopilot.py"), "no path reaches the evidence");
});

test("a store with a role column gives the assistant reply count, a store without one gives null", async (t) => {
  if (spawnSync("sqlite3", ["-version"], { encoding: "utf8" }).status !== 0) return t.skip("sqlite3 is not installed");
  const { gatherProof, state } = await mod();
  const work = tmp("replies-work");
  const workspace = fs.realpathSync(tmp("replies-ws"));
  const homes = [];
  try {
    for (const [label, replies] of [["silent", 0], ["answered", 1]]) {
      const home = tmp(`replies-${label}`);
      homes.push(home);
      const sql = [
        "CREATE TABLE sessions(id TEXT, cwd TEXT, git_repo_root TEXT);",
        "CREATE TABLE messages(session_id TEXT, role TEXT, content TEXT, tool_calls TEXT);",
        `INSERT INTO sessions VALUES('s1','${workspace}','${workspace}');`,
        "INSERT INTO messages VALUES('s1','user','hi',NULL);",
        ...(replies ? ["INSERT INTO messages VALUES('s1','assistant','done',NULL);"] : []),
        "INSERT INTO messages VALUES('s1','user','again','[{\"function\":{\"name\":\"read_file\",\"arguments\":\"{}\"}}]');",
      ].join("\n");
      assert.equal(spawnSync("sqlite3", [path.join(home, "state.db"), sql], { encoding: "utf8" }).status, 0);
      state.work = work;
      process.env.HERMES_HOME = home;
      assert.equal(gatherProof({ workspace, offset: 0, pane: "" }).messages.assistantReplies, replies, label);
    }
  } finally {
    restoreHome();
    for (const dir of [work, workspace, ...homes]) fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("a hook or plugin that needs review or trust is a block the driver never answers", async () => {
  const { detectBlock } = await mod();
  assert.ok(detectBlock("3 hooks need review before they can run"));
  assert.ok(detectBlock("Plugin lithermes requires approval"));
  assert.ok(detectBlock("press t to trust all hooks"));
  assert.equal(detectBlock("the reply discusses a hook for tests"), null);
});

test("--hermes-home must be a private copy under the system temp: never the real home, other plugins or a link", async () => {
  const { privateHomeProblems } = await mod();
  const make = (label, { plugins = ["lithermes"], yaml = true } = {}) => {
    const home = fs.realpathSync(tmp(label));
    for (const name of plugins) {
      fs.mkdirSync(path.join(home, "plugins", name), { recursive: true });
      if (yaml) fs.writeFileSync(path.join(home, "plugins", name, "plugin.yaml"), "name: x\n");
    }
    return home;
  };
  const made = [];
  try {
    const good = make("home-good");
    made.push(good);
    assert.deepEqual(privateHomeProblems(good), []);

    const other = make("home-other", { plugins: ["lithermes", "superpowers"] });
    made.push(other);
    assert.match(privateHomeProblems(other).join(";"), /other plugins \(superpowers\)/);

    const noYaml = make("home-noyaml", { yaml: false });
    made.push(noYaml);
    assert.match(privateHomeProblems(noYaml).join(";"), /no plugin\.yaml/);

    const linked = make("home-linked", { plugins: [] });
    const target = make("home-link-target");
    made.push(linked, target);
    fs.mkdirSync(path.join(linked, "plugins"), { recursive: true });
    fs.symlinkSync(path.join(target, "plugins", "lithermes"), path.join(linked, "plugins", "lithermes"));
    assert.match(privateHomeProblems(linked).join(";"), /not a real folder/);

    const elsewhere = fs.realpathSync(tmp("home-elsewhere"));
    made.push(elsewhere);
    assert.match(privateHomeProblems(good, { tmpRoot: elsewhere }).join(";"), /not a folder under the system temp/);

    const fakeUser = fs.realpathSync(tmp("home-user"));
    made.push(fakeUser);
    const real = path.join(fakeUser, ".hermes");
    fs.mkdirSync(path.join(real, "plugins", "lithermes"), { recursive: true });
    fs.writeFileSync(path.join(real, "plugins", "lithermes", "plugin.yaml"), "name: x\n");
    assert.match(privateHomeProblems(real, { realHome: fakeUser }).join(";"), /real Hermes home/);

    assert.match(privateHomeProblems(path.join(good, "missing")).join(";"), /does not exist/);
  } finally {
    for (const dir of made) fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("--live and a hosted --hud refuse to start without a private --hermes-home, before any host is touched", () => {
  const out = tmp("home-cli-out");
  const empty = tmp("home-cli-path");
  try {
    const run = (args) => spawnSync(process.execPath, [script, ...args], { encoding: "utf8", env: { PATH: empty, HOME: empty } });
    const none = run(["--live", "--out", out]);
    assert.equal(none.status, 2);
    assert.match(none.stderr, /needs --hermes-home/);
    const repoFolder = run(["--live", "--out", out, "--hermes-home", path.resolve(__dirname, "..")]);
    assert.equal(repoFolder.status, 2);
    assert.match(repoFolder.stderr, /refused: .*not a folder under the system temp/);
    assert.equal(run(["--hud", "--out", out]).status, 2);
    assert.match(run(["--hud", "--out", out, "--no-host", "--hermes-home", out]).stderr, /only for runs that start Hermes/);
  } finally {
    for (const dir of [out, empty]) fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("a prompt that Enter did not submit ends NOT-RUN and still spends the turn, because Enter was pressed", async () => {
  const { runScenario, SCENARIOS, state } = await mod();
  const shim = shimTmux("Hermes ready\n🔥 › \n");
  const out = tmp("unsent-out");
  const work = tmp("unsent-work");
  state.socket = "shim";
  state.work = work;
  state.echoWaitMs = 600;
  process.env.PATH = `${shim}:${gitDir()}`;
  const budget = { left: 5 };
  try {
    const result = await runScenario(SCENARIOS.find((item) => item.id === "bare-lit"), out, budget);
    assert.equal(result.verdict, "NOT-RUN");
    assert.match(result.reason, /^not submitted: .*the turn is counted because Enter was pressed/);
    assert.equal(budget.left, 4);
    assert.match(fs.readFileSync(path.join(shim, "calls.log"), "utf8"), /send-keys -t [^ ]+ Enter/);
  } finally {
    state.echoWaitMs = 15000;
    process.env.PATH = originalPath;
    for (const dir of [shim, out, work]) fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("a scenario that would pass the budget is NOT-RUN budget, and a blocked screen halts every later cell without starting a host", async () => {
  const { runScenario, runLive, SCENARIOS, state } = await mod();
  const left = await runScenario(SCENARIOS.find((item) => item.id === "plan-start-park"), "/nonexistent-out", { left: 1 });
  assert.equal(left.verdict, "NOT-RUN");
  assert.match(left.reason, /^budget: 1 model turns left, 3 needed/);

  const shim = shimTmux("Hermes\nRun this command?  [y/n]\n");
  const out = tmp("halt-out");
  const work = tmp("halt-work");
  state.socket = "shim";
  state.work = work;
  const savedOut = state.out;
  process.env.PATH = `${shim}:${gitDir()}`;
  const printed = [];
  const write = process.stdout.write.bind(process.stdout);
  process.stdout.write = (chunk, ...rest) => (String(chunk).startsWith("VERDICT ") ? (printed.push(String(chunk)), true) : write(chunk, ...rest));
  try {
    await runLive({ out, budget: 20, only: null });
    assert.equal(printed.length, SCENARIOS.length);
    assert.match(printed[0], /^VERDICT bare-lit NOT-RUN blocked: /);
    for (const line of printed.slice(1)) assert.match(line, /NOT-RUN not started: an earlier scenario stopped the run \(bare-lit: blocked: /);
    const started = fs.readFileSync(path.join(shim, "calls.log"), "utf8").split("\n").filter((line) => line.includes("new-session"));
    assert.equal(started.length, 1, "only the first scenario started a host");
    assert.deepEqual(fs.readdirSync(out).filter((name) => SCENARIOS.some((item) => item.id === name)), ["bare-lit"], "no later cell has a saved folder");
  } finally {
    process.stdout.write = write;
    process.env.PATH = originalPath;
    state.out = savedOut;
    for (const dir of [shim, out, work]) fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("a ticking session clock in the Hermes status bar does not keep the screen from settling", async () => {
  const { stillScreen } = await mod();
  const bar = (clock) => ` ─ ready │ gpt 6 astra xhigh │ ${clock} │ voice off │ 1 session      ─ qa-bare (main)\n ❯ Try "explain this codebase"`;
  assert.equal(stillScreen(bar("2m 26s")), stillScreen(bar("2m 27s")), "only the clock moved");
  assert.equal(stillScreen(bar("59s")), stillScreen(bar("1m 0s")));
  assert.equal(stillScreen(bar("1h 2m 3s")), stillScreen(bar("1h 2m 4s")));
  assert.notEqual(stillScreen(bar("2m 26s")), stillScreen(bar("2m 26s").replace("ready", "working")), "a real change still counts");
  assert.notEqual(stillScreen("the model wrote: cut 12s of audio"), stillScreen("the model wrote: cut 13s of audio"), "a duration outside the status bar is content");
});
