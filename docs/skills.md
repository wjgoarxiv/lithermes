# Skills and commands

[← Back to the README](../README.md) · [한국어](./skills.ko.md)

Every skill LitHermes installs, the commands that start them, and what the document, diagram, film, interface and prose skills produce.

## All skills

These are all the skills you can call in LitHermes, with the words that start each one. Any of them also loads by name as `lithermes:<name>`.

<table>
<tr><th>What it looks like</th><th>Skill</th><th>What you get</th></tr>
<tr>
<td><img src="./assets/skills/litwork.webp" width="240" alt="Add lit to a request. It keeps a notepad and takes each criterion through a strict loop: a failing test, a passing one, a check on the real thing, then cleanup." /></td>
<td><code>litwork</code><br /><sub><code>lit &lt;task&gt;</code> · <code>litwork &lt;task&gt;</code></sub></td>
<td>Add <code>lit</code> to a request. It keeps a notepad and takes each criterion through a strict loop: a failing test, a passing one, a check on the real thing, then cleanup.</td>
</tr>
<tr>
<td><img src="./assets/skills/lit-plan.webp" width="240" alt="A plan file with numbered task rows that start-work can execute. Nothing is edited yet." /></td>
<td><code>lit-plan</code><br /><sub><code>lit plan &lt;what&gt;</code> · <code>/lit-plan</code></sub></td>
<td>A plan file with numbered task rows that <code>start-work</code> can execute, ending in a <code>## Done when</code> block with one test command. While the plan has an open row, lit-plan asks once whether to make it your goal; an exact <code>yes</code> gives you the <code>/goal</code> lines to paste. Nothing is edited yet.</td>
</tr>
<tr>
<td><img src="./assets/skills/start-work.webp" width="240" alt="Runs a plan row by row. A box is checked only after all five gates pass." /></td>
<td><code>start-work</code><br /><sub><code>/start-work &lt;approved-plan&gt;</code></sub></td>
<td>Runs a plan row by row. A box is checked only after all five gates pass.</td>
</tr>
<tr>
<td><img src="./assets/skills/review-work.webp" width="240" alt="Five reviewers read the same change on their own, and each leads with what it found." /></td>
<td><code>review-work</code><br /><sub><code>lit review [plan|work] &lt;scope&gt;</code> · <code>/review-work</code></sub></td>
<td>A plan review checks a plan before <code>start-work</code>. A work review has five reviewers read the finished change on their own, and each leads with what it found. It picks the mode from what exists and says which on its first line.</td>
</tr>
<tr>
<td><img src="./assets/skills/litgoal.webp" width="240" alt="One objective with checkable criteria, kept on disk so the next session can pick it up." /></td>
<td><code>litgoal</code><br /><sub><code>lit goal &lt;outcome&gt;</code> · <code>/litgoal</code></sub></td>
<td>Sets and keeps the finish line: one objective with checkable criteria, kept on disk so the next session can pick it up. <code>lit-loop</code> and <code>start-work</code> run toward it.</td>
</tr>
<tr>
<td><img src="./assets/skills/lit-handoff.webp" width="240" alt="Type handoff to get a continuation file the next session can read and resume from." /></td>
<td><code>lit-handoff</code><br /><sub><code>handoff</code> · <code>/lit-handoff</code></sub></td>
<td>Type <code>handoff</code> to get a continuation file the next session can read and resume from.</td>
</tr>
<tr>
<td></td>
<td><code>lit-brainstorm</code><br /><sub><code>lit brainstorm &lt;ask&gt;</code> · <code>lit ideation &lt;ask&gt;</code> · <code>lit idea &lt;ask&gt;</code></sub></td>
<td>For an open ask like a name or a direction. Many different options first, then a short list with trade-offs. You pick, and it hands the pick to <code>deep-interview</code> or <code>lit-plan</code>. It never builds.</td>
</tr>
<tr>
<td></td>
<td><code>ultra-brainstorm</code><br /><sub><code>ultra-brainstorm &lt;ask&gt;</code> · <code>lit ultra-brainstorm &lt;ask&gt;</code> · <code>/ultra-brainstorm</code></sub></td>
<td>For the rare ask where missing a direction is expensive. It asks one question first, how many idea children to launch (100 recommended, 300, or a number), with a cost line. The children run through <code>delegate_task</code> on the cheap model you set as <code>delegation.model</code>, with no tools and five ideas each. Reducers cluster every thirty, this session judges, and the sorted list lands in <code>.hermes/lithermes/brainstorm/</code>. It never builds.</td>
</tr>
<tr>
<td></td>
<td><code>lit-team</code><br /><sub><code>lit team &lt;task&gt;</code> · <code>/lit-team</code></sub></td>
<td>Team mode led by this session. It writes who owns what to <code>.hermes/lithermes/team/&lt;slug&gt;/team.md</code>, hands each slice to a <code>delegate_task</code> child with a full brief, steers or stops members while they run, merges, reruns every check on the merged tree and reports once. Members never commit.</td>
</tr>
<tr>
<td><img src="./assets/skills/deep-interview.webp" width="240" alt="One question at a time until the idea is clear enough to build. A meter shows how much is still vague." /></td>
<td><code>deep-interview</code><br /><sub><code>deep-interview &lt;idea&gt;</code> · <code>/deep-interview</code></sub></td>
<td>One question at a time until the idea is clear enough to build. A meter shows how much is still vague.</td>
</tr>
<tr>
<td><img src="./assets/skills/litresearch.webp" width="240" alt="Splits a research question, sends parallel searchers and follows every lead before answering with sources." /></td>
<td><code>litresearch</code><br /><sub><code>lit research &lt;question&gt;</code></sub></td>
<td>Splits a research question, sends parallel searchers and follows every lead before answering with sources.</td>
</tr>
<tr>
<td><img src="./assets/skills/lit-crucible.webp" width="240" alt="Pressure-tests a brief before planning. Only the risks that survive critique reach the plan." /></td>
<td><code>lit-crucible</code><br /><sub><code>lit-crucible &lt;brief&gt;</code> · <code>lit crucible</code></sub></td>
<td>Pressure-tests a brief before planning. Only the risks that survive critique reach the plan. On a saved plan it says how the plan would probably fail; on a run under way it answers continue, fix or stop.</td>
</tr>
<tr>
<td><img src="./assets/skills/lit-init.webp" width="240" alt="Maps a repository into a root AGENTS.md and short guides for the folders that need one." /></td>
<td><code>lit-init</code><br /><sub><code>lit-init</code></sub></td>
<td>Maps a repository into a root AGENTS.md and short guides for the folders that need one.</td>
</tr>
<tr>
<td><img src="./assets/skills/lit-comprehend.webp" width="240" alt="An explainer page for agent-written work: intuition first, then the walkthrough, then a short quiz." /></td>
<td><code>lit-comprehend</code><br /><sub><code>lit-comprehend</code> · <code>comprehend &lt;range&gt;</code></sub></td>
<td>An explainer page for agent-written work: intuition first, then the walkthrough, then a short quiz.</td>
</tr>
<tr>
<td><img src="./assets/skills/lit-humanizer.webp" width="240" alt="Rewrites stiff model prose in English or Korean. Facts and hedges stay, and no file is edited on its own." /></td>
<td><code>lit-humanizer</code><br /><sub><code>humanizer &lt;text&gt;</code> · <code>/lit-humanizer</code></sub></td>
<td>Rewrites stiff model prose in English or Korean. Facts and hedges stay, and no file is edited on its own.</td>
</tr>
<tr>
<td></td>
<td><code>lit-hijack</code><br /><sub><code>lit hijack &lt;brief&gt;</code> · <code>/lit-hijack</code></sub></td>
<td>A clean-room port of published know-how: capture with provenance, licence gate, source-free spec, fenced build and parity proof.</td>
</tr>
<tr>
<td></td>
<td><code>lit-adhd</code><br /><sub><code>lit now</code> · <code>lit adhd</code> · <code>/lit-adhd</code></sub></td>
<td><code>lit now</code> tells you where this session stands and what you do now. <code>lit adhd</code>, and <code>lit now</code> in a new session, show where your recent sessions stand as a six-line card: what changed since you last looked, the one thing to do and the exact text to type, why, what else waits, and how much of the record it read. Pushes and parked steps stay questions for you. <code>lit adhd 자세히</code> or <code>--detail</code> shows the full board, <code>lit adhd recap</code> draws the journey map (<code>recap &lt;session&gt;</code> recaps one session). Read-only.</td>
</tr>
<tr>
<td><img src="./assets/skills/browser-drive.webp" width="240" alt="Drives a real page after verifying the browser driver. If there is none, it says so." /></td>
<td><code>browser-drive</code><br /><sub><code>browser-drive &lt;task&gt;</code></sub></td>
<td>Drives a real page after verifying the browser driver. If there is none, it says so.</td>
</tr>
<tr>
<td><img src="./assets/skills/structural-search.webp" width="240" alt="Finds code by the shape of its syntax instead of its exact text, and shows a rewrite before applying it." /></td>
<td><code>structural-search</code><br /><sub><code>lit structural &lt;pattern&gt;</code> · <code>structural-search &lt;pattern&gt;</code></sub></td>
<td>Finds code by the shape of its syntax instead of its exact text, and shows a rewrite before applying it.</td>
</tr>
<tr>
<td><img src="./assets/skills/wikify.webp" width="240" alt="Keeps reviewed project knowledge on disk and answers later questions from it, with sources." /></td>
<td><code>wikify</code><br /><sub><code>wikify &lt;mode&gt;</code> · <code>lit wikify &lt;mode&gt;</code></sub></td>
<td>Keeps reviewed project knowledge on disk and answers later questions from it, with sources.</td>
</tr>
<tr>
<td><img src="./assets/skills/debugging.webp" width="240" alt="Reproduces the bug, tests at least three explanations, and fixes only the confirmed cause." /></td>
<td><code>debugging</code><br /><sub><code>lit debug &lt;symptom&gt;</code> · <code>debugging &lt;symptom&gt;</code></sub></td>
<td>Reproduces the bug, tests at least three explanations, and fixes only the confirmed cause.</td>
</tr>
<tr>
<td><img src="./assets/skills/refactor.webp" width="240" alt="Restructures code while tests pin its behavior before and after every step." /></td>
<td><code>refactor</code><br /><sub><code>lit refactor &lt;target&gt;</code> · <code>refactor &lt;target&gt;</code></sub></td>
<td>Restructures code while tests pin its behavior before and after every step.</td>
</tr>
<tr>
<td><img src="./assets/skills/lit-burnoff.webp" width="240" alt="Cleans AI-written bloat out of a change set after tests lock what it does." /></td>
<td><code>lit-burnoff</code><br /><sub><code>lit slop &lt;scope&gt;</code></sub></td>
<td>Cleans AI-written bloat out of a change set after tests lock what it does.</td>
</tr>
<tr>
<td><img src="./assets/skills/lit-burnoff-file.webp" width="240" alt="The same cleanup for one file: fewer narrating comments, less defensive noise, flatter code." /></td>
<td><code>lit-burnoff-file</code><br /><sub><code>ask to clean one file</code></sub></td>
<td>The same cleanup for one file: fewer narrating comments, less defensive noise, flatter code.</td>
</tr>
<tr>
<td><img src="./assets/skills/lit-code.webp" width="240" alt="Strict implementation rules: tests first, typed boundaries, small files." /></td>
<td><code>lit-code</code><br /><sub><code>ask for strict implementation</code></sub></td>
<td>Strict implementation rules: tests first, typed boundaries, small files.</td>
</tr>
<tr>
<td><img src="./assets/skills/lit-commit.webp" width="240" alt="Splits your changes into atomic commits in the repo's own style and leaves unrelated work alone." /></td>
<td><code>lit-commit</code><br /><sub><code>lit git &lt;task&gt;</code></sub></td>
<td>Splits your changes into atomic commits in the repo's own style and leaves unrelated work alone.</td>
</tr>
<tr>
<td><img src="./assets/skills/lsp-setup.webp" width="240" alt="Sets up a language server for your language and proves diagnostics really work." /></td>
<td><code>lsp-setup</code><br /><sub><code>lsp-setup &lt;language&gt;</code></sub></td>
<td>Sets up a language server for your language and proves diagnostics really work.</td>
</tr>
<tr>
<td><img src="./assets/skills/lsp.webp" width="240" alt="Uses Hermes' language server for diagnostics, references and rename checks when you ask." /></td>
<td><code>lsp</code><br /><sub><code>lsp &lt;request&gt;</code></sub></td>
<td>Uses Hermes' language server for diagnostics, references and rename checks when you ask.</td>
</tr>
<tr>
<td><img src="./assets/skills/rules.webp" width="240" alt="Explains which rule files Hermes loads, and when." /></td>
<td><code>rules</code><br /><sub><code>rules &lt;question&gt;</code></sub></td>
<td>Explains which rule files Hermes loads, and when.</td>
</tr>
<tr>
<td><img src="./assets/skills/comment-checker.webp" width="240" alt="Reviews the comments an edit added: reasons stay, narration goes. It also runs after source edits." /></td>
<td><code>comment-checker</code><br /><sub><code>comment-checker</code></sub></td>
<td>Reviews the comments an edit added: reasons stay, narration goes. It also runs after source edits.</td>
</tr>
<tr>
<td><img src="./assets/skills/autoresearch.webp" width="240" alt="An approved, budgeted experiment loop. Each round changes one thing and keeps or reverts it." /></td>
<td><code>autoresearch</code><br /><sub><code>autoresearch &lt;mode&gt;</code></sub></td>
<td>An approved, budgeted experiment loop. Each round changes one thing and keeps or reverts it.</td>
</tr>
<tr>
<td><img src="./assets/skills/autoconference.webp" width="240" alt="A budgeted research conference: separate researchers, reviewers, and a synthesis that keeps disagreement." /></td>
<td><code>autoconference</code><br /><sub><code>autoconference &lt;mode&gt;</code></sub></td>
<td>A budgeted research conference: separate researchers, reviewers, and a synthesis that keeps disagreement.</td>
</tr>
</table>

