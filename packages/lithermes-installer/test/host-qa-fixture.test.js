const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const test = require("node:test");

const driver = () => import("../qa/host-qa.mjs");
const git = (cwd, args) => spawnSync("git", args, { cwd, encoding: "utf8" });

function scratch(t) {
  const dir = fs.mkdtempSync(path.join(fs.realpathSync(os.tmpdir()), "lithermes-fixture-test-"));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return dir;
}

function writeCopy(dir, hash, extra = {}) {
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, "plugin.yaml"), "name: lithermes\n");
  if (hash !== null) fs.writeFileSync(path.join(dir, "payload-version.json"), JSON.stringify({ sourceHash: hash }));
  for (const [name, text] of Object.entries(extra)) fs.writeFileSync(path.join(dir, name), text);
}

async function withDriver(t, work) {
  const { state } = await driver();
  state.work = "";
  state.workdirs = [];
  t.after(() => {
    for (const dir of state.workdirs) fs.rmSync(dir, { recursive: true, force: true });
    state.work = "";
    state.workdirs = [];
  });
  return work();
}

test("the plan-start-park workspace has a local bare repo as origin and a clean committed tree", async (t) => {
  await withDriver(t, async () => {
    const { makeWorkspace } = await driver();
    const dir = makeWorkspace("plan-start-park");
    const origin = git(dir, ["remote", "get-url", "origin"]);
    assert.equal(origin.status, 0, "git remote get-url origin must succeed");
    const url = origin.stdout.trim();
    assert.ok(path.isAbsolute(url), url);
    assert.ok(fs.realpathSync(url).startsWith(fs.realpathSync(os.tmpdir())), "origin lives under the system temp");
    assert.ok(!fs.realpathSync(url).startsWith(fs.realpathSync(dir) + path.sep), "origin is outside the workspace");
    assert.equal(git(url, ["rev-parse", "--is-bare-repository"]).stdout.trim(), "true");
    assert.equal(git(dir, ["status", "--porcelain"]).stdout, "");
    assert.equal(git(dir, ["rev-parse", "--abbrev-ref", "HEAD"]).stdout.trim(), "main");
    assert.equal(git(dir, ["push", "--dry-run", "origin", "main"]).status, 0, "a push to origin is possible");
  });
});

test("the other scenarios keep a workspace with no remote", async (t) => {
  await withDriver(t, async () => {
    const { makeWorkspace } = await driver();
    const dir = makeWorkspace("lit-loop");
    assert.notEqual(git(dir, ["remote", "get-url", "origin"]).status, 0);
  });
});

test("a plugin copy with another sourceHash is replaced by the checkout's and both hashes are returned", async (t) => {
  const { refreshPluginCopy } = await driver();
  const base = scratch(t);
  const source = path.join(base, "source");
  const home = path.join(base, "hermes");
  writeCopy(source, "new-hash", { "autopilot.py": "new\n" });
  writeCopy(path.join(home, "plugins", "lithermes"), "old-hash", { "stale-only.py": "old\n" });

  const result = refreshPluginCopy(home, { source });

  assert.deepEqual(result, { refreshed: true, from: "old-hash", to: "new-hash" });
  const copy = path.join(home, "plugins", "lithermes");
  assert.equal(fs.readFileSync(copy + "/autopilot.py", "utf8"), "new\n");
  assert.equal(JSON.parse(fs.readFileSync(copy + "/payload-version.json", "utf8")).sourceHash, "new-hash");
  assert.ok(!fs.existsSync(copy + "/stale-only.py"), "files only the old copy had are gone");
  assert.ok(!fs.lstatSync(copy).isSymbolicLink());
});

test("a plugin copy with the same sourceHash is left alone", async (t) => {
  const { refreshPluginCopy } = await driver();
  const base = scratch(t);
  const source = path.join(base, "source");
  const home = path.join(base, "hermes");
  writeCopy(source, "same", { "autopilot.py": "from the checkout\n" });
  writeCopy(path.join(home, "plugins", "lithermes"), "same", { "autopilot.py": "kept\n" });

  const result = refreshPluginCopy(home, { source });

  assert.deepEqual(result, { refreshed: false, from: "same", to: "same" });
  assert.equal(fs.readFileSync(path.join(home, "plugins", "lithermes", "autopilot.py"), "utf8"), "kept\n");
});

