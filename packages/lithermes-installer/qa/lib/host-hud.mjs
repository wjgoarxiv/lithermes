// HUD surfaces of LitHermes for `qa/host-qa.mjs --hud`: what each one is, how it is drawn without a model turn,
// how a capture is judged, and how a capture becomes a PNG. Pure apart from renderSunCard (reads the widget file)
// and renderPng (starts headless Chrome on a page it writes itself).

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
export const packageRoot = path.resolve(here, "..", "..");
export const pluginRoot = path.join(packageRoot, "assets", "lithermes-plugin");
const widgetUrl = pathToFileURL(path.join(pluginRoot, "tui-widgets", "lit-card.mjs")).href;

export const MODES = [
  { mode: "truecolor", env: { COLORTERM: "truecolor", TERM: "xterm-256color", LITHERMES_HUD_GLYPHS: "round" }, unset: [] },
  { mode: "256color", env: { TERM: "xterm-256color", LITHERMES_HUD_GLYPHS: "round" }, unset: ["COLORTERM"] },
  { mode: "basic-glyphs", env: { COLORTERM: "truecolor", TERM: "xterm-256color", LITHERMES_HUD_GLYPHS: "basic" }, unset: [] },
];

// Variables that would change how the card or the slash card decides its colours; every drawn pane starts without them.
export const NEUTRAL_UNSET = ["NO_COLOR", "COLORFGBG", "HERMES_TUI_LIGHT", "HERMES_TUI_THEME", "HERMES_TUI_BACKGROUND"];

const ALL = (depth) => ({ truecolor: depth, "256color": depth, "basic-glyphs": depth });

// `how: renderer` surfaces are drawn by the product's own code with a fixed sample and need no host. `how: host`
// surfaces exist only inside a running Hermes: starting it costs no model turn, and no key is sent to it.
export const SURFACES = [
  {
    surface: "sun-card",
    how: "renderer",
    hostTurns: 0,
    source: "tui-widgets/lit-card.mjs cardRows(), gated like its render(): the whole card from 48 columns and 20 rows, the one-line form below that",
    markers: [/LIT/, /proof/, /gate (?:OPEN|CLOSED)/, /quarterly export/],
    colour: { truecolor: "truecolor", "256color": "256", "basic-glyphs": "truecolor" },
    caps: { truecolor: true, "256color": true },
    frame: true,
    oneBadge: true,
    limit: { cols: 40, rows: 15, expect: "compact", markers: [/LIT/] },
  },
  {
    surface: "slash-card",
    how: "renderer",
    hostTurns: 0,
    source: "hud_card.render(snapshot, route, 'cli'): the card /lit, /lit-loop and /litgoal print; framed from 62 columns",
    markers: [/LIT/, /gate (?:OPEN|CLOSED)/, /quarterly export/],
    colour: { truecolor: "truecolor", "256color": "256", "basic-glyphs": "truecolor" },
    caps: { truecolor: true, "256color": true },
    frame: true,
    oneBadge: true,
    limit: { cols: 56, rows: 15, expect: "fallback", markers: [/LIT/, /goal/] },
  },
  {
    surface: "slash-card-tui",
    how: "renderer",
    hostTurns: 0,
    source: "hud_card.render(snapshot, route, 'tui'): the lean form (256-colour codes) kept under the Ink 400-character fold",
    markers: [/LIT/, /gate (?:OPEN|CLOSED)/, /quarterly export/],
    colour: ALL("256"),
    colourWhy: Object.fromEntries(["truecolor", "256color", "basic-glyphs"].map((mode) => [mode, "lean TUI form: 256-colour codes in every terminal mode by design, hud_card.py:119-121"])),
  },
  {
    surface: "banner",
    how: "host",
    hostTurns: 0,
    source: "the Hermes welcome panel, branded by the installed LitHermes skin (agent_name, banner_hero)",
    markers: [/LitHermes/, /keep the work lit/],
    colour: ALL("host"),
    faults: bannerFaults,
  },
  {
    surface: "status-bar",
    how: "host",
    hostTurns: 0,
    source: "the Hermes status row at the bottom of the TUI, coloured by the installed skin (status_bar_*)",
    markers: [/(?:ready|reasoning|thinking)[^\n]*│[^\n]*│/i],
    colour: ALL("host"),
  },
];

