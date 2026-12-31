const fs = require("node:fs");
const path = require("node:path");
const { spawnTool } = require("./hostExec");
const { configHasLitHermes, formatConcurrencyCapability, inspectHermesCapabilities, readConfig, readExternalSkillDirsConfig, readStatusBarFields, suggestStatusBarFields } = require("./config");
const { detectHermesRuntimeRepo, detectHermesVersion, ensureHermesHome, expandHome, inspectHermesHostCapabilities, LitHermesError } = require("./hermesDiscovery");
const { formatManagedRoute } = require("./modelRoutePolicy");
const { inspectPythonCache } = require("./files");
const { assetRoot, pluginDest } = require("./install");
const { tuiCardStatus } = require("./tuiCard");
const { ternListStatus } = require("./ternList");
const { autoUpdateDoctorLines } = require("./updateDoctor");
const { NEXT_STEP, NOT_POSSIBLE, PATCH_COMMAND, nativePluginInjectionAvailable, patchableTargets } = require("./patch");
const { extensionsSummary, readReceipt } = require("./extensions");
const { current: currentSetting } = require("./settings");
const {
  formatSkillPayload,
  inspectSkillPayload,
  readPayloadManifest,
  requiredSkills,
  scanPluginSkills,
} = require("./skillPayload");

const requiredCommands = ["lit", "lit-loop", "lit-plan"];

const OFFICIAL_NAME = "@litfamily/lithermes";
const OFFICIAL_REPO = "wjgoarxiv/lithermes";

// Reads only the running copy's package.json: an official name and repository
// print one line; anything else (a rename, another host, no repository field)
// prints the warning instead. No network is ever consulted.
function officialBuildLines(pkg) {
  const name = typeof pkg?.name === "string" && pkg.name ? pkg.name : "unknown";
  const version = typeof pkg?.version === "string" && pkg.version ? pkg.version : "unknown";
  const lines = [`OFFICIAL_BUILD: ${OFFICIAL_NAME} from github.com/${OFFICIAL_REPO} (this copy: ${name} ${version})`];
  const warnings = [];
  if (name !== OFFICIAL_NAME) warnings.push(`package name is ${name}, not ${OFFICIAL_NAME}`);
  const repository = typeof pkg?.repository === "string" ? pkg.repository : pkg?.repository?.url;
  const parsed = typeof repository === "string"
    ? /github\.com[:/]([^/\s]+)\/([^/\s]+?)(?:\.git)?\/?$/.exec(repository) || /^([\w.-]+)\/([\w.-]+)$/.exec(repository)
    : null;
  if (!parsed) warnings.push("repository unknown");
  else if (`${parsed[1]}/${parsed[2]}` !== OFFICIAL_REPO) warnings.push(`repository is ${parsed[1]}/${parsed[2]}, not ${OFFICIAL_REPO}`);
  if (warnings.length) lines.push(`OFFICIAL_BUILD_WARNING: this copy may not be the official ${OFFICIAL_NAME} (${warnings.join("; ")}); get the official build from github.com/${OFFICIAL_REPO}`);
  return lines;
}

function runningOfficialBuildLines() {
  try {
    return officialBuildLines(require(path.join(__dirname, "..", "..", "package.json")));
  } catch {
    return officialBuildLines(null);
  }
}

function readBundledManifest(pluginPath) {
  return readPayloadManifest(path.join(pluginPath, "payload-version.json"));
}

function scanPluginCommands(pluginPath) {
  const init = path.join(pluginPath, "__init__.py");
  if (!fs.existsSync(init)) return [];
  const source = fs.readFileSync(init, "utf8");
  return requiredCommands.filter((cmd) => source.includes(`"${cmd}"`) || source.includes(`'${cmd}'`));
}

