"use strict";

// The LitHermes block in a memory file: the project's AGENTS.md (`lithermes agent-file project`) or the profile's
// SOUL.md (`lithermes config agentFile on|off`). The block text is assets/lithermes-plugin/agent-block.md, which the
// plugin's agent_block.py reads too, and both place and remove it the same way, so either CLI writes the same bytes.
// Text outside the markers is never changed; a linked, non-regular or non-UTF-8 file is left as it is; SOUL.md is
// never created, because Hermes reads it as the agent's identity.
const fs = require("node:fs");
const path = require("node:path");
const { writeFileAtomic } = require("./files");

const BEGIN = "<!-- lithermes:begin -->";
const END = "<!-- lithermes:end -->";
const BLOCK = fs.readFileSync(path.join(__dirname, "..", "..", "assets", "lithermes-plugin", "agent-block.md"), "utf8").replace(/\n+$/, "");
const MAX_BYTES = 1_000_000;

function read(file) {
  const stat = fs.lstatSync(file, { throwIfNoEntry: false });
  if (!stat) return { text: "", absent: true };
  if (stat.isSymbolicLink()) return { why: "a link" };
  if (!stat.isFile()) return { why: "not a regular file" };
  if (stat.size > MAX_BYTES) return { why: "too large" };
  try {
    return { text: new TextDecoder("utf-8", { fatal: true }).decode(fs.readFileSync(file)), absent: false };
  } catch {
    return { why: "not UTF-8" };
  }
}

function span(text) {
  const start = text.indexOf(BEGIN);
  const endAt = start === -1 ? -1 : text.indexOf(END, start + 1);
  if (start === -1 || endAt === -1) return null;
  let end = endAt + END.length;
  if (text[end] === "\n") end += 1;
  return [start, end];
}

function withBlock(text) {
  const found = span(text);
  if (found) return `${text.slice(0, found[0])}${BLOCK}\n${text.slice(found[1])}`;
  let body = text;
  if (body && !body.endsWith("\n")) body += "\n";
  return `${body}${body ? "\n" : ""}${BLOCK}\n`;
}

function withoutBlock(text) {
  const found = span(text);
  if (!found) return text;
  let head = text.slice(0, found[0]);
  if (head.endsWith("\n\n")) head = head.slice(0, -1);
  return head + text.slice(found[1]);
}

// "written" | "removed" | "unchanged" | "absent" | "left: <why>"
function apply(file, on, { create }) {
  const current = read(file);
  if (current.why) return `left: ${current.why}`;
  if (current.absent) {
    if (!on) return "unchanged";
    if (!create) return "absent";
  }
  const wanted = on ? withBlock(current.text) : withoutBlock(current.text);
  if (wanted === current.text) return "unchanged";
  fs.mkdirSync(path.dirname(file), { recursive: true });
  writeFileAtomic(file, wanted, "utf8");
  return on ? "written" : "removed";
}

function writeProjectAgentFile(projectDir) {
  const file = path.join(path.resolve(projectDir || process.cwd()), "AGENTS.md");
  const status = apply(file, true, { create: true });
  if (status.startsWith("left")) return { ok: false, status, line: `AGENT_FILE: ${file} is ${status.slice(6)}; left as it is.` };
  if (status === "unchanged") return { ok: true, status, line: `AGENT_FILE: project block in ${file} unchanged.` };
  return { ok: true, status, line: `AGENT_FILE: project block written to ${file}; text outside the markers is untouched.` };
}

function applyGlobalAgentFile(hermesHome, value) {
  const file = path.join(hermesHome, "SOUL.md");
  const status = apply(file, value === "on", { create: false });
  if (status === "absent") {
    return { ok: false, status, line: `AGENT_FILE: ${file} does not exist; LitHermes does not create SOUL.md, because Hermes reads it as the agent's identity. Nothing written.` };
  }
  if (status.startsWith("left")) return { ok: false, status, line: `AGENT_FILE: ${file} is ${status.slice(6)}; left as it is. Nothing written.` };
  const detail = { written: `block written to ${file}`, removed: `block removed from ${file}`, unchanged: `${file} already as asked` }[status];
  return { ok: true, status, line: `AGENT_FILE: ${value}\n${detail}` };
}

module.exports = { BEGIN, BLOCK, END, applyGlobalAgentFile, withBlock, withoutBlock, writeProjectAgentFile };
