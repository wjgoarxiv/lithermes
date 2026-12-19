/** Return source lines that are outside Markdown code fences, preserving line indexes. */
export const planLinesOutsideFences = (text) => {
  const visible = [];
  let fence = null;
  const lines = text.split(/\r?\n/u);
  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index];
    const fenceMatch = /^ {0,3}(`{3,}|~{3,})(.*)$/u.exec(line);
    if (!fence && fenceMatch) {
      fence = { marker: fenceMatch[1][0], length: fenceMatch[1].length };
      continue;
    }
    if (
      fence
      && fenceMatch
      && fenceMatch[1][0] === fence.marker
      && fenceMatch[1].length >= fence.length
      && fenceMatch[2].trim() === ""
    ) {
      fence = null;
      continue;
    }
    if (!fence) visible.push({ line, index });
  }
  return visible;
};

// `IMPOSSIBLE: <reason>` on a row, or on the first indented body line that starts with it, says no
// answer from the user can unblock the row. A mention inside inline code is not a marker.
const impossibleReason = (line) => /\bIMPOSSIBLE:[ \t]*(.*)$/u.exec(line.replace(/`[^`]*`/gu, ""))?.[1]?.trim() || null;
const impossibleBody = (line) => /^[ \t]+(?:[-*][ \t]+)?IMPOSSIBLE:/u.test(line.replace(/`[^`]*`/gu, ""));

/** Parse the exact column-zero checkbox grammar consumed by start-work. */
export const parsePlanTaskRows = (text) => {
  const visible = planLinesOutsideFences(text);
  return visible.flatMap(({ line, index }, at) => {
    const match = /^- \[([ xX])\]\s+(.+?)\s*$/u.exec(line);
    if (!match) return [];
    let impossible = impossibleReason(match[2]);
    for (let next = at + 1; !impossible && next < visible.length && /^(?:[ \t]|$)/u.test(visible[next].line); next += 1) {
      if (impossibleBody(visible[next].line)) impossible = impossibleReason(visible[next].line);
    }
    return [{ checked: match[1].toLowerCase() === "x", text: match[2], line, index, ...(impossible ? { impossible } : {}) }];
  });
};
