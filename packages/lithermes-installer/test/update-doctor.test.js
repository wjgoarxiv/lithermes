const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawn, spawnSync } = require("node:child_process");
const { test } = require("node:test");

const root = path.resolve(__dirname, "..");
const bin = path.join(root, "bin", "lithermes.js");

function tempHome(t) {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-update-doctor-"));
  t.after(() => fs.rmSync(home, { force: true, recursive: true }));
  fs.mkdirSync(path.join(home, "lithermes"), { recursive: true });
  return home;
}

function writeState(home, name, value) {
  fs.writeFileSync(path.join(home, "lithermes", name), JSON.stringify(value));
}

function manifest(home, extra = {}) {
  writeState(home, "install-manifest.json", { version: "2.0.1", distribution: "npm", installedAt: "2026-10-17T10:00:00.000Z", ...extra });
}

function lines(home, options = {}) {
  const { autoUpdateDoctorLines } = require("../src/lib/updateDoctor");
  return autoUpdateDoctorLines(home, { env: {}, now: Date.parse("2026-10-17T12:00:00Z"), ...options });
}

test("doctor names the version an automatic update installed and from what", (t) => {
  const home = tempHome(t);
  manifest(home);
  writeState(home, "auto-update-receipt.json", { status: "updated", currentVersion: "2.0.0", targetVersion: "2.0.1", completedAt: "2026-10-17T10:00:01.000Z", rollback: { status: "not-needed" } });
  const out = lines(home);
  assert.match(out[0], /^update: installed 2\.0\.1 at 2026-10-17 10:00 UTC by an automatic update from 2\.0\.0$/);
  assert.ok(out.some((line) => /cannot see which version a running Hermes loaded/.test(line)), out.join("\n"));
});

test("a gateway that started before the install is told to restart", (t) => {
  const home = tempHome(t);
  manifest(home);
  fs.writeFileSync(path.join(home, "gateway.pid"), JSON.stringify({ pid: 4242, kind: "hermes-gateway" }));
  const before = lines(home, { isAlive: () => true, processStartedAt: () => Date.parse("2026-10-17T09:00:00Z") });
  assert.ok(before.includes("update: gateway pid 4242 started before 2.0.1 was installed and still runs the older plugin; restart it: hermes gateway restart"), before.join("\n"));
  const after = lines(home, { isAlive: () => true, processStartedAt: () => Date.parse("2026-10-17T11:00:00Z") });
  assert.ok(after.includes("update: gateway pid 4242 started after the install, so it loaded 2.0.1"), after.join("\n"));
  const gone = lines(home, { isAlive: () => false, processStartedAt: () => null });
  assert.ok(!gone.some((line) => line.includes("gateway pid")), gone.join("\n"));
});

test("each recorded cause comes with its own remedy", (t) => {
  const cases = [
    [{ status: "failed", reason: "update-check-failed" }, /could not reach the npm registry/, /network or proxy/],
    [{ status: "failed", reason: "automatic-install-failed", failedReason: "automatic-install-failed", failedAt: "2026-10-17T11:00:00Z" }, /npm could not install 2\.0\.2/, /npx --yes --package @litfamily\/lithermes@2\.0\.2 -- lithermes install --yes --no-hud/],
    [{ status: "failed", reason: "automatic-install-timeout", failedReason: "automatic-install-timeout", failedAt: "2026-10-17T11:00:00Z" }, /ran past 90 seconds/, /install it by hand/],
    [{ status: "skipped", reason: "backoff-after-failure", failedReason: "automatic-install-failed", failedAt: "2026-10-17T11:00:00Z" }, /waits until 2026-10-18 11:00 UTC/, /install it by hand/],
  ];
  for (const [attempt, cause, remedy] of cases) {
    const home = tempHome(t);
    manifest(home);
    writeState(home, "auto-update-attempt.json", { schemaVersion: 1, at: "2026-10-17T11:00:00Z", currentVersion: "2.0.1", latestVersion: "2.0.2", ...attempt });
    const out = lines(home).join("\n");
    assert.match(out, cause, out);
    assert.match(out, remedy, out);
  }
});

