// `lit adhd recap` as a journey map (Mockup A of 2026-12-19): finished plans become stations on one
// route in date order, then what runs now, what waits on the user (unpushed commits of the
// worktrees HANDOFF names, parked steps, HANDOFF "Ask" items, cancelled runs), the distance to the
// north star read from a plan's own table, and one heavy-framed next step. Every number is read
// from a fixture record; a gauge appears only when both of its numbers are recorded.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { afterEach, before, describe, it } = require("node:test");
const { pathToFileURL } = require("node:url");

const SCRIPTS = path.join(__dirname, "..", "assets", "lithermes-plugin", "skills", "lit-adhd", "scripts");
const HOUR = 3_600_000;
const DAY = 24 * HOUR;

let collectAdhd;
let runAdhdCli;
let displayWidth;
let journeyLib;

before(async () => {
  ({ collectAdhd, runAdhdCli } = await import(pathToFileURL(path.join(SCRIPTS, "lib", "collect.mjs")).href));
  ({ displayWidth } = await import(pathToFileURL(path.join(SCRIPTS, "lib", "gauge.mjs")).href));
  journeyLib = await import(pathToFileURL(path.join(SCRIPTS, "lib", "journey.mjs")).href);
});

const cleanups = [];
afterEach(() => {
  while (cleanups.length) fs.rmSync(cleanups.pop(), { recursive: true, force: true });
});

const at = (ms) => new Date(ms);
const mmdd = (ms) => `${String(at(ms).getMonth() + 1).padStart(2, "0")}-${String(at(ms).getDate()).padStart(2, "0")}`;
const hhmm = (ms) => `${String(at(ms).getHours()).padStart(2, "0")}:${String(at(ms).getMinutes()).padStart(2, "0")}`;
const plan = (title, rows, extra = "") => `# ${title}\n\n${extra}## TL;DR (For humans)\n\n**What you'll get:** something.\n\n## Todos\n\n${rows.join("\n")}\n`;
const writeJson = (file, value) => {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, JSON.stringify(value));
};

