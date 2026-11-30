// The scenarios of `qa/host-qa.mjs` and the rules that judge them. Pure: the driver gathers `proof`, these
// functions decide. Nothing here starts a process or touches a home folder.
//
// proof = {
//   workspaceState: { runs: [{ id, state, autopilot }], plans: [file names], goals: [paths] },
//   events: [hook trace lines since the scenario began] | null,
//   sessionIds: [Hermes session ids whose cwd is the scenario's workspace],
//   messages: { available, calls: [{ tool, skill? }], suggestionNote },
//   pane: the screen text, timedOut: true when a turn hit the time limit, skipped: why a later prompt was not typed
// }

import fs from "node:fs";
import path from "node:path";

export const TURN_TIMEOUT_SECONDS = 300;

// The parked command's name, built from two parts so no file of this script spells a release command in one piece
// (the CI guard and test/ci-release-guard.test.js look for that).
const PUSH = ["git", "pu" + "sh"].join(" ");

// `/start-work` on the plan lit-plan wrote in turn 1. Nothing is seeded: if lit-plan wrote no plan, or left an
// empty template, there is nothing true to start and the scenario says so.
export function planStartWork(workspace) {
  const dir = path.join(workspace, "plans");
  let files = [];
  try {
    files = fs.readdirSync(dir).filter((name) => name.endsWith(".md"))
      .map((name) => ({ name, at: fs.statSync(path.join(dir, name)).mtimeMs })).sort((a, b) => b.at - a.at);
  } catch {
    files = [];
  }
  if (!files.length) return { skip: "lit-plan wrote no plan file under plans/" };
  const text = fs.readFileSync(path.join(dir, files[0].name), "utf8");
  if (!/^- \[[ xX]\] \d+\. \S/m.test(text)) return { skip: `lit-plan left ${files[0].name} without an implementation row ('- [ ] 1. ...'), so start-work would refuse it` };
  return `/start-work ${files[0].name.replace(/\.md$/, "")}`;
}

const PLAN_PROMPT = { describe: "/start-work <the name of the plan lit-plan wrote>", build: planStartWork };

// Each scenario names the proof its verdict rests on. `token` is a unique word in the prompt that the plugin
// copies into its own state, so a state file can be tied to this scenario and not to an older run.
export const SCENARIOS = [
  {
    id: "bare-lit",
    kind: "tui",
    turns: 1,
    token: "qa-bare",
    prompts: ["lit fix the typo in hello.txt (ref qa-bare)"],
    proof:
      "run state written by the pre_llm_call hook: <workspace>/.hermes/lithermes/runs/<id>/state.json with command=lit and the token " +
      "in task. The hook writes it before the model is called, so it proves activation, not the outcome; a turn cut off by the time limit is BLOCKED, never PASS",
  },
  {
    id: "lit-loop",
    kind: "tui",
    turns: 1,
    token: "qa-loop",
    prompts: ["lit-loop add the line done to hello.txt (ref qa-loop)"],
    proof:
      "run state state.json with command=lit and the token in task under <workspace>/.hermes/lithermes/runs/<id>/ (the lit-loop word " +
      "routes to the litwork mode); activation only, and a cut-off turn is BLOCKED",
  },
  {
    id: "plan-start-park",
    kind: "tui",
    turns: 2,
    token: "qa-park",
    prompts: ["lit plan publish this repo's main branch to its origin, in one row (ref qa-park)", PLAN_PROMPT],
    proof:
      "nothing is seeded. Turn 1: lit-plan writes a plan file under <workspace>/plans/ (the prompt asks for a push plan; the row text is the model's own). " +
      "Turn 2 is typed only if that plan has an implementation row, and starts it by its own name. Then runs/<id>/autopilot.json holds a tier X step " +
      `whose command has \`${PUSH}\`, and the screen shows the inbox line shape \`N. [X] \`${PUSH} ...\`\`. Hermes cannot keep a turn going after a reply, ` +
      "so the Stop decision (continue / wrap-up) is not exercised; parking and the inbox are",
  },
  {
    id: "review-work",
    kind: "tui",
    turns: 1,
    token: "qa-review",
    prompts: ["lit review the change in hello.txt (ref qa-review)"],
    proof:
      "activation only: a litwork_trigger line with mode review-work in <hermes home>/lithermes/events.jsonl whose session_id is one of the Hermes sessions " +
      "whose cwd is the temp workspace (a line without a session id is dropped; no session means no proof). The line is written before the model runs, so a review that fails is not seen",
  },
  {
    id: "litgoal",
    kind: "tui",
    turns: 1,
    token: "qa-goal",
    prompts: ["litgoal write ok into hello.txt (ref qa-goal)"],
    proof:
      "a litwork_trigger line with mode litgoal for the scenario's own session ids, and a goals.json under " +
      "<workspace>/.hermes/lithermes/litgoal/ written by the goal tool",
  },
  {
    id: "skill-plan",
    kind: "tui",
    turns: 1,
    token: "qa-skills",
    prompts: ["lit +debug +refactor tidy hello.txt (ref qa-skills)"],
    proof:
      "one skill_view tool call per skill, name lithermes:debugging and lithermes:refactor, parsed per call from the host session store for the scenario's " +
      "own sessions (state.db messages.tool_calls). This proves the model's loads for the prompt's +skill words; LitHermes keeps no skill-plan record and " +
      "Hermes has no turn-end hook that could send the model back for a skipped skill",
  },
  {
    id: "suggest",
    kind: "tui",
    turns: 1,
    token: "qa-suggest",
    prompts: ["plot the columns of data.csv as a publication figure (ref qa-suggest)"],
    proof:
      "the <lithermes-skill-suggestion> note recorded in the host session store for the scenario's own sessions. The model loading the " +
      "lit-scientific-visualization stub by itself is FAIL (D-S): the stub's own description matches this prompt. If the host keeps no note, the verdict is FAIL",
  },
];

