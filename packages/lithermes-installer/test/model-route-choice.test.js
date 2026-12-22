const test = require("node:test");
const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const { PassThrough } = require("node:stream");
const { parseDocument } = require("yaml");
const {
  OPENAI_PROVIDER_ID,
  inspectEffectiveRouteSafety,
  managedRequest,
  ROUTE_CATALOG,
} = require("../src/lib/modelRoutePolicy");
const GPT = OPENAI_PROVIDER_ID;
const { planModelConfig } = require("../src/lib/modelConfig");
const {
  missingCredentialWarning,
  promptModelRoute,
  renderInstallBanner,
  renderModelRouteCard,
} = require("../src/lib/modelPrompt");

const HOST = {
  hostCapabilities: { concurrencyHard: true, delegationRouteHard: true, runtimeHard: true },
  hostVersion: "0.19.0",
};
const ASTRA_MODEL = "gpt-6.3-astra";
const GPT6_LEAD_EFFORTS = ["low", "medium", "high", "xhigh", "max", "ultra"];
// GPT-6.3 Astra lists no `ultra` (its model page, read 2026-12-13).
const ASTRA_EFFORTS = ["low", "medium", "high", "xhigh", "max"];
const GPT6_LUNA_EFFORTS = ["low", "medium", "high", "xhigh", "max"];

function keys(text) {
  const doc = parseDocument(text);
  return {
    childEffort: doc.getIn(["delegation", "reasoning_effort"]),
    childModel: doc.getIn(["delegation", "model"]),
    childProvider: doc.getIn(["delegation", "provider"]),
    effort: doc.getIn(["agent", "reasoning_effort"]),
    model: doc.getIn(["model", "default"]),
    provider: doc.getIn(["model", "provider"]),
  };
}

test("Astra is the fresh parent and supports every fact-sheet lead/child effort", () => {
  // Given: the approved Astra route contract
  const defaultRoute = managedRequest();
  // When: the default and every explicit Astra effort are resolved
  // Then: parent defaults to Astra/xhigh while ordinary workers remain Luna/max
  assert.equal(defaultRoute.model, ASTRA_MODEL);
  assert.equal(defaultRoute.effort, "xhigh");
  assert.equal(defaultRoute.childModel, "gpt-6-luna");
  assert.equal(defaultRoute.childEffort, "max");
  for (const effort of ASTRA_EFFORTS) {
    const route = managedRequest({
      model: ASTRA_MODEL,
      effort,
      childModel: ASTRA_MODEL,
      childEffort: effort,
    });
    assert.deepEqual(
      { model: route.model, effort: route.effort, childModel: route.childModel, childEffort: route.childEffort },
      { model: ASTRA_MODEL, effort, childModel: ASTRA_MODEL, childEffort: effort },
    );
  }
});

// Every reasoning effort the host route accepts, per model, checked 2026-10-12 (GPT-6.2 rows 2026-12-11, GPT-6.3 Astra 2026-12-13). OpenAI rows come from
// the live model catalog that Hermes' OpenAI OAuth route serves (supported_reasoning_levels per slug);
// Hermes accepts each of these in config, though it may send a lower level. xAI rows come from Hermes
// agent/reasoning_effort.py, where Grok before 4.6 takes XAI_LEGACY_EFFORTS (low, medium, high).
const HOST_EFFORTS = {
  [GPT]: new Map([
    ["gpt-6.3-astra", ASTRA_EFFORTS],
    ["gpt-6.2-astra", GPT6_LEAD_EFFORTS],
    ["gpt-6.2-sol", GPT6_LEAD_EFFORTS],
    ["gpt-6-astra", GPT6_LEAD_EFFORTS],
    ["gpt-6.1-sol", GPT6_LEAD_EFFORTS],
    ["gpt-6-sol", GPT6_LEAD_EFFORTS],
    ["gpt-6-luna", GPT6_LUNA_EFFORTS],
    ["gpt-5.6-sol", GPT6_LEAD_EFFORTS],
    ["gpt-5.6-terra", GPT6_LEAD_EFFORTS],
    ["gpt-5.6-luna", GPT6_LUNA_EFFORTS],
  ]),
  xai: new Map([
    ["grok-build-0.1", ["low", "medium", "high"]],
    ["grok-4.5", ["low", "medium", "high"]],
    ["grok-4.3", ["low", "medium", "high"]],
    ["grok-4.20-0309-reasoning", ["low", "medium", "high"]],
  ]),
};
// The live catalog does not list gpt-5.6, so its single cataloged effort stays as it was.
const UNLISTED_MODELS = new Set(["gpt-5.6"]);

