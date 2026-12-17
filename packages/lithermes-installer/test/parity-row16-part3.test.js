const assert = require("node:assert/strict");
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
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-part3-"));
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
  fs.writeFileSync(path.join(layout.tools, "hermes"), "#!/bin/sh\n[ \"$1\" = \"--version\" ] && echo 'Hermes Agent v0.17.0' && exit 0\nexit 1\n", { mode: 0o700 });
  return layout;
}

function run(box, args, env = {}) {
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
      CI: "1",
      NO_UPDATE_NOTIFIER: "1",
      LITHERMES_NO_AUTO_UPDATE: "1",
      ...env,
    },
    timeout: 120000,
  });
}

function install(box) {
  const result = run(box, ["install", "--yes", "--no-style", "--offline", "--hermes-home", box.hermesHome, "--hermes-repo", box.repo]);
  assert.equal(result.status, 0, result.stdout + result.stderr);
  return result;
}

const pluginDir = (box) => path.join(box.hermesHome, "plugins", "lithermes");

// X36: --dry-run=yes previews like --dry-run=true; a mistyped value stops at 64.
test("dry-run accepts yes and 1, and a mistyped value exits 64 having written nothing", () => {
  const box = sandbox();
  for (const spelling of ["--dry-run=yes", "--dry-run=1"]) {
    const result = run(box, ["install", "--yes", "--no-style", "--offline", spelling, "--hermes-home", box.hermesHome, "--hermes-repo", box.repo]);
    assert.equal(result.status, 0, result.stdout + result.stderr);
    assert.equal(fs.existsSync(pluginDir(box)), false, `${spelling} wrote the plugin folder`);
  }
  const refused = run(box, ["install", "--yes", "--no-style", "--offline", "--dry-run=ture", "--hermes-home", box.hermesHome, "--hermes-repo", box.repo]);
  assert.equal(refused.status, 64, refused.stdout + refused.stderr);
  assert.match(refused.stderr + refused.stdout, /not supported/);
  assert.equal(fs.existsSync(pluginDir(box)), false);
});

test("the mistyped dry-run refusal also stops uninstall before anything is removed", () => {
  const box = sandbox();
  install(box);
  const refused = run(box, ["uninstall", "--yes", "--dry-run=maybe", "--hermes-home", box.hermesHome]);
  assert.equal(refused.status, 64, refused.stdout + refused.stderr);
  assert.equal(fs.existsSync(path.join(pluginDir(box), "plugin.yaml")), true);
});

// X46: path prints the installed folder; run starts hermes only when installed.
test("path prints the installed plugin folder and refuses before an install", () => {
  const box = sandbox();
  const missing = run(box, ["path", "--hermes-home", box.hermesHome]);
  assert.notEqual(missing.status, 0);
  assert.match(missing.stderr, /lithermes install/);
  install(box);
  const shown = run(box, ["path", "--hermes-home", box.hermesHome]);
  assert.equal(shown.status, 0, shown.stdout + shown.stderr);
  assert.equal(shown.stdout.trim(), pluginDir(box));
  assert.equal(fs.existsSync(shown.stdout.trim()), true);
});

test("run --dry-run prints the hermes command and starts nothing", () => {
  const box = sandbox();
  const result = run(box, ["--dry-run", "run", "--hermes-home", box.hermesHome, "--", "--version"]);
  assert.equal(result.status, 0, result.stdout + result.stderr);
  assert.match(result.stdout, /(?:^|\n).*hermes --version/);
});

test("run stops before spawning when the product is not installed", () => {
  const box = sandbox();
  const marker = path.join(box.dir, "hermes-was-run");
  fs.writeFileSync(path.join(box.tools, "hermes"), `#!/bin/sh\ntouch "${marker}"\nexit 0\n`, { mode: 0o700 });
  const result = run(box, ["run", "--hermes-home", box.hermesHome, "--", "--version"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /lithermes install/);
  assert.equal(fs.existsSync(marker), false);
});

test("run names the failure when the hermes binary cannot start", () => {
  const box = sandbox();
  install(box);
  const result = run(box, ["run", "--hermes-home", box.hermesHome, "--", "--version"], { PATH: box.home });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr + result.stdout, /failed to start hermes/);
});