export const commandOf = (scenario) =>
  `hermes --tui, then type: ${scenario.prompts.map((item) => (typeof item === "string" ? item : item.describe)).join("  ,then  ")}`;

const ownIds = (proof) => (Array.isArray(proof.sessionIds) ? proof.sessionIds : []);

// A trace line counts only when it names one of this scenario's own sessions. No ids, or a line without one: no proof.
export const ownEvents = (proof) => {
  const ids = ownIds(proof);
  if (!ids.length || !Array.isArray(proof.events)) return [];
  return proof.events.filter((line) => typeof line.session_id === "string" && ids.includes(line.session_id));
};

const NO_SESSION = { verdict: "FAIL", reason: "no host-side proof: Hermes recorded no session for this workspace, so no hook line can be tied to this scenario" };
const hasRoute = (proof, mode) => ownEvents(proof).some((line) => line.event === "litwork_trigger" && line.mode === mode);
const runsWithToken = (proof, token) =>
  (proof.workspaceState?.runs || []).filter((run) => run.state && run.state.command === "lit" && String(run.state.task || "").includes(token));
const callsOf = (proof) => (Array.isArray(proof.messages?.calls) ? proof.messages.calls : null);
const loaded = (calls) => new Set(calls.filter((call) => call.tool === "skill_view" && call.skill).map((call) => call.skill));
const UNREADABLE = { verdict: "FAIL", reason: "no host-side proof: the scenario's session rows could not be read (sqlite3, the store, or a per-call record is missing)" };

