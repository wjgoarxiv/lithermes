const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { test } = require("node:test");
const { findTern } = require("../src/lib/ternList");

// The list in the sidebar of a real Tern without a window: a home of its own, no settings and none of the user's plugins.
// LITHERMES_TERN_SHOTS=<folder> keeps the pictures.
const TERN = findTern(process.env);
const skip = TERN ? false : "no Tern on this computer";
const PLUGIN = path.resolve(__dirname, "../assets/tern-list");
const CHAT = path.join(__dirname, "fixtures", "tern-chat.mjs");
const MINUTE = 60;
const HALF = 30; // away from the edge between two minutes
const NOW = () => Date.now() / 1000;
const NEW_TAB = "tab new\nready\n";
const STAGES = [["plan", "done"], ["runs", "done"], ["review", "active"], ["gate", "todo"]];

/** A record of the goal card whose last word is `ago` seconds old. */
const goal = (ago, over = {}) => ({
  v: 1, at: NOW() - ago, since: NOW() - ago - 60, working: false, title: "A goal", status: "active", passed: 2, total: 3, gate: false, next: "",
  stages: STAGES, runs: [], route: "lit-loop", ...over,
});
const lanes = (ago) => ["code", "tests"].map((name) => ({ name, state: "running", since: NOW() - ago, touched: NOW() }));

/** Plays a scene. CHAT(name, pane) in it types what starts one of `chats`; Tern numbers the panes 2, 4, 6 and so on. */
function play(t, name, scene, chats, { before, edit, env: more } = {}) {
  const root = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-tern-")));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const home = path.join(root, ".hermes");
  const data = path.join(home, "lithermes");
  const panes = path.join(data, "tern-panes");
  fs.mkdirSync(panes, { recursive: true, mode: 0o700 });
  fs.writeFileSync(path.join(data, "tern-list.json"), '{"list":"on"}');
  before?.({ root, home, panes });
  const plugin = path.join(root, "plugin");
  fs.cpSync(PLUGIN, plugin, { recursive: true });
  edit?.(plugin);
  let text = scene;
  for (const [id, { profile, program = "hermes", ...about }] of Object.entries(chats)) {
    // Named as the real program: on a busy computer Tern's clock for a command falls behind, and the list knows a `hermes` without it.
    const file = path.join(root, id, program);
    fs.mkdirSync(path.dirname(file));
    const at = profile ? path.join(home, "profiles", profile) : home;
    if (profile) {
      fs.mkdirSync(path.join(at, "lithermes"), { recursive: true });
      fs.writeFileSync(path.join(at, "lithermes", "tern-list.json"), '{"list":"on"}');
    }
    fs.writeFileSync(`${file}.facts`, JSON.stringify(about));
    fs.writeFileSync(file, `#!/bin/sh\nexec '${process.execPath}' '${CHAT}' '${at}' "$1" "$(cat '${file}.facts')"\n`, { mode: 0o755 });
    text = text.replaceAll(new RegExp(`CHAT\\(${id}, (\\d+)\\)`, "gu"), `type "${file} $1"\nkey Enter\nexpect "is here"`);
  }
  const script = path.join(root, `${name}.txt`);
  fs.writeFileSync(script, `size 1100 700\nready\ntabs vertical\n${text}`);
  const env = { ...process.env, HOME: root, TERN_CONFIG_DIR: path.join(root, "c"), TERN_DAEMON_SOCKET: path.join(root, "d.sock"), ...more?.(root) };
  for (const key of ["TERN_PANE", "TERN_PANE_SOCKET", "TERN_WINDOW_KEY", "HERMES_HOME"]) if (!more?.(root)[key]) delete env[key];
  const out = process.env.LITHERMES_TERN_SHOTS || path.join(root, "out");
  const run = spawnSync(TERN, ["plugin", "test", plugin, script, "--out", out], { cwd: root, encoding: "utf8", env, timeout: 120_000 });
  const left = fs.existsSync(panes) ? fs.readdirSync(panes).sort() : [];
  assert.equal(run.status, 0, `${run.stdout}${run.stderr}\n${left.map((name) => `${name}: ${fs.readFileSync(path.join(panes, name), "utf8")}`).join("\n")}`);
  assert.doesNotMatch(run.stdout + run.stderr, /style sheet has errors|plugin handler failed|could not be read/u);
  return left;
}

