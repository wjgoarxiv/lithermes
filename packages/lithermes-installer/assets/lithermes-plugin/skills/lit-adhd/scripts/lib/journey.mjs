// The records behind the lit-adhd recap, a journey map (`lit adhd recap`): finished plans become
// stations on one route in date order, the route turns dotted at what runs now and ends at the north
// star. This file reads the records (parse*) and builds the journey object (buildJourney); the
// drawing lives in journey-render.mjs, the labels in journey-words.mjs. Every count comes from a
// record, a gauge exists only when both of its numbers are recorded, and anything not on record
// reads as unknown. A plan's `Summary-ko:` line is its Korean summary; nothing is translated here.
import { basename } from 'node:path';

import { clipToWidth, stripTerminalControls } from './gauge.mjs';

export { renderJourney, renderJourneyMarkdown } from './journey-render.mjs';

const DAY_MS = 86_400_000;
const STALE_DAYS = 3;
const STATIONS_DONE_MAX = 8;

const known = (value) => Number.isInteger(value) && value >= 0;
const flat = (text) => stripTerminalControls(String(text ?? '')).replace(/\s+/gu, ' ').trim();

// ---------------------------------------------------------------------------------------------
// Readers (pure: text in, records out)
// ---------------------------------------------------------------------------------------------

