const fs = require("node:fs");
const path = require("node:path");
const readline = require("node:readline");
const { pathToFileURL } = require("node:url");
const { installLitHermes, assertNotOlder, previewModelRoute, previewUninstall, uninstallLitHermes } = require("./lib/install");
const { pickModelRoute, promptModelRouteSession, renderInstallBanner, routeFromConfig } = require("./lib/modelPrompt");
const { checkLitHermes, doctorLitHermes } = require("./lib/check");
const { cardTerminal, cardWidth, createCards } = require("./lib/cards");
const { INSTALL_STEPS, createSpinner, receiptSections, renderInstallReceipt, shouldUseSpinner, stepTarget } = require("./lib/spinner");
const { listHud, applyHud, clearHud, previewClearHud, previewHud, hudCard, pickAccent, promptAccent, resolveHome } = require("./lib/hud");
const { readSettings: readCardSettings, widgetPath, widgetSource } = require("./lib/tuiCard");
const { declineList, listSettings, look: lookAtList, putList, renewList, takeList } = require("./lib/ternList");
const { HELP_LINE, POINTER, agentGuide } = require("./lib/agentGuide");
const { addIconFont, planIconFont } = require("./lib/iconFont");
const { roundEndsLine, rules } = require("./lib/roundEnds");
const { supportsColor, findAccent } = require("./lib/skins");
const {
  readConfig,
  readBellOnCompleteConfig,
  setBellOnCompleteConfig,
  readDisplaySkinConfig,
  readOutputStyleConfig,
  setOutputStyleConfig,
  writeConfig,
} = require("./lib/config");
const { EXTENSION_ASK_PACK_LINE, EXTENSION_CLI, EXTENSION_IDS, FAMILY_WORDS, SHELF_URL, extensionsNoticeLines, leftoverPaths, removeNotice } = require("./lib/sessionNotices");
const { EXTENSION_FAMILIES, VERBS, declineOffer, extensionsSummary, offerCandidates, offerDeclined, runExtensions } = require("./lib/extensions");
const { writeProjectAgentFile } = require("./lib/agentFile");
const {
  PERMISSION_HINTS, PERMISSION_MODES, current: currentSetting, hostCompactionPercent, parseAutoHandoff, permissionLine,
  resolveInstallPermissionMode, runConfig, setAutoHandoff, writeProductConfig,
} = require("./lib/settings");
const { spawnSync } = require("node:child_process");
const {
  AUTO_UPDATE_GUARD_ENV,
  PACKAGE_NAME,
  compareStableSemver,
  fetchLatestVersion,
  runAutomaticUpdate,
  scheduleUpdateCheck,
  shouldAutoUpdate,
} = require("./lib/updateNotifier");

// Every option the CLI understands. A flag is a boolean switch unless it is listed in VALUE_FLAGS.
const VALUE_FLAGS = new Set([
  "hermes-home", "hermes-repo", "provider", "model", "effort", "child-provider", "child-model", "child-effort",
  "hud", "style", "glyphs", "installed-version", "from", "family", "older-than", "permission-mode", "dir", "auto-handoff",
]);

// What each command accepts, and how help shows it. A command refuses anything not listed here.
const HOME = { "hermes-home": "PATH" };
const COMMAND_SPECS = {
  install: {
    usage: "install",
    positionals: [0, 0],
    flags: {
      yes: "", "dry-run": "", offline: "", json: "", force: "", "allow-downgrade": "", "reconfigure-model": "",
      provider: "ID", model: "ID", effort: "LEVEL", "child-provider": "ID", "child-model": "ID", "child-effort": "LEVEL",
      spinner: "", "no-spinner": "", hud: "<accent>", "no-hud": "", style: "ID", "no-style": "", bell: "", "no-bell": "",
      agent: "", "permission-mode": "MODE", yolo: "", "auto-handoff": "PERCENT|off",
      "patch-installed-hermes": "", "no-patch-installed-hermes": "", "no-auto-update": "", ...HOME, "hermes-repo": "PATH",
    },
    // Accepted, never listed: install lines of earlier releases carry them. The font comes with every install now,
    // so --round is a no-op, and auto is the only caps choice, so --glyphs takes that word and nothing else.
    quiet: ["round", "glyphs"],
  },
  check: {
    usage: "check",
    positionals: [0, 0],
    flags: { offline: "", "gateway-offline": "", json: "", "no-auto-update": "", ...HOME, "hermes-repo": "PATH" },
  },
  doctor: {
    usage: "doctor",
    positionals: [0, 0],
    flags: { offline: "", json: "", "no-auto-update": "", ...HOME, "hermes-repo": "PATH" },
  },
  update: {
    usage: "update",
    positionals: [0, 0],
    flags: { yes: "", "dry-run": "", "no-auto-update": "", ...HOME, "hermes-repo": "PATH" },
    note: "(checks npm now; installs the newest version with your saved choices)",
  },
  uninstall: {
    usage: "uninstall",
    positionals: [0, 0],
    flags: { yes: "", "dry-run": "", "rollback-patches": "", offline: "", "no-auto-update": "", ...HOME, "hermes-repo": "PATH" },
  },
  path: {
    usage: "path",
    positionals: [0, 0],
    flags: { ...HOME },
    note: "(prints the installed plugin folder; refuses when not installed)",
  },
  run: {
    usage: "run [--dry-run] [--hermes-home PATH] -- <hermes args...>",
    positionals: [0, Infinity],
    flags: { "dry-run": "", ...HOME },
    note: "(starts hermes with the given arguments after the install; --dry-run only prints the command)",
  },
  hud: {
    usage: "hud [<accent>|off|card [on|still|off]]",
    positionals: [0, 2],
    flags: { list: "", "dry-run": "", ...HOME },
    note: "(Hermes HUD skin accents and the TUI goal card)",
  },
  tern: {
    usage: "tern [on|off]",
    positionals: [0, 1],
    flags: { "dry-run": "", ...HOME },
    note: "(the list of `hermes --tui` chats in the sidebar of the Tern terminal)",
  },
  extensions: {
    usage: "extensions list|check|install|update|remove|prune-backups|prune-versions [<id>...]",
    positionals: [1, Infinity],
    actions: VERBS,
    flags: {
      json: "", from: "PATH", family: "NAME", all: "", yes: "", "dry-run": "", "allow-shadow": "", "older-than": "DAYS", ...HOME,
    },
    note: "(LitFamily extensions in the profile's skills/; writes only with --yes)",
  },
  config: {
    usage: "config [<key> [<value>]]",
    positionals: [0, 2],
    flags: { ...HOME },
    note: "(lists every LitHermes setting; one key and value changes it)",
  },
  "agent-file": {
    usage: "agent-file project",
    positionals: [1, 1],
    actions: ["project"],
    flags: { dir: "PATH", ...HOME },
    note: "(write or refresh the marked LitHermes block in project AGENTS.md)",
  },
  version: { usage: "version", positionals: [0, 0], flags: {} },
  help: { usage: "help", positionals: [0, 1], flags: {}, hidden: true },
  // Private bridge for the installed plugin's automatic update; deliberately absent from help.
  "__auto-update": { usage: "__auto-update", positionals: [0, 0], flags: { ...HOME, "installed-version": "VERSION" }, hidden: true },
  // Private bridge for the plugin's session-start font step (detached, once a day); deliberately absent from help.
  "__icon-font": { usage: "__icon-font", positionals: [0, 0], flags: { ...HOME }, hidden: true },
};

