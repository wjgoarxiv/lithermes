// LitHermes goal card for the Hermes Ink TUI (`hermes --tui`).
//
// The installer copies this file to <Hermes home>/tui-widgets/, where Hermes loads it. It shows the
// lit goal of the session this TUI is on: the stage map, the goal, the proof and the next step, with
// a half-sunk sun over a sea in the cells no text uses. It draws nothing (zero rows) until that
// session has a goal, and it never invents state: every word comes from the small file the LitHermes
// plugin writes at the start and end of a turn and when the goal's own files change (tui_card.py).
//
// While a turn runs the scene moves on one 250 ms timer (the host's floor for widgets). At rest there
// is no frame timer and the same picture stands still. File watches bring new state in, and a look at
// the files every ten seconds catches a change whose watch event was dropped.
// The scene is drawn on a truecolor terminal with a dark background only; elsewhere the card is plain
// text in a plain frame. `lithermes hud card still` holds it still, `lithermes hud card off` removes it.

import { createHash } from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

export const FRAME_MS = 250;
export const MIN_COLS = 48;
export const MIN_ROWS = 20;
export const COMPACT_MIN_COLS = 8;
export const COMPACT_MIN_ROWS = 6;
export const MAX_WIDTH = 100;
export const SUN_W = 18;
const IDLE_AFTER_MS = 10 * 60 * 1000; // At rest this long, the card says so.
const LOOK_MS = 10 * 1000; // How often the card checks its files in case a watch dropped an event.
const IDLE_HIDE_MS = 30 * 60 * 1000; // A card nobody came back to leaves the dock.
const WORK_STALE_MS = 30 * 60 * 1000; // A turn that stopped reporting no longer counts as working.
const MAX_BYTES = 16 * 1024;
const TEXT_MAX = 58;
const KEY = Symbol.for("lithermes.tui-card");

const FAINT = "#30363d";
const DIM = "#8b949e";
const WHITE = "#e6edf3";
const INK = "#16161e";
const ACCENT = "#5fd7ff";
const VIOLET = "#b48cff";
const PINK = "#ff2d95";
const TONES = { ok: "#6bdb8f", warn: "#ffaf3c", bad: "#ff5f5f", dim: DIM };
// The LIT brand pill's Tokyo Night stops: cyan, blue, magenta, red.
const BRAND = ["#7dcfff", "#7aa2f7", "#bb9af7", "#f7768e"];
const SEA = ["#f7768e", "#bb9af7", "#7aa2f7", "#7dcfff", "#3d59a1"];
const SUN_INK = [["#7dcfff", "#c0eeff"], ["#7aa2f7", "#b4c8ff"], ["#bb9af7", "#f7768e"]];
const SUN_DARK = "#1a1b26";
const STARS = [[0, -30], [1, -24], [0, -18], [1, -13], [0, -9], [1, -5], [0, 22], [1, 25], [0, 29], [1, 32], [0, 35]];
const STAGE_KEYS = ["plan", "runs", "review", "gate", "handoff"];
// The plugin's own version as the record carries it: a number with dots, never `unknown` or `0`.
const VERSION = /^\d+(?:\.\d+)+(?:[-+][0-9A-Za-z.-]+)?$/u;

// --- text -------------------------------------------------------------------------------------

const WIDE = /[⚡ᄀ-ᅟ⺀-〾ぁ-꓏가-힣豈-﫿︰-﹯＀-｠￠-￦\u{1f300}-\u{1faff}\u{20000}-\u{3fffd}]/u;
export const textWidth = (text) => [...text].reduce((sum, ch) => sum + (WIDE.test(ch) ? 2 : 1), 0);

// Stored text as one plain line: no control, format or combining characters (they have no width of
// their own) and no emoji, whose width terminals disagree on.
export const plainText = (value) => String(value ?? "").normalize("NFC")
  .replace(/[\p{Cc}\p{Cf}\p{Co}\p{Cs}\p{Zl}\p{Zp}\p{M}\p{Emoji_Presentation}\p{Extended_Pictographic}]/gu, " ")
  .replace(/\s+/gu, " ").trim();

const clip = (text, cells) => {
  if (textWidth(text) <= cells) return text;
  let out = "";
  for (const ch of text) {
    if (textWidth(out + ch) > cells - 1) break;
    out += ch;
  }
  return `${out}…`;
};

// --- colour -----------------------------------------------------------------------------------

const rgb = (hex) => [1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16));
const brightness = (hex) => rgb(hex).reduce((sum, value, i) => sum + value * [0.2126, 0.7152, 0.0722][i], 0);
const lerp = (a, b, k) => `#${rgb(a).map((from, i) => Math.round(from + (rgb(b)[i] - from) * k).toString(16).padStart(2, "0")).join("")}`;
// Eight steps between two colours, mixed once and kept: a frame mixes nothing twice and equal neighbours merge.
const mixes = new Map();
const mix = (a, b, k) => {
  const step = Math.max(0, Math.min(8, Math.round(k * 8)));
  const key = a + b + step;
  if (!mixes.has(key)) {
    if (mixes.size > 2000) mixes.clear();
    mixes.set(key, lerp(a, b, step / 8));
  }
  return mixes.get(key);
};
const ramp = (stops, k) => {
  const at = Math.min(stops.length - 1.001, Math.max(0, k) * (stops.length - 1));
  return mix(stops[Math.floor(at)], stops[Math.floor(at) + 1], at % 1);
};
// WCAG 2 contrast between two colours.
const luminance = (hex) => rgb(hex).reduce((sum, value, i) => {
  const c = value / 255;
  return sum + (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4) * [0.2126, 0.7152, 0.0722][i];
}, 0);
export const contrast = (a, b) => {
  const [high, low] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (high + 0.05) / (low + 0.05);
};
const hsl = (h, s, l) => {
  const a = s * Math.min(l, 1 - l);
  const f = (n) => { const k = (n + h / 30) % 12; return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))); };
  return `#${[f(0), f(8), f(4)].map((v) => v.toString(16).padStart(2, "0")).join("")}`;
};
const hueOf = (hex) => {
  const [x, y, z] = rgb(hex).map((v) => v / 255);
  const max = Math.max(x, y, z);
  const d = max - Math.min(x, y, z);
  if (d === 0) return 0;
  return ((max === x ? ((y - z) / d) % 6 : max === y ? (z - x) / d + 2 : (x - y) / d + 4) * 60 + 360) % 360;
};
// A brand letter's ink: its cell's own hue at saturation 0.95, lightness stepped down from 0.40 (0.48 for a
// dot) until it reads at 4.5:1 or better on that cell.
const inks = new Map();
export const toneInk = (bg, ch = "") => {
  const start = ch === "." ? 0.48 : 0.4;
  const key = bg + start;
  if (!inks.has(key)) {
    if (inks.size > 500) inks.clear();
    let found = "#000000";
    for (let step = 0; step <= 40; step += 1) {
      const ink = hsl(hueOf(bg), 0.95, Math.max(0, start - step * 0.01));
      if (contrast(ink, bg) >= 4.5) { found = ink; break; }
    }
    inks.set(key, found);
  }
  return inks.get(key);
};

// --- the scene --------------------------------------------------------------------------------