test("the installer offers every reasoning effort the host accepts for each model, and nothing else", () => {
  const problems = [];
  for (const [provider, expected] of Object.entries(HOST_EFFORTS)) {
    const rows = ROUTE_CATALOG[provider].rows;
    for (const model of new Set(rows.map((row) => row.model))) {
      if (!expected.has(model) && !UNLISTED_MODELS.has(model)) problems.push(`${provider}/${model}: no host effort set recorded`);
    }
    for (const [model, efforts] of expected) {
      const offered = rows.filter((row) => row.model === model).map((row) => row.effort);
      const missing = efforts.filter((effort) => !offered.includes(effort));
      const extra = offered.filter((effort) => !efforts.includes(effort));
      if (missing.length) problems.push(`${model} is missing ${missing.join(", ")}`);
      if (extra.length) problems.push(`${model} offers unsupported ${extra.join(", ")}`);
      for (const effort of efforts) {
        const helper = model.includes("luna") || model === "grok-4.3";
        try {
          const route = helper
            ? managedRequest({ provider, childProvider: provider, childModel: model, childEffort: effort })
            : managedRequest({ provider, childProvider: provider, model, effort });
          if ((helper ? route.childEffort : route.effort) !== effort) problems.push(`${model}/${effort} resolves to another effort`);
        } catch (error) {
          problems.push(`${model}/${effort} is refused: ${error.message}`);
        }
      }
    }
  }
  assert.deepEqual(problems, []);
  // The recommended defaults stay where they were.
  assert.deepEqual(ROUTE_CATALOG[GPT].lead, { effort: "xhigh", model: ASTRA_MODEL });
  assert.deepEqual(ROUTE_CATALOG[GPT].helper, { effort: "max", model: "gpt-6-luna" });
  assert.deepEqual(ROUTE_CATALOG.xai.lead, { effort: "high", model: "grok-build-0.1" });
  assert.deepEqual(ROUTE_CATALOG.xai.helper, { effort: "high", model: "grok-4.3" });
});

test("route selection follows the GPT-6 and GPT-5.6 effort sets the host lists", () => {
  const expected = new Map([
    ["gpt-6.3-astra", ASTRA_EFFORTS],
    ["gpt-6.2-astra", GPT6_LEAD_EFFORTS],
    ["gpt-6.2-sol", GPT6_LEAD_EFFORTS],
    ["gpt-6-astra", GPT6_LEAD_EFFORTS],
    ["gpt-6.1-sol", GPT6_LEAD_EFFORTS],
    ["gpt-6-sol", GPT6_LEAD_EFFORTS],
    ["gpt-6-luna", GPT6_LUNA_EFFORTS],
    ["gpt-5.6-sol", GPT6_LEAD_EFFORTS],
    ["gpt-5.6-terra", GPT6_LEAD_EFFORTS],
    ["gpt-5.6-luna", GPT6_LUNA_EFFORTS],
    ["gpt-5.6", ["high"]],
  ]);
  const rows = ROUTE_CATALOG[GPT].rows;

  for (const [model, efforts] of expected) {
    assert.deepEqual(rows.filter((row) => row.model === model).map((row) => row.effort), efforts, model);
    for (const effort of efforts) {
      const request = model === "gpt-6-luna" || model === "gpt-5.6-luna"
        ? managedRequest({ childModel: model, childEffort: effort })
        : managedRequest({ model, effort });
      assert.equal(model === "gpt-6-luna" || model === "gpt-5.6-luna" ? request.childEffort : request.effort, effort);
    }
  }

  for (const [model, effort] of [
    ["gpt-6.3-astra", "none"],
    ["gpt-6.3-astra", "ultra"],
    ["gpt-6.2-astra", "none"],
    ["gpt-6.2-sol", "none"],
    ["gpt-6-astra", "none"],
    ["gpt-6.1-sol", "none"],
    ["gpt-6-sol", "none"],
    ["gpt-6-luna", "ultra"],
    ["gpt-5.6-sol", "none"],
    ["gpt-5.6-terra", "minimal"],
    ["gpt-5.6-luna", "minimal"],
    ["gpt-5.6-luna", "ultra"],
  ]) {
    const request = model === "gpt-6-luna" || model === "gpt-5.6-luna"
      ? () => managedRequest({ childModel: model, childEffort: effort })
      : () => managedRequest({ model, effort });
    assert.throws(request, /not offered/i, `${model}/${effort}`);
  }
});