const COMMAND_ALIASES = { "--version": "version", "-v": "version", "--help": "help", "-h": "help" };

class UsageError extends Error {
  constructor(message) {
    super(`${message}\nRun \`lithermes help\` for the options each command accepts.`);
    this.exitCode = 2;
  }
}

// A mistyped --dry-run value must never fall through to the real action.
class DryRunError extends Error {
  constructor(message) {
    super(message);
    this.exitCode = 64;
  }
}

function parseArgs(argv) {
  const flags = {};
  const positionals = [];
  const problems = [];
  let helpRequested = false;
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--") {
      positionals.push(...argv.slice(i + 1));
      break;
    }
    if (positionals.length === 0 && COMMAND_ALIASES[item]) {
      positionals.push(COMMAND_ALIASES[item]);
      continue;
    }
    if (item === "--help" || item === "-h") {
      helpRequested = true;
      continue;
    }
    if (!item.startsWith("-") || item === "-") {
      positionals.push(item);
      continue;
    }
    if (!item.startsWith("--")) {
      problems.push(`unknown option '${item}'`);
      continue;
    }
    const equals = item.indexOf("=");
    const key = equals === -1 ? item.slice(2) : item.slice(2, equals);
    const inline = equals === -1 ? undefined : item.slice(equals + 1);
    if (VALUE_FLAGS.has(key)) {
      const value = inline ?? argv[i + 1];
      if (value === undefined || value === "" || (inline === undefined && value.startsWith("-"))) {
        problems.push(`option '--${key}' needs a value`);
        continue;
      }
      flags[key] = value;
      if (inline === undefined) i += 1;
      continue;
    }
    if (key === "dry-run" && inline !== undefined) {
      const word = inline.toLowerCase();
      if (word === "true" || word === "1" || word === "yes") flags[key] = true;
      else if (word !== "false") problems.push(`dry-run value '${inline}' is not supported`);
      continue;
    }
    if (inline === undefined || inline === "true") flags[key] = true;
    else if (inline !== "false") problems.push(`option '--${key}' expects true or false, not '${inline}'`);
  }
  return { command: positionals[0] || "help", flags, positionals, problems, helpRequested };
}

// Refuse before anything runs: unknown options, options another command owns, and stray words.
function validateArgs({ command, flags, positionals, problems }) {
  const dryRunProblem = problems.find((problem) => problem.startsWith("dry-run value "));
  if (dryRunProblem) {
    throw new DryRunError(`lithermes: ${dryRunProblem}; nothing was run. Use --dry-run, --dry-run=true, --dry-run=1, --dry-run=yes or --dry-run=false. Run \`lithermes help\` for the options each command accepts.`);
  }
  const spec = COMMAND_SPECS[command];
  if (!spec) throw new UsageError(`lithermes: unknown command '${command}'.`);
  const issues = [...problems];
  for (const key of Object.keys(flags)) {
    if (!Object.prototype.hasOwnProperty.call(spec.flags, key) && !(spec.quiet || []).includes(key)) issues.push(`unknown option '--${key}'`);
  }
  if (flags.glyphs !== undefined && flags.glyphs !== "auto") issues.push(`option '--glyphs' only accepts auto, not '${flags.glyphs}'`);
  if (flags["auto-handoff"] !== undefined && parseAutoHandoff(flags["auto-handoff"]) === null) {
    issues.push(`option '--auto-handoff' expects a whole number from 1 to 99 or off, not '${flags["auto-handoff"]}'`);
  }
  const extra = positionals.slice(1);
  const [min, max] = spec.positionals;
  if (extra.length > max) issues.push(`unexpected argument '${extra[max]}'`);
  else if (extra.length < min) issues.push(spec.actions ? `missing action (${spec.actions.join(" or ")})` : "missing argument");
  else if (spec.actions && !spec.actions.includes(extra[0])) issues.push(`unexpected argument '${extra[0]}' (expected ${spec.actions.join(" or ")})`);
  if (issues.length) throw new UsageError(`lithermes ${command}: ${issues.join("; ")}.`);
}

function helpText() {
  const lines = [HELP_LINE, "", "lithermes commands:"];
  for (const spec of Object.values(COMMAND_SPECS)) {
    if (spec.hidden) continue;
    const options = Object.entries(spec.flags).map(([key, value]) => `[--${key}${value ? ` ${value}` : ""}]`);
    const rows = [];
    let row = `  ${spec.usage}`;
    for (const option of options) {
      if (row.length + option.length + 1 > 100) {
        rows.push(row);
        row = `${" ".repeat(spec.usage.length + 2)} ${option}`;
      } else row += ` ${option}`;
    }
    rows.push(spec.note && row.length + spec.note.length < 100 && !spec.note.includes("MIT") ? `${row}   ${spec.note}` : row);
    if (spec.note && spec.note.includes("MIT")) rows.push(`  ${spec.note}`);
    lines.push(...rows);
  }
  lines.push("  --dry-run (or --dry-run=true, --dry-run=1 or --dry-run=yes) shows what a command would change and changes nothing; --dry-run=false runs it normally; any other value stops the command.");
  return lines.join("\n");
}

function packageVersion() {
  const pkg = require(path.join(__dirname, "..", "package.json"));
  // Print the command/brand name (the bin), not the npm package name — the
  // command is `lithermes` even though the npm package is named `@litfamily/lithermes`.
  const brand = Object.keys(pkg.bin || {})[0] || pkg.name;
  return `${brand} ${pkg.version}`;
}

function printCommandBanner(command, flags, runtime = {}) {
  // Keep machine-oriented routes byte-stable: their stdout is consumed as a
  // version line or JSON receipt rather than a human-facing command report.
  if (flags.json || command === "version" || command === "__auto-update" || command === "__icon-font" || command === "path" || command === "run") return;
  const env = runtime.env || process.env;
  const streams = runtime.streams || { stdout: process.stdout };
  const output = streams.stdout || process.stdout;
  const input = streams.stdin || process.stdin;
  const version = require(path.join(__dirname, "..", "package.json")).version;
  const rows = renderInstallBanner({
    version, env, stream: output,
    over: command === "install" && cardTerminal({ input, output, env, flags }) ? cardWidth(output.columns || 80) : 0,
    color: !flags.yes && !flags["dry-run"] && supportsColor({ stream: output, env }),
  }).split("\n");
  const person = (runtime.isInteractive ?? Boolean(input.isTTY && output.isTTY)) && !("CI" in env);
  // Under the first line of the plain banner; a drawn mark stays whole.
  if (!person && (command === "install" || command === "help")) rows.splice(rows.length === 2 ? 1 : rows.length, 0, POINTER);
  output.write(`${rows.join("\n")}\n`);
}

function scheduleUpdateSafely(command, flags, runtime = {}) {
  try {
    const pkg = require(path.join(__dirname, "..", "package.json"));
    const schedule = runtime.scheduleUpdateCheck || scheduleUpdateCheck;
    schedule({ command, flags, currentVersion: pkg.version });
  } catch {
    // Update advice must never change command output or exit behavior.
  }
}

