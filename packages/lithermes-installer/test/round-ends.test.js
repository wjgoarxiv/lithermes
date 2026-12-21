const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { pathToFileURL } = require("node:url");
const { test } = require("node:test");
const { settingsPath, widgetSource } = require("../src/lib/tuiCard");
const { roundEndsLine } = require("../src/lib/roundEnds");
const { main } = require("../src/cli");
const { ARCHIVE, TTF, pinsFor } = require("./support/icon-font-archive");

const bin = path.join(__dirname, "..", "bin", "lithermes.js");

function home(t, { glyphs, enabled = true, fonts = [] } = {}) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-round-ends."));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const hermes = path.join(root, "hermes");
  fs.mkdirSync(path.join(hermes, "plugins", "lithermes"), { recursive: true });
  fs.mkdirSync(path.join(hermes, "lithermes"));
  fs.writeFileSync(path.join(hermes, "config.yaml"), enabled ? "plugins:\n  enabled:\n    - lithermes\n" : "{}\n");
  // A choice an older release saved: it is read as auto.
  fs.writeFileSync(settingsPath(hermes), JSON.stringify({ mode: "on", ...(glyphs ? { glyphs } : {}) }));
  for (const dir of [path.join(root, "Library", "Fonts"), path.join(root, "data", "fonts")]) {
    fs.mkdirSync(dir, { recursive: true });
    for (const name of fonts) fs.writeFileSync(path.join(dir, name), "");
  }
  return { hermes, env: { HOME: root, XDG_DATA_HOME: path.join(root, "data"), LANG: "en_US.UTF-8" } };
}
const RICH = { TERM: "xterm-256color", COLORTERM: "truecolor" };
const line = (box, { env = {}, tty = false, ...rest } = {}) => roundEndsLine({
  home: box.hermes, env: { ...box.env, ...env }, stream: { isTTY: tty }, hasIconFont: () => false, ...rest,
});

test("ready: the terminal says it draws the ends itself", async (t) => {
  const box = home(t);
  for (const env of [{ TERM_PROGRAM: "ghostty" }, { TERM_PROGRAM: "vscode" }, { WT_SESSION: "x" }, { TERM: "xterm-kitty" }]) {
    assert.equal(await line(box, { env }), "ROUND_ENDS: ready in a dark full-colour terminal");
  }
  assert.equal(await line(box, { tty: true, env: { ...RICH, TERM_PROGRAM: "WezTerm" } }), "ROUND_ENDS: ready");
});

test("a choice saved by an older release is read as auto", async (t) => {
  for (const glyphs of ["square", "round"]) {
    const box = home(t, { glyphs });
    assert.equal(await line(box, { env: { TERM_PROGRAM: "ghostty" } }), "ROUND_ENDS: ready in a dark full-colour terminal", `${glyphs}: a terminal that draws the ends`);
    assert.match(await line(box), /^ROUND_ENDS: square \(no icon font; [^;]+\)$/, `${glyphs}: nothing saved can make ends where there is no font`);
    assert.match(await line(box, { env: { SSH_CONNECTION: "a 1 b 2" } }), /^ROUND_ENDS: square \(SSH/, `${glyphs}: and not over SSH`);
  }
});

test("check: an installed icon font alone is no proof, and the line no longer asks for a choice", async (t) => {
  const box = home(t);
  const said = await line(box, { hasIconFont: () => true });
  assert.match(said, /^ROUND_ENDS: check \(an icon font is here[^;]*; show your user "\ue0b6 LIT \ue0b4"[^)]*\)$/u);
  assert.doesNotMatch(said, /--glyphs|--round|\n/);
});

test("square: one reason and one fix, and none names a flag that is gone", async (t) => {
  const box = home(t);
  const square = async (options, reason) => {
    const said = await line(options.box || box, options);
    assert.match(said, new RegExp(`^ROUND_ENDS: square \\(${reason.source}; [^;]+\\)$`), said);
    assert.doesNotMatch(said, /--glyphs|--round|the choice is/, said);
  };
  await square({ box: home(t, { enabled: false }) }, /no surface enabled/);
  await square({ env: { LITHERMES_HUD_GLYPHS: "square" }, hasIconFont: () => true }, /LITHERMES_HUD_GLYPHS is square/);
  await square({ env: { SSH_CONNECTION: "a 1 b 2" }, hasIconFont: () => true }, /SSH[^;]*/);
  await square({}, /no icon font/);
  await square({ fontWhy: "no network" }, /font not installed: no network/);
  await square({ platform: "win32" }, /Windows console/);
});

