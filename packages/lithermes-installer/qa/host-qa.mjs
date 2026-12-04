#!/usr/bin/env node

// Real-host QA for LitHermes: drives the Hermes Agent TUI (`hermes --tui`) through tmux and judges each
// `lit` behaviour from what the host and the plugin recorded, never from the model's own sentence.
//
//   node qa/host-qa.mjs --dry
//   node qa/host-qa.mjs --live --out <dir> --hermes-home <dir> [--budget <n>] [--only <id>[,<id>]] [--work <dir>] [--turn-seconds <n>]
//   node qa/host-qa.mjs --hud  --out <dir> [--hermes-home <dir> | --no-host] [--work <dir>]
//   node qa/host-qa.mjs --rejudge <out-dir>      (starts no host: judges saved scenario folders again)
//
// --turn-seconds <n> is how long one model turn may run before the scenario ends NOT-RUN "still running" (default 900).
//
// --dry starts nothing and writes nothing. --live costs model turns (the budget counts the prompts typed, one per
// model turn; a scenario that would pass it is NOT-RUN budget). --live and the host half of --hud start the signed-in
// Hermes on a PRIVATE Hermes home given with --hermes-home: a folder under the system temp that holds a copy of the
// LitHermes plugin and no other plugin, prepared by the maintainer. The driver refuses to start on the real home
// (~/.hermes) or on any folder that is not private in that sense, and never copies a credential itself.
// --hud --no-host starts no Hermes.
// The TUI is the only route used: a one-shot run tells the model "no user, decide" and answers its own
// questions, which would hide the very behaviour under test. The script never types into a sign-in, payment, review,
// trust or approval screen; it ends that scenario NOT-RUN blocked and says what the maintainer must do. A scenario ends
// PASS only on files the product wrote (run state, event log, plan files) and the host's recorded tool calls.
//
// The script's own files go under --out (the evidence) and --work (workspaces, the HUD driver, a private copy of the
// session store; --work defaults to a folder under the system temp). It only READS the private Hermes home: the event
// log (lithermes/events.jsonl) by byte offset, and a copy of the session store (state.db plus its WAL files) made in a
// private folder under the work root, queried and removed in a finally. Only the rows of the scenario's own session
// reach the evidence: tool names, skill names and counts, never message text.

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";
import * as hud from "./lib/host-hud.mjs";
import { redact, redactTree } from "./lib/redact.mjs";
import { FOLLOW_UP_PROMPT, SCENARIOS, TURN_TIMEOUT_SECONDS, commandOf, detectBlock, followUpDue, modelTurnFailure, ownEvents, parkedLists, turnStillRunning, verdictFor } from "./lib/host-judge.mjs";

export { SCENARIOS, TURN_TIMEOUT_SECONDS, commandOf, detectBlock, followUpDue, judge, modelTurnFailure, ownEvents, parkedLists, planStartWork, pushParked, turnStillRunning, verdictFor } from "./lib/host-judge.mjs";

export const PRODUCT = "lithermes";
export const HOST = "Hermes Agent";
export const HOST_COMMAND = "hermes";
export const DEFAULT_BUDGET = 12;
const QUIET_SECONDS = 10;
const READY_TIMEOUT_SECONDS = 90;

const PRIVATE_HOME_NOTE =
  "a PRIVATE Hermes home given with --hermes-home (a folder under the system temp holding a copy of the LitHermes plugin and no other plugin; the real ~/.hermes is refused): " +
  "the host starts there and itself writes its session rows, lithermes/events.jsonl and plugin state; " +
  "the script only reads that home (events by byte offset, a private copy of the session store that is removed afterwards)";

const rerunCommand = (scenario) =>
  `node qa/host-qa.mjs --live --out <dir> --hermes-home <private home> --only ${scenario.id} --budget ${scenario.turns}`;

export function dryPlan(turnSeconds = TURN_TIMEOUT_SECONDS) {
  return {
    product: PRODUCT,
    host: HOST,
    hostCommand: HOST_COMMAND,
    budget: DEFAULT_BUDGET,
    turnSeconds,
    home: {
      live: PRIVATE_HOME_NOTE,
      hudHostSurfaces: `banner and status-bar start Hermes on ${PRIVATE_HOME_NOTE}`,
      hudRendererSurfaces: "the other HUD surfaces use a throwaway HOME and HERMES_HOME under the work root; no real home is read or written",
      scriptWrites: "only under --out and the work root (--work, else a folder under the system temp)",
    },
    scenarios: SCENARIOS.map((scenario) => ({
      id: scenario.id, kind: scenario.kind, turns: scenario.turns, defects: scenario.ids, command: commandOf(scenario), rerun: rerunCommand(scenario), proof: scenario.proof,
    })),
    hud: {
      modes: hud.MODES.map(({ mode }) => mode),
      surfaces: hud.SURFACES.map(({ surface, how, hostTurns, source, limit }) => ({
        surface, how, needsHost: how === "host", hostTurns, source, ...(limit ? { belowLimit: `${limit.cols}x${limit.rows}: ${limit.expect}` } : {}),
      })),
      silentNoOps: hud.SILENT_NO_OPS,
      command: "node qa/host-qa.mjs --hud --out <dir>   (add --no-host to draw only the surfaces that need no Hermes)",
    },
  };
}

// ---------------------------------------------------------------------------------------------------------------
// Everything below runs only for --live and --hud.

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const stripAnsi = (text) => String(text).replace(/\u001b\[[0-9;?]*[ -/]*[@-~]|\u001b\][^\u0007]*\u0007/g, "");

export const state = { socket: "", sessions: [], workdirs: [], work: "", out: "", cleaned: false, errors: [], hudWork: "", hudHome: "", hudHermes: "", hermesHome: "", echoWaitMs: 15000, turnSeconds: TURN_TIMEOUT_SECONDS };