function checkGatewaySource(repo) {
  if (!repo) return { ok: true, skipped: true };
  if (nativePluginInjectionAvailable(repo)) {
    return {
      ok: true,
      native: true,
      reason: "Hermes PluginContext.inject_message handles native gateway dispatch",
    };
  }
  const file = path.join(repo, "gateway", "run.py");
  if (!fs.existsSync(file)) return { ok: false, reason: "gateway/run.py missing" };
  const source = fs.readFileSync(file, "utf8");
  return {
    ok: source.includes('command.replace("_", "-")') && source.includes("_plugin_agent_dispatch_payload"),
    reason: "gateway underscore dispatch or structured payload helper missing",
  };
}

function checkCliSource(repo) {
  if (!repo) return { ok: true, skipped: true };
  if (nativePluginInjectionAvailable(repo)) {
    return {
      ok: true,
      native: true,
      reason: "Hermes PluginContext.inject_message handles native CLI turns",
    };
  }
  const file = path.join(repo, "cli.py");
  if (!fs.existsSync(file)) return { ok: false, reason: "cli.py missing" };
  const source = fs.readFileSync(file, "utf8");
  return {
    ok: source.includes("agent_message") && source.includes("_pending_input.put") && source.includes("ast.literal_eval"),
    reason: "CLI plugin structured payload dispatch missing",
  };
}

function checkTuiSource(repo) {
  if (!repo) return { ok: true, skipped: true };
  if (nativePluginInjectionAvailable(repo) && fs.existsSync(path.join(repo, "tui_gateway", "plugin_inject.py"))) {
    return {
      ok: true,
      native: true,
      reason: "Hermes tui_gateway hands PluginContext.inject_message turns to the TUI",
    };
  }
  const file = path.join(repo, "tui_gateway", "server.py");
  if (!fs.existsSync(file)) return { ok: false, reason: "tui_gateway/server.py missing" };
  const source = fs.readFileSync(file, "utf8");
  return {
    ok: source.includes("_plugin_agent_dispatch_payload") && source.includes("command.dispatch") && source.includes('"type": "send"'),
    reason: "TUI plugin structured payload dispatch missing",
  };
}

function formatDispatchStatus(result) {
  if (result.skipped) return "SKIPPED";
  if (result.native) return "PASS (native PluginContext.inject_message)";
  return "PASS";
}

// Install patches only a cli.py or gateway/run.py it recognizes; a build it cannot patch is "NOT_POSSIBLE", never
// "PATCH_AVAILABLE", so doctor never offers what install just refused.
function formatDispatchProblem(result, patchable) {
  return result.ok
    ? formatDispatchStatus(result)
    : patchable
      ? `PATCH_AVAILABLE (run: ${PATCH_COMMAND})`
      : `NOT_POSSIBLE (${NOT_POSSIBLE}). ${NEXT_STEP}`;
}

function enabledUserJsonIncludesPlugin(output, pluginName) {
  try {
    const entries = JSON.parse(String(output));
    return Array.isArray(entries) && entries.some((entry) => entry
      && entry.name === pluginName
      && entry.source === "user"
      && entry.status === "enabled");
  } catch {
    return false;
  }
}

function loadedStatusMatchesOrigin(output, expectedPluginPath) {
  const reported = String(output).match(/^plugin dir:\s*(.+?)\s*$/m)?.[1];
  if (!reported) return false;
  try {
    return fs.realpathSync(reported) === fs.realpathSync(expectedPluginPath);
  } catch {
    return false;
  }
}

function isRegularSkillFile(file) {
  try {
    return fs.lstatSync(file).isFile();
  } catch {
    return false;
  }
}