test("colour and ground count only when stdout is a terminal", async (t) => {
  const box = home(t);
  for (const env of [{ NO_COLOR: "1" }, { TERM: "dumb" }, { COLORTERM: "", TERM: "xterm" }, { COLORFGBG: "0;15" }]) {
    assert.match(await line(box, { env: { ...RICH, ...env, TERM_PROGRAM: "ghostty" } }), /^ROUND_ENDS: ready/, JSON.stringify(env));
    assert.match(await line(box, { tty: true, env: { ...RICH, ...env, TERM_PROGRAM: "ghostty" } }), /^ROUND_ENDS: square \([^;]+; [^;]+\)$/, JSON.stringify(env));
  }
});

test("only square is a word of the environment setting; round, nerd and basic say nothing", async (t) => {
  const box = home(t);
  for (const word of ["round", "nerd", "basic", "oval"]) {
    assert.match(await line(box, { env: { LITHERMES_HUD_GLYPHS: word } }), /^ROUND_ENDS: square \(no icon font;/, word);
    assert.match(await line(box, { env: { LITHERMES_HUD_GLYPHS: word, TERM_PROGRAM: "ghostty" } }), /^ROUND_ENDS: ready/, word);
  }
  assert.match(await line(box, { env: { LITHERMES_HUD_GLYPHS: " Square ", TERM_PROGRAM: "ghostty" } }), /^ROUND_ENDS: square \(LITHERMES_HUD_GLYPHS is square; unset it\)$/);
  assert.match(await line(box, { env: { LITHERMES_HUD_GLYPHS: "auto" }, hasIconFont: () => true }), /^ROUND_ENDS: check/);
});

// --- through the installer ---------------------------------------------------------------------

function sandbox(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-round-cli."));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.mkdirSync(path.join(root, "bin"));
  fs.writeFileSync(path.join(root, "bin", "hermes"), "#!/bin/sh\necho 'Hermes Agent v0.19.0'\n", { mode: 0o700 });
  return root;
}
function run(root, args, env = {}) {
  return spawnSync(process.execPath, [bin, ...args, "--hermes-home", path.join(root, ".hermes")], {
    cwd: root, encoding: "utf8",
    env: {
      PATH: `${path.join(root, "bin")}${path.delimiter}/usr/bin${path.delimiter}/bin`, HOME: root, XDG_DATA_HOME: path.join(root, "data"),
      XDG_CACHE_HOME: path.join(root, ".cache"), LANG: "en_US.UTF-8", NO_UPDATE_NOTIFIER: "1", LITHERMES_NO_AUTO_UPDATE: "1",
      LITHERMES_ICON_FONT_SOURCE: path.join(root, "no-archive.zip"), ...env,
    },
  });
}
const INSTALL = ["install", "--yes", "--offline", "--no-patch-installed-hermes"];
const last = (result) => result.stdout.trim().split("\n").at(-1);
const savedGlyphs = (root) => JSON.parse(fs.readFileSync(settingsPath(path.join(root, ".hermes")), "utf8")).glyphs;

test("install and doctor end with the line, and a choice saved earlier is left out of the next write", (t) => {
  const root = sandbox(t);
  const first = run(root, INSTALL, { TERM_PROGRAM: "ghostty" });
  assert.equal(first.status, 0, first.stderr);
  assert.match(last(first), /^ROUND_ENDS: ready/);
  fs.writeFileSync(settingsPath(path.join(root, ".hermes")), JSON.stringify({ mode: "on", glyphs: "square" }));
  assert.match(last(run(root, ["doctor", "--offline"], { TERM_PROGRAM: "ghostty" })), /^ROUND_ENDS: ready/, "a saved square is read as auto");
  assert.equal(run(root, INSTALL, { TERM_PROGRAM: "ghostty" }).status, 0);
  assert.equal(savedGlyphs(root), undefined);
});

test("--glyphs takes auto only, quietly, and refuses another word before anything is written", (t) => {
  const root = sandbox(t);
  for (const word of ["round", "square", "oval"]) {
    const bad = run(root, [...INSTALL, "--glyphs", word]);
    assert.equal(bad.status, 2, word);
    assert.match(bad.stderr, /--glyphs.*only accepts auto.*not/, word);
  }
  assert.equal(fs.existsSync(path.join(root, ".hermes")), false);
  const quiet = run(root, [...INSTALL, "--glyphs", "auto"], { TERM_PROGRAM: "ghostty" });
  assert.equal(quiet.status, 0, quiet.stderr);
  assert.doesNotMatch(quiet.stdout, /Round caps|Rounded ends|round ends: would/);
  assert.equal(savedGlyphs(root), undefined);
});

test("--round and --glyphs are not in the help, and --round still parses so old install lines keep working", (t) => {
  const root = sandbox(t);
  const help = run(root, ["help"]).stdout;
  assert.doesNotMatch(help, /--round|--glyphs/);
  assert.doesNotMatch(help, /hud .*caps/);
  assert.equal(run(root, [...INSTALL, "--round"]).status, 0);
});

// A machine-wide icon font would answer before the test's own folders do.
async function systemIconFont() {
  const { hasIconFont } = await import(pathToFileURL(widgetSource).href);
  return hasIconFont({ HOME: "/nonexistent", XDG_DATA_HOME: "/nonexistent" });
}

test("a failed font download prints one line, and the install still exits 0", async (t) => {
  if (await systemIconFont()) return t.skip("this machine has a system-wide icon font");
  const root = sandbox(t);
  const result = run(root, INSTALL);
  assert.equal(result.status, 0, result.stderr);
  assert.equal(result.stdout.split("\n").filter((row) => /icon font/i.test(row)).length, 1, result.stdout);
  assert.match(result.stdout, /icon font: not added \(.*ENOENT/);
  assert.match(last(result), /^ROUND_ENDS: square \(font not installed: .*; .*\)$/);
  assert.ok(fs.existsSync(path.join(root, ".hermes", "plugins", "lithermes", "plugin.yaml")));
});

test("a dry run names the font, the file and the folder, and writes nothing", async (t) => {
  if (await systemIconFont()) return t.skip("this machine has a system-wide icon font");
  const root = sandbox(t);
  const result = run(root, ["install", "--dry-run"]);
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /icon font: would add SymbolsNerdFontMono-Regular\.ttf and its licence to \S+/);
  assert.doesNotMatch(result.stdout, /round ends: would/);
  assert.equal(fs.existsSync(path.join(root, ".hermes")), false);
  assert.equal(fs.existsSync(path.join(root, "data")), false);
});

test("the receipt says to restart the CLI and the gateway", (t) => {
  assert.match(run(sandbox(t), INSTALL).stdout, /^Restart any running Hermes gateway and every open Hermes CLI/m);
});

// --- the font comes along: the archive seam, in this process -------------------------------------

function seam(t, { source = true, platform = "linux", extra = {} } = {}) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-font-along."));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const archive = path.join(root, "font.zip");
  fs.writeFileSync(archive, ARCHIVE);
  const folder = platform === "darwin" ? path.join(root, "Library", "Fonts") : path.join(root, "data", "fonts");
  const env = {
    ...process.env, HOME: root, XDG_DATA_HOME: path.join(root, "data"), LANG: "en_US.UTF-8", NO_UPDATE_NOTIFIER: "1", LITHERMES_NO_AUTO_UPDATE: "1",
    ...(source ? { LITHERMES_ICON_FONT_SOURCE: archive } : { LITHERMES_ICON_FONT_SOURCE: path.join(root, "gone.zip") }), ...extra,
  };
  const runtime = {
    env, platform, iconFontPins: pinsFor(ARCHIVE), hasIconFont: () => fs.existsSync(path.join(folder, TTF)),
    shouldAutoUpdate: () => false, scheduleUpdateCheck: () => {},
  };
  return { root, folder, runtime, hermes: path.join(root, "hermes") };
}