test("route safety accepts every listed effort and blocks the rest", () => {
  const safetyFor = ({ model, effort, childModel, childEffort }) => inspectEffectiveRouteSafety(
    parseDocument([
      "model:",
      `  provider: ${GPT}`,
      `  default: ${model}`,
      "agent:",
      `  reasoning_effort: ${effort}`,
      "delegation:",
      `  model: ${childModel}`,
      `  reasoning_effort: ${childEffort}`,
      "",
    ].join("\n")),
    GPT,
  );

  for (const model of ["gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-astra", "gpt-6.1-sol", "gpt-6-sol"]) {
    for (const effort of GPT6_LEAD_EFFORTS) {
      const request = managedRequest({ model, effort, childModel: "gpt-6-luna", childEffort: "max" });
      assert.equal(safetyFor(request).status, "safe", `${model}/${effort}`);
    }
  }
  for (const effort of ASTRA_EFFORTS) {
    const request = managedRequest({ model: ASTRA_MODEL, effort, childModel: "gpt-6-luna", childEffort: "max" });
    assert.equal(safetyFor(request).status, "safe", `${ASTRA_MODEL}/${effort}`);
  }
  for (const effort of GPT6_LUNA_EFFORTS) {
    const request = managedRequest({ model: ASTRA_MODEL, effort: "xhigh", childModel: "gpt-6-luna", childEffort: effort });
    assert.equal(safetyFor(request).status, "safe", `gpt-6-luna/${effort}`);
  }
  for (const [model, effort, childModel, childEffort] of [
    ["gpt-5.6-sol", "high", "gpt-5.6-luna", "high"],
    ["gpt-5.6-sol", "xhigh", "gpt-5.6-luna", "high"],
    ["gpt-5.6-sol", "xhigh", "gpt-5.6-luna", "max"],
    ["gpt-5.6-terra", "high", "gpt-6-luna", "max"],
    ["gpt-5.6-terra", "xhigh", "gpt-6-luna", "max"],
    ["gpt-5.6-terra", "max", "gpt-6-luna", "max"],
    ["gpt-5.6-sol", "low", "gpt-5.6-luna", "xhigh"],
    ["gpt-5.6-sol", "ultra", "gpt-5.6-luna", "medium"],
    ["gpt-5.6-terra", "low", "gpt-5.6-luna", "low"],
    ["gpt-5.6-terra", "ultra", "gpt-6-luna", "max"],
  ]) {
    const request = managedRequest({ model, effort, childModel, childEffort });
    assert.equal(safetyFor(request).status, "safe", `${model}/${effort}; ${childModel}/${childEffort}`);
  }
  assert.equal(safetyFor({ model: "gpt-5.6-sol", effort: "none", childModel: "gpt-5.6-luna", childEffort: "max" }).status, "blocked");
  assert.equal(safetyFor({ model: ASTRA_MODEL, effort: "xhigh", childModel: "gpt-5.6-luna", childEffort: "none" }).status, "blocked");
  // Hermes's menu also saves `minimal`, which it sends as `low`, so it is judged as low.
  assert.equal(safetyFor({ model: ASTRA_MODEL, effort: "minimal", childModel: "gpt-6-luna", childEffort: "minimal" }).status, "safe");
  assert.equal(safetyFor({ model: "gpt-5.6-sol", effort: "minimal", childModel: "gpt-5.6-luna", childEffort: "minimal" }).status, "safe");
  assert.equal(safetyFor({ model: "gpt-5.6", effort: "minimal", childModel: "gpt-6-luna", childEffort: "max" }).status, "blocked");
  assert.equal(safetyFor({ model: ASTRA_MODEL, effort: "xhigh", childModel: "gpt-5.6-luna", childEffort: "ultra" }).status, "blocked");
  const astraUltra = safetyFor({ model: ASTRA_MODEL, effort: "ultra", childModel: "gpt-6-luna", childEffort: "max" });
  assert.equal(astraUltra.status, "blocked");
  assert.equal(astraUltra.classificationClass, "astra_effort_unsupported");
});

