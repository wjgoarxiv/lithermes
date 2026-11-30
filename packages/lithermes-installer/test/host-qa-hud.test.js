const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const test = require("node:test");

const script = path.resolve(__dirname, "..", "qa", "host-qa.mjs");
const lib = () => import("../qa/lib/host-hud.mjs");

const TC = "\u001b[1;38;2;255;99;55mLIT\u001b[0m \u001b[38;2;215;247;91mgate CLOSED\u001b[0m quarterly export";
const IDX = "\u001b[1;38;5;203mLIT\u001b[0m gate CLOSED quarterly export";

test("--dry lists every HUD surface, its modes, and which one needs Hermes", () => {
  const run = spawnSync(process.execPath, [script, "--dry"], { encoding: "utf8" });
  assert.equal(run.status, 0, run.stderr);
  const { hud } = JSON.parse(run.stdout);
  assert.deepEqual(hud.modes, ["truecolor", "256color", "basic-glyphs"]);
  assert.deepEqual(hud.surfaces.map((item) => item.surface), ["sun-card", "slash-card", "slash-card-tui", "banner", "status-bar"]);
  assert.deepEqual(hud.surfaces.filter((item) => item.needsHost).map((item) => item.surface), ["banner", "status-bar"]);
  assert.ok(hud.surfaces.every((item) => item.hostTurns === 0), "no HUD capture costs a model turn");
  assert.ok(hud.silentNoOps.length >= 4);
  assert.equal("budget" in hud, false, "the HUD costs no model turn, so dry names no budget for it");
});

test("judgeCapture passes a good capture and names what is wrong with a bad one", async () => {
  const { judgeCapture, SURFACES } = await lib();
  const card = SURFACES.find((item) => item.surface === "slash-card");
  assert.equal(judgeCapture(card, "truecolor", TC).verdict, "PASS");
  assert.match(judgeCapture(card, "truecolor", "").reason, /draws nothing/);
  assert.match(judgeCapture(card, "truecolor", "LIT only").reason, /expected fields missing/);
  assert.match(judgeCapture(card, "truecolor", IDX).reason, /no 38;2;/);
  assert.equal(judgeCapture(card, "256color", IDX).verdict, "PASS");
  assert.match(judgeCapture(card, "256color", TC).reason, /256-colour capture needs 38;5; and no 38;2;/);
  assert.match(judgeCapture(card, "basic-glyphs", `${TC} `).reason, /private-use/);
  assert.equal(judgeCapture(card, "basic-glyphs", TC).verdict, "PASS");
});