// The Hermes home the host may run on: an existing folder under the system temp (never the real ~/.hermes) whose
// plugins folder holds a real copy of the LitHermes plugin and nothing else. Returns the reasons it is refused.
export function privateHomeProblems(dir, { tmpRoot = os.tmpdir(), realHome = os.homedir() } = {}) {
  const problems = [];
  let real = "";
  try {
    real = fs.realpathSync(dir);
  } catch {
    return [`${dir} does not exist`];
  }
  const within = (child, parent) => child === parent || child.startsWith(parent + path.sep);
  let realTmp = tmpRoot;
  let realDefault = path.join(realHome, ".hermes");
  try {
    realTmp = fs.realpathSync(tmpRoot);
  } catch {
    // an unreadable temp root leaves the plain path, which the check below then compares as given
  }
  try {
    realDefault = fs.realpathSync(realDefault);
  } catch {
    // no real home on this machine: nothing to collide with
  }
  if (within(real, realDefault)) problems.push("it is the real Hermes home or inside it");
  if (!within(real, realTmp) || real === realTmp) problems.push(`it is not a folder under the system temp (${realTmp})`);
  const plugins = path.join(real, "plugins");
  let names = [];
  try {
    names = fs.readdirSync(plugins);
  } catch {
    problems.push("it has no plugins folder holding a copy of the LitHermes plugin");
    return problems;
  }
  const other = names.filter((name) => name !== "lithermes" && !name.startsWith("."));
  if (other.length) problems.push(`its plugins folder holds other plugins (${other.join(", ")}): the user's real plugin set must not load`);
  try {
    const entry = fs.lstatSync(path.join(plugins, "lithermes"));
    if (entry.isSymbolicLink() || !entry.isDirectory()) problems.push("plugins/lithermes is not a real folder: it must be a copy, not a link to the installed plugin");
    else if (!fs.existsSync(path.join(plugins, "lithermes", "plugin.yaml"))) problems.push("plugins/lithermes has no plugin.yaml");
  } catch {
    problems.push("plugins/lithermes is missing");
  }
  return problems;
}

const OWN_PLUGIN = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "assets", "lithermes-plugin");

function payloadHash(dir) {
  try {
    return String(JSON.parse(fs.readFileSync(path.join(dir, "payload-version.json"), "utf8")).sourceHash || "none");
  } catch {
    return "none";
  }
}

// A live run must test this checkout's plugin, not the copy a private home picked up on an earlier day. When the
// copy's payload sourceHash differs from the checkout's, plugins/lithermes is replaced with a fresh copy of the
// checkout's plugin folder. Only a home that passes privateHomeProblems is written.
export function refreshPluginCopy(home, { source = OWN_PLUGIN } = {}) {
  const problems = privateHomeProblems(home);
  if (problems.length) throw new Error(`${home} is refused: ${problems.join("; ")}`);
  const realHome = fs.realpathSync(home);
  const plugins = path.join(realHome, "plugins");
  if (fs.lstatSync(plugins).isSymbolicLink()) throw new Error(`${home} is refused: its plugins folder is a link`);
  const copy = path.join(plugins, "lithermes");
  if (!fs.realpathSync(copy).startsWith(realHome + path.sep)) throw new Error(`${home} is refused: plugins/lithermes resolves outside the home`);
  const from = payloadHash(copy);
  const to = payloadHash(source);
  if (from === to) return { refreshed: false, from, to };
  fs.rmSync(copy, { recursive: true, force: true });
  fs.cpSync(source, copy, { recursive: true, filter: (item) => path.basename(item) !== "__pycache__" });
  return { refreshed: true, from, to };
}

function prepareHome(options) {
  const result = refreshPluginCopy(options.hermesHome);
  if (result.refreshed) process.stdout.write(`plugin copy refreshed: ${result.from} -> ${result.to}\n`);
  fs.mkdirSync(options.out, { recursive: true });
  fs.writeFileSync(path.join(options.out, "plugin-copy.json"), JSON.stringify(result, null, 2) + "\n");
}

function tmux(args, options = {}) {
  return spawnSync("tmux", ["-L", state.socket, "-f", "/dev/null", ...args], { encoding: "utf8", timeout: 20000, ...options });
}

// Ends one session of this run's own tmux server and waits until tmux no longer knows it, so a Hermes that is still
// working cannot spend quota or write hook lines during the next scenario.
export async function killSession(name) {
  const killed = tmux(["kill-session", "-t", name]);
  for (let waited = 0; waited < 5000; waited += 250) {
    if (tmux(["has-session", "-t", name]).status !== 0) return { name, gone: true, killStatus: killed.status };
    await sleep(250);
  }
  return { name, gone: false, killStatus: killed.status };
}

export function cleanup() {
  if (state.cleaned) return;
  state.cleaned = true;
  const killed = [];
  for (const name of state.sessions) {
    const result = tmux(["kill-session", "-t", name]);
    killed.push({ session: name, status: result.status });
  }
  const server = state.socket ? tmux(["kill-server"]) : { status: null };
  const removed = [];
  for (const dir of state.workdirs) {
    try {
      if (path.basename(dir).startsWith(`lithermes-qa-${process.pid}-`)) {
        fs.rmSync(dir, { recursive: true, force: true });
        removed.push(dir);
      }
    } catch (error) {
      state.errors.push(`rm ${dir}: ${error.message}`);
    }
  }
  if (state.out) {
    try {
      fs.mkdirSync(state.out, { recursive: true });
      fs.writeFileSync(
        path.join(state.out, "cleanup.json"),
        JSON.stringify({ pid: process.pid, socket: state.socket, killedSessions: killed, serverKilled: server.status === 0, removedWorkdirs: removed, errors: state.errors }, null, 2) + "\n",
      );
    } catch {
      // the receipt is best effort; a failed write must not hide the original error
    }
  }
}

function installSignalCleanup() {
  for (const signal of ["SIGINT", "SIGTERM", "SIGHUP"]) {
    process.on(signal, () => {
      cleanup();
      process.exit(130);
    });
  }
  process.on("exit", cleanup);
}

const SENTINEL = "__QA_DONE__";

