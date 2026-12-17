"use strict";

// `npm test` loads this with `node --test --require`. The runner makes one suite folder under the system temp
// folder, points TMPDIR (TEMP and TMP on Windows) at it and removes it on exit, so every temp folder a test, a
// fixture, a spawned installer or a Python child makes goes with it. The test-file processes the runner spawns
// inherit LITHERMES_SUITE_TMPDIR and use that folder instead of making their own.
// The name stays short and the path unresolved: the browser probe puts a Unix socket under the temp folder, and
// macOS caps a socket path at 104 bytes.
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

if (!process.env.LITHERMES_SUITE_TMPDIR) {
  const suite = fs.mkdtempSync(path.join(os.tmpdir(), "lhs-"));
  process.env.TMPDIR = suite;
  process.env.TEMP = suite;
  process.env.TMP = suite;
  process.env.LITHERMES_SUITE_TMPDIR = suite;
  process.on("exit", () => fs.rmSync(suite, { recursive: true, force: true }));
}
