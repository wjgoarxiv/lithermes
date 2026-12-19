// Draws the journey map (`lit adhd recap`) from the journey record: a 100-column map that turns into
// a vertical route below 100 columns, the LIT colours on a terminal that allows them, ASCII glyphs of
// the same width, and the same five sections as GitHub markdown for a chat reply. Drawing only: the
// records and every count come from journey.mjs, and colour escapes wrap text that is already laid out.
import { clipToWidth, displayWidth, stripTerminalControls } from './gauge.mjs';
import { MD, WORDS } from './journey-words.mjs';

const WIDE = 100;

const known = (value) => Number.isInteger(value) && value >= 0;
const bare = (text) => stripTerminalControls(String(text ?? '')).replace(/\s+/gu, ' ').trim();
// Markdown-safe text: record strings cannot open markup or break a table cell.
const plain = (text) => bare(text).replace(/[<>`]/gu, (ch) => ({ '<': '‹', '>': '›', '`': "'" }[ch])).replace(/[*_|[\]\\]/gu, (ch) => `\\${ch}`);

const two = (n) => String(n).padStart(2, '0');
const day = (ms) => (Number.isFinite(ms) ? `${two(new Date(ms).getMonth() + 1)}-${two(new Date(ms).getDate())}` : '  ·  ');
const clock = (ms) => (Number.isFinite(ms) ? `${two(new Date(ms).getHours())}:${two(new Date(ms).getMinutes())}` : '');
const padTo = (text, width) => `${text}${' '.repeat(Math.max(0, width - displayWidth(text)))}`;
const padLeft = (text, width) => `${' '.repeat(Math.max(0, width - displayWidth(text)))}${text}`;
const fit = (text, width) => padTo(clipToWidth(text, Math.max(1, width)), width);

// `█████░░░░░`: `cells` cells, floored, one cell for any progress and never full before the end.
const bar = (done, total, cells) => {
  if (!known(done) || !known(total) || total === 0) return null;
  const k = Math.min(done, total);
  let filled = Math.floor((k * cells) / total);
  if (k > 0 && filled === 0) filled = 1;
  if (k < total && filled === cells) filled = cells - 1;
  return `${'█'.repeat(filled)}${'░'.repeat(cells - filled)}`;
};
const count = (done, total) => (known(done) && known(total) && total > 0 ? `${done}/${total}` : null);

// Word wrap by display width; a word longer than a line is clipped. At most `max` lines.
const wrap = (text, width, max = 3) => {
  const out = [];
  let current = '';
  for (const word of bare(text).split(' ').filter(Boolean)) {
    const joined = current ? `${current} ${word}` : word;
    if (displayWidth(joined) <= width) current = joined;
    else {
      if (current) out.push(current);
      current = clipToWidth(word, width);
    }
  }
  if (current) out.push(current);
  if (out.length > max) {
    const kept = out.slice(0, max);
    kept[max - 1] = clipToWidth(`${kept[max - 1]} ${out.slice(max).join(' ')}`, width);
    return kept;
  }
  return out.length ? out : [''];
};

// Whole items joined with " · ", as many per line as fit; the rest counted on the last line.
const pack = (items, width, max) => {
  const lines = [];
  for (const [index, item] of items.entries()) {
    const joined = lines.length ? `${lines.at(-1)} · ${item}` : null;
    if (joined && displayWidth(joined) <= width) lines[lines.length - 1] = joined;
    else if (lines.length < max) lines.push(clipToWidth(item, width));
    else {
      lines[max - 1] = clipToWidth(`${lines[max - 1]} …(+${items.length - index})`, width);
      break;
    }
  }
  return lines;
};

const boxTop = (title, right, width, heavy = false) => {
  const [h, l, r] = heavy ? ['━', '┏', '┓'] : ['─', '╭', '╮'];
  let head = `${l}${h} ${title} `;
  let tail = right ? ` ${right} ${h}${r}` : r;
  if (displayWidth(head) + displayWidth(tail) + 1 > width) tail = r;
  if (displayWidth(head) + displayWidth(tail) + 1 > width) head = `${l}${h} ${clipToWidth(title, Math.max(1, width - 6))} `;
  return `${head}${h.repeat(Math.max(0, width - displayWidth(head) - displayWidth(tail)))}${tail}`;
};
const boxBottom = (width, heavy = false) => (heavy ? `┗${'━'.repeat(width - 2)}┛` : `╰${'─'.repeat(width - 2)}╯`);
const boxLine = (text, width, heavy = false) => {
  const side = heavy ? '┃' : '│';
  return `${side} ${fit(text, width - 4)} ${side}`;
};
const box = (title, right, body, width, heavy = false) => [boxTop(title, right, width, heavy), ...body.map((line) => boxLine(line, width, heavy)), boxBottom(width, heavy)];

const glyph = { done: '✓', impossible: '◐', now: '●', next: '○' };
const nameIn = (item, lang) => (lang === 'ko' && item?.summaryKo ? item.summaryKo : item?.title ?? 'unknown');
const stationTitle = (station, w, lang) => (station.kind === 'lanes' ? w.lanes(station.lanes) : nameIn(station, lang));
const solidAfter = (station, following) => Boolean(following) && following.mark !== 'next' && station.mark !== 'next' && !(station.mark === 'now' && following.mark !== 'now');

// The step in the heavy frame and what to type, from the journey's `next`.
const stepLines = (next, w) => {
  if (next.source === 'ladder') {
    const describe = w.kinds[next.kind];
    const tail = next.say ? w.type(next.say) : next.command ? w.runCommand(next.command) : w.noAuto;
    return { text: describe ? describe({ title: next.title ?? 'unknown' }) : w.noNext, tail };
  }
  if (next.source === 'wait') return { text: w.wait(next.lanes), tail: w.noAuto };
  if (next.source === 'handoff') return { text: next.text, tail: w.noAuto, skipped: next.skipped ? w.skipped(next.skipped.step, next.skipped.reports, next.step) : null };
  return { text: w.noNext, tail: w.noAuto };
};

const header = (journey, w, width, short) => {
  const at = Date.parse(journey.generatedAt);
  const right = short ? `${day(at)} ${clock(at)}` : `${journey.folder} · ${day(at)} ${clock(at)}`;
  const inner = width - 4;
  const counts = (short ? w.countsShort : w.counts)({ since: journey.since, ...journey.summary });
  const body = [];
  if (short) {
    if (journey.summary.title) body.push(...wrap(journey.summary.title, inner, 2));
    body.push(...wrap(counts, inner, 2));
  } else {
    const label = `${w.oneLine}  `;
    const indent = ' '.repeat(displayWidth(label));
    const lines = [...(journey.summary.title ? wrap(journey.summary.title, inner - displayWidth(label), 2) : []), ...wrap(counts, inner - displayWidth(label), 2)];
    lines.forEach((line, index) => body.push(`${index ? indent : label}${line}`));
  }
  return box(`🔥 LIT · lit adhd · ${short ? w.whereShort : w.where}`, right, body, width);
};

const footer = (journey, w, width) => {
  const parts = [journey.unread.length ? w.unread(journey.unread.join(', ')) : w.allRead, w.window(journey.since)];
  return [clipToWidth(`  ${parts.join(' · ')}`, width)];
};

// ---- 100 columns ------------------------------------------------------------------------------

const routeLines = (stations, w, inner) => {
  const seg = Math.max(2, Math.min(10, Math.floor((inner - 2) / stations.length)));
  let route = '';
  for (const [index, station] of stations.entries()) route += glyph[station.mark] + (solidAfter(station, stations[index + 1]) ? '━' : '┄').repeat(seg - 1);
  route += '★';
  const place = (labels) => {
    let out = '';
    for (const [index, label] of labels.entries()) {
      const column = index * seg;
      if (!label || displayWidth(out) > column || (index < labels.length - 1 && displayWidth(label) >= seg)) continue;
      out = `${padTo(out, column)}${label}`;
    }
    return out;
  };
  const numbers = place([...stations.map((_, index) => String(index + 1)), '']);
  const dates = place([...stations.map((station) => (station.mark === 'next' ? w.next : day(station.atMs))), w.star]);
  return [route, numbers, ...(seg >= 7 ? [dates] : [])];
};

const roadBox = (journey, w, lang, width) => {
  const inner = width - 4;
  const stations = journey.stations;
  if (!stations.length) return box(w.road, null, [w.noStations], width);
  const body = [...routeLines(stations, w, inner), ''];
  const indexWidth = String(stations.length).length;
  const right = (station) => {
    if (station.kind === 'lanes') return `${w.reports(station.reports, station.lanes)} · ${w.noGauge}`;
    const k = count(station.done, station.total);
    return k ? `${padLeft(k, 7)}  ${bar(station.done, station.total, 10)}` : `${padLeft('·', 7)}  ${w.noGauge}`;
  };
  const rightWidth = Math.max(19, ...stations.map((station) => displayWidth(right(station))));
  for (const [index, station] of stations.entries()) {
    const left = `${padLeft(String(index + 1), indexWidth)} ${glyph[station.mark]} ${padTo(station.mark === 'next' ? w.next : day(station.atMs), 5)}  `;
    const titleWidth = inner - displayWidth(left) - rightWidth - 2;
    body.push(`${left}${fit(stationTitle(station, w, lang), titleWidth)}  ${right(station)}`);
  }
  if (journey.stationsOmitted) body.push(w.omitted(journey.stationsOmitted));
  const impossible = stations.find((station) => station.impossible);
  if (impossible) body.push('', ...wrap(w.impossible(impossible.impossible), inner, 2));
  return box(w.road, null, body, width);
};

const runningLines = (journey, w, lang, inner) => {
  const out = [];
  const { running } = journey;
  if (running.self) {
    out.push(clipToWidth(w.self(running.self.title), inner));
    const stage = [running.self.skill, running.self.stage].filter(Boolean).join(' · ');
    if (stage) out.push(w.stage(stage));
  }
  for (const title of running.sessions) out.push(clipToWidth(w.other(title), inner));
  for (const run of running.runs) {
    const k = count(run.done, run.total);
    out.push(clipToWidth(w.run(nameIn(run, lang), k ? ` ${k}` : ''), inner));
  }
  if (running.lanes) {
    out.push(w.lanesRun(running.lanes.total, running.lanes.reports));
    out.push(...pack(running.lanes.names.map((name) => clipToWidth(bare(name), 26)), inner - 2, 3).map((line) => `  ${line}`));
  }
  for (const run of running.cancelled) out.push(...wrap(w.cancelled(run.title, `${day(run.atMs)} ${clock(run.atMs)}`), inner - 2, 2).map((line, index) => (index ? `  ${line}` : line)));
  return out.length ? out : [w.nothingRunning];
};

const hanging = (lines) => lines.map((line, index) => (index ? `   ${line}` : line));

const waitingLines = (journey, w, inner) => {
  const out = [];
  const { waiting } = journey;
  if (waiting.pushes.length) {
    out.push(w.push(waiting.pushes.length));
    out.push(...wrap(`${waiting.pushes.map((item) => `${item.name} ${item.ahead}`).join(' · ')} ${w.commits}`, inner - 3, 3).map((line) => `   ${line}`));
  }
  for (const session of waiting.sessions) out.push(clipToWidth(w.session(session.title), inner));
  for (const item of waiting.parked) out.push(...hanging(wrap(w.parked(item.count, item.title), inner - 3, 2)));
  for (const ask of waiting.asks) out.push(...hanging(wrap(`⏳ ${ask}`, inner - 3, 2)));
  for (const run of waiting.restarts) out.push(...hanging(wrap(w.restart(run.title), inner - 3, 2)));
  if (!out.length) return [w.nothingWaiting];
  if (waiting.pushes.length) out.push('', w.cannot);
  return out;
};

const twoPanels = (leftTitle, left, rightTitle, right, width) => {
  const leftInner = Math.floor((width - 7) / 2);
  const rightInner = width - 7 - leftInner;
  const top = (title, inner, corner) => {
    const head = `─ ${clipToWidth(title, inner - 2)} `;
    return `${head}${'─'.repeat(Math.max(0, inner + 2 - displayWidth(head)))}${corner}`;
  };
  const rows = Math.max(left.length, right.length);
  const lines = [`╭${top(leftTitle, leftInner, '┬')}${top(rightTitle, rightInner, '╮')}`];
  for (let index = 0; index < rows; index += 1) lines.push(`│ ${fit(left[index] ?? '', leftInner)} │ ${fit(right[index] ?? '', rightInner)} │`);
  lines.push(`╰${'─'.repeat(leftInner + 2)}┴${'─'.repeat(rightInner + 2)}╯`);
  return lines;
};

const labelWidth = (w) => Math.max(displayWidth(w.met), displayWidth(w.road2));
const metGaugeLine = (star, w, cells, short) => {
  const label = short ? padTo(w.metShort, 5) : padTo(w.met, labelWidth(w));
  const gap = short ? '' : ' ';
  if (!star.known) return `${label} ${gap}${w.metUnknown(star.measures.filter((measure) => measure.met === null).length)}`;
  return `${label} ${gap}${bar(star.met, star.total, cells)}  ${short ? `${star.met}/${star.total}` : `${padTo(`${star.met}/${star.total}`, 13)}${w.metHint}`}`;
};
const roadGaugeLine = (road, w, cells, short) => {
  const label = short ? padTo(w.road2Short, 5) : padTo(w.road2, labelWidth(w));
  const gap = short ? '' : ' ';
  const k = count(road.done, road.total);
  if (!k) return `${label} ${gap}${w.unknownTotal}`;
  const text = `${k} (${Math.floor((road.done * 100) / road.total)}%)`;
  return `${label} ${gap}${bar(road.done, road.total, cells)}  ${short ? text : `${padTo(text, 13)}${w.roadHint}`}`;
};
const staleText = (journey) => journey.stalePlans.map((plan) => `${plan.name}${count(plan.done, plan.total) ? ` ${count(plan.done, plan.total)}` : ''}`).join(' · ');

const starBox = (journey, w, width) => {
  const inner = width - 4;
  const star = journey.northStar;
  const body = [];
  if (star) {
    const sentence = star.measures.map((measure) => [measure.name, measure.bar].filter(Boolean).join(' ')).join(' · ');
    const label = `${w.starLine}: `;
    wrap(sentence, inner - displayWidth(label), 2).forEach((line, index) => body.push(`${index ? ' '.repeat(displayWidth(label)) : label}${line}`));
    body.push('', metGaugeLine(star, w, 30, false), roadGaugeLine(journey.roadmap, w, 30, false), '');
    const nameWidth = Math.floor((inner - 2) / 2) - 4 - 16;
    const cells = star.measures.map((measure) => {
      const mark = measure.met === true ? '✓' : measure.met === false ? '○' : '?';
      const state = measure.met === true ? w.ticked(measure.row) : measure.met === false ? w.open(measure.row) : w.noRow;
      return `${mark} ${fit(measure.name, nameWidth)} ${state}`;
    });
    const half = Math.ceil(cells.length / 2);
    const column = Math.floor((inner - 2) / 2);
    for (let index = 0; index < half; index += 1) body.push(`  ${fit(cells[index], column - 2)}${cells[half + index] ? `  ${clipToWidth(cells[half + index], column - 2)}` : ''}`);
    for (const note of star.notes) body.push(clipToWidth(`  ${w.note(note.row, note.date ? note.date.slice(5) : null, note.text)}`, inner));
  } else {
    body.push(...wrap(w.noStar, inner, 2), '', roadGaugeLine(journey.roadmap, w, 30, false));
  }
  const indented = (lines) => lines.forEach((line, index) => body.push(`${index ? '    ' : '  '}${line}`));
  if (journey.stalePlans.length) indented(wrap(w.stale(journey.stalePlans.length, staleText(journey)), inner - 4, 3));
  if (journey.dropped?.length) indented(wrap(w.dropped(journey.dropped.length, journey.dropped.map((plan) => plan.title).join(' · ')), inner - 4, 2));
  return box(star ? `${w.starTitle} · ${star.title}` : w.starTitle, null, body, width);
};

const nextBox = (journey, w, width, short) => {
  const inner = width - 4;
  const step = stepLines(journey.next, w);
  const body = wrap(step.text, inner - 2, short ? 2 : 3).map((line, index) => `${index ? '  ' : '▶ '}${line}`);
  if (step.skipped && !short) body.push(...wrap(step.skipped, inner - 2, 2).map((line) => `  ${line}`));
  body.push(`  ${step.tail}`);
  return box(short ? w.nextShort : w.nextTitle, null, body, width, true);
};

// Each drawn line carries the section it belongs to, so the painter can colour its frame.
const tagged = (tag, lines, extra = {}) => lines.map((text) => ({ text, tag, ...extra }));
const PANEL_SPLIT = 2 + Math.floor((WIDE - 7) / 2) + 1;

const renderWide = (journey, w, lang) => {
  const half = Math.floor((WIDE - 7) / 2);
  return [
    ...tagged('header', header(journey, w, WIDE, false)),
    ...tagged('road', roadBox(journey, w, lang, WIDE)),
    ...tagged('panels', twoPanels(w.running, runningLines(journey, w, lang, half), w.waiting, waitingLines(journey, w, WIDE - 7 - half), WIDE), { split: PANEL_SPLIT }),
    ...tagged('star', starBox(journey, w, WIDE)),
    ...tagged('next', nextBox(journey, w, WIDE, false)),
    ...tagged('footer', footer(journey, w, WIDE)),
  ];
};

// ---- narrower: the route turns vertical ---------------------------------------------------------

const verticalRoute = (journey, w, lang, width) => {
  const road = [];
  const star = journey.northStar;
  if (!journey.stations.length) return [` ${w.noStations}`];
  road.push(` ${w.start}`);
  for (const [index, station] of journey.stations.entries()) {
    const k = count(station.done, station.total);
    const right = station.kind === 'lanes' ? w.reportsShort(station.reports, station.lanes) : k ? `${padLeft(k, 5)} ${bar(station.done, station.total, 8)}` : '';
    const left = `  ${glyph[station.mark]} ${padTo(station.mark === 'next' ? w.next : day(station.atMs), 5)}  `;
    const title = `${stationTitle(station, w, lang)}${station.mark === 'now' ? ` ${w.nowTag}` : ''}`;
    const titleWidth = width - displayWidth(left) - displayWidth(right) - 1;
    road.push(right ? `${left}${fit(title, titleWidth)} ${right}` : clipToWidth(`${left}${title}`, width));
    if (station.cancelledAtMs) road.push(clipToWidth(`  ┆        ${w.cancelledShort(clock(station.cancelledAtMs))}`, width));
    const following = journey.stations[index + 1];
    // Solid up to what runs now, dotted from there to the star.
    if (following || !station.cancelledAtMs) road.push(`  ${solidAfter(station, following) ? '│' : '┆'}`);
  }
  const met = star?.known ? w.metStar(star.met, star.total) : null;
  const roadText = count(journey.roadmap.done, journey.roadmap.total) ? w.roadStar(journey.roadmap.done, journey.roadmap.total) : null;
  road.push(clipToWidth(`  ★ ${w.star}  ${star ? w.routeStar(met, roadText) || w.noStarShort : w.routeStar(w.noStarShort, roadText)}`, width));
  return road;
};

const renderNarrow = (journey, w, lang, width) => {
  const out = [...tagged('header', header(journey, w, width, true)), ...tagged('vroute', verticalRoute(journey, w, lang, width))];
  const inner = width - 4;
  const now = [];
  const { running, waiting } = journey;
  const star = journey.northStar;
  if (running.self) now.push(clipToWidth(`${w.self(running.self.title)}${running.self.stage ? ` (${running.self.stage})` : ''}`, inner));
  for (const title of running.sessions.slice(0, 1)) now.push(clipToWidth(w.other(title), inner));
  for (const run of running.runs) now.push(clipToWidth(w.run(nameIn(run, lang), count(run.done, run.total) ? ` ${count(run.done, run.total)}` : ''), inner));
  if (running.lanes) now.push(w.lanesShort(running.lanes.total, running.lanes.reports));
  for (const run of running.cancelled.slice(0, 1)) now.push(clipToWidth(w.cancelled(run.title, clock(run.atMs)), inner));
  const asks = [
    waiting.pushes.length ? w.pushShort(waiting.pushes.length) : null,
    waiting.sessions.length ? w.sessionShort(waiting.sessions.length) : null,
    waiting.parked.length ? w.parkedShort(waiting.parked.reduce((sum, item) => sum + item.count, 0)) : null,
    waiting.asks.length ? w.asksShort(waiting.asks.length) : null,
    waiting.restarts.length ? w.restartShort(waiting.restarts.length) : null,
  ].filter(Boolean);
  if (asks.length) now.push(...hanging(wrap(`⏳ ${asks.join(' · ')}`, inner - 3, 3)));
  out.push(...tagged('now', box(w.nowBox, null, now.length ? now : [w.nothingRunning, w.nothingWaiting], width)));
  const cells = Math.max(4, Math.min(20, width - 30));
  const starBody = [];
  if (star) {
    const metLine = metGaugeLine(star, w, cells, true);
    const passed = star.measures.filter((measure) => measure.met === true).map((measure) => `${clipToWidth(measure.name, 14)} ✓`).join(' ');
    starBody.push(clipToWidth(displayWidth(`${metLine}  ${passed}`) <= inner ? `${metLine}  ${passed}` : metLine, inner));
    starBody.push(roadGaugeLine(journey.roadmap, w, cells, true));
    const left = star.measures.filter((measure) => measure.met !== true);
    if (left.length) starBody.push(...wrap(w.remaining(left.map((measure) => measure.name).join(' · ')), inner, 2));
  } else {
    starBody.push(w.noStarShort, roadGaugeLine(journey.roadmap, w, cells, true));
  }
  out.push(...tagged('star', box(w.starShort, null, starBody, width)));
  out.push(...tagged('next', nextBox(journey, w, width, true)));
  out.push(...tagged('footer', footer(journey, w, width)));
  return out;
};

// ---- colour: the LIT look (Tokyo Night, the brand pill of the HUD card) -----------------------------

const TN = {
  cyan: [125, 207, 255], blue: [122, 162, 247], magenta: [187, 154, 247], red: [247, 118, 142], green: [158, 206, 106],
  amber: [224, 175, 104], orange: [255, 158, 100], yellow: [255, 215, 95], ink: [192, 202, 245], dim: [86, 95, 137], faint: [59, 66, 97],
};
const PILL_STOPS = [TN.cyan, TN.blue, TN.magenta, TN.red];
const SECTION = { header: TN.magenta, road: TN.cyan, star: TN.amber, now: TN.blue, footer: TN.dim };
const mix = (a, b, t) => a.map((value, index) => Math.round(value + (b[index] - value) * Math.max(0, Math.min(1, t))));
const pillStop = (t) => {
  const at = Math.max(0, Math.min(1, t)) * (PILL_STOPS.length - 1);
  const index = Math.min(PILL_STOPS.length - 2, Math.floor(at));
  return mix(PILL_STOPS[index], PILL_STOPS[index + 1], at - index);
};

// Tone-on-tone ink for the pill letters: the cell's own hue, deepened until it reads at 4.5:1.
const channel = (v) => { const c = v / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
const luminance = ([r, g, b]) => 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b);
const contrast = (a, b) => {
  const [high, low] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (high + 0.05) / (low + 0.05);
};
const hueOf = ([r, g, b]) => {
  const [x, y, z] = [r / 255, g / 255, b / 255];
  const max = Math.max(x, y, z);
  const d = max - Math.min(x, y, z);
  if (d === 0) return 0;
  const h = max === x ? ((y - z) / d) % 6 : max === y ? (z - x) / d + 2 : (x - y) / d + 4;
  return (h * 60 + 360) % 360;
};
const fromHsl = (h, s, l) => {
  const a = s * Math.min(l, 1 - l);
  const f = (n) => { const k = (n + h / 30) % 12; return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))); };
  return [f(0), f(8), f(4)];
};
const toneInk = (bg) => {
  for (let step = 0; step < 40; step += 1) {
    const ink = fromHsl(hueOf(bg), 0.95, 0.4 - step * 0.01);
    if (contrast(ink, bg) >= 4.5) return ink;
  }
  return [0, 0, 0];
};

