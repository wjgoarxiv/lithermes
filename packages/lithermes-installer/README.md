<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/readme-assets/cover-motion-still.webp" /><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/readme-assets/cover-motion.webp" width="100%" alt="LitFamily motion cover: a terminal in a sunset look. LitHermes's round-cornered goal card frames the screen with its stage map, proof gauge, goal, runs and gate, a pixel LITFAMILY wordmark and a striped half-sunk sun fill the middle, the row of eight product names lights LITHERMES, and a Hermes prompt types a request at the bottom." /></picture></p>

<p align="center">
<a href="#install"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/readme-assets/badge-version.svg" alt="1.1.25" /></a>
<a href="https://github.com/wjgoarxiv/lithermes/blob/main/LICENSE"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/readme-assets/badge-license.svg" alt="MIT license" /></a>
</p>

<p align="center">
<a href="https://github.com/wjgoarxiv/lithermes/blob/main/docs/guide.md"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/readme-assets/lucide-book-open.svg" width="16" alt="" /> Guide</a> &nbsp;
<a href="https://github.com/wjgoarxiv/lithermes/blob/main/LICENSE"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/readme-assets/lucide-shield-check.svg" width="16" alt="" /> MIT</a>
</p>

# LitHermes

**Keep the work lit.**

LitHermes is an add-on for [Hermes Agent](https://github.com/NousResearch/hermes-agent). It makes Hermes check its own work before it says "done", and leaves a note so the next session starts where this one stopped.

You ask Hermes for a feature. It writes the code and says it is finished, and a day later you find the tests never ran. You open a new session and explain the whole project again. With LitHermes you add `lit` to the same request. Hermes first writes down what "finished" means for this task, adds a test that fails, makes it pass, and ends by telling you what it checked and what it could not.

**[README and docs on GitHub](https://github.com/wjgoarxiv/lithermes#readme)** · [한국어](https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.25/README_Ko-KR.md)

## Install

You need Hermes Agent 0.21.3 or later, Node.js 18 or later, and write access to your Hermes home (normally `~/.hermes`). Hermes' built-in Python must be 3.10 or later.

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes --no-style
```

It copies the plugin into your Hermes home and switches it on, without stopping to ask. Leave out `--yes --no-style` to choose the models, the skin and the rest on one card at a time, or put `--dry-run` in their place to look without changing anything. [More install options](https://github.com/wjgoarxiv/lithermes/blob/main/docs/install.md).

## Your first task

Restart the Hermes CLI or gateway, then type:

```text
lit fix the date parsing bug in src/dates.py, with a test
```

The reply opens with a `🔥 **LIT IGNITED · <discipline>** 🔥` line. In `hermes --tui`, a card under the prompt shows the goal and what comes next. When you stop for the day, run `/lit-handoff` so the next session in this project can carry on from the note it writes. [Automatic handoff](https://github.com/wjgoarxiv/lithermes/blob/main/docs/automatic-handoff.md) is off by default; `/lit-handoff auto on 60` (a whole number from 1 to 99) asks for a handoff before you run `/compact`.

## What you get

| Type | What you get |
| --- | --- |
| `lit <task>` | A failing test, the fix, the check, and a short report |
| `lit plan <task>` | A written plan; no code changes until you answer `yes` |
| `lit crucible` | How a plan would most likely fail, or mid-run: continue, fix or stop |
| `yes` to that plan, or `/start-work <plan file>` | The whole plan run without questions, then one report |
| `/review-work` | Five reviewers read the change separately |
| `/lit-handoff` | The result and the next step, saved to a file |
| `lit now` | Where things stand and what you do now; in a new session, a card of your recent sessions |
| `lit now detail` | The full board of your recent sessions |

A plan run saves a restore point first and skips what it must not do for you, such as a push, a publish or reading a secret. Its report lists them, with the command that puts your files back. [How a run works](https://github.com/wjgoarxiv/lithermes/blob/main/docs/reference.md#a-plan-runs-without-asking-questions) · [all 42 skills](https://github.com/wjgoarxiv/lithermes/blob/main/docs/skills.md)

On Telegram, use `/lit_loop` and `/lit_plan`. A prompt without `lit` starts no workflow.

## Extensions

LitHermes's core is complete and works on its own. Seventeen skills that make files (decks, documents, sheets, figures, design, video covers and 3D scenes) are LitFamily extensions, kept on the extension shelf [`wjgoarxiv-skills`](https://github.com/wjgoarxiv/wjgoarxiv-skills). Install the ones you use alongside LitHermes to get the full LitFamily experience. Ask `lit` for a deck: Hermes asks once, and after your yes it installs the skill and makes the deck. The 3D scenes are added with the pack question at the end of `install` (the default is No); rendering needs Blender, which the pack does not install. [The extensions, and installing by hand](https://github.com/wjgoarxiv/lithermes/blob/main/docs/skills.md#moved-to-wjgoarxiv-skills).

## Check, update, remove

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor --offline
npx --yes --package @litfamily/lithermes@latest -- lithermes update
npx --yes --package @litfamily/lithermes@latest -- lithermes uninstall --yes
```

LitHermes also updates itself after a backup, and goes back when an update fails; `LITHERMES_NO_AUTO_UPDATE=1` turns that off. [Details and troubleshooting](https://github.com/wjgoarxiv/lithermes/blob/main/docs/install.md).

## Install route and app surfaces

Use only the installer above. `hermes plugins install` copies only the plugin folder, without the skins, model routes and updates, and a second copy would run every hook twice. There is no separate app edition: the terminal card works in `hermes --tui`, and the Hermes desktop pane is built but untested in the live app. Change options with `lithermes config`.

## Learn more

- [README on GitHub](https://github.com/wjgoarxiv/lithermes#readme) and [a tour with screenshots](https://github.com/wjgoarxiv/lithermes/blob/main/docs/tour.md)
- [Operating guide](https://github.com/wjgoarxiv/lithermes/blob/main/docs/guide.md) and [reference](https://github.com/wjgoarxiv/lithermes/blob/main/docs/reference.md): every command, setting, long runs and safety
- [Changelog](https://github.com/wjgoarxiv/lithermes/blob/main/CHANGELOG.md) · [Privacy](https://github.com/wjgoarxiv/lithermes/blob/main/docs/privacy.md) · [Contributing](https://github.com/wjgoarxiv/lithermes/blob/main/CONTRIBUTING.md) · [Security](https://github.com/wjgoarxiv/lithermes/blob/main/SECURITY.md) · [Support](https://github.com/wjgoarxiv/lithermes/blob/main/SUPPORT.md)

MIT License. Part of [LitFamily](https://github.com/wjgoarxiv/litfamily).
