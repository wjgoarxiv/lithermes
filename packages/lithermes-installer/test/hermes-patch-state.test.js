// Backlog 9.147: `install` and `doctor` must tell the same story about the Hermes source patch.
// The fixtures below are small stand-ins for two Hermes layouts, not copies of a real checkout.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { test } = require("node:test");

const root = path.resolve(__dirname, "..");
const bin = path.join(root, "bin", "lithermes.js");

function run(args) {
  return spawnSync(process.execPath, [bin, ...args], { cwd: root, encoding: "utf8", env: { ...process.env, NO_UPDATE_NOTIFIER: "1" } });
}

function tempDir(t, label) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), `lithermes-patch-state-${label}-`));
  t.after(() => fs.rmSync(dir, { force: true, recursive: true }));
  return dir;
}

function write(repo, relative, lines) {
  const file = path.join(repo, relative);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, `${lines.join("\n")}\n`);
}

// A Hermes whose plugin API was split over several modules: `plugins.py` is the facade and the injection API
// lives in `plugins_context.py`. Its `cli.py` has no block LitHermes ever patched.
function splitLayoutRepo(repo) {
  write(repo, "cli.py", [
    "class HermesCLI:",
    "    def _run_plugin_command(self, name, raw):",
    "        output = run_plugin_command(get_plugin_command_handler(name), raw)",
    "        _cprint(output)",
  ]);
  write(repo, path.join("hermes_cli", "plugins.py"), ["from hermes_cli.plugins_context import PluginContext"]);
  write(repo, path.join("hermes_cli", "plugins_context.py"), [
    "class PluginContext:",
    "    def inject_message(self, content, role='user', *, session_key=None, origin=None):",
    "        return True",
    "    def _gateway_injection_allowed(self):",
    "        return self.settings.get('allow_gateway_injection') is True",
  ]);
  write(repo, path.join("tui_gateway", "server.py"), ["def command_dispatch():", "    return None"]);
  write(repo, path.join("tui_gateway", "plugin_inject.py"), ["def inject_tui_session_message(session_key, content):", "    return True"]);
  write(repo, path.join("gateway", "run.py"), ["def handle(event):", "    return None"]);
}

// A Hermes with no injection API and a `cli.py` whose plugin command block is not the known one.
function unknownRepo(repo) {
  write(repo, "cli.py", ["class HermesCLI:", "    def _run_plugin_command(self, name, raw):", "        _cprint(str(plugin_handler(raw)))"]);
  write(repo, path.join("hermes_cli", "plugins.py"), ["class PluginContext:", "    pass"]);
  write(repo, path.join("tui_gateway", "server.py"), ["def command_dispatch():", "    return None"]);
  write(repo, path.join("gateway", "run.py"), ["def handle(event):", "    return None"]);
}

function dispatchLines(stdout) {
  return stdout.split("\n").filter((line) => /^(cli|tui) payload dispatch:|^gateway underscore dispatch:/.test(line));
}

test("a Hermes whose injection API lives in plugins_context.py: install and doctor both say native, neither asks for a patch", (t) => {
  const home = tempDir(t, "home");
  const repo = tempDir(t, "repo");
  splitLayoutRepo(repo);

  const install = run(["install", "--yes", "--offline", "--hermes-home", home, "--hermes-repo", repo]);
  assert.equal(install.status, 0, install.stderr);
  assert.match(install.stdout, /^patches: native PluginContext\.inject_message dispatch \(no source patch\)$/m);
  assert.doesNotMatch(install.stdout, /patches: skipped/);
  assert.equal(fs.existsSync(path.join(repo, "cli.py.lithermes.bak")), false);

  const doctor = run(["doctor", "--offline", "--hermes-home", home, "--hermes-repo", repo]);
  assert.equal(doctor.status, 0, doctor.stderr);
  const lines = dispatchLines(doctor.stdout);
  assert.equal(lines.length, 3, doctor.stdout);
  for (const line of lines) assert.match(line, /: PASS \(native PluginContext\.inject_message\)$/, line);
  assert.doesNotMatch(doctor.stdout, /PATCH_AVAILABLE/);
});

test("a Hermes with no known dispatch block and no injection API: install and doctor both say it cannot be patched, with the same next step", (t) => {
  const home = tempDir(t, "home");
  const repo = tempDir(t, "repo");
  unknownRepo(repo);

  const install = run(["install", "--yes", "--offline", "--hermes-home", home, "--hermes-repo", repo]);
  assert.equal(install.status, 0, install.stderr);
  const patchLine = install.stdout.split("\n").find((line) => line.startsWith("patches:"));
  assert.match(patchLine, /^patches: skipped \(not possible: no plugin dispatch block LitHermes can patch on this Hermes build\)/);
  assert.match(patchLine, /Next: update LitHermes with `npx --yes --package @litfamily\/lithermes@latest -- lithermes install`/);

  const doctor = run(["doctor", "--offline", "--hermes-home", home, "--hermes-repo", repo]);
  assert.equal(doctor.status, 0, doctor.stderr);
  assert.doesNotMatch(doctor.stdout, /PATCH_AVAILABLE/, "doctor offered a patch that install just refused");
  const cli = doctor.stdout.split("\n").find((line) => line.startsWith("cli payload dispatch:"));
  assert.match(cli, /^cli payload dispatch: NOT_POSSIBLE \(no plugin dispatch block LitHermes can patch on this Hermes build\)/);
  assert.match(cli, /Next: update LitHermes with `npx --yes --package @litfamily\/lithermes@latest -- lithermes install`/);
});