const asks = () => ({ title: "✓ Invoice export · gpt-x · ~/shop", folder: "/work/shop", record: goal(4 * MINUTE + HALF, { question: "Shall I use CSV for the export?", context: 86 }) });
const broke = () => ({ title: "✓ gpt-x · ~/api", folder: "/work/api", record: goal(3 * MINUTE + HALF, { working: true, pid: spawnSync(process.execPath, ["-e", ""]).pid }) });
const ready = () => ({ title: "✓ gpt-x · ~/docs", folder: "/work/docs", record: goal(12 * MINUTE + HALF, { status: "complete", passed: 3 }) });
const works = () => ({ title: "⏳ Sign-up page · gpt-x · ~/signup", folder: "/work/signup", record: goal(1, { working: true, lanes: lanes(60) }) });
const rests = () => ({ title: "✓ gpt-x · ~/notes", folder: "/work/notes" });

test("the chats stand in the sidebar, those that need the user first, each with what it asks or how far it is", { skip }, (t) => {
  play(t, "order", `CHAT(rests, 2)
${NEW_TAB}CHAT(works, 4)
${NEW_TAB}CHAT(ready, 6)
${NEW_TAB}CHAT(broke, 8)
${NEW_TAB}CHAT(asks, 10)
key Meta+1
wait 2500
shot chats
expect-node ".chat.waiting + .chat.failed + .chat.finished + .chat.working + .chat.resting"
expect-node ".chat.waiting[title='Invoice export, waits for you, 4m: Shall I use CSV for the export?']"
expect-node ".chat.waiting .full[title='86% of the context is used']"
expect-node ".chat.failed[title='api, stopped before it was done, 3m']"
expect-node ".chat.finished[title='docs, finished, 12m']"
expect-node ".chat.working[title='Sign-up page, works: review, 2/3 proven']"
expect-node ".chat.working .crew[title='code, tests']"
expect-node ".chat.resting[title='notes, rests']"
`, { rests: rests(), works: works(), ready: { ...ready(), until: 8 }, broke: { ...broke(), until: 10, behind: 6 }, asks: { ...asks(), behind: 8 } });
});

test("in Tern for Windows the list reads the homes in WSL, and a WSL shell learns the number of its pane", { skip }, (t) => {
  const inWindows = (plugin) => fs.writeFileSync(path.join(plugin, "config.json"), JSON.stringify({ homes: [path.join(plugin, "..", ".hermes")], wsl: true }));
  play(t, "wsl", `CHAT(ready, 2)
${NEW_TAB}CHAT(other, 4)
wait 2500
expect-node ".chat.finished + .chat.resting"
`, { ready: ready(), other: { ...rests(), profile: "work" } }, { edit: inWindows, env: (root) => ({ HOME: path.join(root, "nobody") }) });
  // The first WSL tab may come long after the window; its chat must not wait for the look that comes once a minute.
  const later = (plugin) => {
    inWindows(plugin);
    change(plugin, "wsl.luau", "function wsl.awake(panes: { any }): boolean\n", "local looks = 0\nfunction wsl.awake(panes: { any }): boolean\n\tlooks += 1\n\tif looks < 8 then\n\t\treturn false\n\tend\n");
  };
  play(t, "wsl-later", `CHAT(ready, 2)\nwait 9000\nexpect-node ".chat"\n`, { ready: ready() }, { edit: later });
  // Without a window Tern takes the shell of SHELL; this one notes what it was given. One shell stands ready before Tern has
  // read the plugin, so only some of them can know.
  const given = (shell, edit) => {
    let note;
    play(t, "given", NEW_TAB, {}, { edit, env: (root) => {
      note = path.join(root, "given");
      fs.writeFileSync(path.join(root, shell), `#!/bin/sh\necho "$WSLENV" >> '${note}'\nexec /bin/sh "$@"\n`, { mode: 0o755 });
      return { SHELL: path.join(root, shell), WSLENV: "COLORTERM/u" };
    } });
    return fs.readFileSync(note, "utf8");
  };
  assert.match(given("wsl.exe", inWindows), /^TERN_PANE\/u:COLORTERM\/u\b/mu);
  for (const plain of [given("other.exe", inWindows), given("wsl.exe")]) assert.doesNotMatch(plain, /TERN_PANE/u);
});