test("rollback, opt-out and a catalog copy each explain themselves", (t) => {
  const rolled = tempHome(t);
  manifest(rolled);
  writeState(rolled, "auto-update-receipt.json", { status: "failed", reason: "post-install doctor did not prove a healthy payload", doctor: "failed", currentVersion: "2.0.1", targetVersion: "2.0.2", completedAt: "2026-10-17T11:00:00.000Z", rollback: { status: "restored" } });
  assert.match(lines(rolled).join("\n"), /2\.0\.2 failed its check after install and was rolled back; you are still on 2\.0\.1/);
  writeState(rolled, "auto-update-attempt.json", { status: "failed", reason: "automatic-install-failed", latestVersion: "2.0.2", at: "2026-10-17T11:00:01Z" });
  assert.equal(lines(rolled).filter((line) => line.startsWith("update: remedy:")).length, 1);

  const optedOut = tempHome(t);
  manifest(optedOut);
  assert.ok(lines(optedOut, { env: { LITHERMES_NO_AUTO_UPDATE: "1" } }).includes("update: automatic updates are off (LITHERMES_NO_AUTO_UPDATE is set); install new versions yourself"));

  const catalog = tempHome(t);
  manifest(catalog, { distribution: "catalog" });
  assert.match(lines(catalog).join("\n"), /not installed by the npm installer, so it never updates itself/);
});

test("every advice line that tells you to install runs the pinned latest copy", (t) => {
  const pinned = "npx --yes --package @litfamily/lithermes@latest -- lithermes install";
  const missing = tempHome(t);
  assert.ok(lines(missing).some((line) => line.includes(pinned)), lines(missing).join("\n"));
  const catalog = tempHome(t);
  manifest(catalog, { distribution: "catalog" });
  assert.ok(lines(catalog).some((line) => line.includes(pinned)), lines(catalog).join("\n"));
  for (const file of ["src/cli.js", "src/lib/spinner.js"]) {
    const source = fs.readFileSync(path.join(root, file), "utf8");
    assert.ok(!/rerun `lithermes install --yes`/.test(source), file);
    assert.ok(source.includes("rerun `npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes`"), file);
  }
  const install = fs.readFileSync(path.join(root, "src/lib/install.js"), "utf8");
  assert.ok(install.includes("npx --yes --package @litfamily/lithermes@latest -- lithermes hud <accent>"));
  for (const readme of ["README.md", "README_Ko-KR.md"]) {
    for (const file of [path.join(root, readme), path.join(root, "..", "..", readme)]) {
      const text = fs.readFileSync(file, "utf8");
      assert.ok(!/package @litfamily\/lithermes -- lithermes (doctor|uninstall)/.test(text), file);
      // The pages use the short form; it runs the same program and needs the same @latest.
      assert.ok(!/npx (?:--yes )?@litfamily\/lithermes (install|update|doctor|uninstall)/.test(text), file);
      assert.ok(text.includes("npx @litfamily/lithermes@latest doctor --offline"), file);
    }
  }
});

test("lithermes doctor prints the restart line for a live gateway that predates the install", async (t) => {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-update-doctor-cli-"));
  t.after(() => fs.rmSync(home, { force: true, recursive: true }));
  const gateway = spawn("/bin/sleep", ["60"], { stdio: "ignore" });
  t.after(() => gateway.kill("SIGKILL"));
  await new Promise((resolve) => setTimeout(resolve, 1100));
  const env = { ...process.env };
  for (const key of ["LITHERMES_NO_AUTO_UPDATE", "NO_UPDATE_NOTIFIER", "LITHERMES_NO_UPDATE_CHECK", "CI"]) delete env[key];
  const install = spawnSync(process.execPath, [bin, "install", "--yes", "--offline", "--no-hud", "--hermes-home", home], { cwd: root, encoding: "utf8", env });
  assert.equal(install.status, 0, install.stdout + install.stderr);
  fs.writeFileSync(path.join(home, "gateway.pid"), JSON.stringify({ pid: gateway.pid, kind: "hermes-gateway" }));
  const doctor = spawnSync(process.execPath, [bin, "doctor", "--offline", "--no-auto-update", "--hermes-home", home], { cwd: root, encoding: "utf8", env });
  const version = require("../package.json").version;
  assert.match(doctor.stdout, new RegExp(`^update: gateway pid ${gateway.pid} started before ${version.replaceAll(".", "\\.")} was installed and still runs the older plugin; restart it: hermes gateway restart$`, "m"), doctor.stdout + doctor.stderr);
});