test("managedRequest defaults to today's shipped route: OpenAI Astra xhigh lead, Luna max child", () => {
  assert.deepEqual(managedRequest(), {
    childEffort: "max",
    childModel: "gpt-6-luna",
    childProvider: GPT,
    effort: "xhigh",
    model: ASTRA_MODEL,
    provider: GPT,
  });
});

test("managedRequest --provider xai picks the xai lead and helper defaults, child provider follows the lead", () => {
  const route = managedRequest({ provider: "xai" });
  assert.equal(route.provider, "xai");
  assert.equal(route.childProvider, "xai");
  assert.equal(route.model, ROUTE_CATALOG.xai.lead.model);
  assert.equal(route.effort, ROUTE_CATALOG.xai.lead.effort);
  assert.equal(route.childModel, ROUTE_CATALOG.xai.helper.model);
  assert.equal(route.childEffort, ROUTE_CATALOG.xai.helper.effort);
  assert.ok(/^grok-/.test(route.model));
});

test("managedRequest lets the child use a different provider than the lead", () => {
  const route = managedRequest({ childProvider: "xai" });
  assert.equal(route.provider, GPT);
  assert.equal(route.model, ASTRA_MODEL);
  assert.equal(route.childProvider, "xai");
  assert.ok(/^grok-/.test(route.childModel));
});

test("managedRequest fills the row effort when only a model is given", () => {
  // Listing every effort a model accepts must not move these model-only defaults.
  assert.equal(managedRequest({ model: "gpt-5.6-luna" }).effort, "max");
  assert.equal(managedRequest({ childModel: "gpt-5.6-luna" }).childEffort, "max");
  assert.equal(managedRequest({ model: "gpt-5.6-sol" }).effort, "xhigh");
  assert.equal(managedRequest({ childModel: "gpt-5.6-sol" }).childEffort, "high");
  assert.equal(managedRequest({ model: "gpt-5.6-terra" }).effort, "xhigh");
  assert.equal(managedRequest({ childModel: "gpt-5.6-terra" }).childEffort, "max");
  assert.equal(managedRequest({ model: ASTRA_MODEL }).effort, "xhigh");
  assert.equal(managedRequest({ model: "gpt-6.2-sol" }).effort, "xhigh");
  assert.equal(managedRequest({ model: "gpt-6.2-astra" }).effort, "xhigh");
  assert.equal(managedRequest({ model: "gpt-6-astra" }).effort, "xhigh");
  assert.equal(managedRequest({ childModel: "gpt-5.6" }).childEffort, "high");
});

test("managedRequest allows Luna xhigh on both generations and rejects unknown routes", () => {
  assert.equal(managedRequest({ childModel: "gpt-6-luna", childEffort: "xhigh" }).childEffort, "xhigh");
  assert.equal(managedRequest({ model: "gpt-5.6-luna", effort: "xhigh" }).effort, "xhigh");
  assert.equal(managedRequest({ childModel: "gpt-5.6-luna", childEffort: "xhigh" }).childEffort, "xhigh");
  assert.throws(() => managedRequest({ model: "gpt-4o" }), /unknown model/i);
  assert.throws(() => managedRequest({ provider: "anthropic" }), /unknown provider/i);
  assert.throws(() => managedRequest({ provider: "xai", model: "gpt-5.6-sol" }), /not offered for provider xai/i);
});

test("ROUTE_CATALOG lists xai reasoning models newest first with the Hermes effort vocabulary", () => {
  const rows = ROUTE_CATALOG.xai.rows;
  assert.ok(rows.length >= 3);
  assert.equal(rows[0].model, "grok-build-0.1");
  for (const row of rows) {
    assert.ok(["none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra"].includes(row.effort));
  }
});

