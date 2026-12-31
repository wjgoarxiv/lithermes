const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { pathToFileURL } = require("node:url");
const { test } = require("node:test");

const packageRoot = path.resolve(__dirname, "..");
const cli = path.join(packageRoot, "bin", "lithermes.js");
const source = path.join(packageRoot, "assets", "lithermes-plugin", "tui-widgets", "lit-card.mjs");
const load = () => import(pathToFileURL(source).href);
const NOW = 1_900_000_000_000;
const { version: VERSION } = require("../package.json");
const STAGES = [["plan", "done"], ["runs", "done"], ["review", "active"], ["gate", "todo"], ["handoff", "todo"], ["resume", "todo"]];
const record = (over = {}) => ({
  v: 1, pid: process.pid, at: NOW / 1000, since: NOW / 1000 - 17, working: true, title: "Fix the quarterly export so totals match",
  status: "active", passed: 2, total: 3, gate: false, next: "C003 has no scenario evidence yet", stages: STAGES, version: VERSION,
  runs: [["R004 ✓", "ok"], ["R006 ✗ exit 1", "bad"]], ...over,
});
const text = (row) => row.map((span) => span.text).join("");
const paint = (rows) => rows.map((row) => row.map((span) => JSON.stringify([span.text, span.fg, span.bg])).join("")).join("\n");
const SUN = /[▁▂▃▄▅▆▇]/u;
const hexes = (rows) => rows.flat().filter((span) => span.fg || span.bg).length;

const LANES = [
  { name: "review the rounding", state: "running", since: NOW / 1000 - 40, calls: 6 },
  { name: "run the CLI on sample data", state: "ok", since: NOW / 1000 - 40, ended: NOW / 1000 - 9, calls: 1 },
  { name: "한국어 보고서 문장 확인", state: "bad", since: NOW / 1000 - 40, ended: NOW / 1000 - 3 },
];
const FULL = {
  route: "lit-loop", branch: "fix/totals", context: 31.4, tool: ["terminal", NOW / 1000 - 4], skills: ["lit-loop", "debugging"], lanes: LANES,
};
const CAP = /[]/u;
const joined = (rows) => rows.map(text).join("\n");
// The record's own states, as the card can meet them.
const STATES = {
  working: {}, full: FULL, review: { stages: STAGES, ...FULL, lanes: [] }, rest: { working: false, runs: [["R004 ✓", "ok"]] },
  failed: { working: false }, stale: { working: false, runs: [["R001 ⚠ stale", "warn"], ["R002 ✓", "ok"]], context: 91 },
  ready: { working: false, passed: 0, runs: [] }, idle: { working: false, at: NOW / 1000 - 900, runs: [] },
  done: { working: false, status: "complete", passed: 3, gate: true, stages: STAGES.map(([key]) => [key, "done"]), runs: [["R004 ✓", "ok"]] },
};

test("every row is exactly the card's width, at every size, in every state and with wide text", async () => {
  const card = await load();
  for (const title of ["short", "분기 내보내기 합계가 맞도록 고치고 보고서까지 다시 만들기", "x".repeat(200), "a🔥b é \u001b[31mred​ ⚡"]) {
    for (let width = card.MIN_COLS - 4; width <= card.MAX_WIDTH; width += 1) {
      for (const over of Object.values(STATES)) {
        const lanes = over.lanes?.map((lane) => ({ ...lane, name: title }));
        const model = card.toModel(record({ ...over, title, next: title, branch: title, ...(lanes ? { lanes } : {}) }), NOW);
        for (const rows of [20, 27, 40]) {
          const shown = card.cardRows(model, { width, t: 2.5, now: NOW, caps: width % 2 === 0, rows });
          assert.ok(shown.length >= 7 && shown.length <= 13 && shown.length <= rows - 8, `${shown.length} rows of ${rows}`);
          for (const row of shown) {
            assert.equal(card.textWidth(text(row)), width, `${width} ${title}: ${text(row)}`);
            assert.match(text(row), /^[╭│╰].*[╮│╯]$/u);
          }
        }
        assert.equal(card.cardRows(model, { width, t: 2.5, now: NOW, rich: false }).length, 6);
      }
    }
  }
});

test("the context gauge moves at every percent, round and square, at the same width", async () => {
  const card = await load();
  const gaugeOf = (context, caps) => {
    const model = card.toModel(record({ context }), NOW);
    const foot = card.cardRows(model, { width: 100, t: null, now: NOW, caps }).at(-1);
    const from = foot.findIndex((span) => /^\d+% $/u.test(span.text));
    // Neighbouring spans of one colour merge, so the gauge is read as its eight cells.
    return foot.slice(from + 1).flatMap((span) => [...span.text].map((ch) => ({ text: ch, fg: span.fg, bg: span.bg }))).slice(0, 8);
  };
  for (const caps of [false, true]) {
    let before = JSON.stringify(gaugeOf(0, caps));
    for (let p = 1; p <= 100; p += 1) {
      const cells = gaugeOf(p, caps);
      assert.equal(card.textWidth(text(cells)), 8, `${p}% ${caps}`);
      assert.ok(!caps || (cells[0].text === "" && cells[7].text === ""), `${p}% keeps its caps`);
      const now = JSON.stringify(cells);
      assert.notEqual(now, before, `ctx ${p}% looks like ${p - 1}% (${caps ? "round" : "square"})`);
      before = now;
    }
    const full = gaugeOf(100, caps);
    assert.ok(full.every((cell, i) => cell.text === (caps && i === 0 ? "" : caps && i === 7 ? "" : " ")), "full cells keep their glyphs");
  }
  const round = text(gaugeOf(30, true));
  assert.match(round, /[▏▎▍▌▋▊▉]/u, "round cells between the caps fill in eighths");
  assert.doesNotMatch(text(gaugeOf(30, false)), /[▏▎▍▌▋▊▉]/u, "square cells only brighten");
});