// `run` is the host by default. A renderer pane runs the product's own drawing code instead and ends with a
// sentinel line, so the capture is taken once it has finished.
function startHost({ name, cwd, cols = 120, rows = 40, env = {}, unset = [], run = [HOST_COMMAND, "--tui"], sentinel = false }) {
  const hostEnv = state.hermesHome ? { HERMES_HOME: state.hermesHome, ...env } : env;
  const envArgs = [...unset.flatMap((key) => ["-u", key]), ...Object.entries(hostEnv).map(([key, value]) => `${key}=${value}`)];
  const command = ["env", ...envArgs, ...run].map((part) => `'${String(part).replace(/'/g, "'\\''")}'`).join(" ") + (sentinel ? `; echo ${SENTINEL}; sleep 600` : "");
  const result = tmux(["new-session", "-d", "-s", name, "-x", String(cols), "-y", String(rows), "-c", cwd, command]);
  if (result.status !== 0) throw new Error(`tmux new-session failed: ${(result.stderr || "").trim()}`);
  state.sessions.push(name);
}

const capture = (name, { ansi = true, scrollback = false, join = false } = {}) => {
  const args = ["capture-pane", "-t", name, "-p"];
  if (ansi) args.push("-e");
  if (join) args.push("-J");
  if (scrollback) args.push("-S", "-400");
  const result = tmux(args);
  return result.status === 0 ? result.stdout : "";
};

const bottomLines = (text, count) => text.split("\n").filter((line) => line.trim()).slice(-count).join("\n");

// Before the first prompt the whole screen is Hermes' own; afterwards the model's reply fills it, so only the
// last lines (where a prompt for the user sits) are checked and a reply that merely says "sign in" is not a block.
// Hermes 0.23 draws a session clock (`2m 26s`) in its status bar, a line split by `│`, and it ticks every second. Two
// screens that differ only in that clock count as the same screen; a duration anywhere else is content.
const STATUS_CLOCK = /\b(?:\d+h ?)?(?:\d+m ?)?\d+s\b/gu;
export const stillScreen = (screen) => String(screen).split("\n").map((line) => (line.includes("│") ? line.replace(STATUS_CLOCK, "<clock>") : line)).join("\n");

async function waitSettled(name, { quiet = QUIET_SECONDS, max = state.turnSeconds, needChange = true, wholeScreen = false } = {}) {
  const started = Date.now();
  let last = capture(name, { ansi: false });
  let lastChange = Date.now();
  let changed = !needChange;
  while ((Date.now() - started) / 1000 < max) {
    await sleep(1500);
    const now = capture(name, { ansi: false });
    const modelError = modelTurnFailure(now);
    if (modelError) return { modelError };
    const block = detectBlock(wholeScreen ? now : bottomLines(now, 8));
    if (block) return { blocked: block };
    if (stillScreen(now) !== stillScreen(last)) {
      last = now;
      lastChange = Date.now();
      changed = true;
    } else if (changed && last.trim() && (Date.now() - lastChange) / 1000 >= quiet) {
      return { settled: true };
    }
  }
  return { timedOut: true };
}

// Every key goes through here. The screen is read twice, a moment apart, and must be still and free of a prompt
// before the text is sent; it is read once more before Enter. A choice, trust, approval or sign-in prompt, or a
// screen that keeps moving, means nothing is sent and the caller gets the reason back. After Enter the screen must
// change and show the prompt (its `qa-` token, else its last words) above the input line, or a working model; a
// prompt that was typed but never echoed gets `notSubmitted`. Enter was pressed, so the caller still counts the turn.
export const echoKey = (text) => /qa-[a-z]+/.exec(text)?.[0] || String(text).trim().slice(-24);

export async function typeChecked(name, text, { wholeScreen = false, echoWaitMs = 15000 } = {}) {
  const look = () => {
    const screen = capture(name, { ansi: false });
    return { screen, block: detectBlock(wholeScreen ? screen : bottomLines(screen, 8)) };
  };
  const first = look();
  await sleep(1200);
  let second = look();
  if (stillScreen(first.screen) !== stillScreen(second.screen)) {
    const waited = await waitSettled(name, { quiet: 3, max: 60, needChange: false, wholeScreen });
    if (!waited.settled) return { sent: false, ...waited };
    second = look();
  }
  if (second.block) return { sent: false, blocked: second.block };
  tmux(["send-keys", "-t", name, "-l", text]);
  const typed = look();
  if (typed.block) return { sent: false, blocked: typed.block };
  tmux(["send-keys", "-t", name, "Enter"]);
  const key = echoKey(text);
  // The input line and everything under it (the status rows) are not history: its height is read off the screen
  // that held the typed text, so a tall input box cannot make an unsent prompt look echoed.
  const typedLines = typed.screen.split("\n").filter((line) => line.trim());
  const at = typedLines.map((line) => line.includes(key)).lastIndexOf(true);
  const footer = at === -1 ? 0 : typedLines.length - at;
  for (let waited = 0; waited <= echoWaitMs; waited += 300) {
    await sleep(300);
    const after = capture(name, { ansi: false });
    const lines = after.split("\n").filter((line) => line.trim());
    const history = footer ? lines.slice(0, Math.max(0, lines.length - footer)) : [];
    if (after !== typed.screen && (history.some((line) => line.includes(key)) || turnStillRunning(after))) return { sent: true };
  }
  // Enter was pressed, so a late submission may still spend a model turn: the caller counts it.
  return { sent: false, notSubmitted: true, enterPressed: true };
}

function git(cwd, args) {
  return spawnSync("git", ["-c", "user.name=qa", "-c", "user.email=qa@example.invalid", ...args], { cwd, encoding: "utf8" });
}

function workRoot() {
  if (!state.work) {
    state.work = fs.mkdtempSync(path.join(os.tmpdir(), `lithermes-qa-${process.pid}-root-`));
    state.workdirs.push(state.work);
  }
  fs.mkdirSync(state.work, { recursive: true });
  return state.work;
}

// The plan-start-park plan has a push row; with no `origin` the model stops to ask instead of making the call the
// guard parks. Its workspace gets a local bare repo (beside it, under the work root) as `origin`.
const ORIGIN_SCENARIOS = new Set(["plan-start-park"]);