test("OpenAI menu names the Responses catalog and ranks Astra max deepest", () => {
  assert.equal(ROUTE_CATALOG[GPT].label, "OpenAI OAuth Responses (Astra + Sol + Luna)");
  const xhigh = ROUTE_CATALOG[GPT].rows.find((row) => row.model === ASTRA_MODEL && row.effort === "xhigh");
  const max = ROUTE_CATALOG[GPT].rows.find((row) => row.model === ASTRA_MODEL && row.effort === "max");
  const ultra = ROUTE_CATALOG[GPT].rows.find((row) => row.model === ASTRA_MODEL && row.effort === "ultra");
  assert.match(xhigh.note, /recommended lead/);
  assert.doesNotMatch(xhigh.note, /deepest/);
  assert.match(max.note, /deepest/);
  assert.equal(ultra, undefined);
});

test("planModelConfig on a fresh config writes the six route keys for an xai lead and xai child", () => {
  const plan = planModelConfig("", { ...HOST, provider: "xai" });
  assert.equal(plan.action, "write", plan.reason);
  assert.deepEqual(keys(plan.text), {
    childEffort: ROUTE_CATALOG.xai.helper.effort,
    childModel: ROUTE_CATALOG.xai.helper.model,
    childProvider: "xai",
    effort: ROUTE_CATALOG.xai.lead.effort,
    model: ROUTE_CATALOG.xai.lead.model,
    provider: "xai",
  });
  assert.equal(plan.request.provider, "xai");
  assert.equal(plan.request.childProvider, "xai");
});

test("planModelConfig default write keeps Astra xhigh + Luna max and now records the child provider", () => {
  const plan = planModelConfig("", HOST);
  assert.equal(plan.action, "write", plan.reason);
  assert.deepEqual(keys(plan.text), {
    childEffort: "max",
    childModel: "gpt-6-luna",
    childProvider: GPT,
    effort: "xhigh",
    model: ASTRA_MODEL,
    provider: GPT,
  });
  assert.equal(plan.capabilities.leadRoute.status, "configured");
  assert.equal(plan.capabilities.ordinaryWorkerRoute.status, "configured");
  assert.equal(plan.capabilities.delegationRoute.status, "configured");
});

test("planModelConfig accepts an openai lead with a non-Luna openai child", () => {
  const plan = planModelConfig("", { ...HOST, childModel: "gpt-5.6", childEffort: "high" });
  assert.equal(plan.action, "write", plan.reason);
  assert.equal(keys(plan.text).childModel, "gpt-5.6");
  assert.equal(plan.capabilities.ordinaryWorkerRoute.status, "configured");
  assert.equal(plan.capabilities.ordinaryWorkerRoute.model, "gpt-5.6");
});

test("planModelConfig preserves an existing xai route and rewrites it only with --reconfigure-model", () => {
  const written = planModelConfig("", { ...HOST, provider: "xai" }).text;
  const preserved = planModelConfig(written, HOST);
  assert.equal(preserved.action, "preserve");
  assert.match(preserved.reason, /reconfigure-model/);
  const rewritten = planModelConfig(written, { ...HOST, reconfigure: true });
  assert.equal(rewritten.action, "write", rewritten.reason);
  assert.equal(keys(rewritten.text).provider, GPT);
  assert.equal(keys(rewritten.text).model, ASTRA_MODEL);
});

test("planModelConfig still stops on a Luna child route at an unlisted effort in an existing config", () => {
  const text = [
    "_config_version: 30",
    "model:",
    `  provider: ${GPT}`,
    "  default: gpt-5.6-sol",
    "agent:",
    "  reasoning_effort: xhigh",
    "delegation:",
    `  provider: ${GPT}`,
    "  model: gpt-5.6-luna",
    "  reasoning_effort: none",
    "",
  ].join("\n");
  const plan = planModelConfig(text, HOST);
  assert.equal(plan.action, "stop");
  assert.equal(plan.stop.code, "LITHERMES_UNSAFE_MODEL_ROUTE");
});

test("missingCredentialWarning names XAI_API_KEY when a Grok route has no key in the environment", () => {
  const route = managedRequest({ provider: "xai" });
  assert.match(missingCredentialWarning(route, {}), /XAI_API_KEY/);
  assert.equal(missingCredentialWarning(route, { XAI_API_KEY: "x" }), null);
  assert.equal(missingCredentialWarning(managedRequest(), {}), null);
  assert.match(missingCredentialWarning(managedRequest({ childProvider: "xai" }), {}), /XAI_API_KEY/);
});

