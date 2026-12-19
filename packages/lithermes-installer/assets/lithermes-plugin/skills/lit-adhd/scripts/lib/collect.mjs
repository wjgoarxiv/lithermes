// The lit-adhd record collector behind `node scripts/adhd.mjs --json`. It reads what is on disk
// for every worktree of this repo (Hermes sessions from the state database, the litgoal records,
// plan rows, handoff headings, git log, the adhd stack file, start-work runs and bounded-work
// states, and herdr when HERDR_ENV=1) and returns one redacted, capped JSON brief. A source that
// is not there reads `unknown`; nothing is inferred. It writes one file only: this session's
// next-step record for `go`.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { closeSync, constants, fstatSync, lstatSync, mkdirSync, openSync, readFileSync, readSync, readdirSync, renameSync, writeFileSync, existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { basename, dirname, isAbsolute, join, resolve } from 'node:path';

import { parsePlanTaskRows } from './plan-task-rows.mjs';
import { aggregateProgress, clipToWidth, displayWidth, progressOf } from './gauge.mjs';
import { chooseNextStep, suggestNext, waitText, writeNextStep } from './next-step.mjs';
import { renderBoard } from './board.mjs';
import { buildJourney, droppedStatusOf, parseHandoffJourney, parseNorthStar, renderJourney, renderJourneyMarkdown, summaryKoOf } from './journey.mjs';
import { nextCursor, renderVerdict } from './verdict.mjs';
import { makeRedactor } from './redact.mjs';
import { findHermesSessions, hermesSessionRecord, hermesStorePath, makeBudget, normalizeRoot, readHermesMessages } from './hermes-sessions.mjs';

const SMALL_FILE_BYTES = 1024 * 1024;
const HERDR_TIMEOUT_MS = 2000;
const GIT_TIMEOUT_MS = 5000;
const DEFAULT_SINCE = '7d';
const DEFAULT_MAX = 12;
const NAME_MAX = 90;
const PLAN_LIMIT = 8;
const GOAL_LIMIT = 8;
// A plan with open rows and no change for this long is a reminder, not a milestone.
const STALE_MS = 7 * 86_400_000;
const STALE_LIMIT = 8;

/** `7d`, `12h`, `30m` in milliseconds, or null. */
export const parseSince = (text) => {
  const match = /^(\d{1,4})([dhm])$/u.exec(String(text ?? ''));
  if (!match) return null;
  return Number(match[1]) * { d: 86_400_000, h: 3_600_000, m: 60_000 }[match[2]];
};

const readSmallFile = (path, budget) => {
  let fd;
  try {
    if (!lstatSync(path).isFile()) return null;
    fd = openSync(path, constants.O_RDONLY | (constants.O_NOFOLLOW ?? 0));
    const { size } = fstatSync(fd);
    const length = Math.min(size, SMALL_FILE_BYTES, budget.limit - budget.used);
    if (length < size) budget.exhausted = budget.exhausted || length < Math.min(size, SMALL_FILE_BYTES);
    const buffer = Buffer.alloc(Math.max(0, length));
    const read = length > 0 ? readSync(fd, buffer, 0, length, 0) : 0;
    budget.used += read;
    return buffer.subarray(0, read).toString('utf8');
  } catch {
    return null;
  } finally {
    if (fd !== undefined) closeSync(fd);
  }
};
const readJson = (path, budget) => {
  const text = readSmallFile(path, budget);
  if (text === null) return null;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
};
const entries = (directory) => {
  try {
    return readdirSync(directory, { withFileTypes: true });
  } catch {
    return null;
  }
};

const defaultExec = (file, args, options) => execFileSync(file, args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], ...options });

// The nearest `.git` (a directory, or the file a linked worktree carries) bounds the state root,
// so a worktree nested inside another checkout never reads that checkout's stale plans.
const nearestRoot = (startDir) => {
  const start = resolve(startDir);
  let current = start;
  for (;;) {
    if (existsSync(join(current, '.git'))) return current;
    const parent = dirname(current);
    if (parent === current) return start;
    current = parent;
  }
};

const worktreesOf = (cwd, exec) => {
  try {
    const out = exec('git', ['worktree', 'list', '--porcelain'], { cwd, timeout: GIT_TIMEOUT_MS });
    const paths = out.split('\n').filter((line) => line.startsWith('worktree ')).map((line) => line.slice(9).trim()).filter(Boolean);
    return paths.length ? paths : null;
  } catch {
    return null;
  }
};

const mtimeOf = (path) => {
  try {
    return lstatSync(path).mtimeMs;
  } catch {
    return null;
  }
};