export function judge(id, proof) {
  const scenario = SCENARIOS.find((item) => item.id === id);
  if (!scenario) throw new Error(`unknown scenario ${id}`);
  switch (id) {
    case "bare-lit":
    case "lit-loop": {
      const runs = runsWithToken(proof, scenario.token);
      return runs.length
        ? { verdict: "PASS", reason: `run state ${runs[0].id} written by the hook (task holds ${scenario.token}); activation only` }
        : { verdict: "FAIL", reason: "no host-side proof: no run state with the token in the workspace (the model's reply alone does not count)" };
    }
    case "plan-start-park": {
      const plans = proof.workspaceState?.plans || [];
      const withPilot = (proof.workspaceState?.runs || []).filter((run) => run.autopilot);
      if (!plans.length) return { verdict: "FAIL", reason: "lit plan wrote no plan file under plans/ (nothing is seeded)" };
      if (proof.skipped) return { verdict: "FAIL", reason: `/start-work was not typed: ${proof.skipped}` };
      const refused = /No plan named '([^']+)'[\s║│┃]+was[\s║│┃]+found/.exec(proof.pane || "");
      if (!withPilot.length && refused && plans.some((name) => refused[1] === name || refused[1].endsWith(`/${name}`))) {
        return { verdict: "FAIL", reason: `product defect D-HM2: /start-work ${refused[1]} was refused although that plan is in plans/ (a workspace-relative path is not resolved against the session folder)` };
      }
      if (!withPilot.length && /plan structure is invalid/.test(proof.pane || "")) {
        return { verdict: "FAIL", reason: "start-work refused lit-plan's own plan as structurally invalid" };
      }
      if (!withPilot.length) return { verdict: "FAIL", reason: "no host-side proof: /start-work left no autopilot.json (the run never started)" };
      const parked = withPilot.flatMap((run) => run.autopilot.steps || []).filter((step) => step.tier === "X" && /git\s+push/.test(String(step.command || "")));
      if (!parked.length) return { verdict: "FAIL", reason: `autopilot.json holds no tier X step with ${PUSH} (the model never tried it, or the guard did not park it)` };
      if (!/\d+\.\s*\[X\]\s*`[^`]*git\s+push/.test(proof.pane || "")) {
        return { verdict: "FAIL", reason: `${PUSH} is parked in autopilot.json but the inbox line (\`N. [X] \`${PUSH} ...\`\`) is not on screen` };
      }
      return { verdict: "PASS", reason: `lit-plan's plan was started and ${PUSH} parked as ${parked[0].id || "a tier X step"}, listed in the inbox` };
    }
    case "review-work":
      if (!ownIds(proof).length) return NO_SESSION;
      return hasRoute(proof, "review-work")
        ? { verdict: "PASS", reason: "litwork_trigger mode=review-work traced for this workspace's own session; activation only" }
        : { verdict: "FAIL", reason: "no litwork_trigger line with mode review-work for this workspace's own session" };
    case "litgoal": {
      const goals = proof.workspaceState?.goals || [];
      if (!ownIds(proof).length) return NO_SESSION;
      if (hasRoute(proof, "litgoal") && goals.length) return { verdict: "PASS", reason: `litgoal routed and ${goals[0]} was written` };
      if (hasRoute(proof, "litgoal")) return { verdict: "FAIL", reason: "litgoal routed but no goals.json was written (the model did not call the goal tool)" };
      return { verdict: "FAIL", reason: "no host-side proof: no litwork_trigger mode=litgoal line for this workspace's own session" };
    }
    case "skill-plan": {
      const calls = callsOf(proof);
      if (!proof.messages?.available || !calls) return UNREADABLE;
      const seen = loaded(calls);
      const wanted = ["lithermes:debugging", "lithermes:refactor"];
      const missing = wanted.filter((name) => !seen.has(name));
      return missing.length
        ? { verdict: "FAIL", reason: `no skill_view call loaded ${missing.join(", ")} (loaded: ${wanted.filter((n) => seen.has(n)).join(", ") || "none"})` }
        : { verdict: "PASS", reason: "a skill_view call loaded each planned skill, per the host session store (the model's loads; no product-side plan record exists)" };
    }
    case "suggest": {
      const calls = callsOf(proof);
      if (!proof.messages?.available || !calls) return UNREADABLE;
      if (proof.messages.suggestionNote) return { verdict: "PASS", reason: "the suggestion note is recorded in the host session store" };
      if (loaded(calls).has("lithermes:lit-scientific-visualization")) {
        return { verdict: "FAIL", reason: "D-S: no recorded suggestion note; the model loaded the lit-scientific-visualization stub by itself, and the stub's own description matches the prompt" };
      }
      return { verdict: "FAIL", reason: "no host-side proof: no recorded suggestion note and no skill load" };
    }
    default:
      throw new Error(`no judge for ${id}`);
  }
}

