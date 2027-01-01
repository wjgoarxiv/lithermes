const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawn, spawnSync } = require("node:child_process");
const { pathToFileURL } = require("node:url");
const { test } = require("node:test");

// The small file per pane of Tern that the card of `hermes --tui` keeps for the list in Tern's sidebar.
const widget = path.resolve(__dirname, "../assets/lithermes-plugin/tui-widgets/lit-card.mjs");
const stand = path.join(__dirname, "fixtures", "tern-chat.mjs");
const load = () => import(pathToFileURL(widget).href);
const KEY = Symbol.for("lithermes.tui-card");
const DAY = 24 * 60 * 60 * 1000;
const IN_TERN = { TERM_PROGRAM: "tern", TERN_PANE: "7" };
const NAMES = ["TMUX", "STY", "ZELLIJ", "HERDR_ENV", "HERDR_PANE_ID", "HERMES_TUI_DASHBOARD", "TERN_PANE", "TERM_PROGRAM"];
const record = (over = {}) => ({
  v: 1, pid: process.pid, at: Date.now() / 1000, since: Date.now() / 1000 - 60, working: true, title: "Fix the export", status: "active",
  passed: 2, total: 3, gate: false, next: "C003", stages: [["plan", "done"], ["runs", "done"], ["review", "active"]], runs: [], route: "lit-loop",
  context: 84.6, ...over,
});

/** A TUI in this process: `start` is a start of the card, and again a reload of it. */
function chat(t, { env = IN_TERN, list = "on", mode = null } = {}) {
  const home = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-tern-panes-")));
  const data = path.join(home, "lithermes");
  const active = path.join(home, "active.json");
  fs.mkdirSync(path.join(data, "tui-card"), { recursive: true });
  const saved = { ...process.env };
  for (const name of NAMES) delete process.env[name];
  Object.assign(process.env, { HERMES_HOME: home, HERMES_TUI_ACTIVE_SESSION_FILE: active, HERMES_CWD: "/work/shop", ...env });
  const set = (name, value) => (value === null ? fs.rmSync(path.join(data, name), { force: true }) : fs.writeFileSync(path.join(data, name), JSON.stringify(value)));
  let shown;
  const sdk = {
    Box: "box", Text: "text", React: {}, h: () => null, defineWidgetApp: (app) => app,
    openWidget: (_, value) => { shown = value; }, updateWidget: (_, next) => { if (shown !== undefined) shown = next(shown); },
  };
  t.after(() => {
    globalThis[KEY]?.close();
    delete globalThis[KEY];
    for (const key of Object.keys(process.env)) if (!(key in saved)) delete process.env[key];
    Object.assign(process.env, saved);
    fs.rmSync(home, { recursive: true, force: true });
  });
  const panes = path.join(data, "tern-panes");
  const file = path.join(panes, "7.json");
  const one = {
    home, panes, file, set,
    read: () => (fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, "utf8")) : null),
    async start(value, session = "s-1") {
      const card = await load();
      fs.writeFileSync(active, JSON.stringify({ session_id: session }));
      const at = path.join(data, "tui-card", card.recordName(session));
      if (value) fs.writeFileSync(at, JSON.stringify(value));
      else if (value === null) fs.rmSync(at, { force: true });
      card.default(sdk);
      return one.read();
    },
  };
  if (list) set("tern-list.json", { list });
  if (mode) set("tui-card.json", { mode });
  return one;
}

test("only the TUI's own process in a pane of Tern knows its pane", async () => {
  const { paneOf } = await load();
  // The second window of Tern counts its panes from 2^33 on, and a later one higher still.
  for (const pane of ["7", "8589934745", "115964116994", "999999999999999"]) assert.equal(paneOf({ ...IN_TERN, TERN_PANE: pane }), pane);
  for (const pane of [undefined, "", "0x1", "-1", "1.5", "../1", "1234567890123456", "@7"]) assert.equal(paneOf({ ...IN_TERN, TERN_PANE: pane }), null, String(pane));
  for (const name of ["TMUX", "STY", "ZELLIJ", "HERDR_ENV", "HERDR_PANE_ID"]) assert.equal(paneOf({ ...IN_TERN, [name]: "1" }), null, `${name}: the pane number is inherited`);
  assert.equal(paneOf({ ...IN_TERN, HERMES_TUI_DASHBOARD: "1" }), null, "the web dashboard starts a TUI with its own old environment");
  for (const program of [undefined, "Hermes", "vscode", "tmux"]) assert.equal(paneOf({ ...IN_TERN, TERM_PROGRAM: program }), null, `another terminal: ${program}`);
});