// The nearest of the 256-colour palette (cube or grey ramp) to an RGB colour.
const CUBE_LEVELS = [0, 95, 135, 175, 215, 255];
const nearestXterm256 = (red, green, blue) => {
  const nearLevel = (value) => CUBE_LEVELS.reduce((best, level, index) => (Math.abs(level - value) < Math.abs(CUBE_LEVELS[best] - value) ? index : best), 0);
  const cube = 16 + 36 * nearLevel(red) + 6 * nearLevel(green) + nearLevel(blue);
  const grey = 232 + Math.max(0, Math.min(23, Math.round(((red + green + blue) / 3 - 8) / 10)));
  const distance = (code) => {
    const target = code >= 232
      ? [8 + (code - 232) * 10, 8 + (code - 232) * 10, 8 + (code - 232) * 10]
      : [CUBE_LEVELS[Math.floor((code - 16) / 36)], CUBE_LEVELS[Math.floor((code - 16) / 6) % 6], CUBE_LEVELS[(code - 16) % 6]];
    return target.reduce((sum, value, index) => sum + (value - [red, green, blue][index]) ** 2, 0);
  };
  return distance(grey) < distance(cube) ? grey : cube;
};

const FRAME = /[╭╮╰╯─│┬┴┏┓┗┛━┃]/u;
const OPENING = /^[╭╰┏┗]/u;

