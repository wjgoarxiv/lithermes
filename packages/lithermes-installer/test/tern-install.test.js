const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { PassThrough } = require("node:stream");
const { spawnSync } = require("node:child_process");
const { test } = require("node:test");
const { COMMAND_SPECS, helpText, main, maybeOfferTernList } = require("../src/cli");
const { ID, SOURCE, findTern, treeHash } = require("../src/lib/ternList");

// `lithermes tern` and the one question about the list. Tern is a stand-in that logs what it was told, or the real one
// with settings of its own; every home is a throwaway folder.
const bin = path.join(__dirname, "..", "bin", "lithermes.js");
const REAL = findTern(process.env);
const QUESTION = /sidebar\? .*\[y\/N\] $/su;

// A stand-in for the `tern` program: it knows `plugin dir`, `plugin install` and `plugin remove`.
const STAND_IN = `
const fs = require("node:fs");
const path = require("node:path");
const [, verb, what, more] = process.argv.slice(2);
const dir = path.join(process.env.TERN_CONFIG_DIR, "plugins");
fs.appendFileSync(process.env.STAND_IN_LOG, [verb, more].filter(Boolean).join(" ") + "\\n");
if (verb === "dir") console.log(JSON.stringify({ dir }));
else if (process.env.STAND_IN_BROKEN) { console.error("tern: no room"); process.exit(1); }
else if (verb === "install") {
  const at = path.join(dir, "lithermes");
  if (fs.existsSync(at) && more !== "--force") { console.error("tern: is installed"); process.exit(1); }
  fs.rmSync(at, { recursive: true, force: true });
  fs.cpSync(what, at, { recursive: true });
} else if (verb === "remove") fs.rmSync(path.join(dir, what), { recursive: true });
`;

function box(t, real = null) {
  const root = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-tern-install-")));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const home = path.join(root, ".hermes");
  const log = path.join(root, "log");
  const config = path.join(root, "tern-settings");
  const tern = path.join(root, process.platform === "win32" ? "tern.cmd" : "tern");
  fs.mkdirSync(home);
  if (!real) {
    const script = path.join(root, "stand-in.cjs");
    fs.writeFileSync(script, STAND_IN);
    fs.writeFileSync(tern, process.platform === "win32" ? `@"${process.execPath}" "${script}" %*\r\n` : `#!/bin/sh\nexec '${process.execPath}' '${script}' "$@"\n`, { mode: 0o755 });
  }
  const { SystemRoot, ComSpec, PATHEXT } = process.env;
  const env = {
    PATH: path.dirname(process.execPath), HOME: root, USERPROFILE: root, HERMES_HOME: home, NO_COLOR: "1", LITHERMES_NO_AUTO_UPDATE: "1", LITHERMES_NO_UPDATE_CHECK: "1",
    TERN_EXE: real || tern, TERN_CONFIG_DIR: config, TERN_DAEMON_SOCKET: path.join(root, "d.sock"), STAND_IN_LOG: log,
    ...(SystemRoot ? { SystemRoot, ComSpec, PATHEXT } : {}),
  };
  const settings = path.join(home, "lithermes", "tern-list.json");
  const one = {
    root, home, env, settings, plugin: path.join(config, "plugins", ID), link: path.join(config, "plugins", `${ID}.path`),
    panes: path.join(home, "lithermes", "tern-panes"),
    /** What Tern was told, without the questions where its folder is. */
    told: () => (fs.existsSync(log) ? fs.readFileSync(log, "utf8").trim().split("\n").filter((line) => line !== "dir") : []),
    saved: () => (fs.existsSync(settings) ? JSON.parse(fs.readFileSync(settings, "utf8")) : null),
    save(value) { fs.mkdirSync(path.dirname(settings), { recursive: true }); fs.writeFileSync(settings, JSON.stringify(value)); },
    cli(words, more = {}) {
      const run = spawnSync(process.execPath, [bin, ...words, "--hermes-home", home], { encoding: "utf8", env: { ...env, ...more }, input: "y\ny\ny\n", timeout: 60_000 });
      return { status: run.status, text: run.stdout + run.stderr };
    },
    /** The question alone, as a terminal install or update asks it. Null types nothing, so a run that asks would hang. */
    async ask(answer, { prompt = true, interactive = true, flags = {}, more = {}, put } = {}) {
      const [stdin, stdout, logs] = [new PassThrough(), new PassThrough(), []];
      let shown = "";
      stdout.on("data", (chunk) => {
        shown += chunk;
        if (answer !== null && /\[y\/N\] $/.test(shown)) stdin.write(`${answer}\n`);
      });
      const result = await maybeOfferTernList({ "hermes-home": home, ...flags }, { isInteractive: interactive, env: { ...env, ...more }, streams: { stdin, stdout } }, { prompt, put, report: (_, text) => logs.push(text) });
      return { result, asked: QUESTION.test(shown), shown, text: logs.join("\n") };
    },
    /** A file that a chat wrote for the list. */
    pane() { fs.mkdirSync(one.panes, { recursive: true }); fs.writeFileSync(path.join(one.panes, "4.json"), "{}"); },
    /** A list from an older LitHermes. */
    older() {
      fs.mkdirSync(one.plugin, { recursive: true });
      fs.writeFileSync(path.join(one.plugin, "plugin.toml"), 'schema = 1\nid = "lithermes"\nname = "LitHermes"\nversion = "0.9.0"\nwindow = "main.luau"\n');
      fs.writeFileSync(path.join(one.plugin, "main.luau"), "\n");
      one.save({ list: "on", sha256: treeHash(one.plugin) });
    },
  };
  return one;
}
const current = (one) => fs.existsSync(one.plugin) && treeHash(one.plugin) === treeHash(SOURCE);
const INSTALL = ["install", "--yes", "--offline", "--no-patch-installed-hermes"];

