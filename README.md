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

You ask Hermes for a feature. It writes the code and says it is finished, and a day later you find the tests never ran. You open a new session and explain the whole project again.

With LitHermes you add `lit` to the same request. Hermes first writes down what "finished" means for this task, adds a test that fails, makes it pass, and ends by telling you what it checked and what it could not. If it says "done" while a check is still open, the reply ends with `⛔ LIT: not done` and the reason. When the session closes, the goal is saved, and the next session in that project picks it up.

<p align="center"><a href="#install">Install</a> &nbsp; <a href="#quick-start">Quick start</a> &nbsp; <a href="#what-you-see">Showcase</a> &nbsp; <a href="./docs/guide.md"><img src="./docs/assets/readme/lucide-book-open.svg" width="16" alt="" /> Guide</a> &nbsp; <a href="./docs/skills.md">Skills</a> &nbsp; <a href="./docs/guide.md#safety">Safety</a> &nbsp; <a href="./README_Ko-KR.md">한국어</a> &nbsp; <a href="https://www.npmjs.com/package/@litfamily/lithermes">npm</a></p>

<p align="center"><img src="./docs/assets/demo.webp" width="960" alt="A silent loop of a Hermes session with LitHermes, in eight captioned steps. The LIT skin draws the welcome banner, and the prompt &quot;lit fix the --shout flag so it prints capitals, with a test&quot; starts the work while the thinking line shows a flame face and fire words: igniting, sparking, stoking. goal_set writes criterion C1 down at 0/1, npm test fails with exit 1, and it passes after the patch. node greet.js --shout Ada prints HELLO, ADA!, goal_complete runs, and /litgoal prints the goal card: proof 1/1, runs R001 ✗ exit 1, R002 ✓ and R003 ✓, gate OPEN ✓ and DONE ✓." /><br /><sub>One request from start to finish: the criterion written down first, a red and a green run, the open gate, and the goal card that <code>/litgoal</code> prints. The card is LitHermes' own output, drawn by its own card code; the Hermes screen around it is redrawn.</sub></p> <!-- demo-gif -->

## Install

