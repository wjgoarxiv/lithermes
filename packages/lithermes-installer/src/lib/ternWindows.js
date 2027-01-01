const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnTool, whichSync } = require("./hostExec");

// Tern for Windows as a program in WSL reaches it. Its window draws the WSL tabs with the plugins of Windows, so a list that
// is only in a Tern inside WSL never shows there. Outside WSL the answer is null, and no program is started.
const USERS = "/mnt/c/Users";

function inWsl(env) {
  if (env.WSL_DISTRO_NAME || env.WSL_INTEROP) return process.platform !== "win32";
  if (process.platform !== "linux") return false;
  try {
    return /microsoft/i.test(fs.readFileSync("/proc/sys/kernel/osrelease", "utf8"));
  } catch {
    return false;
  }
}

/** Where WSL hands on the PATH of Windows, Tern is on it. Elsewhere the one Windows account with a Tern counts. */
function program(env) {
  const onPath = whichSync("tern.exe", { platform: "linux", env });
  if (onPath || !fs.existsSync(USERS)) return onPath;
  const all = fs.readdirSync(USERS).map((name) => path.join(USERS, name, "AppData/Local/Programs/Tern/tern.exe")).filter((file) => fs.existsSync(file));
  return all.length === 1 ? all[0] : null;
}

/** The Hermes homes whose chats the list shows: the usual one and this one. A profile belongs to the home around it. */
function homesOf(home, env) {
  const around = path.basename(path.dirname(home)) === "profiles" ? path.dirname(path.dirname(home)) : home;
  return [...new Set([path.join(env.HOME || os.homedir(), ".hermes"), around])];
}

/**
 * `{ tern, cwd, plugins, staged }`, or null. `plugins` is its plugin folder as WSL sees it. `staged(source, there, work)` calls
 * `work(from, folder)` with a copy of `source` that reads the chats' files in WSL, also those of homes that the copy in
 * `there` names already; `from` is its path for Windows.
 */
function windowsTern(home, env) {
  const tern = inWsl(env) ? program(env) : null;
  if (!tern) return null;
  const cwd = path.dirname(tern); // A program of Windows cannot start in a folder of WSL.
  const answer = (file, args) => {
    const { status, stdout } = spawnTool(file, args, { cwd, encoding: "utf8", env, timeout: 60_000 }, { env });
    if (status !== 0) throw new Error(`${path.basename(file)} gave no answer`);
    return stdout.trim();
  };
  // wslpath names only what is there.
  const windowsPath = (file) => (fs.existsSync(file)
    ? answer("wslpath", ["-w", file]).replaceAll("\\", "/").replace(/\/$/, "")
    : `${windowsPath(path.dirname(file))}/${path.basename(file)}`);
  try {
    const plugins = answer("wslpath", ["-u", JSON.parse(answer(tern, ["plugin", "dir", "--json"])).dir]);
    return {
      tern, cwd, plugins,
      staged(source, there, work) {
        const folder = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-tern-"));
        try {
          fs.cpSync(source, folder, { recursive: true });
          const homes = [...new Set([...namedHomes(there), ...homesOf(home, env).map(windowsPath)])];
          fs.writeFileSync(path.join(folder, "config.json"), `${JSON.stringify({ homes, wsl: true })}\n`);
          return work(windowsPath(folder), folder);
        } finally {
          fs.rmSync(folder, { recursive: true, force: true });
        }
      },
    };
  } catch {
    return null;
  }
}

/** The homes that a copy in Tern for Windows names. */
function namedHomes(folder) {
  try {
    const { homes } = JSON.parse(fs.readFileSync(path.join(folder, "config.json"), "utf8"));
    return Array.isArray(homes) ? homes.filter((one) => typeof one === "string") : [];
  } catch {
    return [];
  }
}

module.exports = { namedHomes, windowsTern };
