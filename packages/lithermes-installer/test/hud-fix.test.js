const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");

const skins = require("../src/lib/skins");
const tuiCard = require("../src/lib/tuiCard");

const widget = () => import("../assets/lithermes-plugin/tui-widgets/lit-card.mjs");
const ENTRIES = () => [...skins.HUD_ACCENTS, skins.IGNITION, ...skins.NAMED_THEMES];
const BASE = { TERM: "xterm-256color", LANG: "en_US.UTF-8" };
const TRUE = { ...BASE, COLORTERM: "truecolor" };

const record = (now) => ({
  v: 1, pid: process.pid, at: Math.floor(now / 1000), since: Math.floor(now / 1000) - 300, status: "active", working: false,
  title: "Fix the quarterly export so totals match",
  stages: [["plan", "done"], ["runs", "done"], ["review", "active"], ["gate", "todo"], ["handoff", "todo"]],
  runs: [["R004 ✓", "ok"], ["R006 ✗ exit 1", "bad"]], passed: 2, total: 3, gate: false, next: "re-run the tests", route: "litwork", branch: "main", context: 42,
  skills: ["litwork", "rules"], lanes: [],
});
const rowText = (row) => row.map((span) => span.text).join("");

test("the welcome title names whose version follows: the host's, never the product's name beside the host's number", () => {
  for (const entry of ENTRIES()) {
    const yaml = skins.renderSkinYaml(entry);
    assert.match(yaml, /^ {2}agent_name: LitHermes on Hermes Agent$/m, entry.accent);
    assert.doesNotMatch(yaml, /^ {2}agent_name: LitHermes$/m, entry.accent);
  }
});

function withHome(run) {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-hudfix-"));
  try {
    fs.mkdirSync(skins.skinsDir(home), { recursive: true });
    return run(home);
  } finally {
    fs.rmSync(home, { recursive: true, force: true });
  }
}