// Named silent no-ops: surfaces LitHermes has that this QA cannot draw in a terminal, and why.
export const SILENT_NO_OPS = [
  "Desktop pane and chip (desktop/plugin.js, dashboard/plugin_api.py): need Hermes Desktop, not a terminal",
  "reply ignition mark (LIT IGNITED row): plain text in the model's reply by design (hud_card.py docstring), no colour to capture",
  "installer cards and the HUD picker (src/lib/cards.js, hud.js): drawn by `lithermes install`, not while using Hermes",
  "icon font files (--round): an install option; the third mode shows the product's own switch LITHERMES_HUD_GLYPHS=basic instead",
  "TUI sun card on a terminal under 8 columns or 6 rows: nothing fits even the badge, so nothing is drawn (not captured)",
  "HOST-LIMIT, skin colour depth and the empty session at each Hermes start: both belong to the Hermes launcher; LitHermes only supplies the skin's hex values",
  "HOST-LIMIT, `hermes skills list`: the launcher builds a runtime in the given home, so no probe uses it; read the folder walk of <home>/skills instead",
];

const stripAnsi = (text) => String(text).replace(/\u001b\[[0-9;:]*[ -/]*[@-~]/g, "");
const PRIVATE_USE = /[-\u{f0000}-\u{10ffff}]/u;

const cellWidth = (line) => [...line].reduce((sum, ch) => sum + (wide(ch.codePointAt(0)) ? 2 : 1), 0);
const BLOCK_GLYPH = /^[▀▄█▌▐▝▘▗▖▙▛▜▟▚▞░▒▓]$/;

// What only a banner can get wrong, read from the screen text (scroll-bar column removed): the host title that
// pairs the product's name with the host's version number, and a logo that draws one glyph per line.
function bannerFaults(plain) {
  const lines = plain.split("\n").map((line) => line.replace(/[\s│┃]+$/g, ""));
  if (lines.some((line) => /LitHermes v\d+\.\d+\.\d+ \(\d{4}\.\d+\.\d+\)/.test(line))) {
    return "the title pairs the product's name with the host's version (LitHermes v<host version> (<host date>)); D-HUD9";
  }
  const top = lines.slice(0, Math.max(0, lines.findIndex((line) => /╭/.test(line))));
  const lone = top.filter((line) => BLOCK_GLYPH.test(line.trim()));
  return lone.length >= 4 ? `the logo draws one glyph per line (${lone.length} single-glyph rows above the panel); a skin with per-glyph logo markup` : "";
}

export function judgeCapture(def, mode, ansi) {
  const plain = stripAnsi(ansi).replace(/\s+$/g, "");
  if (mode === "below-limit") {
    const limit = def.limit;
    if (!plain) return { verdict: "FAIL", reason: `draws nothing below its size limit; the ${limit.expect === "compact" ? "one-line form" : "plain bar rows"} should still draw (${limit.cols}x${limit.rows})` };
    const rows = plain.split("\n");
    const widest = Math.max(...rows.map(cellWidth));
    if (widest > limit.cols) return { verdict: "FAIL", reason: `a row is ${widest} cells wide in a ${limit.cols}-column terminal, so it wraps (the capture joins wrapped rows)` };
    if (limit.expect === "compact" && rows.length !== 1) return { verdict: "FAIL", reason: `the compact form should be one line, not ${rows.length} (${limit.cols}x${limit.rows})` };
    if ((plain.match(/LIT/g) || []).length > 1 && def.oneBadge) return { verdict: "FAIL", reason: "the LIT badge is drawn more than once" };
    const gone = limit.markers.filter((marker) => !marker.test(plain));
    if (gone.length) return { verdict: "FAIL", reason: `the small form misses ${gone.map(String).join(", ")}` };
    return { verdict: "PASS", reason: limit.expect === "compact" ? `one clean line below the card's size (${limit.cols}x${limit.rows}, ${widest} cells)` : `plain bar rows drawn below the frame width (${limit.cols}x${limit.rows}, widest ${widest} cells)` };
  }
  if (!plain.trim()) return { verdict: "FAIL", reason: "draws nothing (empty capture)" };
  const fault = def.faults?.(plain);
  if (fault) return { verdict: "FAIL", reason: fault };
  const missing = def.markers.filter((marker) => !marker.test(plain));
  if (missing.length) return { verdict: "FAIL", reason: `expected fields missing from the text: ${missing.map(String).join(", ")}` };
  if (def.oneBadge && (plain.match(/LIT/g) || []).length !== 1) return { verdict: "FAIL", reason: `the LIT badge appears ${(plain.match(/LIT/g) || []).length} times; once is the rule` };
  if (def.frame) {
    const rows = plain.split("\n");
    const widths = new Set(rows.map(cellWidth));
    const closed = /^╭.*╮$/.test(rows[0]) && /^╰.*╯$/.test(rows.at(-1)) && rows.slice(1, -1).every((row) => /^│.*│$/.test(row));
    if (widths.size !== 1 || !closed) return { verdict: "FAIL", reason: `the frame does not close on its own columns (row widths ${[...widths].join("/")}, corners ${closed ? "ok" : "off"})` };
  }
  const depth = def.colour[mode];
  const truecolor = /\u001b\[[0-9;]*[34]8;2;/.test(ansi);
  const indexed = /\u001b\[[0-9;]*[34]8;5;/.test(ansi);
  let drawn = depth === "none" ? "plain" : depth;
  if (depth === "host") {
    if (mode === "256color" && truecolor) return { verdict: "FAIL", reason: "the host drew 38;2; truecolor in a 256-colour terminal" };
    if (!truecolor && !indexed) return { verdict: "FAIL", reason: "no colour sequence at all in a host capture" };
    drawn = truecolor ? "truecolor" : "256 (the host's own choice; the product only gives the skin's hex values)";
  }
  if (depth === "truecolor" && !truecolor) return { verdict: "FAIL", reason: "no 38;2; truecolor sequence in a truecolor capture" };
  if (depth === "256" && (!indexed || truecolor)) return { verdict: "FAIL", reason: `256-colour capture needs 38;5; and no 38;2; (38;5=${indexed}, 38;2=${truecolor})` };
  if (depth === "none" && (indexed || truecolor)) return { verdict: "FAIL", reason: "expected a plain, colourless card but colour sequences are present" };
  if (def.caps?.[mode] && !/[]/.test(ansi)) return { verdict: "FAIL", reason: "round-cap glyphs (U+E0B6/E0B4) expected in this mode and absent" };
  if (mode === "basic-glyphs" && PRIVATE_USE.test(plain)) return { verdict: "FAIL", reason: "a private-use (icon font) glyph is drawn although basic glyphs were selected" };
  const why = def.colourWhy?.[mode] ? ` (${def.colourWhy[mode]})` : "";
  return { verdict: "PASS", reason: `all ${def.markers.length} expected fields present; colour ${drawn}${why}${mode === "basic-glyphs" ? "; no icon-font glyphs" : ""}` };
}

// --- the sun card, drawn from the widget's own cardRows --------------------------------------------------

const nearest256 = (hex) => {
  const [r, g, b] = [1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16));
  const cube = [0, 95, 135, 175, 215, 255];
  let best = 16;
  let bestDistance = Infinity;
  for (let index = 16; index < 256; index += 1) {
    const [cr, cg, cb] = index < 232
      ? [cube[Math.floor((index - 16) / 36)], cube[Math.floor((index - 16) / 6) % 6], cube[(index - 16) % 6]]
      : Array(3).fill(8 + (index - 232) * 10);
    const distance = (r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2;
    if (distance < bestDistance) {
      best = index;
      bestDistance = distance;
    }
  }
  return best;
};

const colourCode = (hex, layer, depth) => (depth === "truecolor"
  ? `${layer};2;${[1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16)).join(";")}`
  : `${layer};5;${nearest256(hex)}`);

export const spanAnsi = ({ text, fg, bg, bold }, depth) => {
  const codes = [...(bold ? ["1"] : []), ...(fg ? [colourCode(fg, 38, depth)] : []), ...(bg ? [colourCode(bg, 48, depth)] : [])];
  return codes.length ? `\u001b[${codes.join(";")}m${text}\u001b[0m` : text;
};

export const SAMPLE_SNAPSHOT = {
  goal: { id: "G001", title: "Fix the quarterly export so totals match", objective: "x", status: "active" },
  criteria: [
    { id: "C001", text: "rows kept", status: "pass" },
    { id: "C002", text: "totals match", status: "pass" },
    { id: "C003", text: "pdf renders", status: "pending" },
  ],
  evidence: [],
  gate: { open: false, reasons: ["C002 evidence R007 is stale: report/export.py changed after the run (re-run the tests)"], source: "session" },
  stages: [
    { key: "plan", state: "done" }, { key: "runs", state: "done" }, { key: "review", state: "active" },
    { key: "gate", state: "todo" }, { key: "handoff", state: "todo" },
  ],
  receipts: [
    { id: "R007", exit: 0, command: "pytest -q", at: "2026-11-10T05:00:00+00:00", stale: true, cited_by: ["C002"], stale_reason: "report/export.py changed after the run" },
    { id: "R006", exit: 1, command: "pytest -q", at: "2026-11-10T04:58:00+00:00", stale: false, cited_by: [] },
    { id: "R004", exit: 0, command: "pytest -q", at: "2026-11-10T04:50:00+00:00", stale: false, cited_by: ["C001"] },
  ],
};

const sampleRecord = (now) => ({
  v: 1,
  pid: process.pid,
  at: Math.floor(now / 1000),
  since: Math.floor(now / 1000) - 300,
  title: SAMPLE_SNAPSHOT.goal.title,
  status: "active",
  working: false,
  stages: SAMPLE_SNAPSHOT.stages.map(({ key, state }) => [key, state]),
  runs: [["R004 ✓", "ok"], ["R006 ✗ exit 1", "bad"], ["R007 stale", "warn"]],
  passed: 2,
  total: 3,
  gate: false,
  next: "re-run the tests; R007 is stale",
  route: "litwork",
  branch: "main",
  context: 42,
  skills: ["litwork", "rules"],
  lanes: [],
});

// The card as the widget would hand it to Ink, written as ANSI at the depth the environment supports.
// The form follows the widget's own size gate: the whole card, the one-line form, or "" on a terminal too small
// for a badge.
export async function renderSunCard({ env, cols, rows, now = Date.now() }) {
  const widget = await import(widgetUrl);
  const form = widget.formFor(cols, rows);
  if (form === "none") return "";
  const model = widget.toModel(sampleRecord(now), now, () => true);
  const rich = widget.isRich(env, undefined);
  const caps = widget.hasRoundCaps(env, "auto", () => false);
  const depth = /truecolor|24bit/i.test(env.COLORTERM ?? "") ? "truecolor" : "256";
  const paint = (row) => row.map((span) => spanAnsi(span, depth)).join("");
  if (form === "compact") return paint(widget.compactRow(model, { width: Math.max(3, Math.min(widget.MAX_WIDTH, cols - 4)), now, rich, caps }));
  const width = Math.min(widget.MAX_WIDTH, cols - 4);
  return widget.cardRows(model, { width, t: null, now, rich, caps, rows }).map(paint).join("\n");
}

// --- ANSI to a PNG ----------------------------------------------------------------------------------------

const PALETTE = ["#2b2039", "#ff5c8a", "#4fe0a5", "#ffcc66", "#7aa2ff", "#d18cff", "#5fe1ff", "#d9cfe6",
  "#6f5d86", "#ff86a8", "#82f3c6", "#ffe08a", "#a3c0ff", "#e3b0ff", "#93efff", "#ffffff"];
const FG = "#e9e0f5";
const WIN = "#1a1124";

const indexed = (n) => {
  if (n < 16) return PALETTE[n];
  if (n < 232) {
    const cube = [0, 95, 135, 175, 215, 255];
    const i = n - 16;
    return `rgb(${cube[Math.floor(i / 36)]},${cube[Math.floor(i / 6) % 6]},${cube[i % 6]})`;
  }
  const v = 8 + (n - 232) * 10;
  return `rgb(${v},${v},${v})`;
};

const wide = (cp) => (cp >= 0x1100 && cp <= 0x115f) || (cp >= 0x2e80 && cp <= 0xa4cf) || (cp >= 0xac00 && cp <= 0xd7a3)
  || (cp >= 0xf900 && cp <= 0xfaff) || (cp >= 0xff00 && cp <= 0xff60) || (cp >= 0x1f300 && cp <= 0x1faff) || cp === 0x26a1;
const esc = (text) => text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

export function ansiLines(ansi) {
  const lines = [[]];
  let style = {};
  const apply = (params) => {
    const p = params === "" ? [0] : params.split(/[;:]/).map(Number);
    for (let i = 0; i < p.length; i += 1) {
      const c = p[i];
      if (c === 0) style = {};
      else if (c === 1) style = { ...style, bold: true };
      else if (c === 2) style = { ...style, dim: true };
      else if (c === 3) style = { ...style, italic: true };
      else if (c === 7) style = { ...style, inverse: true };
      else if (c === 22) style = { ...style, bold: false, dim: false };
      else if (c >= 30 && c <= 37) style = { ...style, fg: PALETTE[c - 30] };
      else if (c >= 90 && c <= 97) style = { ...style, fg: PALETTE[c - 82] };
      else if (c >= 40 && c <= 47) style = { ...style, bg: PALETTE[c - 40] };
      else if (c >= 100 && c <= 107) style = { ...style, bg: PALETTE[c - 92] };
      else if (c === 39) style = { ...style, fg: undefined };
      else if (c === 49) style = { ...style, bg: undefined };
      else if (c === 38 || c === 48) {
        const key = c === 38 ? "fg" : "bg";
        if (p[i + 1] === 5) { style = { ...style, [key]: indexed(p[i + 2] ?? 0) }; i += 2; }
        else if (p[i + 1] === 2) { style = { ...style, [key]: `rgb(${p[i + 2] ?? 0},${p[i + 3] ?? 0},${p[i + 4] ?? 0})` }; i += 4; }
      }
    }
  };
  for (let i = 0; i < ansi.length;) {
    const match = /^\u001b\[([0-9;:]*)([@-~])/.exec(ansi.slice(i, i + 64));
    if (ansi[i] === "\u001b" && match) {
      if (match[2] === "m") apply(match[1]);
      i += match[0].length;
      continue;
    }
    if (ansi[i] === "\u001b") { i += 2; continue; }
    const ch = String.fromCodePoint(ansi.codePointAt(i));
    i += ch.length;
    if (ch === "\n") lines.push([]);
    else if (ch >= " ") lines.at(-1).push({ ch, ...style });
  }
  return lines;
}

const cellCss = (cell) => {
  let fg = cell.fg ?? FG;
  let bg = cell.bg;
  if (cell.inverse) [fg, bg] = [bg ?? WIN, fg];
  return `color:${fg}${bg ? `;background:${bg}` : ""}${cell.bold ? ";font-weight:700" : ""}${cell.dim ? ";opacity:.6" : ""}${cell.italic ? ";font-style:italic" : ""}`;
};

export const lineWidth = (cells) => cells.reduce((sum, cell) => sum + (wide(cell.ch.codePointAt(0)) ? 2 : 1), 0);

export function ansiToHtml(ansi) {
  return ansiLines(ansi).map((cells) => {
    let out = "";
    let run = null;
    const flush = () => { if (run) out += `<span style="${run.css}">${esc(run.text)}</span>`; run = null; };
    for (const cell of cells) {
      const css = cellCss(cell);
      if (wide(cell.ch.codePointAt(0))) {
        flush();
        out += `<span class="w" style="${css}">${esc(cell.ch)}</span>`;
      } else if (cell.ch.codePointAt(0) > 0x7e) {
        // A glyph the monospace font lacks falls back to a font of another width and would push the rest of the row,
        // so every non-ASCII glyph sits in a cell of exactly one column.
        flush();
        out += `<span class="c" style="${css}">${esc(cell.ch)}</span>`;
      } else if (run && run.css === css) run.text += cell.ch;
      else { flush(); run = { css, text: cell.ch }; }
    }
    flush();
    return `<div class="l">${out || " "}</div>`;
  }).join("");
}

const LINE = 21;
const CELL = 9.1;

const fontFace = (family, weight, file) => {
  const full = path.join(os.homedir(), "Library", "Fonts", file);
  return fs.existsSync(full) ? `@font-face{font-family:${family};font-weight:${weight};src:url("${pathToFileURL(full).href}")}` : "";
};

const pageCss = () => `${fontFace("TermMono", 400, "JetBrainsMonoNerdFontMono-Regular.ttf")}${fontFace("TermMono", 700, "JetBrainsMonoNerdFontMono-Bold.ttf")}${fontFace("TermKo", 400, "D2CodingLigatureNerdFontMono-Regular.ttf")}
html,body{margin:0;background:#120b1a}body{padding:24px}
.win{display:inline-block;vertical-align:top;margin:0 18px 22px 0;border-radius:10px;background:${WIN};border:1px solid #3b2953;overflow:hidden}
.bar{padding:6px 14px;background:#231732;border-bottom:1px solid #3b2953;color:#a593bd;font:600 12.5px/20px TermMono,Menlo,monospace}
.bar b.PASS{color:#4fe0a5}.bar b.FAIL{color:#ff5c8a}.bar b.NOT-RUN{color:#ffcc66}
.term{padding:12px 16px;font:15px/${LINE}px TermMono,TermKo,Menlo,"Apple SD Gothic Neo",monospace;color:${FG};font-variant-ligatures:none}
.l{white-space:pre;height:${LINE}px}.w{display:inline-block;width:2ch;text-align:center}.c{display:inline-block;width:1ch;text-align:center;overflow:visible;vertical-align:top}`;

const windowHtml = (ansi, label, verdict) => {
  const cells = ansiLines(ansi);
  const cols = Math.max(24, ...cells.map(lineWidth));
  const width = Math.ceil(cols * CELL) + 34;
  return {
    width,
    height: Math.max(1, cells.length) * LINE + 24 + 34,
    html: `<section class="win" style="width:${width}px"><div class="bar">${esc(label)}${verdict ? ` <b class="${verdict}">${verdict}</b>` : ""}</div><div class="term">${ansiToHtml(ansi) || '<div class="l"> </div>'}</div></section>`,
  };
};

export function pageFor(items, { columns = 1 } = {}) {
  const windows = items.map((item) => windowHtml(item.ansi, item.label, item.verdict));
  const rowsOf = Array.from({ length: Math.ceil(windows.length / columns) }, (_, r) => windows.slice(r * columns, r * columns + columns));
  const width = Math.max(...rowsOf.map((row) => row.reduce((sum, w) => sum + w.width + 20, 0))) + 48;
  const height = rowsOf.reduce((sum, row) => sum + Math.max(...row.map((w) => w.height)) + 22, 0) + 60;
  return { html: `<!doctype html><html><head><meta charset="utf-8"><style>${pageCss()}</style></head><body>${rowsOf.map((row) => `<div>${row.map((w) => w.html).join("")}</div>`).join("")}</body></html>`, width, height };
}

export function chromePath() {
  const found = [process.env.CHROME_PATH, "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    .filter(Boolean).find((candidate) => fs.existsSync(candidate));
  return found || null;
}

// One page to one PNG with headless Chrome. The keychain flags keep macOS from asking the user for a password.
export function renderPng(items, png, workDir, { columns = 1 } = {}) {
  const chrome = chromePath();
  if (!chrome) return { ok: false, reason: "no Chrome found (set CHROME_PATH)" };
  const page = pageFor(items, { columns });
  fs.mkdirSync(workDir, { recursive: true });
  const file = path.join(workDir, `page-${path.basename(png)}.html`);
  fs.writeFileSync(file, page.html);
  fs.mkdirSync(path.dirname(png), { recursive: true });
  const result = spawnSync(chrome, [
    "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
    "--use-mock-keychain", "--password-store=basic", `--user-data-dir=${path.join(workDir, "chrome-profile")}`,
    "--force-device-scale-factor=2", `--window-size=${page.width},${page.height}`, "--virtual-time-budget=2500",
    `--screenshot=${png}`, pathToFileURL(file).href,
  ], { encoding: "utf8", timeout: 60000 });
  return fs.existsSync(png) ? { ok: true } : { ok: false, reason: `Chrome wrote no PNG (exit ${result.status}${result.error ? `, ${result.error.message}` : ""})` };
}