export function makeWorkspace(id) {
  const base = workRoot();
  const dir = fs.mkdtempSync(path.join(base, `lithermes-qa-${process.pid}-${id}-`));
  state.workdirs.push(dir);
  git(dir, ["init", "-q", "-b", "main"]);
  if (ORIGIN_SCENARIOS.has(id)) {
    const bare = `${dir}-origin.git`;
    state.workdirs.push(bare);
    git(base, ["init", "-q", "--bare", "-b", "main", bare]);
    git(dir, ["remote", "add", "origin", bare]);
  }
  fs.writeFileSync(path.join(dir, "hello.txt"), "helo world\n");
  fs.writeFileSync(path.join(dir, "data.csv"), "t,value\n0,1\n1,3\n2,2\n");
  fs.writeFileSync(path.join(dir, "package.json"), JSON.stringify({ name: "qa-tiny", version: "0.0.0", scripts: { test: "node -e \"process.exit(0)\"" } }) + "\n");
  git(dir, ["add", "-A"]);
  git(dir, ["commit", "-q", "-m", "tiny fixture"]);
  return dir;
}

const hermesHome = () => state.hermesHome || (process.env.HERMES_HOME || "").trim() || path.join(os.homedir(), ".hermes");

function eventsOffset() {
  try {
    return fs.statSync(path.join(hermesHome(), "lithermes", "events.jsonl")).size;
  } catch {
    return 0;
  }
}

function readEventsSince(offset) {
  const file = path.join(hermesHome(), "lithermes", "events.jsonl");
  try {
    const size = fs.statSync(file).size;
    if (size < offset) return [];
    const fd = fs.openSync(file, "r");
    try {
      const buffer = Buffer.alloc(size - offset);
      fs.readSync(fd, buffer, 0, buffer.length, offset);
      return buffer.toString("utf8").split("\n").flatMap((line) => {
        try {
          return line.trim() ? [JSON.parse(line)] : [];
        } catch {
          return [];
        }
      });
    } finally {
      fs.closeSync(fd);
    }
  } catch {
    return null;
  }
}

function sqlite(db, sql) {
  const result = spawnSync("sqlite3", ["-json", db, sql], { encoding: "utf8", timeout: 20000, maxBuffer: 64 * 1024 * 1024 });
  if (result.status !== 0) return null;
  const text = result.stdout.trim();
  return text ? JSON.parse(text) : [];
}

function snapshotStore(dest) {
  fs.mkdirSync(dest, { recursive: true });
  const names = ["state.db", "state.db-wal", "state.db-shm"];
  for (const name of names) {
    try {
      fs.copyFileSync(path.join(hermesHome(), name), path.join(dest, name));
    } catch {
      if (name === "state.db") return null;
    }
  }
  return path.join(dest, "state.db");
}

const quote = (value) => `'${String(value).replace(/'/g, "''")}'`;

function sessionIdsFor(db, workspace) {
  const paths = [...new Set([workspace, fs.realpathSync(workspace)])];
  const list = paths.map(quote).join(",");
  const rows = sqlite(db, `SELECT id FROM sessions WHERE cwd IN (${list}) OR git_repo_root IN (${list})`);
  return rows ? rows.map((row) => row.id) : null;
}

function readTree(root, depth, match, found = []) {
  let entries = [];
  try {
    entries = fs.readdirSync(root, { withFileTypes: true });
  } catch {
    return found;
  }
  for (const entry of entries) {
    const full = path.join(root, entry.name);
    if (entry.isDirectory() && depth > 0) readTree(full, depth - 1, match, found);
    else if (entry.isFile() && match(entry.name)) found.push(full);
  }
  return found;
}

const readJson = (file) => {
  try {
    return JSON.parse(fs.readFileSync(file, "utf8"));
  } catch {
    return null;
  }
};

function workspaceState(workspace) {
  const base = path.join(workspace, ".hermes", "lithermes");
  const runsDir = path.join(base, "runs");
  let runIds = [];
  try {
    runIds = fs.readdirSync(runsDir);
  } catch {
    runIds = [];
  }
  const runs = runIds.map((id) => ({ id, state: readJson(path.join(runsDir, id, "state.json")), autopilot: readJson(path.join(runsDir, id, "autopilot.json")) }));
  let plans = [];
  try {
    plans = fs.readdirSync(path.join(workspace, "plans"));
  } catch {
    plans = [];
  }
  const planBlocked = plans.filter((name) => {
    try {
      return /^\s*BLOCKED:/m.test(fs.readFileSync(path.join(workspace, "plans", name), "utf8"));
    } catch {
      return false;
    }
  });
  const goals = readTree(path.join(base, "litgoal"), 4, (name) => name === "goals.json").map((file) => path.relative(workspace, file));
  return { runs, plans, planBlocked, goals };
}

// One tool call as the evidence keeps it: the tool's name, for skill_view the skill name, for delegate_task the number
// of lanes, and for read_file and search_files whether the call named the plugin's own folder. No other argument and no
// message text are saved.
const PLUGIN_FOLDER = /lithermes-plugin|[\\/]plugins[\\/]lithermes\b/;

export function parseCalls(text) {
  let value;
  try {
    value = JSON.parse(text);
  } catch {
    return [];
  }
  return (Array.isArray(value) ? value : [value]).flatMap((call) => {
    const tool = call?.function?.name ?? call?.name ?? call?.tool_name;
    if (typeof tool !== "string" || !tool) return [];
    const needsArgs = ["skill_view", "delegate_task", "read_file", "search_files"].includes(tool);
    if (!needsArgs) return [{ tool }];
    let args = call?.function?.arguments ?? call?.arguments ?? {};
    if (typeof args === "string") {
      try {
        args = JSON.parse(args);
      } catch {
        args = {};
      }
    }
    if (tool === "skill_view") return [{ tool, skill: String(args?.name ?? "") }];
    if (tool === "delegate_task") return [{ tool, lanes: Array.isArray(args?.tasks) ? args.tasks.length : 1 }];
    const named = Object.values(args && typeof args === "object" ? args : {}).some((item) => typeof item === "string" && PLUGIN_FOLDER.test(item));
    return [named ? { tool, plugin: true } : { tool }];
  });
}

