"use strict";

// `lithermes config`: the installer's face of the one settings store. The keys, choices and defaults come from
// assets/lithermes-plugin/settings-keys.json, which the plugin's `hermes lithermes config` (settings_cmd.py) reads
// too, and every value lives in the file its feature already reads: lithermes/config.json, tui-card.json,
// park-ping.json, auto-handoff.json, the profile's SOUL.md block, and Hermes' own config.yaml for the bell.
// A bare `config` writes nothing; a wrong key or value exits 64 and writes nothing.
const fs = require("node:fs");
const path = require("node:path");
const { writeFileAtomic } = require("./files");
const { readConfig, readBellOnCompleteConfig, setBellOnCompleteConfig, writeConfig } = require("./config");
const { readSettings: readTuiCardSettings, syncTuiCard, applyCaps } = require("./tuiCard");
const { applyGlobalAgentFile } = require("./agentFile");
const { parseDocument } = require("yaml");

const SPEC = Object.freeze(JSON.parse(fs.readFileSync(path.join(__dirname, "..", "..", "assets", "lithermes-plugin", "settings-keys.json"), "utf8")));
const SETTING_KEYS = Object.freeze(Object.keys(SPEC));
const PERMISSION_MODES = Object.freeze([...SPEC.permissionMode.choices]);
const PERMISSION_HINTS = Object.freeze({
  safe: "Hermes asks before each dangerous command (plain `hermes`)",
  balanced: "`hermes approvals suggest` proposes allowlist entries from your own past approvals; you pick them",
  yolo: "start Hermes with `hermes --yolo`",
});
const OFF_WORDS = new Set(["0", "off", "false", "no"]);
const ON_WORDS = new Set(["1", "on", "true", "yes"]);

const stateFile = (home, name) => path.join(home, "lithermes", name);

function readJson(file) {
  try {
    const stat = fs.lstatSync(file);
    if (!stat.isFile() || stat.size > 4096) return {};
    const parsed = JSON.parse(fs.readFileSync(file, "utf8"));
    return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
  } catch {
    return {};
  }
}

function writeJson(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const stat = fs.lstatSync(file, { throwIfNoEntry: false });
  if (stat && !stat.isFile()) throw usage(`${file} is not a regular file; nothing written.`, 1);
  const sorted = {};
  for (const key of Object.keys(data).sort()) sorted[key] = data[key];
  writeFileAtomic(file, `${JSON.stringify(sorted)}\n`, "utf8");
}

const readProductConfig = (home) => readJson(stateFile(home, "config.json"));
const writeProductConfig = (home, updates) => writeJson(stateFile(home, "config.json"), { ...readProductConfig(home), ...updates });

function usage(message, exitCode = 64) {
  const error = new Error(message);
  error.exitCode = exitCode;
  return error;
}

function current(home, key, env = process.env) {
  const spec = SPEC[key];
  if (spec.file === "tui-card.json") {
    const card = readTuiCardSettings(home);
    return key === "look" ? card.mode || "on" : card.glyphs || "auto";
  }
  if (key === "notice") {
    const raw = String(env[spec.env] || "").trim().toLowerCase();
    if (OFF_WORDS.has(raw) || ON_WORDS.has(raw)) return ON_WORDS.has(raw) ? "on" : "off";
    const saved = readJson(stateFile(home, "park-ping.json")).enabled;
    return typeof saved === "boolean" ? (saved ? "on" : "off") : "on";
  }
  if (key === "autoHandoff") {
    const saved = readJson(stateFile(home, "auto-handoff.json"));
    return saved.enabled === true && Number.isInteger(saved.percent) && saved.percent >= 1 && saved.percent <= 99 ? String(saved.percent) : "off";
  }
  if (key === "bell") return readBellOnCompleteConfig(readConfig(home)) === true ? "on" : "off";
  const raw = spec.env ? String(env[spec.env] || "").trim().toLowerCase() : "";
  if (spec.choices.includes(raw)) return raw;
  const stored = readProductConfig(home)[key];
  return spec.choices.includes(stored) ? stored : spec.default;
}

function row(home, key, env) {
  const spec = SPEC[key];
  if (spec.hostNo) return `${key.padEnd(14)} ${"-".padEnd(10)} (host-no: ${spec.hostNo})`;
  return `${key.padEnd(14)} ${current(home, key, env).padEnd(10)} (${spec.choices.join(", ")})`;
}

function formatConfigList(home, env = process.env) {
  return [
    ...SETTING_KEYS.map((key) => row(home, key, env)),
    "Change one: lithermes config <key> <value> (or hermes lithermes config <key> <value>). It applies from your next message (look and glyphs: within a second in a running TUI).",
  ].join("\n");
}

const shout = (key) => key.replace(/[A-Z]/g, (ch) => `_${ch}`).toUpperCase();

function valid(key, value) {
  if (key === "autoHandoff" && value !== "off") return /^[0-9]{1,2}$/.test(value) && Number(value) >= 1 && Number(value) <= 99;
  return SPEC[key].choices.includes(value);
}

