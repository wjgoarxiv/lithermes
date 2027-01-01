<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/readme-assets/cover-motion-still.webp" /><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/readme-assets/cover-motion.webp" width="100%" alt="LitFamily motion cover: a terminal in a sunset look. LitHermes's round-cornered goal card frames the screen with its stage map, proof gauge, goal, runs and gate, a pixel LITFAMILY wordmark and a striped half-sunk sun fill the middle, the row of eight product names lights LITHERMES, and a Hermes prompt types a request at the bottom." /></picture></p>

<p align="center">
<a href="#install"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/readme-assets/badge-version.svg" alt="1.1.30" /></a>
<a href="https://github.com/wjgoarxiv/lithermes/blob/main/LICENSE"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/readme-assets/badge-license.svg" alt="MIT license" /></a>
</p>

<p align="center">
<a href="https://github.com/wjgoarxiv/lithermes/blob/main/docs/guide.md"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/readme-assets/lucide-book-open.svg" width="16" alt="" /> Guide</a> &nbsp;
<a href="https://github.com/wjgoarxiv/lithermes/blob/main/LICENSE"><img src="https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/readme-assets/lucide-shield-check.svg" width="16" alt="" /> MIT</a>
</p>

# LitHermes

**Keep the work lit.**

LitHermes is an add-on for [Hermes Agent](https://github.com/NousResearch/hermes-agent). Write `lit` before a request, and Hermes has to prove that the work is done. If it says "done" too early, the reply ends with `⛔ LIT: not done` and what is missing, such as a file that changed after the tests ran.

**[README and docs on GitHub](https://github.com/wjgoarxiv/lithermes#readme)** · [한국어](https://cdn.jsdelivr.net/npm/@litfamily/lithermes@1.1.30/README_Ko-KR.md)

## Install

```sh
npx @litfamily/lithermes@latest install
```

You need Hermes Agent 0.21.3 or later, Node.js 18 or later, and write access to your Hermes home (normally `~/.hermes`). Hermes' built-in Python must be 3.10 or later.

- **Look first:** `npx @litfamily/lithermes@latest install --dry-run` shows every change and makes none.
- **Take it out:** `npx @litfamily/lithermes@latest uninstall --yes`. Your settings and project records stay.
- **Without questions:** `npx @litfamily/lithermes@latest install --yes --no-style` keeps the models, skin and reply style you have.

The installer asks one card at a time, and Enter takes the marked answer. For the finish bell and the skill pack, Enter means **No**. Then restart the Hermes CLI and any running gateway. [Every install option](https://github.com/wjgoarxiv/lithermes/blob/main/docs/install.md)

## Your first task

```text
lit fix the date parsing bug in src/dates.py, with a test
```

The reply opens with `🔥 LIT IGNITED · litwork 🔥`. Hermes writes a test that fails, fixes the bug, runs the test again, and tells you what it checked and what it could not. In `hermes --tui`, a card under the prompt shows the goal and what comes next.

Type `handoff` before you stop, and the next step is saved to a file. The [automatic handoff note](https://github.com/wjgoarxiv/lithermes/blob/main/docs/automatic-handoff.md) is off by default. `/lit-handoff auto on 60` (any number from 1 to 99) asks for it when the chat is 60% full, and then you run `/compact`.

## What you get

| Type this | What you get |
| --- | --- |
| `lit <task>` | A failing test, the fix, the check, and a short report |
| `lit plan <task>` | A written plan. No code changes until you answer `yes` |
| `yes` to that plan, or `/start-work <plan file>` | The plan worked through without questions, then one report |
| `lit crucible` | How a plan would most likely fail |
| `/review-work` | Five reviewers read the change separately |
| `lit now` | Where things stand and what you do now |
| `lit now detail` | The full board of your recent sessions |

A plan run first saves a copy of your files (this needs Git). It skips a push, a publish or reading a secret, and lists them in the report with the command that brings your files back. If it stops in the middle, your next message carries it on. [How a run works](https://github.com/wjgoarxiv/lithermes/blob/main/docs/reference.md#a-plan-runs-without-asking-questions) · [all 42 skills](https://github.com/wjgoarxiv/lithermes/blob/main/docs/skills.md)

On Telegram, use `/lit_loop` and `/lit_plan`. A prompt without `lit` starts no workflow.

## Extensions

LitHermes's core is complete and works on its own. Seventeen skills that make files (decks, documents, sheets, figures, design, video covers and 3D scenes) are LitFamily extensions, kept on the extension shelf [`wjgoarxiv-skills`](https://github.com/wjgoarxiv/wjgoarxiv-skills). Install the ones you use alongside LitHermes to get the full LitFamily experience. Ask `lit` for a deck, and Hermes asks once whether to install the skill. The 3D scenes come with the skill pack at install; rendering needs Blender, which you install yourself. [The extensions, and installing by hand](https://github.com/wjgoarxiv/lithermes/blob/main/docs/skills.md#moved-to-wjgoarxiv-skills)

## Check, update, remove

```sh
npx @litfamily/lithermes@latest doctor --offline
npx @litfamily/lithermes@latest update
npx @litfamily/lithermes@latest uninstall --yes
```

With the classic Hermes CLI, LitHermes updates itself after a backup and goes back when an update fails; `LITHERMES_NO_AUTO_UPDATE=1` turns that off. [Details and troubleshooting](https://github.com/wjgoarxiv/lithermes/blob/main/docs/install.md)

## Install route and app surfaces

Use only the installer above. `hermes plugins install` copies only the plugin folder, without the skins, model routes and updates, and a second copy would run every hook twice. There is no separate app edition: the terminal card works in `hermes --tui`, and the Hermes desktop pane is built but untested in the live app. Change options with `lithermes config`.

## Learn more

- [README on GitHub](https://github.com/wjgoarxiv/lithermes#readme) and [a tour with screenshots](https://github.com/wjgoarxiv/lithermes/blob/main/docs/tour.md)
- [Guide](https://github.com/wjgoarxiv/lithermes/blob/main/docs/guide.md) and [reference](https://github.com/wjgoarxiv/lithermes/blob/main/docs/reference.md): every command, setting, long runs and safety
- [Changelog](https://github.com/wjgoarxiv/lithermes/blob/main/CHANGELOG.md) · [Privacy](https://github.com/wjgoarxiv/lithermes/blob/main/docs/privacy.md) · [Contributing](https://github.com/wjgoarxiv/lithermes/blob/main/CONTRIBUTING.md) · [Security](https://github.com/wjgoarxiv/lithermes/blob/main/SECURITY.md) · [Support](https://github.com/wjgoarxiv/lithermes/blob/main/SUPPORT.md)

MIT License. Part of [LitFamily](https://github.com/wjgoarxiv/litfamily). LitHermes is an independent project. It is not made by or affiliated with Nous Research, the maker of Hermes Agent.