const sgr = (style, depth) => {
  const codes = [];
  if (style.bold) codes.push('1');
  if (style.dim) codes.push('2');
  const colour = (rgb, base) => (depth === 'truecolor' ? `${base};2;${rgb.join(';')}` : `${base};5;${nearestXterm256(...rgb)}`);
  if (style.fg) codes.push(colour(style.fg, 38));
  if (style.bg) codes.push(colour(style.bg, 48));
  return codes.length ? `\x1b[${codes.join(';')}m` : '';
};

// Character indexes of every match of `pattern` in `chars` (an array of code points).
const spans = (chars, pattern) => {
  const text = chars.join('');
  const out = [];
  for (const match of text.matchAll(pattern)) {
    const start = [...text.slice(0, match.index)].length;
    out.push([start, start + [...match[0]].length]);
  }
  return out;
};

const emit = (chars, styles, depth) => {
  let out = '';
  let run = '';
  let current = '';
  const flush = () => {
    if (run) out += current ? `${current}${run}\x1b[0m` : run;
    run = '';
  };
  chars.forEach((ch, index) => {
    const code = ch === ' ' && !styles[index]?.bg ? '' : styles[index] ? sgr(styles[index], depth) : '';
    if (code !== current) {
      flush();
      current = code;
    }
    run += ch;
  });
  flush();
  return out;
};

