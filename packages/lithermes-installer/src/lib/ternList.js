const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { sha256, writeFileAtomic } = require("./files");
const { describeSpawnFailure, spawnTool, whichSync } = require("./hostExec");
const { namedHomes, windowsTern } = require("./ternWindows");

// The list of `hermes --tui` chats in the sidebar of the Tern terminal: a small Tern plugin, assets/tern-list. Tern
// itself copies it in and takes it out. The answer to the one question about it stands in <home>/lithermes/tern-list.json
// with the hash of the copy, so a plugin that is linked, edited or someone else's is told apart and never touched.
// The goal card (lit-card.mjs) reads the same file: without `on` it writes no pane file. In WSL the one yes also counts for
// Tern for Windows (ternWindows.js), whose window shows the WSL tabs; the file keeps the hash of that copy as `windows`.
const ID = "lithermes";
const SOURCE = path.resolve(__dirname, "../../assets/tern-list");
const PANE_FILE = /^\d{1,15}\.json(?:\.\d+\.tmp)?$/;
const lstat = (file) => fs.lstatSync(file, { throwIfNoEntry: false });
const settingsPath = (home) => path.join(home, "lithermes", "tern-list.json");
const panesDir = (home) => path.join(home, "lithermes", "tern-panes");

function listSettings(home) {
  try {
    const stat = lstat(settingsPath(home));
    const saved = stat?.isFile() && stat.size <= 4096 ? JSON.parse(fs.readFileSync(settingsPath(home), "utf8")) : null;
    return { list: ["on", "off"].includes(saved?.list) ? saved.list : null, sha256: saved?.sha256 ?? null, windows: saved?.windows ?? null };
  } catch {
    return { list: null, sha256: null, windows: null };
  }
}

function save(home, settings) {
  const folder = path.dirname(settingsPath(home));
  fs.mkdirSync(folder, { recursive: true });
  if (!lstat(folder).isDirectory()) throw new Error(`${folder} is not a regular folder`);
  writeFileAtomic(settingsPath(home), `${JSON.stringify(settings)}\n`, "utf8");
}

/** One hash over the names and bytes of a folder, or null when something else than files and folders stands in it. */
function treeHash(root, { without } = {}) {
  const lines = [];
  const walk = (dir, under) => fs.readdirSync(dir, { withFileTypes: true }).every((entry) => {
    const name = under ? `${under}/${entry.name}` : entry.name;
    if (entry.isDirectory()) return walk(path.join(dir, entry.name), name);
    if (!entry.isFile()) return false;
    if (name !== without) lines.push(`${name}:${sha256(path.join(dir, entry.name))}`);
    return true;
  });
  if (!lstat(root)?.isDirectory() || !walk(root, "")) return null;
  return crypto.createHash("sha256").update(lines.sort().join("\n")).digest("hex");
}

/** The `tern` program, or null. In a pane TERN_EXE names the Tern that runs. Without a home it has no plugin folder. */
function findTern(env = process.env, platform = process.platform) {
  const home = env.HOME || env.USERPROFILE;
  if (!home) return null;
  const folders = env.TERN_EXE ? [path.dirname(env.TERN_EXE)] : [
    env.PATH ?? env.Path,
    ...(platform === "darwin" ? ["/Applications/Tern.app/Contents/MacOS", path.join(home, "Applications/Tern.app/Contents/MacOS")] : []),
    ...(platform === "win32" && env.LOCALAPPDATA ? [path.join(env.LOCALAPPDATA, "Programs", "Tern")] : []),
  ];
  return whichSync("tern", { platform, env: { ...env, PATH: folders.filter(Boolean).join(path.delimiter) } });
}

const tell = ({ tern, cwd }, args, env) => spawnTool(tern, ["plugin", ...args], { cwd, encoding: "utf8", env, timeout: 60_000 }, { env });

const reason = (result) => String(result.stderr || "").trim().split("\n").at(-1) || describeSpawnFailure("tern", result);

/** Calls `work(from, folder)` with the plugin as this Tern gets it. */
const withPlugin = (one, work) => (one.staged ? one.staged(SOURCE, one.at, work) : work(SOURCE, SOURCE));

/** How the list stands in one Tern: none (another program), out, in, old (an own copy of another version) or kept (not ours to change). */
function lookInto(one, home, env) {
  let dir = one.plugins;
  try {
    dir ??= JSON.parse(tell(one, ["dir", "--json"], env).stdout).dir;
  } catch {
    // Another program of that name, or one that does not start.
  }
  if (typeof dir !== "string" || !path.isAbsolute(dir)) return { ...one, state: "none" };
  const at = path.join(dir, ID);
  const noted = listSettings(home)[one.key];
  const seen = { ...one, at, noted };
  const kept = (why) => ({ ...seen, state: "kept", why: `the plugin ${ID} in ${one.name} ${why}, so it stays as it is` });
  if (lstat(`${at}.path`)) return kept("is linked to a folder");
  if (!lstat(at)) return { ...seen, state: "out" };
  const hash = treeHash(at);
  if (hash && hash === withPlugin(seen, (_, folder) => treeHash(folder))) return { ...seen, hash, state: "in" };
  // Another Hermes home put it into Tern for Windows, where the copy names the homes.
  const ofAnotherHome = one.staged && namedHomes(at).length > 0 && treeHash(at, { without: "config.json" }) === treeHash(SOURCE);
  return hash && (hash === noted || ofAnotherHome) ? { ...seen, state: "old" } : kept("was changed or is not from this LitHermes");
}

/**
 * How the list stands in all the Terns whose windows show the chats of this computer: `state` for them together, `terns` one
 * by one. It is old also where a Tern lacks it that never had it, although the user has it in the other one.
 */