You need Hermes Agent 0.21.3 or later, Node.js 18 or later, and write access to your Hermes home (normally `~/.hermes`). This page describes `@litfamily/lithermes@1.1.18`. Run this once, in any terminal:

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes --no-style
```

This line asks nothing. It copies the plugin into your Hermes home, switches it on in `config.yaml` after a backup, and keeps the models, skin and reply style you already chose. When it finishes, restart the Hermes CLI and any running gateway, because Hermes loads a new plugin only when it starts.

To choose for yourself, leave out `--yes --no-style`. The installer then asks one card at a time about the models, the skin, the reply style, the finish bell, the permission mode, the context percent for automatic handoff and the extension pack. Enter takes the marked answer, and nothing is written before you confirm the models.

Want to look first? Put `--dry-run` in place of `--yes --no-style` to see every change and make none. A coding agent can do the install for you with [this prompt](./docs/install.md#hand-the-install-to-a-coding-agent), which waits for your yes. [The install page](./docs/install.md) has every option, a trial profile that leaves your everyday setup alone, and [what goes where](./docs/reference.md#what-lithermes-puts-where).

## Quick start

Start Hermes in a project and write your request the way you always do. Put `lit` at the start or at the end:

```text
lit fix the date parsing bug in src/dates.py, with a test
```

The reply opens with `🔥 LIT IGNITED · litwork 🔥`. When your project has a test command, Hermes first offers to make "the tests pass and this is done" the goal, and you answer `yes` or `no`. Then it writes a test that fails, fixes the bug, runs the test again, and tells you what it checked and what it could not.

To stop a turn, interrupt Hermes the way you always do. A plan run also listens to `lit pause`, `lit resume` and `lit cancel`. When you stop for the day, type `/lit-handoff`, and the result and the next step go into `HANDOFF.md`. Next time, open Hermes in the same project: a bare `lit` picks up the unfinished goal. Whenever you lose the thread, type `lit now`: it tells you where things stand and what you have to do.

A request without `lit` starts none of this.

## What you can type

Most days `lit <task>` is all you need. For a bigger job, go one step at a time; each step hands its result to the next.

| When you want to… | Type | What you get |
| --- | --- | --- |
| Get a task done and checked | `lit <task>` | A failing test, the fix, the check, and a short report |
| Think before building | `lit plan <task>` | A written plan. No code changes until you answer `yes` |
| Check a plan before or during its run | `lit crucible` | How the plan would most likely fail, or mid-run: continue, fix or stop |
| Let a plan run on its own | `yes` to that plan, or `/start-work <plan file>` | The whole plan worked through, then one report |
| Clear up a vague idea | `/deep-interview <idea>` | Questions until the goal is clear |
| Have work reviewed | `/review-work` | Five reviewers read the change separately, problems first |
| Research a question | `lit research <question>` | An answer with its sources |
| Stop for now | `/lit-handoff` | The result and the next step, saved to a file |
| See where things stand | `lit now` | What is done, what is running, and what you do now. In a new session, a card of your recent sessions |

On a Telegram gateway, the plan and loop commands are `/lit_plan` and `/lit_loop`. [All 42 skills, with pictures](./docs/skills.md) · [every command and setting](./docs/reference.md#commands-and-settings)

## What you see

Every picture here is drawn by LitHermes's own code, from made-up projects.

**While it works,** a card sits under the prompt in `hermes --tui`. It shows the goal, how much of it is proven, what comes next, and the helpers working beside it. The classic CLI prints the same goal as a card in the reply, and in Hermes Desktop 0.23 or later you can switch on [a pane for it](./docs/reference.md#in-hermes-desktop), which has not yet been tried in the live app.

<p align="center"><img src="./docs/assets/showcase/tui-working.webp" width="860" alt="The goal card in hermes --tui: the GATE stage, proof two of three, the goal about commas in quoted CSV fields, the passing run R001, three helper lanes, the loaded skills, context at 31 percent and a closed gate." /></p>

**When a file changes after the test ran,** the card says so. The old result stops counting, and the goal stays closed until the test runs again.

<p align="center"><img src="./docs/assets/showcase/card-stale.webp" width="860" alt="The goal card after src/parse.mjs changed: run R001 carries a stale warning, the next step names the file and the gate is closed." /></p>

**When a plan finishes,** you get one report: what is done, what is blocked and why, what was skipped, and the line that puts your files back.

<p align="center"><img src="./docs/assets/showcase/ap-end-report.webp" width="860" alt="The end report of a plan run: rows done, a blocked row, the refused commands listed as skipped steps to run by hand, and the restore command." /></p>

**When you want the whole map,** `lit adhd recap` draws the road so far: the plans you finished, what is running, what waits for you, how far the goal still is, and one next step.

<p align="center"><img src="./docs/assets/showcase/recap-en.webp" width="860" alt="The lit adhd recap map for a made-up project: three finished plans by date, one open plan at four of seven rows, one question waiting, two of three goals passed, and the next step to type." /></p>

[More screens](./docs/reference.md#more-screens) · [a tour from the first run, with a short film](./docs/tour.md)

## Let it run while you are away

Write a plan with `lit plan <task>` and answer `yes`. LitHermes first saves a copy of your project files, then Hermes works through the plan row by row without asking you anything. It will not push, tag, publish, bump a version, read secrets, use `sudo` or write outside the project. Those steps are skipped and listed in the report as commands you can run yourself. If you don't like the result, `hermes lithermes restore <run id>` from the report brings the saved files back.

Hermes sets two limits here. It gives a plugin no sure way to keep a run going once a turn has ended, so if the run stops in the middle, your next message carries it on. A plugin also cannot compact the conversation. For long sessions, `/lit-handoff auto on 60` has Hermes write a handoff once the context is 60% full, and then you run `/compact`. It is off by default, and you can pick any number from 1 to 99.

[How a run works, and the run that asks first](./docs/reference.md#a-plan-runs-without-asking-questions) · [Automatic handoff](./docs/automatic-handoff.md) · [Messages while you are away](./docs/reference.md#while-you-are-away)

## Extensions

LitHermes's core is complete and works on its own. Seventeen skills that make files are LitFamily extensions, kept on the extension shelf [`wjgoarxiv-skills`](https://github.com/wjgoarxiv/wjgoarxiv-skills). Install the ones you use alongside LitHermes to get the full LitFamily experience. You don't have to set anything up: ask `lit` for a deck, Hermes asks once whether to install the skill, and after your yes it installs it and makes the deck.

| For | Extensions |
| --- | --- |
| Decks and documents | `lit-pptx`, `lit-docx` |
| Excel workbooks | `lit-xlsx` |
| Figures | `lit-diagram-drawer`, `lit-schematic`, `lit-scientific-visualization` |
| Web pages, and checking them | `frontend-ui-ux`, `visual-qa` |
| Short films and README covers | `lit-typographic-motion`, `readme-studio` |
| 3D scenes | `3d-director`, `3d-build`, `3d-lookdev`, `3d-assets`, `3d-web`, `3d-review`, `3d-plant` |

The 3D scenes have no request that makes Hermes ask: say yes to the pack question at the end of `install` (the default is No), or run `npx --package @litfamily/lithermes@latest -- lithermes extensions install --family 3dscenes`. Rendering needs Blender, which the pack does not install.

The two pictures below are pack examples; LitHermes itself does not draw them.

**A drawing from `lit-schematic`,** with the equipment in its real shape: a tank, a pump, a heater and a stirred reactor on one P&ID.

<p align="center"><img src="./docs/assets/showcase/pid-reactor-feed.webp" width="860" alt="Pack example: a P&amp;ID of a reactor feed train in black line work. Feed tank TK-101, pump P-101, heater E-101 and stirred reactor R-101 are drawn in front view, with control valves TV-201 and LV-101, relief valve PSV-101, instrument bubbles, a legend and a title block." /></p>

**A 3D picture from `3d-plant`,** which built this gas hydrate lab rig from a P&ID of its own.

<p align="center"><img src="./docs/assets/showcase/3d-lab-rig.webp" width="860" alt="Pack example: a photoreal render of a gas hydrate lab rig. A red gas cylinder stands beside a bench with a syringe pump, a gas chromatograph and a steel view cell in a glass water bath, and two black hoses join the bath to a chiller on the floor." /></p>

[Installing by hand, updating and removing them](./docs/skills.md#moved-to-wjgoarxiv-skills)

## Check, update, remove

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor --offline   # is everything in place?
npx --yes --package @litfamily/lithermes@latest -- lithermes update             # get the newest release now
npx --yes --package @litfamily/lithermes@latest -- lithermes uninstall --yes    # take LitHermes out
```