test("what Hermes asks now stands before an old question, and a chat without a goal is told by its title", { skip }, (t) => {
  play(t, "now", `CHAT(rests, 2)
${NEW_TAB}CHAT(approval, 4)
${NEW_TAB}CHAT(answered, 6)
${NEW_TAB}CHAT(plain, 8)
${NEW_TAB}CHAT(choice, 10)
key Meta+1
wait 2500
shot now
expect-node ".chat.waiting[title='shop, waits for you, now: waits for your answer']"
expect-node ".chat.waiting[title='travel, waits for you, now: Which photo comes first?']"
expect-node ".chat.working[title='shop, works: review, 2/3 proven']"
expect-node ".chat.working[title='blog, works: works']"
`, {
    rests: rests(),
    approval: { ...asks(), title: "⚠ gpt-x · ~/shop" },
    answered: { ...asks(), title: "⏳ gpt-x · ~/shop" },
    plain: { title: "⏳ gpt-x · ~/blog", folder: "/work/blog" },
    choice: { title: "⚠ gpt-x · ~/travel", folder: "/work/travel", record: goal(1, { working: true, asks: "Which photo comes first?", question: "The old one?" }) },
  });
});

test("the name is Hermes' own name of the chat, also with a point in it, or else the folder", { skip }, (t) => {
  play(t, "names", `CHAT(named, 2)
${NEW_TAB}CHAT(brand, 4)
wait 2500
expect-node ".chat[title='Fix · then ship, rests']"
expect-node ".chat[title='api, rests']"
`, { named: { title: "✓ Fix · then ship · gpt-x · ~/a", folder: "/work/a" }, brand: { title: "Hermes", folder: "/work/api" } });
});

test("a long question and helpers fit a narrow list, large letters and a dark window", { skip }, (t) => {
  const long = { ...asks(), title: "✓ Export of the invoices of this quarter · gpt-x · ~/shop", record: goal(90, { context: 91, question: "Shall I write the invoices as CSV with a semicolon, or keep the file as it is?" }) };
  for (const [name, size, css] of [["narrow", 14, ".head, .chats { width: 140px; }"], ["large", 20, ""]]) {
    play(t, name, `ui-font-size ${size}
CHAT(works, 2)
${NEW_TAB}CHAT(long, 4)
wait 2500
shot chats
expect-node ".chat.waiting + .chat.working .crew[title='code, tests']"
`, { works: works(), long }, { edit: (plugin) => fs.appendFileSync(path.join(plugin, "rows.css"), css) });
  }
});

test("a press on a chat and the command go to it; a finished one that was seen rests, also after a reload", { skip }, (t) => {
  play(t, "visit", `CHAT(rests, 2)
${NEW_TAB}CHAT(ready, 4)
${NEW_TAB}CHAT(broke, 6)
${NEW_TAB}CHAT(asks, 8)
key Meta+1
wait 2500
expect-node ".chat.waiting + .chat.failed + .chat.finished"
click ".chat.finished"
wait 2500
expect "chat 4 is here"
expect-node ".chat.waiting + .chat.failed + .chat.resting + .chat.resting"
palette "Reload plugins"
key Enter
wait 4000
expect-node ".chat.waiting + .chat.failed + .chat.resting + .chat.resting"
plugins run plugin.lithermes.next
wait 1500
expect "chat 8 is here"
plugins run plugin.lithermes.next
wait 1500
expect "chat 6 is here"
`, { rests: rests(), ready: { ...ready(), until: 6 }, broke: { ...broke(), until: 8, behind: 4 }, asks: { ...asks(), behind: 6 } });
});

test("the heading folds the list, and it stays folded after a reload", { skip }, (t) => {
  play(t, "fold", `CHAT(asks, 2)
wait 2500
expect-node ".head[aria-expanded=true] + .chats .chat"
click ".head"
wait 1500
shot folded
expect-node ".head[aria-expanded=false]:last-child .count.waits"
palette "Reload plugins"
key Enter
wait 4000
expect-node ".head[aria-expanded=false]:last-child"
`, { asks: asks() });
});