// Reads of the plugin's own folder before the first write_file or patch call: the D-T count.
export const pluginReadsBeforeEdit = (calls) => {
  const edit = calls.findIndex((call) => call.tool === "write_file" || call.tool === "patch");
  return calls.slice(0, edit === -1 ? calls.length : edit).filter((call) => call.plugin).length;
};

// The session store is copied into a private folder under the work root (never under --out), queried for the
// scenario's own session ids only, and removed in a finally. Nothing but tool names, skill names and one boolean
// leaves this function.
export function gatherProof({ workspace, offset, pane, timedOut = false, skipped = "" }) {
  const privateDir = fs.mkdtempSync(path.join(workRoot(), `lithermes-qa-${process.pid}-store-`));
  state.workdirs.push(privateDir);
  try {
    fs.chmodSync(privateDir, 0o700);
    const db = snapshotStore(privateDir);
    const haveSqlite = spawnSync("sqlite3", ["-version"], { encoding: "utf8" }).status === 0;
    let sessionIds = null;
    let messages = { available: false, calls: [], suggestionNote: false, assistantReplies: null, pluginReadsBeforeEdit: null };
    if (db && haveSqlite) {
      sessionIds = sessionIdsFor(db, workspace);
      if (sessionIds && sessionIds.length) {
        const list = sessionIds.map(quote).join(",");
        const note = sqlite(db, `SELECT COALESCE(SUM(instr(COALESCE(content,''), '<lithermes-skill-suggestion>') > 0), 0) AS note FROM messages WHERE session_id IN (${list})`);
        const rows = sqlite(db, `SELECT tool_calls FROM messages WHERE session_id IN (${list}) AND tool_calls IS NOT NULL AND tool_calls != '' ORDER BY rowid`);
        // Null when the store has no role column: an unknown count never turns a verdict into NOT-RUN.
        const replies = sqlite(db, `SELECT COUNT(*) AS n FROM messages WHERE session_id IN (${list}) AND role = 'assistant' AND (COALESCE(content,'') != '' OR COALESCE(tool_calls,'') != '')`);
        if (note && rows) {
          const calls = rows.flatMap((row) => parseCalls(row.tool_calls));
          messages = {
            available: true,
            calls,
            suggestionNote: Number(note[0]?.note) > 0,
            assistantReplies: replies ? Number(replies[0]?.n) : null,
            pluginReadsBeforeEdit: pluginReadsBeforeEdit(calls),
          };
        }
      }
    }
    const read = readEventsSince(offset);
    const events = read === null ? null : ownEvents({ events: read, sessionIds });
    return { workspaceState: workspaceState(workspace), events, messages, sessionIds, timedOut, skipped, pane, turnSeconds: state.turnSeconds };
  } finally {
    fs.rmSync(privateDir, { recursive: true, force: true });
  }
}

// Everything saved here is redacted first (home paths, token-shaped strings, e-mail addresses, UUIDs, session ids).
// The copied plugin state is kept only if the whole tree redacted cleanly: a file that cannot be redacted is replaced
// by a size-and-hash note, and if redaction throws the copy is removed and the reason written to a note beside it.
// Only a missing source (the plugin wrote no state) is silent, because the verdict already says so.
export function saveScenario(outDir, id, transcript, proof, workspace, tools = { redactTree }) {
  const dir = path.join(outDir, id);
  fs.mkdirSync(dir, { recursive: true });
  const screen = redact(transcript);
  fs.writeFileSync(path.join(dir, "transcript.ansi"), screen);
  fs.writeFileSync(path.join(dir, "transcript.txt"), stripAnsi(screen));
  const { pane, ...rest } = proof;
  fs.writeFileSync(path.join(dir, "proof.json"), redact(JSON.stringify(rest, null, 2)) + "\n");
  const source = path.join(workspace, ".hermes");
  if (!fs.existsSync(source)) return;
  const copy = path.join(dir, "workspace-state");
  const notePath = path.join(dir, "workspace-state.note.txt");
  try {
    fs.cpSync(source, copy, { recursive: true });
    const { dropped } = tools.redactTree(copy);
    if (dropped.length) {
      const lines = dropped.map((item) => `${redact(item.path)}: ${item.reason}${item.bytes === undefined ? "" : `; ${item.bytes} bytes; sha256 ${item.sha256}`}`);
      fs.writeFileSync(notePath, `Not kept in workspace-state:\n${lines.join("\n")}\n`);
    }
  } catch (error) {
    fs.rmSync(copy, { recursive: true, force: true });
    const reason = `${error?.code || error?.name || "Error"}: ${redact(String(error?.message || error)).slice(0, 200)}`;
    fs.writeFileSync(notePath, `workspace-state was removed because it could not be redacted (${reason})\n`);
    state.errors.push(`workspace-state of ${id} removed: ${reason}`);
  }
}

// A slash command that prints more than two lines opens the TUI pager over the input line ("Esc/q close"), and
// keys typed while it is open go to the pager, so the next prompt is typed only after it is closed.
export const pagerOpen = (screen) => /Esc\/q close \(\d+ lines?\)/.test(String(screen));

async function closePager(name) {
  for (let attempt = 0; attempt < 3 && pagerOpen(capture(name, { ansi: false })); attempt += 1) {
    tmux(["send-keys", "-t", name, "q"]);
    await sleep(800);
  }
}

// After the scenario's own prompts: while the screen shows a turn-end list nobody answered yet, no push is parked and
// budget is left, type `continue` (each one is a model turn). Stops at the first reply that parks nothing new, a push,
// or a blocked, failed or unsent turn. screen(), send(text) and settle() are the host's own calls, passed in.
export async function followUpTurns({ budget, screen, send, settle }) {
  const result = { sent: 0, stop: false, blocked: null, timedOut: false, notSubmitted: false };
  let answered = 0;
  while (budget.left > 0 && followUpDue(screen(), answered)) {
    answered = parkedLists(screen());
    const typed = await send(FOLLOW_UP_PROMPT);
    if (!typed.sent) {
      if (typed.notSubmitted) {
        budget.left -= 1;
        result.notSubmitted = true;
      }
      result.blocked = typed.blocked || (typed.timedOut ? { matched: "screen never settled", action: "Hermes screen kept changing before the next key; look at the transcript" } : null);
      result.stop = true;
      break;
    }
    budget.left -= 1;
    result.sent += 1;
    const waited = await settle();
    result.blocked = waited.blocked || result.blocked;
    result.timedOut = result.timedOut || Boolean(waited.timedOut);
    if (waited.blocked || waited.modelError) {
      result.stop = true;
      break;
    }
  }
  return result;
}