async function inProcess(argv, runtime) {
  const out = [];
  const err = [];
  const log = console.log;
  const error = console.error;
  const code = process.exitCode;
  console.log = (...parts) => out.push(parts.join(" "));
  console.error = (...parts) => err.push(parts.join(" "));
  try {
    await main(argv, runtime);
    return { out: out.join("\n"), err: err.join("\n"), code: process.exitCode ?? 0 };
  } finally {
    console.log = log;
    console.error = error;
    process.exitCode = code;
  }
}
const installArgs = (box, ...more) => ["install", "--yes", "--offline", "--no-patch-installed-hermes", "--no-auto-update", ...more, "--hermes-home", box.hermes];

test("a fresh install adds the pinned font with no question, on Linux and macOS, only when none is here", async (t) => {
  for (const platform of ["linux", "darwin"]) {
    const box = seam(t, { platform });
    const first = await inProcess(installArgs(box), box.runtime);
    assert.equal(first.code, 0, first.err);
    assert.match(first.out, /icon font: added SymbolsNerdFontMono-Regular\.ttf/, platform);
    assert.ok(fs.existsSync(path.join(box.folder, TTF)), platform);
    assert.doesNotMatch(first.out, /\[y\/N\]|\?\s*$/m, "no question");
    const again = await inProcess(installArgs(box), box.runtime);
    assert.doesNotMatch(again.out, /^icon font:/m, "a font is here: nothing is added and nothing is said");
  }
});