// A workspace with three finished plans (one with only IMPOSSIBLE rows left), a north-star plan, a
// running bounded-work run with a parked step, a plan whose last run was cancelled, two background
// lanes with their reports, and a worktree named by HANDOFF that holds commits not pushed yet.
const workspace = ({ now = Date.now(), northStar = "known", reports = "all", lanes = true, dropped = false } = {}) => {
  const home = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "lh-journey-")));
  cleanups.push(home);
  const repo = path.join(home, "repo");
  const plans = path.join(repo, "plans");
  fs.mkdirSync(plans, { recursive: true });
  const put = (name, text, ageMs) => {
    const file = path.join(plans, name);
    fs.writeFileSync(file, text);
    fs.utimesSync(file, at(now - ageMs), at(now - ageMs));
  };
  put("2026-12-10-alpha.md", plan("2026-12-10-alpha — Work Plan", ["- [x] 1. One", "- [x] 2. Two", "- [x] 3. Three"], "Summary-ko: 알파 작업을 끝냄\n\n"), 5 * DAY);
  put("2026-12-12-beta.md", plan("Beta release", ["- [x] 1. One", "- [x] 2. Two"]), 3 * DAY);
  put("2026-12-13-gamma.md", plan("Gamma port", ["- [x] 1. One", "- [x] 2. Two", "- [ ] 3. Cowork tab\n  IMPOSSIBLE: the app has no Cowork tab"]), 2 * DAY);
  const measures = northStar === "unknown"
    ? "| Score | not below vanilla | row 2 |\n| Cost | ≤ 1.10x | the bench, someday |\n"
    : "| Score | not below vanilla | the bench (row 2) |\n| Cost | ≤ 1.10x | row 2 |\n| Human touches | 0 | row 1 tmux QA |\n";
  put(
    "2026-12-14-north.md",
    `# North work\n\n## New north star\n\n| Measure | Bar | How it is measured |\n|---|---|---|\n${measures}\n## Todos\n\n- [x] 1. Zero-touch QA\n  PASS (0 touches)\n- [ ] 2. The cost check\n  Run 1: costRatio 1.41 (FAIL).\n  Final build 2026-12-16 (abc): bar NOT MET (see evidence).\n- [ ] 3. Docs\n`,
    4 * DAY,
  );
  if (northStar === "none") fs.rmSync(path.join(plans, "2026-12-14-north.md"));
  put("2026-12-15-delta.md", plan("Delta HUD version", ["- [ ] 1. Show `v<version>` in the HUD", "- [ ] 2. Two", "- [ ] 3. Three", "- [x] 4. Four"]), HOUR);
  if (dropped) put("2026-12-11-zeta.md", plan("Zeta gold mode", ["- [x] 1. One", "- [ ] 2. Two", "- [ ] 3. Three"], "**Status:** dropped (maintainer, 2026-12-15)\n\n"), 4 * DAY);
  put("2026-12-16-epsilon.md", plan("Epsilon run", ["- [x] 1. One", "- [ ] 2. Two"]), 2 * HOUR);
  const work = path.join(repo, ".hermes", "lithermes", "work");
  writeJson(path.join(work, "w-eps", "state.json"), {
    work_id: "w-eps", status: "active", plan: path.join(plans, "2026-12-16-epsilon.md"), active_session_id: "other-session", revision: 3, updated_at: at(now - HOUR).toISOString(),
  });
  writeJson(path.join(work, "w-eps", "parked.json"), { entries: [{ id: "p1" }] });
  writeJson(path.join(work, "w-delta", "state.json"), {
    work_id: "w-delta", status: "cancelled", plan: path.join(plans, "2026-12-15-delta.md"), updated_at: at(now - 30 * 60_000).toISOString(),
  });
  const reportDir = path.join(home, "scratch", "reports");
  fs.mkdirSync(path.join(reportDir, "b"), { recursive: true });
  fs.writeFileSync(path.join(reportDir, "a.md"), "done\n");
  if (reports === "all") fs.writeFileSync(path.join(reportDir, "b", "report.md"), "done\n");
  const lane = path.join(repo, ".worktrees", "lane-x");
  fs.mkdirSync(lane, { recursive: true });
  fs.writeFileSync(path.join(lane, ".git"), "gitdir: elsewhere\n");
  const table = lanes
    ? `  | Lane | Work | Worktree | Report |\n  |---|---|---|---|\n  | A | Fix the deps | \`.worktrees/lane-x\` | \`${path.join(reportDir, "a.md")}\` |\n  | B | Fix the update | \`.worktrees/lane-y\` | \`.../reports/b/report.md\` |\n`
    : "";
  fs.writeFileSync(path.join(repo, "HANDOFF.md"), `# HANDOFF: 2026-12-19 — two lanes running; alpha shipped\n\n## Current State\n- Two lanes run.\n\n${table}\n## Next Steps\n1. Wait for the lanes, or check that each \`report.md\` exists.\n2. Re-run each lane's key gate yourself.\n   - sub item\n3. Ask the user about the release zip.\n`);
  const env = { HOME: home };
  const exec = (file, args, options = {}) => {
    if (file === "git" && args[0] === "rev-list" && String(options.cwd).endsWith(path.join(".worktrees", "lane-x"))) return "2\n";
    throw new Error("not available");
  };
  return { home, repo, env, exec, now };
};