/** One laid-out line in the LIT colours: escapes wrap whole characters and never change the text. */
const paintLine = ({ text, tag, split }, width, depth) => {
  const chars = [...text];
  const styles = chars.map(() => null);
  const cols = [];
  let col = 0;
  for (const ch of chars) {
    cols.push(col);
    col += displayWidth(ch);
  }
  const set = (index, style) => { styles[index] = { ...(styles[index] ?? {}), ...style }; };
  const range = ([from, to], style) => { for (let index = from; index < to; index += 1) set(index, style); };
  if (tag === 'footer') {
    chars.forEach((_, index) => set(index, { fg: TN.dim }));
    return emit(chars, styles, depth);
  }
  const sectionColour = (index) => {
    if (tag === 'panels') return cols[index] < split ? TN.blue : TN.orange;
    if (tag === 'next' || tag === 'header') return pillStop(cols[index] / Math.max(1, width - 1));
    return SECTION[tag] ?? TN.cyan;
  };
  const frameIndex = new Set();
  if (OPENING.test(text)) chars.forEach((ch, index) => { if (FRAME.test(ch)) frameIndex.add(index); });
  else if (/^[│┃]/u.test(text)) {
    frameIndex.add(0);
    frameIndex.add(chars.length - 1);
    if (tag === 'panels') chars.forEach((ch, index) => { if (ch === '│' && cols[index] === split) frameIndex.add(index); });
  }
  const isBody = (index) => !frameIndex.has(index);
  // Content first, then the frame over it.
  if (OPENING.test(text) && /^[╭┏]/u.test(text)) {
    // Titles: bold in their section's colour; the header's `🔥 LIT` is the brand pill.
    for (const [from, to] of spans(chars, /[─━] [^─━]+? (?=[─━])/gu)) range([from + 2, to - 1], { bold: true, fg: sectionColour(from + 2) });
    const pill = spans(chars, / 🔥 LIT /gu)[0];
    if (pill) {
      const n = pill[1] - pill[0];
      for (let index = pill[0]; index < pill[1]; index += 1) {
        const bg = pillStop((index - pill[0]) / Math.max(1, n - 1));
        set(index, { bold: true, bg, fg: toneInk(bg) });
      }
    }
    for (const span of spans(chars, /\d\d-\d\d \d\d:\d\d/gu)) range(span, { bold: false, fg: TN.dim });
  } else {
    // The route: the finished part a green→cyan gradient, now bright, the future dim, the star amber.
    const routeAt = text.search(/[✓◐●○][━┄]/u);
    if (routeAt >= 0 && text.includes('★')) {
      const route = spans(chars, /[✓◐●○━┄★]+/gu)[0];
      const nowAt = chars.findIndex((ch, index) => index >= route[0] && (ch === '●' || ch === '○'));
      const end = nowAt < 0 ? route[1] : nowAt;
      for (let index = route[0]; index < route[1]; index += 1) {
        const ch = chars[index];
        if (index < end) set(index, { fg: mix(TN.green, TN.cyan, (index - route[0]) / Math.max(1, end - route[0])), bold: ch !== '━' });
        else if (ch === '●') set(index, { bold: true, fg: TN.yellow });
        else if (ch === '★') set(index, { bold: true, fg: TN.amber });
        else set(index, { fg: TN.faint });
      }
    } else {
      chars.forEach((ch, index) => {
        if (!isBody(index)) return;
        if (ch === '✓') set(index, { bold: true, fg: TN.green });
        else if (ch === '◐' || ch === '★') set(index, { bold: true, fg: TN.amber });
        else if (ch === '●') set(index, { bold: true, fg: TN.yellow });
        else if (ch === '○') set(index, { fg: TN.dim });
        else if (ch === '┄' || ch === '┆' || ch === '░') set(index, { fg: TN.faint });
        else if (ch === '│' && tag === 'vroute') set(index, { fg: TN.green });
        else if (ch === '▶') set(index, { bold: true, fg: TN.red });
      });
      // A waiting item or a cancel colours its whole cell.
      for (const [mark, colour] of [['⏳', TN.orange], ['✕', TN.red]]) {
        chars.forEach((ch, index) => {
          if (ch !== mark) return;
          let end = index;
          while (end < chars.length && isBody(end)) end += 1;
          range([index, end], { fg: colour });
          set(index, { bold: true });
        });
      }
      // Gauge fills: one gradient per run.
      for (const [from, to] of spans(chars, /█+/gu)) {
        for (let index = from; index < to; index += 1) set(index, { fg: mix(TN.green, TN.cyan, (index - from) / Math.max(1, to - from - 1)) });
      }
      for (const span of spans(chars, /\d+\/\d+(?: \(\d+%\))?/gu)) range(span, { bold: true, fg: TN.ink });
      for (const span of spans(chars, /(?<![\d/-])\d\d-\d\d(?: \d\d:\d\d)?(?![\d/-])/gu)) range(span, { fg: TN.dim });
      for (const span of spans(chars, /← [^│┃]*/gu)) range(span, { fg: TN.dim });
    }
  }
  frameIndex.forEach((index) => set(index, { fg: sectionColour(index), bold: false }));
  return emit(chars, styles, depth);
};