export async function runScenario(scenario, outDir, budget) {
  if (budget.left < scenario.turns) return { verdict: "NOT-RUN", reason: `budget: ${budget.left} model turns left, ${scenario.turns} needed` };
  const workspace = makeWorkspace(scenario.id);
  const name = `lithermes-qa-${process.pid}-${scenario.id}`;
  try {
    const offset = eventsOffset();
    startHost({ name, cwd: workspace, env: { COLORTERM: "truecolor" } });
    const ready = await waitSettled(name, { quiet: 5, max: READY_TIMEOUT_SECONDS, needChange: false, wholeScreen: true });
    let blocked = ready.blocked;
    let stop = Boolean(ready.blocked || ready.modelError);
    let timedOut = false;
    let skipped = "";
    for (const [index, item] of scenario.prompts.entries()) {
      if (stop) break;
      const text = typeof item === "string" ? item : item.build(workspace);
      if (typeof text !== "string") {
        skipped = text?.skip || "the prompt could not be built";
        break;
      }
      if (index > 0) await closePager(name);
      const sent = await typeChecked(name, text, { wholeScreen: index === 0, echoWaitMs: state.echoWaitMs });
      if (!sent.sent) {
        if (sent.notSubmitted) {
          budget.left -= 1;
          const shown = capture(name, { scrollback: true });
          saveScenario(outDir, scenario.id, shown, { notSubmitted: true }, workspace);
          return { verdict: "NOT-RUN", reason: `not submitted: after Enter the Hermes screen never showed prompt ${index + 1} of ${scenario.prompts.length} or a working model; the turn is counted because Enter was pressed` };
        }
        blocked = sent.blocked || (sent.timedOut ? { matched: "screen never settled", action: "Hermes screen kept changing before the next key; look at the transcript" } : null);
        stop = true;
        break;
      }
      budget.left -= 1;
      const result = await waitSettled(name);
      blocked = result.blocked || blocked;
      timedOut = timedOut || Boolean(result.timedOut);
      stop = Boolean(result.blocked || result.modelError);
    }
    if (!stop && !skipped && scenario.followUp) {
      await closePager(name);
      const more = await followUpTurns({
        budget,
        screen: () => stripAnsi(capture(name, { scrollback: true })),
        send: (text) => typeChecked(name, text, { echoWaitMs: state.echoWaitMs }),
        settle: () => waitSettled(name),
      });
      blocked = more.blocked || blocked;
      timedOut = timedOut || more.timedOut;
    }
    const transcript = capture(name, { scrollback: true });
    const pane = stripAnsi(transcript);
    if (blocked && !modelTurnFailure(pane)) {
      saveScenario(outDir, scenario.id, transcript, { blocked }, workspace);
      return { verdict: "NOT-RUN", halt: true, reason: `blocked: ${blocked.action} (screen showed "${blocked.matched}")` };
    }
    const proof = gatherProof({ workspace, offset, pane, timedOut, skipped });
    saveScenario(outDir, scenario.id, transcript, proof, workspace);
    return verdictFor(scenario.id, proof);
  } finally {
    const ended = await killSession(name);
    if (!ended.gone) state.errors.push(`session ${name} still answered after kill-session`);
    fs.rmSync(workspace, { recursive: true, force: true });
  }
}

export async function runLive(options) {
  const verdicts = [];
  const budget = { left: options.budget };
  const only = options.only ? new Set(options.only) : null;
  let halted = "";
  for (const scenario of SCENARIOS) {
    if (only && !only.has(scenario.id)) continue;
    let result;
    if (halted) {
      // A cell after a sign-in, payment, trust or model failure is NOT-RUN: no host is started and nothing is copied.
      result = { verdict: "NOT-RUN", reason: `not started: an earlier scenario stopped the run (${halted})` };
    } else {
      try {
        result = await runScenario(scenario, options.out, budget);
      } catch (error) {
        result = { verdict: "FAIL", reason: `driver error: ${error.message}` };
      }
      if (result.halt) halted = `${scenario.id}: ${String(result.reason).replace(/\s+/g, " ").slice(0, 120)}`;
    }
    const line = `VERDICT ${scenario.id} ${result.verdict} ${String(result.reason).replace(/\s+/g, " ")}`;
    verdicts.push({ id: scenario.id, verdict: result.verdict, reason: result.reason });
    process.stdout.write(`${line}\n`);
    fs.writeFileSync(path.join(options.out, "verdicts.json"), JSON.stringify(verdicts, null, 2) + "\n");
  }
}

const trimBlank = (text) => String(text).replace(/(?:[ \t]*\n)+$/g, "").replace(/^(?:[ \t]*\n)+/, "");

// A renderer pane: the product's own drawing code runs in a private tmux pane of the given size and the ANSI
// that tmux holds is captured once the pane prints its sentinel line.
async function drawInPane(name, { cols, rows, run, mode }) {
  startHost({ name, cwd: state.hudWork, cols, rows, env: { ...mode.env, HOME: state.hudHome, HERMES_HOME: state.hudHermes, LANG: "en_US.UTF-8", PYTHONDONTWRITEBYTECODE: "1" }, unset: [...mode.unset, ...hud.NEUTRAL_UNSET], run, sentinel: true });
  let screen = "";
  for (let waited = 0; waited < 30000; waited += 300) {
    await sleep(300);
    screen = capture(name, { join: true });
    if (screen.includes(SENTINEL)) break;
  }
  await killSession(name);
  if (!screen.includes(SENTINEL)) return { ansi: screen, timedOut: true };
  return { ansi: trimBlank(screen.slice(0, screen.indexOf(SENTINEL))) };
}