test("auto with no font draws no cap glyph and no bracket, auto with a font draws round, and square in the environment draws plain", async () => {
  const card = await load();
  const env = { HOME: "/nonexistent", XDG_DATA_HOME: "/nonexistent", TERM: "xterm-256color" };
  const withFont = card.hasRoundCaps(env, () => true);
  const noFont = card.hasRoundCaps(env, () => false);
  const asked = card.hasRoundCaps({ ...env, LITHERMES_HUD_GLYPHS: "square" }, () => true);
  assert.deepEqual([withFont, noFont, asked], [true, false, false]);
  const model = card.toModel(record(FULL), NOW);
  const drawn = (caps) => [...card.cardRows(model, { width: 100, t: 2, now: NOW, caps }), card.compactRow(model, { width: 100, now: NOW, caps })].map(text).join("\n");
  for (const caps of [noFont, asked]) {
    assert.doesNotMatch(drawn(caps), CAP, "no cap glyph where the rule says there is no font");
    assert.doesNotMatch(drawn(caps), /[[\]]/u, "and no bracket around a gauge");
  }
  assert.match(drawn(withFont), CAP);
  assert.doesNotMatch(drawn(withFont), /[[\]]/u);
  assert.equal(card.cardRows(model, { width: 100, t: 2, now: NOW, caps: false }).length, card.cardRows(model, { width: 100, t: 2, now: NOW, caps: true }).length, "the same rows either way");
});

test("lanes take only the rows the window has over 24", async () => {
  const card = await load();
  const model = card.toModel(record({ ...FULL, lanes: Array(9).fill(LANES[0]) }), NOW);
  for (let rows = 18; rows <= 60; rows += 1) {
    const shown = card.cardRows(model, { width: 100, t: 1, now: NOW, rows }).length;
    assert.ok(shown <= 7 + Math.max(0, Math.min(6, rows - 24)), `${shown} rows of ${rows}`);
    if (rows <= 24) assert.equal(shown, 7);
  }
  assert.equal(card.cardRows(model, { width: 100, t: 1, now: NOW, rows: 30 }).length, 13);
});

test("running lanes stay in view, the header counts every lane, and an idle lane moves down", async () => {
  const card = await load();
  const lane = (name, state) => ({ name, state, since: NOW / 1000 - 60, ...(state === "running" ? {} : { ended: NOW / 1000 - 5 }) });
  const lanes = [...Array.from({ length: 10 }, (_, i) => lane(`done ${i}`, "ok")), lane("late one", "running"), lane("late two", "running")];
  const model = card.toModel(record({ ...FULL, lanes, lane_count: 13 }), NOW);
  const shown = joined(card.cardRows(model, { width: 100, t: 1, now: NOW, rows: 30 }));
  assert.match(shown, /┬ 13 lanes in parallel/u);
  assert.match(shown, /late one/u);
  assert.match(shown, /late two/u);
  assert.match(shown, /11\/13 done/u);
  assert.match(shown, /\+\d+ more/u);
  const mixed = card.toModel(record({ ...FULL, lanes: [lane("first done", "ok"), lane("then stopped", "bad"), lane("still going", "running")] }), NOW);
  const order = joined(card.cardRows(mixed, { width: 100, t: 1, now: NOW, rows: 30 })).split("\n").filter((row) => /[├└]─ [●✓✗]/u.test(row));
  assert.deepEqual(order.map((row) => (row.match(/still going|then stopped|first done/u) || [""])[0]), ["still going", "then stopped", "first done"]);
  const honest = card.toModel(record({ ...FULL, lanes: [lane("one", "running")], lane_count: "13" }), NOW);
  assert.match(joined(card.cardRows(honest, { width: 100, t: 1, now: NOW, rows: 30 })), /┬ 1 lane /u, "a count that is not a number is ignored");
});