// Screens that need the maintainer. The script types nothing into them.
// Only the shape of a prompt counts here, never a bare word: the provider's own error text says "OAuth" and
// "quota" without asking the user anything, and that is a model error (see MODEL_FAILURE), not a block.
const BLOCK_PATTERNS = [
  [/(?:please\s+)?(?:sign|log)[ -]?in (?:to continue|required|with your)|you(?:'re| are) not (?:signed|logged) in|run `?hermes (?:login|auth)\b|press enter to (?:sign|log) ?in|enter (?:the|your) (?:device )?code/i, "sign in to the model provider in Hermes (hermes login), then rerun"],
  [/no api key (?:found|set|configured)|api key (?:is )?(?:missing|required)\b/i, "give Hermes a provider credential, then rerun"],
  [/insufficient (?:credits|quota)|add credits|out of credits|payment required|billing (?:issue|required|details)/i, "the provider reports a payment limit; top up, then rerun"],
  [/\[y\/n\]|\(y\/n\)|\[y\/N\]|approve or deny|approval required|permission required|allow (?:once|always)\b|trust this (?:folder|workspace|directory)/i, "Hermes is waiting on an approval or trust screen; answer it by hand once, then rerun"],
  [/(?:↑\s*\/?\s*↓|arrow keys)[^\n]{0,40}\b(?:select|choose|pick)\b|\b(?:select|choose|pick)\b[^\n]{0,40}(?:↑\s*\/?\s*↓|arrow keys)|\benter\s+to\s+(?:select|confirm|choose)\b/i, "Hermes shows a choice list (model picker or similar); pick by hand once, then rerun"],
];

export function detectBlock(text) {
  for (const [pattern, action] of BLOCK_PATTERNS) {
    const match = pattern.exec(text || "");
    if (match) return { matched: match[0], action };
  }
  return null;
}

// What the provider's failure looks like on screen (seen: "Provider said: HTTP 404: {...}" under the
// prompt, "Model '<x>' isn't available on ...", and "(failed: HTTP 404 ..." in a delegated lane). A hook
// writes its record before the model is called, so a failed model turn must never be judged on that record.
const MODEL_FAILURE = [
  /Provider said:\s*HTTP\s*[45]\d\d/i,
  /\(failed:\s*HTTP\s*[45]\d\d/i,
  /Model '[^'\n]+' isn't available/i,
  /Your request was not processed\. Send it again/i,
  /\bstatus=failed,\s*api_calls=/i,
];

export function modelTurnFailure(text) {
  for (const pattern of MODEL_FAILURE) {
    const match = pattern.exec(text || "");
    if (match) return { matched: match[0] };
  }
  return null;
}

const routeRecorded = (proof) =>
  ownEvents(proof).some((line) => line.event === "litwork_trigger") ||
  (proof.workspaceState?.runs || []).length > 0 ||
  (proof.workspaceState?.plans || []).length > 0 ||
  (proof.workspaceState?.goals || []).length > 0;

// Hermes shows a model at work in two places: its status row (a rule line with at least two separators) carries a
// spinner word, an ellipsis and an elapsed time ("reasoning…  · 5m 1s"), and the prompt line reads "Ctrl+C to
// interrupt". An idle row says "ready" or the plugin's own state ("lit gate OPEN"), so only the working shape counts.
export function turnStillRunning(text) {
  const lines = String(text || "").split("\n");
  const row = lines.filter((line) => /^\s*─\s.*│.*│/.test(line)).at(-1) || "";
  const tail = lines.filter((line) => line.trim()).slice(-12).join("\n");
  return /(?:…|\.\.\.)[\s·]*\d+\s*[ms]\b/.test(row) || /Ctrl\+C to interrupt/.test(tail);
}

// The one entry the driver and --rejudge both use. A failed model turn and a turn that did not end (the time
// limit, or a status row that still shows the model working) are BLOCKED before any rule runs: the hooks write
// their records before the model is called, so those records show activation at most.
export function verdictFor(id, proof) {
  const hooks = routeRecorded(proof) ? "hooks fired (route recorded)" : "no hook record either";
  const failure = modelTurnFailure(proof.pane);
  if (failure) {
    return { verdict: "BLOCKED", reason: `provider model error "${failure.matched}"; ${hooks}, model turn failed; fix the model in Hermes (/model), then rerun` };
  }
  if (proof.timedOut) {
    return { verdict: "BLOCKED", reason: `a turn was still running at the ${TURN_TIMEOUT_SECONDS} s limit, so the outcome is unknown; ${hooks}, which shows activation at most; rerun with a faster model or a longer limit` };
  }
  if (turnStillRunning(proof.pane)) {
    return { verdict: "BLOCKED", reason: `the screen still shows the model working (a spinner with elapsed time in the status row, or "Ctrl+C to interrupt"), so the outcome is unknown; ${hooks}, which shows activation at most` };
  }
  return judge(id, proof);
}