test("one question with No as the answer of Enter, and a no is kept and writes nothing into Tern", async (t) => {
  for (const answer of ["", "n", "maybe"]) {
    const one = box(t);
    const first = await one.ask(answer);
    assert.ok(first.asked, first.shown);
    assert.match(first.shown, /hermes --tui/);
    assert.equal(first.result, "declined");
    assert.match(first.text, /lithermes tern on/);
    assert.deepEqual([one.saved(), one.told(), fs.existsSync(one.plugin)], [{ list: "off" }, [], false]);
    assert.equal((await one.ask(null)).asked, false, "not asked again");
  }
});

for (const real of REAL ? [null, REAL] : [null]) {
  test(`${real ? "the real Tern" : "a stand-in for Tern"}: a yes adds the list, a second install leaves it, uninstall takes it and the pane files out`, async (t) => {
    const one = box(t, real);
    const yes = await one.ask("y");
    assert.equal(yes.result, "installed", yes.text);
    assert.ok(current(one));
    assert.deepEqual(one.saved(), { list: "on", sha256: treeHash(SOURCE) });
    const again = one.cli(INSTALL);
    assert.equal(again.status, 0, again.text);
    assert.ok(current(one));
    if (!real) assert.deepEqual(one.told(), ["install"]);
    assert.equal((await one.ask(null)).asked, false);
    fs.mkdirSync(one.panes, { recursive: true });
    for (const name of ["4.json", "5.json.12.tmp", "keep.txt"]) fs.writeFileSync(path.join(one.panes, name), "{}");
    assert.match(one.cli(["uninstall", "--dry-run"]).text, /list in Tern: would take it out/);
    assert.ok(current(one));
    const out = one.cli(["uninstall", "--yes"]);
    assert.equal(out.status, 0, out.text);
    assert.match(out.text, /list in Tern: out/);
    assert.deepEqual([fs.existsSync(one.plugin), one.saved(), fs.readdirSync(one.panes)], [false, null, ["keep.txt"]]);
  });
}

test("an install and an update renew an older own list without a question", async (t) => {
  for (const real of REAL ? [null, REAL] : [null]) {
    const one = box(t, real);
    one.older();
    const run = one.cli(INSTALL);
    assert.equal(run.status, 0, run.text);
    assert.match(run.text, /list in Tern: renewed/);
    assert.ok(current(one));
    assert.deepEqual(one.saved(), { list: "on", sha256: treeHash(SOURCE) });
    if (!real) assert.deepEqual(one.told(), ["install --force"]);
  }
});

test("a list the user took out of Tern stays out, and the chats write no more files for it", async (t) => {
  const one = box(t);
  one.save({ list: "on", sha256: treeHash(SOURCE) });
  one.pane();
  const run = one.cli(INSTALL);
  assert.equal(run.status, 0, run.text);
  assert.match(run.text, /list in Tern: no longer in Tern, so the chats stop writing for it/);
  assert.deepEqual([one.told(), fs.existsSync(one.plugin)], [[], false]);
  assert.deepEqual([one.saved(), fs.existsSync(one.panes)], [{ list: "off" }, false]);
  assert.match(one.cli(["tern"]).text, /not in Tern.*lithermes tern on/s);
});