test("round is round everywhere and square is square everywhere", async () => {
  const card = await load();
  for (const [name, over] of Object.entries(STATES)) {
    const model = card.toModel(record(over), NOW);
    for (const width of [60, 80, 100]) {
      const round = card.cardRows(model, { width, t: null, now: NOW, caps: true });
      const square = card.cardRows(model, { width, t: null, now: NOW, caps: false });
      assert.doesNotMatch(joined(square), CAP, name);
      assert.doesNotMatch(joined(round) + joined(square), /[▯▮▰▱░▒▓]|\[[#█ -]/u, name);
      // The context gauge's eighth blocks exist only in the round form; they read as the square form's blank.
      assert.equal(joined(round).replace(/[▏▎▍▌▋▊▉]/gu, " ").replace(/[]/gu, " "), joined(square), "caps take the padding cells and move nothing");
      // Every filled run of the round card starts after a left cap and ends before a right one.
      for (const row of round) {
        const cells = row.flatMap((span) => [...span.text].map((ch) => ({ ch, filled: Boolean(span.bg) && span.bg !== "#1a1b26" })));
        cells.forEach((cell, i) => {
          if (cell.filled && !cells[i - 1].filled) assert.equal(cells[i - 1].ch, "", `${name}: ${text(row)}`);
          if (cell.filled && !cells[i + 1].filled) assert.equal(cells[i + 1].ch, "", `${name}: ${text(row)}`);
        });
      }
    }
  }
});

test("one rule for round caps, the same in the widget and in Python", async (t) => {
  const card = await load();
  for (const [i, row] of require("./fixtures/round-caps.json").entries()) {
    const home = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-caps."));
    t.after(() => fs.rmSync(home, { recursive: true, force: true }));
    for (const font of row.fonts ?? []) {
      fs.mkdirSync(path.dirname(path.join(home, "fonts", font)), { recursive: true });
      fs.writeFileSync(path.join(home, "fonts", font), "");
    }
    const env = { XDG_DATA_HOME: home, HOME: path.join(home, "none"), ...row.env };
    assert.equal(card.hasRoundCaps(env, () => card.hasIconFont(env, "linux")), row.round, `${i} ${row.name}`);
  }
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-caps."));
  t.after(() => fs.rmSync(home, { recursive: true, force: true }));
  fs.mkdirSync(path.join(home, "fonts"));
  fs.writeFileSync(path.join(home, "fonts", "HackNerdFont-Regular.ttf"), "");
  assert.equal(card.hasIconFont({ XDG_DATA_HOME: home, HOME: home }, "linux", 0), false, "the read is bounded");
  let asked = 0;
  for (const env of [{ TERM_PROGRAM: "ghostty" }, { SSH_CONNECTION: "x" }]) card.hasRoundCaps(env, () => { asked += 1; return true; });
  assert.equal(asked, 0, "the folders are not read when the answer is known");
});

test("the brand pill runs the Tokyo Night stops with tone-on-tone letters at 4.5:1 or better; the top edge adds the version, the one-line badge does not", async () => {
  const card = await load();
  for (const caps of [false, true]) {
    const rows = card.cardRows(card.toModel(record(FULL), NOW), { width: 100, t: 2, now: NOW, caps });
    const compact = card.compactRow(card.toModel(record(FULL), NOW), { width: 100, now: NOW, caps });
    for (const spans of [rows[0], compact]) {
      const letters = spans.flatMap((span) => [...span.text].map((ch) => ({ ch, fg: span.fg, bg: span.bg }))).filter(({ ch, bg }) => bg && /[LIT]/u.test(ch));
      assert.deepEqual(letters.slice(0, 3).map(({ ch }) => ch), ["L", "I", "T"]);
      for (const { ch, fg, bg } of letters.slice(0, 3)) {
        assert.ok(card.contrast(fg, bg) >= 4.5, `${ch} ${fg} on ${bg}`);
        assert.notEqual(fg, "#16161e", "brand letters take their cell's hue, not the flat ink");
      }
      // Flipped on purpose: the top edge reads `LIT v<version>`; the one-line form keeps the badge alone.
      if (spans === compact) assert.doesNotMatch(text(spans), /LIT v\d/u, "the one-line badge shows no version");
      else assert.match(text(spans), new RegExp(`LIT v${VERSION.replaceAll(".", "\\.")}`, "u"), "the top edge shows the version");
    }
    const pillBgs = rows[0].filter((span) => span.bg).map((span) => span.bg);
    assert.equal(pillBgs[0], "#7dcfff");
  }
  for (const bg of ["#7dcfff", "#7aa2f7", "#bb9af7", "#f7768e", "#9ab8fb"]) {
    for (const ch of ["L", "."]) assert.ok(card.contrast(card.toneInk(bg, ch), bg) >= 4.5, `${ch} on ${bg}`);
  }
});

test("the card shows what the record holds and leaves out what it does not", async () => {
  const card = await load();
  const show = (over, t = 2) => joined(card.cardRows(card.toModel(record(over), NOW), { width: 100, t, now: NOW, caps: false }));
  const full = show(FULL);
  for (const part of [new RegExp(`🔥 LIT v${VERSION.replaceAll(".", "\\.")} {2}· lit-loop`, "u"), /● 1 lane 0:17/, /terminal · 0:04/, /┬ 3 lanes in parallel +2\/3 done/, /├─ ● review the rounding/,
    /└─ ✓ run the CLI on sample.*done 0:31 · 1 call/, /├─ ✗ 한국어 보고서 문장 확인.*stopped 0:37/, /skills +lit-loop +debugging/, /ctx 31% +· gate CLOSED · ⎇ fix\/totals/]) assert.match(full, part);
  assert.match(full, /━━━━━━ running 0:40 · 6 calls/, "a lane without a known end is a line, not a gauge");
  const bare = show({});
  assert.doesNotMatch(bare, /ctx|⎇|skills|lanes|terminal/);
  assert.match(bare, /· goal/);
  assert.match(joined(card.cardRows(card.toModel(record({ ...FULL, lanes: Array(9).fill(LANES[0]) }), NOW), { width: 100, t: 1, now: NOW, rows: 40 })), /└─ \+5 more/);
  assert.doesNotMatch(full, /⚡/, "skill chips carry no bolt");
  const rest = show({ ...FULL, working: false }, null);
  assert.doesNotMatch(rest, /terminal|0:40/, "a finished turn runs no tool, and at rest no clock stands still");
  const gone = card.toModel(record(FULL), NOW, () => false);
  assert.deepEqual(gone.lanes.map((lane) => lane.state), ["bad", "ok", "bad"], "a lane of a process that is gone does not run");
  const hostile = card.toModel(record({ route: "a\u001b[2J", branch: "x\u001b]0;y\u0007", context: "9", tool: ["\u001b", 1], skills: ["ok", "\u0007"], lanes: [{ name: "n", state: "odd", since: 1 }, null, { name: "\u001b[31mq", state: "ok", since: 5 }] }), NOW);
  assert.deepEqual([hostile.route, hostile.context, hostile.tool, hostile.skills, hostile.lanes.length], ["", null, null, ["ok"], 1]);
  assert.doesNotMatch(JSON.stringify(hostile), /\\u001b|\\u0007/u);
});

test("each state says so on the top edge, and the ones that wait for the user colour the frame", async () => {
  const card = await load();
  const rows = (name) => card.cardRows(card.toModel(record(STATES[name]), NOW), { width: 100, t: null, now: NOW });
  const words = { working: "REVIEW ●", full: "1 LANE ●", rest: "YOUR TURN ◆", failed: "RUN FAILED ✗", stale: "STALE RUN ▲", ready: "READY ○", idle: "IDLE ○", done: "DONE ✓" };
  for (const [name, word] of Object.entries(words)) assert.ok(text(rows(name)[0]).includes(` ${word} `), `${name}: ${text(rows(name)[0])}`);
  const corner = (name) => rows(name)[0][0].fg;
  assert.equal(new Set(["working", "rest", "failed", "stale", "idle"].map(corner)).size, 5);
  assert.equal(corner("rest"), "#ff8f3c");
});

test("the scene stands only in cells no text uses: stars and sea three cells clear of words", async () => {
  const card = await load();
  for (const over of Object.values(STATES)) {
    for (const title of ["one", "a longer goal that names a file and a run", "y".repeat(58)]) {
      const model = card.toModel(record({ ...over, title }), NOW);
      for (let width = 44; width <= 100; width += 1) {
        const body = card.cardRows(model, { width, t: 4, now: NOW }).slice(1, -1).map((row) => text(row).slice(2, -2));
        if (!SUN.test(body.join(""))) continue;
        for (const row of body.slice(-3)) {
          assert.doesNotMatch(row, /[\p{L}\p{N}]\s{0,1}[▁-█]/u, row);
        }
      }
    }
  }
  const grids = [0, 1, 2].map(() => Array.from({ length: 90 }, () => ({ ch: " " })));
  grids[1][62] = { ch: "x" };
  assert.equal(card.paintScene(grids, 55, 1), false, "one taken cell keeps the sun away");
  assert.equal(grids.flat().filter((cell) => cell.ch !== " ").length, 1, "and then nothing is painted");
});

test("motion is colour for shape glyphs and ASCII for the rest; rest is the same picture twice", async () => {
  const card = await load();
  const model = card.toModel(record(), NOW);
  const frame = (t) => card.cardRows(model, { width: 100, t, now: NOW });
  const frames = Array.from({ length: 48 }, (_, i) => frame(i / 4));
  assert.ok(new Set(frames.map(paint)).size > 40, "frames differ");
  const shapes = frames.map((rows) => rows.map((row) => [...text(row)].map((ch) => (ch.charCodeAt(0) > 126 ? ch : " ")).join("")).join("\n"));
  assert.equal(new Set(shapes).size, 1, "no shape glyph ever changes");
  assert.equal(paint(frame(null)), paint(card.cardRows(model, { width: 100, t: null, now: NOW + 5000 })), "the resting picture does not depend on the clock");
  assert.match(frame(null).map(text).join("\n"), SUN);
  assert.match(card.cardRows(model, { width: 76, t: 1, now: NOW }).map(text).join("\n"), SUN, "an 80-column terminal has room beside short rows");
  assert.doesNotMatch(card.cardRows(model, { width: 60, t: 1, now: NOW }).map(text).join("\n"), SUN);
});

test("no scene, no colour and no round cap without a dark truecolor terminal", async () => {
  const card = await load();
  const env = { COLORTERM: "truecolor", TERM: "xterm-256color", LANG: "en_US.UTF-8" };
  assert.equal(card.isRich(env, "#e6edf3"), true);
  assert.equal(card.isRich({ ...env, NO_COLOR: "" }, "#e6edf3"), false);
  assert.equal(card.isRich({ ...env, COLORTERM: "" }, "#e6edf3"), true, "a 256-colour terminal draws the same card");
  assert.equal(card.isRich({ ...env, COLORTERM: "", TERM: "xterm" }, "#e6edf3"), false, "a terminal that names no colour depth stays plain");
  assert.equal(card.isRich({ ...env, LANG: "C" }, "#e6edf3"), false);
  assert.equal(card.isRich({ ...env, TERM: "dumb" }, "#e6edf3"), false);
  assert.equal(card.isRich(env, "#1a1a1a"), false, "a light theme has dark text");
  for (const [name, value] of [["HERMES_TUI_LIGHT", "1"], ["HERMES_TUI_THEME", "light"], ["HERMES_TUI_BACKGROUND", "#fdf6e3"], ["COLORFGBG", "0;15"]]) {
    assert.equal(card.isRich({ ...env, [name]: value }, "#e6edf3"), false, name);
  }
  assert.equal(card.isRich({ ...env, COLORFGBG: "15;0" }, "#e6edf3"), true);
  const model = card.toModel(record(), NOW);
  const plain = card.cardRows(model, { width: 100, t: 3, now: NOW, rich: false });
  assert.equal(hexes(plain), 0);
  assert.doesNotMatch(plain.map(text).join("\n"), SUN);
});

test("the plain card says what the record says, as before", async () => {
  const card = await load();
  const show = (over) => joined(card.cardRows(card.toModel(record(over), NOW), { width: 100, t: null, now: NOW, rich: false }));
  assert.equal(show({}).split("\n")[3].trimEnd(), `│ ${"proof #####--- 2/3 criteria R004 ✓ R006 ✗ exit 1".padEnd(96)} │`);
  // Flipped on purpose: the plain top edge carries the version after LIT too (it read `LIT · goal` before).
  assert.match(show({}), new RegExp(`LIT v${VERSION.replaceAll(".", "\\.")} · goal ─+ WORK ● ─╮\\n│ plan ✓ ━━ runs ✓ ━━ \\[review\\] ── gate · ── handoff ·`, "u"));
  assert.match(show({ version: undefined }), /LIT · goal ─+ WORK ● ─╮/);
  assert.match(show({ working: false }), /YOUR TURN/);
  assert.match(show({ working: false, status: "complete", gate: true }), /DONE ✓[^]*gate OPEN ✓/);
  assert.match(show({ runs: [] }), /no signed runs yet/);
});

// Every stage behind it and a turn running: the card has nothing to name but the work itself.
const GENERAL = { stages: STAGES.map(([key]) => [key, key === "resume" ? "todo" : "done"]), gate: true, passed: 3 };
const saysFire = (card, line) => card.FIRE_WORDS.find((word) => line.includes(` ${word} ●`));

test("while the model works and no stage is active, a fire word stands where the general word stood", async () => {
  const card = await load();
  assert.equal(new Set(card.FIRE_WORDS).size, 32);
  const { HUD_ACCENTS, renderSkinYaml } = require("../src/lib/skins");
  const skin = renderSkinYaml(HUD_ACCENTS[0]).match(/thinking_verbs: \[(.*)\]/)[1].split(", ");
  assert.deepEqual(card.FIRE_WORDS.map((word) => word.toLowerCase()), skin.slice(0, 32), "the words of the skins");
  const model = card.toModel(record(GENERAL), NOW);
  for (const [name, draw] of Object.entries({
    framed: (over) => card.cardRows(model, { width: 100, t: 2, now: NOW, ...over }),
    plain: (over) => card.cardRows(model, { width: 100, t: 2, now: NOW, rich: false, ...over }),
    line: (over) => [card.compactRow(model, { width: 100, now: NOW, ...over })],
  })) {
    const seen = new Set();
    for (let i = 0; i < 32; i += 1) {
      const rows = draw({ now: NOW + i * 10_000 });
      const word = saysFire(card, text(rows[0]));
      assert.ok(word, `${name}: ${text(rows[0])}`);
      assert.doesNotMatch(joined(rows), /WORK ●/u, name);
      assert.equal(joined(rows).split("🔥").length, joined(draw({ fire: false })).split("🔥").length, `${name}: no second flame`);
      seen.add(word);
    }
    assert.equal(seen.size, 32, `${name}: every word takes its turn`);
    assert.equal(text(draw({ now: NOW })[0]), text(draw({ now: NOW + 9_999 })[0]), `${name}: a word stands ten seconds`);
    assert.ok(saysFire(card, text(draw({ t: null })[0])), `${name}: also with the motion off`);
    assert.match(text(draw({ fire: false })[0]), / WORK ● /u, `${name}: switched off, the general word`);
  }
});

test("a fire word never takes the place of a stage, a lane, a question, a rest, a fault or the end", async () => {
  const card = await load();
  const asks = { ...GENERAL, wait: "ANSWER Q1 ▸" };
  const lanes = { ...GENERAL, lanes: LANES };
  for (const [name, over] of Object.entries({ ...STATES, asks, lanes, over: { ...GENERAL, status: "complete" }, quiet: { ...GENERAL, working: false } })) {
    const model = card.toModel(record(over), NOW);
    const draw = (options) => [
      ...card.cardRows(model, { width: 100, t: 2, now: NOW, ...options }), card.compactRow(model, { width: 100, now: NOW, ...options }),
      ...(name === "lanes" ? [] : card.cardRows(model, { width: 100, t: 2, now: NOW, rich: false, ...options })),
    ].map(text).join("\n");
    assert.equal(draw({}), draw({ fire: false }), name);
  }
});

test("a fire word takes only the room it has: the same rows, the same width and no other word lost", async () => {
  const card = await load();
  for (const over of [GENERAL, { ...GENERAL, ...FULL, lanes: [], restart: "restart to 9.9.9" }]) {
    const model = card.toModel(record(over), NOW);
    let kept = 0;
    for (let i = 0; i < 32; i += 1) {
      const now = NOW + i * 10_000;
      for (let width = 8; width <= card.MAX_WIDTH; width += 1) {
        const forms = [(fire) => [card.compactRow(model, { width, now, fire })]];
        if (width >= 30) forms.push((fire) => card.cardRows(model, { width, t: null, now, rich: false, fire }));
        if (width >= card.MIN_COLS) forms.push((fire) => card.cardRows(model, { width, t: null, now, fire }));
        forms.forEach((draw, form) => {
          const [before, after] = [draw(false), draw(true)].map((rows) => rows.map(text));
          assert.equal(after.length, before.length);
          assert.ok(form ? after.every((row) => card.textWidth(row) === width) : card.textWidth(after[0]) <= width, `${width}: ${after[0]}`);
          assert.deepEqual(after.slice(1), before.slice(1), "only the state word changes");
          const word = saysFire(card, after[0]);
          if (!word) kept += after[0].includes("WORK ●") ? 1 : 0;
          // The rule on the top edge gives the cells the longer word needs.
          const flat = (row) => row.replace(/─+/gu, "─");
          assert.equal(flat(after[0].replace(`${word} ●`, "WORK ●")), flat(before[0]), `${width}`);
        });
      }
    }
    assert.ok(kept > 0, "where no word fits, the general word stays");
  }
});

test("a record that cannot be true shows nothing or no work", async () => {
  const card = await load();
  assert.equal(card.toModel(null, NOW), null);
  assert.equal(card.toModel(record({ v: 2 }), NOW), null);
  assert.equal(card.toModel(record({ title: "" }), NOW), null);
  assert.equal(card.toModel(record(), NOW, () => false).working, false, "the writer's process is gone");
  assert.equal(card.toModel(record(), NOW + 31 * 60_000), null, "a turn that stopped reporting half an hour ago");
  assert.equal(card.toModel(record({ working: false }), NOW + 31 * 60_000), null, "a card nobody came back to");
  const hostile = card.toModel(record({ title: "t\u001b]0;x\u0007\n‮abc", runs: [["R1\u001b[2J", "ok"], ["R2", "nope"]], stages: [["plan", "weird"]] }), NOW);
  assert.doesNotMatch(JSON.stringify(hostile), /\\u001b|\\u0007|‮/u);
  assert.equal(hostile.runs.length, 1);
  assert.deepEqual(hostile.stages, []);
});

// --- the widget in a stand-in host -------------------------------------------------------------

function makeHost(t, { mode = null, value = record({ at: Date.now() / 1000, since: Date.now() / 1000 }), env = {} } = {}) {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-tui-card."));
  const active = path.join(home, "active.json");
  fs.mkdirSync(path.join(home, "lithermes", "tui-card"), { recursive: true });
  fs.writeFileSync(active, JSON.stringify({ session_id: "s-1" }));
  if (mode) fs.writeFileSync(path.join(home, "lithermes", "tui-card.json"), JSON.stringify({ mode }));
  const saved = { ...process.env };
  Object.assign(process.env, { HERMES_HOME: home, HERMES_TUI_ACTIVE_SESSION_FILE: active, COLORTERM: "truecolor", TERM: "xterm-256color", LANG: "en_US.UTF-8" });
  delete process.env.NO_COLOR;
  delete process.env.LC_ALL;
  delete process.env.LC_CTYPE;
  Object.assign(process.env, env);
  const timers = new Set();
  const realSet = globalThis.setInterval;
  const realClear = globalThis.clearInterval;
  globalThis.setInterval = (fn, ms) => { const id = { fn, ms }; timers.add(id); return id; };
  globalThis.clearInterval = (id) => timers.delete(id);
  const host = { home, active, timers, app: null, state: undefined, opened: 0, cleanup: null, reads: 0 };
  let effect = null;
  let deps = null;
  const sdk = {
    Box: "box", Text: "text", h: (type, props, ...children) => ({ type, props, children }),
    React: {
      useState: () => [0, () => { host.ticks = (host.ticks || 0) + 1; }],
      useRef: (value2) => (host.ref ??= { current: value2 }),
      useEffect: (fn, next) => { effect = fn; deps = next; },
    },
    defineWidgetApp: (app) => { host.app = app; return app; },
    openWidget: (app, state) => { host.opened += 1; host.state = state; },
    updateWidget: (app, fn) => { if (host.state !== undefined) host.state = fn(host.state); },
  };
  let last = null;
  let mounted = null;
  // Renders like React would: mounts the card, runs its effect when the dependencies changed, and unmounts it
  // (running the effect's cleanup) when the dock switches to the one-line form or to nothing.
  host.render = (cols = 100, rows = 40, color = "#e6edf3") => {
    const node = host.app.render({ state: host.state, cols, rows, t: { color: { text: color } } });
    if (!node) { host.cleanup?.(); host.cleanup = null; last = null; mounted = null; return null; }
    if (mounted && mounted !== node.type.name) { host.cleanup?.(); host.cleanup = null; last = null; }
    mounted = node.type.name;
    const tree = node.type(node.props);
    if (mounted === "Compact") return tree;
    if (!last || deps.some((value2, i) => value2 !== last[i])) { host.cleanup?.(); host.cleanup = effect() || null; last = deps; }
    return tree;
  };
  host.write = async (next) => {
    const card = await load();
    fs.writeFileSync(path.join(home, "lithermes", "tui-card", card.recordName("s-1")), JSON.stringify(next));
  };
  host.start = async () => {
    if (value) await host.write(value);
    (await load()).default(sdk);
  };
  // A macOS folder watch delivers a write up to about five seconds late on a busy machine (measured),
  // so the wait is on the card's state with a generous limit, not on a count of short sleeps.
  host.until = async (check, limitMs = 30000) => {
    const deadline = Date.now() + limitMs;
    while (!check() && Date.now() < deadline) await new Promise((done) => setTimeout(done, 50));
    assert.ok(check(), `state arrived within ${limitMs} ms`);
  };
  t.after(() => {
    globalThis[Symbol.for("lithermes.tui-card")]?.close();
    delete globalThis[Symbol.for("lithermes.tui-card")];
    host.cleanup?.();
    globalThis.setInterval = realSet;
    globalThis.clearInterval = realClear;
    for (const key of Object.keys(process.env)) if (!(key in saved)) delete process.env[key];
    Object.assign(process.env, saved);
    fs.rmSync(home, { recursive: true, force: true });
  });
  return host;
}

test("working runs one 250 ms timer; rest, still, no colour and a small window run none", async (t) => {
  const host = makeHost(t);
  await host.start();
  assert.equal(host.opened, 1);
  assert.ok(host.render());
  assert.deepEqual([...host.timers].map((timer) => timer.ms), [250]);
  host.render();
  assert.equal(host.timers.size, 1, "a re-render starts no second timer");
  const readFile = fs.readFileSync;
  let reads = 0;
  fs.readFileSync = (...args) => { reads += 1; return readFile(...args); };
  for (let i = 0; i < 30; i += 1) { [...host.timers][0].fn(); host.render(); }
  fs.readFileSync = readFile;
  assert.equal(reads, 0, "no file is read per frame");
  assert.ok(host.render(40), "too narrow for the card: the one-line form draws");
  assert.equal(host.timers.size, 0, "the one-line form runs no timer");
  assert.ok(host.render(100, 18), "too short for the card: the one-line form draws");
  assert.equal(host.timers.size, 0);
  assert.equal(host.render(6), null, "too narrow even for the badge: zero rows");
  assert.equal(host.render(100, 4), null, "too short even for the badge: zero rows");
  host.render();
  assert.equal(host.timers.size, 1);
  host.render(100, 40, "#1a1a1a");
  assert.equal(host.timers.size, 0, "a light theme holds still");
});

test("the end of the turn, another session and the settings reach the card without polling", async (t) => {
  const host = makeHost(t);
  await host.start();
  host.render();
  await host.write(record({ at: Date.now() / 1000, working: false, runs: [["R004 ✓", "ok"]] }));
  await host.until(() => host.state.model?.working === false);
  const tree = host.render();
  assert.equal(host.timers.size, 0, "idle costs no frames");
  assert.match(JSON.stringify(tree), /YOUR TURN/);
  fs.writeFileSync(host.active, JSON.stringify({ session_id: "s-2" }));
  await host.until(() => host.state.model === null);
  assert.equal(host.render(), null, "a session without a goal has no card");
  fs.writeFileSync(host.active, JSON.stringify({ session_id: "s-1" }));
  await host.until(() => host.state.model !== null);
  // Auto is the only choice: the escape variable draws the plain form, and a choice saved by an older release is read as auto.
  const cardFile = path.join(host.home, "lithermes", "tui-card.json");
  process.env.TERM_PROGRAM = "ghostty";
  process.env.LITHERMES_HUD_GLYPHS = "square";
  fs.writeFileSync(cardFile, JSON.stringify({ mode: "on", glyphs: "round" }));
  await host.until(() => host.state.caps === false);
  assert.equal(CAP.test(JSON.stringify(host.render())), false, "the escape variable draws the plain form");
  delete process.env.LITHERMES_HUD_GLYPHS;
  for (const glyphs of ["square", "round"]) {
    fs.writeFileSync(cardFile, JSON.stringify({ mode: "off" }));
    await host.until(() => host.state.model === null);
    fs.writeFileSync(cardFile, JSON.stringify({ mode: "on", glyphs }));
    await host.until(() => host.state.caps === true);
    assert.equal(CAP.test(JSON.stringify(host.render())), true, `a saved ${glyphs} is read as auto, and this terminal draws the ends`);
  }
  fs.writeFileSync(path.join(host.home, "lithermes", "tui-card.json"), JSON.stringify({ mode: "off" }));
  await host.until(() => host.state.model === null);
});

test("the card of a new goal shows only the runs its record names", async (t) => {
  const host = makeHost(t);
  await host.start();
  assert.match(JSON.stringify(host.render()), /R004 ✓/);
  await host.write(record({ at: Date.now() / 1000, title: "Second goal", passed: 0, runs: [] }));
  await host.until(() => host.state.model?.title === "Second goal");
  const tree = JSON.stringify(host.render());
  assert.doesNotMatch(tree, /R004|R006/);
  assert.match(tree, /no signed runs yet/);
});

test("a lost file event does not leave the card at work", async (t) => {
  t.mock.method(fs, "watch", () => ({ on() {}, close() {} })); // no event ever reaches the card
  const host = makeHost(t);
  await host.start();
  host.render();
  await host.write(record({ at: Date.now() / 1000, working: false }));
  const [timer] = host.timers;
  for (let i = 0; i < 40; i += 1) timer.fn();
  assert.equal(host.state.model.working, false, "the ten-second look found the end of the turn");
  await host.write(record({ at: Date.now() / 1000, title: "later" }));
  await host.until(() => host.state.model?.title === "later");
});

test("a lost file event does not leave the card at rest showing old state", async (t) => {
  t.mock.method(fs, "watch", () => ({ on() {}, close() {} })); // no event ever reaches the card
  const host = makeHost(t);
  await host.start();
  await host.write(record({ at: Date.now() / 1000, working: false }));
  await host.until(() => host.state.model?.working === false); // the start-up catch-up read
  host.render();
  assert.equal(host.timers.size, 0, "at rest the card still runs no frame timer");
  await new Promise((done) => setTimeout(done, 1500)); // past the start-up catch-up
  fs.writeFileSync(path.join(host.home, "lithermes", "tui-card.json"), JSON.stringify({ mode: "off" }));
  await host.until(() => host.state.model === null, 25000);
});

test("still keeps the picture and drops the timer; no record means zero rows", async (t) => {
  const still = makeHost(t, { mode: "still" });
  await still.start();
  assert.match(JSON.stringify(still.render()), SUN);
  assert.equal(still.timers.size, 0);
  assert.doesNotMatch(JSON.stringify(still.render()), /"0:\d\d"/, "no clock that would stand still");
});

test("the fire word needs no timer of its own, stands on a still card, and its switch reaches a running card", async (t) => {
  const { FIRE_WORDS } = await load();
  const value = record({ ...GENERAL, at: Date.now() / 1000, since: Date.now() / 1000 });
  const word = new RegExp(`"(?:${FIRE_WORDS.join("|")}) ●`, "u");
  const host = makeHost(t, { value, mode: "still" });
  await host.start();
  assert.match(JSON.stringify(host.render()), word);
  assert.equal(host.timers.size, 0, "a still card runs no timer for the word");
  const settings = path.join(host.home, "lithermes", "tui-card.json");
  fs.writeFileSync(settings, JSON.stringify({ mode: "on" }));
  await host.until(() => host.state.still === false);
  assert.match(JSON.stringify(host.render()), word);
  assert.deepEqual([...host.timers].map((timer) => timer.ms), [250], "the one timer the scene had");
  fs.writeFileSync(settings, JSON.stringify({ mode: "on", words: "off" }));
  await host.until(() => host.state.fire === false);
  assert.match(JSON.stringify(host.render()), /"WORK ●/u);
  assert.match(JSON.stringify(host.render(40)), /"WORK ●/u, "the one-line form follows the switch too");
});

test("no record, no session id and a dismissed card stay out of the dock", async (t) => {
  const host = makeHost(t, { value: null });
  await host.start();
  assert.equal(host.render(), null);
  host.state = undefined; // the user typed /lit-card: the host dropped it
  await host.start();
  assert.equal(host.opened, 1, "a hot reload does not bring it back");
});

// --- installer ---------------------------------------------------------------------------------

function run(home, ...args) {
  return spawnSync(process.execPath, [cli, ...args, "--hermes-home", home], {
    encoding: "utf8",
    env: { ...process.env, HOME: home, HERMES_HOME: home, NO_COLOR: "1", CI: "1", LITHERMES_NO_AUTO_UPDATE: "1", LITHERMES_NO_UPDATE_CHECK: "1" },
  });
}
function installed(t) {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-tui-card-install."));
  t.after(() => fs.rmSync(home, { recursive: true, force: true }));
  const result = run(home, "install", "--yes", "--offline", "--no-patch-installed-hermes");
  assert.equal(result.status, 0, result.stderr);
  return { home, widget: path.join(home, "tui-widgets", "lit-card.mjs"), settings: path.join(home, "lithermes", "tui-card.json"), result };
}

test("install, doctor and uninstall own the widget by its bytes", (t) => {
  const { home, widget, settings, result } = installed(t);
  assert.match(result.stdout, /TUI card: PASS \(on\)/);
  assert.deepEqual(fs.readFileSync(widget), fs.readFileSync(source));
  assert.match(run(home, "doctor", "--offline").stdout, /TUI card: PASS \(on\)/);
  fs.writeFileSync(widget, "// older release\n");
  fs.writeFileSync(settings, JSON.stringify({ mode: "on", sha256: require("node:crypto").createHash("sha256").update("// older release\n").digest("hex") }));
  assert.match(run(home, "doctor", "--offline").stdout, /TUI card: OUTDATED/);
  assert.equal(run(home, "install", "--yes", "--offline", "--no-patch-installed-hermes").status, 0);
  assert.deepEqual(fs.readFileSync(widget), fs.readFileSync(source), "a recorded older file is refreshed");
  fs.mkdirSync(path.join(home, "lithermes", "tui-card"), { recursive: true });
  fs.writeFileSync(path.join(home, "lithermes", "tui-card", `${"a".repeat(32)}.json`), "{}");
  assert.match(run(home, "uninstall", "--dry-run").stdout, /TUI card: would remove/);
  assert.ok(fs.existsSync(widget));
  assert.equal(run(home, "uninstall", "--yes").status, 0);
  for (const gone of [path.dirname(widget), settings, path.join(home, "lithermes", "tui-card")]) assert.equal(fs.existsSync(gone), false, gone);
});

test("a foreign, edited or symlinked widget is never replaced or removed", (t) => {
  const { home, widget } = installed(t);
  fs.appendFileSync(widget, "// my edit\n");
  const mine = fs.readFileSync(widget, "utf8");
  assert.match(run(home, "install", "--yes", "--offline", "--no-patch-installed-hermes").stdout, /TUI card: FOREIGN/);
  assert.match(run(home, "hud", "card", "off").stdout, /left alone/);
  assert.match(run(home, "uninstall", "--yes").stdout, /Uninstalled/);
  assert.equal(fs.readFileSync(widget, "utf8"), mine);

  const other = installed(t);
  const target = path.join(other.home, "target.mjs");
  fs.writeFileSync(target, fs.readFileSync(source));
  fs.rmSync(other.widget);
  fs.symlinkSync(target, other.widget);
  assert.match(run(other.home, "install", "--yes", "--offline", "--no-patch-installed-hermes").stdout, /TUI card: FOREIGN/);
  run(other.home, "uninstall", "--yes");
  assert.ok(fs.lstatSync(other.widget).isSymbolicLink());
  assert.ok(fs.existsSync(target));

  const linked = installed(t);
  const outside = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-tui-card-out."));
  t.after(() => fs.rmSync(outside, { recursive: true, force: true }));
  fs.rmSync(path.dirname(linked.widget), { recursive: true });
  fs.symlinkSync(outside, path.dirname(linked.widget));
  assert.equal(run(linked.home, "install", "--yes", "--offline", "--no-patch-installed-hermes").status, 0);
  assert.deepEqual(fs.readdirSync(outside), [], "nothing is written through a symlinked folder");
});

test("hud card saves the choice and a later install honours it", (t) => {
  const { home, widget, settings } = installed(t);
  assert.match(run(home, "hud", "card").stdout, /TUI card: PASS \(on\)/);
  assert.match(run(home, "hud", "card", "off", "--dry-run").stdout, /Nothing was changed/);
  assert.ok(fs.existsSync(widget));
  assert.match(run(home, "hud", "card", "off").stdout, /TUI card off/);
  assert.equal(fs.existsSync(widget), false);
  assert.equal(run(home, "install", "--yes", "--offline", "--no-patch-installed-hermes").status, 0);
  assert.equal(fs.existsSync(widget), false, "off survives an upgrade");
  assert.match(run(home, "doctor", "--offline").stdout, /TUI card: OFF/);
  assert.match(run(home, "hud", "card", "still").stdout, /TUI card still/);
  assert.ok(fs.existsSync(widget));
  assert.equal(JSON.parse(fs.readFileSync(settings, "utf8")).mode, "still");
  run(home, "uninstall", "--yes");
  assert.equal(JSON.parse(fs.readFileSync(settings, "utf8")).mode, "still", "a choice outlives an uninstall");
  assert.equal(run(home, "hud", "card", "loud").status, 4);
  assert.equal(run(home, "hud", "rose", "extra").status, 2);
});

test("config cardWords off is kept by an update, by the other card choices and by an uninstall", (t) => {
  const { home, settings } = installed(t);
  const saved = () => JSON.parse(fs.readFileSync(settings, "utf8"));
  const listed = () => run(home, "config", "cardWords").stdout;
  assert.match(listed(), /^cardWords\s+on\s+\(on, off\)$/m);
  assert.match(run(home, "config", "cardWords", "off").stdout, /^CARD_WORDS: off$/m);
  assert.match(run(home, "doctor", "--offline").stdout, /TUI card: PASS \(on\)/, "the widget's record stays");
  assert.equal(run(home, "install", "--yes", "--offline", "--no-patch-installed-hermes").status, 0);
  run(home, "hud", "card", "still");
  assert.deepEqual([saved().mode, saved().words], ["still", "off"]);
  run(home, "config", "look", "on");
  assert.match(listed(), /^cardWords\s+off\s/m);
  run(home, "uninstall", "--yes");
  assert.equal(saved().words, "off", "a choice outlives an uninstall");
  assert.equal(run(home, "config", "cardWords", "on").status, 0);
  assert.equal(run(home, "install", "--yes", "--offline", "--no-patch-installed-hermes").status, 0);
  run(home, "uninstall", "--yes");
  assert.equal(fs.existsSync(settings), false, "the default leaves nothing behind");
  assert.equal(run(home, "config", "cardWords", "loud").status, 64);
  assert.match(run(home, "hud").stdout, /lithermes config cardWords on\|off/);
});

test("auto is the only caps choice: hud caps is gone, and a choice saved by an older release is dropped", (t) => {
  const { home, widget, settings } = installed(t);
  const saved = () => JSON.parse(fs.readFileSync(settings, "utf8"));
  assert.notEqual(run(home, "hud", "caps").status, 0, "there is no caps command");
  assert.notEqual(run(home, "hud", "caps", "square").status, 0);
  fs.writeFileSync(settings, JSON.stringify({ mode: "on", glyphs: "square" }));
  assert.match(run(home, "hud", "card").stdout, /PASS|MISSING|OUTDATED/, "an old file still reads");
  run(home, "hud", "card", "still");
  assert.deepEqual([saved().mode, saved().glyphs], ["still", undefined], "the next write leaves the old choice out");
  fs.writeFileSync(settings, JSON.stringify({ mode: "still", glyphs: "round" }));
  fs.appendFileSync(widget, "// my edit\n");
  run(home, "hud", "card", "on");
  assert.equal(saved().glyphs, undefined, "also beside a foreign widget");
  fs.copyFileSync(source, widget);
  fs.writeFileSync(settings, JSON.stringify({ mode: "on", glyphs: "square" }));
  run(home, "uninstall", "--yes");
  assert.equal(fs.existsSync(settings), false, "an uninstall keeps no caps choice");
});

test("the top edge names the plugin version after the LIT mark and drops it before the state word", async () => {
  const card = await load();
  const top = (over, width, extra = {}) => text(card.cardRows(card.toModel(record(over), NOW), { width, t: null, now: NOW, ...extra })[0]);
  for (const caps of [false, true]) {
    const edge = top({ ...FULL }, 100, { caps });
    assert.match(edge, new RegExp(`🔥 LIT v${VERSION.replaceAll(".", "\\.")}[\\s\\ue0b4]*· lit-loop`, "u"), edge);
  }
  // Without a version in the record (an older plugin, or one that could not read its own) the edge is as before.
  for (const version of [undefined, "", "0", "unknown", "latest", 7, null, `${VERSION} and more`, "9".repeat(41)]) {
    const edge = top({ ...FULL, version }, 100);
    assert.match(edge, /🔥 LIT[\s\ue0b4]*· lit-loop/u, String(version));
    assert.doesNotMatch(edge, /unknown|LIT v/u, String(version));
  }
  // With the update chip beside it the room runs out first: the version goes before the state word does.
  const crowded = { ...FULL, restart: "restart to 9.9.9", working: false };
  const edgeAt = (width) => text(card.cardRows(card.toModel(record(crowded), NOW), { width, t: null, now: NOW })[0]);
  const STATE_WORD = /[●○◆✓✗▲] ─╮$/u;
  const seen = [];
  for (let width = card.MIN_COLS; width <= card.MAX_WIDTH; width += 1) {
    const edge = edgeAt(width);
    assert.match(edge, /🔥 LIT/u, `${width}`);
    seen.push(edge.includes(`v${VERSION}`));
    if (seen.at(-1)) assert.match(edge, STATE_WORD, `the version never costs the state word at ${width}: ${edge}`);
  }
  assert.equal(seen[0], false, "the narrowest card has no version");
  assert.equal(seen.at(-1), true, "the widest card has it");
  assert.deepEqual(seen, [...seen].sort(), "once it fits it keeps fitting as the card widens");
  assert.ok(Array.from({ length: card.MAX_WIDTH - card.MIN_COLS + 1 }, (_, i) => edgeAt(card.MIN_COLS + i)).some((edge) => STATE_WORD.test(edge) && !edge.includes(`v${VERSION}`)),
    "there is a width with the state word and no version: the version leaves first");
  // The plain (no colour) card says it too, on the same terms.
  const plain = text(card.cardRows(card.toModel(record(FULL), NOW), { width: 100, t: null, now: NOW, rich: false })[0]);
  assert.match(plain, new RegExp(`LIT v${VERSION.replaceAll(".", "\\.")} · goal`, "u"), plain);
  for (let width = 30; width <= card.MAX_WIDTH; width += 1) {
    const edge = text(card.cardRows(card.toModel(record(FULL), NOW), { width, t: null, now: NOW, rich: false })[0]);
    assert.equal(card.textWidth(edge), width, edge);
    if (edge.includes(`v${VERSION}`)) assert.match(edge, /[●○◆✓✗▲] ─╮$/u, `the plain version never costs the state word at ${width}: ${edge}`);
  }
  assert.doesNotMatch(text(card.cardRows(card.toModel(record(FULL), NOW), { width: 30, t: null, now: NOW, rich: false })[0]), /LIT v/u, "a very narrow plain edge drops it");
  // The one-line form stays the badge alone: it has no room to spare.
  assert.doesNotMatch(text(card.compactRow(card.toModel(record(FULL), NOW), { width: 100, now: NOW })), /v\d/u);
});