function store(home, key, value) {
  const spec = SPEC[key];
  if (key === "look") {
    syncTuiCard(home, value);
    return ["A running `hermes --tui` picks this up within a second."];
  }
  if (key === "glyphs") {
    applyCaps(value, home);
    return ["A running `hermes --tui` picks this up within a second."];
  }
  if (key === "notice") {
    writeJson(stateFile(home, "park-ping.json"), { enabled: value === "on", updated: new Date().toISOString() });
    return [];
  }
  if (key === "autoHandoff") {
    const saved = readJson(stateFile(home, "auto-handoff.json"));
    const keep = Number.isInteger(saved.percent) ? saved.percent : null;
    writeJson(stateFile(home, "auto-handoff.json"), {
      enabled: value !== "off", percent: value === "off" ? keep : Number(value), save: saved.save !== false, updated: new Date().toISOString(),
    });
    return [];
  }
  if (key === "agentFile") {
    const result = applyGlobalAgentFile(home, value);
    if (!result.ok) throw usage(result.line, 1);
    writeProductConfig(home, { agentFile: value });
    return result.line.split("\n").slice(1);
  }
  if (key === "bell") {
    const text = readConfig(home);
    const now = readBellOnCompleteConfig(text);
    if (value === "off") {
      if (now === true) throw usage("BELL: LitHermes only adds the bell; set display.bell_on_complete: false in Hermes config.yaml yourself. Nothing written.", 1);
      return [];
    }
    if (now === true) return [];
    const after = setBellOnCompleteConfig(text);
    if (!after) throw usage("BELL: Hermes config.yaml has a shape LitHermes does not edit; add display.bell_on_complete: true yourself. Nothing written.", 1);
    writeConfig(home, after);
    return ["Hermes rings the terminal bell when a turn finishes (display.bell_on_complete: true)."];
  }
  if (spec.file !== "config.json") throw usage(`${key}: not settable here.`);
  writeProductConfig(home, { [key]: value });
  if (key === "permissionMode") return [`Hermes takes this per run; LitHermes writes no Hermes setting: ${PERMISSION_HINTS[value]}.`];
  return [];
}

// Lines to print for `config [key [value]]`; throws an error carrying exitCode on a refusal.
function runConfig(home, positionals, env = process.env) {
  const [key, raw] = positionals;
  if (key === undefined) return formatConfigList(home, env).split("\n");
  if (!SPEC[key]) throw usage(`Unknown key '${key}'. Keys: ${SETTING_KEYS.join(", ")}.`);
  if (raw === undefined) return [row(home, key, env)];
  if (SPEC[key].hostNo) throw usage(`${key}: host-no: ${SPEC[key].hostNo}. Nothing written.`);
  const value = String(raw).trim().toLowerCase();
  if (!valid(key, value)) throw usage(`${key} takes one of: ${SPEC[key].choices.join(", ")}. Nothing written.`);
  const shown = key === "autoHandoff" && value !== "off" ? String(Number(value)) : value;
  const extra = store(home, key, shown);
  const lines = [`${shout(key)}: ${shown}`, ...extra];
  if (SPEC[key].env && String(env[SPEC[key].env] || "").trim()) lines.push(`${SPEC[key].env} is set in your environment and wins until you unset it.`);
  return lines;
}

// The dial and the --auto-handoff flag take "off" or a whole number from 1 to 99 (a trailing % is allowed).
// Returns "off", the number, or null for anything else.
function parseAutoHandoff(text) {
  const word = String(text ?? "").trim().toLowerCase().replace(/%$/, "");
  if (word === "off") return "off";
  return /^[0-9]{1,2}$/.test(word) && Number(word) >= 1 ? Number(word) : null;
}

// Where Hermes starts its own compaction, as a percent of the window, from config.yaml: compression.threshold
// (a ratio), 50 when none is written. null when it cannot be said: compression off, per-model thresholds, a token
// cap, or a file that does not parse. The plugin's doctor reads the live window and compares exactly.
function hostCompactionPercent(home) {
  try {
    const document = parseDocument(readConfig(home), { strict: true, uniqueKeys: true });
    if (document.errors.length) return null;
    const compression = document.get("compression");
    if (compression === undefined || compression === null) return 50;
    if (!compression || typeof compression.get !== "function") return null;
    if (compression.get("enabled") === false || compression.get("model_thresholds") != null || compression.get("threshold_tokens") != null) return null;
    const ratio = compression.get("threshold");
    if (ratio === undefined || ratio === null) return 50;
    return typeof ratio === "number" && ratio > 0 && ratio <= 1 ? Math.round(ratio * 100) : null;
  } catch {
    return null;
  }
}

// The installer's write for the dial and the flag: the same file and the same shape `config autoHandoff` writes.
// An answer that equals what is in force writes nothing, so Enter on an untouched dial changes nothing.
function setAutoHandoff(home, value) {
  const shown = value === "off" ? "off" : String(value);
  if (current(home, "autoHandoff") === shown) return false;
  store(home, "autoHandoff", shown);
  return true;
}

// The permission mode an install records: only an explicit --permission-mode or --yolo is a pick. An environment
// variable is not, and a re-install without a flag keeps what was stored.
function resolveInstallPermissionMode(flags = {}) {
  if (flags["permission-mode"] !== undefined && flags.yolo) throw usage("Pick one: --permission-mode MODE or --yolo, not both.");
  const picked = flags["permission-mode"] !== undefined ? String(flags["permission-mode"]).trim().toLowerCase() : flags.yolo ? "yolo" : null;
  if (picked === null) return { explicit: false, mode: null };
  if (!PERMISSION_MODES.includes(picked)) throw usage(`--permission-mode takes one of: ${PERMISSION_MODES.join(", ")}, not '${picked}'. Nothing installed.`);
  return { explicit: true, mode: picked };
}

function permissionLine(mode) {
  return `PERMISSION_MODE: ${mode} (${PERMISSION_HINTS[mode]})`;
}

module.exports = {
  PERMISSION_HINTS,
  PERMISSION_MODES,
  SETTING_KEYS,
  SPEC,
  current,
  formatConfigList,
  hostCompactionPercent,
  parseAutoHandoff,
  permissionLine,
  readProductConfig,
  resolveInstallPermissionMode,
  runConfig,
  setAutoHandoff,
  writeProductConfig,
};