async function runLifecycleUpdateSafely(command, flags, runtime = {}) {
  try {
    const pkg = require(path.join(__dirname, "..", "package.json"));
    const hermesHome = resolveHome(flags);
    const gate = runtime.shouldAutoUpdate || shouldAutoUpdate;
    const eligible = gate({
      trigger: "cli",
      command,
      flags,
      env: runtime.env || process.env,
      streams: runtime.streams || { stdin: process.stdin, stdout: process.stdout, stderr: process.stderr },
      hermesHome,
      existsSync: runtime.existsSync,
      isNodeRuntime: runtime.isNodeRuntime,
      isInteractive: runtime.isInteractive,
    });
    if (!eligible) return { status: "skipped", reason: "ineligible" };
    const update = runtime.runAutomaticUpdate || runAutomaticUpdate;
    return await update({
      currentVersion: pkg.version,
      hermesHome,
      env: runtime.env || process.env,
      now: runtime.now,
      fetchLatestVersionFn: runtime.fetchLatestVersionFn,
      spawnSync: runtime.spawnSync,
      doctor: runtime.doctor,
      timeoutMs: runtime.timeoutMs,
    });
  } catch {
    // An update failure is fail-open for the requested management command. The
    // transaction function itself records a redacted receipt when it got far
    // enough to mutate a profile.
    return { status: "failed", reason: "automatic-update-error" };
  }
}

// Interactive model-route selection (installer choice contract). Runs only on
// a real TTY without --yes, and presents the current route as the defaults for
// both fresh and already-configured homes. Returns "chosen" when the prompts
// ran and the user confirmed via the summary card, "aborted" on a refused card,
// and null when the prompts do not apply. Consent is granted ONLY by that
// explicit Enter: fallback and unsafe-stop previews leave the --yes gate
// untouched.
async function maybePromptModelRoute(flags, runtime = {}, cards = null) {
  if (flags.yes || flags["dry-run"] || flags.json) return null;
  const env = runtime.env || process.env;
  const streams = runtime.streams || { stdin: process.stdin, stdout: process.stdout };
  const input = streams.stdin || process.stdin;
  const output = streams.stdout || process.stdout;
  const interactive = runtime.isInteractive ?? Boolean(input.isTTY && output.isTTY);
  if (!interactive || "CI" in env) return null;
  let preview;
  try {
    preview = previewModelRoute(flags);
  } catch {
    return null;
  }
  if (preview.action !== "write" && preview.action !== "preserve") return null;
  const currentRoute = routeFromConfig(readConfig(resolveHome(flags)));
  if (cards) cards.note(`Installs into ${resolveHome(flags)}. Nothing is written before you confirm the model route.`);
  const { confirmed, route } = cards
    ? await pickModelRoute({ ui: cards, configPath: preview.configPath, env, preset: currentRoute })
    : await promptModelRouteSession({
      configPath: preview.configPath,
      env,
      input,
      output,
      preset: currentRoute,
    });
  if (!confirmed) return "aborted";
  const routeChanged = ["provider", "model", "effort", "childProvider", "childModel", "childEffort"]
    .some((key) => route[key] !== currentRoute[key]);
  if (preview.action === "preserve" && routeChanged) flags["reconfigure-model"] = true;
  flags.provider = route.provider;
  flags.model = route.model;
  flags.effort = route.effort;
  flags["child-provider"] = route.childProvider;
  flags["child-model"] = route.childModel;
  flags["child-effort"] = route.childEffort;
  flags.yes = true;
  return "chosen";
}

const STYLE_MENU = [
  { id: "asd-ste100",    label: "ASD-STE100 (English)" },
  { id: "asd-ste100-ko", label: "ASD-STE100 (한국어)" },
  { id: "eli5",          label: "ELI5 (English)" },
  { id: "eli5-ko",       label: "ELI5 (한국어)" },
];

const logLine = (label, text) => console.log(text);

async function maybePickOutputStyle(flags, { prompt = false, cards = null, report = logLine } = {}) {
  if (flags["dry-run"]) return;
  const home = resolveHome(flags);
  const current = readOutputStyleConfig(readConfig(home));
  let chosen = null;
  if (typeof flags.style === "string" && flags.style.trim()) {
    const styleId = flags.style.trim();
    if (!STYLE_MENU.some((s) => s.id === styleId)) {
      console.error(`Output style: unknown id '${styleId}'; skipping (valid: ${STYLE_MENU.map((s) => s.id).join(", ")}).`);
      return;
    }
    chosen = styleId;
  } else if (flags["no-style"] || !prompt) {
    return;
  } else if (cards) {
    const index = await cards.pick({
      title: "Output style",
      note: "Sets how Hermes words its replies; None keeps the style you use now.",
      choices: [
        { label: "None / keep current", detail: current ? `now ${current}` : "", folded: "kept as it is" },
        ...STYLE_MENU.map(({ id, label }) => ({ label, detail: id })),
      ],
      ctrlCSkips: supportsColor(),
    });
    chosen = index ? STYLE_MENU[index - 1].id : null;
  } else {
    chosen = await (new Promise((resolve) => {
      process.stdout.write("Choose an output style:\n");
      process.stdout.write(`   0. None / keep current${current ? ` (${current})` : ""}\n`);
      STYLE_MENU.forEach((s, i) => process.stdout.write(`   ${i + 1}. ${s.label}\n`));
      const rl = readline.createInterface({ input: process.stdin, output: process.stdout, terminal: supportsColor() });
      rl.on("close", () => resolve(null));
      rl.question("Pick 0-4 (Enter to skip): ", (answer) => {
        const trimmed = answer.trim();
        const num = parseInt(trimmed, 10);
        if (!trimmed || trimmed === "0" || Number.isNaN(num)) { resolve(null); }
        else if (num >= 1 && num <= STYLE_MENU.length) { resolve(STYLE_MENU[num - 1].id); }
        else { resolve(null); }
        rl.close();
      });
    }));
  }
  if (chosen) {
    const before = readConfig(home);
    const after = setOutputStyleConfig(before, chosen);
    if (after !== before) writeConfig(home, after);
    report("Output style", `Output style set to '${chosen}'.`);
  }
}

// A HUD accent is set by --hud or by an answer to the question; --yes picks none.
async function maybePickHudAccent(flags, runtime = {}, { promptForAccent = false, cards = null, report = logLine } = {}) {
  if (flags["dry-run"]) return;
  let entry = null;
  if (typeof flags.hud === "string" && flags.hud.trim()) {
    entry = findAccent(flags.hud);
    if (!entry) {
      console.error(`HUD: unknown accent '${flags.hud}'; skipping (run \`lithermes hud --list\`).`);
      return;
    }
  } else if (flags["no-hud"]) {
    return;
  } else if (promptForAccent) {
    const streams = runtime.streams || { stdin: process.stdin, stdout: process.stdout };
    const color = supportsColor({ stream: streams.stdout || process.stdout, env: runtime.env || process.env });
    const chosen = cards
      ? await pickAccent({ ui: cards, current: readDisplaySkinConfig(readConfig(resolveHome(flags))), ctrlCSkips: color })
      : await promptAccent({
        input: streams.stdin || process.stdin,
        output: streams.stdout || process.stdout,
        color,
      });
    if (chosen) {
      report("HUD accent", applyHud(chosen.accent, flags));
    }
    return;
  }
  if (entry) report("HUD accent", applyHud(entry.accent, flags));
}