// The dome in eighth-blocks, a thin dark slit over the second row and a thicker one over the third.
const SUN_CELLS = [0, 1, 2].map((r) => Array.from({ length: SUN_W }, (_, x) => {
  const d = (x - (SUN_W - 1) / 2) / (SUN_W / 2);
  const fill = Math.max(0, Math.min(8, Math.round(Math.sqrt(1 - d * d) * 24) - (2 - r) * 8));
  if (fill === 0) return null;
  if (fill < 8) return { ch: "▁▂▃▄▅▆▇"[fill - 1] };
  return r === 0 ? { ch: "█" } : { ch: r === 1 ? "▇" : "▆", bg: SUN_DARK };
}));

const seaCell = (dx, s) => {
  const far = Math.abs(dx);
  const wave = Math.sin(far * 0.62 - s * 2.3) + 0.8 * Math.sin(dx * 0.31 + s * 1.1) + 0.6 * Math.sin(dx * 1.37 - s * 0.7);
  const level = wave * 0.62 + 1.05 - far / 34;
  if (level < 0.22) return null;
  return {
    ch: level > 1.0 ? "~" : level > 0.55 ? "-" : ".",
    fg: mix(FAINT, ramp(SEA, far / 52), Math.min(1, 0.18 + level * 0.55)),
    ...(level > 1.5 ? { bold: true } : {}),
  };
};

// One entry per cell; a wide character's second cell is null.
const toCells = (spans) => spans.flatMap(({ text, ...style }) => [...text].flatMap((ch) => (
  textWidth(ch) === 2 ? [{ ...style, ch }, null] : [{ ...style, ch }])));
const toSpans = (cells) => cells.filter(Boolean).reduce((out, { ch, fg, bg, bold }) => {
  const last = out.at(-1);
  // A space shows no ink, so it joins whatever stands before it on the same fill.
  if (last && last.bg === bg && (ch === " " || (last.fg === fg && Boolean(last.bold) === Boolean(bold)))) last.text += ch;
  else out.push({ text: ch, fg, bg, bold });
  return out;
}, []);

const free = (cell) => Boolean(cell) && cell.ch === " " && !cell.bg;
const clear = (grid, x, reach) => {
  for (let n = -reach; n <= reach; n += 1) if (grid[x + n] !== undefined && !free(grid[x + n])) return false;
  return true;
};

// Paints three rows of cells in place; `at` is the sun's first column and `t` the seconds the motion
// has run (null at rest). Returns whether the sun found room: without it nothing is painted.
export const paintScene = (grids, at, t) => {
  const s = t ?? 0;
  const roomy = at >= 2 && grids.every((grid) => grid.length >= at + SUN_W + 2 && grid.slice(at - 2, at + SUN_W + 2).every(free));
  if (!roomy) return false;
  const text = grids.map((grid) => [...grid]);
  for (const [r, dx] of STARS) {
    const x = at + dx;
    if (x < 0 || x >= grids[r].length || !clear(text[r], x, 3)) continue;
    const twinkle = 0.5 + 0.5 * Math.sin(s * 1.7 + dx * 2.1);
    grids[r][x] = { ch: twinkle > 0.85 ? "*" : twinkle > 0.45 ? "+" : ".", fg: mix(FAINT, dx % 2 ? "#bb9af7" : "#7dcfff", 0.35 + 0.65 * twinkle) };
  }
  const dash = t === null ? 9 : s % 9;
  if (dash < 1.1) {
    const head = Math.round(at + SUN_W + 22 - (dash / 1.1) * 34);
    ["*", "-", "-", "."].forEach((ch, i) => {
      const x = head + i;
      if (x >= 0 && x < grids[0].length && clear(text[0], x, 3)) grids[0][x] = { ch, fg: mix("#c0caf5", "#7aa2f7", i / 3), bold: i === 0 };
    });
  }
  const mid = at + SUN_W / 2 - 0.5;
  for (let x = 0; x < grids[2].length; x += 1) {
    const cell = clear(text[2], x, 3) ? seaCell(x - mid, s) : null;
    if (cell) grids[2][x] = cell;
  }
  SUN_CELLS.forEach((line, r) => line.forEach((cell, x) => {
    if (!cell) return;
    const heat = t === null ? 0.25 : 0.5 + 0.5 * Math.sin(s * 2.1 + r * 1.5 + 0.55 * Math.sin(x * 0.8 + s * 1.6));
    grids[r][at + x] = { ...cell, fg: mix(SUN_INK[r][0], SUN_INK[r][1], heat) };
  }));
  return true;
};

// --- the card ---------------------------------------------------------------------------------

const clock = (ms) => {
  const total = Math.max(0, Math.floor(ms / 1000));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
};
// Bold letters on a gradient; `tone` (the brand pill) inks each letter in its own cell's hue.
const pill = (text, stops, caps, tone = false) => {
  const chars = [...text];
  const at = (i) => ramp(stops, chars.length < 2 ? 0 : i / (chars.length - 1));
  const body = chars.map((ch, i) => ({ text: ch, fg: tone ? toneInk(at(i), ch) : INK, bg: at(i), bold: true }));
  return caps
    ? [{ text: "", fg: at(0) }, ...body, { text: "", fg: at(chars.length - 1) }]
    : [{ text: " ", bg: at(0) }, ...body, { text: " ", bg: at(chars.length - 1) }];
};

// The fire words of the LIT skins (src/lib/skins.js; a test keeps the two lists equal).
export const FIRE_WORDS = Object.freeze([
  "IGNITING", "KINDLING", "SPARKING", "SMOLDERING", "BLAZING", "BURNING", "COMBUSTING", "FLARING", "FLAMING", "FLICKERING",
  "STOKING", "GLOWING", "CRACKLING", "SCORCHING", "SEARING", "CHARRING", "TORCHING", "ROASTING", "INCINERATING", "PREHEATING",
  "SUPERHEATING", "AUTOIGNITING", "DEFLAGRATING", "OXIDIZING", "PYROLYZING", "CATCHING FIRE", "FANNING THE FLAMES",
  "FEEDING THE FIRE", "STRIKING A MATCH", "LIGHTING THE FUSE", "RAKING THE EMBERS", "BURNING BRIGHT",
]);
const WORK = "WORK ●";
// The general word as a fire word that fits `room` cells, a new one every ten seconds. It is picked when the card
// draws anyway, so a card that does not move keeps its word until the next change. Every other state stays.
const fireWord = (state, model, now, room) => {
  if (state !== WORK || model.stages.some((stage) => stage.state === "active")) return state;
  const fitting = FIRE_WORDS.filter((word) => word.length + 2 <= room);
  return fitting.length ? `${fitting[Math.floor(now / 10000) % fitting.length]} ●` : state;
};

// The stage map of a plain card keeps as many stages as fit, always with the current one.
const plainMap = (model, width) => {
  const draw = (stages, rail) => stages.map((stage, i) => {
    const join = i === 0 ? "" : rail ? (stage.state === "todo" ? " ── " : " ━━ ") : " ";
    return join + (stage.state === "active" ? `[${stage.key}]` : `${stage.key} ${stage.state === "done" ? "✓" : "·"}`);
  }).join("");
  const active = model.stages.filter((stage) => stage.state === "active");
  const text = [draw(model.stages, true), draw(model.stages, false), draw(active, false)].find((row) => textWidth(row) <= width) ?? "";
  return text ? [{ text, bold: false }] : [];
};