test("what was left behind is not shown and goes after a day, and the list goes with the last chat", { skip }, (t) => {
  const old = (more) => JSON.stringify({ v: 1, pane: 2, pid: 1, began: Date.now() - 3600_000, session: "old", folder: "old", state: "waiting", since: 1, question: "Old?", helpers: [], at: Date.now(), ...more });
  const left = play(t, "left", `type "sleep 60"
key Enter
${NEW_TAB}CHAT(rests, 4)
wait 2500
expect-node ".chats > .chat.resting:only-child"
key Enter
ready
wait 2500
shot none
wait 60000
`, { rests: rests() }, { before({ panes }) {
    fs.writeFileSync(path.join(panes, "2.json"), old());
    fs.writeFileSync(path.join(panes, "900.json"), old({ at: Date.now() - 25 * 3600_000 }));
    fs.writeFileSync(path.join(panes, "901.json"), old());
    fs.writeFileSync(path.join(panes, "902.json"), JSON.stringify({ v: 9, at: 1 }));
    fs.writeFileSync(path.join(panes, "notes.json"), old({ at: 1 }));
  } });
  assert.deepEqual(left, ["2.json", "901.json", "902.json", "notes.json"], "a fresh file may belong to another window, and other files are not ours");
});

const plainShell = () => ({ SHELL: "/bin/sh" }); // tells Tern nothing about its commands
const stale = ({ panes }) => fs.writeFileSync(path.join(panes, "2.json"), JSON.stringify({
  v: 1, pane: 2, pid: 1, began: Date.now() - 3600_000, session: "old", folder: "old", state: "waiting", since: 1, question: "Old?", helpers: [], at: Date.now(),
}));

test("a chat that rests at its input line stays, though Tern takes that line for a prompt", { skip }, (t) => {
  const scene = `CHAT(input, 2)
wait 2500
expect-node ".chats > .chat.resting[title='notes, rests']:only-child"
key Enter
ready
wait 2500
shot gone
expect-gone ".chat"
`;
  const chats = { input: { ...rests(), input: true } };
  play(t, "input-marks", scene, chats);
  play(t, "input-plain", scene, chats, { env: plainShell });
});

test("a chat that was killed is not shown, though its file and its screen are still there", { skip }, (t) => {
  const left = play(t, "killed", `CHAT(dies, 2)
expect "killed"
${NEW_TAB}CHAT(rests, 4)
wait 2500
expect-node ".chats > .chat[title='notes, rests']:only-child"
`, { dies: { ...rests(), folder: "/work/dead", dies: true }, rests: rests() });
  assert.ok(left.includes("2.json"), "the killed chat could not take its file along");
});

test("an old file does not make a chat of a plain shell's prompt", { skip }, (t) => {
  play(t, "plain-prompt", `${NEW_TAB}CHAT(rests, 4)
wait 2500
expect-node ".chats > .chat[title='notes, rests']:only-child"
`, { rests: rests() }, { env: plainShell, before: stale });
});

test("where Tern's clock for a command falls behind, a running hermes stays, and an old file stays away", { skip }, (t) => {
  // A scene cannot hold that clock back, so the plugin copy takes a minute off it.
  const late = (plugin) => change(plugin, "main.luau", "running.ms <=", "(running.ms - 60000) <=");
  play(t, "late", `CHAT(hermes, 2)
${NEW_TAB}CHAT(other, 4)
wait 2500
expect-node ".chats > .chat[title='notes, rests']:only-child"
`, { hermes: rests(), other: { ...rests(), folder: "/work/other", program: "other" } }, { edit: late });
  play(t, "other-hermes", `type "./hermes doctor"
key Enter
${NEW_TAB}CHAT(rests, 4)
wait 2500
expect-node ".chats > .chat[title='notes, rests']:only-child"
`, { rests: rests() }, {
    before(paths) {
      stale(paths);
      fs.writeFileSync(path.join(paths.root, "hermes"), "#!/bin/sh\nsleep 60\n", { mode: 0o755 });
    },
  });
});

test("a helper whose end was never heard leaves the list after two hours", { skip }, (t) => {
  play(t, "helpers", `CHAT(early, 2)
${NEW_TAB}CHAT(late, 4)
wait 2500
expect-node ".chat.working:first-child > .crew:last-child"
expect-node ".chat.working:last-child > .says:last-child"
`, { early: { ...works(), record: goal(1, { working: true, lanes: lanes(119 * MINUTE) }) }, late: { ...works(), record: goal(1, { working: true, lanes: lanes(121 * MINUTE) }) } });
});