test("the file follows the chat: open, at work, a question, at rest, another chat", async (t) => {
  const one = chat(t);
  const open = await one.start(null);
  assert.deepEqual([open.v, open.pane, open.pid, open.session, open.folder, open.state, open.since], [1, 7, process.pid, "s-1", "shop", null, null]);
  if (process.platform !== "win32") {
    assert.equal(fs.statSync(one.file).mode & 0o777, 0o600);
    assert.equal(fs.statSync(one.panes).mode & 0o777, 0o700);
  }
  const turn = Math.round(Date.now() / 1000) - 60;
  const lanes = [{ name: "code", state: "running", since: turn }, { name: "tests", state: "ok", since: turn, ended: turn + 3 }];
  const works = await one.start(record({ since: turn, lanes }));
  assert.deepEqual([works.state, works.since, works.route, works.stage, works.done, works.total, works.percent, works.question], ["working", turn * 1000, "lit-loop", "review", 2, 3, 85, ""]);
  assert.deepEqual(works.helpers, [{ name: "code", since: turn * 1000 }]);
  const asked = await one.start(record({ since: turn, working: false, at: turn + 30, wait: "YOUR TURN", question: "Shall I use CSV?" }));
  assert.deepEqual([asked.state, asked.since, asked.question], ["waiting", (turn + 30) * 1000, "Shall I use CSV?"]);
  const later = await one.start(record({ since: turn, working: false, at: turn + 50, question: "Shall I use CSV?", context: 20 }));
  assert.deepEqual([later.since, later.percent], [(turn + 30) * 1000, 20], "a new fact does not start the wait again");
  const rests = await one.start(record({ since: turn + 52, working: false, at: turn + 55, status: "complete" }));
  assert.deepEqual([rests.state, rests.since, rests.question], ["idle", (turn + 55) * 1000, ""]);
  const next = await one.start(null, "s-2");
  assert.deepEqual([next.session, next.state, next.since], ["s-2", null, null]);
  assert.deepEqual(fs.readdirSync(one.panes), ["7.json"], "no half-written file stays");
});

test("an old question never stands while the chat works, and parked steps wait for the user", async (t) => {
  const one = chat(t);
  const works = await one.start(record({ wait: "YOUR TURN", question: "The old one?" }));
  assert.deepEqual([works.state, works.question], ["working", ""]);
  const answered = await one.start(record({ working: false, wait: "YOUR TURN" }));
  assert.deepEqual([answered.state, answered.question], ["idle", ""], "the word on the card alone is no question");
  const parked = await one.start(record({ working: false, wait: "paused · approval needed" }));
  assert.deepEqual([parked.state, parked.question], ["waiting", "paused · approval needed"]);
});