const size = (spans) => spans.reduce((sum, part) => sum + textWidth(part.text), 0);
const fit = (spans, width) => {
  const cells = toCells(spans);
  if (cells.length > width) {
    cells.length = width;
    if (cells.at(-1) && textWidth(cells.at(-1).ch) === 2) cells[width - 1] = { ch: " " };
  }
  while (cells.length < width) cells.push({ ch: " " });
  return cells;
};

// No colour: the same words in a plain frame, six rows.
const plainRows = (model, { width, t, now, fire }) => {
  const inner = width - 4;
  const running = t !== null && model.since ? clock(now - model.since) : "";
  const map = fit(plainMap(model, inner - (running ? running.length + 2 : 0)), inner);
  [...running].forEach((ch, i) => { map[inner - running.length + i] = { ch }; });
  const reach = Math.min(TEXT_MAX, inner);
  const line = (label, text) => fit([{ text: label + clip(text, reach - label.length) }], inner);
  const lit = model.total > 0 ? Math.round((model.passed / model.total) * 8) : 0;
  const runs = model.runs.length ? model.runs.map((run) => ` ${run.text}`).join("") : " · no signed runs yet";
  const proof = `proof ${"#".repeat(lit)}${"-".repeat(8 - lit)} ${model.passed}/${model.total} criteria${runs}`;
  const frame = (bottom, left, right) => {
    const cells = Array.from({ length: width }, () => ({ ch: "─" }));
    cells[0].ch = bottom ? "╰" : "╭";
    cells[width - 1].ch = bottom ? "╯" : "╮";
    const put = (spans, from) => toCells([{ text: " " }, ...spans, { text: " " }]).forEach((cell, i) => { cells[from + i] = cell; });
    put(left, 2);
    if (right.length && 2 + size(left) + 2 + size(right) + 2 + 4 <= width) put(right, width - 4 - size(right));
    return cells;
  };
  const state = model.wait || (model.done ? "DONE ✓" : model.working ? WORK : "YOUR TURN");
  const side = (cells) => [{ ch: "│" }, { ch: " " }, ...cells, { ch: " " }, { ch: "│" }];
  const left = (version) => [{ text: version ? `LIT v${version}` : "LIT", bold: true }, { text: " · goal", bold: true }];
  const brand = left(versionFor(model, left, [{ text: state }], width));
  const right = [{ text: fire ? fireWord(state, model, now, width - size(brand) - 10) : state, bold: true }];
  return [
    frame(false, brand, right),
    ...[map, line("goal  ", model.title), fit([{ text: proof }], inner), line("next  ", model.next)].map(side),
    frame(true, [{ text: model.gate ? "gate OPEN ✓" : "gate CLOSED", bold: true }], []),
  ].map(toSpans);
};

const TRACK = "#2a2340";
// A bar of `cells` cells with both ends inside it, so it is as wide round as square. `tone(i)` is null for the track.
const bar = (cells, caps, tone) => Array.from({ length: cells }, (_, i) => {
  const hue = tone(i) ?? TRACK;
  return caps && (i === 0 || i === cells - 1) ? { text: i === 0 ? "\ue0b6" : "\ue0b4", fg: hue } : { text: " ", bg: hue };
});
const gauge = (part, cells, caps, stops) => {
  const lit = part <= 0 ? 0 : Math.max(1, Math.round(Math.min(1, part) * cells));
  return bar(cells, caps, (i) => (i < lit ? ramp(stops, i / (cells - 1)) : null));
};
// The context gauge moves at every percent: full cells as `gauge` draws them, the cell being filled
// brightens from the track towards its own colour, and in the round form a cell between the caps also
// fills in eighths. Its colour is mixed exactly, because `mix` keeps eight steps and two percents would meet.
const EIGHTHS = "▏▎▍▌▋▊▉";
const fineGauge = (part, cells, caps, stops) => {
  const filled = Math.max(0, Math.min(1, part)) * cells;
  const whole = Math.floor(filled);
  const k = filled - whole;
  return Array.from({ length: cells }, (_, i) => {
    const cap = caps && (i === 0 || i === cells - 1) ? (i === 0 ? "" : "") : null;
    const hue = i < whole ? ramp(stops, i / (cells - 1)) : i > whole || k === 0 ? TRACK : lerp(TRACK, ramp(stops, i / (cells - 1)), k);
    if (cap) return { text: cap, fg: hue };
    const eighth = Math.floor(k * 8);
    return caps && i === whole && eighth ? { text: EIGHTHS[eighth - 1], fg: hue, bg: TRACK } : { text: " ", bg: hue };
  });
};
// Work without a known end is a thin line, not a gauge: two lit cells walk along it while the card
// moves. The glyph never changes, only its colour.
const walk = (cells, t) => Array.from({ length: cells }, (_, i) => ({
  text: "━", fg: t !== null && [0, 1].includes((i - Math.floor(t * 4) % cells + cells) % cells) ? TONES.ok : "#3a3354",
}));

const words = (text, fg, bold = false) => ({ text, fg, ...(bold ? { bold } : {}) });

const FRAME = [PINK, VIOLET, ACCENT];
// What the top edge says: one word and one mark, from the record alone. Third: the frame's own colours
// where the state has some.
const stateOf = (model, now) => {
  if (model.wait) return [model.wait, model.waitAmber ? TONES.warn : ACCENT, model.waitAmber ? ["#ff8f3c", "#ffd24a"] : undefined];
  const busy = model.lanes.filter((lane) => lane.state === "running").length;
  const stage = model.stages.find((row) => row.state === "active")?.key ?? "work";
  if (model.done) return ["DONE ✓", TONES.ok];
  if (busy) return [`${busy} ${busy === 1 ? "LANE" : "LANES"} ●`, TONES.ok];
  if (model.working) return [`${stage.toUpperCase()} ●`, stage === "review" ? VIOLET : ACCENT];
  if (now - model.seen >= IDLE_AFTER_MS) return ["IDLE ○", DIM];
  if (model.runs.at(-1)?.tone === "bad") return ["RUN FAILED ✗", TONES.bad, [TONES.bad, PINK]];
  if (model.runs.some((run) => run.tone === "warn")) return ["STALE RUN ▲", TONES.warn, [TONES.warn, TONES.bad]];
  if (model.passed === 0 && model.runs.length === 0) return ["READY ○", ACCENT];
  return ["YOUR TURN ◆", TONES.warn, ["#ff8f3c", "#ffd24a"]];
};

// The version shows on the top edge while the state word still fits beside it; the version is the first to go.
const versionFor = (model, leftWith, right, width) => (
  model.version && size(leftWith(model.version)) + size(right) + 10 <= width ? model.version : "");

const stageMap = (model, width, caps) => {
  const draw = (stages, rail) => stages.flatMap((stage, i) => {
    const walked = stage.state !== "todo";
    const hue = mix("#ff6337", PINK, i / 5);
    const join = i === 0 ? [] : [words(rail ? (walked ? " ━━ " : " ── ") : " ", walked ? hue : "#46505c")];
    const name = stage.key.toUpperCase();
    if (stage.state === "active") return [...join, ...pill(name, [VIOLET, ACCENT], caps)];
    return [...join, words(`${name} ${walked ? "✓" : "·"}`, walked ? hue : DIM)];
  });
  const active = model.stages.filter((stage) => stage.state === "active");
  return [draw(model.stages, true), draw(model.stages, false), draw(active, false)].find((row) => size(row) <= width) ?? [];
};

