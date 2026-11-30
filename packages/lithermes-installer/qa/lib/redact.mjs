// Redaction for everything `qa/host-qa.mjs` saves as evidence: screens, proofs, copied plugin state and HUD captures.
// Home paths, token-shaped strings, e-mail addresses, UUIDs (the provider's team and account ids) and Hermes session
// ids are replaced. A session id becomes a stable pseudonym, so a saved proof still matches its own events.

import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const pseudonym = (value) => `session-${crypto.createHash("sha256").update(value).digest("hex").slice(0, 8)}`;

const TOKENS = [
  /\bsk-[A-Za-z0-9_-]{16,}/g,
  /\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}/g,
  /\bgithub_pat_[A-Za-z0-9_]{20,}/g,
  /\bxox[abprs]-[A-Za-z0-9-]{10,}/g,
  /\bAKIA[0-9A-Z]{16}\b/g,
  /\bnpm_[A-Za-z0-9]{30,}/g,
  /\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}/g,
  /\bBearer\s+[A-Za-z0-9._~+/=-]{12,}/gi,
];

export function redact(text, { home = os.homedir() } = {}) {
  let out = String(text);
  if (home && home.length > 1) out = out.split(home).join("~");
  out = out.replace(/\/Users\/[^/\s"'`]+/g, "~").replace(/\/home\/[^/\s"'`]+/g, "~");
  for (const pattern of TOKENS) out = out.replace(pattern, "<redacted-token>");
  out = out.replace(/\b(api[_-]?key|token|secret|password|passwd|authorization)(["']?\s*[:=]\s*["']?)[^\s"',}]{4,}/gi, "$1$2<redacted>");
  out = out.replace(/[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63})+/g, "<email>");
  out = out.replace(/\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b/gi, "<uuid>");
  out = out.replace(/\b(?:local-)?[0-9a-f]{64}\b/g, (id) => pseudonym(id));
  out = out.replace(/(Session:\s+)[0-9a-f]{8}\b/g, "$1<id>");
  return out;
}

export const MAX_TEXT_BYTES = 2 * 1024 * 1024;
const digest = (value) => crypto.createHash("sha256").update(value).digest("hex");

// Redacts a copied tree in place and returns what it could not keep. Nothing in the tree stays raw:
//   - a text file is rewritten redacted;
//   - a file over 2 MiB or with a NUL byte is replaced by a note holding its size and sha256;
//   - a symbolic link or any other non-regular entry is removed, never followed.
// Entry names that carry an id are renamed to the pseudonym; a name that is already taken gets a short hash suffix,
// so two names that redact to the same placeholder never collide. Any error is thrown to the caller, who must discard the copy.
export function redactTree(root, options) {
  const dropped = [];
  const entries = [];
  const note = (full, fields) => dropped.push({ path: path.relative(root, full), ...fields });
  const walk = (dir) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        walk(full);
        entries.push(full);
      } else if (entry.isFile()) {
        const buffer = fs.readFileSync(full);
        if (buffer.length > MAX_TEXT_BYTES || buffer.includes(0)) {
          const reason = buffer.length > MAX_TEXT_BYTES ? "over 2 MiB" : "binary (NUL byte)";
          fs.writeFileSync(full, `not kept: ${reason}; ${buffer.length} bytes; sha256 ${digest(buffer)}\n`);
          note(full, { reason, bytes: buffer.length, sha256: digest(buffer) });
        } else {
          const before = buffer.toString("utf8");
          const after = redact(before, options);
          if (after !== before) fs.writeFileSync(full, after);
        }
        entries.push(full);
      } else {
        fs.rmSync(full, { recursive: true, force: true });
        note(full, { reason: entry.isSymbolicLink() ? "symbolic link removed, not followed" : "not a regular file, removed" });
      }
    }
  };
  walk(root);
  const depth = (full) => full.split(path.sep).length;
  for (const full of entries.sort((a, b) => depth(b) - depth(a))) {
    const base = path.basename(full);
    let next = redact(base, options);
    if (next === base) continue;
    const dir = path.dirname(full);
    for (let n = 0; fs.existsSync(path.join(dir, next)); n += 1) next = `${redact(base, options)}-${digest(`${base}:${n}`).slice(0, 8)}`;
    fs.renameSync(full, path.join(dir, next));
  }
  return { dropped };
}