test("doctor never advises a version that is not newer than the one installed (9.213)", (t) => {
  const home = tempHome(t);
  manifest(home, { version: "2.0.3" });
  writeState(home, "auto-update-attempt.json", { schemaVersion: 1, at: "2026-10-17T11:00:00Z", currentVersion: "2.0.0", latestVersion: "2.0.2", status: "failed", reason: "automatic-install-failed" });
  writeState(home, "auto-update-receipt.json", { status: "failed", reason: "post-install doctor did not prove a healthy payload", doctor: "failed", currentVersion: "2.0.0", targetVersion: "2.0.2", completedAt: "2026-10-17T11:00:00.000Z", rollback: { status: "restored" } });
  const out = lines(home).join("\n");
  assert.match(out, /^update: installed 2\.0\.3 /m);
  assert.doesNotMatch(out, /2\.0\.2/, out);
  assert.doesNotMatch(out, /install it by hand|update: remedy:/, out);
  // The same record against an older install is still advice worth giving.
  manifest(home, { version: "2.0.1" });
  assert.match(lines(home).join("\n"), /2\.0\.2 failed its check after install and was rolled back; you are still on 2\.0\.1/);
});

test("a typed update is never held back by the automatic update's backoff, and a newer CLI updates the older plugin (9.213)", async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-typed-update-"));
  t.after(() => fs.rmSync(dir, { force: true, recursive: true }));
  const make = (name) => fs.mkdirSync(path.join(dir, name), { recursive: true }) && path.join(dir, name);
  const [home, hermesHome, repo, tools] = ["home", "hermes-home", "hermes-repo", "tools"].map(make);
  fs.writeFileSync(path.join(tools, "hermes"), "#!/bin/sh\n[ \"$1\" = \"--version\" ] && echo 'Hermes Agent v0.21.0' && exit 0\nexit 1\n", { mode: 0o700 });
  const env = { PATH: `${tools}${path.delimiter}${process.env.PATH || ""}`, HOME: home, USERPROFILE: home, TMPDIR: os.tmpdir(), LANG: "C", LC_ALL: "C", TERM: "dumb", NO_COLOR: "1", CI: "1", NO_UPDATE_NOTIFIER: "1", LITHERMES_NO_AUTO_UPDATE: "1" };
  const installed = spawnSync(process.execPath, [bin, "install", "--yes", "--offline", "--no-hud", "--no-style", "--no-patch-installed-hermes", "--no-auto-update", "--hermes-home", hermesHome, "--hermes-repo", repo], { cwd: dir, encoding: "utf8", env });
  assert.equal(installed.status, 0, installed.stdout + installed.stderr);
  const running = require("../package.json").version;
  const manifestFile = path.join(hermesHome, "lithermes", "install-manifest.json");
  const record = JSON.parse(fs.readFileSync(manifestFile, "utf8"));
  fs.writeFileSync(manifestFile, JSON.stringify({ ...record, version: "0.0.1" }));
  fs.writeFileSync(path.join(hermesHome, "lithermes", "auto-update-attempt.json"), JSON.stringify({
    schemaVersion: 1, at: new Date().toISOString(), currentVersion: running, latestVersion: "999.0.0", status: "skipped", reason: "backoff-after-failure",
    failedReason: "automatic-install-failed", failedAt: new Date().toISOString(),
  }));
  const savedEnv = { ...process.env };
  Object.assign(process.env, env);
  const { main } = require("../src/cli");
  const out = [];
  const saved = { log: console.log, error: console.error, code: process.exitCode };
  console.log = (...parts) => out.push(parts.join(" "));
  console.error = (...parts) => out.push(parts.join(" "));
  try {
    await main(["update", "--yes", "--hermes-home", hermesHome, "--hermes-repo", repo], { env, fetchLatestVersion: async () => running });
  } finally {
    console.log = saved.log;
    console.error = saved.error;
    process.exitCode = saved.code;
    for (const key of Object.keys(process.env)) if (!(key in savedEnv)) delete process.env[key];
    Object.assign(process.env, savedEnv);
  }
  assert.doesNotMatch(out.join("\n"), /throttl|backoff|nothing was changed/i, out.join("\n"));
  assert.equal(JSON.parse(fs.readFileSync(manifestFile, "utf8")).version, running, out.join("\n"));
});