test("a pane that closes takes its file along", { skip }, (t) => {
  const left = play(t, "close", `CHAT(works, 2)
${NEW_TAB}CHAT(asks, 4)
wait 2500
expect-node ".chat.waiting + .chat.working"
plugins run plugin.lithermes.close
wait 2500
expect-node ".chats > .chat.working:only-child"
`, { works: works(), asks: asks() }, { edit: (plugin) => fs.appendFileSync(path.join(plugin, "main.luau"), 'tern.command({ id = "close", title = "Close", run = function(cx) cx.layout:close(4) end })\n') });
  assert.equal(left.includes("4.json"), false);
});

/** Changes a text in a file of the plugin copy. */
function change(plugin, name, from, to) {
  const file = path.join(plugin, name);
  const text = fs.readFileSync(file, "utf8");
  assert.ok(text.includes(from), from);
  fs.writeFileSync(file, text.replaceAll(from, to));
}
/** A list that cannot draw a single chat, tried again after 15 seconds and with a short memory. */
const failing = (forget) => (plugin) => {
  change(plugin, "rows.luau", "AGAIN = 60 * 1000", "AGAIN = 15000");
  change(plugin, "rows.luau", "FORGET = 10 * 60 * 1000", `FORGET = ${forget}`);
  change(plugin, "rows.luau", "\t\t\t\tchat(list, row)\n", "\t\t\t\tchat(list, row)\n\t\t\t\tif #model.rows == 1 then error(\"no drawing\") end\n");
};

test("a drawing that failed is tried again later in a new place", { skip }, (t) => {
  play(t, "retry", `CHAT(works, 2)
wait 2500
${NEW_TAB}CHAT(asks, 4)
wait 18000
expect-node ".chat.waiting + .chat.working"
`, { works: works(), asks: asks() }, { edit: failing(600_000) });
});

test("a failure is forgotten after a quiet time, so the next one is tried again soon too", { skip }, (t) => {
  play(t, "forget", `CHAT(works, 2)
wait 2500
${NEW_TAB}CHAT(asks, 4)
wait 18000
expect-node ".chat.waiting + .chat.working"
wait 60000
key Enter
ready
wait 2500
${NEW_TAB}CHAT(rests, 6)
wait 18000
expect-node ".chat.working + .chat.resting"
`, { works: works(), asks: asks(), rests: rests() }, { edit: failing(40_000) });
});

test("where Tern's store cannot be read, marks and folding work until a reload", { skip }, (t) => {
  play(t, "store", `CHAT(ready, 2)
${NEW_TAB}CHAT(asks, 4)
wait 2500
expect-node ".chat.waiting + .chat.finished"
click ".chat.finished"
wait 2500
expect-node ".chat.waiting + .chat.resting"
click ".head"
wait 1500
expect-node ".head[aria-expanded=false]:last-child"
click ".head"
wait 1500
expect-node ".head[aria-expanded=true] + .chats .chat"
`, { ready: { ...ready(), until: 4 }, asks: { ...asks(), behind: 2 } }, { edit: (plugin) => change(plugin, "main.luau", 'local tern = require("tern")\n', 'local tern = require("tern")\ntern.fs.write(tern.plugin.data .. "/kv.json", "{ half")\n') });
});

test("the list reads where the card writes: HERMES_HOME, the home folder of this system, and each profile in it", { skip }, (t) => {
  const waiting = `CHAT(asks, 2)\nwait 2500\nexpect-node ".chat.waiting"\n`;
  const system = (plugin) => change(plugin, "main.luau", "tern.runtime.os", '"windows"');
  const other = (root) => path.join(root, "elsewhere");
  play(t, "home-posix", waiting, { asks: asks() }, { env: (root) => ({ USERPROFILE: other(root) }) });
  play(t, "home-windows", waiting, { asks: asks() }, { env: (root) => ({ HOME: other(root), USERPROFILE: root }), edit: system });
  play(t, "home-named", waiting, { asks: asks() }, { env: (root) => ({ HOME: other(root), HERMES_HOME: path.join(root, ".hermes") }) });
  play(t, "home-local", waiting, { asks: { ...asks(), profile: "coder" } }, {
    env: (root) => ({ HOME: other(root), USERPROFILE: other(root), LOCALAPPDATA: path.join(root, "local") }), edit: system,
    before: ({ root, home }) => { fs.mkdirSync(path.join(root, "local")); fs.symlinkSync(home, path.join(root, "local", "hermes")); },
  });
  play(t, "home-profile", waiting, { asks: { ...asks(), profile: "coder" } });
});