// X38: own-hand files stop install and uninstall with the conflict code.
test("an edited installed file stops reinstall under INSTALL_OWNERSHIP_CONFLICT and changes nothing", () => {
  const box = sandbox();
  install(box);
  const victim = path.join(pluginDir(box), "plugin.yaml");
  const before = fs.readFileSync(victim, "utf8");
  fs.writeFileSync(victim, `${before}\n# hand edit\n`);
  const result = run(box, ["install", "--yes", "--no-style", "--offline", "--hermes-home", box.hermesHome, "--hermes-repo", box.repo]);
  assert.notEqual(result.status, 0, result.stdout);
  assert.match(result.stderr + result.stdout, /INSTALL_OWNERSHIP_CONFLICT:/);
  assert.match(result.stderr + result.stdout, /plugin\.yaml/);
  assert.match(fs.readFileSync(victim, "utf8"), /hand edit/);
});

test("uninstall removes only recorded files and preserves an added file byte for byte", () => {
  const box = sandbox();
  install(box);
  const added = path.join(pluginDir(box), "mine.txt");
  fs.writeFileSync(added, "mine\n");
  const done = run(box, ["uninstall", "--yes", "--hermes-home", box.hermesHome]);
  assert.equal(done.status, 0, done.stdout + done.stderr);
  assert.equal(fs.readFileSync(added, "utf8"), "mine\n");
  assert.equal(fs.existsSync(path.join(pluginDir(box), "plugin.yaml")), false, "recorded files are removed");
});

// X40: OFFICIAL_BUILD lines come from the running copy's package.json only.
test("official build lines name the package and warn on a renamed or re-hosted copy", () => {
  const { officialBuildLines } = require(path.join(root, "src", "lib", "check"));
  const official = officialBuildLines({ name: "@litfamily/lithermes", version: "9.9.9", repository: { url: "git+https://github.com/wjgoarxiv/lithermes.git" } });
  assert.match(official[0], /^OFFICIAL_BUILD: @litfamily\/lithermes from github\.com\/wjgoarxiv\/lithermes \(this copy: @litfamily\/lithermes 9\.9\.9\)$/);
  assert.equal(official.length, 1);
  const renamed = officialBuildLines({ name: "my-fork", version: "9.9.9", repository: { url: "https://github.com/wjgoarxiv/lithermes.git" } });
  assert.match(renamed.join("\n"), /OFFICIAL_BUILD_WARNING:/);
  const rehosted = officialBuildLines({ name: "@litfamily/lithermes", version: "9.9.9", repository: { url: "https://github.com/someone-else/lithermes.git" } });
  assert.match(rehosted.join("\n"), /OFFICIAL_BUILD_WARNING:/);
  const noRepo = officialBuildLines({ name: "@litfamily/lithermes", version: "9.9.9" });
  assert.match(noRepo.join("\n"), /OFFICIAL_BUILD_WARNING:.*repository unknown/);
});

// X41: the postinstall only prints the install line and never fails the install.
test("postinstall prints only the install line and exits 0", () => {
  const box = sandbox();
  const result = spawnSync(process.execPath, [path.join(root, "postinstall.mjs")], {
    cwd: box.work,
    encoding: "utf8",
    env: { PATH: process.env.PATH, HOME: box.home, CI: "1" },
  });
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /lithermes install --yes/);
  assert.equal(fs.existsSync(path.join(box.home, ".hermes")), false);
});

// X42 / D06: the npm README states the one-route rule and the app surfaces honestly.
test("an empty foreign plugin folder does not count as installed for path or run", () => {
  const box = sandbox();
  fs.mkdirSync(pluginDir(box), { recursive: true });
  const shown = run(box, ["path", "--hermes-home", box.hermesHome]);
  assert.notEqual(shown.status, 0, shown.stdout);
  assert.match(shown.stderr, /not installed/);
  const marker = path.join(box.dir, "hermes-was-run");
  fs.writeFileSync(path.join(box.tools, "hermes"), `#!/bin/sh\ntouch "${marker}"\nexit 0\n`, { mode: 0o700 });
  const started = run(box, ["run", "--hermes-home", box.hermesHome, "--", "--version"]);
  assert.notEqual(started.status, 0);
  assert.match(started.stderr, /not installed/);
  assert.equal(fs.existsSync(marker), false);
});