// Left and right parts of one row; the right part leaves first.
const pair = (left, right, width) => {
  if (!right.length || size(left) + 2 + size(right) > width) return fit(left, width);
  return [...fit(left, width - size(right)), ...toCells(right)];
};

const laneRows = (model, reach, room, t, now, caps) => {
  // Running lanes first, then stopped, then done (a stable sort keeps each group in arrival order), so
  // work still going never folds into `+N more`. The header counts every lane the recorder saw.
  const order = { running: 0, bad: 1, ok: 2 };
  const lanes = [...model.lanes].sort((a, b) => order[a.state] - order[b.state]);
  if (!lanes.length || room < 2) return [];
  const total = Math.max(lanes.length, model.laneCount || 0);
  const ended = total - lanes.filter((lane) => lane.state === "running").length;
  const shown = lanes.length <= room - 1 && total === lanes.length ? lanes : lanes.slice(0, Math.min(lanes.length, room - 2));
  const barW = 6;
  const nameW = Math.max(8, Math.min(28, reach - 35));
  const out = [[
    words("┬ ", DIM), words(String(total), WHITE, true), words(total === 1 ? " lane " : " lanes in parallel ", DIM),
    ...gauge(ended / total, 8, caps, [TONES.ok, ACCENT]), words(" ", DIM), words(`${ended}/${total}`, WHITE, true), words(" done", DIM),
  ]];
  shown.forEach((lane, i) => {
    const running = lane.state === "running";
    const tone = running ? TONES.ok : lane.state === "ok" ? ACCENT : TONES.bad;
    const last = i === shown.length - 1 && shown.length === total;
    const name = clip(lane.name, nameW);
    const time = running && t === null ? "" : ` ${clock((running ? now : lane.ended) - lane.since)}`;
    out.push([
      words(last ? "└─ " : "├─ ", DIM), words(running ? "● " : lane.state === "ok" ? "✓ " : "✗ ", tone),
      words(name + " ".repeat(nameW - textWidth(name) + 1), WHITE, true),
      ...(running ? walk(barW, t) : gauge(lane.state === "ok" ? 1 : 0, barW, caps, [TONES.ok, ACCENT])),
      words(` ${running ? "running" : lane.state === "ok" ? "done" : "stopped"}`, tone), words(time, WHITE),
      ...(lane.quiet ? [words(` ${lane.quiet}`, TONES.warn), words(" wake it?", DIM)] : []),
      ...(lane.calls ? [words(" · ", DIM), words(String(lane.calls), WHITE), words(lane.calls === 1 ? " call" : " calls", DIM)] : []),
    ]);
  });
  if (shown.length < total) out.push([words(`└─ +${total - shown.length} more`, DIM)]);
  return out;
};

const skillChips = (model, reach, caps) => {
  const out = [words("skills ", DIM)];
  for (const name of model.skills) {
    const chip = [...(out.length > 1 ? [words(" ")] : []), ...pill(name, [ACCENT, ACCENT, VIOLET], caps)];
    if (size(out) + size(chip) > reach) break;
    out.push(...chip);
  }
  return out.length > 1 ? out : [];
};

// Full colour: the whole card. Between five and ten rows stand in the frame.
const richRows = (model, { width, t, now, caps, rows, fire }) => {
  const inner = width - 4;
  const edgeAt = inner - SUN_W - 2;
  const at = inner < 90 ? edgeAt : Math.round(inner * 0.66);
  const reach = at >= 50 ? at - 3 : inner;
  const moving = t !== null;
  const busy = model.lanes.filter((lane) => lane.state === "running").length;
  const timer = moving && model.since ? clock(now - model.since) : "";
  const mapRight = [
    ...(busy ? [words("●".repeat(Math.min(busy, 4)), TONES.ok), words(` ${busy} ${busy === 1 ? "lane" : "lanes"}`, DIM)] : []),
    ...(timer ? [words(busy ? ` ${timer}` : timer, DIM)] : []),
  ];
  const map = stageMap(model, inner - (mapRight.length ? size(mapRight) + 2 : 0), caps);
  const tool = model.working && model.tool
    ? [words(`${moving ? "|/-\\"[Math.floor(t * 4) % 4] : "·"} `, ACCENT), words(clip(model.tool.name, 24), WHITE, true),
      ...(moving ? [words(" · ", DIM), words(clock(now - model.tool.since), DIM)] : [])]
    : [];
  const proven = model.total > 0 && model.passed === model.total;
  const task = [
    words("└ ", DIM), words("proof ", DIM), words(String(model.passed), proven ? TONES.ok : WHITE, true), words(`/${model.total} `, DIM),
    ...gauge(model.total ? model.passed / model.total : 0, 8, caps, proven ? [TONES.ok, ACCENT] : [VIOLET, ACCENT]),
  ];
  const nextW = inner - size(task) - 10 - (tool.length ? size(tool) + 2 : 0);
  if (model.next && nextW >= 12) task.push(words(" · ", DIM), words("next ▸ ", ACCENT), words(clip(model.next, nextW), WHITE));
  const dot = model.done ? ["✓ ", TONES.ok] : model.working || busy ? ["● ", TONES.ok] : ["○ ", DIM];
  const goal = [words(dot[0], dot[1]), words(clip(model.title, reach - 2), WHITE, true)];
  const runs = [words("└ ", DIM), ...(model.runs.length ? [words("runs ", DIM)] : []), ...(model.runs.length
    ? model.runs.flatMap((run, i) => [words(i ? " · " : "", DIM), words(run.text, TONES[run.tone])])
    : [words("no signed runs yet", DIM)])];
  const chips = skillChips(model, reach, caps);
  const sessionLine = (model.sessions || []).slice(0, 3).map((row) => `${row.name} ${row.state}`).join(" · ");
  const toastLine = model.toast ? [words(clip(model.toast, reach), TONES.warn)] : [];
  const room = Math.max(0, Math.min(6, rows - 24));
  const body = [pair(map, mapRight, inner), pair(task, tool, inner), fit(goal, inner), fit(runs, inner),
    ...laneRows(model, reach, room, t, now, caps).map((row) => fit(row, inner)),
    ...(sessionLine ? [fit([words(sessionLine, DIM)], inner)] : []),
    ...(toastLine.length ? [fit(toastLine, inner)] : []),
    fit(chips, inner)];
  // The sun stands in the last three rows; a row that needs its place keeps it away.
  const scene = body.slice(-3);
  const sun = paintScene(scene, at, t);

  const state = stateOf(model, now);
  const edge = (col, bottom) => {
    const i = Math.floor(col / 4) * 4;
    let hue = ramp(state[2] ?? FRAME, i / width);
    if (bottom && sun) {
      const dx = i - (at + 1.5 + SUN_W / 2);
      const near = Math.max(0, 1 - Math.abs(dx) / 26);
      const ring = 0.5 + 0.5 * Math.sin(Math.abs(dx) * 0.55 - (t ?? 0) * 2.6);
      hue = mix(hue, near > 0.6 ? "#7dcfff" : "#7aa2f7", Math.min(1, near * (0.45 + 0.85 * ring)));
    }
    return model.working || busy || model.done || state[2] ? hue : mix(hue, FAINT, 0.45);
  };
  const frame = (bottom, left, right) => {
    const cells = Array.from({ length: width }, (_, col) => ({ ch: "─", fg: edge(col, bottom) }));
    cells[0].ch = bottom ? "╰" : "╭";
    cells[width - 1].ch = bottom ? "╯" : "╮";
    const put = (spans, from) => toCells([words(" "), ...spans, words(" ")]).forEach((cell, i) => { cells[from + i] = cell; });
    if (left.length) put(left, 2);
    if (right.length && size(left) + size(right) + 10 <= width) put(right, width - 4 - size(right));
    return cells;
  };
  const route = model.spinner || model.route || "goal";
  // With automatic handoff on, ctx warns ten points before its percent and is bad from it; else 65 and 85.
  const [warnAt, badAt] = model.handoffAt ? [model.handoffAt - 10, model.handoffAt] : [65, 85];
  const heat = model.context === null ? null : model.context >= badAt ? TONES.bad : model.context >= warnAt ? TONES.warn : ACCENT;
  const kept = new Set(readoutsFor(width));
  const parts = [
    ...(heat && kept.has("context") ? [[words("ctx ", DIM), words(`${model.context}% `, heat, true), ...fineGauge(model.context / 100, 8, caps, heat === ACCENT ? [VIOLET, ACCENT] : [heat, heat])]] : []),
    ...(kept.has("gate") ? [[words("gate ", DIM), words(model.gate ? "OPEN ✓" : "CLOSED", model.gate ? TONES.ok : TONES.bad, true)]] : []),
    ...(model.branch && kept.has("branch") ? [[words("⎇ ", DIM), words(clip(model.branch, 28), ACCENT)]] : []),
    ...(model.turn && kept.has("turn") ? [[words(model.turn, WHITE)]] : []),
    ...(model.model && kept.has("model") ? [[words(clip(model.model, 24), WHITE)]] : []),
    ...(model.window && kept.has("window") ? [[words(model.window, DIM)]] : []),
    ...(model.limits && kept.has("limits") ? [[words(model.limits, DIM)]] : []),
    ...(model.runOut && kept.has("runOut") ? [[words(model.runOut, TONES.warn)]] : []),
    ...(model.handoff && kept.has("handoff") ? [[words(model.handoff, model.handoff.includes("⚠") ? TONES.warn : ACCENT)]] : []),
    ...(model.prompt && kept.has("prompt") ? [[words(clip(model.prompt, 32), DIM)]] : []),
  ];
  const foot = parts.reduce((out, part) => {
    const next = out.length ? [...out, words(" · ", DIM), ...part] : part;
    return size(next) + 8 <= width ? next : out;
  }, []);
  const side = (cells) => [{ ch: "│", fg: edge(0) }, { ch: " " }, ...cells, { ch: " " }, { ch: "│", fg: edge(width - 1) }];
  const topLeft = (version) => [
    ...pill(version ? `🔥 LIT v${version}` : "🔥 LIT", BRAND, caps, true), words(" · ", DIM), words(route, state[2] ? state[1] : ACCENT, true),
    ...(model.restart ? [words("  ", DIM), words(model.restart, TONES.warn)] : []),
  ];
  const brand = topLeft(versionFor(model, topLeft, [words(state[0])], width));
  const right = [words(fire ? fireWord(state[0], model, now, width - size(brand) - 10) : state[0], state[1], true)];
  return [
    frame(false, brand, right),
    ...body.slice(0, -3).concat(scene).map(side),
    frame(true, foot, []),
  ].map(toSpans);
};