// Bounded, non-symlink-following scan for `<HERMES_HOME>/skills/**/<id>/SKILL.md`.
// Real local-skill trees are shallow, so a small depth/entry cap keeps this cheap
// while still catching a collision a couple of category folders deep.
function collectLocalSkillShadows(hermesHome, skillIds, { maxDepth = 3, maxEntries = 2000 } = {}) {
  const remaining = new Set(skillIds);
  const found = new Map();
  let visited = 0;
  function walk(dir, depth) {
    if (!remaining.size || depth > maxDepth || visited >= maxEntries) return;
    let entries;
    try {
      entries = fs.readdirSync(dir, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      if (!remaining.size || visited >= maxEntries) return;
      visited += 1;
      if (!entry.isDirectory()) continue;
      const full = path.join(dir, entry.name);
      if (remaining.has(entry.name)) {
        const skillFile = path.join(full, "SKILL.md");
        if (isRegularSkillFile(skillFile)) {
          found.set(entry.name, skillFile);
          remaining.delete(entry.name);
          continue;
        }
      }
      walk(full, depth + 1);
    }
  }
  walk(path.join(hermesHome, "skills"), 0);
  return found;
}

// Hermes resolves a bare skill name (not the `lithermes:<name>` explicit-load form)
// against `skills.external_dirs` and local `<HERMES_HOME>/skills`; a same-named entry
// there is picked instead of the LitHermes plugin copy. This is advisory: it never
// changes doctor's pass/fail status, only surfaces the collision.
// A skill that moved to wjgoarxiv-skills ships here only as a same-name stub (`stub: true` in its
// contract). The bare-name copy the user installs from that repository is what the stub hands over to,
// so it is the expected install, not a shadow.
function movedSkillIds(root = assetRoot, skillIds = requiredSkills) {
  return skillIds.filter((id) => {
    try {
      return /^\s*stub: true$/m.test(fs.readFileSync(path.join(root, "skills", id, "SKILL.md"), "utf8"));
    } catch {
      return false;
    }
  });
}

function findBareSkillCopies({ configText, hermesHome, skillIds }) {
  const externalDirs = readExternalSkillDirsConfig(configText)
    .map((dir) => path.resolve(expandHome(dir)));
  const localShadows = collectLocalSkillShadows(hermesHome, skillIds);
  const copies = [];
  for (const id of skillIds) {
    const externalDir = externalDirs.find((dir) => isRegularSkillFile(path.join(dir, id, "SKILL.md")));
    if (externalDir) {
      copies.push({ id, path: path.join(externalDir, id, "SKILL.md"), source: "skills.external_dirs" });
      continue;
    }
    const localPath = localShadows.get(id);
    if (localPath) copies.push({ id, path: localPath, source: "local skills" });
  }
  return copies;
}

function detectSkillShadows({ configText, hermesHome, skillIds = requiredSkills }) {
  const moved = new Set(movedSkillIds());
  return findBareSkillCopies({ configText, hermesHome, skillIds: skillIds.filter((id) => !moved.has(id)) });
}

function detectMovedSkillCopies({ configText, hermesHome }) {
  return findBareSkillCopies({ configText, hermesHome, skillIds: movedSkillIds() });
}

function formatSkillShadowWarning(shadow) {
  return `WARNING: skill "${shadow.id}" bare name resolves to ${shadow.path} (${shadow.source}); `
    + `use lithermes:${shadow.id} to load LitHermes's copy, or remove/rename the other copy.`;
}

// The receipt says whether `lithermes extensions` (or the stub's lines) put the copy there.
function formatMovedSkillCopy(copy) {
  const { receipt } = readReceipt(path.dirname(copy.path));
  const origin = receipt
    ? `receipt: installed ${receipt.installed_at || "(no time)"} from ${receipt.source || "(no source)"}`
    : "no receipt: user-managed";
  return `moved skill copy: ${copy.id} at ${copy.path} (${copy.source}; ${origin}); the lithermes:${copy.id} stub hands over to it`;
}

function checkLitHermes(flags = {}) {
  const { hermesHome, hermesRepo } = ensureHermesHome(flags);
  const pluginPath = pluginDest(hermesHome);
  const commands = scanPluginCommands(pluginPath);
  const configOk = configHasLitHermes(readConfig(hermesHome));
  const missing = requiredCommands.filter((cmd) => !commands.includes(cmd));
  if (missing.length || !configOk) {
    throw new LitHermesError(`LitHermes check FAIL\nmissing: ${missing.join(", ") || "none"}\nconfig enabled: ${configOk}`, 6);
  }
  const lines = [`LitHermes check PASS`, `commands: ${commands.join(", ")}`];
  if (flags["gateway-offline"]) {
    const gateway = checkGatewaySource(hermesRepo);
    if (!gateway.ok && !gateway.skipped) throw new LitHermesError(`gateway check FAIL: ${gateway.reason}`, 7);
    const status = gateway.skipped
      ? "SKIPPED (no Hermes repo provided)"
      : formatDispatchStatus(gateway);
    lines.push(`gateway /lit_loop ${status}`);
    lines.push(`gateway /lit_plan ${status}`);
  }
  return { message: lines.join("\n") };
}

function formatStatusBarFields(configText) {
  const suggested = suggestStatusBarFields(configText);
  if (suggested) {
    return `status bar fields: DEFAULT (suggest display.status_bar.fields: [${suggested.join(", ")}]; LitHermes does not write it)`;
  }
  const fields = readStatusBarFields(configText);
  return fields === null
    ? "status bar fields: UNKNOWN (config.yaml did not parse)"
    : `status bar fields: CUSTOM (${fields.length} ${fields.length === 1 ? "field" : "fields"}, left as configured)`;
}

function doctorLitHermes(flags = {}) {
  const bundledBytecodeEntries = inspectPythonCache(assetRoot);
  const { hermesHome, hermesRepo } = ensureHermesHome(flags);
  const pluginPath = pluginDest(hermesHome);
  const commands = scanPluginCommands(pluginPath);
  const configText = readConfig(hermesHome);
  const configOk = configHasLitHermes(configText);
  const cli = checkCliSource(hermesRepo);
  const tui = checkTuiSource(hermesRepo);
  const gateway = checkGatewaySource(hermesRepo);
  const patchable = patchableTargets(hermesRepo);
  const bundledCommands = scanPluginCommands(assetRoot);
  const bundledPass = requiredCommands.every((cmd) => bundledCommands.includes(cmd));
  const bundledSkillPayload = inspectSkillPayload(assetRoot, readBundledManifest(assetRoot), true);
  const installedSkillPayload = inspectSkillPayload(
    pluginPath,
    readBundledManifest(pluginPath),
    true,
  );
  const installedPass = requiredCommands.every((cmd) => commands.includes(cmd));
  let loaded = { status: "PARTIAL", reason: "offline mode did not query hermes plugins list" };
  if (!flags.offline) {
    const env = { ...process.env, HERMES_HOME: hermesHome };
    const result = spawnTool("hermes", ["plugins", "list", "--json", "--enabled", "--user"], {
      encoding: "utf8",
      env,
      timeout: 15000,
    });
    const enabledUser = result.status === 0
      && !String(result.stderr || "").trim()
      && enabledUserJsonIncludesPlugin(result.stdout, "lithermes");
    const command = enabledUser
      ? spawnTool("hermes", ["lithermes", "status"], { encoding: "utf8", env, timeout: 15000 })
      : null;
    const provenLoaded = enabledUser
      && command.status === 0
      && !String(command.stderr || "").trim()
      && loadedStatusMatchesOrigin(command.stdout, pluginPath);
    loaded = provenLoaded
      ? { status: "PASS", reason: "enabled user JSON and loaded status origin verified" }
      : { status: "PARTIAL", reason: "enabled discovery and loaded command did not both verify" };
  }
  const capabilities = inspectHermesCapabilities(configText, {
    hostCapabilities: inspectHermesHostCapabilities(hermesRepo || detectHermesRuntimeRepo()),
    hostVersion: detectHermesVersion(),
  });
  const auto = capabilities.autoCompaction;
  const concurrency = capabilities.concurrency;
  const delegationRoute = capabilities.delegationRoute;
	const modelSafety = capabilities.modelSafety;
	const recursion = capabilities.recursion;
	const unsafeRecursion = recursion.status === "unavailable" && recursion.reason.startsWith("nested delegation");
	const unsafeModelRoute = modelSafety.status === "blocked";
  const runtime = capabilities.runtime;
  const skillShadows = detectSkillShadows({ configText, hermesHome });
  const movedCopies = detectMovedSkillCopies({ configText, hermesHome });
  const lines = [
    `plugin discovery: ${installedPass && configOk ? "PASS" : "PATCH_AVAILABLE"}`,
    `bundled source: ${bundledPass ? "PASS" : "FAIL"}`,
    bundledBytecodeEntries
      ? `bundled bytecode cache: PRESENT (${bundledBytecodeEntries} generated ${bundledBytecodeEntries === 1 ? "entry" : "entries"}; left unchanged)`
      : "bundled bytecode cache: CLEAN (read-only inspection)",
    `bundled skill payload: ${formatSkillPayload(bundledSkillPayload)}`,
    `installed skill payload: ${formatSkillPayload(installedSkillPayload)}`,
    `installed payload: ${installedPass ? "PASS" : "FAIL"}`,
    `enabled config: ${configOk ? "PASS" : "PARTIAL"}`,
    `loaded plugin: ${loaded.status} (${loaded.reason})`,
    `skill shadow check: ${skillShadows.length ? "WARNING" : "PASS"}`,
    ...skillShadows.map(formatSkillShadowWarning),
    ...movedCopies.map(formatMovedSkillCopy),
    extensionsSummary(flags).line,
    formatStatusBarFields(configText),
    tuiCardStatus(hermesHome),
    ...[ternListStatus(hermesHome)].filter(Boolean),
    `permission mode: ${currentSetting(hermesHome, "permissionMode")} (stored only; Hermes takes it per run)`,
    `auto-compaction: ${auto.status}${auto.reason ? ` (${auto.reason})` : ""}`,
		`concurrency: ${formatConcurrencyCapability(concurrency)}`,
		`recursion: ${recursion.status}${recursion.status === "hard" ? recursion.flatBy === "depth" ? ` (depth ${recursion.limit}, flat)` : ` (configured depth ${recursion.limit}, flat via orchestrator kill switch)` : ` (${recursion.reason})`}`,
    `model route safety: ${modelSafety.status}${modelSafety.code ? ` (${modelSafety.code}; ${modelSafety.reason})` : ` (${modelSafety.reason})`}`,
    `runtime: ${runtime.status}${runtime.status === "hard" ? ` (${runtime.provider} ${runtime.apiMode})` : ` (${runtime.reason})`}`,
    `global child route: ${formatManagedRoute(delegationRoute)}`,
    `cli payload dispatch: ${formatDispatchProblem(cli, patchable.cli)}`,
    `tui payload dispatch: ${formatDispatchProblem(tui, false)}`,
    `gateway underscore dispatch: ${formatDispatchProblem(gateway, patchable.gateway)}`,
    ...autoUpdateDoctorLines(hermesHome),
    ...runningOfficialBuildLines(),
    "install route: installer only (`hermes plugins install` copies only the plugin folder, without the installer's setup; a second copy would load hooks twice)",
    "app surfaces: desktop pane built (live app untested); terminal card supported; change options with lithermes config",
  ];
	return {
		message: lines.join("\n"),
		ok: !unsafeRecursion
			&& !unsafeModelRoute
			&& bundledSkillPayload.ok
			&& installedSkillPayload.ok,
	};
}

module.exports = {
  checkCliSource,
  checkGatewaySource,
  checkLitHermes,
  checkTuiSource,
  detectMovedSkillCopies,
  detectSkillShadows,
  doctorLitHermes,
  enabledUserJsonIncludesPlugin,
  loadedStatusMatchesOrigin,
  requiredCommands,
  requiredSkills,
  nativePluginInjectionAvailable,
  officialBuildLines,
  scanPluginCommands,
  scanPluginSkills,
};