const CLI_BLOCK = [
  "                        result = resolve_plugin_command_result(",
  "                            plugin_handler(user_args)",
  "                        )",
  "                        if result:",
  "                            _cprint(str(result))",
];

// A legacy Hermes every patch target of which carries its marker: the whole patch goes through.
function patchableRepo(repo) {
  write(repo, "cli.py", CLI_BLOCK);
  write(repo, path.join("gateway", "run.py"), ["# lithermes-patch-target:gateway", "command = text"]);
  write(repo, path.join("hermes_cli", "plugins.py"), ["# lithermes-patch-target:plugins"]);
}

function dispatchLine(stdout, prefix) {
  return stdout.split("\n").find((line) => line.startsWith(prefix));
}

test("a fully patchable legacy Hermes: doctor says PATCH_AVAILABLE, and the command it names succeeds and turns cli and gateway to PASS", (t) => {
  const home = tempDir(t, "home");
  const repo = tempDir(t, "repo");
  patchableRepo(repo);
  assert.equal(run(["install", "--yes", "--offline", "--hermes-home", home, "--no-patch-installed-hermes"]).status, 0);

  const before = run(["doctor", "--offline", "--hermes-home", home, "--hermes-repo", repo]);
  assert.equal(before.status, 0, before.stderr);
  const named = /PATCH_AVAILABLE \(run: npx --yes --package @litfamily\/lithermes@latest -- (lithermes install --patch-installed-hermes)\)$/;
  assert.match(dispatchLine(before.stdout, "cli payload dispatch:"), named);
  assert.match(dispatchLine(before.stdout, "gateway underscore dispatch:"), named);

  const patched = run(["install", "--yes", "--offline", "--patch-installed-hermes", "--hermes-home", home, "--hermes-repo", repo]);
  assert.equal(patched.status, 0, patched.stderr + patched.stdout);
  assert.match(patched.stdout, /^patches: cli\.py, gateway\/run\.py, hermes_cli\/plugins\.py$/m);

  const after = run(["doctor", "--offline", "--hermes-home", home, "--hermes-repo", repo]);
  assert.match(dispatchLine(after.stdout, "cli payload dispatch:"), /^cli payload dispatch: PASS$/);
  assert.match(dispatchLine(after.stdout, "gateway underscore dispatch:"), /^gateway underscore dispatch: PASS$/);
});

test("a legacy Hermes whose later patch target is unknown: nothing is written, install and doctor both say not possible", (t) => {
  const home = tempDir(t, "home");
  const repo = tempDir(t, "repo");
  patchableRepo(repo);
  write(repo, path.join("gateway", "run.py"), ["command = text"]);
  const cliBefore = fs.readFileSync(path.join(repo, "cli.py"), "utf8");
  assert.equal(run(["install", "--yes", "--offline", "--hermes-home", home, "--no-patch-installed-hermes"]).status, 0);

  const doctor = run(["doctor", "--offline", "--hermes-home", home, "--hermes-repo", repo]);
  assert.match(dispatchLine(doctor.stdout, "cli payload dispatch:"), /^cli payload dispatch: NOT_POSSIBLE /);
  assert.doesNotMatch(doctor.stdout, /PATCH_AVAILABLE/);

  const forced = run(["install", "--yes", "--offline", "--patch-installed-hermes", "--hermes-home", home, "--hermes-repo", repo]);
  assert.equal(forced.status, 8);
  assert.match(forced.stderr + forced.stdout, /Unsupported Hermes preimage for gateway\/run\.py; nothing was patched/);

  const plain = run(["install", "--yes", "--offline", "--hermes-home", home, "--hermes-repo", repo]);
  assert.equal(plain.status, 0, plain.stderr);
  assert.match(dispatchLine(plain.stdout, "patches:"), /^patches: skipped \(not possible: /);

  assert.equal(fs.readFileSync(path.join(repo, "cli.py"), "utf8"), cliBefore, "cli.py was written although a later target blocks the patch");
  assert.equal(fs.existsSync(path.join(repo, "cli.py.lithermes.bak")), false);
  assert.equal(fs.existsSync(path.join(home, "lithermes", "patch-manifest.json")), false);
});
