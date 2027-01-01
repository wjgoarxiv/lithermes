// A stand-in for `hermes --tui` in a pane of Tern: the real card file writes its pane file, and no Hermes and no model
// is there. `node tern-chat.mjs <Hermes home> <pane> <facts as JSON>`; the facts are { session, record, title, folder,
// until, behind, input, dies }. With `until` the record comes once the chat of that pane is there: by then this one's tab is in the
// back, so nobody has seen its end. With `behind` this chat says it is here once that pane's late record is written:
// Tern's own clock runs ahead in a scene's `wait`, so the scene cannot wait for a program that way.
// A Tern without a window does not tell its shells the number of their pane, so it comes with the words. The program
// ends when its input ends or a line comes in. With `input` it waits at an input line as Hermes does after a turn, which Tern
// takes for a shell's prompt. With `dies` it is killed on the alternate screen with the cursor hidden, so its file and that screen stay behind.
import fs from "node:fs";
import path from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { pathToFileURL } from "node:url";

const [home, pane, about] = process.argv.slice(2);
const { session = `stand-in-${process.pid}`, record = null, title = "", folder = "/work/project", until, behind, input, dies } = JSON.parse(about);
const widget = path.resolve(import.meta.dirname, "../../assets/lithermes-plugin/tui-widgets/lit-card.mjs");

for (const name of ["TMUX", "STY", "ZELLIJ", "HERDR_ENV", "HERDR_PANE_ID", "HERMES_TUI_DASHBOARD"]) delete process.env[name];
const active = path.join(home, `active-${process.pid}.json`);
Object.assign(process.env, {
  HERMES_HOME: home, HERMES_TUI_ACTIVE_SESSION_FILE: active, HERMES_CWD: folder, TERM_PROGRAM: "tern", TERN_PANE: pane,
});
const leave = () => { fs.rmSync(active, { force: true }); process.exit(0); };
process.stdin.on("data", leave);
process.stdin.on("end", leave);

const card = await import(pathToFileURL(widget).href);
const records = path.join(home, "lithermes", "tui-card");
fs.mkdirSync(records, { recursive: true });
fs.writeFileSync(active, JSON.stringify({ session_id: session }));
const write = () => fs.writeFileSync(path.join(records, card.recordName(session)), JSON.stringify({ pid: process.pid, ...record }));
if (record && !until) write();

let shown;
card.default({
  Box: "box", Text: "text", React: {}, h: () => null, defineWidgetApp: (app) => app,
  openWidget: (_, value) => { shown = value; }, updateWidget: (_, next) => { if (shown !== undefined) shown = next(shown); },
});

/** The pane file of a chat that runs now, not one of the scene before. */
const there = (number) => {
  try {
    const facts = JSON.parse(fs.readFileSync(path.join(home, "lithermes", "tern-panes", `${number}.json`), "utf8"));
    process.kill(facts.pid, 0);
    return facts;
  } catch {
    return null;
  }
};
if (dies) process.stdout.write("\u001b[?1049h\u001b[?25l");
if (title) process.stdout.write(`\u001b]2;${title}\u0007`);
while (behind && !there(behind)?.state) await sleep(50);
process.stdout.write(`chat ${pane} is here\n${input ? "\n❯ " : ""}`);
if (dies) setTimeout(() => process.kill(process.pid, "SIGKILL"), 200);
if (until) {
  while (!there(until)) await sleep(50);
  write();
}