test("what Hermes asks with its own question prompt goes along while the turn works", async (t) => {
  const one = chat(t);
  const asked = await one.start(record({ asks: `Which photo\n\u001b[31mcomes first? ${"x".repeat(200)}`, question: "The old one?" }));
  assert.deepEqual([asked.state, asked.question], ["working", ""], "only the pane's title knows that the prompt is open");
  assert.match(asked.asks, /^Which photo \[31mcomes first\? x+…$/u);
  assert.ok([...asked.asks].length <= 80);
  assert.equal((await one.start(record())).asks, "");
  assert.equal((await one.start(record({ working: false, asks: "A turn that broke off?" }))).asks, "");
});

test("a turn whose Hermes process is gone has failed, a chat at rest for hours still stands", async (t) => {
  const one = chat(t);
  const gone = spawnSync(process.execPath, ["-e", ""]).pid;
  assert.equal((await one.start(record({ pid: gone }))).state, "failed");
  const hours = await one.start(record({ working: false, at: Date.now() / 1000 - 5 * 3600, since: Date.now() / 1000 - 6 * 3600 }));
  assert.equal(hours.state, "idle", "the card itself leaves after half an hour, the list does not");
});

test("no pane, no yes to the list or no card: nothing is written, and an own file goes", async (t) => {
  for (const [why, how] of Object.entries({
    "no pane": { env: {} }, "in tmux": { env: { ...IN_TERN, TMUX: "/tmp/x" } }, "never asked": { list: null }, "a no": { list: "off" }, "card off": { mode: "off" },
  })) {
    await t.test(why, async (inner) => {
      const one = chat(inner, how);
      await one.start(record());
      assert.equal(fs.existsSync(one.panes), false);
    });
  }
  await t.test("a no later", async (inner) => {
    const one = chat(inner);
    assert.ok(await one.start(record()));
    one.set("tern-list.json", { list: "off" });
    assert.equal(await one.start(), null);
    one.set("tern-list.json", { list: "on" });
    assert.ok(await one.start());
    one.set("tui-card.json", { mode: "off" });
    assert.equal(await one.start(), null);
  });
});

test("an unchanged chat is not written again until its file looks old", async (t) => {
  const one = chat(t);
  const first = await one.start(record({ working: false }));
  const inode = fs.statSync(one.file).ino;
  await one.start();
  assert.equal(fs.statSync(one.file).ino, inode, "same facts, same file");
  fs.writeFileSync(one.file, JSON.stringify({ ...first, at: Date.now() - DAY / 2 }));
  assert.ok((await one.start()).at > Date.now() - 60_000);
});

test("of two chats in one pane the newer one counts, and the end of the older one leaves its file", async (t) => {
  const one = chat(t);
  await one.start(record());
  const newer = { ...one.read(), pid: process.ppid, began: Date.now() + 5000, session: "newer" };
  fs.writeFileSync(one.file, JSON.stringify(newer));
  assert.equal((await one.start(record({ working: false }))).session, "newer");
  one.set("tern-list.json", { list: "off" });
  assert.equal((await one.start()).session, "newer", "only an own file is taken away");
  one.set("tern-list.json", { list: "on" });
  fs.writeFileSync(one.file, JSON.stringify({ ...newer, pid: spawnSync(process.execPath, ["-e", ""]).pid }));
  assert.equal((await one.start()).session, "s-1", "a newer one that is gone holds nothing");
});

test("the end of the TUI takes the file away", async (t) => {
  const one = chat(t);
  const child = spawn(process.execPath, [stand, one.home, "7", JSON.stringify({ record: record() })], { stdio: ["pipe", "pipe", "inherit"] });
  await new Promise((done) => child.stdout.on("data", (text) => String(text).includes("is here") && done()));
  assert.equal(one.read().pid, child.pid);
  child.stdin.end();
  await new Promise((done) => child.on("exit", done));
  assert.deepEqual(fs.readdirSync(one.panes), []);
});

test("a start takes away what is a day old, by its own names only, and follows no link", async (t) => {
  const one = chat(t);
  fs.mkdirSync(one.panes);
  const old = (Date.now() - DAY - 60_000) / 1000;
  const put = (name, time) => { fs.writeFileSync(path.join(one.panes, name), "{"); fs.utimesSync(path.join(one.panes, name), time, time); };
  for (const name of ["8.json", "9.json.4711.tmp", "notes.json", "8.json.bak", "8.txt"]) put(name, old);
  put("10.json", Date.now() / 1000);
  const mine = path.join(one.home, "mine.json");
  fs.writeFileSync(mine, "mine");
  fs.symlinkSync(mine, path.join(one.panes, "11.json"));
  fs.lutimesSync(path.join(one.panes, "11.json"), old, old);
  await one.start(null);
  assert.deepEqual(fs.readdirSync(one.panes).sort(), ["10.json", "11.json", "7.json", "8.json.bak", "8.txt", "notes.json"]);
  assert.equal(fs.readFileSync(mine, "utf8"), "mine");
});

test("a folder that is a link is neither swept nor written, and a failed write costs the card nothing", async (t) => {
  const one = chat(t);
  const other = path.join(one.home, "other");
  fs.mkdirSync(other);
  fs.writeFileSync(path.join(other, "8.json"), "{");
  fs.utimesSync(path.join(other, "8.json"), 1, 1);
  fs.symlinkSync(other, one.panes);
  assert.equal(await one.start(record()), null);
  assert.deepEqual(fs.readdirSync(other), ["8.json"]);
});

test("the words are one short line, and the file stays small", async (t) => {
  const one = chat(t, { env: { ...IN_TERN, HERMES_CWD: `/work/${"긴 이름".repeat(40)}` } });
  const lanes = Array.from({ length: 30 }, (_, i) => ({ name: `${i} ${"도우미".repeat(40)}`, state: "running", since: 5 }));
  await one.start(record({ lanes }));
  assert.equal(one.read().helpers.length, 8);
  assert.ok(fs.statSync(one.file).size < 4096, `${fs.statSync(one.file).size} bytes`);
  const { question } = await one.start(record({ working: false, question: `One\n\u001b[31mtwo ${"x".repeat(200)}?` }));
  assert.match(question, /^One \[31mtwo x+…$/u);
  assert.ok([...question].length <= 80);
});