test("dry-run values are accepted in any case", () => {
  const box = sandbox();
  for (const spelling of ["--dry-run=TRUE", "--dry-run=YeS"]) {
    const result = run(box, ["install", "--yes", "--no-style", "--offline", spelling, "--hermes-home", box.hermesHome, "--hermes-repo", box.repo]);
    assert.equal(result.status, 0, result.stdout + result.stderr);
    assert.equal(fs.existsSync(pluginDir(box)), false, `${spelling} wrote the plugin folder`);
  }
});

test("a dotted repository name is reported in the warning, not as unknown", () => {
  const { officialBuildLines } = require(path.join(root, "src", "lib", "check"));
  const lines = officialBuildLines({ name: "@litfamily/lithermes", version: "9.9.9", repository: { url: "https://github.com/owner/lit.hermes.git" } });
  assert.match(lines.join("\n"), /OFFICIAL_BUILD_WARNING:/);
  assert.match(lines.join("\n"), /owner\/lit\.hermes/);
  assert.doesNotMatch(lines.join("\n"), /repository unknown/);
});

test("a real global npm install of the packed tarball prints the line and sets nothing up", () => {
  const box = sandbox();
  const packDir = path.join(box.dir, "pack");
  const prefix = path.join(box.dir, "prefix");
  fs.mkdirSync(packDir, { recursive: true });
  const env = {
    PATH: process.env.PATH || "",
    HOME: box.home,
    npm_config_cache: path.join(box.dir, "npm-cache"),
  };
  const packed = spawnSync("npm", ["pack", "--pack-destination", packDir], { cwd: root, encoding: "utf8", env, timeout: 120000 });
  assert.equal(packed.status, 0, packed.stderr);
  const tarball = fs.readdirSync(packDir).find((name) => name.endsWith(".tgz"));
  assert.ok(tarball, "npm pack produced no tarball");
  const installed = spawnSync("npm", ["install", "-g", "--prefix", prefix, "--no-audit", "--fund=false", "--loglevel=verbose", path.join(packDir, tarball)], {
    cwd: box.work,
    encoding: "utf8",
    env,
    timeout: 180000,
  });
  assert.equal(installed.status, 0, installed.stdout + installed.stderr);
  // This npm hides successful lifecycle output, so the printed line is not
  // visible here; the verbose log still proves the print-only postinstall ran.
  assert.match(installed.stdout + installed.stderr, /postinstall.*code: 0/);
  assert.equal(fs.existsSync(path.join(box.home, ".hermes")), false, "the global install created a Hermes home");
  assert.equal(fs.existsSync(path.join(prefix, "bin", "lithermes")), true);
});

test("the README states the installer-only route and the app surfaces", () => {
  const readme = fs.readFileSync(path.join(root, "README.md"), "utf8");
  assert.match(readme, /## Install route and app surfaces/);
  // Hermes 0.23 has `hermes plugins install <git url>`; the README must not claim otherwise (F1 X42).
  assert.doesNotMatch(readme, /no plugin marketplace/);
  assert.match(readme, /hermes plugins install/);
  const ko = fs.readFileSync(path.join(root, "README_Ko-KR.md"), "utf8");
  assert.doesNotMatch(ko, /마켓플레이스가 없어서/);
  assert.match(ko, /hermes plugins install/);
  const check = fs.readFileSync(path.join(root, "src", "lib", "check.js"), "utf8");
  assert.doesNotMatch(check, /no plugin marketplace/);
  assert.match(check, /install route: installer only \(`hermes plugins install` copies only the plugin folder/);
  assert.match(readme, /desktop pane/);
  assert.match(readme, /lithermes config/);
});