test("renderModelRouteCard prints the contract summary card with a warning row when a key is missing", () => {
  const card = renderModelRouteCard(managedRequest({ provider: "xai" }), {
    configPath: "/tmp/h/config.yaml",
    env: {},
  });
  assert.match(card, /^╭─ MODEL ROUTE$/m);
  assert.match(card, /^│ Provider   xai$/m);
  assert.match(card, /^│ Lead       grok-build-0\.1 · high$/m);
  assert.match(card, /^│ Helpers    grok-4\.3 · high$/m);
  assert.match(card, /^│ Writes     \/tmp\/h\/config\.yaml  \(managed keys only\)$/m);
  assert.match(card, /^│ Warning    XAI_API_KEY is not set/m);
  assert.match(card, /^╰─ Enter to continue · Ctrl-C to abort \(nothing written yet\)$/m);
});

test("renderModelRouteCard names the helper provider when it differs from the lead", () => {
  const card = renderModelRouteCard(managedRequest({ childProvider: "xai" }), {
    configPath: "/tmp/h/config.yaml",
    env: { XAI_API_KEY: "k" },
  });
  assert.match(card, /^│ Helpers    xai \/ grok-4\.3 · high$/m);
  assert.doesNotMatch(card, /Warning/);
});

test("renderModelRouteCard prints one helper row without the provider when it matches the lead", () => {
  const card = renderModelRouteCard(managedRequest(), { configPath: "/tmp/h/config.yaml", env: {} });
  assert.match(card, new RegExp(`^│ Provider   ${GPT}$`, "m"));
  assert.match(card, /^│ Lead       gpt-6\.3-astra · xhigh$/m);
  assert.match(card, /^│ Helpers    gpt-6-luna · max$/m);
  assert.doesNotMatch(card, /Warning/);
});

test("renderInstallBanner uses the synthwave mark with the version under it", () => {
  const synthwave = require("../src/lib/synthwaveMark");
  const banner = renderInstallBanner({ version: "1.1.13", color: false, env: { LANG: "en_US.UTF-8" }, stream: { isTTY: true } });
  const rows = banner.split("\n");
  assert.deepEqual(rows.slice(0, -1), synthwave.synthwaveRows({ cols: 80, mode: "none" }));
  assert.equal(rows.at(-1).trim(), "lithermes v1.1.13");
  assert.equal(rows.length, 25);
  assert.doesNotMatch(banner, /\x1b/);
  // Not a terminal: the plain line and the version only.
  const version = rows.at(-1).trim().slice("lithermes v".length);
  for (const stream of [{}, { isTTY: false, columns: 80 }]) {
    assert.equal(renderInstallBanner({ version, color: true, env: { LANG: "en_US.UTF-8" }, stream }),
      `LIT · hermes agent\nlithermes v${version}`);
  }
});

async function answer(answers, options = {}) {
  const input = new PassThrough();
  const output = new PassThrough();
  let text = "";
  output.on("data", (chunk) => { text += String(chunk); });
  const pending = promptModelRoute({ input, output, color: false, ...options });
  for (const line of answers) input.write(`${line}\n`);
  input.end();
  const route = await pending;
  return { route, text };
}

test("promptModelRoute walks provider → lead → child provider → child and defaults on Enter", async () => {
  const { route, text } = await answer(["", "", "", ""]);
  assert.deepEqual(route, managedRequest());
  assert.match(text, /Choose the provider for LitHermes agents\./);
  assert.match(text, new RegExp(`0\\. OpenAI OAuth Responses \\(Astra \\+ Sol \\+ Luna\\)\\s+\\(${GPT}\\)`));
  assert.match(text, /1\. xAI Grok\s+\(xai\)/);
  assert.match(text, /2\. xAI Grok OAuth \(SuperGrok\)\s+\(xai-oauth\)/);
  assert.match(text, /Choose the LEAD model \(plans and reviews\)\./);
  assert.match(text, /gpt-6\.3-astra\s+· xhigh\s+— .*recommended lead/);
  assert.match(text, /gpt-6\.2-astra\s+· xhigh\s+— .*previous-generation Astra lead route/);
  assert.match(text, /gpt-6\.2-sol\s+· xhigh\s+— .*coding lead alternative/);
  assert.match(text, /gpt-6-astra\s+· xhigh\s+— .*previous-generation Astra lead route/);
  assert.match(text, /Choose the HELPER model \(delegated workers\)\./);
  assert.match(text, /Select 0-2 \[0\]:/);
});