// ---- ASCII: for terminals without UTF-8, every glyph keeps its width -------------------------------

const ASCII = new Map(Object.entries({
  '✓': 'v', '◐': '~', '●': '*', '○': 'o', '★': '*', '━': '=', '┄': '.', '█': '#', '░': '.', '✕': 'x', '▶': '>', '┆': ':',
  '╭': '+', '╮': '+', '╰': '+', '╯': '+', '┬': '+', '┴': '+', '┏': '+', '┓': '+', '┗': '+', '┛': '+', '─': '-', '│': '|', '┃': '|',
  '①': '1', '②': '2', '③': '3', '④': '4', '⑤': '5', '←': '<', '→': '>', '…': '.', '·': '-', '≤': '<', '≥': '>', '“': '"', '”': '"', '‘': "'", '’': "'", '—': '-', '–': '-',
  '⏳': '! ', '🔥': '**',
}));
const toAscii = (text) => [...text].map((ch) => {
  if (ASCII.has(ch)) return ASCII.get(ch);
  if (ch.codePointAt(0) < 0x80 || /\p{Script=Hangul}/u.test(ch)) return ch;
  return '?'.repeat(displayWidth(ch));
}).join('');

/**
 * The journey as text. `width` is the terminal's: 100 columns or more draws the 100-column map,
 * anything narrower the vertical route. No line is wider than `width`. `color` adds the LIT colours
 * (`depth` `truecolor` or `256`) as escapes around laid-out characters only; `glyphs: 'ascii'` swaps
 * every box and status glyph for ASCII of the same width.
 */