test("a plugin of that name that is linked, edited or of someone else stays, and it is said", async (t) => {
  const cases = {
    linked: (one) => { fs.mkdirSync(path.dirname(one.link), { recursive: true }); fs.writeFileSync(one.link, "/work/mine"); },
    foreign: (one) => { fs.mkdirSync(one.plugin, { recursive: true }); fs.writeFileSync(path.join(one.plugin, "plugin.toml"), 'id = "lithermes"\n'); },
    "a link": (one) => { fs.mkdirSync(path.dirname(one.plugin), { recursive: true }); fs.symlinkSync(SOURCE, one.plugin); },
    edited: (one) => { fs.cpSync(SOURCE, one.plugin, { recursive: true }); fs.appendFileSync(path.join(one.plugin, "rows.css"), ".head { color: red; }\n"); one.save({ list: "on", sha256: treeHash(SOURCE) }); },
  };
  const state = (one) => (fs.existsSync(one.plugin) ? treeHash(one.plugin) : fs.existsSync(one.link));
  for (const [name, put] of Object.entries(cases)) {
    const one = box(t);
    put(one);
    const before = state(one);
    const { asked, text } = await one.ask(null);
    assert.equal(asked, false, name);
    if (one.saved()) assert.match(one.cli(INSTALL).text, /stays as it is/, name);
    else assert.match(text, /stays as it is/, name);
    for (const words of [["tern"], ["tern", "on"], ["tern", "off"]]) assert.match(one.cli(words).text, /stays as it is/, `${name}: ${words.join(" ")}`);
    assert.deepEqual([one.told(), state(one)], [[], before], name);
  }
});

test("--yes, --json, --dry-run, --offline, CI and no terminal never wait and answer nothing", async (t) => {
  const one = box(t);
  for (const how of [{ prompt: false }, { interactive: false }, { more: { CI: "1" } }, { flags: { json: true } }, { flags: { "dry-run": true } }, { flags: { offline: true } }]) {
    assert.deepEqual([(await one.ask(null, how)).asked, one.saved()], [false, null], JSON.stringify(how));
  }
  assert.equal(one.cli(INSTALL).status, 0);
  assert.equal(one.cli(["install", "--dry-run"]).status, 0);
  assert.deepEqual([one.told(), one.saved()], [[], null]);
});

test("without Tern there is no question, and the command says so", async (t) => {
  const one = box(t);
  const none = { TERN_EXE: path.join(one.root, "nowhere", "tern") };
  assert.equal((await one.ask(null, { more: none })).asked, false);
  const on = one.cli(["tern", "on"], none);
  assert.equal(on.status, 1);
  assert.match(on.text, /Tern was not found/);
  assert.equal(one.saved(), null);
  assert.equal(findTern({}), null, "no home, no Tern");
});

test("the command puts the list in, takes it out and tells how it stands", async (t) => {
  const one = box(t);
  assert.match(one.cli(["tern"]).text, /not in Tern/);
  assert.match(one.cli(["tern", "on", "--dry-run"]).text, /would add.*Nothing was changed/s);
  assert.deepEqual(one.told(), []);
  const on = one.cli(["tern", "on"]);
  assert.equal(on.status, 0, on.text);
  assert.ok(current(one));
  assert.match(one.cli(["tern"]).text, /is in the sidebar of Tern\./);
  assert.match(one.cli(["doctor", "--offline"]).text, /^list in Tern: PASS$/m);
  fs.mkdirSync(one.panes, { recursive: true });
  fs.writeFileSync(path.join(one.panes, "4.json"), "{}");
  assert.match(one.cli(["tern", "off", "--dry-run"]).text, /would take.*Nothing was changed/s);
  const off = one.cli(["tern", "off"]);
  assert.equal(off.status, 0, off.text);
  assert.deepEqual([fs.existsSync(one.plugin), one.saved(), fs.existsSync(one.panes)], [false, { list: "off" }, false]);
  assert.deepEqual(one.told(), ["install", "remove"]);
  assert.equal(one.cli(["tern", "sideways"]).status, 2);
  assert.ok(COMMAND_SPECS.tern);
  assert.match(helpText(), /tern \[on\|off\]/);
});

test("with the goal card off the command says why the list stays empty", (t) => {
  const one = box(t);
  fs.mkdirSync(path.join(one.home, "lithermes"), { recursive: true });
  fs.writeFileSync(path.join(one.home, "lithermes", "tui-card.json"), '{"mode":"off"}');
  assert.match(one.cli(["tern", "on"]).text, /goal card is off.*lithermes hud card on/s);
});