// The card's rows of spans, each exactly `width` cells. `t` is the motion's seconds or null at rest,
// `now` the clock the running times are read from, `rows` the terminal's height.
// Which footer readouts fit. A narrow card drops the prompt and the limits before the branch.
export const readoutsFor = (width) => {
  if (width < 64) return ["context", "gate", "branch"];
  if (width < 84) return ["context", "gate", "branch", "turn", "model", "handoff"];
  return ["context", "gate", "branch", "turn", "model", "window", "limits", "runOut", "handoff", "prompt"];
};

export const cardRows = (model, { width, t = null, now = Date.now(), rich = true, caps = false, rows = 40, fire = true }) => (
  rich ? richRows(model, { width, t, now, caps, rows, fire }) : plainRows(model, { width, t, now, fire }));

// Which form the dock draws for a terminal of this size: the whole card, the one-line form, or (only on a
// terminal too small for a badge) nothing.
export const formFor = (cols, rows) => {
  if (cols >= MIN_COLS && rows >= MIN_ROWS) return "card";
  return cols >= COMPACT_MIN_COLS && rows >= COMPACT_MIN_ROWS ? "compact" : "none";
};

// One line, never wider than `width` cells and never cut mid-word: the richest of four wordings that fits, the
// badge alone as the last. One LIT badge, whatever the width.
export const compactRow = (model, { width, now = Date.now(), rich = true, caps = false, fire = true }) => {
  const [general, ink] = stateOf(model, now);
  const gate = model.gate ? "gate OPEN ✓" : "gate CLOSED";
  const proof = `${model.passed}/${model.total}`;
  const badge = rich ? pill("🔥 LIT", BRAND, caps, true) : [{ text: "🔥 LIT", bold: true }];
  const tone = (text, fg, bold = false) => (rich ? words(text, fg, bold) : { text, ...(bold ? { bold } : {}) });
  const dim = (text) => tone(text, DIM);
  const wordings = (state) => [
    [...badge, dim(" "), tone(state, ink, true), dim(" · "), tone(`proof ${proof}`, WHITE), dim(" · "), tone(gate, model.gate ? TONES.ok : TONES.bad, true)],
    [...badge, dim(" "), tone(state, ink, true), dim(" · "), tone(proof, WHITE)],
    [...badge, dim(" "), tone(state, ink, true)],
    badge,
    [tone("LIT", ACCENT, true)],
  ];
  const rows = wordings(general);
  const at = rows.findIndex((spans) => size(spans) <= width);
  if (at < 0) return [];
  // The wording is chosen with the general word, so a longer fire word never costs the proof or the gate.
  const state = fire ? fireWord(general, model, now, width - size(rows[at]) + textWidth(general)) : general;
  return toSpans(toCells(wordings(state)[at]));
};

// --- state ------------------------------------------------------------------------------------

const readJson = (file) => {
  try {
    const stat = fs.lstatSync(file);
    if (!stat.isFile() || stat.size > MAX_BYTES) return null;
    const value = JSON.parse(fs.readFileSync(file, "utf8"));
    return value && typeof value === "object" && !Array.isArray(value) ? value : null;
  } catch {
    return null;
  }
};
const alive = (pid) => {
  try {
    process.kill(pid, 0);
    return true;
  } catch (error) {
    return error.code === "EPERM";
  }
};
const LANE_STATES = ["running", "ok", "bad"];
const named = (value) => (/^[\w.:/ -]{1,48}$/.test(String(value ?? "")) ? String(value) : "");
const count = (value) => (Number.isInteger(value) && value >= 0 && value <= 999 ? value : 0);

export const recordName = (session) => `${createHash("sha256").update(session, "utf8").digest("hex").slice(0, 32)}.json`;

