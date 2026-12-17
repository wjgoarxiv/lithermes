const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { test } = require("node:test");

const source = path.join(__dirname, "..", "assets", "lithermes-plugin", "tui-widgets", "lit-card.mjs");
const load = () => import(pathToFileURL(source).href);
const NOW = 1_900_000_000_000;
const text = (rows) => rows.map((row) => row.map((span) => span.text).join("")).join("\n");
const record = (over = {}) => ({
  v: 1, pid: process.pid, at: NOW / 1000, since: NOW / 1000 - 17, working: true,
  title: "Fix the export", status: "active", passed: 1, total: 2, gate: false, stages: [], runs: [],
  ...over,
});

test("the card shows the turn, the wait, the quiet row, the chip and the handoff mark", async () => {
  const card = await load();
  const model = card.toModel(record({
    turn: "turn +1.7k · cache 91%",
    wait: "2 parked",
    handoff: "handoff@60%",
    restart: "restart to 9.9.9",
    model: "gpt-6.3",
    window: "1m",
    limits: "5h 20% · 1w 60%",
    run_out: "runs out in ~1h",
    prompt: "plot the curve",
    spinner: "lit-loop 2/5",
    lanes: [{ name: "review", state: "running", since: NOW / 1000 - 800, touched: NOW / 1000 - 720, calls: 1 }],
    sessions: [{ name: "other", state: "running", kind: "session" }, { name: "asleep", state: "asleep" }],
  }), NOW);
  const drawn = text(card.cardRows(model, { width: 120, now: NOW, rich: true }));
  assert.match(drawn, /turn \+1\.7k/);
  assert.match(drawn, /2 parked/);
  assert.match(drawn, /quiet for 12m/);
  assert.match(drawn, /wake it\?/);
  assert.match(drawn, /restart to 9\.9\.9/);
  assert.match(drawn, /handoff@60%/);
  assert.match(drawn, /gpt-6\.3/);
  assert.match(drawn, /lit-loop 2\/5/);
  assert.match(drawn, /other running/);
  assert.doesNotMatch(drawn, /asleep/);
});

test("a fresh tool call clears the quiet mark", async () => {
  const card = await load();
  const model = card.toModel(record({
    lanes: [{ name: "review", state: "running", since: NOW / 1000 - 800, touched: NOW / 1000 - 20, calls: 2 }],
  }), NOW);
  const drawn = text(card.cardRows(model, { width: 120, now: NOW, rich: true }));
  assert.doesNotMatch(drawn, /quiet for/);
});

test("missing limits stay off the card", async () => {
  const card = await load();
  const model = card.toModel(record({ model: "gpt-6.3", window: "200k" }), NOW);
  const drawn = text(card.cardRows(model, { width: 120, now: NOW, rich: true }));
  assert.match(drawn, /200k/);
  assert.doesNotMatch(drawn, /5h /);
  assert.doesNotMatch(drawn, /runs out/);
});

test("a narrow card drops the prompt and the limits", async () => {
  const card = await load();
  assert.deepEqual(card.readoutsFor(60), ["context", "gate", "branch"]);
  const model = card.toModel(record({
    turn: "turn +950", prompt: "plot the curve", limits: "5h 20%", branch: "fix/totals", context: 40,
  }), NOW);
  const drawn = text(card.cardRows(model, { width: 60, now: NOW, rich: true }));
  assert.doesNotMatch(drawn, /plot the curve/);
  assert.doesNotMatch(drawn, /5h 20%/);
  assert.match(drawn, /fix\/totals/);
});

test("still keeps the themed plate and off draws neither plate nor motion", () => {
  const fs = require("node:fs");
  const pane = path.join(__dirname, "..", "assets", "lithermes-plugin", "desktop", "plugin.js");
  const src = fs.readFileSync(pane, "utf8");
  assert.match(src, /lithermes-plate/);
  assert.match(src, /motion \? ' lithermes-backdrop'/);
  assert.match(src, /lithermes-look-off/);
  assert.doesNotMatch(src, /look === 'still'[\s\S]{0,40}lithermes-look-off/);
});

test("colour depth 16 is forced and NO_COLOR stays plain", async () => {
  const card = await load();
  const rich = card.cardDepth({
    TERM: "xterm-256color", COLORTERM: "truecolor", LITHERMES_HUD_COLOR_DEPTH: "16", LANG: "en_US.UTF-8",
  }, "#e8e8e8");
  assert.equal(rich.depth, "16");
  const plain = card.cardDepth({
    TERM: "xterm-256color", COLORTERM: "truecolor", NO_COLOR: "1", LITHERMES_HUD_COLOR_DEPTH: "16", LANG: "en_US.UTF-8",
  }, "#e8e8e8");
  assert.equal(plain.depth, "plain");
  assert.equal(plain.rich, false);
});

test("an invalid depth word falls through to the legacy colour variable", async () => {
  const card = await load();
  const fallen = card.cardDepth({
    TERM: "xterm", LITHERMES_HUD_COLOR_DEPTH: "trucolor", LITHERMES_HUD_COLOR: "16", LANG: "en_US.UTF-8",
  }, "#e8e8e8");
  assert.equal(fallen.depth, "16");
  const unforced = card.cardDepth({
    TERM: "xterm", LITHERMES_HUD_COLOR_DEPTH: "deep", LANG: "en_US.UTF-8",
  }, "#e8e8e8");
  assert.equal(unforced.depth, "plain");
});