test("where Tern does not let the list go, the chats still stop writing for it, and it can go later", (t) => {
  for (const words of [["tern", "off"], ["uninstall", "--yes"]]) {
    const one = box(t);
    assert.equal(one.cli(INSTALL).status, 0);
    assert.equal(one.cli(["tern", "on"]).status, 0);
    one.pane();
    assert.match(one.cli(words, { STAND_IN_BROKEN: "1" }).text, /not taken out: tern: no room/, words[0]);
    assert.ok(current(one));
    assert.deepEqual([one.saved(), fs.existsSync(one.panes)], [{ list: "off", sha256: treeHash(SOURCE) }, false], words[0]);
    assert.equal(one.cli(["tern", "off"]).status, 0);
    assert.equal(fs.existsSync(one.plugin), false);
  }
});

test("a copy that another Hermes home renewed is known as our own at the next update", (t) => {
  const one = box(t);
  one.older();
  fs.rmSync(one.plugin, { recursive: true });
  fs.cpSync(SOURCE, one.plugin, { recursive: true });
  assert.equal(one.cli(INSTALL).status, 0);
  assert.deepEqual([one.told(), one.saved()], [[], { list: "on", sha256: treeHash(SOURCE) }]);
});

test("an install that Tern refuses is never called installed", async (t) => {
  const one = box(t);
  const run = one.cli(["tern", "on"], { STAND_IN_BROKEN: "1" });
  assert.equal(run.status, 1);
  assert.match(run.text, /not added: tern: no room/);
  assert.equal(one.saved(), null, "the question can come again");
  const asked = await one.ask("y", { more: { STAND_IN_BROKEN: "1" } });
  assert.equal(asked.result, "failed");
  one.older();
  assert.match(one.cli(INSTALL, { STAND_IN_BROKEN: "1" }).text, /not renewed: tern: no room/);
});

test("an update to a newer LitHermes asks once and lets the newer copy put its own list in", async (t) => {
  const one = box(t);
  const spawned = [];
  const [stdin, stdout] = [new PassThrough(), new PassThrough()];
  let shown = "";
  stdout.on("data", (chunk) => { shown += chunk; if (/\[y\/N\] $/.test(shown)) stdin.write(QUESTION.test(shown) ? "y\n" : "n\n"); });
  const log = console.log;
  console.log = () => {};
  try {
    await main(["update", "--hermes-home", one.home], {
      isInteractive: true, env: one.env, streams: { stdin, stdout }, fetchLatestVersion: async () => "999.0.0",
      spawnSync: (command, args) => { spawned.push(args.join(" ")); return { status: 0 }; },
    });
  } finally {
    console.log = log;
  }
  assert.equal(spawned.length, 2, spawned.join("\n"));
  assert.match(spawned[1], /@litfamily\/lithermes@999\.0\.0 -- lithermes tern on --hermes-home /);
  assert.equal(one.saved(), null, "the newer copy records it");
});

// In WSL the window that shows the chats is Tern for Windows, which reads only the plugins of Windows. The stand-ins for
// `tern.exe` and `wslpath` take and give Windows paths as the real ones do.
const posix = process.platform === "win32" ? "the stand-ins are shell scripts" : false;
function wsl(t, { own = true } = {}) {
  const one = box(t);
  const folder = path.join(one.root, "bin");
  const config = path.join(one.root, "windows");
  const log = path.join(one.root, "windows-log");
  fs.mkdirSync(folder);
  const script = (name, text) => fs.writeFileSync(path.join(folder, name), `#!/bin/sh\n${text}\n`, { mode: 0o755 });
  script("wslpath", `case "$1" in
  -w) [ -e "$2" ] || exit 1; printf '%s\\n' "//wsl.localhost/Test$2" | tr / '\\\\' ;;
  -u) printf '%s\\n' "$2" | sed 's/^C://' ;;
esac`);
  script("tern.exe", `export TERN_CONFIG_DIR='${config}' STAND_IN_LOG='${log}' STAND_IN_BROKEN="$WINDOWS_BROKEN"
if [ "$2" = dir ]; then printf '{"dir":"C:${config}/plugins"}'; exit 0; fi
if [ "$2" = install ]; then
  case "$3" in //wsl.localhost/Test/*) ;; *) echo 'no such folder in Windows' >&2; exit 1 ;; esac
  from="\${3#//wsl.localhost/Test}"; shift 3; set -- plugin install "$from" "$@"
fi
exec '${process.execPath}' '${path.join(one.root, "stand-in.cjs")}' "$@"`);
  Object.assign(one.env, { PATH: `${folder}:${one.env.PATH}:/usr/bin:/bin`, WSL_DISTRO_NAME: "Test", ...(own ? {} : { TERN_EXE: path.join(one.root, "nowhere", "tern") }) });
  const there = path.join(config, "plugins", ID);
  return Object.assign(one, {
    there,
    windowsTold: () => (fs.existsSync(log) ? fs.readFileSync(log, "utf8").trim().split("\n") : []),
    isThere() {
      assert.deepEqual(JSON.parse(fs.readFileSync(path.join(there, "config.json"), "utf8")), { homes: [`//wsl.localhost/Test${one.home}`], wsl: true });
      for (const name of fs.readdirSync(SOURCE)) assert.equal(fs.readFileSync(path.join(there, name), "utf8"), fs.readFileSync(path.join(SOURCE, name), "utf8"), name);
    },
  });
}