In an offline check, `loaded plugin` reads PARTIAL; that is expected. You rarely need `update`, because LitHermes looks for a new release when you use it in a terminal, backs up first and goes back if the check fails. [When something goes wrong](./docs/install.md#when-something-goes-wrong)

## Learn more

| Page | What it covers |
| --- | --- |
| [Guide](./docs/guide.md) | Every command, natural routing, models, skins and safety |
| [Reference](./docs/reference.md) | Long runs, all settings, more screens, the desktop pane, what is stored where |
| [Skills and commands](./docs/skills.md) | One row and one picture per skill |
| [Install, update, remove](./docs/install.md) | Every install option, how updates work, fixing problems |
| [Tour](./docs/tour.md) | Screens from a first run and a short film |
| [Automatic handoff](./docs/automatic-handoff.md), [how it works](./docs/how-it-works.md) | Handing work across a compaction, and the route of one request |
| [Privacy](./docs/privacy.md), [moving from an older install](./docs/migration.md) | What is written on your machine, and what changed names |
| [npm page](./packages/lithermes-installer/README.md), [plugin contract](./packages/lithermes-installer/assets/lithermes-plugin/README.md), [changelog](./CHANGELOG.md) | The package, the Python plugin, and what changed per version |

## LitFamily

LitHermes is one of seven. Each [LitFamily](https://github.com/wjgoarxiv/litfamily) product is made for one coding agent and works on its own, so install only the one you use. The LitFamily page shows them side by side.

If LitHermes saves you from explaining the same project twice, a star on GitHub helps other Hermes users find it.

To contribute, start with the [contributing guide](./CONTRIBUTING.md). Questions go to [support](./SUPPORT.md), security reports follow [security](./SECURITY.md), and the [code of conduct](./CODE_OF_CONDUCT.md) applies to everyone. The LitHermes and LitFamily names and logos are covered by the [trademark policy](./TRADEMARK.md), outside the MIT License; a fork is welcome under a name of its own.

<a href="./LICENSE"><img src="./docs/assets/readme/lucide-shield-check.svg" width="16" alt="" /> MIT License</a>