// One yes/no at a terminal. Only a y or yes is a yes: Enter, anything else and the end of input are a no.
function askYesNo(question, input, output) {
  return new Promise((resolve) => {
    const rl = readline.createInterface({ input, output, terminal: false });
    rl.on("close", () => resolve(false));
    rl.question(question, (answer) => {
      resolve(/^\s*y(es)?\s*$/i.test(answer));
      rl.close();
    });
  });
}

function terminalOf(runtime = {}) {
  const env = runtime.env || process.env;
  const streams = runtime.streams || { stdin: process.stdin, stdout: process.stdout };
  const input = streams.stdin || process.stdin;
  const output = streams.stdout || process.stdout;
  const interactive = (runtime.isInteractive ?? Boolean(input.isTTY && output.isTTY)) && !("CI" in env);
  return { env, input, output, interactive };
}

// C: the pack the end-of-install question would install, or null when none is asked (the answer was not
// invited, the run is not a person at a terminal, a no was remembered, or nothing is left to install). The
// product's own --yes never reaches here as consent: `prompt` is true only where the install asked its other questions.
function extensionOfferPlan(flags, runtime = {}, prompt = false) {
  if (!prompt || flags["dry-run"] || flags.json || flags.offline) return null;
  const { env, interactive } = terminalOf(runtime);
  if (!interactive) return null;
  const home = resolveHome(flags);
  if (offerDeclined(home)) return null;
  // A profile folder that is not there yet (the first install) holds no extension, and the install is about to make it.
  if (!fs.existsSync(home)) return { home, ids: [...EXTENSION_IDS], skipped: [] };
  try {
    const plan = offerCandidates({ "hermes-home": home }, { env });
    return plan.ids.length ? plan : null;
  } catch {
    return null;
  }
}

// One y/N for the skill pack. Yes installs it; No or Enter installs nothing, says how to add it later and is
// remembered so the next install or update does not ask. A failed install shows the real error, is never reported
// installed and is not remembered as a no. Returns "installed", "declined", "failed" or null (not asked).
async function maybeOfferExtensions(flags, runtime = {}, { prompt = false, cards = null, report = logLine } = {}) {
  const plan = extensionOfferPlan(flags, runtime, prompt);
  if (!plan) return null;
  const { env, input, output } = terminalOf(runtime);
  const count = plan.ids.length;
  // Only the families that would be installed: a person who has the ten is asked about the 3D scenes alone.
  const makes = [...new Set(plan.ids.map((id) => FAMILY_WORDS[EXTENSION_FAMILIES[id]]))].join(", ");
  const only3d = plan.ids.every((id) => EXTENSION_FAMILIES[id] === "3dscenes");
  const question = `LitFamily extensions (optional): install ${count} ${count === 1 ? "skill that makes" : "skills that make"} files (${makes}) from ${SHELF_URL} into ${path.join(plan.home, "skills")}? Nothing of yours is moved or deleted.`;
  const left = plan.skipped.length ? `Left alone, a skill of that name is already there: ${plan.skipped.map(({ id }) => id).join(", ")}.` : "";
  let wanted;
  if (cards) {
    wanted = await cards.confirm({ title: "LitFamily extensions", note: [left, question].filter(Boolean).join(" ") });
  } else {
    if (left) console.log(left);
    wanted = await askYesNo(`${question} [y/N] `, input, output);
  }
  if (!wanted) {
    declineOffer(plan.home);
    report("LitFamily extensions", `Not installed. Add them later: ${only3d ? `run \`${EXTENSION_CLI} extensions install --family 3dscenes\`` : `ask Hermes for a deck, or run \`${EXTENSION_ASK_PACK_LINE}\``} (it asks first).`);
    return "declined";
  }
  const say = cards ? (text) => report("LitFamily extensions", text) : (text) => console.error(text);
  try {
    const installFlags = { "hermes-home": plan.home, yes: true, ...(typeof flags.from === "string" ? { from: flags.from } : {}) };
    const result = runExtensions("install", plan.ids, installFlags, { env });
    if (!result.ok) {
      say(`LitFamily extensions: not installed.\n${result.message}`);
      return "failed";
    }
    removeNotice(plan.home, "extensions");
    report("LitFamily extensions", result.message);
    return "installed";
  } catch (error) {
    say(`LitFamily extensions: not installed. ${error instanceof Error ? error.message : String(error)}\nTry again later with \`${only3d ? `${EXTENSION_CLI} extensions install --family 3dscenes` : EXTENSION_ASK_PACK_LINE}\`${only3d ? "." : ", or follow the manual lines in the lit-pptx skill."}`);
    return "failed";
  }
}

// Whether this run may ask about the list in Tern's sidebar; that a Tern is here is looked up only then.
function mayAskTernList(flags, runtime, prompt) {
  return prompt && !flags["dry-run"] && !flags.json && !flags.offline && terminalOf(runtime).interactive && !listSettings(resolveHome(flags)).list;
}

// One y/N for the list in Tern's sidebar, only where Tern is found. No or Enter writes nothing into Tern and is
// remembered. Where the answer is known already, an older own list is renewed instead and nothing is asked. A list of
// that name that is not ours stays, and that is said. Returns "installed", "declined", "failed" or null (not asked).
async function maybeOfferTernList(flags, runtime = {}, { prompt = false, cards = null, report = logLine, put = putList } = {}) {
  if (flags["dry-run"]) return null;
  const { env, input, output } = terminalOf(runtime);
  const home = resolveHome(flags);
  const say = (text) => report("List in Tern", cards ? text : `list in Tern: ${text}`);
  if (!mayAskTernList(flags, runtime, prompt)) {
    const line = renewList(home, env);
    if (line && !flags.json) say(line);
    return null;
  }
  const { state, why } = lookAtList(home, env);
  if (state === "kept") say(why);
  if (state === "none" || state === "kept") return null;
  const question = "Show the chats of `hermes --tui` as a list in Tern's sidebar? It adds a small plugin to Tern on this computer, and each chat keeps a small private file about itself while it runs.";
  const wanted = cards ? await cards.confirm({ title: "List in Tern", note: question }) : await askYesNo(`${question} [y/N] `, input, output);
  if (!wanted) {
    declineList(home);
    say("not added. Add it later with `lithermes tern on`.");
    return "declined";
  }
  const { ok, text } = put(home, env);
  if (text) say(`${text}. ${ok ? "Take it out with `lithermes tern off`." : "Try again with `lithermes tern on`."}`);
  return ok ? "installed" : "failed";
}