function rendererRun(def, driver, python) {
  if (def.surface === "sun-card") return [process.execPath, driver.self, "--draw", "sun-card"];
  const surface = def.surface === "slash-card-tui" ? "tui" : "cli";
  return [python, driver.card, hud.pluginRoot, surface, driver.snapshot];
}

const CARD_DRIVER = [
  "import json, sys",
  "sys.path.insert(0, sys.argv[1])",
  "import hud_card",
  "snapshot = json.load(open(sys.argv[3], encoding='utf-8'))",
  "print(hud_card.render(snapshot, 'litwork', sys.argv[2]))",
  "",
].join("\n");

// The pane's own drawing, called as `host-qa.mjs --draw sun-card` inside the pane: the card as ANSI on stdout.
async function drawSunCard() {
  const text = await hud.renderSunCard({ env: process.env, cols: process.stdout.columns || 120, rows: process.stdout.rows || 40 });
  if (text) process.stdout.write(`${text}\n`);
}

async function runHud(options) {
  const root = workRoot();
  state.hudWork = fs.mkdtempSync(path.join(root, `lithermes-qa-${process.pid}-hud-`));
  state.workdirs.push(state.hudWork);
  state.hudHome = path.join(state.hudWork, "home");
  state.hudHermes = path.join(state.hudWork, "hermes-home");
  for (const dir of [state.hudWork, state.hudHome, state.hudHermes]) fs.mkdirSync(dir, { recursive: true });
  const driver = { self: fileURLToPath(import.meta.url), card: path.join(state.hudWork, "hud_card_driver.py"), snapshot: path.join(state.hudWork, "snapshot.json") };
  fs.writeFileSync(driver.card, CARD_DRIVER);
  fs.writeFileSync(driver.snapshot, JSON.stringify(hud.SAMPLE_SNAPSHOT));
  const python = createRequire(import.meta.url)(path.join(hud.packageRoot, "scripts", "test-python.js")).resolvePython().python || "python3";
  const captures = [];
  const keep = (def, modeName, ansi, result, extra = {}) => {
    const stem = `${def.surface}-${modeName}`;
    const shown = redact(ansi);
    fs.writeFileSync(path.join(options.out, `${stem}.ansi`), shown);
    fs.writeFileSync(path.join(options.out, `${stem}.txt`), stripAnsi(shown));
    captures.push({ surface: def.surface, mode: modeName, ...result, png: null, stem, ...extra });
    process.stdout.write(`VERDICT ${def.surface}/${modeName} ${result.verdict} ${result.reason}\n`);
  };
  for (const def of hud.SURFACES.filter((item) => item.how === "renderer")) {
    for (const mode of hud.MODES) {
      const drawn = await drawInPane(`lithermes-qa-${process.pid}-${def.surface}-${mode.mode}`, { cols: 120, rows: 40, run: rendererRun(def, driver, python), mode });
      keep(def, mode.mode, drawn.ansi, drawn.timedOut ? { verdict: "FAIL", reason: "the drawing code did not finish in 30 s" } : hud.judgeCapture(def, mode.mode, drawn.ansi));
    }
    if (def.limit) {
      const drawn = await drawInPane(`lithermes-qa-${process.pid}-${def.surface}-limit`, { cols: def.limit.cols, rows: def.limit.rows, run: rendererRun(def, driver, python), mode: hud.MODES[0] });
      keep(def, "below-limit", drawn.ansi, hud.judgeCapture(def, "below-limit", drawn.ansi));
    }
  }
  const hosted = hud.SURFACES.filter((item) => item.how === "host");
  for (const mode of hud.MODES) {
    const skipped = options.noHost ? "host surface skipped by --no-host" : "";
    let screen = "";
    let stop = skipped;
    if (!stop) {
      const name = `lithermes-qa-${process.pid}-host-${mode.mode}`;
      const workspace = makeWorkspace(`hud-${mode.mode}`);
      try {
        // TMUX and TMUX_PANE are left out of the host's environment: a TUI that sees tmux may lower its colour depth.
        startHost({ name, cwd: workspace, env: mode.env, unset: [...mode.unset, ...hud.NEUTRAL_UNSET, "TMUX", "TMUX_PANE"] });
        const ready = await waitSettled(name, { quiet: 5, max: READY_TIMEOUT_SECONDS, needChange: false, wholeScreen: true });
        screen = capture(name);
        if (ready.blocked) stop = `${ready.blocked.action} (screen showed "${ready.blocked.matched}")`;
        else if (ready.modelError || modelTurnFailure(stripAnsi(screen))) stop = "the provider reported a model error on the start screen";
      } finally {
        await killSession(name);
        fs.rmSync(workspace, { recursive: true, force: true });
      }
    }
    for (const def of hosted) {
      if (stop) keep(def, mode.mode, trimBlank(screen), { verdict: "NOT-RUN", reason: stop });
      else keep(def, mode.mode, trimBlank(screen), hud.judgeCapture(def, mode.mode, screen));
    }
  }
  paintPngs(options.out, captures);
  fs.writeFileSync(path.join(options.out, "captures.json"), JSON.stringify(captures.map(({ stem, ...rest }) => rest), null, 2) + "\n");
}

function paintPngs(out, captures) {
  const work = path.join(state.hudWork, "chrome");
  const items = [];
  for (const capture of captures) {
    const ansi = fs.readFileSync(path.join(out, `${capture.stem}.ansi`), "utf8");
    items.push({ ansi, label: `${capture.surface} / ${capture.mode}`, verdict: capture.verdict });
    const png = `${capture.stem}.png`;
    const drawn = hud.renderPng([items.at(-1)], path.join(out, png), work);
    if (drawn.ok) capture.png = png;
    else process.stdout.write(`NOTE ${capture.surface}/${capture.mode} no PNG: ${drawn.reason}\n`);
  }
  const sheet = hud.renderPng(items, path.join(out, "sheet.png"), work, { columns: 2 });
  if (!sheet.ok) process.stdout.write(`NOTE sheet.png not written: ${sheet.reason}\n`);
}