test("promptModelRoute selects xai lead and xai child by number", async () => {
  const { route, text } = await answer(["1", "0", "", "0"]);
  assert.equal(route.provider, "xai");
  assert.equal(route.model, "grok-build-0.1");
  assert.equal(route.childProvider, "xai");
  assert.equal(route.childModel, "grok-build-0.1");
  assert.match(text, /Select 0-2 \[1\]:/);
});

test("promptModelRoute offers xai-oauth as lead and helper provider", async () => {
  const { route } = await answer(["2", "0", "", "0"]);
  assert.equal(route.provider, "xai-oauth");
  assert.equal(route.model, "grok-build-0.1");
  assert.equal(route.childProvider, "xai-oauth");
});

test("promptModelRoute re-asks on an out-of-range answer", async () => {
  const { route, text } = await answer(["9", "0", "1", "", ""]);
  assert.equal(route.provider, GPT);
  assert.equal(route.model, ASTRA_MODEL);
  assert.equal(route.effort, "medium");
  assert.equal(route.childModel, "gpt-6-luna");
  assert.match(text, /Please answer 0-2\./);
});

test("promptModelRoute resolves to the defaults when input closes early", async () => {
  const { route } = await answer([]);
  assert.deepEqual(route, managedRequest());
});

// ── CLI consent flow (interactive install without --yes) ────────────────────

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { main } = require("../src/cli");

const consentTempDirs = [];
test.after(() => {
  for (const dir of consentTempDirs) fs.rmSync(dir, { force: true, recursive: true });
});

function consentTempDir(prefix) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), prefix));
  consentTempDirs.push(dir);
  return dir;
}

function fakeHermesHostPath(version) {
  const dir = consentTempDir("lithermes-consent-host-");
  fs.writeFileSync(path.join(dir, "hermes"), [
    "#!/usr/bin/env node",
    `process.stdout.write("Hermes Agent v${version}\\n");`,
  ].join("\n"), { mode: 0o700 });
  return `${dir}${path.delimiter}${process.env.PATH}`;
}

function fakeHermesSourceRepo() {
  const repo = consentTempDir("lithermes-consent-repo-");
  fs.mkdirSync(path.join(repo, "tools"), { recursive: true });
  fs.mkdirSync(path.join(repo, "hermes_cli"), { recursive: true });
  fs.writeFileSync(path.join(repo, "tools", "delegate_tool.py"), [
    "def _get_max_concurrent_children():",
    '    val = cfg.get("max_concurrent_children")',
    "    return max(1, int(val))",
    'configured_model = str(cfg.get("model") or "").strip() or None',
    'delegation_effort = str(delegation_cfg.get("reasoning_effort") or "").strip()',
    "effective_model = model or parent_agent.model",
  ].join("\n"));
  fs.writeFileSync(path.join(repo, "hermes_cli", "runtime_provider.py"), [
    `if provider == "${GPT}":`,
    `    api_mode = "${GPT.replace("openai-", "")}_responses":`,
  ].join("\n"));
  return repo;
}

// `answers` maps prompt text to a reply typed only once that prompt is shown,
// as a person would; lines are all buffered up front.
async function runInteractiveMain(argv, lines, answers = {}) {
  const stdin = new PassThrough();
  const stdout = new PassThrough();
  let text = "";
  stdout.on("data", (chunk) => {
    text += String(chunk);
    for (const [prompt, reply] of Object.entries(answers)) {
      if (String(chunk).includes(prompt)) setImmediate(() => stdin.write(`${reply}\n`));
    }
  });
  const previousPath = process.env.PATH;
  process.env.PATH = fakeHermesHostPath("0.19.0");
  // This helper simulates a real interactive terminal, so it must also drop CI:
  // src/cli.js gates the model prompt and the summary card on `!env.CI`, which
  // otherwise short-circuits both when the suite itself runs under CI.
  const interactiveEnv = { ...process.env };
  delete interactiveEnv.CI;
  const pending = main(argv, {
    env: interactiveEnv,
    isInteractive: true,
    scheduleUpdateCheck: () => {},
    shouldAutoUpdate: () => false,
    streams: { stdin, stdout },
  });
  for (const line of lines) stdin.write(`${line}\n`);
  try {
    await pending;
    return { text, threw: null };
  } catch (error) {
    return { text, threw: error };
  } finally {
    process.env.PATH = previousPath;
  }
}