// `lithermes tern [on|off]`: how the list stands, put it in, take it out.
function runTern(word, flags, env) {
  if (word !== undefined && word !== "on" && word !== "off") throw new UsageError(`lithermes tern: unexpected argument '${word}' (expected on or off).`);
  const home = resolveHome(flags);
  const { state, why, terns } = lookAtList(home, env);
  const places = terns.filter((one) => one.state === "in" || one.state === "old").map(({ name }) => name).join(" and ");
  const cardOff = readCardSettings(home).mode === "off" || !fs.existsSync(widgetPath(home))
    ? "\nThe goal card is off or missing here, so the list stays empty: `lithermes hud card on`." : "";
  if (word === undefined) {
    return { ok: true, text: {
      none: "Tern was not found on this computer.",
      kept: `list in Tern: ${why}.`,
      out: "The list is not in Tern. `lithermes tern on` puts it in.",
      in: `The list is in the sidebar of ${places}.${why ? ` And ${why}.` : ""}${listSettings(home).list === "on" ? cardOff : " This Hermes home does not write to it: `lithermes tern on`."}`,
      old: `The list is in the sidebar of ${places}, but not everywhere in this version. \`lithermes tern on\` renews it.`,
    }[state] };
  }
  if (flags["dry-run"]) {
    const would = state === "kept" ? why : word === "on"
      ? { none: "Tern was not found on this computer", out: "would add it to the sidebar", old: "would renew it", in: "is in the sidebar" }[state]
      : state === "in" || state === "old" ? "would take it out" : "is not in Tern";
    return { ok: true, text: `list in Tern: ${would}. Nothing was changed.` };
  }
  const { ok, text } = word === "on" ? putList(home, env) : takeList(home, env);
  return { ok, text: `list in Tern: ${text}.${word === "on" && ok ? cardOff : ""}` };
}

// Hermes rings the terminal bell (plus a desktop notice) at the end of a turn
// when display.bell_on_complete is true; its default is off. The installer sets
// it only on --bell or a "y" to the interactive question, never changes a value
// the user already chose, and leaves config.yaml alone when the edit is not
// clean or the file changed while the question was open.
// C14: the permission mode is recorded only on the user's explicit pick: --permission-mode, --yolo, or a mode picked
// when an interactive install asks. Keep, Enter, an environment variable or --yes alone writes nothing. Hermes takes
// the mode per run, so the line names its flag; LitHermes writes no Hermes setting for it.
async function maybePickPermissionMode(flags, runtime = {}, { prompt = false, cards = null, report = logLine } = {}) {
  if (flags["dry-run"]) return;
  const say = flags.json ? () => {} : (text) => report("Permission mode", text);
  let picked = resolveInstallPermissionMode(flags).mode;
  if (!picked && prompt) {
    const env = runtime.env || process.env;
    const streams = runtime.streams || { stdin: process.stdin, stdout: process.stdout };
    const input = streams.stdin || process.stdin;
    const output = streams.stdout || process.stdout;
    const interactive = runtime.isInteractive ?? Boolean(input.isTTY && output.isTTY);
    if (!interactive || "CI" in env) return;
    const now = currentSetting(resolveHome(flags), "permissionMode", env);
    if (cards) {
      const index = await cards.pick({
        title: "Permission mode",
        note: "Stored for LitHermes; Hermes takes it per run. Keep changes nothing.",
        choices: [{ label: "Keep", detail: `now ${now}`, folded: "kept as it is" }, ...PERMISSION_MODES.map((mode) => ({ label: mode, detail: PERMISSION_HINTS[mode] }))],
      });
      picked = index ? PERMISSION_MODES[index - 1] : null;
    } else {
      picked = await new Promise((resolve) => {
        const rl = readline.createInterface({ input, output, terminal: false });
        rl.on("close", () => resolve(null));
        rl.question(`Permission mode: safe, balanced or yolo (Enter keeps ${now}): `, (answer) => {
          const word = answer.trim().toLowerCase();
          resolve(PERMISSION_MODES.includes(word) ? word : null);
          rl.close();
        });
      });
    }
  }
  if (!picked) return;
  writeProductConfig(resolveHome(flags), { permissionMode: picked });
  say(permissionLine(picked));
}

// The automatic handoff dial. The percent is a user-level default, stored in the profile's lithermes/auto-handoff.json,
// the file `lithermes config autoHandoff`, the hooks, the HUD and doctor already read. It is written only on an
// explicit pick: --auto-handoff, or the answer to the dial. Enter on an untouched dial, --yes, --json, --dry-run, CI
// and a pipe change nothing. The environment variable still wins over the file, and the receipt says so.
const HANDOFF_ENV = "LITHERMES_AUTO_HANDOFF";
const handoffLabel = (value) => (value === "off" ? "off" : `${value}%`);

function handoffFacts(home, env) {
  const now = currentSetting(home, "autoHandoff", env);
  const start = now === "off" ? null : Number(now);
  const host = hostCompactionPercent(home);
  // A percent that leaves Hermes room to act first: ten points under its own compaction, and 40 at most.
  const suggested = host === null ? 40 : Math.min(40, Math.floor((host - 10) / 5) * 5);
  const pinned = String(env[HANDOFF_ENV] || "").trim() ? ` ${HANDOFF_ENV} is set here and wins over this answer.` : "";
  return {
    start,
    host,
    about: `Hermes cannot be told to compact, so LIT writes the note and asks you to run /compact.${pinned}`,
    first: suggested >= 10 && start === null ? `${suggested} is a good start.` : "",
    over: (value) => (host !== null && value !== "off" && value >= host
      ? `Hermes compacts at about ${host}% of the window, so it compacts first and no note is written. Choose a lower percent.` : ""),
  };
}

async function maybePickAutoHandoff(flags, runtime = {}, { prompt = false, cards = null, report = logLine } = {}) {
  const named = typeof flags["auto-handoff"] === "string" ? parseAutoHandoff(flags["auto-handoff"]) : null;
  if (flags["dry-run"]) {
    if (named !== null) report("Auto handoff", `Auto handoff: would be set to ${handoffLabel(named)}`);
    return;
  }
  const home = resolveHome(flags);
  const env = runtime.env || process.env;
  let picked = named;
  if (picked === null && prompt) {
    const { input, output, interactive } = terminalOf(runtime);
    if (!interactive) return;
    const facts = handoffFacts(home, env);
    const intro = "When the chat fills up, LIT writes a handoff note so nothing is lost.";
    if (cards) {
      const answer = await cards.dial({
        title: "Auto handoff",
        note: `${intro} At how much context?`,
        about: facts.about,
        start: facts.start,
        watch: (value) => (facts.over(value) ? { text: facts.over(value), warn: true } : { text: value === "off" && facts.start === null ? facts.first : "" }),
      });
      picked = answer;
    } else {
      const shown = facts.start === null ? "off" : String(facts.start);
      picked = await new Promise((resolve) => {
        const rl = readline.createInterface({ input, output, terminal: false });
        rl.on("close", () => resolve(null));
        output.write(`${["Auto handoff", intro, facts.about, facts.first].filter(Boolean).join("\n")}\n`);
        rl.question(`At how much context? A percent from 1 to 99, or off [${shown}]: `, (answer) => {
          const word = answer.trim();
          const value = word === "" ? null : parseAutoHandoff(word);
          if (word !== "" && value === null) console.log(`Auto handoff: '${word.slice(0, 20)}' is not a percent from 1 to 99 or off; nothing changed.`);
          resolve(value);
          rl.close();
        });
      });
    }
  }
  if (picked === null) return;
  const say = flags.json ? () => {} : (text) => report("Auto handoff", cards ? text : `Auto handoff: ${text}`);
  try {
    setAutoHandoff(home, picked);
  } catch (error) {
    console.error(`Auto handoff: not saved (${error instanceof Error ? error.message : String(error)}). Set it later with \`lithermes config autoHandoff <percent|off>\`.`);
    return;
  }
  const { over } = handoffFacts(home, env);
  const lines = [handoffLabel(picked)];
  if (String(env[HANDOFF_ENV] || "").trim()) lines[0] += ` (${HANDOFF_ENV} is set here and wins until you unset it)`;
  if (over(picked)) lines.push(over(picked));
  say(lines.join("\n"));
}

