const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const test = require("node:test");

const packageRoot = path.resolve(__dirname, "..");
const script = path.join(packageRoot, "qa", "host-qa.mjs");
const IDS = ["bare-lit", "lit-loop", "plan-start-park", "review-work", "litgoal", "skill-plan", "suggest"];

function runScript(args, cwd) {
  return spawnSync(process.execPath, [script, ...args], { cwd, encoding: "utf8", timeout: 20000 });
}

test("host-qa --dry lists the seven scenarios as JSON, writes nothing, and says it needs a private Hermes home", () => {
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-hostqa-dry-"));
  try {
    const result = runScript(["--dry"], cwd);
    assert.equal(result.status, 0, result.stderr);
    const plan = JSON.parse(result.stdout);
    assert.equal(plan.product, "lithermes");
    assert.equal(plan.host, "Hermes Agent");
    assert.equal(plan.hostCommand, "hermes");
    assert.equal(typeof plan.budget, "number");
    assert.deepEqual(plan.scenarios.map((scenario) => scenario.id), IDS);
    for (const scenario of plan.scenarios) {
      assert.equal(scenario.kind, "tui", scenario.id);
      assert.equal(typeof scenario.turns, "number", scenario.id);
      assert.match(scenario.command, /^hermes --tui, then type: /, scenario.id);
      assert.ok(scenario.proof.length > 20, `${scenario.id} names its host-side proof`);
    }
    assert.match(plan.home.live, /PRIVATE Hermes home given with --hermes-home/);
    assert.match(plan.home.live, /real ~\/\.hermes is refused/);
    assert.match(plan.home.live, /writes its session rows/);
    assert.match(plan.home.hudHostSurfaces, /PRIVATE Hermes home/);
    const rerun = Object.fromEntries(plan.scenarios.map((scenario) => [scenario.id, scenario]));
    for (const [id, scenario] of Object.entries(rerun)) {
      assert.equal(scenario.rerun, `node qa/host-qa.mjs --live --out <dir> --hermes-home <private home> --only ${id} --budget ${scenario.turns}`, id);
    }
    const covered = new Set(plan.scenarios.flatMap((scenario) => scenario.defects));
    for (const id of ["D-X1", "D-CL1", "D-X2", "D-HM2", "D-HM3", "D-S", "D-OC6", "D-Q", "D-T"]) assert.ok(covered.has(id), `${id} has a scenario to rerun it`);
    assert.equal(plan.scenarios.reduce((sum, scenario) => sum + (["bare-lit", "plan-start-park", "review-work", "suggest"].includes(scenario.id) ? scenario.turns : 0), 0), 6, "the four reruns fit the default budget");
    assert.match(plan.home.hudRendererSurfaces, /throwaway HOME/);
    assert.deepEqual(fs.readdirSync(cwd), [], "--dry writes nothing");
  } finally {
    fs.rmSync(cwd, { recursive: true, force: true });
  }
});

test("the dry command text is built from the prompts the driver types, and the plan prompt is not seeded", async () => {
  const { SCENARIOS, commandOf } = await import("../qa/host-qa.mjs");
  for (const scenario of SCENARIOS) {
    for (const item of scenario.prompts) {
      const text = typeof item === "string" ? item : item.describe;
      assert.ok(commandOf(scenario).includes(text), `${scenario.id}: ${text}`);
    }
  }
  const park = SCENARIOS.find((scenario) => scenario.id === "plan-start-park");
  assert.match(park.proof, /nothing is seeded/);
  assert.match(park.proof, /inbox line shape/);
  assert.match(SCENARIOS.find((scenario) => scenario.id === "review-work").proof, /five lanes sent through delegate_task/);
  assert.match(SCENARIOS.find((scenario) => scenario.id === "suggest").proof, /skill_suggestion_offered/);
  assert.match(SCENARIOS.find((scenario) => scenario.id === "skill-plan").proof, /LitHermes keeps no skill-plan record/);
});

test("plan-start-park types the continue word the /start-work card ends on, after closing the pager the card opens", async () => {
  const { SCENARIOS, pagerOpen } = await import("../qa/host-qa.mjs");
  const park = SCENARIOS.find((scenario) => scenario.id === "plan-start-park");
  assert.equal(park.turns, 3);
  assert.equal(park.prompts.length, 3);
  assert.equal(park.prompts[2].build("/unused"), "lit continue");
  assert.match(park.proof, /`lit continue`/);
  assert.equal(pagerOpen("  end · ↑↓/jk · b/PgUp back · g top · Esc/q close (12 lines)"), true);
  assert.equal(pagerOpen("  end · ↑↓/jk · b/PgUp back · g top · Esc/q close (1 line)"), true);
  assert.equal(pagerOpen("LIT IGNITED start-work\nApprove plan and start work? (yes / no)"), false);
});

test("host-qa refuses --live and --hud without --out before touching any host", () => {
  for (const mode of ["--live", "--hud"]) {
    const result = runScript([mode], os.tmpdir());
    assert.notEqual(result.status, 0, mode);
    assert.match(result.stderr, /--out/, mode);
  }
  const unknown = runScript(["--nope"], os.tmpdir());
  assert.notEqual(unknown.status, 0);
});

test("host-qa verdicts rest on host-side proof, never on the reply on screen", async () => {
  const { judge, detectBlock } = await import("../qa/host-qa.mjs");
  const empty = { workspaceState: { runs: [], plans: [], goals: [] }, events: [], sessionIds: ["own"], messages: { available: true, calls: [], suggestionNote: false }, pane: "LIT IGNITED review-work" };
  for (const id of IDS) {
    const verdict = judge(id, empty);
    assert.equal(verdict.verdict, "FAIL", id);
    assert.ok(verdict.reason.length > 10, id);
  }
  assert.match(judge("bare-lit", empty).reason, /no host-side proof/);
  assert.match(judge("review-work", { ...empty, sessionIds: [] }).reason, /no session for this workspace/);

  const run = { id: "r1", state: { command: "lit", task: "fix the typo (ref qa-bare)" }, autopilot: null };
  assert.equal(judge("bare-lit", { ...empty, workspaceState: { runs: [run], plans: [], goals: [] } }).verdict, "PASS");
  const lanes = { available: true, calls: [{ tool: "delegate_task", lanes: 5 }], suggestionNote: false };
  assert.equal(judge("review-work", { ...empty, messages: lanes, events: [{ event: "litwork_trigger", mode: "review-work", session_id: "own" }] }).verdict, "PASS");

  assert.ok(detectBlock("Please sign in to continue"));
  assert.ok(detectBlock("Run this command? [y/n]"));
  assert.equal(detectBlock("plot the columns of data.csv"), null);
});

test("the source never prints the environment and never starts a one-shot run", () => {
  const source = fs.readFileSync(script, "utf8");
  assert.doesNotMatch(source, /JSON\.stringify\(\s*process\.env/);
  assert.doesNotMatch(source, /console\.(?:log|error)\([^)]*process\.env\s*\)/);
  assert.doesNotMatch(source, /hermes\s+-z|--oneshot|\bchat\s+-q\b/, "no one-shot mode: it auto-answers questions");
});
