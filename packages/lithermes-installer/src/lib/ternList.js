const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { sha256, writeFileAtomic } = require("./files");
const { describeSpawnFailure, spawnTool, whichSync } = require("./hostExec");

// The list of `hermes --tui` chats in the sidebar of the Tern terminal: a small Tern plugin, assets/tern-list. Tern
// itself copies it in and takes it out. The answer to the one question about it stands in <home>/lithermes/tern-list.json
// with the hash of the copy, so a plugin that is linked, edited or someone else's is told apart and never touched.
// The goal card (lit-card.mjs) reads the same file: without `on` it writes no pane file.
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
    return { list: ["on", "off"].includes(saved?.list) ? saved.list : null, sha256: saved?.sha256 ?? null };
  } catch {
    return { list: null, sha256: null };
  }
}

function save(home, settings) {
  const folder = path.dirname(settingsPath(home));
  fs.mkdirSync(folder, { recursive: true });
  if (!lstat(folder).isDirectory()) throw new Error(`${folder} is not a regular folder`);
  writeFileAtomic(settingsPath(home), `${JSON.stringify(settings)}\n`, "utf8");
}

/** One hash over the names and bytes of a folder, or null when something else than files and folders stands in it. */
function treeHash(root) {
  const lines = [];
  const walk = (dir, under) => fs.readdirSync(dir, { withFileTypes: true }).every((entry) => {
    const name = under ? `${under}/${entry.name}` : entry.name;
    if (entry.isDirectory()) return walk(path.join(dir, entry.name), name);
    if (!entry.isFile()) return false;
    lines.push(`${name}:${sha256(path.join(dir, entry.name))}`);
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

const tell = (tern, args, env) => spawnTool(tern, ["plugin", ...args], { encoding: "utf8", env, timeout: 60_000 }, { env });

const reason = (result) => String(result.stderr || "").trim().split("\n").at(-1) || describeSpawnFailure("tern", result);

/** How the list stands: none (no Tern), out, in, old (an own copy of another version) or kept (not ours to change). */
function look(home, env = process.env) {
  const tern = findTern(env);
  if (!tern) return { state: "none" };
  let dir;
  try {
    ({ dir } = JSON.parse(tell(tern, ["dir", "--json"], env).stdout));
  } catch {
    // Another program of that name, or one that does not start.
  }
  if (typeof dir !== "string" || !path.isAbsolute(dir)) return { state: "none" };
  const at = path.join(dir, ID);
  const kept = (why) => ({ state: "kept", why: `the plugin ${ID} in Tern ${why}, so it stays as it is` });
  if (lstat(`${at}.path`)) return kept("is linked to a folder");
  if (!lstat(at)) return { state: "out", tern, at };
  const hash = treeHash(at);
  if (hash && hash === treeHash(SOURCE)) return { state: "in", tern, at };
  return hash && hash === listSettings(home).sha256 ? { state: "old", tern, at } : kept("was changed or is not from this LitHermes");
}

/** Puts the list in and answers { ok, text }. It counts as in only when its bytes stand in Tern's folder. */
function putList(home, env = process.env) {
  const { state, why, tern } = look(home, env);
  if (state === "none") return { ok: false, text: "Tern was not found on this computer" };
  if (state === "kept") return { ok: false, text: why };
  try {
    if (state !== "in") {
      const result = tell(tern, ["install", SOURCE, ...(state === "old" ? ["--force"] : [])], env);
      if (look(home, env).state !== "in") throw new Error(reason(result));
    }
    save(home, { list: "on", sha256: treeHash(SOURCE) });
  } catch (error) {
    return { ok: false, text: `not ${state === "old" ? "renewed" : "added"}: ${error.message}` };
  }
  return { ok: true, text: state === "old" ? "renewed" : state === "in" ? "in the sidebar" : "added to the sidebar" };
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
  const { state, why, tern, at } = look(home, env);
  if (state === "in" || state === "old") {
    const said = tell(tern, ["remove", ID], env);
    if (lstat(at)) {
      save(home, { list: "off", sha256: treeHash(at) });
      removePaneFiles(home);
      return { ok: false, text: `not taken out: ${reason(said)}` };
    }
  }
  if (keepNo) save(home, { list: "off" });
  else fs.rmSync(settingsPath(home), { force: true });
  removePaneFiles(home);
  return { ok: state !== "kept", text: { kept: why, none: "Tern was not found, so nothing was taken out of it" }[state] || "out" };
}

const declineList = (home) => save(home, { list: "off" });

/** After an install or update: renews an own older copy. Answers a line, or null when there is nothing to say. */
function renewList(home, env = process.env) {
  if (listSettings(home).list !== "on") return null;
  const { state, why } = look(home, env);
  if (state === "kept") return why;
  // Another Hermes home may have renewed the copy; without its hash the next update would take it for someone else's.
  if (state === "in") save(home, { list: "on", sha256: treeHash(SOURCE) });
  if (state === "out") {
    save(home, { list: "off" });
    removePaneFiles(home);
    return "no longer in Tern, so the chats stop writing for it. Put it back with `lithermes tern on`";
  }
  return state === "old" ? putList(home, env).text : null;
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