async function maybeOfferBell(flags, runtime = {}, { prompt = false, cards = null, report = logLine } = {}) {
  if (flags["dry-run"] || flags["no-bell"]) return;
  const say = flags.json ? console.error : (text) => report("Finish bell", text);
  const home = resolveHome(flags);
  const before = readConfig(home);
  const current = readBellOnCompleteConfig(before);
  const byHand = "set display.bell_on_complete: true by hand in config.yaml to hear a bell when a turn finishes.";
  if (current === undefined) {
    if (flags.bell) console.error(`Finish bell: config.yaml does not parse; left unchanged. ${byHand}`);
    return;
  }
  if (current !== null) {
    if (flags.bell) say(`Finish bell: kept your display.bell_on_complete: ${current}.`);
    return;
  }
  let wanted = Boolean(flags.bell);
  if (!wanted && prompt) {
    const env = runtime.env || process.env;
    const streams = runtime.streams || { stdin: process.stdin, stdout: process.stdout };
    const input = streams.stdin || process.stdin;
    const output = streams.stdout || process.stdout;
    const interactive = runtime.isInteractive ?? Boolean(input.isTTY && output.isTTY);
    if (!interactive || "CI" in env) return;
    wanted = cards ? await cards.confirm({
      title: "Finish bell",
      note: "Rings the terminal bell when a Hermes turn finishes; No leaves that setting alone.",
    }) : await new Promise((resolve) => {
      const rl = readline.createInterface({ input, output, terminal: false });
      rl.on("close", () => resolve(false));
      rl.question("Ring the terminal bell when a Hermes turn finishes? [y/N] ", (answer) => {
        resolve(/^\s*y(es)?\s*$/i.test(answer));
        rl.close();
      });
    });
  }
  if (!wanted) return;
  const after = setBellOnCompleteConfig(before);
  if (after === null) {
    console.error(`Finish bell: config.yaml has a shape the installer will not edit; left unchanged. ${byHand}`);
    return;
  }
  if (readConfig(home) !== before) {
    console.error(`Finish bell: config.yaml changed while asking; left unchanged. ${byHand}`);
    return;
  }
  writeConfig(home, after);
  say("Finish bell on: Hermes rings the terminal when a turn finishes (display.bell_on_complete).");
}

// The icon font, then the line that closes the run. The font comes with every install and update on macOS and Linux,
// with no question, and only where no icon font is here; Windows draws the ends itself. The automatic update does not
// download (it is unseen and on a short clock): the next install or update, or the session-start step, covers it.
// Nothing here can fail an install that went through: a failed download is one line.
async function settleRoundEnds(flags, runtime = {}, report = logLine) {
  const home = resolveHome(flags);
  const env = runtime.env || process.env;
  const platform = runtime.platform || process.platform;
  const hasIconFont = runtime.hasIconFont || (await rules()).hasIconFont;
  const wanted = platform !== "win32" && !hasIconFont(env) && !(AUTO_UPDATE_GUARD_ENV in env);
  if (flags["dry-run"]) {
    if (wanted) report("Icon font", planIconFont({ env, platform, hasIconFont }));
    return null;
  }
  let fontWhy = null;
  if (wanted) {
    const font = await addIconFont({ home, env, platform, hasIconFont, pins: runtime.iconFontPins });
    fontWhy = font.why;
    report("Icon font", font.line);
  }
  return roundEndsLine({ home, env, stream: runtime.streams?.stdout || process.stdout, platform, fontWhy, hasIconFont: runtime.hasIconFont });
}

// The private bridge the session-start step runs, detached: add the font if none is here, say one line. Never fails.
async function runIconFontBridge(flags, runtime = {}) {
  const env = runtime.env || process.env;
  const hasIconFont = runtime.hasIconFont || (await rules()).hasIconFont;
  const platform = runtime.platform || process.platform;
  if (platform === "win32" || hasIconFont(env)) return;
  const font = await addIconFont({ home: resolveHome(flags), env, platform, hasIconFont, pins: runtime.iconFontPins });
  console.log(font.line);
}

// The cards for this run, or null where the plain prompts stay. The step pill counts the questions
// the flags and the config leave open: five for the model route, then skin, reply style, bell, permission mode and auto handoff.
async function installCards(flags, runtime = {}) {
  const env = runtime.env || process.env;
  const streams = runtime.streams || { stdin: process.stdin, stdout: process.stdout };
  const input = streams.stdin || process.stdin;
  const output = streams.stdout || process.stdout;
  if (!cardTerminal({ input, output, env, flags })) return null;
  const named = (key) => typeof flags[key] === "string" && Boolean(flags[key].trim());
  const asks = [
    !named("hud") && !flags["no-hud"],
    !named("style") && !flags["no-style"],
    !flags.bell && !flags["no-bell"] && readBellOnCompleteConfig(readConfig(resolveHome(flags))) === null,
    !named("permission-mode") && !flags.yolo,
    !named("auto-handoff"),
    Boolean(extensionOfferPlan(flags, runtime, true)),
    mayAskTernList(flags, runtime, true) && !["none", "kept"].includes(lookAtList(resolveHome(flags), env).state),
  ];
  // Round or square is the TUI card's own answer, so every surface agrees; asked once for the run.
  const { hasRoundCaps, isRich } = await import(pathToFileURL(widgetSource).href);
  const caps = isRich(env) && hasRoundCaps(env);
  return createCards({ input, output, env, caps, hint: POINTER, total: 5 + asks.filter(Boolean).length });
}

// The confirmed install with cards: the steps, the questions left, then one card with what was done.
async function installWithCards(flags, runtime, cards) {
  const { version } = require(path.join(__dirname, "..", "package.json"));
  const steps = cards.steps({ title: `Installing LitHermes ${version}`, names: INSTALL_STEPS, about: stepTarget });
  let result;
  try {
    result = installLitHermes({ ...flags, onProgress: steps.reach });
  } catch (error) {
    steps.fail();
    cards.summary({
      title: "INSTALL STOPPED",
      bad: true,
      sections: [{ head: "LitHermes install failed", rows: [
        ...(steps.stage() ? [{ label: "Stage", value: steps.stage(), tone: "bad" }] : []),
        { label: "Reason", value: error instanceof Error ? error.message : "Unexpected install error.", tone: "bad" },
        { label: "Safety", value: "No later install stages were run" },
        { label: "Next", value: "Resolve the reason above, then rerun `npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes`" },
      ] }],
    });
    throw error;
  }
  steps.finish();
  const answers = [];
  let ends = null;
  // The extensions line gives way to the question itself when the pack is offered below.
  const offering = Boolean(extensionOfferPlan(flags, runtime, true));
  const notice = result.noticeParts ? extensionsNoticeLines({ ...result.noticeParts, hint: !offering }).join("\n") : result.notice;
  const close = () => {
    cards.summary(receiptSections(result.message, answers, ends));
    if (notice) cards.notice(notice);
  };
  cards.onStop(close);
  const report = (label, text) => answers.push({ label, text });
  try {
    ends = await settleRoundEnds(flags, runtime, report);
    await maybePickHudAccent(flags, runtime, { promptForAccent: true, cards, report });
    await maybePickOutputStyle(flags, { prompt: true, cards, report });
    await maybeOfferBell(flags, runtime, { prompt: true, cards, report });
    await maybePickPermissionMode(flags, runtime, { prompt: true, cards, report });
    await maybePickAutoHandoff(flags, runtime, { prompt: true, cards, report });
    await maybeOfferExtensions(flags, runtime, { prompt: true, cards, report });
    await maybeOfferTernList(flags, runtime, { prompt: true, cards, report });
  } finally {
    close();
  }
}