## Everyday routes

The routes you will use most days, each started with a word or two. The [reference](./reference.md#what-you-get) sums them up in one table; this section gives each its full story.

### A task that ends checked

A plain `lit` keeps a notepad and takes each criterion through the same loop: a failing test, a passing one, a check against the running result, then cleanup. You get the change and a list of what was verified. Typing `lit` again in the same session carries on in the mode you are in, and `lit new …` starts fresh.

```text
lit fix the failing login test
```

### Plan first, then build

`lit plan` writes a plan file with numbered task rows and leaves your code alone. Read it, and when it looks right, run `/start-work` with the plan file; it runs the plan row by row and ticks a box only after all five gates pass. The run saves a restore point first and asks nothing on the way. Its closing report lists what it skipped on purpose, such as a push, and prints `hermes lithermes restore <run id>` to put the project back. Right after a plan is saved, a bare `go` or `yes` in the same session starts the same run, for up to two hours. `hermes lithermes config autonomy ask` makes the run park risky steps and ask once at the end instead.

```text
lit plan add CSV export to the reports page
/start-work <the plan file it wrote>
```

### A second look before you merge

`lit review` has two modes. A plan review checks a plan after `lit plan` and before `start-work`. A work review hands the finished change to five reviewers who read it separately, and each one leads with what it found; fixing comes after. It picks the mode from what exists in your project, says which one on its first line, and `lit review plan` or `lit review work` forces one. `lit plan review <file>`, `lit 계획 리뷰 <file>` and `/review-plan <file>` also open a plan review, which also checks who runs each row.

```text
lit review the changes on this branch
```

### Research with sources

`lit research` splits a question, sends searchers out in parallel and follows every lead before it answers. Each claim comes back with its source, anything it fetches is read as plain data, and it stops at logins and paywalls.

```text
lit research how do popular CLIs migrate old config files?
```

### Korean and English prose

`humanizer` rewrites stiff Korean or English prose, keeps the facts, hedges and register, and leaves your files alone until you decide.

```text
humanizer 이 문단을 자연스러운 한국어로 다듬어줘: …
```

### Ideas before a plan

For an open question such as a name or a direction, `lit brainstorm` lays out many different options first, then a short list with the trade-offs. You pick, and it hands the pick to an interview or to `lit plan`. It never builds anything itself.

### Bring in a technique you read about

You read an article or a repository that does something your own skill does not. `lit hijack` records where each source came from, checks its licence, writes a spec in its own words, builds it through Hermes helpers, and proves the change by running the old and the new skill on the same prompt.

```text
lit hijack https://example.com/post into my lit-humanizer skill
```

### Where was I?

Lost the thread in the middle of something? Type `lit now`, or just ask "What should I do now?": you get where this session stands, what is happening and the one thing you do now, which may be nothing. It only reads, so running work goes on and an open question stays open. In a new session it shows the card below.

After a day of several windows, `lit adhd` (or `lit rewind`) reads the recent Hermes sessions of this repository with their plans, handoffs and git history, and answers in six lines: what is going on, the one thing to do now with the exact text to type, why, and what waits behind it. The card is in Korean by default; `--en` gives English. `lit adhd recap` draws the journey map instead (`lit adhd recap en` or `ko` picks its language; a session id after `recap` opens that session): the plans you finished by date, what runs, what waits on you, how far the north star is and one next step. `lit adhd detail` opens a board: 🎯 the one thing to do now with the exact text to type, 📊 done / in progress / waiting on you / left counts with an overall bar, 🏁 each plan's progress, ✅ what finished lately, ⬜ what is still to do, and 🔔 reminders such as a session waiting on your answer, uncommitted changes, or a plan nobody touched for a week. None of them changes anything. If the next step is what you want, answer `go` within two hours; while other sessions are still at work, it tells you to wait for them. The board ends with a per-session brief. [Pictures of the card, the board and the map](./reference.md#come-back-after-a-break).

### From a phone, through a gateway

Every route above also works through a Hermes gateway such as Telegram or Discord, so you can start a plan at your desk and check on it from a phone. A gateway loads a new or updated plugin only when it restarts, and `lithermes doctor` tells you when the running one is older than your last install.

## Commands

| Type | What it does |
|---|---|
| `lit <request>` or `/lit` | Start a bounded task and leave checked results. |
| `handoff` or `/lit-handoff` | Carry the current work and next step into another session. |
| `lit-plan` or `/lit-plan` | Write a plan before anything is executed. |
| `/start-work <approved-plan>` | Execute an approved plan without asking questions, after saving a restore point. |
| `/review-work [plan\|work]` | Review a plan or finished work and record findings. |
| `/review-plan <plan file>` | Review a plan only: read-only, ends in `PASS`, `ITERATE` or `NEEDS-CONTEXT`. |
| `lit review [plan\|work] <target>` | Review a plan before `start-work`, or finished work after it. |
| `lit brainstorm <ask>`, `lit ideation <ask>`, `lit idea <ask>` | Open an idea session: many options, a short list, your pick. |
| `ultra-brainstorm <ask>` or `/ultra-brainstorm` | Ask once how many idea children to launch, then fan out hundreds of them and judge the result. |
| `lit +<skill> +<skill> <task>` | Name the skills for this task yourself (up to eight beside the lead), for example `lit +viz +review build the results page`. Without it, `lit` proposes a plan when a prompt fits more than one skill. |
| `lit team <task>` or `/lit-team` | This session leads a team: it splits the work, hands slices to `delegate_task` children (or herdr panes, worktrees or Kanban when they fit), merges, re-checks and reports once. Members never commit. |
| `litresearch` or `lit research <question>` | Run the research workflow, with source notes. |
| `/lit-loop` | Start, inspect, resume or close an explicit loop. |
| `/litgoal` | Set and keep the finish line: criteria, evidence, checkpoints and blockers. |
| `/lit-humanizer` | Revise Korean and English prose while preserving meaning. Legacy aliases include `/lit-korean`, `/text-naturalization`, `/text-neutralization` and `/korean-ai-slop-remover`. |
| `/lit-diagram-drawer <brief>` | A LitFamily extension on `wjgoarxiv-skills`: when it is missing, Hermes asks one y/N, installs it on a yes and carries on. |
| `/lit-schematic <brief>` | A LitFamily extension on `wjgoarxiv-skills`: when it is missing, Hermes asks one y/N, installs it on a yes and carries on. |
| `/lit-pptx <brief>` | A LitFamily extension on `wjgoarxiv-skills`: when it is missing, Hermes asks one y/N, installs it on a yes and carries on. |
| `/lit-docx <brief>` | A LitFamily extension on `wjgoarxiv-skills`: when it is missing, Hermes asks one y/N, installs it on a yes and carries on. |
| `/lit-xlsx <brief>` | A LitFamily extension on `wjgoarxiv-skills`: when it is missing, Hermes asks one y/N, installs it on a yes and carries on. |
| `/lit-hijack <brief>` | Port published know-how into your own skill, clean-room: capture, licence gate, spec, build, parity. |
| `/lit-now [language or form]` | Where this session stands and what you do now; in a new session, the `/lit-adhd` card. The same as `lit now`. Read-only. |
| `/lit-adhd [recap [session]] [--here] [--since 7d] [--max 12] [--detail] [--en]` | A six-line card of recent sessions with the one thing to do now; `--detail` shows the KPI board and the per-session brief; `recap` draws the journey map, `recap <session>` recaps one session (also `/lit-recap`). Read-only. |
| `/lit-typographic-motion <brief>` | A LitFamily extension on `wjgoarxiv-skills`: when it is missing, Hermes asks one y/N, installs it on a yes and carries on. |

On a Telegram gateway, use `/lit_loop` and `/lit_plan`. The [operating guide](./guide.md) has the full command examples and hook behavior. When the acknowledgement line shows after a command, the work has started. Check the result yourself, including any visual check, before you rely on it.

## Beyond code

### Moved to wjgoarxiv-skills

Drawings, plots, decks, documents, spreadsheets, interface design and review, films and README covers come from ten skills that left LitHermes for the `wjgoarxiv-skills` repository. Keeping them out makes the install small, and you copy in only the ones you use.

| Skill | Hermes edition in `wjgoarxiv-skills` |
| --- | --- |
| `lit-schematic` | `variants/lithermes/lit-schematic` |
| `lit-diagram-drawer` | `variants/lithermes/lit-diagram-drawer` |
| `lit-scientific-visualization` | `variants/lithermes/lit-scientific-visualization` |
| `lit-pptx` | `variants/lithermes/lit-pptx` |
| `lit-docx` | `variants/lithermes/lit-docx` |
| `lit-xlsx` | `variants/lithermes/lit-xlsx` |
| `frontend-ui-ux` | `variants/lithermes/frontend-ui-ux` |
| `visual-qa` | `variants/lithermes/visual-qa` |
| `lit-typographic-motion` | `variants/lithermes/lit-typographic-motion` |
| `readme-studio` | `variants/lithermes/readme-studio` |

Seven more skills on the same shelf make 3D scenes: `3d-director`, `3d-build`, `3d-lookdev`, `3d-assets`, `3d-web`, `3d-review` and `3d-plant`, each in `variants/lithermes/<id>`. They never lived in LitHermes, so there is no stub for them and Hermes does not offer them while you work. You add them at the end of `install` (the extension pack question, default No) or with `npx --package @litfamily/lithermes@latest -- lithermes extensions install --family 3dscenes`. Rendering needs Blender, which the pack does not install. `extensions install --all` installs all 17.

Inside the package are 32 core skills, from `litwork` and `lit-plan` to `review-work`, `lit-handoff` and `lit-humanizer`, and every `lit` route runs on them; each of the ten extensions left only a stub with its name. The picture shows both parts, the families on the shelf, and the four steps `lithermes extensions install` takes to bring one extension into your profile: check, move aside, copy, receipt.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/diagrams/core-extensions.en.dark.png" /><img src="./assets/readme/diagrams/core-extensions.en.light.png" width="960" alt="The LitHermes package holds 32 core skills in five groups (run the work, check it, think and research, carry it on, prose and code tools) and ten extension stubs. The stubs point to variants/lithermes/&lt;id&gt; on the wjgoarxiv-skills shelf, which holds seventeen skills in seven families: decks, documents, sheets, figures, design, video-covers and 3dscenes. The seven 3dscenes skills have no stub. lithermes extensions install &lt;id&gt; --yes brings one in with four steps: check for a same-name skill in the folders Hermes reads (and stop if one competes), move an old skills/&lt;id&gt; whole into extension-backups/, copy the Hermes edition into the empty folder, write the receipt .litfamily-extension.json. The other verbs are list, check, update, remove and prune-backups." /></picture></p>

Every route that opened one of them still works. `lit-pptx`, `/lit-pptx` and a bare `lit` with slide wording all reach a short stub of the same name. When the real skill is not installed, the stub asks one y/N question, installs it on an explicit yes and carries on with your request, and on a no builds nothing and does not ask again in that session; the install lines stay below as the manual route. When it is installed, the stub loads it with `skill_view` and hands over.

The installer manages them for you with `lithermes extensions`. A verb that writes shows its plan, and at a terminal then asks `Install now? [y/N]` (`Update now?`, `Remove now?`); with no terminal, in CI or with `--dry-run` it only prints the plan, and `--yes` skips the question, and it writes nowhere else than the profile's `skills/<id>/`, its `extension-backups/` and its own shallow clone of the shelf in `lithermes/extensions-src/` of your cache folder (`$XDG_CACHE_HOME` or `~/.cache`). `--from <path>` uses a clone you already have. When git is missing or the network is down, it stops before it changes anything and says to use `--from`.

```sh
npx --package @litfamily/lithermes@latest -- lithermes extensions install lit-pptx --yes
```

| Verb | What it does |
| --- | --- |
| `list [--json]` | Each of the seventeen: not installed, installed (its receipt says when and from where), user-managed (a folder without a receipt), and any other skill of that name Hermes reads, with its path |
| `check [--json]` | Reads only. Names second copies of a name (a backup or a category folder inside `skills/` makes Hermes refuse both), folders without a receipt, receipts whose source is gone, old full skill bodies left in the plugin folder, and the backups with their total size, each with the line that fixes it. Exits 1 when something needs a hand |
| `install <id>...`, `--family <name>`, `--all` | Looks through every folder Hermes reads and stops, naming the path, when another skill of that name is there; `--allow-shadow` goes ahead with a warning when that copy is outside `skills/`. Moves an old `skills/<id>/` whole into `extension-backups/<date-time>-XXXXXX/`, copies the Hermes edition into the empty folder and writes the receipt, which also holds a hash of the files |
| `update [<id>...]` | Refreshes the clone, then reinstalls each installed extension whose files differ from the source; the rest say `current`. A folder without a receipt, or one whose files changed since the install, is left alone |
| `remove <id>...` | Moves the folder into the backups and deletes nothing; a folder without this receipt is refused with its path |
| `prune-backups [--older-than <days>]` | Lists the backups with their sizes and deletes them only with `--yes`, only inside `extension-backups/` |

`lithermes doctor` prints the check's one-line summary, and after an upgrade the installer's note adds the check line when it finds something. The installer prints that note after an install or an upgrade, and the first Hermes reply after it shows it once more. Coming from an older release, the note also names the tool caches the old film, deck and Word skills left behind (`lithermes/motion/` and `lithermes/office/` in your cache folder) and the update backups that still hold those skills; delete them if you do not install those extensions. The same steps work by hand. The install lines put one skill into the active Hermes profile (`HERMES_HOME` picks the profile; the default is `~/.hermes`). Set `ID`, then paste them in bash or zsh: a read-only check for other copies Hermes would load, a move of any old `skills/<id>/` whole into `extension-backups/<date-time>/` of the profile (outside every folder Hermes reads skills from), a copy into the emptied folder and a receipt, `.litfamily-extension.json`:

```bash
git clone https://github.com/wjgoarxiv/wjgoarxiv-skills.git
H="${HERMES_HOME:-$HOME/.hermes}"; ID=lit-pptx; SRC="$PWD/wjgoarxiv-skills/variants/lithermes/$ID"
[ -e "$H/skills/${ID:?}" ] && echo "taken: $H/skills/$ID" || echo "free: $H/skills/$ID"; grep -rlE --include=SKILL.md "^name: *[\"']?${ID}[\"']? *\$" "$H/skills" .hermes/skills .agents/skills 2>/dev/null; grep -A3 -E '^ *(external_dirs|create_dir):' "$H/config.yaml" 2>/dev/null
if [ -e "$H/skills/${ID:?}" ]; then mkdir -p "$H/extension-backups" && B=$(mktemp -d "$H/extension-backups/$(date +%Y%m%d-%H%M%S)-XXXX") && mv "$H/skills/$ID" "$B/" && echo "moved aside: $B/$ID"; fi
if [ -e "$H/skills/${ID:?}" ]; then echo "stopped: $H/skills/$ID is still there"; else mkdir -p "$H/skills" && cp -R "$SRC" "$H/skills/$ID" && echo "copied: $H/skills/$ID"; fi
printf '{"id":"%s","source":"%s","variant":"lithermes","installed_at":"%s"}\n' "${ID:?}" "$(printf %s "$SRC" | sed 's/[\\"]/\\&/g')" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$H/skills/$ID/.litfamily-extension.json"
```

Start a new Hermes session after copying. To update, pull the clone and paste the last five lines again; to remove a copy, move it into the backups the same way, with no delete:

```bash
[ -e "$H/skills/${ID:?}" ] && mkdir -p "$H/extension-backups" && B=$(mktemp -d "$H/extension-backups/$(date +%Y%m%d-%H%M%S)-XXXX") && mv "$H/skills/$ID" "$B/" && echo "moved aside: $B/$ID"
```

A second, different copy of the same name elsewhere under `skills/` ties with the new one and Hermes loads neither, so move it out as well; a copy in a trusted project's `.hermes/skills` or `.agents/skills` wins inside that project; one in `external_dirs` loses to the profile copy. Each `variants/lithermes/<id>` folder is self-contained and written for Hermes, so one folder is all a skill needs. The copy sits in the profile's `skills/` folder, outside `plugins/lithermes/`, so a LitHermes upgrade or uninstall leaves it alone, and `lithermes doctor` lists it as a moved skill copy rather than a shadow. `hermes lithermes doctor` confirms the ten stubs. The interface probe that litwork runs on every web edit stays in LitHermes, under `skills/frontend-ui-ux/scripts/`.

### Rewriting prose

The `lit-humanizer` skill is available as `lithermes:lit-humanizer`. It helps you revise Korean and English drafts while keeping their facts and intended meaning.

The skill also comes with a detector that watches what Hermes writes for people to read. When Hermes saves text through `write_file` or `patch`, in any supported format including SVG, the detector reads the changed part first. A serious finding (block tier) can stop the write before the file is saved; a milder one (warning tier) comes back as advice to review.

Office files and PDFs are checked after they exist. A DOCX or PPTX is read once a file-write event or a script result reports where it was saved. A PDF is read the same way, but only if `pdftotext` is installed. By then the file is already saved, so these checks only advise: Hermes is asked to fix the source and rebuild. Either way, the detector reads wording only and has no way to tell who wrote the text.