test("a skin that still has the first releases' per-glyph logo is repaired, and only what is shipped is touched", () => {
  for (const entry of [skins.IGNITION, skins.NAMED_THEMES[0], skins.HUD_ACCENTS[0]]) {
    withHome((home) => {
      const file = path.join(skins.skinsDir(home), `${skins.skinName(entry.accent)}.yaml`);
      const legacy = `${skins.renderSkinYaml(entry, { identity: false })}# my own note\n`;
      fs.writeFileSync(file, legacy);
      skins.installSkins(home);
      const text = fs.readFileSync(file, "utf8");
      const lines = text.split("\n");
      const logo = lines.findIndex((line) => line.startsWith("banner_logo"));
      const rows = [];
      for (let i = logo + 1; i < lines.length && /^\s/.test(lines[i]); i += 1) rows.push(lines[i]);
      assert.ok(rows.length >= 5, entry.accent);
      for (const row of rows) assert.ok((row.match(/\[#/g) || []).length <= 1, `one colour span per row: ${row}`);
      assert.match(text, /^banner_hero:/m, "the hero is added where the file had none");
      assert.match(text, /^ {2}help_header:/m);
      assert.match(text, /^ {2}agent_name: LitHermes on Hermes Agent$/m);
      assert.ok(text.includes("# my own note"), "a user's line stays");
      const welcomeOf = (all) => {
        const at = all.findIndex((line) => line.startsWith("  welcome:"));
        let to = at + 1;
        while (to < all.length && all[to].startsWith("    ")) to += 1;
        return all.slice(at, to);
      };
      assert.deepEqual(welcomeOf(lines), welcomeOf(legacy.split("\n")), "the welcome block is untouched");
      skins.installSkins(home);
      assert.equal(fs.readFileSync(file, "utf8"), text, "a second run changes nothing");
    });
  }
});

test("a logo the user edited is left as it is", () => {
  withHome((home) => {
    const entry = skins.IGNITION;
    const file = path.join(skins.skinsDir(home), `${skins.skinName(entry.accent)}.yaml`);
    const legacy = skins.renderSkinYaml(entry, { identity: false });
    const edited = legacy.replace(/(banner_logo: \|2\n[^\n]*?\[#[0-9A-Fa-f]{6}\])(.)/, "$1Z");
    assert.notEqual(edited, legacy);
    fs.writeFileSync(file, edited);
    skins.installSkins(home);
    assert.equal(fs.readFileSync(file, "utf8"), edited);
  });
});

// A legacy-logo skin with one change of the user's, run through the installer; what comes back is compared line by line.
const logoBlock = (lines) => {
  const start = lines.findIndex((line) => line.startsWith("banner_logo"));
  let end = start + 1;
  while (end < lines.length && /^\s/.test(lines[end])) end += 1;
  return { start, end };
};
const outsideLogo = (lines) => {
  const { start, end } = logoBlock(lines);
  return [...lines.slice(0, start), ...lines.slice(end)];
};
function repairedWith(change) {
  return withHome((home) => {
    const entry = skins.IGNITION;
    const file = path.join(skins.skinsDir(home), `${skins.skinName(entry.accent)}.yaml`);
    const legacy = change(skins.renderSkinYaml(entry, { identity: false, agentName: "LitHermes" }));
    fs.writeFileSync(file, legacy);
    skins.installSkins(home);
    return { legacy, text: fs.readFileSync(file, "utf8") };
  });
}
// The one line the repair may rewrite is the shipped title name, exactly `  agent_name: LitHermes`.
const renamed = (line) => (line === "  agent_name: LitHermes" ? "  agent_name: LitHermes on Hermes Agent" : line);
const added = (legacy, text) => {
  const kept = outsideLogo(legacy.split("\n")).map(renamed);
  const before = new Set(kept);
  const after = outsideLogo(text.split("\n"));
  assert.deepEqual(after.filter((line) => before.has(line)), kept, "every line the user had stays, in order, byte for byte");
  return after.filter((line) => !before.has(line));
};

test("a user's own agent_name stays when the logo is repaired", () => {
  const { legacy, text } = repairedWith((yaml) => yaml.replace(/^ {2}agent_name: LitHermes$/m, "  agent_name: My Own Agent"));
  assert.match(legacy, /^ {2}agent_name: My Own Agent$/m);
  assert.match(text, /^ {2}agent_name: My Own Agent$/m);
  assert.doesNotMatch(text, /LitHermes on Hermes Agent/);
  assert.notEqual(text, legacy, "the logo itself was repaired");
  assert.ok(!added(legacy, text).some((line) => /agent_name/.test(line)), "nothing else named an agent");
});

test("a user's own help_header stays, and no second one is added", () => {
  const { legacy, text } = repairedWith((yaml) => yaml.replace(/^( {2}agent_name: LitHermes)$/m, "$1\n  help_header: My own help line"));
  assert.equal((text.match(/^ {2}help_header:/gm) || []).length, 1);
  assert.match(text, /^ {2}help_header: My own help line$/m);
  assert.ok(!added(legacy, text).some((line) => /help_header/.test(line)));
});

test("a file with its own tool_prefix gets none of the identity tail appended", () => {
  const { legacy, text } = repairedWith((yaml) => `${yaml}${yaml.endsWith("\n") ? "" : "\n"}tool_prefix: "│"\n`);
  assert.equal((text.match(/^tool_prefix:/gm) || []).length, 1);
  assert.doesNotMatch(text, /^tool_emojis:/m);
  assert.doesNotMatch(text, /^banner_hero:/m);
  assert.ok(!added(legacy, text).some((line) => /^(tool_prefix|tool_emojis|banner_hero):/.test(line)));
});

test("every line outside the logo is the user's, byte for byte, and the blank line after the logo stays", () => {
  const { legacy, text } = repairedWith((yaml) => {
    const lines = yaml.split("\n");
    const { end } = logoBlock(lines);
    lines.splice(end, 0, "", "# my own note", "my_key: 1");
    return lines.join("\n");
  });
  const legacyLines = legacy.split("\n");
  const { end: legacyEnd } = logoBlock(legacyLines);
  assert.equal(legacyLines[legacyEnd], "", "the fixture has a separator");
  const lines = text.split("\n");
  const { end } = logoBlock(lines);
  assert.equal(lines[end], "", "the separator after the logo is still there");
  assert.equal(lines[end + 1], "# my own note", "and the note that follows it");
  assert.equal(lines[end + 2], "my_key: 1");
  added(legacy, text);
});

test("the exact file the previous release wrote is replaced whole, with the new title name", () => {
  for (const entry of ENTRIES()) {
    withHome((home) => {
      const file = path.join(skins.skinsDir(home), `${skins.skinName(entry.accent)}.yaml`);
      fs.writeFileSync(file, skins.renderSkinYaml(entry, { agentName: "LitHermes" }));
      skins.installSkins(home);
      const text = fs.readFileSync(file, "utf8");
      assert.match(text, /^ {2}agent_name: LitHermes on Hermes Agent$/m, entry.accent);
      assert.equal(text, skins.renderSkinYaml(entry), entry.accent);
    });
  }
});

test("the card draws on a 256-colour terminal as the same card, and stays plain only where colour or UTF-8 is off", async () => {
  const { isRich, cardRows, toModel } = await widget();
  assert.equal(isRich(BASE, undefined), true, "256 colours");
  assert.equal(isRich(TRUE, undefined), true, "truecolor");
  assert.equal(isRich({ ...BASE, NO_COLOR: "1" }, undefined), false);
  assert.equal(isRich({ ...BASE, TERM: "dumb" }, undefined), false);
  assert.equal(isRich({ ...BASE, TERM: "xterm" }, undefined), false, "a terminal that names no colour depth");
  assert.equal(isRich({ ...BASE, LANG: "C" }, undefined), false);
  assert.equal(isRich({ ...BASE, HERMES_TUI_LIGHT: "1" }, undefined), false);
  const now = Date.now();
  const model = toModel(record(now), now, () => true);
  const at256 = cardRows(model, { width: 96, now, rich: isRich(BASE, undefined), caps: true });
  const atTrue = cardRows(model, { width: 96, now, rich: isRich(TRUE, undefined), caps: true });
  assert.deepEqual(at256, atTrue, "same frame, sun, badge and bars");
  assert.ok(at256.some((row) => /▆/.test(rowText(row))), "the sun is there");
});

test("cardDepth answers the table the classic CLI card answers too", async () => {
  const { cardDepth } = await widget();
  const table = JSON.parse(fs.readFileSync(path.join(__dirname, "fixtures", "hud-card-depth.json"), "utf8"));
  for (const item of table.cases) {
    const answer = cardDepth(item.env, undefined);
    assert.equal(answer.rich, item.card, item.name);
    assert.equal(answer.depth === "plain" ? null : answer.depth, item.depth ?? null, item.name);
    assert.equal(Boolean(answer.why), !item.card, `${item.name}: a plain card says why`);
  }
});

test("Apple Terminal keeps the plain card unless a dark background or the user's own variable says otherwise", async () => {
  const { isRich, cardDepth } = await widget();
  const apple = { ...BASE, TERM_PROGRAM: "Apple_Terminal" };
  assert.equal(isRich(apple, undefined), false);
  assert.match(cardDepth(apple, undefined).why, /Apple Terminal/);
  assert.equal(isRich({ ...apple, COLORFGBG: "15;0" }, undefined), true);
  assert.equal(isRich({ ...apple, COLORFGBG: "0;15" }, undefined), false);
  assert.equal(isRich({ ...apple, HERMES_TUI_THEME: "dark" }, undefined), true);
  assert.equal(isRich({ ...apple, LITHERMES_HUD_COLOR: "256" }, undefined), true);
  assert.equal(isRich({ ...apple, LITHERMES_HUD_COLOR: "plain", COLORFGBG: "15;0" }, undefined), false);
  assert.equal(isRich({ ...apple, COLORTERM: "truecolor" }, undefined), true, "a terminal that announces truecolor keeps the released card");
  assert.equal(isRich(BASE, undefined), true, "other 256-colour terminals are unchanged");
});

test("hud card prints the colour decision the widget makes, with its reason", async () => {
  const { hudCard } = require("../src/lib/hud");
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-hudcard-"));
  try {
    const apple = await hudCard(undefined, { "hermes-home": home, env: { ...BASE, TERM_PROGRAM: "Apple_Terminal" } });
    assert.match(apple, /TUI card colour: a plain card, Apple Terminal with no dark-background hint/);
    assert.match(apple, /LITHERMES_HUD_COLOR=256/, "it says how to opt in");
    const indexed = await hudCard(undefined, { "hermes-home": home, env: BASE });
    assert.match(indexed, /TUI card colour: the whole card in 256 colours/);
    const truecolor = await hudCard(undefined, { "hermes-home": home, env: TRUE });
    assert.match(truecolor, /TUI card colour: the whole card in truecolor/);
    const named = await hudCard(undefined, { "hermes-home": home, env: { LANG: "en_US.UTF-8", TERM: "xterm" } });
    assert.match(named, /a plain card, the terminal names no colour depth/);
  } finally {
    fs.rmSync(home, { recursive: true, force: true });
  }
});

test("which form the dock draws for each size, and that the one-line form is clean", async () => {
  const { formFor, compactRow, toModel, textWidth, MIN_COLS, MIN_ROWS, COMPACT_MIN_COLS, COMPACT_MIN_ROWS } = await widget();
  assert.equal(formFor(120, 40), "card");
  assert.equal(formFor(MIN_COLS, MIN_ROWS), "card");
  assert.equal(formFor(MIN_COLS - 1, 40), "compact");
  assert.equal(formFor(120, MIN_ROWS - 1), "compact");
  assert.equal(formFor(40, 15), "compact");
  assert.equal(formFor(COMPACT_MIN_COLS - 1, 40), "none");
  assert.equal(formFor(120, COMPACT_MIN_ROWS - 1), "none");
  const now = Date.now();
  const model = toModel(record(now), now, () => true);
  for (const rich of [true, false]) {
    for (let width = 3; width <= 47; width += 1) {
      const row = compactRow(model, { width, now, rich, caps: rich });
      const text = rowText(row);
      assert.ok(row.length > 0 && text.trim(), `something draws at ${width}`);
      assert.ok(row.reduce((sum, span) => sum + textWidth(span.text), 0) <= width, `${width}: "${text}" is wider than the terminal allows`);
      assert.equal((text.match(/LIT/g) || []).length, 1, `one badge at ${width}: "${text}"`);
      assert.ok(!/\s·\s*$|·$/.test(text.trimEnd()), `nothing is cut mid-phrase at ${width}: "${text}"`);
    }
  }
});

test("every drawn row of the card is exactly the width it was given", async () => {
  const { cardRows, toModel, textWidth, isRich } = await widget();
  const now = Date.now();
  const model = toModel(record(now), now, () => true);
  for (const env of [TRUE, BASE]) {
    for (const width of [48, 60, 80, 100]) {
      for (const caps of [true, false]) {
        const rows = cardRows(model, { width, now, rich: isRich(env, undefined), caps });
        for (const row of rows) assert.equal(row.reduce((sum, span) => sum + textWidth(span.text), 0), width, `${width}: ${rowText(row)}`);
        const first = rowText(rows[0]);
        const last = rowText(rows.at(-1));
        assert.ok(first.startsWith("╭") && first.endsWith("╮") && last.startsWith("╰") && last.endsWith("╯"), "the frame closes on its own columns");
      }
    }
  }
});

test("hud card names why the card is the whole card, the one-line form, or nothing in this terminal", () => {
  const { CARD_MIN, COMPACT_MIN, cardSizeNote } = tuiCard;
  assert.match(cardSizeNote({ columns: 120, rows: 40 }), /the whole card draws/);
  assert.match(cardSizeNote({ columns: 40, rows: 15 }), /the card needs 48x20, this terminal is 40x15: the one-line form draws/);
  assert.match(cardSizeNote({ columns: 6, rows: 4 }), /this terminal is 6x4: nothing draws/);
  assert.equal(cardSizeNote(null), "");
  assert.equal(cardSizeNote({ columns: undefined, rows: undefined }), "");
  assert.deepEqual([CARD_MIN.cols, CARD_MIN.rows, COMPACT_MIN.cols, COMPACT_MIN.rows], [48, 20, 8, 6]);
});

test("the sizes the status line quotes are the widget's own", async () => {
  const { MIN_COLS, MIN_ROWS, COMPACT_MIN_COLS, COMPACT_MIN_ROWS } = await widget();
  assert.deepEqual([tuiCard.CARD_MIN.cols, tuiCard.CARD_MIN.rows, tuiCard.COMPACT_MIN.cols, tuiCard.COMPACT_MIN.rows], [MIN_COLS, MIN_ROWS, COMPACT_MIN_COLS, COMPACT_MIN_ROWS]);
});