export const renderJourney = (journey, { lang = 'ko', width = WIDE, color = false, depth = 'truecolor', glyphs = 'unicode' } = {}) => {
  const w = WORDS[lang] ?? WORDS.en;
  const columns = Number.isInteger(width) && width > 0 ? width : WIDE;
  const drawn = Math.min(columns, WIDE);
  const lines = (columns >= WIDE ? renderWide(journey, w, lang) : renderNarrow(journey, w, lang, columns)).map((line) => ({ ...line, text: clipToWidth(line.text, drawn) }));
  const painted = color ? lines.map((line) => paintLine(line, drawn, depth)) : lines.map((line) => line.text);
  const text = `${painted.join('\n')}\n`;
  return glyphs === 'ascii' ? toAscii(text) : text;
};

// ---- markdown: the same five sections for a chat reply ---------------------------------------------

const MD_STATUS = { done: '✅', impossible: '🟡', now: '🔵', next: '⚪' };
const mdBar = (done, total, cells) => (bar(done, total, cells) ? `\`${bar(done, total, cells)}\`` : null);

/** The journey as GitHub markdown. Every record string is escaped, so it cannot open markup. */
export const renderJourneyMarkdown = (journey, { lang = 'ko' } = {}) => {
  const w = WORDS[lang] ?? WORDS.en;
  const m = MD[lang] ?? MD.en;
  const at = Date.parse(journey.generatedAt);
  const out = [`## 🔥 LIT · lit adhd — ${w.where}`, `<sub>${plain(journey.folder)} · ${day(at)} ${clock(at)} · ${w.window(journey.since)}</sub>`, ''];
  out.push(journey.summary.title ? `> **${w.oneLine}** ${plain(journey.summary.title)}  ` : `> **${w.oneLine}**  `, `> ${plain(w.counts({ since: journey.since, ...journey.summary }))}`, '');

  out.push(`### ${w.road}`, '');
  if (journey.stations.length) {
    out.push('```text', ...routeLines(journey.stations, w, 76), '```', '');
    out.push(`| # | | ${m.date} | ${m.plan} | ${m.progress} |`, '|---:|:---:|:---:|---|---|');
    journey.stations.forEach((station, index) => {
      const k = count(station.done, station.total);
      const progress = station.kind === 'lanes' ? `${w.reports(station.reports, station.lanes)} · ${w.noGauge}` : k ? `${mdBar(station.done, station.total, 10)} **${k}**` : w.noGauge;
      const name = plain(stationTitle(station, w, lang)) + (station.cancelledAtMs ? ` <sub>${plain(w.cancelledShort(`${day(station.cancelledAtMs)} ${clock(station.cancelledAtMs)}`))}</sub>` : '');
      out.push(`| ${index + 1} | ${MD_STATUS[station.mark]} | ${station.mark === 'next' ? w.next : day(station.atMs)} | ${name} | ${progress} |`);
    });
    const star = journey.northStar;
    const road = journey.roadmap;
    const met = star?.known ? w.metStar(star.met, star.total) : null;
    const roadText = count(road.done, road.total) ? w.roadStar(road.done, road.total) : null;
    out.push(`| | ⭐ | | **${w.star}** | ${plain(w.routeStar(star ? met : w.noStarShort, roadText) || w.noStarShort)} |`);
    if (journey.stationsOmitted) out.push('', `_${plain(w.omitted(journey.stationsOmitted))}_`);
    const impossible = journey.stations.find((station) => station.impossible);
    if (impossible) out.push('', `> ${plain(w.impossible(impossible.impossible))}`);
  } else {
    out.push(`_${plain(w.noStations)}_`);
  }
  out.push('');

  out.push(`### ${w.running}`, '');
  const { running, waiting } = journey;
  const items = [];
  if (running.self) items.push(`- 🔵 **${m.self}**: ${plain(running.self.title)}${running.self.skill ? ` · \`${[running.self.skill, running.self.stage].filter(Boolean).join(' · ').replace(/`/gu, "'")}\`` : ''}`);
  for (const title of running.sessions) items.push(`- 🔵 **${m.other}**: ${plain(title)}`);
  for (const run of running.runs) items.push(`- 🔵 **${m.run}**: ${plain(nameIn(run, lang))}${count(run.done, run.total) ? ` ${mdBar(run.done, run.total, 10)} **${count(run.done, run.total)}**` : ''}`);
  if (running.lanes) items.push(`- 🔵 **${plain(w.lanes(running.lanes.total))}**: ${plain(w.reports(running.lanes.reports, running.lanes.total))} — ${running.lanes.names.map((name) => plain(name)).join(' · ')}`);
  for (const run of running.cancelled) items.push(`- ❌ **${m.cancelled}** ${day(run.atMs)} ${clock(run.atMs)}: ${plain(run.title)}`);
  out.push(...(items.length ? items : [`_${w.nothingRunning}_`]), '');

  out.push(`### ${w.waiting}`, '');
  const waits = [];
  if (waiting.pushes.length) waits.push(`- ⏳ **${m.push(waiting.pushes.length)}** ${m.pushNote}: ${waiting.pushes.map((item) => `${plain(item.name)} **${item.ahead}**`).join(' · ')} ${w.commits}`);
  for (const session of waiting.sessions) waits.push(`- ⏳ **${m.session}**: ${plain(session.title)}`);
  for (const item of waiting.parked) waits.push(`- ⏳ **${m.parked(item.count)}**: ${plain(item.title)} (\`lit approve\` / \`lit deny\`)`);
  for (const ask of waiting.asks) waits.push(`- ⏳ ${plain(ask)}`);
  for (const run of waiting.restarts) waits.push(`- ⏳ **${m.restart}** ${plain(run.title)}`);
  out.push(...(waits.length ? waits : [`_${w.nothingWaiting}_`]));
  if (waiting.pushes.length) out.push('', `<sub>${w.cannot}</sub>`);
  out.push('');

  const star = journey.northStar;
  out.push(`### ${w.starTitle}${star ? ` · ${plain(star.title)}` : ''}`, '');
  if (star) {
    out.push(`| ${m.measure} | ${m.bar} | ${m.row} | ${m.state} |`, '|---|---|---|---|');
    for (const measure of star.measures) {
      const state = measure.met === true ? `✅ ${m.ticked}` : measure.met === false ? `⚪ ${m.open}` : `❔ ${w.noRow}`;
      out.push(`| ${plain(measure.name)} | ${plain(measure.bar)} | ${measure.row ? m.rowLabel(measure.row) : '—'} | ${state} |`);
    }
    out.push('');
    out.push(star.known ? `**${w.met}** ${mdBar(star.met, star.total, 20)} **${star.met}/${star.total}**  ` : `**${w.met}** ${plain(w.metUnknown(star.measures.filter((measure) => measure.met === null).length))}  `);
  } else {
    out.push(`_${plain(w.noStar)}_`, '');
  }
  const road = journey.roadmap;
  out.push(count(road.done, road.total) ? `**${w.road2}** ${mdBar(road.done, road.total, 20)} **${count(road.done, road.total)} (${Math.floor((road.done * 100) / road.total)}%)**` : `**${w.road2}** ${w.unknownTotal}`);
  for (const note of star?.notes ?? []) out.push('', `> ${plain(w.note(note.row, note.date ? note.date.slice(5) : null, note.text))}`);
  if (journey.stalePlans.length) out.push('', `_${plain(w.stale(journey.stalePlans.length, staleText(journey)))}_`);
  if (journey.dropped?.length) out.push('', `_${plain(w.dropped(journey.dropped.length, journey.dropped.map((plan) => plan.title).join(' · ')))}_`);
  out.push('');

  const step = stepLines(journey.next, w);
  out.push(`### ${w.nextTitle}`, '', `> **▶ ${plain(step.text)}**  `);
  if (step.skipped) out.push(`> ${plain(step.skipped)}  `);
  out.push(`> _${plain(step.tail)}_`, '');
  out.push(`<sub>${plain(journey.unread.length ? w.unread(journey.unread.join(', ')) : w.allRead)} · ${plain(w.window(journey.since))}</sub>`);
  return `${out.join('\n')}\n`;
};