const collect = (ws, extra = {}) => collectAdhd({ cwd: ws.repo, env: ws.env, now: ws.now, exec: ws.exec, record: false, ...extra });
const widest = (text) => Math.max(...text.split("\n").map((line) => displayWidth(line)));
const strip = (text) => text.replace(/\x1b\[[0-9;]*m/gu, "");
const cli = (ws, args, { env = {}, isTTY = false, columns = 100, cwd = ws.repo } = {}) => {
  let out = "";
  let err = "";
  const stdout = { isTTY, columns, write: (chunk) => { out += chunk; } };
  const status = runAdhdCli(args, cwd, { env: { ...ws.env, ...env }, stdout, stderr: { write: (chunk) => { err += chunk; } } });
  return { status, out, err };
};

describe("lit adhd recap: the journey map", () => {
  it("puts finished plans on one route in date order, then what runs now, then the next plan, then the star", () => {
    const ws = workspace();
    const { journey } = collect(ws);
    assert.deepEqual(journey.stations.map(({ mark, kind, plan: name }) => `${mark}:${kind}:${name ?? "-"}`), [
      "done:plan:plans/2026-12-10-alpha.md",
      "done:plan:plans/2026-12-12-beta.md",
      "impossible:plan:plans/2026-12-13-gamma.md",
      "now:run:plans/2026-12-16-epsilon.md",
      "now:lanes:-",
      "next:plan:plans/2026-12-15-delta.md",
    ]);
    assert.deepEqual([journey.stations[5].done, journey.stations[5].total], [1, 4]);
    assert.equal(journey.stations[2].impossible, "the app has no Cowork tab");
    const text = journeyLib.renderJourney(journey, { lang: "ko", width: 100 });
    const route = text.split("\n").find((line) => line.includes("★"));
    assert.match(route, /^│ ✓━+✓━+◐━+●━+●┄+○┄+★ +│$/u);
    const list = text.split("\n").filter((line) => /^│ \d [✓◐●○] /u.test(line)).map((line) => line.slice(2, 5));
    assert.deepEqual(list, ["1 ✓", "2 ✓", "3 ◐", "4 ●", "5 ●", "6 ○"]);
    assert.match(text, new RegExp(`1 ✓ ${mmdd(ws.now - 5 * DAY)}  알파 작업을 끝냄 +3/3  ██████████`, "u"));
    assert.match(text, /3 ◐ .*Gamma port +2\/3  ██████░░░░/u);
    assert.match(text, /5 ● .*레인 2개 +보고서 2\/2 있음 · 게이지 없음/u);
    assert.match(text, /◐ = 남은 줄은 모두 "할 수 없음" 기록: the app has no Cowork tab/u);
  });

  it("lists what waits on the user: unpushed commits, parked steps, HANDOFF asks and cancelled runs", () => {
    const ws = workspace();
    const { journey } = collect(ws);
    assert.deepEqual(journey.waiting.pushes, [{ name: "lane-x", ahead: 2 }]);
    assert.deepEqual(journey.waiting.parked.map(({ plan: name, count }) => [name, count]), [["plans/2026-12-16-epsilon.md", 1]]);
    assert.deepEqual(journey.waiting.asks, ["Ask the user about the release zip."]);
    assert.deepEqual(journey.waiting.restarts.map(({ plan: name }) => name), ["plans/2026-12-15-delta.md"]);
    assert.equal(journey.summary.waiting, 4);
    const text = journeyLib.renderJourney(journey, { lang: "ko", width: 100 });
    assert.match(text, /⏳ push 허락 1건 \(하나씩 따로 yes\)/u);
    assert.match(text, /lane-x 2 커밋/u);
    assert.match(text, /⏳ 멈춘 단계 1개: Epsilon run/u);
    assert.match(text, /⏳ Ask the user about the release zip\./u);
    assert.match(text, /⏳ 취소된 실행을 다시 시작할지: Delta HUD/u);
    assert.match(text, new RegExp(`✕ ${mmdd(ws.now - 30 * 60_000)} ${hhmm(ws.now - 30 * 60_000)} 실행 취소: Delta HUD version`, "u"));
  });

  it("derives the north-star gauge from the plan's own table and measuring rows", () => {
    const { journey } = collect(workspace());
    const star = journey.northStar;
    assert.equal(star.plan, "plans/2026-12-14-north.md");
    assert.deepEqual(star.measures.map(({ name, row, met }) => [name, row, met]), [["Score", "2", false], ["Cost", "2", false], ["Human touches", "1", true]]);
    assert.deepEqual([star.met, star.total, star.known], [1, 3, true]);
    assert.deepEqual(star.notes, [{ row: "2", date: "2026-12-16", text: "bar NOT MET" }]);
    assert.deepEqual(journey.roadmap, { done: 5, total: 12 });
    const text = journeyLib.renderJourney(journey, { lang: "ko", width: 100 });
    assert.match(text, /기준 통과 기록 +█+░+ +1\/3 +← 측정 줄이 체크된 기준/u);
    assert.match(text, /로드맵 줄 +█+░+ +5\/12 \(41%\)/u);
    assert.match(text, /✓ Human touches +1번 줄 체크됨/u);
    assert.match(text, /○ Score +2번 줄 열림/u);
    assert.match(text, /2번 줄 마지막 메모 \(12-16\): "bar NOT MET"/u);
    assert.match(text, /3일 넘게 손 안 댄 열린 계획 1개: north 1\/3/u);
  });

  it("an unmeasured bar keeps the gauge unknown, and no north-star table says so", () => {
    const unknown = collect(workspace({ northStar: "unknown" })).journey;
    assert.equal(unknown.northStar.known, false);
    assert.equal(unknown.northStar.measures[1].met, null);
    const text = journeyLib.renderJourney(unknown, { lang: "ko", width: 100 });
    assert.match(text, /기준 통과 기록 +모름 — 측정 줄이 적히지 않은 기준 1개/u);
    assert.doesNotMatch(text, /기준 통과 기록 +█/u);
    const none = collect(workspace({ northStar: "none" })).journey;
    assert.equal(none.northStar, null);
    assert.match(journeyLib.renderJourney(none, { lang: "en", width: 100 }), /No north star on record/u);
  });

  it("a north-star: pointer in HANDOFF picks the plan", () => {
    const ws = workspace();
    fs.writeFileSync(path.join(ws.repo, "plans", "2026-12-17-other.md"), plan("Other", ["- [ ] 1. One"], "## North star\n\n| Measure | Bar | How |\n|---|---|---|\n| Speed | fast | row 1 |\n\n"));
    assert.equal(collect(ws).journey.northStar.plan, "plans/2026-12-17-other.md", "the newest plan with a section wins");
    fs.writeFileSync(path.join(ws.repo, "HANDOFF.md"), "# HANDOFF: x\n\nnorth-star: plans/2026-12-14-north.md\n");
    assert.equal(collect(ws).journey.northStar.plan, "plans/2026-12-14-north.md");
  });

  it("the next step skips a HANDOFF item its records already meet, and keeps it when a report is missing", () => {
    const met = collect(workspace()).journey.next;
    assert.equal(met.text, "Re-run each lane's key gate yourself.");
    assert.deepEqual(met.skipped, { step: 1, reports: 2 });
    const text = journeyLib.renderJourney(collect(workspace()).journey, { lang: "ko", width: 100 });
    assert.match(text, /┃ ▶ Re-run each lane's key gate yourself\. +┃/u);
    assert.match(text, /HANDOFF 다음 1번은 이미 충족: 보고서 파일 2개 있음 → 2번부터/u);
    assert.match(text, /저절로 실행되지 않아요\./u);
    const missing = collect(workspace({ reports: "one" })).journey.next;
    assert.equal(missing.text, "Wait for the lanes, or check that each `report.md` exists.");
    assert.equal(missing.skipped, null);
  });

  it("a HANDOFF step that ends in a colon carries its sub-items, and a run cancelled before a later run asks nothing", () => {
    const parsed = journeyLib.parseHandoffJourney("# HANDOFF: 2026-12-19 — x\n\n## Next Steps\n1. For each report:\n   - re-run its gate;\n   - check no push happened.\n2. Then the docs.\n   - not folded\n");
    assert.deepEqual(parsed.steps.map(({ n, text }) => [n, text]), [[1, "For each report: re-run its gate; check no push happened."], [2, "Then the docs."]]);
    const ws = workspace();
    writeJson(path.join(ws.repo, ".hermes", "lithermes", "work", "w-later", "state.json"), {
      work_id: "w-later", status: "completed", plan: path.join(ws.repo, "plans", "2026-12-12-beta.md"), updated_at: at(ws.now - 60_000).toISOString(),
    });
    const { journey } = collect(ws);
    assert.deepEqual(journey.waiting.restarts, []);
    assert.equal(journey.stations.at(-1).cancelledAtMs, undefined);
  });

  it("fits 100 columns, degrades to a vertical route at 60, and never draws past the width", () => {
    const { journey } = collect(workspace());
    const wide = journeyLib.renderJourney(journey, { lang: "ko", width: 100 });
    assert.equal(widest(wide), 100);
    for (const line of wide.split("\n").filter((row) => /^[╭│╰┏┃┗]/u.test(row))) assert.equal(displayWidth(line), 100, line);
    const narrow = journeyLib.renderJourney(journey, { lang: "ko", width: 60 });
    assert.ok(widest(narrow) <= 60, `widest ${widest(narrow)}`);
    assert.match(narrow, /^ 출발$/mu);
    assert.match(narrow, /^ {2}✓ \d\d-\d\d {2}알파 작업을 끝냄 +3\/3 ████████$/mu);
    assert.match(narrow, /^ {2}★ 북극성 {2}기준 통과 기록 1\/3 · 로드맵 5\/12$/mu);
    assert.doesNotMatch(narrow, /3일 넘게/u, "the stale-plan list stays in the wide view");
    for (const width of [40, 72, 99]) assert.ok(widest(journeyLib.renderJourney(journey, { lang: "ko", width })) <= width, `width ${width}`);
    assert.ok(widest(journeyLib.renderJourney(journey, { lang: "ko", width: 160 })) <= 100, "a wide terminal still gets the 100-column map");
  });

  it("labels follow --lang: English labels and plan titles, Korean labels and Summary-ko lines", () => {
    const { journey } = collect(workspace());
    const en = journeyLib.renderJourney(journey, { lang: "en", width: 100 });
    for (const label of ["① The road so far", "② Running now", "③ Waiting on you", "④ To the north star", "⑤ One next step"]) assert.match(en, new RegExp(label, "u"));
    assert.match(en, /1 ✓ \d\d-\d\d {2}alpha +3\/3/u, "English shows the plan's own title, without the scaffold suffix and date");
    assert.doesNotMatch(en, /[가-힣]/u, "no Korean label in the English view");
    const ko = journeyLib.renderJourney(journey, { lang: "ko", width: 100 });
    for (const label of ["① 지나온 길", "② 지금 돌아가는 것", "③ 나를 기다리는 것", "④ 북극성까지", "⑤ 다음 한 걸음"]) assert.match(ko, new RegExp(label, "u"));
    assert.match(ko, /한 줄 요약 {2}two lanes running; alpha shipped/u, "the HANDOFF title stays as recorded");
  });

  it("--recap prints plain text without NO_COLOR escapes, colour only on a TTY, and --json carries the journey", () => {
    const ws = workspace();
    const args = ["--recap", "--lang", "ko"];
    const tty = cli(ws, args, { isTTY: true }).out;
    assert.match(tty, /\x1b\[/u, "a colour terminal gets accents");
    const plainTty = cli(ws, args, { isTTY: true, env: { NO_COLOR: "1" } });
    assert.equal(plainTty.status, 0);
    assert.doesNotMatch(plainTty.out, /\x1b\[/u);
    assert.match(plainTty.out, /① 지나온 길/u);
    assert.doesNotMatch(cli(ws, args).out, /\x1b\[/u, "a pipe gets plain text");
    assert.equal(strip(tty), plainTty.out, "colour only adds accents, never text");
    const json = JSON.parse(cli(ws, ["--json"]).out);
    assert.equal(json.journey.stations.length, 6);
    assert.equal(json.journey.northStar.total, 3);
  });

  it("the recap reads only: it writes no next-step record and no file under the project", () => {
    const ws = workspace();
    const before = fs.readdirSync(ws.repo, { recursive: true }).sort();
    const run = cli(ws, ["--recap", "--session", "sess-1", "--lang", "en"]);
    assert.equal(run.status, 0, run.err);
    assert.deepEqual(fs.readdirSync(ws.repo, { recursive: true }).sort(), before);
  });

  it("a workspace with no HANDOFF lanes and no records still reads, and says what it could not read", () => {
    const home = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "lh-journey-empty-")));
    cleanups.push(home);
    const data = collectAdhd({ cwd: home, env: { HOME: home }, now: Date.now(), exec: () => { throw new Error("no git"); }, record: false });
    assert.deepEqual(data.journey.stations, []);
    const text = journeyLib.renderJourney(data.journey, { lang: "ko", width: 100 });
    assert.match(text, /이 기간에 끝나거나 진행 중인 계획이 없어요/u);
    assert.match(text, /못 읽음: .*git/u);
    assert.match(text, /기다리는 것 없음/u);
  });

  it("paints the LIT look on a colour terminal: a 🔥 LIT pill, a gradient route, section frames, bold counts, orange waits and red cancels", () => {
    const { journey } = collect(workspace());
    const plain = journeyLib.renderJourney(journey, { lang: "ko", width: 100 });
    const tc = journeyLib.renderJourney(journey, { lang: "ko", width: 100, color: true, depth: "truecolor" });
    assert.equal(strip(tc), plain, "colour never changes the text");
    assert.match(plain.split("\n")[0], /^╭─ 🔥 LIT · lit adhd · 어디까지 왔나 /u);
    assert.match(tc, /\x1b\[[0-9;]*48;2;125;207;255[0-9;]*m/u, "the pill starts on the Tokyo Night cyan stop");
    assert.match(tc, /\x1b\[[0-9;]*1;38;2;255;215;95m●/u, "the station running now is bold and bright");
    assert.match(tc, /38;2;224;175;104m★/u, "the star is amber");
    assert.match(tc, /38;2;255;158;100m⏳/u, "waiting items are orange");
    assert.match(tc, /38;2;247;118;142m✕/u, "a cancel is red");
    assert.match(tc, /\x1b\[1[;0-9]*m3\/3/u, "counts are bold");
    const route = tc.split("\n").find((line) => strip(line).includes("★"));
    const greens = new Set([...route.matchAll(/38;2;(\d+;\d+;\d+)m[✓◐━]/gu)].map((match) => match[1]));
    assert.ok(greens.size >= 3, `the finished part of the route is a gradient (${greens.size} colours)`);
    const fills = new Set([...tc.matchAll(/38;2;(\d+;\d+;\d+)m█/gu)].map((match) => match[1]));
    assert.ok(fills.size >= 3, "gauge fills are a gradient");
    const c256 = journeyLib.renderJourney(journey, { lang: "ko", width: 100, color: true, depth: "256" });
    assert.match(c256, /38;5;\d+m/u);
    assert.doesNotMatch(c256, /38;2;/u, "a 256-colour terminal gets palette codes only");
    assert.equal(strip(c256), plain);
    for (const width of [60, 100]) {
      for (const line of strip(journeyLib.renderJourney(journey, { lang: "ko", width, color: true, depth: "truecolor" })).split("\n")) assert.ok(displayWidth(line) <= width, line);
    }
  });

  it("picks truecolor from COLORTERM and 256 colours from TERM on a terminal", () => {
    const ws = workspace();
    const run = (env) => cli(ws, ["--recap", "--lang", "ko"], { isTTY: true, env }).out;
    assert.match(run({ COLORTERM: "truecolor" }), /38;2;/u);
    const fallback = run({ TERM: "xterm-256color" });
    assert.match(fallback, /38;5;/u);
    assert.doesNotMatch(fallback, /38;2;/u);
    assert.doesNotMatch(run({ TERM: "dumb", COLORTERM: "truecolor" }), /\x1b\[/u);
  });

  it("--format md renders the same five sections as GitHub markdown for a chat reply", () => {
    const ws = workspace();
    const { journey } = collect(ws);
    const md = journeyLib.renderJourneyMarkdown(journey, { lang: "ko" });
    assert.match(md, /^## 🔥 LIT · lit adhd — 어디까지 왔나$/mu);
    assert.match(md, /^> \*\*한 줄 요약\*\* two lanes running; alpha shipped/mu);
    assert.match(md, /^```text\n✓━+✓━+◐━+●━+●┄+○┄+★/mu, "the route stays a fenced text block");
    for (const heading of ["### ① 지나온 길", "### ② 지금 돌아가는 것", "### ③ 나를 기다리는 것", "### ④ 북극성까지", "### ⑤ 다음 한 걸음"]) assert.match(md, new RegExp(`^${heading}`, "mu"));
    assert.match(md, /^\| # \| \| 날짜 \| 계획 \| 진행 \|$/mu);
    assert.match(md, /^\| 1 \| ✅ \| \d\d-\d\d \| 알파 작업을 끝냄 \| `██████████` \*\*3\/3\*\* \|$/mu);
    assert.match(md, /^\| 3 \| 🟡 \| .*Gamma port/mu);
    assert.match(md, /^\| 4 \| 🔵 \| /mu);
    assert.match(md, /^\| 6 \| ⚪ \| 다음 \| /mu);
    assert.match(md, /⭐/u);
    assert.match(md, /^\| Human touches \| 0 \| 1번 줄 \| ✅ 체크됨 \|$/mu);
    assert.match(md, /\*\*기준 통과 기록\*\* `█+░+` \*\*1\/3\*\*/u);
    assert.match(md, /^- ⏳ \*\*push 허락 1건\*\*/mu);
    assert.match(md, /^- ❌ /mu);
    assert.match(md, /^> \*\*▶ Re-run each lane's key gate yourself\.\*\*/mu);
    assert.doesNotMatch(md, /\x1b\[/u);
    const unknown = journeyLib.renderJourneyMarkdown(collect(workspace({ northStar: "unknown" })).journey, { lang: "en" });
    assert.match(unknown, /\*\*Bars with a pass\*\* unknown — 1 bar names no measuring row/u);
    assert.match(unknown, /^## 🔥 LIT · lit adhd — where you are$/mu);
    // Record text cannot break the table or open markup.
    const hostile = journeyLib.renderJourneyMarkdown({ ...journey, stations: [{ ...journey.stations[0], summaryKo: "a | b <script> **x**" }] }, { lang: "ko" });
    assert.match(hostile, /a \\\| b ‹script› \\\*\\\*x\\\*\\\*/u);
    const out = cli(ws, ["--recap", "--lang", "ko", "--format", "md"], { isTTY: true }).out;
    assert.match(out, /^## 🔥 LIT/u);
    assert.doesNotMatch(out, /\x1b\[/u, "markdown never carries escapes, even on a terminal");
  });

  it("counts emoji-presentation glyphs such as ⏳ ✅ ⭐ as two columns, as terminals draw them", () => {
    for (const glyph of ["⏳", "✅", "❌", "⭐", "⚪", "🔵", "🟡", "🔥"]) assert.equal(displayWidth(glyph), 2, glyph);
    for (const glyph of ["✓", "●", "○", "◐", "★", "━", "█"]) assert.equal(displayWidth(glyph), 1, glyph);
  });

  it("draws an ASCII map with --glyphs ascii or a non-UTF-8 locale, at the same widths", () => {
    const ws = workspace();
    const { journey } = collect(ws);
    const ascii = journeyLib.renderJourney(journey, { lang: "en", width: 100, glyphs: "ascii" });
    assert.match(ascii, /^\| v=+v=+~=+\*=+\*\.+o\.+\* +\|$/mu);
    assert.doesNotMatch(ascii, /[^\x20-\x7e\n]/u, "English ASCII output holds only ASCII");
    const unicode = journeyLib.renderJourney(journey, { lang: "en", width: 100 });
    assert.deepEqual(ascii.split("\n").map(displayWidth), unicode.split("\n").map(displayWidth));
    assert.doesNotMatch(cli(ws, ["--recap", "--lang", "en"], { columns: 60, env: { LANG: "C" } }).out, /[^\x20-\x7e\n]/u, "a C locale gets ASCII");
    assert.match(cli(ws, ["--recap", "--lang", "en", "--glyphs", "unicode"], { columns: 60, env: { LANG: "C" } }).out, /★/u, "--glyphs unicode overrides the locale");
    assert.match(cli(ws, ["--recap", "--lang", "en"], { columns: 60, env: { LANG: "en_US.UTF-8" } }).out, /★/u);
  });

  it("takes the width from --width, then the terminal, then COLUMNS", () => {
    const ws = workspace();
    const width = (out) => widest(out);
    assert.ok(width(cli(ws, ["--recap", "--lang", "ko"], { columns: null, env: { COLUMNS: "60" } }).out) <= 60);
    assert.equal(width(cli(ws, ["--recap", "--lang", "ko"], { columns: null, env: { COLUMNS: "100" } }).out), 100);
    assert.ok(width(cli(ws, ["--recap", "--lang", "ko", "--width", "72"], { columns: 100 }).out) <= 72);
  });

  it("a scaffold plan nobody filled in is not a plan: placeholder rows and identical rows count nowhere", () => {
    const ws = workspace();
    const before = collect(ws);
    fs.writeFileSync(path.join(ws.repo, "plans", "2026-12-17-scaffold.md"), plan("Scaffold", ["- [ ] 1. <task title>", "- [ ] 2. <another task>", "- [x] 3. Done one"]));
    fs.writeFileSync(path.join(ws.repo, "plans", "2026-12-17-same.md"), plan("Same rows", ["- [ ] 1. TODO", "- [ ] 1. TODO", "- [ ] 1. TODO"]));
    const data = collect(ws);
    assert.deepEqual(data.roadmap.plans.map((item) => item.plan).sort(), before.roadmap.plans.map((item) => item.plan).sort());
    assert.deepEqual(data.journey.roadmap, { done: 5, total: 12 });
    assert.equal(data.journey.stations.length, before.journey.stations.length);
    // A `<version>` in inline code is the plan's own text, so the Delta plan still counts.
    assert.ok(data.roadmap.plans.some((item) => item.plan === "plans/2026-12-15-delta.md"));
  });

  it("a plan whose Status line says dropped is not open work: no station, no roadmap rows, no stale reminder", () => {
    const data = collect(workspace({ dropped: true }));
    assert.equal(data.roadmap.plans.some((item) => item.plan === "plans/2026-12-11-zeta.md"), false);
    assert.deepEqual(data.journey.roadmap, { done: 5, total: 12 });
    assert.deepEqual(data.journey.stalePlans.map(({ name }) => name), ["north"]);
    assert.deepEqual(data.journey.dropped, [{ plan: "plans/2026-12-11-zeta.md", title: "Zeta gold mode", status: "dropped" }]);
    assert.match(journeyLib.renderJourney(data.journey, { lang: "ko", width: 100 }), /그만둔 계획 1개: Zeta gold mode/u);
    assert.equal(data.stalePlans.some((item) => item.plan === "plans/2026-12-11-zeta.md"), false);
  });
  it("a closed plan supplies no north star, whether it is the newest or the one HANDOFF points at", () => {
    const ws = workspace();
    const file = path.join(ws.repo, "plans", "2026-12-14-north.md");
    const text = fs.readFileSync(file, "utf8");
    fs.writeFileSync(file, text.replace("# North work\n", "# North work\n\nStatus: superseded by plans/other.md\n"));
    fs.utimesSync(file, at(ws.now - 4 * DAY), at(ws.now - 4 * DAY));
    assert.equal(collect(ws).journey.northStar, null);
    const handoff = path.join(ws.repo, "HANDOFF.md");
    fs.appendFileSync(handoff, "\nnorth-star: plans/2026-12-14-north.md\n");
    const data = collect(ws);
    assert.equal(data.journey.northStar, null);
    assert.match(journeyLib.renderJourney(data.journey, { lang: "ko", width: 100 }), /북극성 기록 없음/u);
  });

  it("a finished litgoal is not an open roadmap row; an open one still is", () => {
    const ws = workspace();
    const before = collect(ws).journey.roadmap;
    const goal = (status) => writeJson(path.join(ws.repo, ".hermes", "lithermes", "litgoal", "goals.json"), { goals: [{ status, objective: "Old goal", criteria: [{ id: "c1", description: "Evidence", status: "pending" }] }] });
    goal("complete");
    assert.deepEqual(collect(ws).journey.roadmap, before);
    goal("active");
    assert.deepEqual(collect(ws).journey.roadmap, { done: before.done, total: before.total + 1 });
  });

  it("② names every herdr agent that ⑤ waits for, and never this pane or an idle one", () => {
    const ws = workspace();
    const agent = (pane_id, name, agent_status, title) => ({ pane_id, agent: name, agent_status, cwd: ws.repo, terminal_title_stripped: title });
    const agents = [agent("w1:p1", "hermes", "working", "me"), agent("w1:p2", "muse", "working", "fix the port"), agent("w1:p3", "sidekick", "idle", "resting")];
    const exec = (file, args, options) => {
      if (file === "herdr") return JSON.stringify({ result: { agents } });
      return ws.exec(file, args, options);
    };
    const data = collect(ws, { env: { ...ws.env, HERDR_ENV: "1", HERDR_PANE_ID: "w1:p1" }, exec });
    assert.equal(data.lanes.count, 1);
    assert.deepEqual(data.journey.running.sessions, ["muse · fix the port"]);
    for (const text of [journeyLib.renderJourney(data.journey, { lang: "ko", width: 100 }), journeyLib.renderJourney(data.journey, { lang: "ko", width: 60 }), journeyLib.renderJourneyMarkdown(data.journey, { lang: "ko" })]) {
      assert.match(text, /다른 세션\**: muse · fix the port/u);
      assert.doesNotMatch(text, /resting/u);
    }
  });
  it("the Korean start-plan step names the plan without a particle, so a vowel ending reads right", () => {
    const home = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "lh-journey-one-")));
    cleanups.push(home);
    const now = Date.now();
    const file = path.join(home, "plans", "2026-12-18-prep.md");
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, plan("준비", ["- [x] 1. One", "- [ ] 2. Two"]));
    fs.utimesSync(file, at(now - HOUR), at(now - HOUR));
    const data = collectAdhd({ cwd: home, env: { HOME: home }, now, exec: () => { throw new Error("none"); }, record: false });
    for (const text of [journeyLib.renderJourney(data.journey, { lang: "ko", width: 100 }), journeyLib.renderJourneyMarkdown(data.journey, { lang: "ko" })]) {
      assert.match(text, /start-work로 "준비" 시작/u);
      assert.doesNotMatch(text, /준비을/u);
    }
  });

  it("herdr is listed as unread only when HERDR_ENV=1 and herdr fails", () => {
    const ws = workspace();
    const ko = (data) => journeyLib.renderJourney(data.journey, { lang: "ko", width: 100 });
    const off = collect(ws);
    assert.equal(off.journey.unread.includes("herdr"), false);
    const failing = (file, args, options) => (file === "herdr" ? (() => { throw new Error("herdr timed out"); })() : ws.exec(file, args, options));
    const on = collect(ws, { env: { ...ws.env, HERDR_ENV: "1" }, exec: failing });
    assert.equal(on.journey.unread.includes("herdr"), true);
    assert.match(ko(on), /못 읽음: .*herdr/u);
  });
});
