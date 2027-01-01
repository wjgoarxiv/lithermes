# LitHermes reference

[← Back to the README](../README.md) · [한국어](./reference.ko.md)

Everything the [README](../README.md) keeps short is here in full. For each command in depth, read the [operating guide](./guide.md); for screens from a first run, take the [tour](./tour.md).

## Contents

- [Why LitHermes](#why-lithermes)
- [What stands behind a "done"](#what-stands-behind-a-done)
- [Ways to start](#ways-to-start)
- [More screens](#more-screens)
- [A plan runs without asking questions](#a-plan-runs-without-asking-questions)
- [While you are away](#while-you-are-away)
- [What you get](#what-you-get)
- [Skills and helpers, on their own](#skills-and-helpers-on-their-own)
- [Commands and settings](#commands-and-settings)
- [The workflow map](#the-workflow-map)
- [The look in your terminal](#the-look-in-your-terminal)
- [In Hermes Desktop](#in-hermes-desktop)
- [What LitHermes puts where](#what-lithermes-puts-where)
- [Records on your machine](#records-on-your-machine)

## Why LitHermes

Hermes Agent is good at the task in front of it. Work that outlasts one sitting is harder: the conversation gets compacted, the terminal closes or the gateway restarts, and next time you first have to work out what was decided, what was really tested and what was left half done. And "done" often means only that the model said so.

LitHermes gives each session a routine and keeps a record of it; for a bigger change, `lit plan` writes a plan you approve before anything is edited. Goals, plans and evidence stay on disk, so a fresh session reads them and carries on. Hermes still runs the model, the tools and your sign-in; LitHermes adds the way of working on top.

It suits people who already use Hermes on work that has to hold up: code that must keep passing its tests, reports and decks that go to other people, research you want sources for. It helps most when the work outlasts one sitting, or when you start it at your desk and check on it later from a phone through a gateway.

## What stands behind a "done"

Four pieces hold it up. The first three are here, and the fourth, a pane in the desktop app, is under [In Hermes Desktop](#in-hermes-desktop).

- **A "done" that has to be earned.** When a reply says it is done while the goal's checks are still open, it ends with `⛔ LIT: not done — <reason>` and the goal will not close. A `lit` session that says done with no goal opened and no passing check of its own gets the same line, with that reason.
- **Tests you can trust.** A green counts only when the plugin watched that test command finish with exit 0 and signed a receipt for it. Change the code afterwards and the receipt goes stale until the tests run again. Delete a test, drop an assertion or add a skip, and the goal stays closed until you accept the change yourself with `/lit-accept-tests <reason>`; the model has no way to do that.
- **A note for tomorrow.** When a session that held a goal closes, a handoff card is written under `.hermes/lithermes/handoff/`. The next session in that project offers the unfinished goal, and a bare `lit` picks it up.

## Ways to start

**The easy way.** Write your request as usual and put `lit` at the start or at the end. Hermes sets the goal, writes a failing test, fixes the code, checks the result and tells you what it checked. The word works the same at either end: when it comes last, the words before it become the objective, so `fix the login redirect lit` gets the same goal question as `lit fix the login redirect` in a project with a test command. `lit-loop` and `litwork` work at the end too, and `lit continue` on its own carries on without asking for a new goal. A request without `lit` is left alone ([what still applies](#skills-and-helpers-on-their-own)). Most tasks need nothing more:

```text
fix the date parsing bug in src/dates.py lit
```

**The full workflow.** For a bigger job, go one step at a time. Each step hands its result to the next, and you can skip any step you do not need.

| Step | Type | What happens |
| --- | --- | --- |
| 1. Explore | `lit brainstorm <question>` | Many options, then a short list with trade-offs |
| 2. Clarify | `/deep-interview <idea>` | Hermes asks questions until the goal is clear enough to build |
| 3. Plan | `lit-crucible <approach>` or `lit plan <task>`, then `/review-plan <plan file>` | Crucible attacks the approach first and hands what survives to a plan; `lit crucible` on a saved plan says how it would probably fail, or answers continue, fix or stop for a run under way; `lit plan` writes the plan file and changes no code; `/review-plan` checks it before you build |
| 4. Build | `/start-work <plan file>` or `/lit-loop <task>` | Hermes does the work, with tests and checks along the way |
| 5. Review | `/review-work` | Five reviewers read the change separately and lead with what they found |
| 6. Hand off | `/lit-handoff` | The result and the next step go into `HANDOFF.md` in the project |

### A first task, step by step

Restart the Hermes CLI or gateway so it loads the plugin, then hand it one small task with `lit` in front:

```text
lit Build a to-do list in one HTML file without external dependencies. Implement add, complete, and delete; record what you checked and what remains.
```

1. The reply opens with a line of its own, `🔥 **LIT IGNITED · <discipline>** 🔥`, naming the route that took the request: `litwork` for a plain `lit`, `lit-plan` for a plan. It means the workflow has started; judge how it went from the result.
2. When the task is done, open the HTML file, try each action yourself, and ask Hermes to separate the checks it ran from anything still unverified.
3. Type `/lit-handoff`. The result and the next step go into `HANDOFF.md` in the project.
4. Closing the session stops the work, and that file is how it continues: next time, open a new session in the same project and ask Hermes to read the handoff before it carries on.

If you prefer commands, `/lit <request>` does the same. Telegram does not allow a hyphen in a command name, so on a Telegram gateway the plan and loop commands are `/lit_plan` and `/lit_loop`.

## More screens

What LitHermes shows is the work itself: a goal whose state you can see, a gate that says why it is closed, and a short list of what waits for you. Every picture below is drawn by LitHermes's own code, in a scratch Hermes home or from sample data. The cover at the top of the README is brand motion, and the film further down that page puts LitHermes's own card output inside a redrawn Hermes screen.

### Install, with questions first

The installer asks one card at a time and keeps a default on each. Nothing is written before you confirm the model route, and it closes with a receipt of what it set and what the host does not offer.

<table>
<tr><td width="50%" valign="top"><img src="./assets/showcase/install-lead.webp" width="400" alt="Terminal showing the LIT sunset mark, then the installer's Lead model card with gpt-6.3-astra at xhigh marked as the default." /><br /><b>The installer asks before it writes</b><br /><sub>The Lead model card, with its default marked. A new install leads on <code>gpt-6.3-astra</code> at <code>xhigh</code>, marked here as the default.</sub></td><td width="50%" valign="top"><img src="./assets/showcase/install-receipt.webp" width="400" alt="Terminal showing the install receipt card: plugin path, model config updated, routes, settings the host does not offer, and a restart step." /><br /><b>The receipt it closes with</b><br /><sub>What was installed, what is unavailable on this host, and the one step left.</sub></td></tr>
</table>

### Keep a goal honest

A goal in LitHermes has criteria, and "done" waits until each has a signed test run behind it. The card shows that in the classic CLI and in the Ink TUI, and a toast follows the gate when it changes.

<table>
<tr><td width="50%" valign="top"><img src="./assets/showcase/card-working.webp" width="400" alt="The goal card with two of three criteria proven, the signed run R001 and the next thing the gate waits for." /><br /><b>The goal card</b><br /><sub><code>/lit-loop</code> shows it under its acknowledgement: stage map, proof 2/3, run R001, and what the gate waits for.</sub></td><td width="50%" valign="top"><img src="./assets/showcase/card-stale.webp" width="400" alt="The goal card after a file changed: run R001 is marked stale and the next step names src/parse.mjs." /><br /><b>A run goes stale</b><br /><sub>A source file changed after the run, so the gate stays closed until it is re-run.</sub></td></tr>
<tr><td width="50%" valign="top"><img src="./assets/showcase/card-done.webp" width="400" alt="The goal card done: three of three criteria proven, run R002 green, gate open." /><br /><b>Done means the gate is open</b><br /><sub>Three of three criteria, the later run green.</sub></td><td width="50%" valign="top"><img src="./assets/showcase/tui-working.webp" width="400" alt="The goal in the Ink TUI with three helper lanes, the loaded skills, context use and the branch." /><br /><b>The same goal in the Ink TUI</b><br /><sub>Helper lanes with their calls, skills loaded, context use, branch.</sub></td></tr>
<tr><td colspan="2" valign="top"><img src="./assets/showcase/toasts.webp" width="820" alt="Three versions of one gate toast: closed with the next step, closed because a run went stale, open." /><br /><b>One gate toast, three versions</b><br /><sub>Closed with the next step, closed by a stale run, then open. The Ink TUI and Desktop replace it in place; the classic CLI prints each version as a line.</sub></td></tr>
</table>

### Come back after a break

Type `lit now`. In a session with work it tells you what is done, what is running and what you do now, and running work goes on afterwards. In a new session it shows the card below. "What should I do now?" or "현재 상황은?" as the whole message does the same without `lit`.

`lit adhd` is the same thing under another name. The card reads your Hermes sessions, plans and git history and answers in six lines, in the language you are answered in; add `--en` (or write "in English") for English. `lit now detail` opens the full board from any session, and `--here`, `--since 7d` or `--max 5` after `lit now` opens the card from any session.

<table>
<tr><td width="50%" valign="top"><img src="./assets/showcase/adhd-verdict-en.webp" width="400" alt="The prompt lit adhd --en and the English verdict card: the one thing to do now, what to type, why, and what waits." /><br /><b>lit adhd --en</b><br /><sub>The one thing to do now, what to type, why, and what waits behind it.</sub></td><td width="50%" valign="top"><img src="./assets/showcase/adhd-verdict-ko.webp" width="400" alt="The prompt lit adhd and the same verdict card in Korean." /><br /><b>lit adhd</b><br /><sub>The same card in Korean.</sub></td></tr>
<tr><td width="50%" valign="top"><img src="./assets/showcase/adhd-board.webp" width="400" alt="Terminal showing lit adhd detail --en and the board: do this now, at a glance, milestones, done lately, still to do, don't forget and the roadmap." /><br /><b>lit adhd detail --en</b><br /><sub>Milestones, what is left, what not to forget, plan gauges.</sub></td><td width="50%" valign="top"></td></tr>
</table>

## A plan runs without asking questions

`/start-work <plan file>` runs a plan row by row and asks you nothing on the way. So does `yes` or `go` to the question that `lit plan` ends with. Before the first row, LitHermes saves a copy of your project in a private store, `.hermes/lithermes/snapshots.git`, and leaves your own git alone. The copy skips `.git`, `node_modules`, `.env*`, `*.pem`, `*.key`, `id_*` and any file over 5 MB. In a project over 500 MB or 50,000 files the largest folders are left out until the rest fits, and the start note and the end report name them; a change or a delete in there cannot be undone, and the run refuses to delete such a folder whole. The last five runs are kept. The run then does every local step itself and refuses only a short list: a push, tag, publish, version bump or release; git commands that rewrite history; a commit outside the plan's `Run charter:` line; secrets and settings files; writes into `.git`, into LitHermes's own state folder or outside the project; a download piped into a shell; and `sudo`. A refused step is not parked and nobody is asked. It lands in one report when the run closes, together with the rows done, the rows marked `BLOCKED:` or `IMPOSSIBLE:`, the skipped steps written as commands you can run yourself, and the way back.

**The restore point.** The way back is `hermes lithermes restore <run id>`, run in the project folder. The report prints it with the real id. It writes the saved files back, also over newer edits, and keeps the files the run created; add `--exact` to take those away too. Nothing is lost: what a restore writes over or takes away is first moved to `.hermes/lithermes/restored-over/`, and the answer names that folder. Secret files were never saved, so a restore never touches them.

**Switching.** The no-question run is the default for a run you start. `hermes lithermes config autonomy ask` makes your runs ask instead, `config autonomy zero-touch` brings the default back, and `hermes lithermes autonomy` shows which one is in force. The value lives in `config.json` under `lithermes/` in your Hermes home, `LITHERMES_AUTONOMY` overrides it in one shell, and a change applies from the next run. When the copy cannot be made, for example because there is no git, the run says so once and asks as before.

**The asking run.** With `ask`, a call outside the run's grants is parked and does not run, and the run goes on with the rows it can do. When it ends, one list shows each parked command in full. A local step you can undo is marked `[B]` and everything else `[X]`. You answer with the whole prompt: `lit approve` runs the `[B]` steps, `lit approve x` the `[X]` ones, `lit deny` drops them, and `lit skip-row [N]` ticks off a row that waits for you. A bounded `/lit-loop` run always asks this way, and `/lit-loop ping on` sends one message per parked step. The first three pictures below show the asking run; the last is the no-question run's end report.

In both runs, secrets and Hermes settings are refused and never parked, `pause` (or `lit pause`) stops the driving and `continue` (or `lit resume`) restarts it, and `lit cancel` ends the run. Nothing starts unless you type `lit` or a slash command.

<table>
<tr><td width="50%" valign="top"><img src="./assets/showcase/park-ping.webp" width="400" alt="A gateway message naming a parked write and the words lit approve, lit deny and lit cancel." /><br /><b>A parked step pings you</b><br /><sub>With <code>/lit-loop ping on</code>: one message per parked step, naming what waits and the words to type.</sub></td><td width="50%" valign="top"><img src="./assets/showcase/ap-inbox.webp" width="400" alt="The end-of-run list: release steps as X, local steps as B, each in full, with the five answers." /><br /><b>The end-of-run list</b><br /><sub>A <code>/start-work</code> run: release steps wait as [X], two local steps as [B], each in full, with the answers that settle them.</sub></td></tr>
<tr><td width="50%" valign="top"><img src="./assets/showcase/ap-approve.webp" width="400" alt="lit approve runs the two B steps and lists the three X steps again." /><br /><b>lit approve</b><br /><sub>Runs the two [B] steps and lists the [X] release steps again.</sub></td><td width="50%" valign="top"><img src="./assets/showcase/ap-end-report.webp" width="400" alt="The no-question run's end report: rows done, a blocked row, the refused commands listed as skipped steps to run by hand, and the restore command." /><br /><b>The no-question end report</b><br /><sub>Nothing waits for an answer: done rows, the blocked row, refused steps listed to run yourself, and the way back.</sub></td></tr>
</table>

## While you are away

Two helpers tell you when a long run needs you.

- **A message when a step parks.** In the asking run, a `/start-work` run names each parked step in one line under the reply. When a bounded run parks a step, Hermes posts one line: the run, the step, and that `lit approve` allows it and `lit deny` refuses it. On a messaging gateway it lands in the chat; in the TUI or Desktop it is a notification. Approving stays with you. Both are on by default and read one switch: `/lit-loop ping off` (or `LITHERMES_PARK_PING=0`) turns both off, `/lit-loop ping on` turns them back on.
- **A follow-up report.** `hermes lithermes followup --every "every 2h"` prints a job for Hermes' cron scheduler and creates nothing itself; add it with the `hermes cron create` line it shows. Each time the job fires, LitHermes reads the plan rows, bounded runs and parked steps, and sends one report only when something changed. That cron session can only read.

## What you get

LitHermes installs 42 skills (32 core skills and the ten extension stubs), their slash commands and the `goal_*` work tools. Most days you will use a handful, each started with a word or two; [Everyday routes](./skills.md#everyday-routes) walks through each one. A request without `lit` gets a light touch: when it asks for a plot of your data or for a diagram, and the matching extension is installed in your profile, LitHermes adds a short note offering `lit-scientific-visualization` or `lit-diagram-drawer`, or neither, and the model decides. Nothing loads by itself. An extension you have not installed is not offered here; type `lit` with the request, or its slash command, and Hermes asks once whether to install it.

| Start with | What you get |
| --- | --- |
| `lit fix the failing login test` | Each criterion taken from a failing test to a passing one and a check of the running result, then a list of what was verified |
| `lit plan add CSV export to the reports page` | A plan file and no code change, ending in one test command that decides when it is done; answer `yes` to start the work, or `yes goal` to start it and get the `/goal` lines to paste. Typing `/start-work <the plan file it wrote>` starts the same run. It saves a restore point, goes row by row without asking and closes itself when the check passes. A step it must never take for you, such as a push, is skipped and listed in one report ([how the run works](#a-plan-runs-without-asking-questions), [autopilot](./guide.md#start-work-autopilot); BLOCKED: Hermes has no turn-end hook that can continue a turn without a code edit, so an open run goes on with your next message) |
| `lit review the changes on this branch` | A plan review, or five reviewers who read the finished change separately and lead with what they found; `/review-plan plans/<file>.md` asks for the read-only plan review, which ends in `PASS`, `ITERATE` or `NEEDS-CONTEXT` |
| `lit research how do popular CLIs migrate old config files?` | An answer whose every claim carries its source; it stops at logins and paywalls |
| `humanizer 이 문단을 자연스러운 한국어로 다듬어줘: …` | Stiff Korean or English prose rewritten with facts, hedges and register kept, and your files left alone |
| `lit brainstorm <ask>` | Many options, then a short list with trade-offs; your pick goes to an interview or to `lit plan` |
| `ultra-brainstorm <ask>` | One question about how many idea children to launch, with the cost, then hundreds of cheap `delegate_task` children and a judged top list |
| `lit team split the migration across workers` | This session leads: it hands out slices, watches them, merges, re-checks and reports once; members never commit |
| `lit hijack https://example.com/post into my lit-humanizer skill` | A technique you read about, licence-checked, rebuilt in your skill and proven on the same prompt |
| `lit now` | Where this session stands and what you do now, which may be nothing; in a new session, a read-only six-line card of your recent sessions. `lit adhd` is the same |
| `lit now detail` | The full board: what is done, what is left, each plan's progress and what not to forget |

Every route also works through a Hermes gateway such as Telegram or Discord, so you can start a plan at your desk and check on it from a phone. A gateway loads a new or updated plugin only when it restarts, and `lithermes doctor` tells you when the running one is older than your last install.

[All routes](./guide.md#core-commands) and [all 42 skills, with a picture of each](./skills.md).

## Skills and helpers, on their own

Start a prompt with `lit` and LitHermes reads your wording, picks the skills that fit and decides whether helpers would pay off. Seven skills ship their key steps: `debugging`, `refactor`, `review-work`, `litresearch`, `structural-search`, `lit-humanizer` and `lit-crucible`. Their steps go straight into the turn, so Hermes does not have to find the skill file first. Hermes names its choice in one line, such as `Skills: debugging use | refactor skip: nothing to restructure`, and repeats that line in its final reply. Any other skill is loaded with `skill_view`. To pick the skills yourself, type them after `lit`: `lit +viz +review build the results page` (up to eight beside the lead).

Helpers follow the shape of the task, on a ladder of five rungs. `single` is the default, so coupled edits and small tasks stay with Hermes. `explore` hands a read across many files to one read-only helper that returns a short list of files and lines. `parallel` gives each independent unit, such as a named package, service or module, its own helper in its own git worktree, and Hermes merges the results and runs every test. `fan-out` covers dozens of similar items and asks you in one line before anything starts. `review` adds one fresh reviewer before a risky change counts as done, with a limit of about five minutes and the likeliest failures first. The `Route:` line that a `lit` work prompt gets tells Hermes which rung applies.

**Nothing happens without `lit`.** A prompt without the word starts no workflow, loads no skill steps and calls no helpers. Only three things reach it. A run that is already open keeps its guard on, an open goal keeps its gate, and a plain request to plot data or draw a diagram can carry one short note that offers an installed skill and "none". A host older than Hermes 0.21 also adds one line that lists the skills you can load.

## Commands and settings

One command shows and changes every setting. `hermes lithermes config` lists each key with its value and choices and writes nothing, and `config <key> <value>` changes one. The installer's `lithermes config` reads and writes the same files. A wrong key or value changes nothing and exits 64. The keys are `autonomy`, `receiptGate`, `verifyNudge`, `mark`, `look`, `cardWords`, `notice`, `autoHandoff`, `club`, `agentFile`, `autoUpdate`, `permissionMode`, `bell` and `attribution` (Hermes has no such setting, so it only says so), and [the guide](./guide.md#core-commands) says what each one does. A value you set survives an uninstall.

| Command | What it does |
| --- | --- |
| `hermes lithermes autonomy [zero-touch\|ask]` | Shows or sets the mode of the next plan run |
| `hermes lithermes restore <run id> [--exact]` | Puts the project back as it was when a plan run began |
| `hermes lithermes why "<prompt>"` | Shows the route, the rule that chose it, the runner-up and the skill plan a prompt would get; changes nothing |
| `hermes lithermes prune`, or `lit prune` | Reports the text Hermes loads every session (`AGENTS.md`, `.cursorrules`, `SOUL.md`, memory files) and the lines a test or lint would hold better; changes no file |
| `hermes lithermes sessions` | Lists this project's sessions of the last seven days |
| `hermes lithermes evidence`, or `/lit-evidence` | Prints criteria and evidence, helper lanes and gates; writes nothing |
| `hermes lithermes start-work-next` | Prints the line that continues the newest open plan |
| `hermes lithermes public-read <url>` | Reads one public page with no cookies and says whether it passed or why it stopped |
| `hermes lithermes invite @id`, or `lit invite @id` | Records who invited you, on this machine only; nothing is sent |
| `hermes lithermes agent-file project` | Writes the LitHermes block into this project's `AGENTS.md`; `config agentFile on` does the same for an existing profile `SOUL.md` |
| `hermes lithermes workflow-check`, `workflow-stage <family> <stage>` | Reports whether this Hermes has native `/goal`, `delegate_task` and `pre_verify`; moves a row of the workflow map (outside a Hermes session add `--session <id>`) |
| `lithermes update` | Asks npm now and installs the newest version with your saved choices. `--dry-run` only prints the line. `--yes` is accepted for scripts and does the same update; it never installs the extension pack |
| `lithermes install --permission-mode safe\|balanced\|yolo` | Stores your pick and prints the Hermes line for it, such as `hermes --yolo`; Hermes takes the mode per run |
| `lithermes install --auto-handoff <percent>\|off` | Sets the context percent at which automatic handoff writes its note, and skips the install question for it. The installer's dial asks the same thing; Enter on the dial keeps what is in force |
| `lithermes path`, `lithermes run -- <args>` | Prints the installed plugin folder; starts `hermes` with your arguments |
| `lithermes extensions prune-versions` | Explains that Hermes keeps one installed copy of each extension and points at `prune-backups` |

## The workflow map

In the terminal a Hermes plugin cannot add a panel or a status bar segment of its own (the [Desktop pane](#in-hermes-desktop) is the exception), so LitHermes shows where the work stands inside the reply itself. While a plan is being worked through, each reply ends with one map row:

```text
🔥 LIT · lit-loop — 📝 plan ✓ › 🔨 WORK ▰▰▰▱▱▱▱ 3/7 › 🔍 · › 🏁 ·
```

| Part of the row | Meaning |
| --- | --- |
| `LIT · lit-loop` | The workflow |
| `plan ✓` · `WORK ▰▰▰▱▱▱▱ 3/7` · `🔍 ·` | A stage behind you carries a tick; the one you are in is in capitals with a gauge and a count of finished rows; a dot marks a stage not reached yet |
| `3/22 · 18 blocked` | How many open rows of the plan are marked `BLOCKED:` or `IMPOSSIBLE:`. It is there only when there are some and the terminal has room for it |

LitHermes builds the row from the plan, the run and the litgoal criteria saved in your project, so it keeps up without the model reporting each step. A stage with nothing saved is left out, and file names and commands never appear.

## The look in your terminal

**The Ignition skin.** The Hermes CLI gets a look of its own: the skin greets you with the small sunset mark, the `LitHermes` version and `LIT ready`, says `stay lit` when you leave, and draws the banner in orange, lime, ivory and navy.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/screens/welcome-dark.webp" /><img src="./assets/screens/welcome-light.webp" width="960" alt="Terminal card titled demo — hermes. After ~/demo $ hermes and a line of dots for the cut Hermes banner, the small LIT mark in orange, ivory and lime, then the lines &quot;LitHermes&quot; and &quot;LIT ready&quot;, and another line of dots. Below, the typed &quot;/exit&quot; is followed by &quot;Shutting down… (finalizing session)&quot; and then &quot;stay lit&quot;." /></picture></p>

*Captured from a real Hermes session with the Ignition skin selected. The Hermes banner, tip and warnings between the pictured lines are cut.*

- **Spinner and helpers.** While Hermes works, the spinner turns in flame faces such as `(🔥 lit)` with short verbs like `lit-looping` and `verifying`, and `/agents` shows the helpers Hermes sent out with `delegate_task`.
- **Other skins.** Pick Ignition on the HUD accent card, or with `install --hud ignition`; `lithermes hud` lists the others, and `/skin lithermes-tokyonight-day` reads well on a light terminal.
- **Bell.** If you step away during long work, add `--bell` to the install and Hermes rings the terminal bell when a turn ends; it stays off otherwise, and a `display.bell_on_complete` value you chose is kept.
- **The LIT mark.** `lithermes install`, `doctor` and `--help` open with a large synthwave LIT mark sized to your terminal, with the version under it. A pipe, a CI log, an agent's tool call or a terminal without UTF-8 gets one plain line, `LIT · hermes agent`, and the version. In the classic CLI on a terminal that announces truecolor or 256 colours, on a dark or unknown background (not Apple Terminal's default light profile, unless you opt in), the HUD card is one framed card (Hermes 0.23, which runs commands in its gateway, keeps plain bar rows) that starts with a small `🔥 LIT` pill, with a still sunset beside its words when there is room.
- **The goal card in `hermes --tui`.** While your session has a lit goal, a framed card sits under the prompt: the stage, the goal, how much is proven and what comes next, and, when Hermes reports them, the running tool, the helpers working in parallel, the skills in use and how full the context is. A sun sets over a small sea in the empty part of the card. It moves only while a turn runs, stands still when it is your turn, and takes no rows at all when there is no goal. `lithermes hud card still` stops the motion, and `lithermes hud card off` removes the card. While the model works and no stage is active, the card says a fire word such as `KINDLING ●`; `lithermes config cardWords off` makes that `WORK ●`. Pills and gauges have round ends where the terminal can draw them.
- **The list in Tern's sidebar.** In the Tern terminal, `lithermes tern on` shows your `hermes --tui` chats in the sidebar, those that wait for you first. `lithermes tern off` takes the list out. [What it shows and what it keeps](./guide.md#the-list-in-terns-sidebar).
- **Gateways.** Gateway messages never show the CLI skin. [The skin, the marks and the film](./tour.md).

## In Hermes Desktop

The goal, whether its gate is open and a six-step timeline sit in a right-hand pane. It is Off by default: in Hermes Desktop 0.23 or later, switch LitHermes on under Capabilities > Plugins.

Hermes Desktop has no separate edition of LitHermes. The same plugin runs there and adds the goal pane below. The pane shows criteria, helper lanes and gates, and its look follows the `look` setting. It has no editor for the card options, so change them from a terminal with `hermes lithermes config`; the next session follows. The pane has not been tried in the live app, so treat it as untested. A restore after a plan run is also a terminal command.

<img src="./assets/desktop-pane.webp" width="360" alt="The LitHermes pane in Hermes Desktop for the goal Month-end export CI green. Timeline: Plan, 3 criteria; Runs, R003, R004 and R005 each marked stale; Review, no blockers; Gate, CLOSED with 9 reasons; Handoff, not written yet; Resume, fresh session. Three criteria are pending, the three evidence rows citing run R005 read stale, and the first reason says C001 evidence R005 is stale because tally/export.py changed after the run." />

## What LitHermes puts where

LitHermes needs Hermes Agent 0.21.3 or later, Node.js 18 or later, and write access to your Hermes home. The skills that make films, decks and Word files moved to `wjgoarxiv-skills` with the tools they need, so LitHermes itself needs nothing more. Three places on your machine hold LitHermes, and they fill up at different times:

| Place | What it holds | When |
| --- | --- | --- |
| Hermes home | The plugin folder, the switch in `config.yaml` (after a backup), the skins, the install record, update cache and backups | The installer writes only here |
| Project `.hermes/lithermes/` | Goals, plans, evidence, signed run notes and handoff cards | Once you work in the project |
| Profile `skills/` | Extensions you copied, beside the plugin | Upgrades and uninstalls leave them alone |

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/diagrams/install-map.en.dark.png" /><img src="./assets/readme/diagrams/install-map.en.light.png" width="960" alt="lithermes install --yes --no-style copies plugins/lithermes/ into the Hermes home (~/.hermes or $HERMES_HOME), switches the plugin on in config.yaml, adds skins/lithermes-*.yaml and records itself under lithermes/. Extensions copied into skills/&lt;id&gt; are left alone. At work the plugin writes .hermes/lithermes/ in the project; lit-plan writes plans/ and /lit-handoff writes HANDOFF.md. The automatic update asks npm, backs up into auto-update/&lt;id&gt;/backup/, runs install --yes --no-hud, then doctor --offline: on a pass you restart Hermes, on a failure the backup goes back." /></picture></p>

It keeps itself up to date, following the bottom row of the picture. When you run `install`, `check` or `doctor` in a terminal, or send the first message of an interactive Hermes CLI session, it looks for a newer stable release, backs up your plugin and settings, installs it and runs `doctor --offline`; if anything fails, the backup goes back. Gateways and the full-screen TUI never update this way, and `LITHERMES_NO_AUTO_UPDATE=1` lets you install updates yourself; [Updates](./install.md#updates) lists every step and switch.

## Records on your machine

**Its records stay on your machine.** On its own, LitHermes goes online for one thing: it asks npm whether a newer version exists, which you can switch off with `LITHERMES_NO_UPDATE_CHECK=1` or skip for one run with `--offline`. Things you ask for can go online too: installing an extension fetches the shelf from GitHub, and research reads public pages. Your prompts go to whichever model provider Hermes is set up with, as before. Four details are worth knowing:

- **Run notes** show that the plugin saw a command finish with that exit code; they do not show that the command tested anything useful.
- **The test watch** behind `/lit-accept-tests` keeps its counts in a project file that a model with a raw shell could empty.
- **Resume offers** read other sessions' goal files in the same project, but only goals this install sealed with its own key (kept in your Hermes home). `LITHERMES_GOAL_RESUME=0` turns that off.
- **Handoff cards** are written when Hermes closes the session, which can be well after your last message.

[Privacy and local records](./privacy.md) lists every file it writes, and [what the plugin checks, reads and starts](./privacy.md#what-the-plugin-checks-reads-and-starts) covers the rest: the run signature, the Desktop pane's read-only route, the processes it launches, the Hermes internals it reads and the one install-scan caution. [Installing, updating and removing](./install.md) has the check and removal commands.