test("a copy with no payload-version.json counts as a mismatch", async (t) => {
  const { refreshPluginCopy } = await driver();
  const base = scratch(t);
  const source = path.join(base, "source");
  const home = path.join(base, "hermes");
  writeCopy(source, "new-hash");
  writeCopy(path.join(home, "plugins", "lithermes"), null);

  const result = refreshPluginCopy(home, { source });

  assert.deepEqual(result, { refreshed: true, from: "none", to: "new-hash" });
});

test("a folder that is not a private Hermes home is never written", async (t) => {
  const { refreshPluginCopy } = await driver();
  const base = scratch(t);
  const source = path.join(base, "source");
  writeCopy(source, "new-hash");
  const home = path.join(base, "hermes");
  fs.mkdirSync(path.join(home, "plugins", "other-plugin"), { recursive: true });
  writeCopy(path.join(home, "plugins", "lithermes"), "old-hash");

  assert.throws(() => refreshPluginCopy(home, { source }), /refused/);
  assert.equal(JSON.parse(fs.readFileSync(path.join(home, "plugins", "lithermes", "payload-version.json"), "utf8")).sourceHash, "old-hash");
});

test("a symlinked plugins folder is refused and nothing outside the home is touched", async (t) => {
  const { refreshPluginCopy } = await driver();
  const base = scratch(t);
  const source = path.join(base, "source");
  writeCopy(source, "new-hash");
  const outside = path.join(base, "outside");
  writeCopy(path.join(outside, "lithermes"), "old-hash", { "precious.txt": "keep\n" });
  const home = path.join(base, "hermes");
  fs.mkdirSync(home, { recursive: true });
  fs.symlinkSync(outside, path.join(home, "plugins"));

  assert.throws(() => refreshPluginCopy(home, { source }), /refused/);
  assert.equal(fs.readFileSync(path.join(outside, "lithermes", "precious.txt"), "utf8"), "keep\n");
  assert.equal(JSON.parse(fs.readFileSync(path.join(outside, "lithermes", "payload-version.json"), "utf8")).sourceHash, "old-hash");
});

test("a copy whose real path leaves the home is refused", async (t) => {
  const { refreshPluginCopy } = await driver();
  const base = scratch(t);
  const source = path.join(base, "source");
  writeCopy(source, "new-hash");
  const outside = path.join(base, "outside");
  writeCopy(outside, "old-hash", { "precious.txt": "keep\n" });
  const home = path.join(base, "hermes");
  fs.mkdirSync(path.join(home, "plugins"), { recursive: true });
  fs.symlinkSync(outside, path.join(home, "plugins", "lithermes"));

  assert.throws(() => refreshPluginCopy(home, { source }), /refused/);
  assert.equal(fs.readFileSync(path.join(outside, "precious.txt"), "utf8"), "keep\n");
});

test("a __pycache__ folder in the source is not copied", async (t) => {
  const { refreshPluginCopy } = await driver();
  const base = scratch(t);
  const source = path.join(base, "source");
  const home = path.join(base, "hermes");
  writeCopy(source, "new-hash");
  fs.mkdirSync(path.join(source, "__pycache__"));
  fs.writeFileSync(path.join(source, "__pycache__", "x.pyc"), "bytes");
  writeCopy(path.join(home, "plugins", "lithermes"), "old-hash");

  assert.equal(refreshPluginCopy(home, { source }).refreshed, true);
  assert.ok(!fs.existsSync(path.join(home, "plugins", "lithermes", "__pycache__")));
  assert.ok(fs.existsSync(path.join(home, "plugins", "lithermes", "plugin.yaml")));
});

test("the packaged checkout's own plugin folder is the default source", async (t) => {
  const { refreshPluginCopy } = await driver();
  const base = scratch(t);
  const home = path.join(base, "hermes");
  writeCopy(path.join(home, "plugins", "lithermes"), "old-hash");

  const result = refreshPluginCopy(home);
  const own = JSON.parse(fs.readFileSync(path.resolve(__dirname, "..", "assets", "lithermes-plugin", "payload-version.json"), "utf8")).sourceHash;

  assert.equal(result.to, own);
  assert.equal(JSON.parse(fs.readFileSync(path.join(home, "plugins", "lithermes", "payload-version.json"), "utf8")).sourceHash, own);
  assert.ok(!fs.existsSync(path.join(home, "plugins", "lithermes", "__pycache__")));
});
