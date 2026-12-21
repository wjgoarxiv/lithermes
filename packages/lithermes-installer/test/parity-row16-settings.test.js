const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { after, test } = require("node:test");

const root = path.resolve(__dirname, "..");
const bin = path.join(root, "bin", "lithermes.js");
const sandboxes = [];

after(() => {
  for (const dir of sandboxes) fs.rmSync(dir, { force: true, recursive: true });
});

function sandbox() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-row16-settings-"));
  sandboxes.push(dir);
  const layout = {
    dir,
    home: path.join(dir, "home"),
    hermesHome: path.join(dir, "hermes-home"),
    repo: path.join(dir, "hermes-repo"),
    work: path.join(dir, "work"),
    tools: path.join(dir, "tools"),
  };
  for (const key of ["home", "hermesHome", "repo", "work", "tools"]) fs.mkdirSync(layout[key], { recursive: true });
  fs.writeFileSync(path.join(layout.tools, "hermes"), "#!/bin/sh\n[ \"$1\" = \"--version\" ] && echo 'Hermes Agent v0.21.0' && exit 0\nexit 1\n", { mode: 0o700 });
  return layout;
}

function run(box, args, extraEnv = {}) {
  return spawnSync(process.execPath, [bin, ...args], {
    cwd: box.work,
    encoding: "utf8",
    env: {
      PATH: `${box.tools}${path.delimiter}${process.env.PATH || ""}`,
      HOME: box.home,
      USERPROFILE: box.home,
      HERMES_HOME: box.hermesHome,
      XDG_CACHE_HOME: path.join(box.home, ".cache"),
      XDG_CONFIG_HOME: path.join(box.home, ".config"),
      TMPDIR: os.tmpdir(),
      LANG: "C",
      LC_ALL: "C",
      TERM: "dumb",
      NO_COLOR: "1",
      CI: "1",
      NO_UPDATE_NOTIFIER: "1",
      LITHERMES_NO_AUTO_UPDATE: "1",
      ...extraEnv,
    },
    timeout: 60000,
  });
}

function snapshot(dir) {
  const out = {};
  const walk = (current) => {
    for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
      const full = path.join(current, entry.name);
      const rel = path.relative(dir, full);
      if (entry.isSymbolicLink()) out[rel] = `link:${fs.readlinkSync(full)}`;
      else if (entry.isDirectory()) { out[rel] = "dir"; walk(full); }
      else out[rel] = crypto.createHash("sha256").update(fs.readFileSync(full)).digest("hex");
    }
  };
  walk(dir);
  return out;
}

const INSTALL = (box) => [
  "install", "--yes", "--offline", "--no-hud", "--no-style", "--no-patch-installed-hermes", "--no-auto-update",
  "--hermes-home", box.hermesHome, "--hermes-repo", box.repo,
];

const SHARED = JSON.parse(fs.readFileSync(path.join(root, "assets", "lithermes-plugin", "settings-keys.json"), "utf8"));
const state = (box, name) => path.join(box.hermesHome, "lithermes", name);
const readJson = (file) => JSON.parse(fs.readFileSync(file, "utf8"));
const config = (box, ...args) => run(box, ["config", ...args, "--hermes-home", box.hermesHome]);

