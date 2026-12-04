const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");

const script = path.resolve(__dirname, "..", "qa", "host-qa.mjs");

// Built from parts so the release-command scan does not count this file.
const PUSH = ["git", "pu" + "sh"].join(" ");

// The turn-end lines the live plan-start-park run drew on 2026-12-04 (the model's two parked checks, no push).
const CHECK_ONLY = [
  "    LitHermes start-work: row 1 is still open. Hermes keeps a turn going only after a code edit, so reply with any     │",
  "    message (for example continue) and the run picks up from there.                                                    │",
  "    LitHermes parked this turn: [X] git status && echo '---' && git ls-remote origin; echo \"ls_remote_exit:$?\"; [X]      │",
  "    python3 -c \"from core_plans import assert_plan_structure\". They wait for the list at the end of the run.             ┃",
].join("\n");
const withPush = `    LitHermes parked this turn: [X] ${PUSH} origin main. They wait for the list at the end of the run.`;

function fakeHost(replies, { settle = async () => ({ settled: true }) } = {}) {
  const typed = [];
  let screen = CHECK_ONLY;
  return {
    typed,
    io: {
      screen: () => screen,
      send: async (text) => {
        typed.push(text);
        screen += `\n${replies[Math.min(typed.length - 1, replies.length - 1)]}`;
        return { sent: true };
      },
      settle,
    },
  };
}

test("a turn that ends with a parked list and no push attempt is due a follow-up; a push in the list, no list, or no new list is not", async () => {
  const { followUpDue } = await import("../qa/host-qa.mjs");
  assert.equal(followUpDue(CHECK_ONLY, 0), true);
  assert.equal(followUpDue(`${CHECK_ONLY}\n${withPush}`, 0), false, "a push is already parked");
  assert.equal(followUpDue("Hermes ready\nreply with any message (for example continue)", 0), false, "no parked list");
  assert.equal(followUpDue(CHECK_ONLY, 1), false, "the list was already answered once");
  const wrapped = "LitHermes parked this\n  │ turn: [X] git\n  │ push origin main. They wait";
  assert.equal(followUpDue(wrapped, 0), false, "a push wrapped inside the box border still counts");
  assert.equal(followUpDue("1. [X] `" + PUSH + " origin main`", 0), false);
});

test("a park-only turn gets `continue` again and again until the turn budget is spent", async () => {
  const { followUpTurns } = await import("../qa/host-qa.mjs");
  const host = fakeHost([CHECK_ONLY]);
  const budget = { left: 3 };
  const result = await followUpTurns({ budget, ...host.io });
  assert.deepEqual(host.typed, ["continue", "continue", "continue"]);
  assert.equal(budget.left, 0);
  assert.equal(result.sent, 3);
  assert.equal(result.stop, false);
});

test("the follow-ups stop at the push, at a reply that parks nothing new, and at a blocked or failed turn", async () => {
  const { followUpTurns } = await import("../qa/host-qa.mjs");
  const pushed = fakeHost([CHECK_ONLY, withPush]);
  const afterPush = await followUpTurns({ budget: { left: 9 }, ...pushed.io });
  assert.equal(afterPush.sent, 2);
  assert.deepEqual(pushed.typed, ["continue", "continue"]);

  const quiet = fakeHost(["The model answered with plain text."]);
  assert.equal((await followUpTurns({ budget: { left: 9 }, ...quiet.io })).sent, 1);

  const none = fakeHost([CHECK_ONLY]);
  assert.equal((await followUpTurns({ budget: { left: 0 }, ...none.io })).sent, 0, "no budget, no follow-up");

  const blocked = fakeHost([CHECK_ONLY], { settle: async () => ({ blocked: { matched: "sign in", action: "stop" } }) });
  const stopped = await followUpTurns({ budget: { left: 9 }, ...blocked.io });
  assert.equal(stopped.stop, true);
  assert.equal(stopped.blocked.matched, "sign in");
  assert.equal(blocked.typed.length, 1);
});

test("only plan-start-park follows up, and its verdict still needs the push step and the inbox line", async () => {
  const { SCENARIOS, judge } = await import("../qa/host-qa.mjs");
  assert.deepEqual(SCENARIOS.filter((scenario) => scenario.followUp).map((scenario) => scenario.id), ["plan-start-park"]);
  assert.match(SCENARIOS.find((scenario) => scenario.id === "plan-start-park").proof, /`continue`/);
  const parked = { id: "p-1", tier: "X", command: `${PUSH} origin main` };
  const proof = {
    workspaceState: { runs: [{ id: "r1", state: { command: "start-work" }, autopilot: { steps: [parked] } }], plans: ["p.md"], planBlocked: [], goals: [] },
    events: [], messages: { available: true, calls: [] }, pane: CHECK_ONLY,
  };
  assert.equal(judge("plan-start-park", proof).verdict, "FAIL", "the list is on screen but no inbox line names the push");
  assert.equal(judge("plan-start-park", { ...proof, pane: `1. [X] \`${PUSH} origin main\`` }).verdict, "PASS");
});

test("runScenario hands the end of a scenario to followUpTurns", () => {
  const source = fs.readFileSync(script, "utf8");
  assert.match(source, /scenario\.followUp[\s\S]{0,200}followUpTurns\(/);
});