test("interactive install on an already-routed home shows the picker and preserves config on Enter", async () => {
  const home = consentTempDir("lithermes-consent-home-");
  const repo = fakeHermesSourceRepo();
  const seeded = [
    "_config_version: 30",
    "model:",
    `  provider: ${GPT}`,
    "  default: gpt-5.6-sol",
    "agent:",
    "  reasoning_effort: xhigh",
    "delegation:",
    "  model: gpt-5.6-luna",
    "  reasoning_effort: max",
    "plugins:",
    "  enabled:",
    "    - lithermes",
    "",
  ].join("\n");
  fs.writeFileSync(path.join(home, "config.yaml"), seeded);
  const beforeHash = crypto.createHash("sha256").update(seeded).digest("hex");
  const { text, threw } = await runInteractiveMain([
    "install", "--offline", "--no-hud", "--no-style", "--no-bell", "--no-auto-update", "--no-spinner",
    "--hermes-home", home, "--hermes-repo", repo,
  ], ["", "", "", "", ""], { "Permission mode:": "", "At how much context?": "" });
  assert.equal(threw, null, String(threw));
  assert.match(text, /Model route: currently gpt-5\.6-sol · xhigh/);
  assert.match(text, /MODEL ROUTE/);
  assert.match(text, /Select 0-57 \[43\]:/);
  const after = fs.readFileSync(path.join(home, "config.yaml"));
  assert.equal(crypto.createHash("sha256").update(after).digest("hex"), beforeHash);
  assert.equal(after.toString(), seeded);
});

test("interactive existing-route selection still writes the chosen managed route", async () => {
  const home = consentTempDir("lithermes-consent-home-");
  const repo = fakeHermesSourceRepo();
  fs.writeFileSync(path.join(home, "config.yaml"), [
    "_config_version: 30",
    "model:",
    `  provider: ${GPT}`,
    "  default: gpt-5.6-sol",
    "agent:",
    "  reasoning_effort: xhigh",
    "delegation:",
    `  provider: ${GPT}`,
    "  model: gpt-5.6-luna",
    "  reasoning_effort: max",
    "plugins:",
    "  enabled:",
    "    - lithermes",
    "",
  ].join("\n"));
  const { text, threw } = await runInteractiveMain([
    "install", "--offline", "--no-hud", "--no-style", "--no-bell", "--no-auto-update", "--no-spinner",
    "--hermes-home", home, "--hermes-repo", repo,
  ], ["1", "", "", "", ""], { "Permission mode:": "", "At how much context?": "" });
  assert.equal(threw, null, String(threw));
  assert.match(text, /Model route: currently gpt-5\.6-sol · xhigh/);
  const config = fs.readFileSync(path.join(home, "config.yaml"), "utf8");
  assert.match(config, /provider: xai/);
  assert.match(config, /default: grok-build-0\.1/);
  assert.match(config, /model: grok-4\.3/);
});

test("interactive fresh install writes only after the summary-card Enter", async () => {
  const home = consentTempDir("lithermes-consent-home-");
  const repo = fakeHermesSourceRepo();
  const { text, threw } = await runInteractiveMain([
    "install", "--offline", "--no-hud", "--no-style", "--no-auto-update", "--no-spinner",
    "--hermes-home", home, "--hermes-repo", repo,
  ], ["1", "", "", "", ""], { "[y/N]": "y", "Permission mode:": "", "At how much context?": "" });
  assert.equal(threw, null, String(threw));
  assert.match(text, /╭─ MODEL ROUTE/);
  assert.match(text, /│ Provider   xai/);
  assert.match(text, /Ring the terminal bell when a Hermes turn finishes\? \[y\/N\]/);
  const config = fs.readFileSync(path.join(home, "config.yaml"), "utf8");
  assert.match(config, /provider: xai/);
  assert.match(config, /default: grok-build-0\.1/);
  assert.match(config, /^  bell_on_complete: true$/m);
});
