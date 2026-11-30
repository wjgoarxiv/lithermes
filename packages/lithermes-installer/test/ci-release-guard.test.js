const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");

// The CI step "No release-command placeholder guard" greps ci.yml for release commands spelled in one piece.
// This runs the same scan with the same terms, read from the step itself, so a hit fails here before it fails there.
const ci = path.resolve(__dirname, "../../../.github/workflows/ci.yml");

function guardTerms(text) {
  const block = /terms=\(\n([\s\S]*?)\n\s*\)/.exec(text);
  assert.ok(block, "the guard step lists its terms in a bash array");
  return block[1]
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => [...line.matchAll(/"([^"]*)"/g)].map((piece) => piece[1]).join(""));
}

test("ci.yml names no release command in one piece, with the guard's own terms", () => {
  const text = fs.readFileSync(ci, "utf8");
  const terms = guardTerms(text);
  assert.equal(terms.length, 6, "the guard checks six terms");
  for (const term of terms) assert.ok(term.length > 4, `a term was read whole: ${term}`);
  for (const term of terms) assert.ok(!text.includes(term), `ci.yml spells a guarded term in one piece: ${term}`);
});

test("the QA script and its judge keep the guarded terms out of their own text too", () => {
  const text = fs.readFileSync(ci, "utf8");
  const terms = guardTerms(text);
  const qa = path.resolve(__dirname, "../qa");
  const files = [];
  const walk = (dir) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else files.push(full);
    }
  };
  walk(qa);
  assert.ok(files.length >= 5, "the scan found the QA files; a missing folder cannot pass it");
  for (const file of files) {
    const body = fs.readFileSync(file, "utf8");
    for (const term of terms) assert.ok(!body.includes(term), `${path.relative(qa, file)} spells a guarded term in one piece: ${term}`);
  }
});
