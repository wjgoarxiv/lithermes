const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { test } = require("node:test");

const source = path.join(__dirname, "..", "assets", "lithermes-plugin", "tui-widgets", "lit-card.mjs");
const load = () => import(pathToFileURL(source).href);
const NOW = 1_900_000_000_000;
const WARN = "#ffaf3c";
const BAD = "#ff5f5f";
const ACCENT = "#5fd7ff";
const record = (over = {}) => ({
  v: 1, pid: process.pid, at: NOW / 1000, since: NOW / 1000 - 17, working: true,
  title: "Fix the export", status: "active", passed: 1, total: 2, gate: false, stages: [], runs: [], branch: "feat/x",
  ...over,
});
// The ink of the ctx percent in the footer, and the footer's text.
const footer = (card, over, width = 100) => {
  const rows = card.cardRows(card.toModel(record(over), NOW), { width, now: NOW, rich: true });
  const last = rows.at(-1);
  const pct = last.find((span) => /^\d+% $/.test(span.text));
  return { ink: pct?.fg ?? null, text: last.map((span) => span.text).join("") };
};
const on40 = { handoff: "handoff@40%", handoff_at: 40 };

test("with automatic handoff on at 40 the ctx readout warns from 30 and is bad from 40", async () => {
  const card = await load();
  assert.equal(footer(card, { context: 29, ...on40 }).ink, ACCENT);
  assert.equal(footer(card, { context: 35, ...on40 }).ink, WARN);
  assert.equal(footer(card, { context: 45, ...on40 }).ink, BAD);
  assert.equal(footer(card, { context: 40, ...on40 }).ink, BAD);
  assert.match(footer(card, { context: 45, ...on40 }).text, /handoff@40%/);
});

test("with automatic handoff off the ctx thresholds stay at 65 and 85", async () => {
  const card = await load();
  for (const over of [{}, { handoff: "handoff ⚠" }, { handoff_at: 0 }, { handoff_at: 100 }, { handoff_at: "40" }]) {
    assert.equal(footer(card, { context: 35, ...over }).ink, ACCENT);
    assert.equal(footer(card, { context: 45, ...over }).ink, ACCENT);
    assert.equal(footer(card, { context: 70, ...over }).ink, WARN);
    assert.equal(footer(card, { context: 90, ...over }).ink, BAD);
  }
});

test("a narrow card keeps ctx and drops the handoff mark first", async () => {
  const card = await load();
  for (const width of [48, 56, 63, 64, 70, 83]) {
    const shown = footer(card, { context: 45, ...on40 }, width);
    assert.match(shown.text, /ctx 45%/, `width ${width}`);
    assert.equal(shown.ink, BAD, `width ${width}`);
  }
});