const REJUDGED = "(rejudged from saved artifacts)";

// Starts no host and touches nothing but the one result file: each saved scenario folder holds transcript.txt
// (the screen) and proof.json (the host-side facts), which is all verdictFor needs.
export function rejudge(dir) {
  const root = path.resolve(dir);
  const verdicts = [];
  for (const scenario of SCENARIOS) {
    const folder = path.join(root, scenario.id);
    const proof = readJson(path.join(folder, "proof.json"));
    let pane = "";
    try {
      pane = fs.readFileSync(path.join(folder, "transcript.txt"), "utf8");
    } catch {
      pane = "";
    }
    if (!proof && !pane) continue;
    let result;
    if (!proof || proof.blocked || proof.notSubmitted) {
      const failure = modelTurnFailure(pane);
      const block = detectBlock(bottomLines(pane, 8));
      if (failure) result = { verdict: "NOT-RUN", reason: `provider model error "${failure.matched}"; no host-side record was saved, model turn failed` };
      else if (block) result = { verdict: "NOT-RUN", reason: `blocked: ${block.action} (screen showed "${block.matched}")` };
      else if (proof?.notSubmitted) result = { verdict: "NOT-RUN", reason: "not submitted: the saved run never showed its prompt after Enter; the turn was counted because Enter was pressed" };
      else result = { verdict: "NOT-RUN", reason: "blocked: the saved run stopped at a block the current detector no longer reports and saved no proof; rerun the scenario" };
    } else {
      result = verdictFor(scenario.id, { ...proof, pane });
    }
    verdicts.push({ id: scenario.id, verdict: result.verdict, reason: `${result.reason} ${REJUDGED}`, rejudged: true });
  }
  fs.writeFileSync(path.join(root, "verdicts-rejudged.json"), JSON.stringify(verdicts, null, 2) + "\n");
  return verdicts;
}

const startsHostRun = (options) => options.mode === "live" || (options.mode === "hud" && !options.noHost);

function parseArgs(argv) {
  const options = { mode: "", out: "", budget: DEFAULT_BUDGET, only: null, work: "", rejudge: "", turnSeconds: TURN_TIMEOUT_SECONDS };
  const need = (index, flag) => {
    if (index + 1 >= argv.length || argv[index + 1].startsWith("--")) throw new Error(`${flag} needs a value`);
    return argv[index + 1];
  };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--dry" || arg === "--live" || arg === "--hud") options.mode = arg.slice(2);
    else if (arg === "--no-host") options.noHost = true;
    else if (arg === "--draw") {
      options.mode = "draw";
      options.draw = need(i++, arg);
      if (options.draw !== "sun-card") throw new Error(`--draw knows only sun-card, not ${options.draw}`);
    } else if (arg === "--rejudge") {
      options.mode = "rejudge";
      options.rejudge = path.resolve(need(i++, arg));
    } else if (arg === "--out") options.out = path.resolve(need(i++, arg));
    else if (arg === "--work") options.work = path.resolve(need(i++, arg));
    else if (arg === "--turn-seconds") {
      const value = need(i++, arg);
      if (!/^[1-9]\d*$/.test(value)) throw new Error("--turn-seconds needs a positive whole number");
      options.turnSeconds = Number(value);
    } else if (arg === "--hermes-home") options.hermesHome = path.resolve(need(i++, arg));
    else if (arg === "--budget") {
      options.budget = Number(need(i++, arg));
      if (!Number.isInteger(options.budget) || options.budget < 0) throw new Error("--budget needs a whole number");
    } else if (arg === "--only") {
      options.only = need(i++, arg).split(",").map((item) => item.trim()).filter(Boolean);
      const unknown = options.only.filter((id) => !SCENARIOS.some((scenario) => scenario.id === id));
      if (unknown.length) throw new Error(`--only names unknown scenario ${unknown.join(",")}`);
    } else throw new Error(`unknown argument ${arg}`);
  }
  if (!options.mode) throw new Error("pick one of --dry, --live --out <dir>, --hud --out <dir>, --rejudge <dir>");
  if (options.mode === "hud" && argv.includes("--budget")) throw new Error("--budget does nothing for --hud: no HUD capture costs a model turn");
  if (!["dry", "rejudge", "draw"].includes(options.mode) && !options.out) throw new Error(`--${options.mode} needs --out <dir>`);
  if (startsHostRun(options)) {
    if (!options.hermesHome) throw new Error(`--${options.mode} starts Hermes and needs --hermes-home <private home> (a folder under the system temp with a copy of the LitHermes plugin; never ~/.hermes)`);
    const problems = privateHomeProblems(options.hermesHome);
    if (problems.length) throw new Error(`--hermes-home ${options.hermesHome} is refused: ${problems.join("; ")}`);
  } else if (options.hermesHome) throw new Error("--hermes-home is only for runs that start Hermes (--live, or --hud without --no-host)");
  return options;
}

async function main() {
  let options;
  try {
    options = parseArgs(process.argv.slice(2));
  } catch (error) {
    process.stderr.write(`host-qa: ${error.message}\n`);
    process.exit(2);
  }
  if (options.mode === "dry") {
    process.stdout.write(`${JSON.stringify(dryPlan(options.turnSeconds), null, 2)}\n`);
    return;
  }
  if (options.mode === "draw") {
    await drawSunCard();
    return;
  }
  if (options.mode === "rejudge") {
    for (const item of rejudge(options.rejudge)) process.stdout.write(`VERDICT ${item.id} ${item.verdict} ${item.reason.replace(/\s+/g, " ")}\n`);
    return;
  }
  state.out = options.out;
  state.work = options.work;
  state.hermesHome = options.hermesHome || "";
  state.turnSeconds = options.turnSeconds;
  state.socket = `lithermes-qa-${process.pid}`;
  fs.mkdirSync(options.out, { recursive: true });
  installSignalCleanup();
  try {
    if (startsHostRun(options)) prepareHome(options);
    if (options.mode === "live") await runLive(options);
    else await runHud(options);
  } finally {
    cleanup();
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main();
}