// The session's record as the card's model, or null when there is nothing true to show.
export const toModel = (record, now = Date.now(), isAlive = alive) => {
  if (!record || record.v !== 1 || !Array.isArray(record.stages) || !Number.isInteger(record.pid)) return null;
  const title = clip(plainText(record.title), 120);
  const seen = Number(record.at) * 1000;
  if (!title || !Number.isFinite(seen)) return null;
  const working = record.working === true && now - seen < WORK_STALE_MS && isAlive(record.pid);
  if (!working && now - seen >= IDLE_HIDE_MS) return null;
  const stages = STAGE_KEYS.flatMap((key) => {
    const state = record.stages.find((row) => Array.isArray(row) && row[0] === key)?.[1];
    return ["done", "active", "todo"].includes(state) ? [{ key, state }] : [];
  });
  const runs = (Array.isArray(record.runs) ? record.runs : []).slice(0, 3).flatMap((run) => (
    Array.isArray(run) && TONES[run[1]] ? [{ text: clip(plainText(run[0]), 20), tone: run[1] }] : []));
  return {
    title, stages, runs, working, seen, pid: record.pid,
    since: Number(record.since) > 0 ? Number(record.since) * 1000 : null,
    done: record.status === "complete",
    passed: count(record.passed), total: count(record.total), gate: record.gate === true,
    next: clip(plainText(record.next), 120),
    route: named(record.route),
    branch: clip(plainText(record.branch), 60),
    context: typeof record.context === "number" && record.context >= 0 ? Math.min(100, Math.round(record.context)) : null,
    tool: working && Array.isArray(record.tool) && named(record.tool[0]) && Number(record.tool[1]) > 0
      ? { name: named(record.tool[0]), since: Number(record.tool[1]) * 1000 } : null,
    skills: (Array.isArray(record.skills) ? record.skills : []).map(named).filter(Boolean).slice(0, 4),
    lanes: (Array.isArray(record.lanes) ? record.lanes : []).slice(0, 12).flatMap((lane) => {
      const name = clip(plainText(lane?.name), 40);
      const live = now - seen < WORK_STALE_MS && isAlive(record.pid);
      const state = LANE_STATES.includes(lane?.state) ? (lane.state === "running" && !live ? "bad" : lane.state) : null;
      const since = Number(lane?.since) * 1000;
      const touched = Number(lane?.touched) > 0 ? Number(lane.touched) * 1000 : since;
      if (!name || !state || !(since > 0)) return [];
      const silent = state === "running" ? Math.max(0, now - touched) : 0;
      const quiet = silent >= 600_000 ? `quiet for ${Math.floor(silent / 60000)}m` : "";
      return [{ name, state, since, ended: Math.max(since, Number(lane.ended) * 1000 || since), calls: count(lane.calls), quiet }];
    }),
    laneCount: count(record.lane_count),
    model: named(record.model) ? clip(plainText(record.model), 40) : "",
    prompt: typeof record.prompt === "string" ? clip(plainText(record.prompt), 48) : "",
    window: /^[\d.]+[mk]?$/.test(String(record.window ?? "")) ? String(record.window) : "",
    limits: typeof record.limits === "string" ? clip(plainText(record.limits), 40) : "",
    runOut: typeof record.run_out === "string" ? clip(plainText(record.run_out), 40) : "",
    turn: typeof record.turn === "string" && record.turn.startsWith("turn +") ? clip(record.turn, 40) : "",
    handoff: typeof record.handoff === "string" && record.handoff.startsWith("handoff") ? clip(record.handoff, 24) : "",
    handoffAt: Number.isInteger(record.handoff_at) && record.handoff_at >= 1 && record.handoff_at <= 99 ? record.handoff_at : null,
    version: typeof record.version === "string" && record.version.length <= 40 && VERSION.test(record.version) ? record.version : "",
    restart: typeof record.restart === "string" && record.restart.startsWith("restart to ") ? clip(record.restart, 52) : "",
    wait: typeof record.wait === "string" ? clip(plainText(record.wait), 40) : "",
    waitAmber: record.wait_amber === true,
    spinner: typeof record.spinner === "string" && record.spinner ? clip(plainText(record.spinner), 32) : "",
    toast: typeof record.toast === "string" ? clip(plainText(record.toast), 80) : "",
    sessions: (Array.isArray(record.sessions) ? record.sessions : []).slice(0, 6).flatMap((row) => {
      const name = clip(plainText(row?.name), 40);
      const state = ["running", "idle", "ended"].includes(row?.state) ? row.state : "";
      return name && state ? [{ name, state, kind: row.kind === "pane" ? "pane" : "session" }] : [];
    }),
  };
};

// The environment's word on the background, in the order Hermes reads it; null when it says nothing.
const saysLight = (env) => {
  for (const name of ["HERMES_LIGHT", "HERMES_TUI_LIGHT"]) {
    const flag = (env[name] ?? "").trim().toLowerCase();
    if (/^(1|true|yes|on)$/.test(flag)) return true;
    if (/^(0|false|no|off)$/.test(flag)) return false;
  }
  const theme = (env.HERMES_TUI_THEME ?? "").trim().toLowerCase();
  if (theme === "light" || theme === "dark") return theme === "light";
  const hint = /^#?([0-9a-f]{6})$/i.exec((env.HERMES_TUI_BACKGROUND ?? "").trim());
  if (hint) return brightness(`#${hint[1]}`) >= 128;
  const last = (env.COLORFGBG ?? "").trim().split(";").at(-1);
  return /^\d+$/.test(last) ? last === "7" || last === "15" : null;
};