const outsideFences = (text) => {
  const out = [];
  let fence = null;
  for (const [index, line] of text.split(/\r?\n/u).entries()) {
    const marker = /^ {0,3}(`{3,}|~{3,})/u.exec(line)?.[1];
    if (marker && !fence) fence = marker[0];
    else if (marker && fence === marker[0]) fence = null;
    else if (!fence) out.push({ line, index });
  }
  return out;
};

/** `dropped` (abandoned, superseded, cancelled) when a plan's first 40 lines hold such a `Status:` line, else null. */
export const droppedStatusOf = (text) => {
  for (const { line, index } of outsideFences(text)) {
    if (index >= 40) break;
    const match = /^\s*(?:[-*>]\s+)?(?:\*\*)?Status:?(?:\*\*)?:?\s*(?:\*\*)?(dropped|abandoned|superseded|cancell?ed)\b/iu.exec(line);
    if (match) return match[1].toLowerCase().replace('canceled', 'cancelled');
  }
  return null;
};

/** A plan's `Summary-ko: …` line within its first 40 lines, or null. */
export const summaryKoOf = (text) => {
  for (const { line, index } of outsideFences(text)) {
    if (index >= 40) break;
    const match = /^\s*(?:[-*]\s+)?(?:\*\*)?Summary-ko:(?:\*\*)?\s*(.+?)\s*$/u.exec(line);
    if (match) return flat(match[1]);
  }
  return null;
};

const cellsOf = (line) => line.trim().replace(/^\|/u, '').replace(/\|$/u, '').split('|').map((cell) => cell.trim());
const isRule = (cells) => cells.every((cell) => /^:?-{2,}:?$/u.test(cell));
const unquote = (cell) => /`([^`]+)`/u.exec(cell)?.[1] ?? cell;

// The words around a NOT MET / BLOCKED / PASS marker: one plain word before it, the clause after.
const MARKER = /NOT MET|BLOCKED|PASS/u;
const excerpt = (line) => {
  const at = line.search(MARKER);
  const before = /([A-Za-z]+)\s+$/u.exec(line.slice(0, at))?.[1];
  const rest = line.slice(at);
  const end = rest.search(/\s\(|\.\s|\.$|;/u);
  return flat(`${before ? `${before} ` : ''}${end > 0 ? rest.slice(0, end) : rest}`);
};

/**
 * A plan's north-star section (a heading naming "north star" or "북극성") read from its first
 * table: each measure, its bar, the plan row that measures it (`row N`) and whether that row is
 * ticked (`met`: true, false, or null when no row is named or found), plus the last
 * NOT MET / BLOCKED / PASS line under each open measuring row. Null without such a table.
 */
export const parseNorthStar = (text, rows = []) => {
  const lines = outsideFences(text);
  const start = lines.findIndex(({ line }) => /^#{1,6}\s+.*(?:north[\s-]?star|북극성)/iu.test(line));
  if (start < 0) return null;
  const level = /^(#+)/u.exec(lines[start].line)[1].length;
  const table = [];
  for (const { line } of lines.slice(start + 1)) {
    const heading = /^(#+)\s/u.exec(line);
    if (heading && heading[1].length <= level) break;
    if (line.trim().startsWith('|')) table.push(cellsOf(line));
    else if (table.length) break;
  }
  if (table.length < 2) return null;
  const [head, ...body] = table;
  const barCol = head.findIndex((cell, index) => index > 0 && /\bbar\b|기준|target/iu.test(cell));
  const howCol = head.findIndex((cell, index) => index > 0 && /how|measured|측정/iu.test(cell));
  const rowOf = (ref) => rows.find((row) => new RegExp(`^(?:\\*\\*)?${ref}[.)]\\s`, 'u').test(row.text)) ?? null;
  const measures = body.filter((cells) => !isRule(cells) && cells[0]).map((cells) => {
    const how = howCol >= 0 ? cells[howCol] ?? '' : cells.slice(1).join(' ');
    const ref = /\brows?\s+(\d+[a-z]?)\b/iu.exec(how)?.[1] ?? null;
    const row = ref ? rowOf(ref) : null;
    return { name: flat(cells[0]), bar: flat(barCol >= 0 ? cells[barCol] ?? '' : ''), row: ref, met: row ? row.checked : null };
  });
  if (!measures.length) return null;
  const all = text.split(/\r?\n/u);
  const notes = [];
  for (const ref of [...new Set(measures.map((measure) => measure.row).filter(Boolean))]) {
    const row = rowOf(ref);
    if (!row || row.checked || !Number.isInteger(row.index)) continue;
    let last = null;
    for (let index = row.index + 1; index < all.length && /^(?:[ \t]+\S|$)/u.test(all[index]); index += 1) {
      if (MARKER.test(all[index])) last = all[index];
    }
    if (last) notes.push({ row: ref, date: /\b(\d{4}-\d{2}-\d{2})\b/u.exec(last)?.[1] ?? null, text: excerpt(last) });
  }
  return { heading: flat(lines[start].line.replace(/^#+\s+/u, '')), measures, notes };
};

// An item already marked done (✅, ✓, [x], struck through, DONE, SHIPPED) is history, not a step.
const DONE_ITEM = /✅|✓|^\[[xX]\]|^~~|\b(?:DONE|SHIPPED)\b/u;

/**
 * What the journey reads from a HANDOFF.md: its title line (date stripped), the lanes table under
 * `## Current State` (a table with a Report column; a `.../` report path borrows the prefix of an
 * earlier full path in the same table), the top-level `## Next Steps` items, and a
 * `north-star: plans/<file>.md` pointer.
 */
export const parseHandoffJourney = (text) => {
  const lines = outsideFences(text).map(({ line }) => line);
  const titleLine = lines.find((line) => /^#\s+/u.test(line)) ?? null;
  const title = titleLine
    ? flat(titleLine.replace(/^#\s+/u, '').replace(/^HANDOFF:?\s*/iu, '').replace(/^\d{4}-\d{2}-\d{2}\s*(?:[—–:-]\s*)?/u, '')) || null
    : null;
  const section = (pattern) => {
    const begin = lines.findIndex((line) => pattern.test(line.trim()));
    if (begin < 0) return [];
    const end = lines.findIndex((line, index) => index > begin && /^#{1,2}\s/u.test(line));
    return lines.slice(begin + 1, end < 0 ? undefined : end);
  };
  const lanes = [];
  const table = section(/^#{2,3}\s+Current State\b/iu).filter((line) => line.trim().startsWith('|')).map(cellsOf);
  const reportCol = table[0]?.findIndex((cell) => /report|보고서/iu.test(cell)) ?? -1;
  if (reportCol >= 0) {
    const head = table[0];
    const laneCol = Math.max(0, head.findIndex((cell) => /lane|레인/iu.test(cell)));
    const workCol = head.findIndex((cell) => /work|task|작업/iu.test(cell));
    const full = [];
    for (const cells of table.slice(1).filter((row) => !isRule(row))) {
      let report = unquote(cells[reportCol] ?? '').trim() || null;
      if (report && /^(?:\/|~\/)/u.test(report)) full.push(report);
      else if (report && /^(?:\.\.\.|…)\//u.test(report)) {
        const rest = report.replace(/^(?:\.\.\.|…)\//u, '');
        const segment = `/${rest.split('/')[0]}/`;
        const base = full.find((path) => path.includes(segment));
        report = base ? `${base.slice(0, base.indexOf(segment))}/${rest}` : null;
      }
      lanes.push({ id: flat(cells[laneCol]), work: flat(workCol >= 0 ? cells[workCol] : ''), report });
    }
  }
  const steps = [];
  for (const line of section(/^#{2,3}\s+Next(?:\s+Steps)?\s*$/iu)) {
    const item = /^(?:(\d+)[.)]|[-*+])\s+(.*)$/u.exec(line);
    const sub = /^\s+(?:[-*+]|\d+[.)])\s+(.*)$/u.exec(line);
    if (item) steps.push({ n: item[1] ? Number(item[1]) : steps.length + 1, text: flat(item[2]) });
    // An item that ends in a colon carries its sub-items: "For each report: re-run …; check …".
    else if (sub && steps.length && /[:;]$/u.test(steps.at(-1).text)) steps.at(-1).text = flat(`${steps.at(-1).text} ${sub[1].replace(/[.;]+$/u, '')};`);
    else if (!sub && steps.length && /^\s+\S/u.test(line)) steps.at(-1).text = flat(`${steps.at(-1).text} ${line}`);
  }
  const pointer = /^\s*(?:[-*]\s+)?north-star:\s*`?(plans\/[A-Za-z0-9._-]+\.md)`?/imu.exec(lines.join('\n'))?.[1] ?? null;
  return {
    title,
    lanes,
    steps: steps.map((step) => ({ ...step, text: step.text.replace(/;$/u, '.'), done: DONE_ITEM.test(step.text.replace(/^\*\*/u, '')) })),
    northStarPointer: pointer,
  };
};

// ---------------------------------------------------------------------------------------------
// The journey record (what --json carries under `journey`)
// ---------------------------------------------------------------------------------------------

const stemOf = (plan) => basename(String(plan ?? '')).replace(/\.md$/u, '');
// The plan's own `# ` title without the scaffold's ` — Work Plan` suffix, else its file name.
const titleOf = (plan) => {
  const title = String(plan?.title ?? '').replace(/\s+[—–-]+\s+Work Plan\s*$/iu, '').trim() || stemOf(plan?.plan);
  return title.replace(/^\d{4}-\d{2}-\d{2}-(?=\S)/u, '');
};
// A run records its plan as an absolute path; inside its own worktree it reads `plans/<f>.md`.
const planOf = (work) => (typeof work.plan === 'string' && typeof work.worktree === 'string' && work.plan.startsWith(`${work.worktree}/`) ? work.plan.slice(work.worktree.length + 1) : work.plan);

/** The journey from the collector's data and the extra records `collectAdhd` read for it. */
export const buildJourney = (data, { folder = 'unknown', now = Date.parse(data.generatedAt), sinceMs = 7 * DAY_MS, handoff = null, handoffChangedMs = null, northStar = null, cancelled = [], pushes = [] } = {}) => {
  const plans = [];
  const seen = new Set();
  // `finished.plans` holds only plans with every row ticked.
  for (const plan of [...(data.roadmap?.plans ?? []), ...(data.finished?.plans ?? []).map((item) => ({ ...item, complete: true }))]) {
    if (seen.has(plan.plan)) continue;
    seen.add(plan.plan);
    plans.push(plan);
  }
  const named = (plan) => ({ plan: plan.plan, title: titleOf(plan), summaryKo: plan.summaryKo ?? null });
  const byPath = (path) => plans.find((plan) => plan.plan === path) ?? null;
  const counted = (progress) => ({ done: known(progress?.done) ? progress.done : null, total: known(progress?.total) && progress.total > 0 ? progress.total : null });

  // Stations: finished plans (✓) and plans with only IMPOSSIBLE rows left (◐), oldest first.
  const finished = plans
    .filter((plan) => (plan.complete || plan.impossibleOnly) && Number.isFinite(plan.changedMs))
    .sort((a, b) => a.changedMs - b.changedMs)
    .map((plan) => ({ mark: plan.complete ? 'done' : 'impossible', kind: 'plan', ...named(plan), atMs: plan.changedMs, ...counted(plan.progress), ...(plan.impossible ? { impossible: plan.impossible } : {}) }));
  const shownDone = finished.slice(-STATIONS_DONE_MAX);
  // A run record with no recent write is history, not what runs now.
  const runs = (data.startWork ?? []).filter((work) => ['active', 'paused'].includes(work.status) && (!Number.isFinite(work.atMs) || now - work.atMs <= sinceMs));
  const runPlans = new Set(runs.map(planOf));
  const running_ = runs.map((work) => {
    const plan = byPath(planOf(work));
    return { mark: 'now', kind: 'run', plan: planOf(work), title: plan ? titleOf(plan) : stemOf(work.plan), summaryKo: plan?.summaryKo ?? null, atMs: now, ...counted(work.progress) };
  });
  const lanes = handoff?.lanes ?? [];
  const reports = lanes.filter((lane) => lane.report === true).length;
  const stationsNow = [...running_];
  if (lanes.length) stationsNow.push({ mark: 'now', kind: 'lanes', plan: null, title: null, atMs: handoffChangedMs, lanes: lanes.length, reports, done: null, total: null });
  // Cancelled runs whose plan is still open and has not run again since.
  const restartable = [];
  for (const run of [...cancelled].sort((a, b) => b.atMs - a.atMs)) {
    const plan = byPath(run.plan);
    if (restartable.some((item) => item.plan === run.plan) || runPlans.has(run.plan) || plan?.complete || plan?.impossibleOnly) continue;
    if ((data.finished?.runs ?? []).some((done) => done.plan === run.plan && Date.parse(done.at) > run.atMs)) continue;
    restartable.push({ plan: run.plan, title: plan ? titleOf(plan) : stemOf(run.plan), atMs: run.atMs });
  }
  // The next plan: the open plan changed most recently that is not running and not finished.
  const nextPlan = plans
    .filter((plan) => !plan.complete && !plan.impossibleOnly && !runPlans.has(plan.plan) && Number.isFinite(plan.changedMs))
    .sort((a, b) => b.changedMs - a.changedMs)[0];
  const cancelledOf = nextPlan ? restartable.find((run) => run.plan === nextPlan.plan) : null;
  const next = nextPlan
    ? [{ mark: 'next', kind: 'plan', ...named(nextPlan), atMs: nextPlan.changedMs, ...counted(nextPlan.progress), ...(cancelledOf ? { cancelledAtMs: cancelledOf.atMs } : {}) }]
    : [];
  const stations = [...shownDone, ...stationsNow, ...next];

  // What runs now.
  const self = (data.sessions ?? []).find((session) => session.self) ?? null;
  const frame = (data.workflows ?? []).filter((item) => item.self).at(-1) ?? null;
  // The herdr agents the wait step counts (data.lanes.agents holds exactly those panes), once each.
  const counted_ = new Set(data.lanes?.agents ?? []);
  const agents = (data.herdr?.agents ?? []).filter((agent, at, all) => counted_.has(agent.pane) && all.findIndex((other) => other.pane === agent.pane) === at);
  const running = {
    self: self ? { title: flat(self.title ?? 'unknown'), skill: frame?.skill ?? null, stage: frame && frame.stage !== 'unknown' ? frame.stage : null } : null,
    sessions: [
      ...(data.sessions ?? []).filter((session) => !session.self && session.status === 'active').map((session) => flat(session.title ?? 'unknown')),
      ...agents.map((agent) => flat([agent.agent, agent.title].filter(Boolean).join(' · '))),
    ].slice(0, 3),
    runs: running_.map(({ plan, title, summaryKo, done, total }) => ({ plan, title, summaryKo, done, total })),
    lanes: lanes.length ? { total: lanes.length, reports, unknown: lanes.filter((lane) => lane.report === null).length, names: lanes.map((lane) => lane.work || lane.id) } : null,
    cancelled: restartable,
  };

  // What waits on the user: only facts a record holds, and irreversible steps only as questions.
  const waiting = {
    sessions: (data.sessions ?? []).filter((session) => !session.self && session.status === 'waiting-on-user').map((session) => ({ title: flat(session.title ?? 'unknown') })),
    parked: runs.filter((work) => work.parked > 0).map((work) => ({ plan: planOf(work), title: byPath(planOf(work)) ? titleOf(byPath(planOf(work))) : stemOf(work.plan), count: work.parked })),
    pushes,
    asks: (handoff?.steps ?? []).filter((step) => !step.done && /^(?:\*\*)?(?:ask\b|물어)/iu.test(step.text)).map((step) => step.text),
    restarts: restartable,
  };
  const waitingCount = waiting.sessions.length + waiting.parked.length + waiting.pushes.length + waiting.asks.length + waiting.restarts.length;

  // The north star: a bar counts as met only when its measuring row is ticked.
  const star = northStar
    ? {
      plan: northStar.plan,
      title: titleOf(northStar),
      heading: northStar.heading,
      measures: northStar.measures,
      met: northStar.measures.filter((measure) => measure.met === true).length,
      total: northStar.measures.length,
      known: northStar.measures.every((measure) => measure.met !== null),
      notes: northStar.notes,
    }
    : null;

  // The one next step: the code's ladder first, then this folder's HANDOFF Next Steps. A first item
  // that only asks for the lane reports is met when every report file exists, and is skipped.
  let step;
  if (data.next?.kind === 'wait-lanes') {
    step = { source: 'wait', lanes: data.next.target?.lanes ?? 0, text: null, skipped: null };
  } else if (data.next?.kind && data.next.kind !== 'none') {
    const target = data.next.target?.plan ?? null;
    const plan = target ? plans.find((item) => basename(item.plan) === basename(target)) : null;
    step = { source: 'ladder', kind: data.next.kind, say: data.next.say ?? null, command: data.next.command ?? null, title: plan ? titleOf(plan) : target ? stemOf(target) : null, text: null, skipped: null };
  } else {
    const open = (handoff?.steps ?? []).filter((item) => !item.done);
    let first = open[0] ?? null;
    let skipped = null;
    if (first && /report/iu.test(first.text) && lanes.length && reports === lanes.length) {
      skipped = { step: first.n, reports };
      first = open[1] ?? null;
    }
    step = first ? { source: 'handoff', step: first.n, text: first.text, skipped } : { source: 'none', text: null, skipped };
  }

  return {
    version: 1,
    folder,
    generatedAt: new Date(now).toISOString(),
    since: data.scope?.since ?? '7d',
    summary: { title: handoff?.title ?? null, finished: finished.filter((station) => station.mark === 'done').length, nearly: finished.filter((station) => station.mark === 'impossible').length, waiting: waitingCount },
    stations,
    stationsOmitted: finished.length - shownDone.length,
    running,
    waiting,
    northStar: star,
    roadmap: { done: known(data.roadmap?.progress?.done) ? data.roadmap.progress.done : null, total: known(data.roadmap?.progress?.total) && data.roadmap.progress.total > 0 ? data.roadmap.progress.total : null },
    stalePlans: (data.roadmap?.plans ?? [])
      .filter((plan) => !plan.complete && Number.isFinite(plan.changedMs) && now - plan.changedMs >= STALE_DAYS * DAY_MS && now - plan.changedMs <= sinceMs)
      .map((plan) => ({ name: stemOf(plan.plan).replace(/^\d{4}-\d{2}-\d{2}-/u, ''), ...counted(plan.progress), days: Math.floor((now - plan.changedMs) / DAY_MS) })),
    next: step,
    dropped: (data.droppedPlans ?? []).map((plan) => ({ plan: plan.plan, title: titleOf(plan), status: plan.dropped })),
    unread: Object.entries(data.sources ?? {}).filter(([name, status]) => status !== 'ok' && !(name === 'herdr' && !data.herdr?.enabled)).map(([name]) => name),
  };
};