test("the sun card is a plain card without colour, hidden below its size, and round-capped only when asked", async () => {
  const { judgeCapture, renderSunCard, SURFACES } = await lib();
  const def = SURFACES.find((item) => item.surface === "sun-card");
  const base = { LITHERMES_HUD_GLYPHS: "round", TERM: "xterm-256color", LANG: "en_US.UTF-8" };
  const truecolor = await renderSunCard({ env: { ...base, COLORTERM: "truecolor" }, cols: 120, rows: 40 });
  const plain = await renderSunCard({ env: base, cols: 120, rows: 40 });
  const basic = await renderSunCard({ env: { ...base, COLORTERM: "truecolor", LITHERMES_HUD_GLYPHS: "basic" }, cols: 120, rows: 40 });
  assert.equal(judgeCapture(def, "truecolor", truecolor).verdict, "PASS", judgeCapture(def, "truecolor", truecolor).reason);
  assert.equal(judgeCapture(def, "256color", plain).verdict, "PASS", judgeCapture(def, "256color", plain).reason);
  assert.equal(judgeCapture(def, "basic-glyphs", basic).verdict, "PASS", judgeCapture(def, "basic-glyphs", basic).reason);
  assert.match(truecolor, //);
  assert.doesNotMatch(basic, /[-]/u);
  const tiny = await renderSunCard({ env: { ...base, COLORTERM: "truecolor" }, cols: 40, rows: 15 });
  assert.equal(tiny, "");
  assert.equal(judgeCapture(def, "below-limit", tiny).verdict, "PASS");
  assert.equal(judgeCapture(def, "below-limit", truecolor).verdict, "FAIL");
});

test("ansiToHtml keeps colour, bold and wide characters, and a capture becomes a page", async () => {
  const { ansiToHtml, pageFor } = await lib();
  const html = ansiToHtml("\u001b[1;38;2;1;2;3mA\u001b[0m 한\n\u001b[38;5;196mB");
  assert.match(html, /color:rgb\(1,2,3\);font-weight:700/);
  assert.match(html, /<span class="w"[^>]*>한<\/span>/);
  assert.match(html, /color:rgb\(255,0,0\)/);
  const page = pageFor([{ ansi: TC, label: "slash-card / truecolor", verdict: "PASS" }, { ansi: IDX, label: "x", verdict: "FAIL" }], { columns: 2 });
  assert.match(page.html, /slash-card \/ truecolor <b class="PASS">PASS/);
  assert.ok(page.width > 300 && page.height > 60);
});

test("one colour rule: the table says what each surface's own source draws, and a host surface only has to draw colour", async () => {
  const { judgeCapture, SURFACES } = await lib();
  const tui = SURFACES.find((item) => item.surface === "slash-card-tui");
  const banner = SURFACES.find((item) => item.surface === "banner");
  const status = SURFACES.find((item) => item.surface === "status-bar");
  const tuiPass = judgeCapture(tui, "truecolor", IDX.replace("quarterly export", "quarterly export"));
  assert.equal(tuiPass.verdict, "PASS");
  assert.match(tuiPass.reason, /hud_card\.py:119-121/);
  assert.equal(judgeCapture(tui, "truecolor", TC).verdict, "FAIL", "the lean form never uses 38;2;");
  const hosted = "\u001b[38;5;111mLitHermes\u001b[0m";
  assert.match(judgeCapture(banner, "truecolor", hosted).reason, /colour 256 \(the host's own choice/);
  assert.equal(judgeCapture(banner, "truecolor", hosted).verdict, "PASS");
  assert.equal(judgeCapture(banner, "256color", hosted).verdict, "PASS");
  assert.match(judgeCapture(banner, "256color", "\u001b[38;2;1;2;3mLitHermes").reason, /38;2; truecolor in a 256-colour terminal/);
  assert.match(judgeCapture(banner, "truecolor", "LitHermes").reason, /no colour sequence at all/);
  const row = " ─ ready │ model-x 4.7 high │ 1m 28s │ voice off ─";
  assert.equal(judgeCapture(status, "basic-glyphs", `\u001b[38;5;103m${row}`).verdict, "PASS");
  assert.match(fs.readFileSync(script, "utf8"), /"TMUX", "TMUX_PANE"/);
});

test("--hud without --out is refused, and --budget is refused for --hud because it would do nothing", () => {
  const refused = spawnSync(process.execPath, [script, "--hud"], { encoding: "utf8" });
  assert.notEqual(refused.status, 0);
  assert.match(refused.stderr, /--out/);
  const budget = spawnSync(process.execPath, [script, "--hud", "--out", os.tmpdir(), "--budget", "2"], { encoding: "utf8" });
  assert.notEqual(budget.status, 0);
  assert.match(budget.stderr, /--budget does nothing for --hud/);
});

test("below the frame width the slash card must not draw a row wider than the terminal", async () => {
  const { judgeCapture, SURFACES } = await lib();
  const card = SURFACES.find((item) => item.surface === "slash-card");
  const fits = "\u001b[38;5;203mLIT\u001b[0m goal: short\nnext step";
  const wrapped = `LIT goal ${"x".repeat(60)}`;
  assert.equal(judgeCapture(card, "below-limit", fits).verdict, "PASS");
  assert.match(judgeCapture(card, "below-limit", wrapped).reason, /wide in a 56-column terminal/);
});
