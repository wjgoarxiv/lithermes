const assert = require("node:assert/strict");
const { EventEmitter } = require("node:events");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { PassThrough } = require("node:stream");
const { spawnSync } = require("node:child_process");
const { test } = require("node:test");
const { cells, createCards } = require("../src/lib/cards");
const { COMMAND_SPECS, handoffFacts, helpText, main } = require("../src/cli");
const { QUESTIONS, agentGuide } = require("../src/lib/agentGuide");
const { current, hostCompactionPercent, parseAutoHandoff, runConfig, setAutoHandoff } = require("../src/lib/settings");

const UP = "\x1b[A";
const DOWN = "\x1b[B";
const RIGHT = "\x1b[C";
const LEFT = "\x1b[D";
const ENTER = "\r";
const CTRL_C = "\x03";
const CTRL_D = "\x04";
const TRUECOLOR = { TERM: "xterm-256color", COLORTERM: "truecolor", LANG: "en_US.UTF-8" };
const strip = (text) => text.replace(/\x1b\[[0-9;?]*[A-Za-z]/g, "");

// A terminal in memory: what is written, the raw-mode switches, and the rows now on screen.
function terminal({ cols = 80, rows = 40, env = TRUECOLOR, total = 1 } = {}) {
  const input = new PassThrough();
  const output = new PassThrough();
  const modes = [];
  Object.assign(input, { isTTY: true, setRawMode: (on) => modes.push(on) });
  Object.assign(output, { isTTY: true, columns: cols, rows });
  let written = "";
  let screen = [];
  let row = 0;
  output.on("data", (chunk) => {
    const text = String(chunk);
    written += text;
    for (const part of text.match(/\x1b\[\d*[AJK]|\r|\n|(?:(?!\x1b\[\d*[AJK])[^\r\n])+/g) || []) {
      const lift = /^\x1b\[(\d+)A$/.exec(part);
      if (lift) row = Math.max(0, row - Number(lift[1]));
      else if (part === "\x1b[J") screen = screen.slice(0, row);
      else if (part === "\n") row += 1;
      else if (part !== "\r" && part !== "\x1b[K" && strip(part)) screen[row] = part;
    }
  });
  const proc = Object.assign(new EventEmitter(), { pid: 4242, platform: "linux", killed: [] });
  proc.kill = (...args) => proc.killed.push(args);
  const clock = { ms: 0 };
  const ui = createCards({ input, output, env, total, proc, settleMs: 0, now: () => clock.ms });
  const tick = () => new Promise((resolve) => setTimeout(resolve, 8));
  return {
    ui, input, modes, proc, clock,
    written: () => written,
    screen: () => Array.from(screen, (line) => line || ""),
    text: () => Array.from(screen, (line) => strip(line || "")).join("\n"),
    async press(...keys) { await tick(); for (const key of keys) { input.write(key); await tick(); } },
    idle() {
      assert.equal(modes.at(-1), false, "raw mode is off");
      assert.ok(written.lastIndexOf("\x1b[?25h") > written.lastIndexOf("\x1b[?25l"), "the cursor shows");
      assert.equal(input.listenerCount("keypress"), 0);
    },
  };
}

const ABOUT = "On Hermes this writes the note; you run /compact yourself.";
const open = (t, extra = {}) => t.ui.dial({ title: "Auto handoff", note: "When the chat fills up, LIT writes a handoff note so nothing is lost. At how much context?", about: ABOUT, start: 80, ...extra });
// Keys in, the answer out.
async function answerOf(keys, extra = {}, shape) {
  const t = terminal(shape);
  const answer = open(t, extra);
  await t.press(...keys);
  const value = await answer;
  t.idle();
  return value;
}

test("Enter keeps the start value, and the card folds to one line", async () => {
  const t = terminal();
  const answer = open(t);
  await t.press();
  assert.match(t.text(), /╭─ {2}LIT 1\/1 {2}· Auto handoff ─/);
  assert.match(t.text(), /◂ {2}off [━─]*●[━─]* 99 {2}▸/);
  assert.match(t.text(), /80%/);
  assert.match(t.text(), /Enter keeps this/);
  await t.press(ENTER);
  assert.equal(await answer, 80);
  assert.equal(t.text().trim(), "✓ Auto handoff         80%");
  t.idle();
});

test("an untouched dial that starts at off answers off and folds to off", async () => {
  const t = terminal();
  const answer = open(t, { start: null });
  await t.press(ENTER);
  assert.equal(await answer, "off");
  assert.equal(t.text().trim(), "✓ Auto handoff         off");
});

test("left and right move by 5 and stop at both ends", async () => {
  for (const [start, keys, expected] of [
    [80, [RIGHT, ENTER], 85], [80, [LEFT, ENTER], 75], [80, [RIGHT, RIGHT, RIGHT, RIGHT, ENTER], 95],
    [95, [RIGHT, RIGHT, ENTER], 95], [97, [RIGHT, ENTER], 97], [12, [LEFT, ENTER], 10], [7, [RIGHT, ENTER], 10],
    [10, [LEFT, ENTER], "off"], [10, [LEFT, LEFT, LEFT, ENTER], "off"], [null, [LEFT, ENTER], "off"],
    [null, [RIGHT, ENTER], 10], [null, [RIGHT, RIGHT, ENTER], 15], [5, [LEFT, ENTER], "off"],
  ]) assert.equal(await answerOf(keys, { start }), expected, `${start} ${JSON.stringify(keys)}`);
});

test("up and down move by 1, never wrap, and off sits below 1", async () => {
  for (const [start, keys, expected] of [
    [80, [UP, ENTER], 81], [80, [DOWN, ENTER], 79], [99, [UP, UP, ENTER], 99], [98, [UP, UP, UP, ENTER], 99],
    [1, [DOWN, ENTER], "off"], [1, [DOWN, DOWN, ENTER], "off"], [null, [DOWN, ENTER], "off"], [null, [UP, ENTER], 1],
    ["off", [UP, UP, ENTER], 2],
  ]) assert.equal(await answerOf(keys, { start: start === "off" ? null : start }), expected, `${start} ${JSON.stringify(keys)}`);
});

test("typed digits set the value, a second digit within a second joins the first, o turns it off", async () => {
  for (const [keys, expected] of [
    [["8", "0", ENTER], 80], [["5", ENTER], 5], [["9", "9", ENTER], 99], [["0", ENTER], "off"], [["0", "0", ENTER], "off"],
    [["1", "2", "3", ENTER], 3], [["o", ENTER], "off"], [["O", ENTER], "off"], [["o", "7", "0", ENTER], 70],
    [["x", "y", " ", ENTER], 80], [["8", "o", ENTER], "off"],
  ]) assert.equal(await answerOf(keys), expected, JSON.stringify(keys));
  const t = terminal();
  const answer = open(t, { start: 40 });
  await t.press("8");
  t.clock.ms += 1500;
  await t.press("5", ENTER);
  assert.equal(await answer, 5, "a pause starts a new number");
});

test("the knob, the fill and the value under it follow the dial", async () => {
  const at = async (start) => {
    const t = terminal({ cols: 80 });
    const answer = open(t, { start });
    await t.press();
    const rows = t.text().split("\n");
    const track = rows.find((row) => row.includes("●"));
    const under = rows[rows.indexOf(track) + 1];
    await t.press(CTRL_D);
    await answer;
    return { knob: track.indexOf("●"), under: under.indexOf(start === null ? "off" : `${start}%`), fill: (track.match(/━/g) || []).length, track };
  };
  const low = await at(20);
  const mid = await at(60);
  const top = await at(99);
  const none = await at(null);
  assert.ok(low.knob < mid.knob && mid.knob < top.knob);
  assert.ok(low.fill < mid.fill && mid.fill < top.fill);
  assert.equal(none.fill, 0);
  for (const shown of [low, mid, top]) assert.ok(Math.abs(shown.under - shown.knob) <= 3, "the value stands under the knob");
});

test("Ctrl+D leaves the question unanswered; Ctrl+C stops the job", async () => {
  const t = terminal();
  const answer = open(t);
  await t.press(RIGHT, CTRL_D);
  assert.equal(await answer, null);
  assert.match(t.text(), /· Auto handoff +skipped/);
  t.idle();
  const stopped = terminal();
  const never = open(stopped);
  never.then(() => assert.fail("Ctrl+C must not answer"));
  await stopped.press(RIGHT, CTRL_C);
  assert.equal(stopped.proc.exitCode, 130);
  assert.deepEqual(stopped.proc.killed.at(-1), [0, "SIGINT"]);
  assert.match(stopped.text(), /✗ Auto handoff +stopped/);
});

test("the Enter hint says what Enter does", async () => {
  const t = terminal();
  const answer = open(t);
  await t.press();
  assert.match(t.text(), /Enter keeps this/);
  await t.press(RIGHT);
  assert.match(t.text(), /Enter sets 85%/);
  await t.press("o");
  assert.match(t.text(), /Enter sets off/);
  await t.press(CTRL_D);
  await answer;
});

test("a line says what Hermes can do at that point, and a warning shows at or above Hermes' own compaction", async () => {
  const watch = (value) => (value !== "off" && value >= 50 ? { text: "Hermes compacts at about 50% of the window, so it compacts first and no note is written. Choose a lower percent.", warn: true } : { text: "" });
  const t = terminal({ cols: 80 });
  const answer = open(t, { start: 40, watch });
  await t.press();
  assert.match(t.text(), /you run \/compact yourself/);
  assert.doesNotMatch(t.text(), /compacts first/);
  await t.press(RIGHT, RIGHT);
  assert.match(t.text(), /! +Hermes compacts at about 50%/);
  await t.press(LEFT);
  assert.doesNotMatch(t.text(), /compacts first/);
  await t.press(CTRL_D);
  await answer;
});

test("no colour, ASCII and fewer colours keep the same card", async () => {
  const render = async (env) => {
    const t = terminal({ env });
    const answer = open(t, { start: 60 });
    await t.press();
    const shown = { text: t.text(), raw: t.written() };
    await t.press(CTRL_D);
    await answer;
    return shown;
  };
  const plain = await render({ ...TRUECOLOR, NO_COLOR: "1" });
  assert.doesNotMatch(plain.raw, /\x1b\[[0-9;]*m/);
  assert.match(plain.text, /\[LIT 1\/1\] · Auto handoff/);
  assert.match(plain.text, /\[60%\]/);
  const ascii = await render({ TERM: "xterm-256color", LC_ALL: "C" });
  assert.doesNotMatch(ascii.text, /[^\x00-\x7f]/);
  assert.match(ascii.text, /< off =*O-* 99 >/);
  assert.match(ascii.text, /Left\/Right 5 points/);
  const sixteen = (await render({ TERM: "linux", LANG: "en_US.UTF-8" })).raw;
  assert.doesNotMatch(sixteen, /[34]8;[25];/);
  assert.doesNotMatch(sixteen, /NaN/);
});

test("the card fits every window, keeps its hints and the knob, and at every value", async () => {
  for (const cols of [40, 50, 60, 80, 100, 140]) {
    for (const rows of [12, 14, 16, 24, 60]) {
      for (const start of [null, 10, 99]) {
        const t = terminal({ cols, rows });
        const answer = open(t, { start, watch: () => ({ text: "Hermes compacts at about 50% of the window.", warn: start === 99 }) });
        await t.press(RIGHT);
        const label = `${cols}x${rows} from ${start}`;
        assert.ok(t.screen().length < rows, `${label}: ${t.screen().length} rows`);
        assert.ok(t.screen().every((line) => cells(line) < cols), label);
        assert.match(t.text(), /Ctrl\+C/, label);
        assert.match(t.text(), /Enter/, label);
        assert.match(t.text(), /●/, label);
        assert.match(t.text(), /╰─+╯\s*$/, label);
        await t.press(CTRL_D);
        await answer;
      }
    }
  }
});

test("the plain parser takes a number, a number with a percent sign, or off, and nothing else", () => {
  for (const [text, expected] of [
    ["80", 80], ["80%", 80], [" 7 ", 7], ["off", "off"], ["OFF", "off"], ["Off ", "off"], ["1", 1], ["99", 99],
    ["0", null], ["100", null], ["-5", null], ["7.5", null], ["", null], ["on", null], ["eighty", null], ["080", null], ["1e1", null], [undefined, null],
  ]) assert.equal(parseAutoHandoff(text), expected, JSON.stringify(text));
});

function profile(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-dial-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  return { root, home: path.join(root, ".hermes"), file: path.join(root, ".hermes", "lithermes", "auto-handoff.json") };
}
const saved = (box) => JSON.parse(fs.readFileSync(box.file, "utf8"));

test("the installer's write uses the file the config command and the hooks read", (t) => {
  const box = profile(t);
  assert.equal(current(box.home, "autoHandoff"), "off");
  assert.equal(setAutoHandoff(box.home, "off"), false, "off over off writes nothing");
  assert.equal(fs.existsSync(box.file), false);
  assert.equal(setAutoHandoff(box.home, 70), true);
  assert.deepEqual({ ...saved(box), updated: undefined }, { enabled: true, percent: 70, save: true, updated: undefined });
  assert.equal(current(box.home, "autoHandoff"), "70");
  assert.equal(setAutoHandoff(box.home, 70), false, "the same value writes nothing");
  assert.equal(setAutoHandoff(box.home, "off"), true);
  assert.equal(saved(box).enabled, false);
  assert.equal(saved(box).percent, 70, "an explicit off keeps the last percent, as the config command does");
  assert.equal(current(box.home, "autoHandoff"), "off");
  assert.deepEqual(runConfig(box.home, ["autoHandoff", "55"]), ["AUTO_HANDOFF: 55"]);
  assert.equal(current(box.home, "autoHandoff"), "55");
  assert.equal(fs.readdirSync(path.dirname(box.file)).some((name) => name.endsWith(".tmp")), false);
});

test("a damaged, oversized, symlinked or foreign file counts as off, and a symlink is never written through", (t) => {
  const box = profile(t);
  fs.mkdirSync(path.dirname(box.file), { recursive: true });
  for (const text of ["{", "[]", "7", `{"enabled":true,"percent":"80"}`, `{"enabled":true,"percent":100}`, `{"enabled":true,"percent":80,"pad":"${"x".repeat(5000)}"}`]) {
    fs.writeFileSync(box.file, text);
    assert.equal(current(box.home, "autoHandoff"), "off", text.slice(0, 40));
  }
  fs.rmSync(box.file);
  const elsewhere = path.join(box.root, "elsewhere.json");
  fs.writeFileSync(elsewhere, `{"enabled":true,"percent":60,"save":true}`);
  fs.symlinkSync(elsewhere, box.file);
  assert.equal(current(box.home, "autoHandoff"), "off");
  assert.throws(() => setAutoHandoff(box.home, 70), /not a regular file/);
  assert.equal(fs.readFileSync(elsewhere, "utf8"), `{"enabled":true,"percent":60,"save":true}`);
});

test("Hermes' own compaction point comes from config.yaml, and is unknown where it cannot be said", (t) => {
  const box = profile(t);
  const write = (text) => { fs.mkdirSync(box.home, { recursive: true }); fs.writeFileSync(path.join(box.home, "config.yaml"), text); };
  assert.equal(hostCompactionPercent(box.home), 50, "no file: Hermes' default");
  write("model:\n  default: x\n");
  assert.equal(hostCompactionPercent(box.home), 50);
  write("compression:\n  threshold: 0.7\n");
  assert.equal(hostCompactionPercent(box.home), 70);
  write("compression:\n  threshold: 0.9\n  enabled: true\n");
  assert.equal(hostCompactionPercent(box.home), 90);
  write("compression:\n  enabled: false\n");
  assert.equal(hostCompactionPercent(box.home), null);
  write("compression:\n  model_thresholds:\n    gpt: 0.8\n");
  assert.equal(hostCompactionPercent(box.home), null);
  write("compression:\n  threshold_tokens: 100000\n");
  assert.equal(hostCompactionPercent(box.home), null);
  write("compression:\n  threshold: 5\n");
  assert.equal(hostCompactionPercent(box.home), null);
  write("compression: [\n");
  assert.equal(hostCompactionPercent(box.home), null);
});

// The real command line, in a profile folder outside the checkout.
const bin = path.join(__dirname, "..", "bin", "lithermes.js");
function cli(box, args, env = {}) {
  return spawnSync(process.execPath, [bin, ...args, "--hermes-home", box.home], {
    cwd: box.root, encoding: "utf8",
    env: { PATH: `${path.dirname(process.execPath)}${path.delimiter}/usr/bin${path.delimiter}/bin`, HOME: box.root, LANG: "en_US.UTF-8", TERM: "dumb", NO_UPDATE_NOTIFIER: "1", ...env },
  });
}
const INSTALL = ["install", "--yes", "--offline", "--no-auto-update", "--no-hud", "--no-style", "--no-bell", "--no-spinner"];

test("--auto-handoff sets the dial from a script, and names itself in help", (t) => {
  const box = profile(t);
  const run = cli(box, [...INSTALL, "--auto-handoff", "70"]);
  assert.equal(run.status, 0, run.stderr + run.stdout);
  assert.match(run.stdout, /Auto handoff[^\n]*70%/);
  assert.equal(saved(box).percent, 70);
  assert.equal(saved(box).enabled, true);
  const off = cli(box, [...INSTALL, "--auto-handoff=off"]);
  assert.equal(off.status, 0, off.stderr);
  assert.equal(saved(box).enabled, false);
  assert.match(off.stdout, /Auto handoff[^\n]*off/);
  const same = cli(box, [...INSTALL, "--auto-handoff", "off"]);
  assert.equal(same.status, 0, same.stderr);
  assert.ok(COMMAND_SPECS.install.flags["auto-handoff"] !== undefined);
  assert.match(helpText(), /--auto-handoff PERCENT\|off/);
  assert.equal(COMMAND_SPECS.update.flags["auto-handoff"], undefined, "update has its own parser and asks nothing");
});

test("a bad --auto-handoff value stops before any change", (t) => {
  for (const value of ["abc", "0", "100", "7.5", "-3", "on", "80 80"]) {
    const box = profile(t);
    const run = cli(box, [...INSTALL, "--auto-handoff", value]);
    assert.equal(run.status, 2, `${value}: ${run.stderr}`);
    assert.match(run.stderr, /--auto-handoff/);
    if (!value.startsWith("-")) assert.match(run.stderr, /1 to 99 or off/);
    assert.equal(fs.existsSync(box.home), false, `${value}: nothing was created`);
  }
  const box = profile(t);
  const bare = cli(box, [...INSTALL, "--auto-handoff"]);
  assert.equal(bare.status, 2);
  assert.equal(fs.existsSync(box.home), false);
});

test("--yes, --dry-run and --json never ask and never change the setting without the flag", (t) => {
  const box = profile(t);
  const run = cli(box, INSTALL);
  assert.equal(run.status, 0, run.stderr);
  assert.equal(fs.existsSync(box.file), false, "--yes alone writes no setting");
  setAutoHandoff(box.home, 65);
  const before = fs.readFileSync(box.file, "utf8");
  const again = cli(box, INSTALL);
  assert.equal(again.status, 0, again.stderr);
  assert.equal(fs.readFileSync(box.file, "utf8"), before, "--yes keeps what is in force");
  const dry = cli(box, ["install", "--dry-run", "--offline", "--no-auto-update", "--auto-handoff", "30"]);
  assert.equal(dry.status, 0, dry.stderr);
  assert.match(dry.stdout, /Auto handoff[^\n]*30%/);
  assert.equal(fs.readFileSync(box.file, "utf8"), before, "--dry-run writes nothing");
  const json = cli(box, [...INSTALL, "--json", "--auto-handoff", "45"]);
  assert.equal(json.status, 0, json.stderr);
  assert.doesNotMatch(json.stdout, /Auto handoff/, "--json keeps the line out of the output");
  assert.equal(saved(box).percent, 45);
});

test("a file that cannot be written is reported, and the install still ends well", (t) => {
  const box = profile(t);
  fs.mkdirSync(path.dirname(box.file), { recursive: true });
  const elsewhere = path.join(box.root, "elsewhere.json");
  fs.writeFileSync(elsewhere, "{}");
  fs.symlinkSync(elsewhere, box.file);
  const run = cli(box, [...INSTALL, "--auto-handoff", "70"]);
  assert.equal(run.status, 0, run.stderr);
  assert.match(run.stderr, /Auto handoff: not saved/);
  assert.equal(fs.readFileSync(elsewhere, "utf8"), "{}");
});

test("uninstall leaves the setting in place, as it leaves the other saved settings", (t) => {
  const box = profile(t);
  assert.equal(cli(box, [...INSTALL, "--auto-handoff", "70"]).status, 0);
  const done = cli(box, ["uninstall", "--yes", "--offline", "--no-auto-update"]);
  assert.equal(done.status, 0, done.stderr);
  assert.equal(saved(box).percent, 70);
});

test("the install guide and the question list carry the dial", () => {
  const entry = QUESTIONS.find(({ title }) => title === "Auto handoff");
  assert.deepEqual(entry.flags, ["auto-handoff"]);
  assert.equal(QUESTIONS.at(-1), entry, "it is asked after the permission mode");
  assert.match(agentGuide(), /- Auto handoff: [^\n]*--auto-handoff PERCENT\|off/);
});

// The plain question and the cards, on a pseudo-terminal, in a folder that stands in for a Hermes checkout.
const python = process.platform !== "win32" && spawnSync("python3", ["-c", "import pty"]).status === 0;
const ptyScript = path.join(__dirname, "fixtures", "installer-pty.py");
const runtimeStem = ["co", "dex"].join("");
function host(box) {
  const write = (file, text, mode) => {
    fs.mkdirSync(path.dirname(path.join(box.root, file)), { recursive: true });
    fs.writeFileSync(path.join(box.root, file), text, { mode });
  };
  write("bin/hermes", "#!/bin/sh\necho 'Hermes Agent v0.19.0'\n", 0o700);
  write("repo/tools/delegate_tool.py", [
    "def _get_max_concurrent_children():", '    val = cfg.get("max_concurrent_children")', "    return max(1, int(val))",
    'configured_model = str(cfg.get("model") or "").strip() or None',
    'delegation_effort = str(delegation_cfg.get("reasoning_effort") or "").strip()', "effective_model = model or parent_agent.model",
  ].join("\n"));
  write("repo/hermes_cli/runtime_provider.py", `if provider == "openai-${runtimeStem}":\n    api_mode = "${runtimeStem}_responses"\n`);
}
function onPty(box, steps, { env = {}, args = [], cols = 80, rows = 30 } = {}) {
  host(box);
  const result = spawnSync("python3", [ptyScript, process.execPath, bin, "install", "--offline", "--no-auto-update", "--no-hud", "--no-style", "--no-bell",
    "--permission-mode", "safe", "--hermes-home", box.home, "--hermes-repo", path.join(box.root, "repo"), ...args], {
    input: JSON.stringify({ rows, cols, steps }),
    encoding: "utf8",
    env: { PATH: `${path.join(box.root, "bin")}${path.delimiter}${path.dirname(process.execPath)}${path.delimiter}/usr/bin${path.delimiter}/bin`, HOME: box.root, NO_UPDATE_NOTIFIER: "1", ...TRUECOLOR, ...env },
  });
  assert.equal(result.status, 0, result.stderr);
  const run = JSON.parse(result.stdout);
  return { ...run, text: strip(run.output) };
}
const CARD_ROUTE = [1, 2, 3, 4, 5].map((n) => [`LIT ${n}/6`, ENTER]);
const PLAIN_ROUTE = [...Array(4).fill(["Select 0-", "\n"]), ["Enter to continue", "\n"]];

test("the plain question takes a number, off or Enter, and anything else changes nothing", { skip: !python && "needs python3 pty" }, (t) => {
  for (const [typed, expected] of [["65\n", 65], ["off\n", null], ["\n", null], ["nonsense\n", null]]) {
    const box = profile(t);
    const run = onPty(box, [...PLAIN_ROUTE, ["At how much context?", typed]], { env: { TERM: "dumb" } });
    assert.equal(run.typed, 6, run.text.slice(-1500));
    assert.match(run.text, /At how much context\? [^\n]*\[off\]/);
    assert.doesNotMatch(run.output, /\x1b\[/);
    if (expected === null) assert.equal(fs.existsSync(box.file), false, JSON.stringify(typed));
    else assert.equal(saved(box).percent, expected);
  }
});

test("the recommended start is 40 when Hermes' own point is unknown or high, and a lower point keeps winning", (t) => {
  for (const [config, expected] of [
    ["compression:\n  enabled: false\n", "40 is a good start."],
    ["compression:\n  threshold: 0.95\n", "40 is a good start."],
    ["compression:\n  threshold: 0.3\n", "20 is a good start."],
    ["", "40 is a good start."],
  ]) {
    const box = profile(t);
    fs.mkdirSync(box.home, { recursive: true });
    if (config) fs.writeFileSync(path.join(box.home, "config.yaml"), config);
    assert.equal(handoffFacts(box.home, {}).first, expected, JSON.stringify(config));
    assert.equal(handoffFacts(box.home, {}).start, null, "an untouched dial starts at off");
  }
  const box = profile(t);
  setAutoHandoff(box.home, 70);
  assert.equal(handoffFacts(box.home, {}).start, 70, "a saved percent keeps winning");
  assert.equal(handoffFacts(box.home, {}).first, "", "no recommendation over a saved percent");
});

test("the real installer shows the dial last, drives it with keys, folds it and writes the pick", { skip: !python && "needs python3 pty" }, (t) => {
  const box = profile(t);
  const run = onPty(box, [...CARD_ROUTE, ["LIT 6/6", `${RIGHT}${RIGHT}${ENTER}`]]);
  assert.equal(run.typed, 6, run.text.slice(-1500));
  assert.match(run.text, /· Auto handoff/);
  assert.match(run.text, /✓ Auto handoff +15%/);
  assert.match(run.text, /Auto handoff +15%[^]*is installed/, "the closing card repeats the line");
  assert.equal(saved(box).percent, 15);
  assert.equal(saved(box).enabled, true);
  const kept = profile(t);
  const untouched = onPty(kept, [...CARD_ROUTE, ["LIT 6/6", ENTER]]);
  assert.match(untouched.text, /✓ Auto handoff +off/);
  assert.equal(fs.existsSync(kept.file), false, "Enter on an untouched dial writes nothing");
});

test("the flag takes the card off the count", { skip: !python && "needs python3 pty" }, (t) => {
  const box = profile(t);
  const run = onPty(box, CARD_ROUTE.map(([text, keys]) => [text.replace("/6", "/5"), keys]), { args: ["--auto-handoff", "60"] });
  assert.equal(run.typed, 5, run.text.slice(-1500));
  assert.doesNotMatch(run.text, /At how much context/);
  assert.equal(saved(box).percent, 60);
  assert.match(run.text, /Auto handoff +60%/);
});
