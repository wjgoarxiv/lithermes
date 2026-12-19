<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="./docs/assets/cover-motion-still.webp" /><img src="./docs/assets/cover-motion.webp" width="100%" alt="LitFamily motion cover: a terminal in a sunset look. LitHermes's round-cornered goal card frames the screen with its stage map, proof gauge, goal, runs and gate, a pixel LITFAMILY wordmark and a striped half-sunk sun fill the middle, the row of seven product names lights LITHERMES, and a Hermes prompt types a request at the bottom." /></picture></p>

# LitHermes

**Keep the work lit.**

LitHermes is an add-on for [Hermes Agent](https://github.com/NousResearch/hermes-agent). It makes Hermes check its own work before it says "done", and leaves a note so the next session starts where this one stopped.

<p align="center">
<a href="https://www.npmjs.com/package/@litfamily/lithermes"><img src="https://img.shields.io/npm/v/%40litfamily%2Flithermes?style=flat-square&label=npm&labelColor=080d14&color=ff6337" alt="npm version" /></a>
<a href="https://www.npmjs.com/package/@litfamily/lithermes"><img src="https://img.shields.io/npm/dm/%40litfamily%2Flithermes?style=flat-square&label=downloads&labelColor=080d14&color=ff6337" alt="npm downloads per month" /></a>
<a href="./LICENSE"><img src="https://img.shields.io/github/license/wjgoarxiv/lithermes?style=flat-square&labelColor=080d14&color=d7f75b" alt="MIT license" /></a>
<a href="https://github.com/wjgoarxiv/lithermes/stargazers"><img src="https://img.shields.io/github/stars/wjgoarxiv/lithermes?style=flat-square&labelColor=080d14&color=f2efdf" alt="GitHub stars" /></a>
</p>

You ask Hermes for a feature. It writes the code and says it is finished, and a day later you find the tests never ran. You open a new session and explain the whole project again. With LitHermes you add `lit` to the same request. Hermes first writes down what "finished" means for this task, adds a test that fails, makes it pass, and ends by telling you what it checked and what it could not. When the session closes, it leaves a handoff note, and the next session in that project reads it and carries on. Four pieces make that hold:
- **A "done" that has to be earned.** When a reply says it is done while the goal's checks are still open, it ends with `⛔ LIT: not done — <reason>` and the goal will not close. A `lit` session that says done with no goal opened and no passing check of its own gets the same line, with that reason.
- **Tests you can trust.** A green counts only when the plugin watched that test command finish with exit 0 and signed a receipt for it. Change the code afterwards and the receipt goes stale until the tests run again. Delete a test, drop an assertion or add a skip, and the goal stays closed until you accept the change yourself with `/lit-accept-tests <reason>`; the model has no way to do that.
- **A note for tomorrow.** When a session that held a goal closes, a handoff card is written under `.hermes/lithermes/handoff/`. The next session in that project offers the unfinished goal, and a bare `lit` picks it up.
- **A pane in Hermes Desktop.** The goal, whether its gate is open and a six-step timeline sit in a right-hand pane. It is Off by default: in Hermes Desktop 0.23 or later, switch LitHermes on under Capabilities > Plugins.<br /><br /><img src="./docs/assets/desktop-pane.webp" width="360" alt="The LitHermes pane in Hermes Desktop for the goal Month-end export CI green. Timeline: Plan, 3 criteria; Runs, R003, R004 and R005 each marked stale; Review, no blockers; Gate, CLOSED with 9 reasons; Handoff, not written yet; Resume, fresh session. Three criteria are pending, the three evidence rows citing run R005 read stale, and the first reason says C001 evidence R005 is stale because tally/export.py changed after the run." />

<p align="center"><a href="#install">Install</a> &nbsp; <a href="#quick-start">Quick start</a> &nbsp; <a href="#what-you-can-make">Showcase</a> &nbsp; <a href="./docs/guide.md"><img src="./docs/assets/readme/lucide-book-open.svg" width="16" alt="" /> Guide</a> &nbsp; <a href="./docs/skills.md">Skills</a> &nbsp; <a href="./docs/guide.md#safety">Safety</a> &nbsp; <a href="./README_Ko-KR.md">한국어</a> &nbsp; <a href="https://www.npmjs.com/package/@litfamily/lithermes">npm</a></p>

<p align="center"><img src="./docs/assets/demo.webp" width="960" alt="A silent loop of a Hermes TUI session with LitHermes. The prompt &quot;lit add a --shout flag that prints the greeting in capitals, with a test&quot; gets the question &quot;Set goal for this lit-loop: /goal ...? (yes / no)&quot; with its answer guide; after yes, goal_set puts the goal card in the dock under the prompt. A red run R001 ✗ exit 1 and a green run R002 ✓ land on the card, proof reaches 1/1 and the gate shows OPEN ✓, then DONE ✓. The card leaves with the next message." /><br /><sub>One request from start to finish: the goal question, the goal card in the dock, a red and a green signed run, the open gate and DONE. The card is LitHermes' own output, drawn by its own card code; the Hermes screen around it is redrawn.</sub></p> <!-- demo-gif -->

### Two ways to use it

**The easy way.** Write your request as usual and put `lit` at the start or at the end. Hermes sets the goal, writes a failing test, fixes the code, checks the result and tells you what it checked. The word works the same at either end: when it comes last, the words before it become the objective, so `fix the login redirect lit` gets the same goal question as `lit fix the login redirect` in a project with a test command. `lit-loop` and `litwork` work at the end too, and `lit continue` on its own carries on without asking for a new goal. A request without `lit` is left alone ([what still applies](#skills-and-helpers-on-their-own)). Most tasks need nothing more:

```text
fix the date parsing bug in src/dates.py lit
```

**The full workflow.** For a bigger job, go one step at a time. Each step hands its result to the next, and you can skip any step you do not need.

| Step | Type | What happens |
| --- | --- | --- |
| 1. Explore | `lit brainstorm <question>` | Many options, then a short list with trade-offs |
| 2. Clarify | `/deep-interview <idea>` | Hermes asks questions until the goal is clear enough to build |
| 3. Plan | `lit-crucible <approach>` or `lit plan <task>`, then `/review-plan <plan file>` | Crucible attacks the approach first and hands what survives to a plan; `lit plan` writes the plan file and changes no code; `/review-plan` checks it before you build |
| 4. Build | `/start-work <plan file>` or `/lit-loop <task>` | Hermes does the work, with tests and checks along the way |
| 5. Review | `/review-work` | Five reviewers read the change separately and lead with what they found |
| 6. Hand off | `/lit-handoff` | The result and the next step go into `HANDOFF.md` in the project |

Install with one line, then restart Hermes ([Install](#install) has the details): `npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes --no-style`

## What you can make

What LitHermes shows is the work itself: a goal whose state you can see, a gate that says why it is closed, and a short list of what waits for you. Every picture below is LitHermes's own output, captured from the package in a scratch Hermes home.

### Install, with questions first

The installer asks one card at a time and keeps a default on each. Nothing is written before you confirm the model route, and it closes with a receipt of what it set and what the host does not offer.

<table>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/install-lead.webp" width="400" alt="Terminal showing the LIT sunset mark, then the installer's Lead model card with gpt-6.3-astra at xhigh marked as the default." /><br /><b>The installer asks before it writes</b><br /><sub>The Lead model card, with its default marked. A new install leads on <code>gpt-6.3-astra</code> at <code>xhigh</code>, marked here as the default.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/install-receipt.webp" width="400" alt="Terminal showing the install receipt card: plugin path, model config updated, routes, settings the host does not offer, and a restart step." /><br /><b>The receipt it closes with</b><br /><sub>What was installed, what is unavailable on this host, and the one step left.</sub></td></tr>
</table>

### Keep a goal honest

A goal in LitHermes has criteria, and "done" waits until each has a signed test run behind it. The card shows that in the classic CLI and in the Ink TUI, and a toast follows the gate when it changes.

<table>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/card-working.webp" width="400" alt="The goal card with two of three criteria proven, the signed run R001 and the next thing the gate waits for." /><br /><b>The goal card</b><br /><sub><code>/lit-loop</code> shows it under its acknowledgement: stage map, proof 2/3, run R001, and what the gate waits for.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/card-stale.webp" width="400" alt="The goal card after a file changed: run R001 is marked stale and the next step names src/parse.mjs." /><br /><b>A run goes stale</b><br /><sub>A source file changed after the run, so the gate stays closed until it is re-run.</sub></td></tr>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/card-done.webp" width="400" alt="The goal card done: three of three criteria proven, run R002 green, gate open." /><br /><b>Done means the gate is open</b><br /><sub>Three of three criteria, the later run green.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/tui-working.webp" width="400" alt="The goal in the Ink TUI with three helper lanes, the loaded skills, context use and the branch." /><br /><b>The same goal in the Ink TUI</b><br /><sub>Helper lanes with their calls, skills loaded, context use, branch.</sub></td></tr>
<tr><td colspan="2" valign="top"><img src="./docs/assets/showcase/toasts.webp" width="820" alt="Three versions of one gate toast: closed with the next step, closed because a run went stale, open." /><br /><b>One gate toast, three versions</b><br /><sub>Closed with the next step, closed by a stale run, then open. The Ink TUI and Desktop replace it in place; the classic CLI prints each version as a line.</sub></td></tr>
</table>

### Come back after a break

`lit adhd` reads your Hermes sessions, plans and git history and answers in six lines. The card is in Korean by default; add `--en` (or write "in English") for English. `lit adhd detail` opens the board.

<table>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/adhd-verdict-en.webp" width="400" alt="The prompt lit adhd --en and the English verdict card: the one thing to do now, what to type, why, and what waits." /><br /><b>lit adhd --en</b><br /><sub>The one thing to do now, what to type, why, and what waits behind it.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/adhd-verdict-ko.webp" width="400" alt="The prompt lit adhd and the same verdict card in Korean." /><br /><b>lit adhd</b><br /><sub>Without a flag the card is in Korean.</sub></td></tr>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/adhd-board.webp" width="400" alt="Terminal showing lit adhd detail --en and the board: do this now, at a glance, milestones, done lately, still to do, don't forget and the roadmap." /><br /><b>lit adhd detail --en</b><br /><sub>Milestones, what is left, what not to forget, plan gauges.</sub></td><td width="50%" valign="top"></td></tr>
</table>

### A plan runs without asking questions

`/start-work <plan file>` runs a plan row by row and asks you nothing on the way. So does `yes` or `go` to the question that `lit plan` ends with. Before the first row, LitHermes saves a copy of your project in a private store, `.hermes/lithermes/snapshots.git`, and leaves your own git alone. The copy skips `.git`, `node_modules`, `.env*`, `*.pem`, `*.key`, `id_*` and any file over 5 MB. A project over 500 MB or 50,000 files gets no copy, and the last five runs are kept. The run then does every local step itself and refuses only a short list: a push, tag, publish, version bump or release; git commands that rewrite history; a commit outside the plan's `Run charter:` line; secrets and settings files; writes into `.git`, into LitHermes's own state folder or outside the project; a download piped into a shell; and `sudo`. A refused step is not parked and nobody is asked. It lands in one report when the run closes, together with the rows done, the rows marked `BLOCKED:` or `IMPOSSIBLE:`, the skipped steps written as commands you can run yourself, and the way back.

**The restore point.** The way back is `hermes lithermes restore <run id>`, run in the project folder. The report prints it with the real id. It writes the saved files back and keeps the files the run created; add `--exact` to remove those too. Secret files were never saved, so a restore never touches them.

**Switching.** The no-question run is the default for a run you start. `hermes lithermes config autonomy ask` makes your runs ask instead, `config autonomy zero-touch` brings the default back, and `hermes lithermes autonomy` shows which one is in force. The value lives in `config.json` under `lithermes/` in your Hermes home, `LITHERMES_AUTONOMY` overrides it in one shell, and a change applies from the next run. When the copy cannot be made, for example because there is no git or the project is too big, the run says so once and asks as before.

**The asking run.** With `ask`, a call outside the run's grants is parked and does not run, and the run goes on with the rows it can do. When it ends, one list shows each parked command in full. A local step you can undo is marked `[B]` and everything else `[X]`. You answer with the whole prompt: `lit approve` runs the `[B]` steps, `lit approve x` the `[X]` ones, `lit deny` drops them, and `lit skip-row [N]` ticks off a row that waits for you. A bounded `/lit-loop` run always asks this way, and `/lit-loop ping on` sends one message per parked step. The first three pictures below show the asking run; the last is the no-question run's end report.

In both runs, secrets and Hermes settings are refused and never parked, `pause` (or `lit pause`) stops the driving and `continue` (or `lit resume`) restarts it, and `lit cancel` ends the run. Nothing starts unless you type `lit` or a slash command.

<table>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/park-ping.webp" width="400" alt="A gateway message naming a parked write and the words lit approve, lit deny and lit cancel." /><br /><b>A parked step pings you</b><br /><sub>With <code>/lit-loop ping on</code>: one message per parked step, naming what waits and the words to type.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/ap-inbox.webp" width="400" alt="The end-of-run list: release steps as X, local steps as B, each in full, with the five answers." /><br /><b>The end-of-run list</b><br /><sub>A <code>/start-work</code> run: release steps wait as [X], two local steps as [B], each in full, with the answers that settle them.</sub></td></tr>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/ap-approve.webp" width="400" alt="lit approve runs the two B steps and lists the three X steps again." /><br /><b>lit approve</b><br /><sub>Runs the two [B] steps and lists the [X] release steps again.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/ap-end-report.webp" width="400" alt="The no-question run's end report: rows done, a blocked row, the refused commands listed as skipped steps to run by hand, and the restore command." /><br /><b>The no-question end report</b><br /><sub>Nothing waits for an answer: done rows, the blocked row, refused steps listed to run yourself, and the way back.</sub></td></tr>
</table>

### Drawings, decks, documents, interfaces and films

The ten skills that make those things are LitFamily extensions on the `wjgoarxiv-skills` shelf, so you add the ones you use beside LitHermes; [Extensions](#extensions) names them and shows how. [Skills and commands](./docs/skills.md#moved-to-wjgoarxiv-skills) has the list.

## Why LitHermes

Hermes Agent is good at the task in front of it. Work that outlasts one sitting is harder: the conversation gets compacted, the terminal closes or the gateway restarts, and next time you first have to work out what was decided, what was really tested and what was left half done. And "done" often means only that the model said so.

LitHermes gives each session a routine and keeps a record of it; for a bigger change, `lit plan` writes a plan you approve before anything is edited. Goals, plans and evidence stay on disk, so a fresh session reads them and carries on. Hermes still runs the model, the tools and your sign-in; LitHermes adds the way of working on top.

It suits people who already use Hermes on work that has to hold up: code that must keep passing its tests, reports and decks that go to other people, research you want sources for. It helps most when the work outlasts one sitting, or when you start it at your desk and check on it later from a phone through a gateway.

## Install

You need Hermes Agent, Node.js 18 or later, and write access to your Hermes home (normally `~/.hermes`). This page describes `@litfamily/lithermes@1.1.5`. Run this in any terminal:

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes --no-style
```

| Part | What the installer does |
| --- | --- |
| Plugin | Copies the Python plugin into your Hermes home and switches it on in `config.yaml`, after saving a backup of that file |
| Model routes | On a fresh home, writes one route for planning and review and one for helpers; a model you already chose is kept |
| Skins | Adds the Ignition skin and twelve more LIT skins |
| `--yes`, `--no-style` | Run it without stopping to ask, and keep the reply wording as it is |

Then restart the Hermes CLI and any running gateway, because Hermes loads a new plugin only when it starts.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/screens/install-dark.webp" /><img src="./docs/assets/screens/install-light.webp" width="960" alt="Terminal card titled demo — lithermes install. After ~/demo $ lithermes install --yes --no-style --offline --no-patch-installed-hermes, the INSTALL RECEIPT: &quot;Status Ready for Hermes&quot;, &quot;Package Installed LitHermes&quot; with the version number, &quot;Plugin ~/.hermes/plugins/lithermes&quot;, &quot;Model config updated&quot;, &quot;Auto-compaction unavailable (Hermes 0.23.0 exposes ratio-only compression; no exact 650K trigger schema)&quot;, &quot;Concurrency hard (per batch 20; async batches 3; potential children 60)&quot;, &quot;Recursion hard (depth 1, flat)&quot;. A dimmed “…” marks the cut route and skin lines, then &quot;TUI card PASS (on)&quot;, &quot;Next Restart any running Hermes gateway to load new plugins.&quot; and &quot;LitHermes is installed; restart Hermes to load the new plugin&quot;." /></picture></p>

*Captured from the real installer in a scratch Hermes home, run offline so nothing left the machine; some lines are cut. More screens are in the [tour](./docs/tour.md).*

**Look before you install.** `install --dry-run` prints every change and writes nothing. To keep your everyday setup untouched, point `HERMES_HOME` at a new, empty directory before you install and start Hermes with the same value; model routes may then show as unavailable, and `lithermes doctor --offline` is the check that tells you the plugin is in place. [Every flag, the trial profile and installing from a reviewed `.tgz`](./docs/install.md).

**Hand it to a coding agent.** With [this prompt](./docs/install.md#hand-the-install-to-a-coding-agent), the agent checks your setup, waits for your yes, installs the official package, runs the offline check and leaves the restart to you. An agent can also read the same steps from the installer itself: `lithermes install --agent` prints them and writes nothing.

## Extensions

LitHermes's core is complete and works on its own: planning, loops, goals, reviews, research, handoffs and prose cleanup all ship in this package. Ten skills that make files are LitFamily extensions, kept on the extension shelf [`wjgoarxiv-skills`](https://github.com/wjgoarxiv/wjgoarxiv-skills). Install the ones you use alongside LitHermes to get the full LitFamily experience:

| For | Extensions |
| --- | --- |
| Decks and documents | `lit-pptx`, `lit-docx` |
| Spreadsheets | `lit-xlsx` |
| Figures | `lit-diagram-drawer`, `lit-schematic`, `lit-scientific-visualization` |
| Design | `frontend-ui-ux`, `visual-qa` |
| Video covers | `lit-typographic-motion`, `readme-studio` |

Inside the package are 32 core skills, from `litwork` and `lit-plan` to `review-work`, `lit-handoff` and `lit-humanizer`, and every `lit` route runs on them; each of the ten extensions left only a stub with its name. The picture shows both parts, the families on the shelf, and the four steps `lithermes extensions install` takes to bring one extension into your profile: check, move aside, copy, receipt.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/diagrams/core-extensions.en.dark.png" /><img src="./docs/assets/readme/diagrams/core-extensions.en.light.png" width="960" alt="The LitHermes package holds 32 core skills in five groups (run the work, check it, think and research, carry it on, prose and code tools) and ten extension stubs. The stubs point to variants/lithermes/&lt;id&gt; on the wjgoarxiv-skills shelf, where the ten skills sit in five families: decks, documents (lit-docx and lit-xlsx), figures, design and video-covers. lithermes extensions install &lt;id&gt; --yes brings one in with four steps: check for a same-name skill in the folders Hermes reads (and stop if one competes), move an old skills/&lt;id&gt; whole into extension-backups/, copy the Hermes edition into the empty folder, write the receipt .litfamily-extension.json. The other verbs are list, check, update, remove and prune-backups." /></picture></p>

**Install one with the command.** Each extension has a Hermes edition, one self-contained folder under `variants/lithermes/`. This line brings it into your profile, and a new Hermes session picks it up. At a terminal it shows its plan and asks `Install now? [y/N]`, and Hermes asks the same one question when you ask for a deck; `--yes` skips the question for scripts:

```sh
npx --package @litfamily/lithermes@latest -- lithermes extensions install lit-pptx --yes
```

| Step | What it does |
| --- | --- |
| Check | Looks through every folder Hermes reads skills from; stops and names the path if another `lit-pptx` sits there |
| Move aside | Moves an old `skills/lit-pptx/` whole into `extension-backups/` of the profile, outside every folder Hermes reads skills from |
| Copy and receipt | Copies the skill into the emptied folder and writes a small receipt, `.litfamily-extension.json` |

The command keeps a shallow copy of the shelf in its own cache folder, or uses your clone, given with `--from <path>`. `extensions list`, `check`, `update --yes`, `remove <id> --yes` and `prune-backups --yes` keep your copies in order, `lithermes doctor` prints the check's summary, and [Skills and commands](./docs/skills.md#moved-to-wjgoarxiv-skills) says what each verb does.

**Or copy it by hand.** The same steps work without the command: clone the shelf once (`git clone https://github.com/wjgoarxiv/wjgoarxiv-skills.git`), set `ID` to the skill you want and paste the other lines in bash or zsh:

```sh
H="${HERMES_HOME:-$HOME/.hermes}"; ID=lit-pptx; SRC="$PWD/wjgoarxiv-skills/variants/lithermes/$ID"
[ -e "$H/skills/${ID:?}" ] && echo "taken: $H/skills/$ID" || echo "free: $H/skills/$ID"; grep -rlE --include=SKILL.md "^name: *[\"']?${ID}[\"']? *\$" "$H/skills" .hermes/skills .agents/skills 2>/dev/null; grep -A3 -E '^ *(external_dirs|create_dir):' "$H/config.yaml" 2>/dev/null
if [ -e "$H/skills/${ID:?}" ]; then mkdir -p "$H/extension-backups" && B=$(mktemp -d "$H/extension-backups/$(date +%Y%m%d-%H%M%S)-XXXX") && mv "$H/skills/$ID" "$B/" && echo "moved aside: $B/$ID"; fi
if [ -e "$H/skills/${ID:?}" ]; then echo "stopped: $H/skills/$ID is still there"; else mkdir -p "$H/skills" && cp -R "$SRC" "$H/skills/$ID" && echo "copied: $H/skills/$ID"; fi
printf '{"id":"%s","source":"%s","variant":"lithermes","installed_at":"%s"}\n' "${ID:?}" "$(printf %s "$SRC" | sed 's/[\\"]/\\&/g')" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$H/skills/$ID/.litfamily-extension.json"
```

The copy sits beside LitHermes in the profile's `skills/` folder, so upgrades and uninstalls leave it and its receipt alone. To update by hand, pull the clone and paste the last five lines again; either way, each run keeps the copy it replaces in its own dated backup.

**Until you add one, its name still answers.** `/lit-pptx`, or `lit` with a request for a deck, tells you it is an extension and gives you the command above. The installer prints this note after an install or an upgrade, and the first Hermes reply after that shows it once more; when `extensions check` finds a second copy or a folder without a receipt in your profile, the note adds the line that runs it. After an upgrade from an older release, the note also names the tool caches the old film, deck and Word skills left behind (`lithermes/motion/` and `lithermes/office/` in your cache folder) and the update backups that still hold those skills, which you can delete if you do not install those extensions.

## Quick start

Restart the Hermes CLI or gateway so it loads the plugin, then hand it one small task with `lit` in front:

```text
lit Build a to-do list in one HTML file without external dependencies. Implement add, complete, and delete; record what you checked and what remains.
```

1. The reply opens with a line of its own, `🔥 **LIT IGNITED · <discipline>** 🔥`, naming the route that took the request: `litwork` for a plain `lit`, `lit-plan` for a plan. It means the workflow has started; judge how it went from the result.
2. When the task is done, open the HTML file, try each action yourself, and ask Hermes to separate the checks it ran from anything still unverified.
3. Type `/lit-handoff`. The result and the next step go into `HANDOFF.md` in the project.
4. Closing the session stops the work, and that file is how it continues: next time, open a new session in the same project and ask Hermes to read the handoff before it carries on.

If you prefer commands, `/lit <request>` does the same. Telegram does not allow a hyphen in a command name, so on a Telegram gateway the plan and loop commands are `/lit_plan` and `/lit_loop`.

## The workflow map

In the terminal a Hermes plugin cannot add a panel or a status bar segment of its own (the Desktop pane above is the exception), so LitHermes shows where the work stands inside the reply itself. While a plan is being worked through, each reply ends with one map row:

```text
🔥 LIT · lit-loop — 📝 plan ✓ › 🔨 WORK ▰▰▰▱▱▱▱ 3/7 › 🔍 · › 🏁 ·
```

| Part of the row | Meaning |
| --- | --- |
| `LIT · lit-loop` | The workflow |
| `plan ✓` · `WORK ▰▰▰▱▱▱▱ 3/7` · `🔍 ·` | A stage behind you carries a tick; the one you are in is in capitals with a gauge and a count of finished rows; a dot marks a stage not reached yet |

LitHermes builds the row from the plan, the run and the litgoal criteria saved in your project, so it keeps up without the model reporting each step. A stage with nothing saved is left out, and file names and commands never appear.

**The Ignition skin.** The Hermes CLI gets a look of its own: the skin greets you with the small sunset mark, the `LitHermes` version and `LIT ready`, says `stay lit` when you leave, and draws the banner in orange, lime, ivory and navy.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/screens/welcome-dark.webp" /><img src="./docs/assets/screens/welcome-light.webp" width="960" alt="Terminal card titled demo — hermes. After ~/demo $ hermes and a line of dots for the cut Hermes banner, the small LIT mark in orange, ivory and lime, then the lines &quot;LitHermes&quot; and &quot;LIT ready&quot;, and another line of dots. Below, the typed &quot;/exit&quot; is followed by &quot;Shutting down… (finalizing session)&quot; and then &quot;stay lit&quot;." /></picture></p>

*Captured from a real Hermes session with the Ignition skin selected. The Hermes banner, tip and warnings between the pictured lines are cut.*

- **Spinner and helpers.** While Hermes works, the spinner turns in flame faces such as `(🔥 lit)` with short verbs like `lit-looping` and `verifying`, and `/agents` shows the helpers Hermes sent out with `delegate_task`.
- **Other skins.** Pick Ignition on the HUD accent card, or with `install --hud ignition`; `lithermes hud` lists the others, and `/skin lithermes-tokyonight-day` reads well on a light terminal.
- **Bell.** If you step away during long work, add `--bell` to the install and Hermes rings the terminal bell when a turn ends; it stays off otherwise, and a `display.bell_on_complete` value you chose is kept.
- **The LIT mark.** `lithermes install`, `doctor` and `--help` open with a large synthwave LIT mark sized to your terminal, with the version under it. A pipe, a CI log, an agent's tool call or a terminal without UTF-8 gets one plain line, `LIT · hermes agent`, and the version. In the classic CLI on a terminal that announces truecolor or 256 colours, on a dark or unknown background (not Apple Terminal's default light profile, unless you opt in), the HUD card is one framed card (Hermes 0.23, which runs commands in its gateway, keeps plain bar rows) that starts with a small `🔥 LIT` pill, with a still sunset beside its words when there is room.
- **The goal card in `hermes --tui`.** While your session has a lit goal, a framed card sits under the prompt: the stage, the goal, how much is proven and what comes next, and, when Hermes reports them, the running tool, the helpers working in parallel, the skills in use and how full the context is. A sun sets over a small sea in the empty part of the card. It moves only while a turn runs, stands still when it is your turn, and takes no rows at all when there is no goal. `lithermes hud card still` stops the motion, `lithermes hud card off` removes the card, and `lithermes hud caps round` or `square` sets the pill shape yourself.
- **Gateways.** Gateway messages never show the CLI skin. [The skin, the marks and the film](./docs/tour.md).

## Automatic handoff

A long session fills the model's context window, and when Hermes compacts it, older detail is lost. Automatic handoff has the model write the handoff before that point; you then run `/compact`, and the rest of the session starts from a written record. It is off by default, and you pick the percent yourself, since LitHermes has no built-in value.

| Type in a Hermes session | What happens |
| --- | --- |
| `/lit-handoff auto on 60` | Switches it on, with any whole number from 1 to 99 in place of 60; the reply says what will happen and compares your percent with the point where Hermes would compact on its own |
| `/lit-handoff auto status` | Shows the latest reading for the session |
| `/lit-handoff auto off` | Switches it off and remembers your percent for next time |

The choice is saved in your Hermes home at `~/.hermes/lithermes/auto-handoff.json`, so it follows you from project to project.

Separately, a shorter save already runs with nothing to set: when a turn ends with the context at 40% or more, LitHermes writes `.hermes/lithermes/handoff/auto-<session>.md` itself (the open plan and its current row, the goal card, the last request and reply), and after Hermes compacts, the next turn carries a digest of it once. `/lit-handoff auto save off` (or `LITHERMES_HANDOFF_SAVE=0`) turns that save off.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/handoff/auto-handoff-switch-dark.webp" /><img src="./docs/assets/handoff/auto-handoff-switch-light.webp" width="960" alt="Terminal card titled demo — hermes. &quot;/lit-handoff auto on 60&quot; answers &quot;Automatic handoff is ON at 60%. Once a model call passes 60% of the context window, your next message carries a request to write a handoff, and you then run /compact. It starts with your next message.&quot; and &quot;Hermes' own compaction point is about 64% of the window, above yours.&quot;. &quot;/lit-handoff auto status&quot; answers &quot;Automatic handoff: ON at 60% (percent from your saved setting)&quot;, &quot;Last reading in this session: 41% (164,000 of 400,000 tokens)&quot; and &quot;Hermes' own compaction point is about 64% of the window, above yours.&quot;. Then &quot;/lit-handoff auto off&quot; answers &quot;Automatic handoff is off. Your last percent, 60%, is remembered for the next time you turn it on.&quot;." /></picture></p>

Once a model call passes your percent, your next message carries a short request to write a handoff; the model saves `HANDOFF.md`, tells you `Handoff saved. Run /compact now.` and carries on. A Hermes plugin cannot start a compaction, so `/compact` stays with you. Afterwards, your next message brings a short digest of that handoff back to the model, and the work picks up where it stopped.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/handoff/auto-handoff-turn-dark.webp" /><img src="./docs/assets/handoff/auto-handoff-turn-light.webp" width="960" alt="A terminal with a Hermes session, after the last model call used 61% of the window, past the chosen 60%. The message &quot;add the CSV export to the reports page&quot; gets the reply &quot;Handoff saved. Run /compact now.&quot;, and the work goes on. Then the user types &quot;/compact&quot;, and after the compaction the next message, &quot;carry on with the CSV export&quot;, brings the handoff back." /></picture></p>

To have it on in every session, set `LITHERMES_AUTO_HANDOFF=1` and `LITHERMES_AUTO_HANDOFF_PERCENT=60` where Hermes runs, for example in your shell profile; they win over the slash command. Keep the percent below Hermes' own compaction point, and doctor warns you when it is not:

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/handoff/auto-handoff-shell-dark.webp" /><img src="./docs/assets/handoff/auto-handoff-shell-light.webp" width="960" alt="Terminal card titled demo — zsh. &quot;export LITHERMES_AUTO_HANDOFF=1 LITHERMES_AUTO_HANDOFF_PERCENT=60&quot;, then &quot;hermes lithermes status | grep 'Automatic handoff'&quot; prints &quot;Automatic handoff: on at 60%&quot;, and &quot;hermes lithermes doctor | grep 'Automatic handoff'&quot; prints &quot;[OK] Automatic handoff: on at 60% (Hermes compacts at about 64% of the window)&quot;." /></picture></p>

[Automatic handoff](./docs/automatic-handoff.md) goes through each step and says who does it.

### While you are away

Two helpers tell you when a long run needs you.

- **A message when a step parks.** In the asking run, a `/start-work` run names each parked step in one line under the reply. When a bounded run parks a step, Hermes posts one line: the run, the step, and that `lit approve` allows it and `lit deny` refuses it. On a messaging gateway it lands in the chat; in the TUI or Desktop it is a notification. Approving stays with you. Both are on by default and read one switch: `/lit-loop ping off` (or `LITHERMES_PARK_PING=0`) turns both off, `/lit-loop ping on` turns them back on.
- **A follow-up report.** `hermes lithermes followup --every "every 2h"` prints a job for Hermes' cron scheduler and creates nothing itself; add it with the `hermes cron create` line it shows. Each time the job fires, LitHermes reads the plan rows, bounded runs and parked steps, and sends one report only when something changed. That cron session can only read.

## What you get

LitHermes installs 42 skills (32 core skills and the ten extension stubs), their slash commands and the `goal_*` work tools. Most days you will use a handful, each started with a word or two; [Everyday routes](./docs/skills.md#everyday-routes) walks through each one. A request without `lit` gets a light touch: when it asks for a plot of your data or for a diagram, and the matching extension is installed in your profile, LitHermes adds a short note offering `lit-scientific-visualization` or `lit-diagram-drawer`, or neither, and the model decides. Nothing loads by itself. An extension you have not installed is not offered; it names its install line only when you type `lit` or its slash command.

| Start with | What you get |
| --- | --- |
| `lit fix the failing login test` | Each criterion taken from a failing test to a passing one and a check of the running result, then a list of what was verified |
| `lit plan add CSV export to the reports page` | A plan file and no code change, ending in one test command that decides when it is done; answer `yes` to start the work, or `yes goal` to start it and get the `/goal` lines to paste. Typing `/start-work <the plan file it wrote>` starts the same run. It saves a restore point, goes row by row without asking and closes itself when the check passes. A step it must never take for you, such as a push, is skipped and listed in one report ([how the run works](#a-plan-runs-without-asking-questions), [autopilot](./docs/guide.md#start-work-autopilot); BLOCKED: Hermes has no turn-end hook that can continue a turn without a code edit, so an open run goes on with your next message) |
| `lit review the changes on this branch` | A plan review, or five reviewers who read the finished change separately and lead with what they found; `/review-plan plans/<file>.md` asks for the read-only plan review, which ends in `PASS`, `ITERATE` or `NEEDS-CONTEXT` |
| `lit research how do popular CLIs migrate old config files?` | An answer whose every claim carries its source; it stops at logins and paywalls |
| `humanizer 이 문단을 자연스러운 한국어로 다듬어줘: …` | Stiff Korean or English prose rewritten with facts, hedges and register kept, and your files left alone |
| `lit brainstorm <ask>` | Many options, then a short list with trade-offs; your pick goes to an interview or to `lit plan` |
| `ultra-brainstorm <ask>` | One question about how many idea children to launch, with the cost, then hundreds of cheap `delegate_task` children and a judged top list |
| `lit team split the migration across workers` | This session leads: it hands out slices, watches them, merges, re-checks and reports once; members never commit |
| `lit hijack https://example.com/post into my lit-humanizer skill` | A technique you read about, licence-checked, rebuilt in your skill and proven on the same prompt |
| `lit adhd` | A read-only six-line card of recent sessions: the one thing to do now and what to type; `lit adhd recap` draws the journey map of your plans, what runs and what waits on you |

Every route also works through a Hermes gateway such as Telegram or Discord, so you can start a plan at your desk and check on it from a phone. A gateway loads a new or updated plugin only when it restarts, and `lithermes doctor` tells you when the running one is older than your last install.

[All routes](./docs/guide.md#core-commands) and [all 42 skills, with a picture of each](./docs/skills.md).

### Skills and helpers, on their own

Start a prompt with `lit` and LitHermes reads your wording, picks the skills that fit and decides whether helpers would pay off. Seven skills ship their key steps: `debugging`, `refactor`, `review-work`, `litresearch`, `structural-search`, `lit-humanizer` and `lit-crucible`. Their steps go straight into the turn, so Hermes does not have to find the skill file first. Hermes names its choice in one line, such as `Skills: debugging use | refactor skip: nothing to restructure`, and repeats that line in its final reply. Any other skill is loaded with `skill_view`. To pick the skills yourself, type them after `lit`: `lit +viz +review build the results page` (up to eight beside the lead).

Helpers follow the shape of the task, on a ladder of five rungs. `single` is the default, so coupled edits and small tasks stay with Hermes. `explore` hands a read across many files to one read-only helper that returns a short list of files and lines. `parallel` gives each independent unit, such as a named package, service or module, its own helper in its own git worktree, and Hermes merges the results and runs every test. `fan-out` covers dozens of similar items and asks you in one line before anything starts. `review` adds one fresh reviewer before a risky change counts as done, with a limit of about five minutes and the likeliest failures first. The `Route:` line that a `lit` work prompt gets tells Hermes which rung applies.

**Nothing happens without `lit`.** A prompt without the word starts no workflow, loads no skill steps and calls no helpers. Only three things reach it. A run that is already open keeps its guard on, an open goal keeps its gate, and a plain request to plot data or draw a diagram can carry one short note that offers an installed skill and "none". A host older than Hermes 0.21 also adds one line that lists the skills you can load.

### Commands and settings

One command shows and changes every setting. `hermes lithermes config` lists each key with its value and choices and writes nothing, and `config <key> <value>` changes one. The installer's `lithermes config` reads and writes the same files. A wrong key or value changes nothing and exits 64. The keys are `autonomy`, `receiptGate`, `verifyNudge`, `mark`, `look`, `glyphs`, `notice`, `autoHandoff`, `club`, `agentFile`, `autoUpdate`, `permissionMode`, `bell` and `attribution` (Hermes has no such setting, so it only says so), and [the guide](./docs/guide.md#core-commands) says what each one does. A value you set survives an uninstall.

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
| `lithermes update` | Asks npm now and installs the newest version with your saved choices; `--dry-run` only prints the line |
| `lithermes install --permission-mode safe\|balanced\|yolo` | Stores your pick and prints the Hermes line for it, such as `hermes --yolo`; Hermes takes the mode per run |
| `lithermes path`, `lithermes run -- <args>` | Prints the installed plugin folder; starts `hermes` with your arguments |
| `lithermes extensions prune-versions` | Explains that Hermes keeps one installed copy of each extension and points at `prune-backups` |

## How it works

LitHermes is a Python plugin. When Hermes loads it, `register(ctx)` adds hooks, commands, skills and work tools; the hooks step in just before and after each model or tool call. The `goal_*` tools write your goals, and the evidence gathered for them, to local records in your project.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/diagrams/lit-route.en.dark.png" /><img src="./docs/assets/readme/diagrams/lit-route.en.light.png" width="960" alt="A lit prompt or a /lit command reaches the route step (pre_llm_call and the registered commands), which picks litwork, lit-plan, lit-loop, start-work, review-work or litresearch. The skill writes the goal record through goal_set, goal_add_criterion and goal_evidence; post_tool_call signs a run note in runs.jsonl for every terminal command; review-work sends five delegate_task reviewers. pre_verify and transform_llm_output check the gate and save gate.json: open, and done stands; closed, and the reply ends with LIT: not done and the reason. When Hermes closes the session, on_session_finalize writes the handoff card. The goal record is read back before every model call." /></picture></p>

The picture follows one request from the moment you type it, through the route step, the `goal_*` tools and the gate, to the records in your project. [How it works, step by step](./docs/how-it-works.md) walks through each box and hook.

### The same route, drawn as a plant

The same route works as a small process plant, and the plant shows something the boxes above hide: work goes round. A failing reply goes back to the work unit as `LIT: not done` until the gate opens, and the stream table in the drawing says what each numbered line carries.

<p align="center"><picture><source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="./docs/assets/readme/schematic/lit-plant.en.dark.png" /><source media="(prefers-reduced-motion: reduce)" srcset="./docs/assets/readme/schematic/lit-plant.en.light.png" /><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/schematic/lit-plant-loop.en.dark.webp" /><img src="./docs/assets/readme/schematic/lit-plant-loop.en.light.webp" width="960" alt="Process flow diagram of the lit workflow in Hermes Agent, with flow moving along each line. A lit request enters on the left; the pre_llm_call router sends a plain lit to the work unit and lit plan to the plan unit first. Work passes the review column with five trays and the gate analyser (pre_verify) on a three-way valve: a passing reply leaves as done, a failing one returns to work as LIT: not done. Run notes from post_tool_call and lane receipts drain into the records tank .hermes/lithermes/, which feeds the goal snapshot back to the router and sends the handoff card to the next session. A stream table lists what each of the seven streams carries." /></picture></p>

The plugin decides where a request goes while Hermes Agent still runs the model. Text you paste in, from code to copied commands, is read as data and never followed as an instruction; [the walkthrough](./docs/how-it-works.md#the-plant) follows each stream.

## Requirements, updates and removal

LitHermes needs Hermes Agent 0.21.3 or later, Node.js 18 or later, and write access to your Hermes home. The skills that make films, decks and Word files moved to `wjgoarxiv-skills` with the tools they need, so LitHermes itself needs nothing more. Three places on your machine hold LitHermes, and they fill up at different times:

| Place | What it holds | When |
| --- | --- | --- |
| Hermes home | The plugin folder, the switch in `config.yaml` (after a backup), the skins, the install record, update cache and backups | The installer writes only here |
| Project `.hermes/lithermes/` | Goals, plans, evidence, signed run notes and handoff cards | Once you work in the project |
| Profile `skills/` | Extensions you copied, beside the plugin | Upgrades and uninstalls leave them alone |

**The app.** Hermes Desktop has no separate edition of LitHermes. The same plugin runs there and adds the goal pane that the bullet near the top describes. The pane shows criteria, helper lanes and gates, and its look follows the `look` setting. It has no editor for the card options, so change them from a terminal with `hermes lithermes config`; the next session follows. The pane has not been tried in the live app, so treat it as untested. A restore after a plan run is also a terminal command.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/diagrams/install-map.en.dark.png" /><img src="./docs/assets/readme/diagrams/install-map.en.light.png" width="960" alt="lithermes install --yes --no-style copies plugins/lithermes/ into the Hermes home (~/.hermes or $HERMES_HOME), switches the plugin on in config.yaml, adds skins/lithermes-*.yaml and records itself under lithermes/. Extensions copied into skills/&lt;id&gt; are left alone. At work the plugin writes .hermes/lithermes/ in the project; lit-plan writes plans/ and /lit-handoff writes HANDOFF.md. The automatic update asks npm, backs up into auto-update/&lt;id&gt;/backup/, runs install --yes --no-hud, then doctor --offline: on a pass you restart Hermes, on a failure the backup goes back." /></picture></p>

It keeps itself up to date, following the bottom row of the picture. When you run `install`, `check` or `doctor` in a terminal, or send the first message of an interactive Hermes CLI session, it looks for a newer stable release, backs up your plugin and settings, installs it and runs `doctor --offline`; if anything fails, the backup goes back. Gateways and the full-screen TUI never update this way, and `LITHERMES_NO_AUTO_UPDATE=1` lets you install updates yourself; [Updates](./docs/install.md#updates) lists every step and switch.

**Its records stay on your machine.** LitHermes goes online for one thing of its own: it asks npm whether a newer version exists, which you can switch off with `LITHERMES_NO_UPDATE_CHECK=1` or skip for one run with `--offline`. Your prompts go to whichever model provider Hermes is set up with, as before. Four details are worth knowing:

- **Run notes** show that the plugin saw a command finish with that exit code; they do not show that the command tested anything useful.
- **The test watch** behind `/lit-accept-tests` keeps its counts in a project file that a model with a raw shell could empty.
- **Resume offers** read other sessions' goal files in the same project, but only goals this install sealed with its own key (kept in your Hermes home). `LITHERMES_GOAL_RESUME=0` turns that off.
- **Handoff cards** are written when Hermes closes the session, which can be well after your last message.

[Privacy and local records](./docs/privacy.md) lists every file it writes, and [what the plugin checks, reads and starts](./docs/privacy.md#what-the-plugin-checks-reads-and-starts) covers the rest: the run signature, the Desktop pane's read-only route, the processes it launches, the Hermes internals it reads and the one install-scan caution. To check an install without going online, or to remove it:

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor --offline
npx --yes --package @litfamily/lithermes@latest -- lithermes uninstall --yes
```

In an offline doctor run, `loaded plugin` reads PARTIAL, because offline it cannot ask Hermes which plugins it loaded; that is expected. If the installer made compatibility edits to your Hermes installation, add `--rollback-patches` when you uninstall so they are undone too. [When something goes wrong](./docs/install.md#when-something-goes-wrong) covers missing skills, name clashes, import errors and an install lock left behind by a crashed run.

## Learn more

- [Install, update and remove](./docs/install.md): every install option, how updates work, troubleshooting and limits
- [A tour of LitHermes](./docs/tour.md): screens from a first run, the short film, the Ignition skin and the LIT marks
- [Skills and commands](./docs/skills.md): all 42 skills with pictures, the command list, and what the document, film and prose skills make
- [Automatic handoff](./docs/automatic-handoff.md): handing work across a compaction, step by step
- <a href="./docs/guide.md"><img src="./docs/assets/readme/lucide-book-open.svg" width="16" alt="" /> Operating guide</a>: commands, natural routing, bounded work, models, skins and safety in full
- [Python plugin contract](./packages/lithermes-installer/assets/lithermes-plugin/README.md) · [npm package page](./packages/lithermes-installer/README.md) · [Changelog](./CHANGELOG.md) · [Privacy](./docs/privacy.md) · [Migration](./docs/migration.md)

## LitFamily

LitHermes belongs to [LitFamily](https://github.com/wjgoarxiv/litfamily), the same `lit` way of working ported to seven coding agents. The cover shows LitHermes's goal card in the sunset look under the LITFAMILY wordmark; each of the seven products runs on its own in its own host, so install only the one you use. The cover is brand motion, while the demo near the top of this page shows LitHermes's own card output inside a redrawn Hermes screen.

If LitHermes has saved you from explaining a project all over again to a fresh session, a star helps other Hermes users find it.

Bug reports and pull requests are welcome. Start with [Contributing](./CONTRIBUTING.md), and see [Security](./SECURITY.md), [Conduct](./CODE_OF_CONDUCT.md) and [Support](./SUPPORT.md). The LitHermes and LitFamily names and logos fall under the [trademark policy](./TRADEMARK.md) and sit outside the MIT License; a fork is welcome under a name of its own.

<a href="./LICENSE"><img src="./docs/assets/readme/lucide-shield-check.svg" width="16" alt="" /> MIT License</a>