test("in WSL one yes puts the list into Tern for Windows too, and off and uninstall take it out of both", { skip: posix }, async (t) => {
  for (const own of [true, false]) {
    const one = wsl(t, { own });
    const yes = await one.ask("y");
    assert.equal(yes.result, "installed", yes.text);
    assert.match(yes.text, /Tern for Windows: added to the sidebar.*WSL tabs you open from now on/s);
    one.isThere();
    assert.equal(current(one), own);
    assert.equal(one.cli(INSTALL).status, 0);
    assert.deepEqual([one.told(), one.windowsTold()], [own ? ["install"] : [], ["install"]]);
    assert.match(one.cli(["tern"]).text, /Tern for Windows/);
    one.pane();
    const off = one.cli(["tern", "off"]);
    assert.equal(off.status, 0, off.text);
    assert.deepEqual([fs.existsSync(one.plugin), fs.existsSync(one.there), fs.existsSync(one.panes), one.saved()], [false, false, false, { list: "off" }]);
    assert.equal(one.cli(["tern", "on"]).status, 0);
    one.isThere();
    assert.equal(one.cli(["uninstall", "--yes"]).status, 0);
    assert.deepEqual([fs.existsSync(one.plugin), fs.existsSync(one.there), one.saved()], [false, false, null]);
  }
});

test("an update brings the list to Tern for Windows, renews it there, and leaves it out once it was taken out", { skip: posix }, (t) => {
  const one = wsl(t);
  assert.equal(one.cli(["tern", "on"], { WSL_DISTRO_NAME: "" }).status, 0); // as a release that did not look for Windows left it
  assert.equal(fs.existsSync(one.there), false);
  assert.match(one.cli(INSTALL).text, /Tern for Windows: added/);
  one.isThere();
  fs.writeFileSync(path.join(one.there, "plugin.toml"), 'id = "lithermes"\nversion = "0"\n');
  one.save({ ...one.saved(), windows: treeHash(one.there) });
  assert.match(one.cli(INSTALL).text, /Tern for Windows: renewed/);
  one.isThere();
  fs.rmSync(one.there, { recursive: true });
  assert.equal(one.cli(INSTALL).status, 0);
  assert.deepEqual([fs.existsSync(one.there), current(one), one.saved().list], [false, true, "on"]);
});

test("a plugin of someone else in Tern for Windows stays, and what Tern for Windows refuses is told", { skip: posix }, (t) => {
  const foreign = wsl(t);
  fs.mkdirSync(foreign.there, { recursive: true });
  fs.writeFileSync(path.join(foreign.there, "plugin.toml"), 'id = "lithermes"\n');
  assert.match(foreign.cli(["tern", "on"]).text, /lithermes in Tern for Windows .*stays as it is/);
  assert.deepEqual([fs.readdirSync(foreign.there), current(foreign)], [["plugin.toml"], true]);
  const broken = wsl(t);
  const run = broken.cli(["tern", "on"], { WINDOWS_BROKEN: "1" });
  assert.equal(run.status, 1);
  assert.match(run.text, /Tern for Windows: not added: tern: no room/);
  assert.ok(current(broken));
  assert.equal(broken.saved().list, "on");
});

test("a Hermes home elsewhere and a profile are named for Tern for Windows by their homes", { skip: posix }, (t) => {
  const one = wsl(t);
  const profile = path.join(one.home, "profiles", "coder");
  fs.mkdirSync(profile, { recursive: true });
  const run = spawnSync(process.execPath, [bin, "tern", "on", "--hermes-home", profile], { encoding: "utf8", env: one.env });
  assert.equal(run.status, 0, run.stdout + run.stderr);
  one.isThere();
  const other = path.join(one.root, "elsewhere");
  fs.mkdirSync(other);
  spawnSync(process.execPath, [bin, "tern", "on", "--hermes-home", other], { encoding: "utf8", env: one.env });
  assert.deepEqual(JSON.parse(fs.readFileSync(path.join(one.there, "config.json"), "utf8")).homes, [one.home, other].map((home) => `//wsl.localhost/Test${home}`));
});
