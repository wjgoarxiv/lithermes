<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="./docs/assets/cover-motion-still.webp" /><img src="./docs/assets/cover-motion.webp" width="100%" alt="LitFamily motion cover: a terminal in a sunset look. LitHermes's round-cornered goal card frames the screen with its stage map, proof gauge, goal, runs and gate, a pixel LITFAMILY wordmark and a striped half-sunk sun fill the middle, the row of eight product names lights LITHERMES, and a Hermes prompt types a request at the bottom." /></picture></p>

# LitHermes

**Keep the work lit.**

LitHermes is an add-on for [Hermes Agent](https://github.com/NousResearch/hermes-agent). Write `lit` before a request, and Hermes has to prove that the work is done. If it says "done" too early, its reply ends with what is missing.

## Install

```sh
npx @litfamily/lithermes@latest install
```

Run it once, in any terminal. You need Hermes Agent 0.21.3 or later, Node.js 18 or later, and write access to your Hermes home (normally `~/.hermes`).

- **Look first:** `npx @litfamily/lithermes@latest install --dry-run` shows every change and makes none.
- **Take it out:** `npx @litfamily/lithermes@latest uninstall --yes` removes the plugin. Your saved settings, the skin files and the records in your projects stay.

**Then do this:**

1. Answer the questions, one card at a time: models, skin, reply style, finish bell, permission mode, automatic handoff note and skill pack. Enter takes the marked answer. For the finish bell and the skill pack, Enter means **No**. Nothing is written before you confirm the models. If Hermes has no model yet, choose a provider you have an account with.
2. Quit the Hermes CLI and start it again. If you run a gateway, which connects Hermes to a messenger such as Telegram, restart that too. Hermes loads a new plugin only when it starts. There is nothing else to approve.
3. Open a project and put `lit` in front of your next request.

If you have no icon font, the installer adds a small one without asking (macOS and Linux). To install with no questions at all, add `--yes --no-style`: `npx @litfamily/lithermes@latest install --yes --no-style` keeps the models, skin and reply style you already have. This page describes `@litfamily/lithermes@1.1.28`.

[Every install option, and a trial profile](./docs/install.md) · [every folder it writes to](./docs/reference.md#what-lithermes-puts-where) · [a prompt for your coding agent](./docs/install.md#hand-the-install-to-a-coding-agent), which shows you the changes and waits for your yes

<p align="center">
<a href="https://www.npmjs.com/package/@litfamily/lithermes"><img src="https://img.shields.io/npm/v/%40litfamily%2Flithermes?style=flat-square&label=npm&labelColor=080d14&color=ff6337" alt="npm version" /></a>
<a href="https://www.npmjs.com/package/@litfamily/lithermes"><img src="https://img.shields.io/npm/dm/%40litfamily%2Flithermes?style=flat-square&label=downloads&labelColor=080d14&color=ff6337" alt="npm downloads per month" /></a>
<a href="./LICENSE"><img src="https://img.shields.io/github/license/wjgoarxiv/lithermes?style=flat-square&labelColor=080d14&color=d7f75b" alt="MIT license" /></a>
<a href="https://github.com/wjgoarxiv/lithermes/stargazers"><img src="https://img.shields.io/github/stars/wjgoarxiv/lithermes?style=flat-square&labelColor=080d14&color=f2efdf" alt="GitHub stars" /></a>
</p>

<p align="center"><a href="#install">Install</a> &nbsp; <a href="#quick-start">Quick start</a> &nbsp; <a href="#limits">Limits</a> &nbsp; <a href="./docs/guide.md"><img src="./docs/assets/readme/lucide-book-open.svg" width="16" alt="" /> Guide</a> &nbsp; <a href="./docs/skills.md">Skills</a> &nbsp; <a href="./docs/guide.md#safety">Safety</a> &nbsp; <a href="./README_Ko-KR.md">한국어</a> &nbsp; <a href="https://www.npmjs.com/package/@litfamily/lithermes">npm</a></p>

## Before and after

**Before.** You ask Hermes to fix a bug. It changes the code and says it is finished. A day later you find that the tests ran before the last change, or never ran.

**With `lit`.** You send the same request with one word in front. Hermes first writes down what "done" means for this task, as a short list of points to prove. LitHermes keeps that list and watches the test commands. Say Hermes edits a file after the test has passed, and then tells you it is done. The reply ends with this line:

```text
⛔ LIT: not done — C001 evidence R001 is stale: src/dates.py changed after the run (re-run the tests)
```

`C001` is the first point on the list and `R001` is the first test run. The file has changed since that run, so the old result no longer counts. The goal card, a small panel in the terminal, shows the same thing. Here it is for another task, a CSV parser. The gate is the check that decides whether "done" counts, and it is closed:

<p align="center"><img src="./docs/assets/showcase/card-stale.webp" width="820" alt="The goal card after src/parse.mjs changed: run R001 carries a stale warning, the next step names the file and the gate is closed." /></p>

Hermes runs the tests again. All three points are proven, the gate opens, and "done" means done:

<p align="center"><img src="./docs/assets/showcase/card-done.webp" width="820" alt="The same goal card at the end: three of three points proven, run R002 passed, the gate is open and the card says DONE." /></p>

Here is one whole request, from the first word to the finished card:

<p align="center"><img src="./docs/assets/demo.webp" width="960" alt="A silent loop of a Hermes session with LitHermes, in eight captioned steps. The LIT skin draws the welcome banner, and the prompt &quot;lit fix the --shout flag so it prints capitals, with a test&quot; starts the work while the thinking line shows a flame face and fire words: igniting, sparking, stoking. goal_set writes criterion C1 down at 0/1, npm test fails with exit 1, and it passes after the patch. node greet.js --shout Ada prints HELLO, ADA!, goal_complete runs, and /litgoal prints the goal card: proof 1/1, runs R001 ✗ exit 1, R002 ✓ and R003 ✓, gate OPEN ✓ and DONE ✓." /></p> <!-- demo-gif -->

<p align="center"><sub>The film shows an earlier release with the LIT skin, which you can choose at install. The card is LitHermes's own output; the Hermes screen around it is redrawn.</sub></p>

## Quick start

Start Hermes in a project and write your request the way you always do, with `lit` at the start or at the end:

```text
lit fix the date parsing bug in src/dates.py, with a test
```

The reply opens with `🔥 LIT IGNITED · litwork 🔥`. If your project has a test command, Hermes first asks whether "the tests pass and this is done" should be the goal, and you answer `yes` or `no`. Then it writes a test that fails, fixes the bug, runs the test again, and tells you what it checked and what it could not.

Most days this is all you need. These are the other words worth knowing:

| Type this | What you get |
| --- | --- |
| `lit plan <task>` | A written plan. No code changes until you answer `yes` |
| `/review-work` | Five reviewers read the change separately and name problems first |
| `lit research <question>` | An answer with its sources |
| `handoff` | The result and the next step, saved to `HANDOFF.md` |
| `lit now` | What is done, what is running, and what you do now |

Leave `lit` out and Hermes works as usual. There are two exceptions. A message that only asks where things stand, such as "What should I do now?", gets the `lit now` answer. And if you installed an extension that draws charts or diagrams, Hermes may offer it when you ask for one.

[Every way to start](./docs/reference.md#ways-to-start) · [every command and setting](./docs/reference.md#commands-and-settings) · [a tour of the first run](./docs/tour.md)

## What LitHermes does well

### It checks the checks

A test counts as passed only when LitHermes itself saw the command finish without an error. What Hermes writes about a test is not enough. If a test is deleted, skipped or made weaker along the way, the goal stays closed until you accept that yourself with `/lit-accept-tests <reason>`. Hermes cannot accept it for you.

This holds in sessions where you used `lit`. If such a session says "done" although no goal was set and no check of its own passed, you get the `⛔ LIT: not done` line for that too. [What stands behind a "done"](./docs/reference.md#what-stands-behind-a-done)

### It works through a plan while you are away

Type `lit plan <task>`, read the plan, and answer `yes`. LitHermes saves a copy of your project files. Then Hermes works through the plan row by row and asks you nothing on the way. It does not push, tag, publish, raise a version, read secrets, use `sudo` or write outside the project. It skips such a step and writes it down for you. It commits only on a branch that the plan names.

At the end you get one report: what is done, what is blocked and why, and what was skipped. If you do not like the result, run the `hermes lithermes restore <run id>` line from the report in your project folder, and the saved files come back.

<p align="center"><img src="./docs/assets/showcase/ap-end-report.webp" width="820" alt="The end report of a plan run: rows done, a blocked row, the refused commands listed as skipped steps to run by hand, and the restore command." /></p>

Two things to know before you walk away. Hermes gives a plugin no sure way to go on after a reply has ended, so a run can stop in the middle. Your next message, such as `continue`, carries it on. And the saved copy needs Git; without it, the run holds risky steps for your answer. [How a run works, and the run that asks first](./docs/reference.md#a-plan-runs-without-asking-questions)

### It remembers where you stopped

Type `handoff` before you stop, and Hermes writes the result and the next step to `HANDOFF.md`. Next time, ask it to read that file. A goal you did not finish is saved without a word from you: the next session in the same project offers it, and a bare `lit` picks it up. If you lost the thread, type `lit now`.

Hermes can also write this note when a long chat fills up. The automatic handoff note is off by default. `/lit-handoff auto on 60` asks for it when the chat is 60% full, and you can choose any number from 1 to 99. Then you run `/compact` yourself, because a plugin cannot do that in Hermes. [Automatic handoff](./docs/automatic-handoff.md)

### It shows the work while it runs

In `hermes --tui`, a card stands under the prompt as soon as the session has a goal. It shows the goal, how much of it is proven, what comes next, and the helpers working beside Hermes. While the model thinks, the card says a fire word such as `KINDLING ●`. The classic CLI prints the same goal as a card in the reply.

<p align="center"><img src="./docs/assets/showcase/tui-working.webp" width="820" alt="The goal card in hermes --tui: the GATE stage, proof two of three, the goal about commas in quoted CSV fields, the passing run R001, three helper lanes, the loaded skills, context at 31 percent and a closed gate." /></p>

[More screens](./docs/reference.md#more-screens)

### It lists your chats in Tern

[Tern](https://docs.stencil.so/tern/) is a terminal app. Its sidebar can list your `hermes --tui` chats, with the ones that wait for you on top. Each row says where a chat stands: the question it asks, that it finished, or its stage and how much is proven. The goal card stays in the chat, as in any terminal. When the installer finds Tern, it asks once, and Enter means No. `lithermes tern on` adds the list later. [The list in Tern](./docs/guide.md#the-list-in-terns-sidebar)

<p align="center"><img src="./docs/assets/showcase/tern-chats.webp" width="820" alt="Tern with three hermes --tui chats open. The sidebar lists travel-blog first with its question, Which one should come first?, then recipe-api as finished with 1 of 1 proven, then bakery at the gate stage with 3 of 6 proven. The open bakery chat shows a test file just written and, under the prompt, the goal card with proof 3 of 6 and a closed gate." /><br /><sub>Three Hermes chats in Tern. The answers come from a stand-in model on the same computer.</sub></p>

## More it can do

- **Work from your phone.** If you connected Hermes to Telegram or another messenger, the same words work there. In Telegram, the plan and loop commands are `/lit_plan` and `/lit_loop`. [Messages while you are away](./docs/reference.md#while-you-are-away)
- **Find the weak spots of a plan.** `lit crucible` says how a plan would most likely fail. During a run it answers continue, fix or stop.
- **Clear up a vague idea.** `/deep-interview <idea>` asks you questions until the goal is clear.
- **Edit Korean and English text.** `/lit-humanizer` makes a draft read naturally and keeps its meaning.
- **Show the goal in Hermes Desktop.** Version 0.23 or later has [a pane for it](./docs/reference.md#in-hermes-desktop) that you switch on yourself. It has not been tried in the live app yet.

[All 42 skills, with pictures](./docs/skills.md)

## Extensions

LitHermes's core is complete and works on its own. Seventeen skills that make files are LitFamily extensions, kept on the extension shelf [`wjgoarxiv-skills`](https://github.com/wjgoarxiv/wjgoarxiv-skills). Install the ones you use alongside LitHermes to get the full LitFamily experience. Ask `lit` for a slide deck, and Hermes asks once whether to install the skill. After your yes it installs it and makes the deck.

| For | Extensions |
| --- | --- |
| Decks and documents | `lit-pptx`, `lit-docx` |
| Excel workbooks | `lit-xlsx` |
| Figures | `lit-diagram-drawer`, `lit-schematic`, `lit-scientific-visualization` |
| Web pages, and checking them | `frontend-ui-ux`, `visual-qa` |
| Short films and README covers | `lit-typographic-motion`, `readme-studio` |
| 3D scenes | `3d-director`, `3d-build`, `3d-lookdev`, `3d-assets`, `3d-web`, `3d-review`, `3d-plant` |

Hermes does not offer the 3D scenes by itself. Say yes to the skill pack at install, or run `npx --package @litfamily/lithermes@latest -- lithermes extensions install --family 3dscenes`. Rendering needs Blender, which you install yourself.

<table>
<tr><td width="50%" valign="top"><img src="./docs/assets/showcase/pid-reactor-feed.webp" width="400" alt="Pack example: a P&amp;ID of a reactor feed train in black line work. Feed tank TK-101, pump P-101, heater E-101 and stirred reactor R-101 are drawn in front view, with control valves TV-201 and LV-101, relief valve PSV-101, instrument bubbles, a legend and a title block." /><br /><sub>A plant drawing from <code>lit-schematic</code>.</sub></td><td width="50%" valign="top"><img src="./docs/assets/showcase/3d-lab-rig.webp" width="400" alt="Pack example: a photoreal render of a gas hydrate lab rig. A red gas cylinder stands beside a bench with a syringe pump, a gas chromatograph and a steel view cell in a glass water bath, and two black hoses join the bath to a chiller on the floor." /><br /><sub>A lab rig that <code>3d-plant</code> built from another drawing.</sub></td></tr>
</table>

[Installing by hand, updating and removing them](./docs/skills.md#moved-to-wjgoarxiv-skills)

## Limits

- **Hermes can still be wrong.** LitHermes makes it test and report. Read the report before you rely on the work.
- **The stop before a push is no sandbox.** While Hermes works through a plan alone, a guard reads each command as text. A script that Hermes wrote can still do something the guard does not see. [Safety](./docs/guide.md#safety)
- **The saved copy leaves some files out:** files over 5 MB, `node_modules`, `.env` files and keys. In very large projects it also leaves out the biggest folders, and the report names them.
- **All helpers share one model.** Hermes has a single setting for them, so you cannot give reviewers a model of their own.
- **It goes online for updates.** LitHermes asks the npm registry for a new release when you use it in a terminal, and you can [turn that off](./docs/install.md#updates). [Privacy](./docs/privacy.md)

## Check, update, remove

```sh
npx @litfamily/lithermes@latest doctor --offline
```

`doctor` checks that everything is in place. Offline, `loaded plugin` reads PARTIAL, and that is expected. New releases install by themselves when you use the classic Hermes CLI. LitHermes backs up first and goes back if the check fails. If you only use `hermes --tui` or a gateway, run `npx @litfamily/lithermes@latest update` from time to time. To take LitHermes out, use `uninstall --yes`. [When something goes wrong](./docs/install.md#when-something-goes-wrong)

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

LitHermes is one of eight. Each LitFamily product is made for its own coding agent and works on its own, so install only the one you use. If you also work with another agent, the [LitFamily page](https://github.com/wjgoarxiv/litfamily) shows them side by side.

If LitHermes saves you from explaining the same project twice, a star on GitHub helps other Hermes users find it.

To contribute, start with the [contributing guide](./CONTRIBUTING.md). Questions go to [support](./SUPPORT.md), security reports follow [security](./SECURITY.md), and the [code of conduct](./CODE_OF_CONDUCT.md) applies to everyone. LitHermes is an independent project. It is not made by or affiliated with Nous Research, the maker of Hermes Agent. The LitHermes and LitFamily names and logos are covered by the [trademark policy](./TRADEMARK.md), outside the MIT License; a fork is welcome under a name of its own.

<a href="./LICENSE"><img src="./docs/assets/readme/lucide-shield-check.svg" width="16" alt="" /> MIT License</a>