test("update reinstalls the same way, so it brings the font too", async (t) => {
  const box = seam(t);
  const done = await inProcess(["update", "--yes", "--hermes-home", box.hermes], {
    ...box.runtime, fetchLatestVersion: async () => "0.0.1", offerExtensions: false,
  });
  assert.equal(done.code, 0, done.err);
  assert.ok(fs.existsSync(path.join(box.folder, TTF)));
});

test("an offline or broken download is one line and never fails the install", async (t) => {
  const box = seam(t, { source: false });
  const result = await inProcess(installArgs(box), box.runtime);
  assert.equal(result.code, 0, result.err);
  const rows = result.out.split("\n").filter((row) => /icon font/i.test(row));
  assert.equal(rows.length, 1, result.out);
  assert.match(rows[0], /^icon font: not added \(/);
  assert.equal(fs.existsSync(path.join(box.folder, TTF)), false);
  assert.ok(fs.existsSync(path.join(box.hermes, "plugins", "lithermes", "plugin.yaml")));
});

test("Windows is unchanged: no font step and no line", async (t) => {
  const box = seam(t, { platform: "win32" });
  const result = await inProcess(installArgs(box), box.runtime);
  assert.equal(result.code, 0, result.err);
  assert.doesNotMatch(result.out, /icon font/i);
  assert.equal(fs.existsSync(path.join(box.root, "data", "fonts")), false);
});

test("the automatic update path never downloads", async (t) => {
  const box = seam(t, { extra: { LITHERMES_AUTO_UPDATE_RUNNING: "1" } });
  const result = await inProcess(installArgs(box), box.runtime);
  assert.equal(result.code, 0, result.err);
  assert.doesNotMatch(result.out, /^icon font:/m);
  assert.equal(fs.existsSync(path.join(box.folder, TTF)), false);
});

test("a dry run reads nothing from the network and writes nothing", async (t) => {
  const box = seam(t);
  const result = await inProcess(["install", "--dry-run", "--hermes-home", box.hermes], box.runtime);
  assert.match(result.out, /icon font: would add SymbolsNerdFontMono-Regular\.ttf/);
  assert.equal(fs.existsSync(path.join(box.folder, TTF)), false);
});

test("the private font bridge adds the font once and says one line", async (t) => {
  const box = seam(t);
  fs.mkdirSync(box.hermes, { recursive: true });
  const first = await inProcess(["__icon-font", "--hermes-home", box.hermes], box.runtime);
  assert.equal(first.code, 0, first.err);
  assert.match(first.out, /^icon font: added /);
  assert.ok(fs.existsSync(path.join(box.folder, TTF)));
  const broken = seam(t, { source: false });
  fs.mkdirSync(broken.hermes, { recursive: true });
  const failed = await inProcess(["__icon-font", "--hermes-home", broken.hermes], broken.runtime);
  assert.equal(failed.code, 0);
  assert.match(failed.out, /^icon font: not added \(/);
  assert.doesNotMatch(require("../src/cli").helpText(), /__icon-font/, "the bridge stays out of the help");
});