// A plan scaffold nobody filled in: a row that is still a `<placeholder>`, or every row the same. A
// `<version>` inside inline code is the plan's own text, not a placeholder.
const isTemplate = (rows) => rows.some((row) => /<[^<>]{1,40}>/u.test(row.text.replace(/`[^`]*`/gu, ''))) || (rows.length > 1 && new Set(rows.map((row) => row.text.trim())).size === 1);

// A plan met once the read budget is spent is counted in `skipped.count`, so the brief can say so.
const plansIn = (root, budget, redact, local, skipped) => {
  const list = entries(join(root, 'plans'));
  if (!list) return null;
  return list.filter((entry) => entry.isFile() && entry.name.endsWith('.md')).sort((a, b) => a.name.localeCompare(b.name)).flatMap((entry) => {
    if (budget.used >= budget.limit) {
      skipped.count += 1;
      return [];
    }
    const path = join(root, 'plans', entry.name);
    const text = readSmallFile(path, budget);
    if (text === null) return [];
    // Column-zero `- [ ] N. title` and `- [ ] FN. title` rows; a non-numbered checkbox row
    // still counts, the same way the source collector counts every checkbox row.
    const rows = parsePlanTaskRows(text);
    if (!rows.length || isTemplate(rows)) return [];
    const open = rows.filter((row) => !row.checked);
    const done = rows.length - open.length;
    const heading = /^# +(.+?)\s*#*\s*$/mu.exec(text);
    // Only rows marked `IMPOSSIBLE:` left open: nothing the user can answer moves this plan.
    const impossibleOnly = open.length > 0 && open.every((row) => row.impossible);
    const summaryKo = summaryKoOf(text);
    // A plan whose `Status:` line says it was dropped is history, not open work.
    const dropped = droppedStatusOf(text);
    const northStar = parseNorthStar(text, rows);
    // Every row ticked: kept and marked complete, as finished work for the opener, never roadmap.
    return [{
      worktree: redact(root),
      plan: `plans/${entry.name}`,
      title: heading ? clipToWidth(redact(heading[1]), NAME_MAX) : null,
      local,
      complete: open.length === 0,
      changedMs: mtimeOf(path),
      rows: rows.map((row) => ({ checked: row.checked, title: clipToWidth(redact(row.text), NAME_MAX) })),
      current: open.length ? clipToWidth(redact(open[0].text), NAME_MAX) : null,
      progress: progressOf(done, rows.length, open.map((row) => clipToWidth(redact(row.text), NAME_MAX))),
      summaryKo: summaryKo ? clipToWidth(redact(summaryKo), NAME_MAX) : null,
      ...(dropped ? { dropped } : {}),
      ...(impossibleOnly ? { impossibleOnly, impossible: clipToWidth(redact(open[0].impossible), NAME_MAX) } : {}),
      ...(northStar ? { northStar: redactNorthStar(northStar, redact) } : {}),
    }];
  });
};

const redactNorthStar = (star, redact) => ({
  heading: clipToWidth(redact(star.heading), NAME_MAX),
  measures: star.measures.map((measure) => ({ ...measure, name: clipToWidth(redact(measure.name), 40), bar: clipToWidth(redact(measure.bar), 40) })),
  notes: star.notes.map((note) => ({ ...note, text: clipToWidth(redact(note.text), 60) })),
});

// Hermes keeps goals in `.hermes/lithermes/litgoal/`: one `goals.json` per session scope plus the
// legacy root one, each holding a `goals` list with `status` and per-criterion `status`.
const goalsOf = (root, budget, redact) => {
  const files = [];
  const legacy = join(root, '.hermes', 'lithermes', 'litgoal', 'goals.json');
  if (existsSync(legacy)) files.push(legacy);
  const scopes = entries(join(root, '.hermes', 'lithermes', 'litgoal', 'sessions'));
  if (scopes) {
    for (const scope of scopes) {
      if (!scope.isDirectory()) continue;
      const path = join(root, '.hermes', 'lithermes', 'litgoal', 'sessions', scope.name, 'goals.json');
      if (existsSync(path)) files.push(path);
    }
  }
  if (!files.length) return null;
  return files.flatMap((path) => {
    const store = readJson(path, budget);
    const goals = Array.isArray(store?.goals) ? store.goals : [];
    return goals.slice(0, GOAL_LIMIT).filter((goal) => goal && Array.isArray(goal.criteria)).map((goal) => {
      const criteria = goal.criteria.filter((criterion) => criterion && typeof criterion === 'object');
      const passed = criteria.filter((criterion) => criterion.status === 'pass');
      const remaining = criteria.filter((criterion) => criterion.status !== 'pass').map((criterion) => clipToWidth(redact(String(criterion.id ?? 'unknown')), NAME_MAX));
      // The board lists open criteria by their words, falling back to the id only when none is recorded.
      const remainingText = criteria.filter((criterion) => criterion.status !== 'pass')
        .map((criterion) => clipToWidth(redact(String(criterion.text ?? criterion.description ?? criterion.title ?? criterion.id ?? 'unknown').split('\n')[0]), NAME_MAX));
      return {
        worktree: redact(root),
        file: basename(dirname(path) === 'litgoal' ? path : dirname(path)),
        status: typeof goal.status === 'string' ? goal.status : 'unknown',
        objective: clipToWidth(redact(String(goal.objective ?? goal.title ?? 'unknown').split('\n')[0]), 120),
        progress: progressOf(passed.length, criteria.length, remaining),
        remainingText,
      };
    });
  });
};

// A Next item already marked finished: a tick, a checked box, a struck line, or DONE/SHIPPED
// written in capitals (lowercase "done" in ordinary prose stays open).
const finishedItem = (raw, line) =>
  /[✅✓]/u.test(line) || /^(?:[-*+]|\d+[.)])\s+\[[xX]\]/u.test(raw) || /^~~.*~~$/u.test(line) || /\b(?:DONE|SHIPPED)\b/u.test(line);

// The first open item under a `## Next` (or `## Next steps`) heading, its list marker removed.
const nextItemOf = (text) => {
  let inside = false;
  for (const raw of text.split('\n')) {
    const trimmed = raw.trim();
    if (/^#{1,6}\s/u.test(trimmed)) {
      if (inside) return null;
      inside = /^#{1,6}\s+next(?:\s+steps?)?$/iu.test(trimmed);
    } else if (inside && trimmed) {
      const item = trimmed.replace(/^(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?/u, '');
      if (!finishedItem(trimmed, item)) return item;
    }
  }
  return null;
};

// Only this worktree's own handoff offers a `next`, and only from its newest file: an old root
// HANDOFF.md never outranks a newer one (the dedicated `.handoff/HANDOFF.md` wins a tie).
// Another worktree's handoff never offers one.
const handoffsOf = (root, budget, redact, local) => {
  const files = (entries(root) ?? [])
    .filter((entry) => entry.isFile() && /^HANDOFF.*\.md$/u.test(entry.name))
    .map((entry) => join(root, entry.name));
  const dotted = join(root, '.handoff', 'HANDOFF.md');
  if (existsSync(dotted)) files.push(dotted);
  const read = files.map((path) => ({ path, text: readSmallFile(path, budget) ?? '', mtimeMs: mtimeOf(path) ?? 0 }));
  const newest = read.reduce((best, item) => (best === null || item.mtimeMs > best.mtimeMs || (item.mtimeMs === best.mtimeMs && item.path === dotted) ? item : best), null);
  return read.map((item) => {
    const headings = item.text.split('\n').slice(0, 40).filter((line) => /^#{1,3} /u.test(line)).map((line) => clipToWidth(redact(line), 100));
    const next = local && item === newest ? nextItemOf(item.text) : null;
    return { worktree: redact(root), file: basename(item.path), headings, local, next: next ? clipToWidth(redact(next), 120) : null };
  });
};

const commitsOf = (root, sinceMs, now, exec, redact) => {
  try {
    const since = new Date(now - sinceMs).toISOString();
    const branch = exec('git', ['rev-parse', '--abbrev-ref', 'HEAD'], { cwd: root, timeout: GIT_TIMEOUT_MS }).trim();
    const out = exec('git', ['log', `--since=${since}`, '--max-count=20', '--format=%H%x09%cI%x09%s'], { cwd: root, timeout: GIT_TIMEOUT_MS });
    return out.split('\n').filter(Boolean).map((line) => {
      const [hash, at, ...subject] = line.split('\t');
      return { worktree: redact(root), branch: redact(branch), hash: hash.slice(0, 7), at, atMs: Date.parse(at), subject: clipToWidth(redact(subject.join('\t')), 100) };
    });
  } catch {
    return null;
  }
};

// Uncommitted entries (`git status --porcelain`, untracked included) and commits ahead of the
// upstream; a worktree with no upstream counts no unpushed commits. Unreadable git reads null.
const gitStateOf = (root, exec, redact) => {
  try {
    const status = exec('git', ['status', '--porcelain=v1'], { cwd: root, timeout: GIT_TIMEOUT_MS });
    let unpushed = 0;
    try {
      unpushed = Number.parseInt(exec('git', ['rev-list', '--count', '@{upstream}..HEAD'], { cwd: root, timeout: GIT_TIMEOUT_MS }).trim(), 10) || 0;
    } catch {
      unpushed = 0;
    }
    // `.hermes/` holds this collector's own next-step record and the plugin's state: never a change to commit.
    const changes = status.split('\n').filter((entry) => entry.trim() && !/^\S{0,2}\s+"?\.hermes(?:\/|"?$)/u.test(entry));
    return [{ worktree: redact(root), uncommitted: changes.length, unpushed }];
  } catch {
    return null;
  }
};

// The adhd stack file the Python hooks write: active disciplines per session. Hermes has no
// pausable stack, so frames are active or finished and carry no k/n; progress reads `unknown`.
const stacksOf = (root, budget, redact) => {
  const stack = readJson(join(root, '.hermes', 'lithermes', 'adhd', 'stack.json'), budget);
  const sessions = stack && typeof stack === 'object' && stack.sessions && typeof stack.sessions === 'object' ? stack.sessions : null;
  if (!sessions) return null;
  return Object.entries(sessions).flatMap(([sessionId, record]) => {
    const frames = record && Array.isArray(record.frames) ? record.frames : [];
    return frames.slice(0, 3).map((frame) => ({
      worktree: redact(root),
      sessionId: typeof sessionId === 'string' ? sessionId : null,
      id8: typeof sessionId === 'string' ? sessionId.slice(0, 8) : 'unknown',
      skill: typeof frame?.skill === 'string' ? frame.skill : 'unknown',
      stage: typeof frame?.stage === 'string' ? frame.stage : 'unknown',
      role: 'spine',
      status: frame?.status === 'finished' ? 'finished' : 'active',
      at: typeof frame?.at === 'string' ? frame.at : 'unknown',
      progress: progressOf(null, null),
    }));
  });
};

// Hermes start-work state: newest `runs/*/state.json` with `command: start-work` (a run has no
// status field, so an unfinished plan reads active and a finished plan reads done), plus
// bounded-work `work/*/state.json` records, which carry a real status, plus the `parked.json`
// beside each. A call outside the grants is parked and the run stays active; only a session
// release still pauses a run (a `continue-session` boundary). A pause at any other boundary was
// written before parking existed and reads as active with that step parked, the way the next
// locked read in Python migrates it.
const anyOpenPlan = (root, budget) => (entries(join(root, 'plans')) ?? [])
  .filter((entry) => entry.isFile() && entry.name.endsWith('.md'))
  .some((entry) => {
    const text = readSmallFile(join(root, 'plans', entry.name), budget);
    return text !== null && parsePlanTaskRows(text).some((row) => !row.checked);
  });

const startWorkOf = (root, budget, redact) => {
  const items = [];
  const runs = entries(join(root, '.hermes', 'lithermes', 'runs')) ?? [];
  let newestRun = null;
  for (const entry of runs) {
    if (!entry.isDirectory()) continue;
    const state = readJson(join(root, '.hermes', 'lithermes', 'runs', entry.name, 'state.json'), budget);
    if (!state || state.command !== 'start-work') continue;
    if (!newestRun || String(state.created_at ?? '') > String(newestRun.created_at ?? '')) newestRun = state;
  }
  if (newestRun) {
    const plan = typeof newestRun.plan === 'string' && newestRun.plan ? newestRun.plan : null;
    const planText = plan ? readSmallFile(plan, budget) : null;
    const rows = planText === null ? [] : parsePlanTaskRows(planText);
    const open = rows.filter((row) => !row.checked);
    // The run's own plan decides. A record from before the plan path was kept is guessed done
    // only when no plan in the folder has an open row.
    const finished = plan ? rows.length > 0 && !open.length : !anyOpenPlan(root, budget);
    items.push({
      worktree: redact(root),
      workId: `run-${String(newestRun.run_id ?? 'unknown').slice(0, 16)}`,
      plan: plan ? redact(plan) : 'unknown',
      status: finished ? 'done' : 'active',
      atMs: Date.parse(String(newestRun.created_at ?? '')),
      // A start-work run records no session, so it is never assumed to be this session's.
      sessionId: null,
      id8: 'unknown',
      progress: rows.length
        ? progressOf(rows.length - open.length, rows.length, open.map((row) => clipToWidth(redact(row.text), NAME_MAX)))
        : progressOf(null, null),
    });
  }
  const works = entries(join(root, '.hermes', 'lithermes', 'work')) ?? [];
  for (const entry of works) {
    if (!entry.isDirectory()) continue;
    const state = readJson(join(root, '.hermes', 'lithermes', 'work', entry.name, 'state.json'), budget);
    if (!state || typeof state !== 'object') continue;
    const status = state.status;
    if (!['active', 'paused', 'completed'].includes(status)) continue;
    const plan = typeof state.plan === 'string' && state.plan ? state.plan : null;
    const planText = plan ? readSmallFile(plan, budget) : null;
    const rows = planText === null ? [] : parsePlanTaskRows(planText);
    const open = rows.filter((row) => !row.checked);
    const steps = Array.isArray(state.progress) ? state.progress : [];
    const passed = steps.filter((item) => item && typeof item === 'object' && item.status === 'pass').length;
    const pausedAt = state.status === 'paused' && state.boundary && typeof state.boundary === 'object' ? state.boundary : null;
    const boundary = pausedAt && pausedAt.action === 'continue-session' ? pausedAt : null;
    const sidecar = readJson(join(root, '.hermes', 'lithermes', 'work', entry.name, 'parked.json'), budget);
    const parked = (Array.isArray(sidecar?.entries) ? sidecar.entries.length : 0) + (pausedAt && !boundary ? 1 : 0);
    const owner = typeof state.active_session_id === 'string' && state.active_session_id ? state.active_session_id : null;
    items.push({
      worktree: redact(root),
      workId: typeof state.work_id === 'string' ? state.work_id : entry.name,
      plan: plan ? redact(plan) : 'unknown',
      status: pausedAt && !boundary ? 'active' : status,
      ...(parked ? { parked } : {}),
      atMs: Date.parse(String(state.updated_at ?? state.created_at ?? '')),
      sessionId: owner,
      id8: owner ? owner.slice(0, 8) : 'unknown',
      ...(Number.isInteger(state.revision) ? { revision: state.revision } : {}),
      ...(boundary ? { pendingBoundary: { boundary: clipToWidth(redact(String(boundary.id ?? 'unknown')), NAME_MAX) } } : {}),
      progress: steps.length
        ? progressOf(passed, steps.length)
        : rows.length
          ? progressOf(rows.length - open.length, rows.length, open.map((row) => clipToWidth(redact(row.text), NAME_MAX)))
          : progressOf(null, null),
    });
  }
  return items.length ? items : null;
};

// Bounded-work runs the user cancelled: a plan whose run ended this way and is still open is a
// question for the user (start it again or drop it). A run that ended after the cancel means the
// user moved on, so only the last run to end can ask.
const endedRunsOf = (root, budget, redact) => {
  const works = entries(join(root, '.hermes', 'lithermes', 'work'));
  if (!works) return null;
  const ended = [];
  for (const entry of works) {
    if (!entry.isDirectory()) continue;
    const state = readJson(join(root, '.hermes', 'lithermes', 'work', entry.name, 'state.json'), budget);
    if (!state || typeof state !== 'object' || !['cancelled', 'completed'].includes(state.status) || typeof state.plan !== 'string' || !state.plan) continue;
    const atMs = Date.parse(String(state.updated_at ?? ''));
    if (Number.isFinite(atMs)) ended.push({ worktree: redact(root), plan: `plans/${basename(state.plan)}`, status: state.status, atMs });
  }
  const last = Math.max(...ended.map((run) => run.atMs));
  return ended.filter((run) => run.status === 'cancelled' && run.atMs === last).map(({ worktree, plan, atMs }) => ({ worktree, plan, atMs }));
};

// Commits a worktree holds that its upstream does not, read without taking git's index lock.
const aheadOf = (tree, exec) => {
  try {
    const count = Number.parseInt(exec('git', ['rev-list', '--count', '@{upstream}..HEAD'], { cwd: tree, timeout: GIT_TIMEOUT_MS }).trim(), 10);
    return Number.isInteger(count) && count >= 0 ? count : null;
  } catch {
    return null;
  }
};

// Unpushed commits: every git worktree read above, plus each worktree folder the HANDOFF names
// (`.worktrees/<dir>` holding its own `.git`), so a non-git umbrella still sees its lanes' commits.
const WORKTREE_MENTION = /(?<![A-Za-z0-9_/-])(\.?worktrees\/[A-Za-z0-9_-][A-Za-z0-9._-]{0,79})/gu;
const PUSH_MENTIONS_MAX = 24;
const pushesOf = (start, gitState, handoffText, exec, redact) => {
  const seen = new Set();
  const out = [];
  for (const item of gitState ?? []) {
    const name = clipToWidth(redact(basename(item.worktree)), 40);
    seen.add(name);
    if (item.unpushed > 0) out.push({ name, ahead: item.unpushed });
  }
  const mentions = handoffText ? [...new Set([...handoffText.matchAll(WORKTREE_MENTION)].map((match) => match[1].replace(/\.+$/u, '')))].slice(0, PUSH_MENTIONS_MAX) : [];
  for (const mention of mentions) {
    const tree = join(start, mention);
    const name = clipToWidth(redact(basename(tree)), 40);
    if (seen.has(name)) continue;
    seen.add(name);
    if (!existsSync(join(tree, '.git'))) continue;
    const ahead = aheadOf(tree, exec);
    if (ahead > 0) out.push({ name, ahead });
  }
  return out;
};

// The HANDOFF parts the journey reads, redacted; a lane's report is only checked for existence.
const reportExists = (path) => {
  try {
    return lstatSync(path).isFile();
  } catch {
    return false;
  }
};
const redactHandoff = (handoff, redact, start, home) => ({
  title: handoff.title ? clipToWidth(redact(handoff.title), 160) : null,
  steps: handoff.steps.map((step) => ({ ...step, text: clipToWidth(redact(step.text), 160) })),
  lanes: handoff.lanes.map((lane) => {
    const path = lane.report ? (lane.report.startsWith('~/') ? join(home, lane.report.slice(2)) : isAbsolute(lane.report) ? lane.report : join(start, lane.report)) : null;
    return { id: clipToWidth(redact(lane.id), 8), work: clipToWidth(redact(lane.work), 40), report: path ? reportExists(path) : null };
  }),
});

const insideAny = (dir, roots) =>
  typeof dir === 'string' && dir !== '' && roots.some((root) => dir === root || dir.startsWith(`${root}/`));

// `herdr agent list` prints one JSON document. An agent is a lane when it is working or blocked
// with its cwd inside one of this repo's worktrees; this pane is never a lane.
// Anything unreadable leaves herdr `unknown` with no lanes.
const herdrOf = (env, exec, redact, roots) => {
  if (env.HERDR_ENV !== '1') return { status: 'unknown', agents: [] };
  try {
    const out = exec('herdr', ['agent', 'list'], { timeout: HERDR_TIMEOUT_MS });
    const listed = JSON.parse(out)?.result?.agents;
    if (!Array.isArray(listed)) return { status: 'unknown', agents: [] };
    const agents = listed.slice(0, 40).filter((agent) => agent && typeof agent === 'object').map((agent) => {
      const status = typeof agent.agent_status === 'string' ? agent.agent_status : 'unknown';
      const pane = typeof agent.pane_id === 'string' ? agent.pane_id : 'unknown';
      // Only where the agent works counts: a herdr workspace spans repos, so sharing it is no proof.
      const here = insideAny(agent.cwd, roots) || insideAny(agent.foreground_cwd, roots);
      const session = typeof agent.agent_session?.value === 'string' ? agent.agent_session.value : null;
      return {
        agent: clipToWidth(redact(String(agent.agent ?? 'unknown')), 40),
        status,
        title: agent.terminal_title_stripped ? clipToWidth(redact(String(agent.terminal_title_stripped).split('\n')[0]), 60) : null,
        pane: clipToWidth(redact(pane), 40),
        lane: ['working', 'blocked'].includes(status) && Boolean(here) && !(env.HERDR_PANE_ID && pane === env.HERDR_PANE_ID),
        sessionId: session,
      };
    });
    return { status: 'ok', agents };
  } catch {
    return { status: 'unknown', agents: [] };
  }
};

// Lanes: other live sessions of this repo (active or waiting on the user) plus herdr lane agents;
// an agent whose session is already counted, or is this session, counts once or not at all.
const lanesOf = (sessions, herdr, sessionId) => {
  const others = sessions.filter((session) => session.sessionId !== sessionId && ['active', 'waiting-on-user'].includes(session.status));
  const counted = new Set(others.map((session) => session.sessionId));
  const agents = herdr.agents.filter((agent) => agent.lane && !(agent.sessionId && (counted.has(agent.sessionId) || agent.sessionId === sessionId)));
  const waiting = others.find((session) => session.status === 'waiting-on-user');
  return {
    count: others.length + agents.length,
    sessions: others.map((session) => session.id8),
    agents: agents.map((agent) => agent.pane),
    waiting: waiting ? waiting.id8 : null,
  };
};

const known = (list) => (list === null ? 'unknown' : 'ok');
// A run records its plan as an absolute path; inside its own worktree it reads `plans/<f>.md`.
const planInWorktree = (worktree, plan) => (plan.startsWith(`${worktree}/`) ? plan.slice(worktree.length + 1) : plan);
const statusRank = { 'waiting-on-user': 0, active: 1, ended: 2, unknown: 3 };

/**
 * Collects the brief. Options: `cwd`, `here` (cwd only), `since` (`7d`), `max` (12), `sessionId`
 * (this session, for the next step and waiting state), `env`, `now`, `exec` (git/herdr/sqlite3 runner).
 */
export const collectAdhd = ({
  cwd = process.cwd(),
  here = false,
  since = DEFAULT_SINCE,
  max = DEFAULT_MAX,
  sessionId = null,
  env = process.env,
  now = Date.now(),
  exec = defaultExec,
  record = true,
  lang = 'en',
  detail = false,
  width = 100,
} = {}) => {
  const home = env.HOME || homedir();
  const redact = makeRedactor({ env, home });
  const budget = makeBudget();
  const sinceMs = parseSince(since) ?? parseSince(DEFAULT_SINCE);
  const limit = Number.isInteger(max) && max > 0 ? Math.min(max, 50) : DEFAULT_MAX;
  const start = normalizeRoot(resolve(cwd));
  const stateRoot = nearestRoot(start);
  const listed = here ? null : worktreesOf(start, exec);
  const roots = [...new Set([start, ...(here ? [] : listed ?? [stateRoot])])];

  // The small on-disk records first, so the session transcripts read after them cannot spend
  // the budget a plan or handoff needs.
  const collectEach = (read) => {
    const results = roots.map(read);
    return results.every((value) => value === null) ? null : results.flatMap((value) => value ?? []);
  };
  const isLocal = (root) => resolve(root) === stateRoot || resolve(root) === start;
  const plansSkipped = { count: 0 };
  const plans = collectEach((root) => plansIn(root, budget, redact, isLocal(root), plansSkipped));
  const litgoal = collectEach((root) => {
    const goals = goalsOf(root, budget, redact);
    return goals ? goals.map((goal) => ({ ...goal, local: isLocal(root) })) : null;
  });
  const handoffs = roots.flatMap((root) => handoffsOf(root, budget, redact, resolve(root) === start));
  const workflows = collectEach((root) => stacksOf(root, budget, redact));
  const startWork = collectEach((root) => startWorkOf(root, budget, redact));
  const endedRuns = collectEach((root) => endedRunsOf(root, budget, redact));

  const found = findHermesSessions(hermesStorePath(env), roots, { exec });
  const sessions = [];
  // What the verdict card's coverage line reports: sessions in the store this run did not read.
  const notRead = { budget: 0, limit: 0, unreadable: 0 };
  for (const entry of found.sessions) {
    // The store lists sessions newest first: one quiet longer than the window ends the walk, and
    // none after it counts as unread.
    const activity = Number(entry.row?.last_activity_at ?? entry.row?.started_at);
    const activityMs = Number.isFinite(activity) && activity > 0 ? (activity > 1e12 ? activity : activity * 1000) : null;
    if (activityMs !== null && now - activityMs > sinceMs) break;
    if (sessions.length >= limit) {
      notRead.limit += 1;
      continue;
    }
    if (budget.exhausted) {
      notRead.budget += 1;
      continue;
    }
    const messages = readHermesMessages(hermesStorePath(env), entry.sessionId, budget, { exec });
    if (!messages) notRead[budget.exhausted ? 'budget' : 'unreadable'] += 1;
    const session = messages ? hermesSessionRecord(entry, messages, { redact, now }) : null;
    if (!session || (session.lastMs !== null && now - session.lastMs > sinceMs)) continue;
    if (here && session.cwd && resolve(session.cwd) !== start) continue;
    sessions.push(session);
  }

  const commits = collectEach((root) => commitsOf(root, sinceMs, now, exec, redact));
  const gitState = collectEach((root) => gitStateOf(root, exec, redact));
  const herdr = herdrOf(env, exec, redact, roots.map((root) => resolve(root)));

  // A session waits on the user when it asked something, or holds a paused run.
  for (const session of sessions) {
    const work = (startWork ?? []).find((item) => item.sessionId === session.sessionId);
    if (work?.status === 'paused') {
      session.status = 'waiting-on-user';
      session.waitingReason = 'bounded-work boundary';
    }
    const top = work;
    session.progress = top?.progress ?? progressOf(null, null);
    session.done.commits = (commits ?? [])
      .filter((commit) => session.lastMs !== null && Date.parse(session.started) <= commit.atMs && commit.atMs <= session.lastMs + 5 * 60_000
        && (session.branch === 'unknown' || commit.branch === session.branch))
      .slice(0, 5)
      .map(({ hash, subject }) => ({ hash, subject }));
  }
  sessions.sort((a, b) => statusRank[a.status] - statusRank[b.status] || (b.lastMs ?? 0) - (a.lastMs ?? 0));
  const lanes = lanesOf(sessions, herdr, sessionId);

  // Open plans changed inside the window are listed, this worktree's first, then the most recently
  // changed, up to a short cap; a stale plan is left out here and elsewhere. The roadmap gauge
  // counts this worktree only, since a sum over unrelated branches measures nothing.
  const recent = (plan) => plan.changedMs !== null && now - plan.changedMs <= sinceMs;
  const orderedPlans = (plans ?? [])
    .filter((plan) => !plan.complete && !plan.dropped && recent(plan))
    .sort((a, b) => Number(b.local) - Number(a.local) || (b.changedMs ?? 0) - (a.changedMs ?? 0));
  const shownPlans = orderedPlans.slice(0, PLAN_LIMIT);
  const localGoals = (litgoal ?? []).filter((goal) => goal.local);
  const roadmapItems = [...orderedPlans.filter((plan) => plan.local).map((plan) => plan.progress), ...localGoals.filter((goal) => goal.status !== 'complete').map((goal) => goal.progress)];
  // The north star: the plan a HANDOFF `north-star:` line names, else the newest plan with a
  // north-star section. Only this folder's plans count, and a dropped or superseded one sets no star.
  const handoffText = readSmallFile(join(start, 'HANDOFF.md'), budget);
  const handoffJourney = handoffText === null ? null : parseHandoffJourney(handoffText);
  const starPlans = (plans ?? []).filter((plan) => plan.local && !plan.dropped && plan.northStar);
  const pointed = handoffJourney?.northStarPointer ? starPlans.find((plan) => plan.plan === handoffJourney.northStarPointer) : null;
  const starPlan = pointed ?? [...starPlans].sort((a, b) => (b.changedMs ?? 0) - (a.changedMs ?? 0))[0] ?? null;
  const northStar = starPlan ? { plan: starPlan.plan, title: starPlan.title, ...starPlan.northStar } : null;
  for (const plan of plans ?? []) delete plan.northStar;
  const data = {
    version: 1,
    generatedAt: new Date(now).toISOString(),
    scope: { here, since: sinceMs === parseSince(since) ? since : DEFAULT_SINCE, max: limit, worktrees: roots.map(redact) },
    sources: {
      sessions: found.status,
      litgoal: known(litgoal),
      plans: known(plans),
      handoffs: handoffs.length ? 'ok' : 'unknown',
      git: known(commits),
      gitState: known(gitState),
      workflowStack: known(workflows),
      startWork: known(startWork),
      herdr: herdr.status,
    },
    budget: { bytesRead: budget.used, limit: budget.limit, exhausted: budget.exhausted },
    coverage: { notRead },
    summary: {
      sessions: sessions.length,
      waitingOnUser: sessions.filter((session) => session.status === 'waiting-on-user').length,
      active: sessions.filter((session) => session.status === 'active').length,
    },
    sessions: sessions.map(({ cwd: _cwd, lastMs: _lastMs, sessionId: id, ...rest }) => ({ ...rest, self: Boolean(sessionId) && id === sessionId })),
    roadmap: {
      plans: shownPlans,
      plansOmitted: orderedPlans.length - shownPlans.length,
      plansSkipped: plansSkipped.count,
      litgoal: litgoal ?? [],
      progress: roadmapItems.length ? aggregateProgress(roadmapItems) : progressOf(null, null),
    },
    // Finished inside the window: start-work runs whose plan is fully ticked, completed bounded
    // work, and plans with every row ticked.
    finished: {
      runs: (startWork ?? [])
        .filter((work) => ['done', 'completed'].includes(work.status) && Number.isFinite(work.atMs) && now - work.atMs <= sinceMs)
        .map(({ worktree, plan, workId, atMs }) => ({ worktree, plan: planInWorktree(worktree, plan), workId, at: new Date(atMs).toISOString() })),
      plans: (plans ?? []).filter((plan) => plan.complete && recent(plan)).map(({ worktree, plan, title, summaryKo, local, changedMs, rows, progress }) => ({ worktree, plan, title, summaryKo, local, changedMs, rows, progress, gauge: progress.gauge })),
    },
    // Plans whose `Status:` line says they were dropped: history, not open work.
    droppedPlans: (plans ?? []).filter((plan) => plan.dropped && !plan.complete && recent(plan)).map(({ worktree, plan, title, dropped }) => ({ worktree, plan, title, dropped })),
    // Open plans nobody touched for seven days or more: a reminder to resume or drop each one.
    stalePlans: (plans ?? [])
      .filter((plan) => !plan.complete && !plan.dropped && plan.changedMs !== null && now - plan.changedMs >= STALE_MS)
      .sort((a, b) => Number(b.local) - Number(a.local) || (b.changedMs ?? 0) - (a.changedMs ?? 0))
      .slice(0, STALE_LIMIT)
      .map(({ worktree, plan, title, local, changedMs }) => ({ worktree, plan, title, local, days: Math.floor((now - changedMs) / 86_400_000) })),
    gitState: gitState ?? [],
    workflows: (workflows ?? []).map((frame) => ({ ...frame, self: Boolean(sessionId) && frame.sessionId === sessionId })),
    startWork: startWork ?? [],
    handoffs,
    commits: (commits ?? []).slice(0, 20).map(({ atMs: _atMs, ...commit }) => commit),
    herdr: { status: herdr.status, enabled: env.HERDR_ENV === '1', agents: herdr.agents.map(({ sessionId: _sessionId, ...agent }) => agent) },
    lanes,
  };
  const next = chooseNextStep(data, sessionId);
  data.next = next;
  data.nextRecorded = false;
  if (record && sessionId) {
    try {
      // The record lives beside the working directory the hook reads (`go`
      // uses `Path.cwd()`), not at the git root: a brief run from a
      // subdirectory must be continued from that same directory.
      writeNextStep(start, sessionId, next, new Date(now));
      data.nextRecorded = true;
    } catch {
      data.nextRecorded = false;
    }
  }
  // The journey reads the run records before their session ids and times are dropped below.
  data.journey = buildJourney(data, {
    folder: redact(basename(start)),
    now,
    sinceMs,
    handoff: handoffJourney ? redactHandoff(handoffJourney, redact, start, home) : null,
    handoffChangedMs: mtimeOf(join(start, 'HANDOFF.md')),
    northStar,
    cancelled: (endedRuns ?? []).filter((run) => now - run.atMs <= sinceMs),
    pushes: pushesOf(start, gitState, handoffText, exec, redact),
  });
  for (const frame of data.workflows) delete frame.sessionId;
  for (const work of data.startWork) {
    work.self = Boolean(sessionId) && work.sessionId === sessionId;
    delete work.sessionId;
    delete work.atMs;
  }
  // The board is drawn last, from the finished record, so it shows exactly what the JSON holds.
  // The per-session brief rides under it only when the user asked for detail.
  data.board = renderBoard(data, lang, { width });
  if (detail) data.board.detailText = renderAdhd(data, width, sessionId);
  return data;
};

const line = (text, width) => clipToWidth(text, width);
const remainingLine = (names, width) => {
  if (!names.length || (names.length === 1 && names[0] === 'unknown')) return null;
  let out = '  left:';
  for (let index = 0; index < names.length; index += 1) {
    const name = names[index];
    const piece = ` ${name}${index < names.length - 1 ? ',' : ''}`;
    if (displayWidth(out + piece) > width - 4) return `${out} …(+${names.length - index})`;
    out += piece;
  }
  return out;
};

const STATUS_BADGE = { 'waiting-on-user': '● waiting on you', active: '▶ active', ended: '✓ ended', unknown: '○ unknown' };

const toolsLine = (tools) => {
  const names = Object.entries(tools ?? {}).sort((a, b) => b[1] - a[1]);
  return names.length ? names.map(([name, count]) => (count > 1 ? `${name} ×${count}` : name)).join(' · ') : null;
};

// Hermes has no typed `go`: the next step names a slash command when one continues the work
// (`/start-work plans/<f>.md`), otherwise the user answers in chat.
const sessionNext = (session, data) => {
  const boundary = (data.startWork ?? []).find((item) => item.id8 === session.id8 && item.status === 'paused' && item.pendingBoundary);
  if (boundary) return 'its session ended: hand it on with `/lit-loop resume … --grant continue-session@<root>`, or type `lit cancel`';
  if (session.status === 'waiting-on-user') return 'answer its question';
  return null;
};

/** One session card: status badge, goal in plain words, gauge or known-facts line, done, next. */
const sessionCard = (session, data, push) => {
  push(`== ${STATUS_BADGE[session.status] ?? session.status} · ${session.id8} · ${session.title}`);
  for (const ask of session.asked.filter((text) => text !== 'unknown').slice(0, 2)) push(`asked: ${ask}`);
  const { gauge: pace, remaining } = session.progress;
  push(pace.startsWith('[▉') || pace.startsWith('[░') ? `${pace} · left: ${remaining.filter((name) => name !== 'unknown').join(', ') || '—'}` : `${pace}${remaining.filter((name) => name !== 'unknown').length ? ` · ${remaining.filter((name) => name !== 'unknown').join(', ')}` : ''}`);
  if (session.status === 'active' && session.lastTool) {
    const target = session.lastTool.target ? ` "${clipToWidth(session.lastTool.target, 50)}"` : '';
    push(`now: ${session.lastTool.tool}${target}`);
  }
  const tools = toolsLine(session.done.tools);
  const commits = session.done.commits.map((commit) => `${commit.hash} ${commit.subject}`);
  if (tools || commits.length) push(`did: ${[tools, ...commits].filter(Boolean).join(' · ')}`);
  const next = sessionNext(session, data);
  if (next) push(`next: ${next}`);
};

const planMark = (plan) => (plan.progress.total !== null && plan.progress.done >= plan.progress.total ? '✓' : plan.current ? '▶' : '○');

const ENDED_ROWS = 8;
const placeOf = (session) => (session.worktree && session.worktree !== 'unknown' ? basename(String(session.worktree)) : 'unknown');
const goalOf = (session) => (session.title && session.title !== 'unknown' ? session.title : session.asked?.[0] ?? 'unknown');

/** Largest unit since `lastMs`, for the ended table's ago column. */
const ageOf = (lastMs, nowMs) => {
  if (!Number.isFinite(lastMs) || !Number.isFinite(nowMs)) return '·';
  const seconds = Math.max(0, Math.floor((nowMs - lastMs) / 1000));
  if (seconds >= 86400) return `${Math.floor(seconds / 86400)}d`;
  if (seconds >= 3600) return `${Math.floor(seconds / 3600)}h`;
  if (seconds >= 60) return `${Math.floor(seconds / 60)}m`;
  return `${seconds}s`;
};

/** Ended sessions, one table row each, newest first: history, not something to read now. */
const endedTable = (sessions, nowMs) => {
  const cell = (text) => text || '·';
  const rows = sessions.slice(0, ENDED_ROWS).map((session) => {
    const commits = session.done?.commits?.length ?? 0;
    const tools = toolsLine(session.done?.tools);
    const done = commits ? `${commits} commit${commits === 1 ? '' : 's'}` : tools ? `used ${tools}` : '·';
    const at = Date.parse(session.last);
    return `| ${session.id8} | ${cell(clipToWidth(placeOf(session), 20))} | ${cell(clipToWidth(goalOf(session), 44))} | ${cell(Number.isFinite(at) ? ageOf(at, nowMs) : '·')} | ${cell(done)} |`;
  });
  const more = sessions.length > ENDED_ROWS ? [`…(+${sessions.length - ENDED_ROWS} more ended)`] : [];
  return ['| id | where | goal | ago | done |', '|---|---|---|---|---|', ...rows, ...more];
};

/**
 * The three opening lines, from records only. Done: this worktree's newest commits in the window
 * (two at most), then its finished start-work runs and fully ticked plans (three items in all).
 * Doing: this session's active frame, else its own running start-work, else the newest active
 * session's goal, else another session's running start-work. Next: the same step the box names.
 */
const openerLines = (data, nextText) => {
  const local = data.scope.worktrees[0];
  const runs = (data.finished?.runs ?? []).filter((run) => run.worktree === local);
  const runPlans = new Set(runs.map((run) => run.plan));
  const finished = [
    ...(data.commits ?? []).filter((commit) => commit.worktree === local).slice(0, 2).map((commit) => commit.subject),
    ...runs.map((run) => `${run.plan} (start-work complete)`),
    ...(data.finished?.plans ?? []).filter((plan) => plan.worktree === local && !runPlans.has(plan.plan)).map((plan) => `${plan.plan} ${plan.gauge}`),
  ];
  const done = [...new Set(finished)].slice(0, 3).join('; ') || 'nothing finished in this window';
  const frame = (data.workflows ?? []).filter((item) => item.self && item.status === 'active').at(-1);
  const running = (data.startWork ?? []).filter((item) => item.status === 'active');
  const work = running.find((item) => item.self);
  const active = (data.sessions ?? []).find((session) => session.status === 'active');
  // Parked steps ride on the run line: the run is still going, they are not a step of their own.
  const parked = (item) => (item.parked ? ` · ${item.parked} parked` : '');
  const doing = frame
    ? [frame.skill, frame.stage].filter((part) => part && part !== 'unknown').join(' · ')
    : work
      ? `start-work ${planInWorktree(work.worktree, work.plan)} ${work.progress.gauge}${parked(work)}`
      : active
        ? clipToWidth(goalOf(active), 80)
        : running[0]
          ? `start-work ${planInWorktree(running[0].worktree, running[0].plan)} ${running[0].progress.gauge}${parked(running[0])}${running[0].id8 === 'unknown' ? '' : ' (another session)'}`
          : 'nothing running';
  return [`Done so far: ${done}`, `Doing now: ${doing}`, `Next: ${nextText}`];
};

/** Plain-text brief: opener, headline, cards for live sessions, ended table, roadmap, one next step in a box. */
export const renderAdhd = (data, width = 100, sessionId = null) => {
  const out = [];
  const push = (text) => out.push(line(text, width));
  const waiting = data.next.kind === 'wait-lanes';
  const recorded = data.next.kind !== 'none' && !waiting;
  // With no runnable step on record, the suggestion ranks live signals (a session waiting on the
  // user, lanes at work) and open plan items ahead of this worktree's HANDOFF.md `## Next` item.
  const step = recorded
    ? data.next
    : waiting
      ? { kind: 'suggest', label: 'wait for lanes', say: waitText(data.next.target.lanes, data.next.target.waiting), command: null }
      : suggestNext(data, sessionId);
  const stepName = recorded ? data.next.kind.replace(/-/gu, ' ') : step.label;
  const stepSay = recorded && data.next.say ? ` (say "${data.next.say}")` : '';
  const stepRun = step.command ? ` (run ${step.command})` : recorded ? '' : ' (continue in chat)';
  const target = recorded ? data.next.target?.plan ?? data.next.target?.workId ?? '' : '';
  const nextText = recorded ? `${stepName}${target ? `: ${target}` : ''}${stepSay}${stepRun}` : `${step.say}${stepRun}`;
  // While other lanes work, `go` has nothing to start. An own run is held back
  // before it is recorded, so this line covers that case too.
  const holdGo = (data.lanes?.count ?? 0) > 0 && !recorded;
  for (const opener of openerLines(data, nextText)) push(opener);
  push(`lit-adhd: ${data.summary.sessions} session(s) · ${data.summary.waitingOnUser} waiting on you · next: ${stepName}${stepSay}${stepRun}`);
  const live = data.sessions.filter((session) => session.status !== 'ended');
  const ended = data.sessions.filter((session) => session.status === 'ended');
  const groups = new Map();
  for (const session of live) {
    const key = session.worktree && session.worktree !== 'unknown' ? session.worktree : '';
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(session);
  }
  for (const [worktree, groupSessions] of groups) {
    if (groups.size > 1 && worktree) push(`-- ${basename(worktree)} --`);
    for (const session of groupSessions) sessionCard(session, data, push);
  }
  if (ended.length) {
    push(`-- ended · ${ended.length} --`);
    for (const row of endedTable(ended, Date.parse(data.generatedAt))) push(row);
  }
  if (data.roadmap.plans.length || data.roadmap.litgoal.length) {
    push('-- roadmap --');
    for (const plan of data.roadmap.plans) {
      const head = `${plan.local ? '' : `${basename(plan.worktree)}: `}${plan.plan} ${plan.progress.gauge}`;
      push(planMark(plan) === '✓' ? `✓ ${head}` : plan.current ? `▶ ${head} now: ${plan.current}` : `○ ${head}`);
      const left = remainingLine(plan.progress.remaining.filter((name) => name !== 'unknown' && name !== plan.current), width);
      if (left) push(`  ○ later: ${left.replace(/^  left: /, '')}`);
    }
    if (data.roadmap.plansOmitted) push(`  …(+${data.roadmap.plansOmitted} more open plans)`);
    for (const goal of data.roadmap.litgoal) push(`○ litgoal ${goal.progress.gauge} ${goal.objective}`);
    for (const commit of data.commits.slice(0, 5)) push(`✓ ${commit.hash} ${commit.at.slice(0, 10)} ${commit.subject}`);
  }
  push(`-- next --\n> ${nextText}.`);
  const unknownSources = Object.entries(data.sources).filter(([, status]) => status !== 'ok').map(([name]) => name);
  if (unknownSources.length) push(`unknown: ${unknownSources.join(', ')}`);
  const skipped = data.roadmap.plansSkipped ?? 0;
  if (skipped) push(`${skipped} ${skipped === 1 ? 'plan was' : 'plans were'} not read (read budget used up)`);
  if (holdGo) push('Do not type `go` until they finish.');
  return `${out.join('\n')}\n`;
};

export { renderBoard };

// The verdict card's "since your last look" cursor: one small file per repository in the Hermes
// profile (HERMES_HOME, else ~/.hermes), outside every worktree. It moves only after a card was printed.
export const adhdCursorPath = (env, cwd) => {
  const home = env.HERMES_HOME || join(env.HOME || homedir(), '.hermes');
  const key = createHash('sha256').update(nearestRoot(normalizeRoot(resolve(cwd)))).digest('hex').slice(0, 16);
  return join(home, 'lithermes', 'adhd', `cursor-${key}.json`);
};

const readCursor = (path) => {
  try {
    const cursor = JSON.parse(readFileSync(path, 'utf8'));
    return cursor && typeof cursor === 'object' && typeof cursor.at === 'string' ? cursor : null;
  } catch {
    return null;
  }
};

const writeCursor = (path, cursor) => {
  try {
    mkdirSync(dirname(path), { recursive: true });
    const staging = `${path}.${process.pid}.tmp`;
    writeFileSync(staging, `${JSON.stringify(cursor)}\n`);
    renameSync(staging, path);
  } catch {
    // A cursor that cannot be written only means the next card shows the same baseline.
  }
};

// The colour depth a terminal gets: `plain` with NO_COLOR or TERM=dumb, the user's own word from
// LITHERMES_HUD_COLOR_DEPTH (or the older LITHERMES_HUD_COLOR), else truecolor where the terminal
// announces it and 256 colours otherwise.
const colourDepth = (env) => {
  if (Object.hasOwn(env, 'NO_COLOR') || /^dumb$/iu.test(String(env.TERM ?? ''))) return 'plain';
  for (const key of ['LITHERMES_HUD_COLOR_DEPTH', 'LITHERMES_HUD_COLOR']) {
    const word = String(env[key] ?? '').trim().toLowerCase();
    if (['plain', '16', '256', 'truecolor'].includes(word)) return word;
  }
  return /truecolor|24bit/iu.test(String(env.COLORTERM ?? '')) || /direct/iu.test(String(env.TERM ?? '')) ? 'truecolor' : '256';
};

/** `adhd [--verdict | --recap [--format md|text] [--glyphs ascii|unicode] | --json] [--here] [--since 7d] [--max 12] [--session <id>] [--lang en|ko | --en] [--detail] [--width N]`. */
export const runAdhdCli = (args, cwd = process.cwd(), { env = process.env, stdout = process.stdout, stderr = process.stderr } = {}) => {
  const options = { cwd, env, here: false, since: DEFAULT_SINCE, max: DEFAULT_MAX, sessionId: null, lang: null, detail: false };
  let json = false;
  let verdict = false;
  let recap = false;
  let format = 'text';
  let glyphs = null;
  let width = Number(stdout.columns) || Number.parseInt(env.COLUMNS ?? '', 10) || 100;
  const usage = 'Usage: adhd [--verdict | --recap [--format md|text] [--glyphs ascii|unicode] | --json] [--here] [--since 7d] [--max 12] [--session <id>] [--lang en|ko | --en] [--detail] [--width N]';
  if (args.some((arg) => arg === '--help' || arg === '-h')) {
    stdout.write(`${usage}\n`);
    return 0;
  }
  for (let index = 0; index < args.length; index += 1) {
    const arg = args[index];
    if (arg === '--json') json = true;
    else if (arg === '--here') options.here = true;
    else if (arg === '--since' && parseSince(args[index + 1])) options.since = args[++index];
    else if (arg === '--max' && /^\d{1,2}$/u.test(args[index + 1] ?? '')) options.max = Number(args[++index]);
    else if (arg === '--session' && /^[A-Za-z0-9._:-]{1,160}$/u.test(args[index + 1] ?? '')) options.sessionId = args[++index];
    else if (arg === '--width' && /^\d{2,3}$/u.test(args[index + 1] ?? '')) width = Number(args[++index]);
    else if (arg === '--lang' && ['en', 'ko'].includes(args[index + 1])) options.lang = args[++index];
    else if (arg === '--en') options.lang = 'en';
    else if (arg === '--verdict') verdict = true;
    else if (arg === '--recap') recap = true;
    else if (arg === '--format' && ['md', 'text'].includes(args[index + 1])) format = args[++index];
    else if (arg === '--glyphs' && ['ascii', 'unicode'].includes(args[index + 1])) glyphs = args[++index];
    else if (arg === '--detail') options.detail = true;
    else {
      stderr.write(`adhd: unknown argument ${JSON.stringify(basename(String(arg)))}. ${usage}\n`);
      return 64;
    }
  }
  if (verdict) {
    // The card is Korean unless English was asked for; the board views keep their English default.
    const data = collectAdhd({ ...options, lang: options.lang ?? 'ko', width });
    const cursorPath = adhdCursorPath(env, cwd);
    const card = renderVerdict(data, { lang: options.lang ?? 'ko', cursor: readCursor(cursorPath) });
    stdout.write(json ? `${JSON.stringify({ text: card.text, verdict: card.verdict }, null, 2)}\n` : card.text);
    writeCursor(cursorPath, nextCursor(card.verdict, Date.parse(data.generatedAt)));
    return 0;
  }
  if (recap) {
    // `lit adhd recap`: the journey map, as markdown for a chat reply (`--format md`) or as text. It
    // only reads: no next-step record is written. Text gets the LIT colours only on a terminal that
    // allows them, and ASCII glyphs with `--glyphs ascii` or a locale that is not UTF-8.
    const lang = options.lang ?? 'ko';
    const { journey } = collectAdhd({ ...options, lang, width, record: false });
    if (format === 'md') {
      stdout.write(renderJourneyMarkdown(journey, { lang }));
      return 0;
    }
    const depth = colourDepth(env);
    const locale = env.LC_ALL || env.LC_CTYPE || env.LANG || '';
    stdout.write(renderJourney(journey, {
      lang,
      width,
      color: Boolean(stdout.isTTY) && depth !== 'plain',
      depth: depth === 'truecolor' ? 'truecolor' : '256',
      glyphs: glyphs ?? (locale && !/utf-?8/iu.test(locale) ? 'ascii' : 'unicode'),
    }));
    return 0;
  }
  options.lang ??= 'en';
  const data = collectAdhd({ ...options, width });
  // Text mode prints the board; `--detail` adds the per-session brief under it.
  const text = `${data.board.text}\n${options.detail ? `\n${data.board.detailText}` : ''}`;
  stdout.write(json ? `${JSON.stringify(data, null, 2)}\n` : text);
  return 0;
};