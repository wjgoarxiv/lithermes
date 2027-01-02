"use strict";

// A full `npm test` run leaves the system temp folder as it found it: the runner preloads
// test/support/suite-temp-dir.js, which moves every temp folder into one suite folder it removes on exit.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { after, test } = require("node:test");

const packageRoot = path.resolve(__dirname, "..");
const preload = path.join(packageRoot, "test", "support", "suite-temp-dir.js");
const outer = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "lithermes-temp-cleanup-")));
after(() => fs.rmSync(outer, { recursive: true, force: true }));

// A child that behaves like a careless test: it makes a temp folder, writes into it, never removes it,
// and prints the temp folder it saw.
const fixture = path.join(outer, "leave-a-folder.js");
fs.writeFileSync(fixture, [
  "const fs = require('node:fs');",
  "const os = require('node:os');",
  "const path = require('node:path');",
  "fs.writeFileSync(path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'lithermes-left-')), 'f'), 'x');",
  "console.log(os.tmpdir());",
  "",
].join("\n"));

function runChild(temp, extraEnv = {}) {
  return spawnSync(process.execPath, ["--require", preload, fixture], {
    cwd: outer,
    encoding: "utf8",
    env: { PATH: process.env.PATH, HOME: path.join(outer, "home"), TMPDIR: temp, TEMP: temp, TMP: temp, ...extraEnv },
  });
}

test("npm test preloads the suite temp folder for every test file", () => {
  const pkg = JSON.parse(fs.readFileSync(path.join(packageRoot, "package.json"), "utf8"));
  assert.equal(pkg.scripts.test, "node --test --require ./test/support/suite-temp-dir.js test/*.test.js");
});

test("this test file runs inside the runner's suite folder", () => {
  const suite = process.env.LITHERMES_SUITE_TMPDIR;
  assert.ok(suite, "LITHERMES_SUITE_TMPDIR is set by the preload");
  assert.equal(os.tmpdir(), suite);
  assert.match(path.basename(suite), /^lhs-/);
});

test("the suite folder leaves room for the browser probe's socket under macOS's 104-byte cap", () => {
  // probe.mjs: <tmpdir>/lhui-ab-XXXXXX/lhui-<12 hex>.sock, plus the terminating NUL.
  const socket = path.join(process.env.LITHERMES_SUITE_TMPDIR, "lhui-ab-XXXXXX", "lhui-0123456789ab.sock");
  assert.ok(Buffer.byteLength(socket) + 1 <= 104, `${socket} is ${Buffer.byteLength(socket)} bytes`);
});

test("a process with the preload works in one suite folder and removes it, with what it left there, on exit", () => {
  const temp = fs.mkdtempSync(path.join(outer, "system-"));
  const run = runChild(temp, { LITHERMES_SUITE_TMPDIR: "" });
  assert.equal(run.status, 0, run.stderr);
  const suite = run.stdout.trim();
  assert.ok(suite.startsWith(path.join(temp, "lhs-")), suite);
  assert.equal(fs.existsSync(suite), false, "the suite folder is gone after exit");
  assert.deepEqual(fs.readdirSync(temp), [], "nothing is left in the temp folder");
});

test("a test-file process uses the runner's suite folder and leaves its removal to the runner", () => {
  const shared = fs.mkdtempSync(path.join(outer, "runner-"));
  const run = runChild(shared, { LITHERMES_SUITE_TMPDIR: shared });
  assert.equal(run.status, 0, run.stderr);
  assert.equal(run.stdout.trim(), shared);
  assert.equal(fs.existsSync(shared), true, "the runner, not the test file, removes the shared folder");
  assert.deepEqual(fs.readdirSync(shared).filter((name) => name.startsWith("lhs-")), []);
});

// -I makes Python ignore PYTHONDONTWRITEBYTECODE, so such a child needs -B: the __pycache__ it would leave in the
// payload folder fails source-cleanliness.test.js when that one is checking the folder at the same moment.
test("a Python started with -I by a test also gets -B", () => {
  const folder = path.join(packageRoot, "test", "python");
  const bare = fs.readdirSync(folder).filter((name) => name.endsWith(".py"))
    .filter((name) => /"-I",(?! "-B")/.test(fs.readFileSync(path.join(folder, name), "utf8").replaceAll('"-B", "-I",', "")));
  assert.deepEqual(bare, []);
});