// Colour depth and background. A light background by the environment or by the theme Hermes chose
// (its text is dark then) keeps the scene away.
// The one decision: { rich, depth, why }. The card hands Ink hex colours and Ink writes them at the depth of the
// terminal: truecolor where the terminal says so (the released behaviour), the nearest of the 256 where it announces
// 256 (`TERM` names 256color) or the user forces it with LITHERMES_HUD_COLOR (plain, 256 or truecolor). A terminal
// that names no depth stays plain. A light background keeps the plain card; an unknown one is treated as dark. Apple
// Terminal (256-only, a light default profile) stays plain unless a dark-background hint or LITHERMES_HUD_COLOR says
// otherwise. `lithermes hud card` prints `why`, and hud_card.py's card_depth answers the same table.
export const cardDepth = (env, textColor) => {
  const plain = (why) => ({ rich: false, depth: "plain", why });
  if ("NO_COLOR" in env) return plain("NO_COLOR is set");
  if (env.TERM === "dumb") return plain("TERM is dumb");
  const locale = env.LC_ALL || env.LC_CTYPE || env.LANG || "";
  if (locale && !/utf-?8/i.test(locale)) return plain("the locale is not UTF-8");
  const forcedWord = () => {
    for (const key of ["LITHERMES_HUD_COLOR_DEPTH", "LITHERMES_HUD_COLOR"]) {
      if (!(key in env)) continue;
      const word = (env[key] ?? "").trim().toLowerCase();
      if (word === "plain" || word === "16" || word === "256" || word === "truecolor") return word;
    }
    return "";
  };
  const forced = forcedWord();
  if (forced === "plain") return plain("LITHERMES_HUD_COLOR is plain");
  const announced = /truecolor|24bit/i.test(env.COLORTERM ?? "") || /direct/i.test(env.TERM ?? "") ? "truecolor" : /256color/i.test(env.TERM ?? "") ? "256" : "";
  const depth = forced === "16" || forced === "256" || forced === "truecolor" ? forced : announced;
  if (!depth) return plain("the terminal names no colour depth");
  const light = saysLight(env);
  if (light) return plain("the background is light");
  if (depth === "256" && !forced && env.TERM_PROGRAM === "Apple_Terminal" && light === null) {
    return plain("Apple Terminal with no dark-background hint (LITHERMES_HUD_COLOR=256 or a dark COLORFGBG opts in)");
  }
  if (/^#[0-9a-f]{6}$/i.test(textColor ?? "") && brightness(textColor) < 128) return plain("the theme's text is dark");
  return { rich: true, depth, why: "" };
};

export const isRich = (env, textColor) => cardDepth(env, textColor).rich;

// Whether pills and gauges end in round caps (U+E0B6, U+E0B4). Auto is the only choice: a terminal that draws
// the caps itself; over SSH the fonts here are not the ones on screen; else an icon font installed on this
// machine, told by file names alone. LITHERMES_HUD_GLYPHS=square is the one escape, for a terminal that draws boxes. `round_caps.py`
// answers the same for the classic CLI, and one test runs both through one table.
const ICON_FONT = /(?:nerd[ _-]?font|[a-z0-9]NF[MP]?[ _.-]).*\.(?:ttf|otf|ttc)$/i;
const fontFolders = (env, platform) => {
  const home = env.HOME || env.USERPROFILE || os.homedir();
  if (platform === "darwin") return [path.join(home, "Library", "Fonts"), "/Library/Fonts"];
  if (platform === "win32") {
    return [env.LOCALAPPDATA && path.join(env.LOCALAPPDATA, "Microsoft", "Windows", "Fonts"), env.WINDIR && path.join(env.WINDIR, "Fonts")].filter(Boolean);
  }
  return [path.join(path.isAbsolute(env.XDG_DATA_HOME ?? "") ? env.XDG_DATA_HOME : path.join(home, ".local", "share"), "fonts"), path.join(home, ".fonts"), "/usr/local/share/fonts", "/usr/share/fonts"];
};
export const hasIconFont = (env, platform = process.platform, limit = 4000) => {
  let left = limit;
  let level = fontFolders(env, platform);
  for (let depth = 0; depth < 4 && level.length; depth += 1) {
    const below = [];
    for (const folder of level) {
      let entries = [];
      try {
        entries = fs.readdirSync(folder, { withFileTypes: true });
      } catch {
        continue;
      }
      for (const entry of entries) {
        if (left-- <= 0) return false;
        if (entry.isDirectory()) below.push(path.join(folder, entry.name));
        else if (entry.isFile() && ICON_FONT.test(entry.name)) return true;
      }
    }
    level = below;
  }
  return false;
};
export const squareAsked = (env) => (env.LITHERMES_HUD_GLYPHS ?? "").trim().toLowerCase() === "square";
export const hasRoundCaps = (env, iconFont = () => hasIconFont(env)) => {
  if (squareAsked(env)) return false;
  if (env.WT_SESSION || /^(?:vscode|wezterm|ghostty)$/i.test(env.TERM_PROGRAM ?? "")) return true;
  if (env.TERM === "xterm-kitty" || env.KITTY_WINDOW_ID) return true;
  return env.SSH_CONNECTION ? false : iconFont();
};

// --- the list in Tern's sidebar ---------------------------------------------------------------

// `lithermes tern on` puts a list of these chats into the sidebar of the Tern terminal. For it, and only after that
// yes, the card keeps one small private file per pane in <Hermes home>/lithermes/tern-panes/. Hermes loads the card
// into the TUI's own process, so TERN_PANE is the pane it stands in; the gateway that runs the turns may hold another.
const DAY_MS = 24 * 60 * 60 * 1000;
const PANE_FRESH_MS = DAY_MS / 4; // An unchanged file is written again after this, so it does not look left behind.
const PANE_FILE = /^\d{1,15}\.json(?:\.\d+\.tmp)?$/;
const BETWEEN = ["TMUX", "STY", "ZELLIJ", "HERDR_ENV", "HERDR_PANE_ID"]; // Programs that hand on an inherited pane number.

// The number of the Tern pane this TUI stands in, or null. The web dashboard starts a TUI with its own old environment.
export const paneOf = (env) => {
  const elsewhere = env.TERM_PROGRAM !== "tern" || BETWEEN.some((name) => env[name]) || /^(?:1|true|yes|on)$/i.test((env.HERMES_TUI_DASHBOARD ?? "").trim());
  return !elsewhere && /^\d{1,15}$/.test(env.TERN_PANE ?? "") ? env.TERN_PANE : null;
};

// What the list says about a chat, out of the card's own record. Without one only Hermes' pane title knows the state.
const paneFacts = (record) => {
  const seen = Number(record?.at) * 1000;
  const model = toModel(record, seen, () => true); // As it stood when it was written: the list keeps a chat the card has left.
  if (!model) return { state: null, since: null, turn: null, route: "", stage: "", done: 0, total: 0, question: "", asks: "", helpers: [], percent: null };
  const asks = clip(plainText(record.question), 80) || (model.wait.startsWith("paused") ? model.wait : "");
  const state = model.working ? (alive(model.pid) ? "working" : "failed") : asks ? "waiting" : "idle";
  return {
    state, since: state === "working" ? model.since : seen, turn: model.since, route: model.route,
    stage: model.stages.find((stage) => stage.state === "active")?.key ?? "", done: model.passed, total: model.total,
    question: state === "waiting" ? asks : "",
    asks: state === "working" ? clip(plainText(record.asks), 80) : "", // In Hermes' own prompt; the pane's title says when it is open.
    helpers: model.lanes.filter((lane) => lane.state === "running").slice(0, 8).map(({ name, since }) => ({ name, since })),
    percent: model.context,
  };
};

const isFolder = (dir) => { try { return fs.lstatSync(dir).isDirectory(); } catch { return false; } };

// Takes away what a TUI that was killed left behind: files of our own names that nobody wrote for a day.
const sweepPanes = (dir) => {
  if (!isFolder(dir)) return;
  for (const name of fs.readdirSync(dir).filter((entry) => PANE_FILE.test(entry))) {
    try {
      const stat = fs.lstatSync(path.join(dir, name));
      if (stat.isFile() && Date.now() - stat.mtimeMs >= DAY_MS) fs.unlinkSync(path.join(dir, name));
    } catch {
      // Another start took it, or the next one tries again.
    }
  }
};

// The writer for this process, or null outside of a pane.
const paneWriter = (env, state) => {
  const pane = paneOf(env);
  if (!pane) return null;
  const dir = path.join(state, "tern-panes");
  const file = path.join(dir, `${pane}.json`);
  const began = Math.round(performance.timeOrigin); // Of two programs in one pane the later one counts.
  const wanted = () => readJson(path.join(state, "tern-list.json"))?.list === "on";
  const leave = () => {
    const there = readJson(file);
    if (there?.pid !== process.pid || there.began !== began) return;
    try {
      fs.unlinkSync(file);
    } catch {
      // The list drops it when the pane is back at its prompt, and a later start sweeps it.
    }
  };
  const write = (value) => {
    const half = `${file}.${process.pid}.tmp`;
    try {
      fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
      if (!isFolder(dir)) return;
      fs.writeFileSync(half, JSON.stringify(value), { mode: 0o600, flag: "wx" });
      fs.renameSync(half, file);
    } catch {
      fs.rmSync(half, { force: true });
    }
  };
  const tell = ({ session, record }) => {
    if (!session || !wanted()) return leave();
    const there = isFolder(dir) ? readJson(file) : null;
    if (there && there.began > began && alive(there.pid)) return undefined;
    const facts = paneFacts(record);
    const same = there?.pid === process.pid && there.session === session && there.state === facts.state && there.turn === facts.turn;
    const value = {
      v: 1, pane: Number(pane), pid: process.pid, began, session, folder: clip(plainText(path.basename(env.HERMES_CWD ?? "")), 40),
      ...facts, since: same ? there.since : facts.since, at: there?.at,
    };
    if (there && Date.now() - there.at < PANE_FRESH_MS && JSON.stringify(value) === JSON.stringify(there)) return undefined;
    return write({ ...value, at: Date.now() });
  };
  // What goes wrong with this file is no matter of the card.
  const quietly = (step) => (...given) => {
    try {
      step(...given);
    } catch {
      // The list shows what it had.
    }
  };
  return { leave, tell: quietly(tell), start: quietly(() => { if (wanted()) sweepPanes(dir); }) };
};

// --- the widget -------------------------------------------------------------------------------

export default function register(sdk) {
  const { Box, React, Text, defineWidgetApp, h, openWidget, updateWidget } = sdk;
  const env = process.env;
  const state = path.join(env.HERMES_HOME?.trim() || path.join(os.homedir(), ".hermes"), "lithermes");
  const records = path.join(state, "tui-card");
  const active = env.HERMES_TUI_ACTIVE_SESSION_FILE;

  // A hot reload runs this again: the earlier copy's watches and timers end here.
  globalThis[KEY]?.close();
  const reopened = Boolean(globalThis[KEY]);
  const held = { watchers: [], settle: null, expire: null, catchUp: null, look: null };

  // The font folders are read at most once in this process.
  let font = null;
  const iconFont = () => (font ??= hasIconFont(env));
  const pane = paneWriter(env, state);
  let read = {}; // What the last look found, for the list in Tern.
  const load = () => {
    const session = active ? readJson(active)?.session_id : null;
    const { mode = "on", words: choice } = readJson(path.join(state, "tui-card.json")) ?? {};
    read = {};
    if (typeof session !== "string" || !session || mode === "off") return { model: null, still: false, caps: false, fire: false };
    read = { session, record: readJson(path.join(records, recordName(session))) };
    return {
      model: toModel(read.record), still: mode === "still", caps: hasRoundCaps(env, iconFont),
      fire: choice !== "off",
    };
  };

  function Card({ model, still, width, rich, caps, rows, fire }) {
    const [, setTick] = React.useState(0);
    const started = React.useRef(0);
    const moving = (model.working || model.lanes.some((lane) => lane.state === "running")) && !still && rich;
    React.useEffect(() => {
      if (!moving) return undefined;
      started.current = Date.now();
      let frames = 0;
      const timer = setInterval(() => {
        frames += 1;
        // Every ten seconds: a gateway that died mid-turn never reports the end of it, and a file
        // watch can drop an event.
        if (frames % 40 === 0) refresh();
        setTick(frames);
      }, FRAME_MS);
      return () => clearInterval(timer);
    }, [moving, model.pid]);
    const t = moving && started.current ? (Date.now() - started.current) / 1000 : null;
    return h(Box, { flexDirection: "column", width },
      ...cardRows(model, { width, t, rich, caps, rows, fire }).map((row, i) => h(Text, { key: i, wrap: "truncate-end" },
        ...row.map(({ text, fg, bg, bold }, j) => h(Text, {
          key: j, ...(fg ? { color: fg } : {}), ...(bg ? { backgroundColor: bg } : {}), ...(bold ? { bold: true } : {}),
        }, text)))));
  }

  function Compact({ model, width, rich, caps, fire }) {
    const row = compactRow(model, { width, rich, caps, fire });
    return h(Box, { flexDirection: "column", width },
      h(Text, { wrap: "truncate-end" }, ...row.map(({ text, fg, bg, bold }, j) => h(Text, {
        key: j, ...(fg ? { color: fg } : {}), ...(bg ? { backgroundColor: bg } : {}), ...(bold ? { bold: true } : {}),
      }, text))));
  }

  const app = defineWidgetApp({
    id: "lit-card",
    help: "LitHermes goal card: stage, proof and next step (toggle)",
    mode: "ambient",
    zone: "dock-bottom",
    usage: "usage: /lit-card",
    init: load,
    reduce: (current, { ch, key }) => (key.escape || ch === "q" ? null : current),
    render({ state: { model, still, caps, fire }, cols, rows, t }) {
      if (!model) return null;
      const form = formFor(cols, rows);
      if (form === "none") return null;
      const rich = isRich(env, t?.color?.text);
      if (form === "compact") return h(Compact, { model, width: Math.max(3, Math.min(MAX_WIDTH, cols - 4)), rich, caps, fire });
      return h(Card, { model, still, width: Math.min(MAX_WIDTH, cols - 4), rich, caps, rows, fire });
    },
  });

  let shown = null;
  function refresh() {
    const next = load();
    shown = JSON.stringify(next);
    clearTimeout(held.expire);
    if (next.model && !next.model.working) {
      const rest = Date.now() - next.model.seen;
      held.expire = setTimeout(refresh, Math.max(1000, (rest < IDLE_AFTER_MS ? IDLE_AFTER_MS : IDLE_HIDE_MS) - rest + 1000));
      held.expire.unref?.();
    }
    updateWidget(app, () => next);
    pane?.tell(read);
  }
  // A macOS folder watch can drop a write outright on a busy machine (measured: no event in 30 s),
  // and a card at rest runs no frame timer. So every ten seconds the card reads its three small
  // files and redraws only when what it would show changed.
  const look = () => {
    if (JSON.stringify(load()) !== shown) refresh();
    else pane?.tell(read);
    held.look = setTimeout(look, LOOK_MS);
    held.look.unref?.();
  };
  const settle = () => {
    clearTimeout(held.settle);
    held.settle = setTimeout(refresh, 100);
    held.settle.unref?.();
  };
  const watch = (target, name = null) => {
    try {
      const watcher = fs.watch(target, { persistent: false }, (_, file) => { if (!name || !file || file === name) settle(); });
      watcher.on("error", () => watcher.close());
      held.watchers.push(watcher);
    } catch {
      // A folder that cannot be watched only means the card keeps its last state.
    }
  };
  globalThis[KEY] = {
    close() {
      held.watchers.splice(0).forEach((watcher) => watcher.close());
      clearTimeout(held.settle);
      clearTimeout(held.expire);
      clearTimeout(held.catchUp);
      clearTimeout(held.look);
      if (pane) process.off("exit", pane.leave);
    },
  };
  if (pane) {
    pane.start();
    process.on("exit", pane.leave);
  }

  try {
    fs.mkdirSync(records, { recursive: true, mode: 0o700 });
  } catch {
    // Read-only home: nothing can be written there, so there is nothing to show.
  }
  watch(records);
  watch(state, "tui-card.json");
  if (active) watch(active);

  // Docked once, at zero rows until there is something to show. A reload does not bring back a card
  // the user put away with /lit-card: updateWidget runs its function only while the card is docked.
  let docked = !reopened;
  updateWidget(app, (current) => { docked = true; return current; });
  if (docked) openWidget(app, load());
  refresh();
  // macOS starts a watch late: a record written in the first moments raises no event.
  held.catchUp = setTimeout(refresh, 1000);
  held.catchUp.unref?.();
  held.look = setTimeout(look, LOOK_MS);
  held.look.unref?.();
}