function look(home, env = process.env) {
  const own = findTern(env);
  const other = windowsTern(home, env);
  const all = [...(own ? [{ name: "Tern", key: "sha256", tern: own }] : []), ...(other ? [{ name: "Tern for Windows", key: "windows", ...other }] : [])];
  const terns = all.map((one) => lookInto(one, home, env)).filter(({ state }) => state !== "none");
  const has = (...states) => terns.some(({ state }) => states.includes(state));
  const lacks = has("in", "old") && terns.some(({ state, noted }) => state === "out" && !noted);
  return {
    terns,
    state: has("old") || lacks ? "old" : ["in", "out", "kept"].find((state) => has(state)) ?? "none",
    why: terns.map(({ why }) => why).filter(Boolean).join("; "),
  };
}

const note = (home, key, hash) => {
  const { list: _, ...hashes } = listSettings(home);
  save(home, { list: "on", ...Object.fromEntries(Object.entries({ ...hashes, [key]: hash }).filter(([, value]) => value)) });
};
const isWindows = ({ key }) => key === "windows";
const inWords = (one, words) => (isWindows(one) ? `Tern for Windows: ${words}` : words);

/**
 * Puts the list in and answers { ok, text }. It counts as in only when its bytes stand in Tern's folder. A copy that the user
 * took out of one of two Terns comes back there only when it is `asked` for.
 */
function putList(home, env = process.env, { asked = true } = {}) {
  const { terns } = look(home, env);
  if (terns.length === 0) return { ok: false, text: "Tern was not found on this computer" };
  const done = terns.filter(({ state, noted }) => state !== "out" || !noted || asked).map((one) => {
    const { state, why } = one;
    if (state === "kept") return { ok: false, text: why };
    try {
      if (state !== "in") {
        const result = withPlugin(one, (from) => tell(one, ["install", from, ...(state === "old" ? ["--force"] : [])], env));
        const now = lookInto(one, home, env);
        if (now.state !== "in") throw new Error(reason(result));
        note(home, one.key, now.hash);
      } else note(home, one.key, one.hash);
    } catch (error) {
      return { ok: false, text: inWords(one, `not ${state === "old" ? "renewed" : "added"}: ${error.message}`) };
    }
    const words = state === "old" ? "renewed" : state === "in" ? "in the sidebar" : "added to the sidebar";
    return { ok: true, text: inWords(one, isWindows(one) && state !== "in" ? `${words}; it shows in the WSL tabs you open from now on` : words) };
  });
  return { ok: done.every(({ ok }) => ok), text: done.map(({ text }) => text).join("; ") };
}

/** The pane files the card wrote. Anything else in that folder, and a folder that is a link, stays. */
function removePaneFiles(home) {
  const dir = panesDir(home);
  if (!lstat(dir)?.isDirectory()) return;
  for (const name of fs.readdirSync(dir)) {
    if (PANE_FILE.test(name) && lstat(path.join(dir, name))?.isFile()) fs.unlinkSync(path.join(dir, name));
  }
  if (fs.readdirSync(dir).length === 0) fs.rmdirSync(dir);
}

/**
 * Takes the list and the pane files out; `keepNo` leaves a No behind, so that nobody is asked again. Where Tern does not
 * let the list go, the chats still stop writing for it, and its hash stays, so that it can go later.
 */
function takeList(home, env = process.env, { keepNo = true } = {}) {
  const { terns } = look(home, env);
  const left = {};
  const done = terns.map((one) => {
    const { state, why, at, key } = one;
    if (state === "kept") return { ok: false, text: why };
    if (state === "in" || state === "old") {
      const said = tell(one, ["remove", ID], env);
      if (lstat(at)) {
        left[key] = treeHash(at);
        return { ok: false, text: inWords(one, `not taken out: ${reason(said)}`) };
      }
    }
    return { ok: true, text: inWords(one, "out") };
  });
  if (keepNo || Object.keys(left).length > 0) save(home, { list: "off", ...left });
  else fs.rmSync(settingsPath(home), { force: true });
  removePaneFiles(home);
  return { ok: done.every(({ ok }) => ok), text: done.map(({ text }) => text).join("; ") || "Tern was not found, so nothing was taken out of it" };
}

const declineList = (home) => save(home, { list: "off" });

/** After an install or update: renews the own older copies. Answers a line, or null when there is nothing to say. */
function renewList(home, env = process.env) {
  if (listSettings(home).list !== "on") return null;
  const { state, why, terns } = look(home, env);
  if (state === "kept") return why;
  if (state === "out" && terns.some(({ state: one, noted }) => one === "out" && noted)) {
    save(home, { list: "off" });
    removePaneFiles(home);
    return "no longer in Tern, so the chats stop writing for it. Put it back with `lithermes tern on`";
  }
  // Another Hermes home may have renewed a copy; without its hash the next update would take it for someone else's.
  for (const { state: one, key, hash } of terns) if (one === "in") note(home, key, hash);
  return state === "old" || state === "out" ? putList(home, env, { asked: false }).text : why || null;
}

/** For doctor; null while nobody has answered the question. */
function ternListStatus(home, env = process.env) {
  const { list } = listSettings(home);
  if (!list) return null;
  if (list === "off") return "list in Tern: OFF (saved setting)";
  const { state, why } = look(home, env);
  return `list in Tern: ${{
    in: "PASS", old: "OUTDATED (the next install renews it)", out: "MISSING (run `lithermes tern on`)", none: "Tern was not found", kept: `FOREIGN (${why})`,
  }[state]}`;
}

module.exports = { ID, SOURCE, declineList, findTern, listSettings, look, putList, renewList, takeList, ternListStatus, treeHash };