test("C15: bare config lists every shared key read-only", () => {
  const box = sandbox();
  const before = snapshot(box.dir);
  const res = config(box);
  assert.equal(res.status, 0, res.stderr || res.stdout);
  assert.deepEqual(snapshot(box.dir), before, "bare config must not write any file");
  for (const key of Object.keys(SHARED)) assert.match(res.stdout, new RegExp(`^${key}\\s`, "m"), `config must list ${key}`);
  assert.match(res.stdout, /^autonomy\s+zero-touch\s+\(zero-touch, ask\)/m);
  assert.match(res.stdout, /^attribution\s+-\s+\(host-no: /m);
  assert.match(res.stdout, /^permissionMode\s+safe\s+\(safe, balanced, yolo\)/m);
});

test("C15: one store: the installer writes the files the plugin reads", () => {
  const box = sandbox();
  assert.match(config(box, "autonomy", "ask").stdout, /^AUTONOMY: ask$/m);
  assert.match(config(box, "receiptGate", "enforce").stdout, /^RECEIPT_GATE: enforce$/m);
  assert.deepEqual(
    { autonomy: readJson(state(box, "config.json")).autonomy, receiptGate: readJson(state(box, "config.json")).receiptGate },
    { autonomy: "ask", receiptGate: "enforce" },
  );
  assert.match(config(box, "notice", "off").stdout, /^NOTICE: off$/m);
  assert.equal(readJson(state(box, "park-ping.json")).enabled, false);
  assert.match(config(box, "autoHandoff", "65").stdout, /^AUTO_HANDOFF: 65$/m);
  assert.deepEqual([readJson(state(box, "auto-handoff.json")).enabled, readJson(state(box, "auto-handoff.json")).percent], [true, 65]);
  assert.match(config(box, "look", "still").stdout, /^LOOK: still$/m);
  assert.equal(readJson(state(box, "tui-card.json")).mode, "still");
  assert.equal(fs.existsSync(state(box, "settings.json")), false);
  const listed = config(box).stdout;
  for (const [key, value] of [["autonomy", "ask"], ["notice", "off"], ["autoHandoff", "65"], ["look", "still"]]) {
    assert.match(listed, new RegExp(`^${key}\\s+${value}\\s`, "m"), key);
  }
});

test("auto is the only caps choice: glyphs is not a setting key", () => {
  const box = sandbox();
  const result = config(box, "glyphs", "round");
  assert.equal(result.status, 64);
  assert.match(result.stderr, /Unknown key 'glyphs'/);
  assert.doesNotMatch(config(box).stdout, /^glyphs\s/m);
  assert.equal(fs.existsSync(state(box, "tui-card.json")), false);
});

test("C15: a wrong value or key exits 64 and writes nothing; one key prints its row", () => {
  const box = sandbox();
  config(box, "autonomy", "ask");
  const bytes = fs.readFileSync(state(box, "config.json"));
  const bad = config(box, "autonomy", "maybe");
  assert.equal(bad.status, 64);
  assert.match(bad.stderr, /zero-touch, ask/);
  assert.deepEqual(fs.readFileSync(state(box, "config.json")), bytes);
  const unknown = config(box, "frobnicate", "on");
  assert.equal(unknown.status, 64);
  for (const key of Object.keys(SHARED)) assert.match(unknown.stderr, new RegExp(`\\b${key}\\b`));
  assert.match(config(box, "autonomy").stdout, /^autonomy\s+ask\s+\(zero-touch, ask\)$/m);
});

test("C15: a user value survives uninstall", () => {
  const box = sandbox();
  assert.equal(run(box, INSTALL(box)).status, 0);
  assert.equal(config(box, "mark", "meta").status, 0);
  const uninstall = run(box, ["uninstall", "--yes", "--offline", "--no-auto-update", "--hermes-home", box.hermesHome, "--hermes-repo", box.repo]);
  assert.equal(uninstall.status, 0, uninstall.stderr || uninstall.stdout);
  assert.match(config(box).stdout, /^mark\s+meta\s/m);
});

test("C08 and C07: mark takes on, meta, off; attribution is host-no and refuses a value", () => {
  const box = sandbox();
  assert.match(config(box).stdout, /^mark\s+on\s/m);
  assert.match(config(box, "mark", "off").stdout, /^MARK: off$/m);
  assert.equal(config(box, "mark", "yes").status, 64);
  assert.match(config(box).stdout, /^mark\s+off\s/m);
  const attribution = config(box, "attribution", "off");
  assert.equal(attribution.status, 64);
  assert.match(attribution.stderr, /host-no/);
});

test("C06: the global block goes only into an existing SOUL.md; the project block matches the plugin's bytes", () => {
  const box = sandbox();
  const soul = path.join(box.hermesHome, "SOUL.md");
  const missing = config(box, "agentFile", "on");
  assert.equal(missing.status, 1);
  assert.equal(fs.existsSync(soul), false);
  fs.writeFileSync(soul, "You are mine.\n");
  assert.match(config(box, "agentFile", "on").stdout, /^AGENT_FILE: on$/m);
  const block = fs.readFileSync(path.join(root, "assets", "lithermes-plugin", "agent-block.md"), "utf8");
  assert.equal(fs.readFileSync(soul, "utf8"), `You are mine.\n\n${block}`);
  assert.match(config(box, "agentFile", "off").stdout, /^AGENT_FILE: off$/m);
  assert.equal(fs.readFileSync(soul, "utf8"), "You are mine.\n");
  fs.unlinkSync(soul);
  const target = path.join(box.dir, "real.md");
  fs.writeFileSync(target, "DO NOT TOUCH\n");
  fs.symlinkSync(target, soul);
  assert.equal(config(box, "agentFile", "on").status, 1);
  assert.equal(fs.readFileSync(target, "utf8"), "DO NOT TOUCH\n");

  const project = path.join(box.dir, "proj");
  fs.mkdirSync(project);
  fs.writeFileSync(path.join(project, "AGENTS.md"), "# Mine\n");
  assert.equal(run(box, ["agent-file", "project", "--dir", project]).status, 0);
  const first = fs.readFileSync(path.join(project, "AGENTS.md"), "utf8");
  assert.equal(first, `# Mine\n\n${block}`);
  assert.match(run(box, ["agent-file", "project", "--dir", project]).stdout, /unchanged/);
  assert.equal(fs.readFileSync(path.join(project, "AGENTS.md"), "utf8"), first);
});

test("C14: install records a permission mode only on an explicit pick", () => {
  const box = sandbox();
  assert.equal(run(box, INSTALL(box)).status, 0);
  assert.equal(readJsonOr(state(box, "config.json")).permissionMode, undefined, "--yes alone picks nothing");
  const fromEnv = run(box, INSTALL(box), { LITHERMES_PERMISSION_MODE: "yolo" });
  assert.equal(fromEnv.status, 0);
  assert.equal(readJsonOr(state(box, "config.json")).permissionMode, undefined, "an environment variable is not a pick");
  const bad = run(box, [...INSTALL(box), "--permission-mode", "turbo"]);
  assert.equal(bad.status, 64);
  assert.equal(readJsonOr(state(box, "config.json")).permissionMode, undefined);
  const balanced = run(box, [...INSTALL(box), "--permission-mode", "balanced"]);
  assert.equal(balanced.status, 0, balanced.stderr || balanced.stdout);
  assert.match(balanced.stdout, /PERMISSION_MODE: balanced/);
  assert.equal(run(box, INSTALL(box)).status, 0);
  assert.match(config(box).stdout, /^permissionMode\s+balanced\s/m, "a re-install without a flag keeps the pick");
  const yolo = run(box, [...INSTALL(box), "--yolo"]);
  assert.match(yolo.stdout, /PERMISSION_MODE: yolo .*hermes --yolo/);
  const hostConfig = path.join(box.hermesHome, "config.yaml");
  const text = fs.existsSync(hostConfig) ? fs.readFileSync(hostConfig, "utf8") : "";
  assert.doesNotMatch(text, /yolo|permission/i, "no Hermes setting is written for the mode");
  const doctor = run(box, ["doctor", "--offline", "--no-auto-update", "--hermes-home", box.hermesHome, "--hermes-repo", box.repo]);
  assert.match(doctor.stdout, /permission mode: yolo/);
});

function readJsonOr(file) {
  try {
    return readJson(file);
  } catch {
    return {};
  }
}

test("C09: extensions prune-versions explains there is one installed copy and removes nothing", () => {
  const box = sandbox();
  const before = snapshot(box.dir);
  const res = run(box, ["extensions", "prune-versions", "--hermes-home", box.hermesHome]);
  assert.equal(res.status, 0, res.stderr || res.stdout);
  assert.match(res.stdout, /one installed copy/);
  assert.match(res.stdout, /prune-backups/);
  assert.deepEqual(snapshot(box.dir), before);
  assert.match(run(box, ["help"]).stdout, /prune-versions/);
});

async function inProcess(argv, runtime) {
  const { main } = require("../src/cli");
  const out = [];
  const err = [];
  const saved = { log: console.log, error: console.error, code: process.exitCode };
  console.log = (...parts) => out.push(parts.join(" "));
  console.error = (...parts) => err.push(parts.join(" "));
  try {
    await main(argv, { env: { CI: "1", NO_COLOR: "1" }, ...runtime });
    return { code: process.exitCode, stdout: out.join("\n"), stderr: err.join("\n") };
  } finally {
    console.log = saved.log;
    console.error = saved.error;
    process.exitCode = saved.code;
  }
}

test("C13: update checks the registry live and changes nothing when it cannot reach it", async () => {
  const box = sandbox();
  const before = snapshot(box.dir);
  const res = await inProcess(["update", "--hermes-home", box.hermesHome], {
    fetchLatestVersion: async () => { throw new Error("offline"); },
    spawnSync: () => { throw new Error("must not install"); },
  });
  assert.equal(res.code, 1);
  assert.match(res.stderr, /registry/);
  assert.match(res.stderr, /nothing changed/);
  assert.deepEqual(snapshot(box.dir), before);
  assert.match(run(box, ["help"]).stdout, /\n {2}update/);
});

test("C13: update installs the newer registry version through npx, and --dry-run only prints the line", async () => {
  const box = sandbox();
  const calls = [];
  const spawn = (command, args) => { calls.push([command, ...args]); return { status: 0 }; };
  const dry = await inProcess(["update", "--dry-run", "--hermes-home", box.hermesHome], { fetchLatestVersion: async () => "999.0.0", spawnSync: spawn });
  assert.match(dry.stdout, /999\.0\.0/);
  assert.equal(calls.length, 0);
  const real = await inProcess(["update", "--hermes-home", box.hermesHome], { fetchLatestVersion: async () => "999.0.0", spawnSync: spawn });
  assert.equal(real.code, undefined, real.stderr);
  assert.equal(calls.length, 1);
  assert.deepEqual(calls[0].slice(1, 4), ["--yes", "--package", "@litfamily/lithermes@999.0.0"]);
  assert.ok(calls[0].includes("install") && calls[0].includes("--yes") && calls[0].includes(box.hermesHome));
});

test("update accepts --yes: it runs the same install as without it, and with --dry-run runs nothing", async () => {
  const box = sandbox();
  const calls = [];
  const spawn = (command, args) => { calls.push([command, ...args]); return { status: 0 }; };
  const dry = await inProcess(["update", "--yes", "--dry-run", "--hermes-home", box.hermesHome], { fetchLatestVersion: async () => "999.0.0", spawnSync: spawn });
  assert.equal(dry.code, undefined, dry.stderr);
  assert.match(dry.stdout, /999\.0\.0/);
  assert.equal(calls.length, 0);
  const real = await inProcess(["update", "--yes", "--hermes-home", box.hermesHome], { fetchLatestVersion: async () => "999.0.0", spawnSync: spawn });
  assert.equal(real.code, undefined, real.stderr);
  assert.equal(calls.length, 1);
  assert.deepEqual(calls[0].slice(1, 4), ["--yes", "--package", "@litfamily/lithermes@999.0.0"]);
});

test("C13: the saved autoUpdate off stops the automatic update", () => {
  const { shouldRunAutomaticUpdate } = require("../src/lib/updateNotifier");
  const box = sandbox();
  const eligible = {
    trigger: "pre_llm_call", command: "chat", flags: {}, env: {}, platform: "cli", isFirstTurn: true,
    streams: { stdin: { isTTY: true }, stdout: { isTTY: true }, stderr: { isTTY: true } }, hermesHome: box.hermesHome,
  };
  assert.equal(shouldRunAutomaticUpdate(eligible), true);
  assert.equal(config(box, "autoUpdate", "off").status, 0);
  assert.equal(shouldRunAutomaticUpdate(eligible), false);
});