// C13: `lithermes update` asks the npm registry now (no cache). A newer version is installed through npx with the
// saved choices (`install --yes` keeps them); the same version is reinstalled in place. A registry that cannot be
// reached changes nothing. --dry-run prints the line and runs nothing.
async function runUpdate(flags, runtime = {}) {
  const running = require(path.join(__dirname, "..", "package.json")).version;
  let latest;
  try {
    latest = await (runtime.fetchLatestVersion || fetchLatestVersion)();
  } catch (error) {
    console.error(`LitHermes update: the npm registry could not be reached (${error instanceof Error ? error.message : "error"}); nothing changed.`);
    process.exitCode = 1;
    return;
  }
  const home = resolveHome(flags);
  const passed = [
    "--yes", "--hermes-home", home,
    ...(flags["hermes-repo"] ? ["--hermes-repo", flags["hermes-repo"]] : []),
    ...(flags["no-auto-update"] ? ["--no-auto-update"] : []),
  ];
  if (compareStableSemver(latest, running) <= 0) {
    console.log(`LitHermes ${running} is the newest on npm (${latest}); ${flags["dry-run"] ? "an update would reinstall it with your saved choices" : "reinstalling it with your saved choices"}.`);
    if (!flags["dry-run"]) await main(["install", ...passed], { ...runtime, offerExtensions: !flags.yes });
    return;
  }
  const npx = process.platform === "win32" ? "npx.cmd" : "npx";
  const argv = ["--yes", "--package", `${PACKAGE_NAME}@${latest}`, "--", "lithermes", "install", ...passed];
  if (flags["dry-run"]) {
    console.log(`LitHermes ${latest} is on npm (this is ${running}). An update would run: ${npx} ${argv.join(" ")}`);
    return;
  }
  console.log(`LitHermes ${latest} is on npm (this is ${running}); installing it with your saved choices.`);
  // The newer copy installs with --yes, which is not consent to the pack; this process asks once it is done,
  // unless its own --yes says nobody is there to answer. Then the newer copy prints its one line instead.
  const result = (runtime.spawnSync || spawnSync)(npx, argv, {
    stdio: "inherit", shell: process.platform === "win32", env: { ...(runtime.env || process.env), ...(flags.yes ? {} : { LITHERMES_EXTENSION_OFFER: "parent" }) },
  });
  if (!result || result.status !== 0) {
    console.error(`LitHermes update: installing ${latest} failed; run \`lithermes doctor --offline\` to see the copy in place.`);
    process.exitCode = 1;
    return;
  }
  await maybeOfferExtensions(flags, runtime, { prompt: !flags.yes });
  // The newer copy puts its own list in; it renewed one that was there. Without a question there is nothing to do here.
  if (flags.yes || listSettings(home).list) return;
  await maybeOfferTernList(flags, runtime, { prompt: true, put: () => {
    const added = (runtime.spawnSync || spawnSync)(npx, [...argv.slice(0, 5), "tern", "on", "--hermes-home", home], {
      stdio: "inherit", shell: process.platform === "win32", env: runtime.env || process.env,
    });
    return added?.status === 0 ? { ok: true } : { ok: false, text: "not added" };
  } });
}

async function main(argv, runtime = {}) {
  const parsed = parseArgs(argv);
  const { command, flags, positionals } = parsed;
  if (flags.agent && (command === "install" || command === "help")) {
    process.stdout.write(`${agentGuide()}\n`);
    return;
  }
  if (parsed.helpRequested) {
    console.log(helpText());
    return;
  }
  validateArgs(parsed);
  printCommandBanner(command, flags, runtime);
  if (command === "version") {
    console.log(packageVersion());
    return;
  }
  if (command === "path" || command === "run") {
    const dest = path.join(resolveHome(flags), "plugins", "lithermes");
    const installLine = "Set it up with: npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes";
    const destStat = fs.lstatSync(dest, { throwIfNoEntry: false });
    const payloadStat = destStat?.isDirectory() && !destStat.isSymbolicLink()
      ? fs.lstatSync(path.join(dest, "plugin.yaml"), { throwIfNoEntry: false })
      : null;
    const installed = Boolean(payloadStat?.isFile() && !payloadStat.isSymbolicLink());
    if (command === "path") {
      if (!installed) {
        console.error(`LitHermes is not installed. ${installLine}`);
        process.exitCode = 1;
        return;
      }
      console.log(dest);
      return;
    }
    const hostArgs = positionals.slice(1);
    if (flags["dry-run"]) {
      console.log(["hermes", ...hostArgs].join(" "));
      return;
    }
    if (!installed) {
      console.error(`LitHermes is not installed. ${installLine}`);
      process.exitCode = 1;
      return;
    }
    const spawn = runtime.spawnSync || spawnSync;
    const result = spawn("hermes", hostArgs, {
      stdio: "inherit",
      env: runtime.env || process.env,
    });
    if (result.error) {
      console.error(`failed to start hermes: ${result.error.message}`);
      process.exitCode = 127;
      return;
    }
    process.exitCode = result.status ?? 1;
    return;
  }
  if (command === "hud") {
    const accent = positionals[1];
    if (positionals[2] !== undefined && accent !== "card") throw new UsageError(`lithermes hud: unexpected argument '${positionals[2]}'.`);
    if (flags.list || !accent) {
      console.log(listHud({ color: supportsColor(), hermesHome: resolveHome(flags) }));
      return;
    }
    if (accent === "off" || accent === "clear" || accent === "none") {
      console.log(flags["dry-run"] ? previewClearHud(flags) : clearHud(flags));
      return;
    }
    try {
      if (accent === "card") console.log(await hudCard(positionals[2], flags));
      else console.log(flags["dry-run"] ? previewHud(accent, flags) : applyHud(accent, flags));
    } catch (error) {
      console.error(error.message);
      process.exitCode = error.exitCode || 1;
    }
    return;
  }
  if (command === "tern") {
    const { ok, text } = runTern(positionals[1], flags, runtime.env || process.env);
    console.log(text);
    if (!ok) process.exitCode = 1;
    return;
  }
  if (command === "extensions") {
    const verb = positionals[1];
    const ids = positionals.slice(2);
    // B: at a terminal, install, update and remove show their plan and then ask; --yes, --dry-run, CI and a pipe never wait.
    const asking = ["install", "update", "remove"].includes(verb) && !flags.yes && !flags["dry-run"] && !flags.json && terminalOf(runtime).interactive;
    const result = runExtensions(verb, ids, flags, asking ? { ...runtime, asking: true } : runtime);
    console.log(result.message);
    if (!result.ok) {
      process.exitCode = 1;
      return;
    }
    if (asking && result.changes > 0) {
      const { input, output } = terminalOf(runtime);
      const word = { install: "Install", update: "Update", remove: "Remove" }[verb];
      if (await askYesNo(`${word} now? [y/N] `, input, output)) {
        const done = runExtensions(verb, ids, { ...flags, yes: true }, runtime);
        console.log(done.message);
        if (!done.ok) process.exitCode = 1;
      } else {
        console.log("Nothing was changed.");
      }
    }
    return;
  }
  if (command === "config") {
    try {
      for (const line of runConfig(resolveHome(flags), positionals.slice(1), runtime.env || process.env)) console.log(line);
    } catch (error) {
      console.error(error.message);
      process.exitCode = error.exitCode || 1;
    }
    return;
  }
  if (command === "update") {
    await runUpdate(flags, runtime);
    return;
  }
  if (command === "__icon-font") {
    await runIconFontBridge(flags, runtime);
    return;
  }
  if (command === "agent-file") {
    const result = writeProjectAgentFile(flags.dir || process.cwd());
    console.log(result.line);
    if (!result.ok) process.exitCode = 1;
    return;
  }
  const lifecycle = await runLifecycleUpdateSafely(command, flags, runtime);
  if (lifecycle.status === "failed" && (lifecycle.state === "unknown" || lifecycle.rollback?.status === "failed")) {
    console.error("LitHermes automatic update left the Hermes home in an unknown state; run `lithermes doctor --offline --hermes-home PATH` before continuing.");
    process.exitCode = 1;
    return;
  }
  // An old `install` command must not immediately overwrite a newer payload
  // just installed by the barrier. The user can rerun the now-current command
  // if they explicitly need its local flags.
  if (command === "install" && lifecycle.status === "updated") {
    console.log(`LitHermes automatic update committed (${lifecycle.targetVersion}). Restart Hermes to load it.`);
    if (!flags.json) {
      const hermesHome = resolveHome(flags);
      const needsAction = extensionsSummary({ "hermes-home": hermesHome }).count;
      console.log(extensionsNoticeLines({ upgradedFrom: lifecycle.currentVersion, leftovers: leftoverPaths(hermesHome), needsAction }).join("\n"));
    }
    console.log(await settleRoundEnds(flags, runtime));
    return;
  }
  if (command === "install") {
    try {
      resolveInstallPermissionMode(flags);
    } catch (error) {
      console.error(error.message);
      process.exitCode = error.exitCode || 64;
      return;
    }
    assertNotOlder(flags);
    const cards = await installCards(flags, runtime);
    const prompted = await maybePromptModelRoute(flags, runtime, cards);
    if (prompted === "aborted") {
      console.log("Install aborted; nothing was written.");
      return;
    }
    if (cards && prompted === "chosen") {
      await installWithCards(flags, runtime, cards);
      scheduleUpdateSafely(command, flags, runtime);
      return;
    }
    const offerPrompt = prompted === "chosen" || runtime.offerExtensions === true;
    const spinner = shouldUseSpinner({ flags }) ? createSpinner({
      target: resolveHome(flags),
      version: require(path.join(__dirname, "..", "package.json")).version,
    }) : null;
    try {
      if (spinner) spinner.start();
      const result = installLitHermes({
        ...flags,
        onProgress: spinner ? (message) => spinner.update(message) : undefined,
      });
      if (spinner) spinner.succeed("Installing LitHermes complete");
      console.log(spinner ? renderInstallReceipt(result.message) : result.message);
      const byParent = (runtime.env || process.env).LITHERMES_EXTENSION_OFFER === "parent";
      const notice = result.noticeParts ? extensionsNoticeLines({ ...result.noticeParts, hint: !(offerPrompt && extensionOfferPlan(flags, runtime, true)) && !byParent }).join("\n") : "";
      if (notice && !flags.json) console.log(notice);
    } catch (error) {
      if (spinner) spinner.fail(error instanceof Error ? error.message : "Unexpected install error.");
      throw error;
    }
    await maybePickHudAccent(flags, runtime, { promptForAccent: prompted === "chosen" });
    await maybePickOutputStyle(flags, { prompt: prompted === "chosen" });
    await maybeOfferBell(flags, runtime, { prompt: prompted === "chosen" });
    await maybePickPermissionMode(flags, runtime, { prompt: prompted === "chosen" });
    await maybePickAutoHandoff(flags, runtime, { prompt: prompted === "chosen" });
    await maybeOfferExtensions(flags, runtime, { prompt: offerPrompt });
    await maybeOfferTernList(flags, runtime, { prompt: offerPrompt });
    const ends = await settleRoundEnds(flags, runtime);
    if (ends) console.log(ends);
    scheduleUpdateSafely(command, flags, runtime);
    return;
  }
  if (command === "uninstall") {
    const result = flags["dry-run"] ? previewUninstall(flags) : uninstallLitHermes(flags);
    console.log(result.message);
    return;
  }
  // Private bridge used by the installed Python pre_llm_call lifecycle hook.
  // The hook resolves an exact registry version and invokes this command from
  // that exact package. The transaction wrapper then runs the guarded install
  // child and performs the same backup/doctor/rollback protocol as the native
  // interactive CLI barrier. It is deliberately absent from help output.
  if (command === "__auto-update") {
    const pkg = require(path.join(__dirname, "..", "package.json"));
    let lifecycle;
    try {
      const update = runtime.runAutomaticUpdate || runAutomaticUpdate;
      lifecycle = await update({
        currentVersion: flags["installed-version"] || pkg.version,
        latestVersion: pkg.version,
        hermesHome: resolveHome(flags),
        env: runtime.env || process.env,
        now: runtime.now,
        spawnSync: runtime.spawnSync,
        doctor: runtime.doctor,
        timeoutMs: runtime.timeoutMs,
      });
    } catch {
      lifecycle = { status: "failed", reason: "automatic-update-error" };
    }
    if (lifecycle.status === "failed") {
      process.exitCode = 1;
      const suffix = lifecycle.state === "unknown" ? " Hermes home state is unknown; run `lithermes doctor --offline --hermes-home PATH`." : "";
      console.error(`LitHermes automatic update failed: ${lifecycle.reason}.${suffix}`);
    } else if (lifecycle.status === "updated") {
      console.log(`LitHermes automatic update committed (${lifecycle.targetVersion}).`);
    }
    return;
  }
  if (command === "check") {
    const result = checkLitHermes(flags);
    console.log(result.message);
    scheduleUpdateSafely(command, flags, runtime);
    return;
  }
  if (command === "doctor") {
    const result = doctorLitHermes(flags);
    console.log(result.message);
    console.log(await roundEndsLine({ home: resolveHome(flags), env: runtime.env, stream: runtime.streams?.stdout }));
		if (result.ok === false) process.exitCode = 1;
    if (result.ok !== false) scheduleUpdateSafely(command, flags, runtime);
    return;
  }
  console.log(helpText());
}

module.exports = { COMMAND_SPECS, STYLE_MENU, handoffFacts, helpText, main, maybeOfferBell, maybeOfferExtensions, maybeOfferTernList, parseArgs, validateArgs };
