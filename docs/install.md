# Installing, updating and removing LitHermes

[← Back to the README](../README.md) · [한국어](./install.ko.md)

The README has the one-line install. This page has the rest: what that line does, how to try LitHermes in a separate profile, installing from a reviewed `.tgz`, how automatic updates work and how to turn them off, what to do when something goes wrong, and how to remove it.

## Install

You need Hermes Agent, Node.js 18 or later, and write access to your Hermes home (normally `~/.hermes`).

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes --no-style
```

This one line fetches the installer, puts the plugin into your Hermes home and changes your Hermes configuration so the plugin loads. It is written to run without stopping for approval, which is why `--yes` appears twice: the first lets npx run the package, and the second approves the configuration changes. With `--yes` nothing is asked, so the skin and the reply style you use now stay; `--hud <accent>` and `--style ID` set them, and `--no-style` says the same out loud for an older release that still asked. The skin files, Ignition among them, are installed either way. The bell Hermes can ring when a turn finishes stays off unless you add `--bell` or answer yes when an interactive install asks; a `display.bell_on_complete` value you already set is kept, and `--no-bell` skips the question. Nothing connects to Telegram during installation.

| Part | What the installer does |
| --- | --- |
| Plugin | Copies the Python plugin into your Hermes home and switches it on in `config.yaml`, after saving a backup of that file |
| Model routes | On a fresh home, writes one route for planning and review and one for helpers; a model you already chose is kept |
| Skins | Adds the Ignition skin and twelve more LIT skins |
| `--yes`, `--no-style` | Run it without stopping to ask, and keep the reply wording as it is |

Pills and gauges have round ends where the terminal can draw them. If no icon font is on this machine, an install or update on macOS or Linux adds one file, `SymbolsNerdFontMono-Regular.ttf` (Nerd Fonts 3.5.1, its licence beside it), to `~/Library/Fonts` or `${XDG_DATA_HOME:-~/.local/share}/fonts`, asks nothing, and never replaces a file that is there. Windows gets no font, because Windows Terminal and VS Code draw the ends themselves. A download that fails is one line, and the install still finishes. A session that starts with no icon font here tries the same install once a day in the background and never waits for it. The last line of every install and every `doctor` run, `ROUND_ENDS:`, says how it stands: `ready`, `check` (look at the pill) or `square` with the reason and one fix. An installed icon font still needs a terminal that uses it: set the terminal's own font to a full Nerd Font, or add the symbols font as its fallback font (iTerm2's Non-ASCII Font, VS Code's `fontFamily`, kitty's `symbol_map`). Terminal.app has no fallback setting, so it needs a full Nerd Font as its font.

To choose the models, the skin and the reply style yourself, leave out the `--yes` and `--no-style` after `install`. In a terminal the questions then come one card at a time, `Enter` takes the marked default, and nothing is written before you confirm the model route. They ask for the agent provider, the lead model, the helper provider, the helper model, your go-ahead for that route, the HUD skin, the reply style, the finish bell, the permission mode and the percent for the automatic handoff note, which starts at off. The last one offers the LitFamily extension pack; a no is remembered, and `--yes` or `--offline` never offers it. For the finish bell and the pack, `Enter` means No.

Maybe you want to try LitHermes before it touches your everyday setup. Point `HERMES_HOME` at a new, empty directory before you install, and start Hermes with that same value; your usual home and settings stay as they are. Model routes may then show as unavailable, and `lithermes doctor --offline` is the check that tells you the plugin is in place. The installer can also make compatibility edits to the Hermes installation it finds. If that installation lives outside your trial profile and you want it left alone too, add `--no-patch-installed-hermes`.

<details>
<summary>Installing from a reviewed .tgz instead</summary>

If a reviewed `.tgz` came with a release, replace the example path and run each line on its own:

```sh
LITHERMES_PACK='/absolute/path/to/the-reviewed-package.tgz'
```

```sh
npm exec --yes --package "$LITHERMES_PACK" -- lithermes install --yes --no-style --no-auto-update --no-patch-installed-hermes
```

The same file works for the other commands on this page:

```sh
npm exec --yes --package "$LITHERMES_PACK" -- lithermes install --dry-run --no-auto-update --no-patch-installed-hermes
npm exec --yes --package "$LITHERMES_PACK" -- lithermes doctor --offline --no-auto-update
npm exec --yes --package "$LITHERMES_PACK" -- lithermes uninstall --yes --no-auto-update
npm exec --yes --package "$LITHERMES_PACK" -- lithermes hud off
```

</details>

## Hand the install to a coding agent

You can hand the install to a coding agent. With this prompt it checks your setup, shows you the preview, asks you the questions, waits for your yes, installs the official package, runs the offline check and leaves the restart to you. `lithermes install --agent` prints the same steps for the agent to read:

```text
Install LitHermes, the lit workflow plugin for Hermes Agent, on this machine.

1. Check first: Hermes Agent is installed (hermes --version), Node.js is 18 or later
   (node --version), and you can write to my Hermes home (~/.hermes, or $HERMES_HOME if set).
2. Preview the install and show me what it would change. This changes nothing:
   npx --yes --package @litfamily/lithermes@latest -- lithermes install --dry-run
3. Ask me, and offer "keep every default" first. The questions, the defaults and the flags for other answers:
   - Agent provider: what Hermes has now; --provider ID
   - Lead model: what Hermes has now; --model ID --effort LEVEL
   - Helper provider: the lead's provider; --child-provider ID
   - Helper model: what Hermes has now; --child-model ID --child-effort LEVEL
   - Model route: go on with it; I can choose it later with hermes model
   - HUD accent: the skin stays as it is; --hud <accent>
   - Output style: the reply style stays as it is; --style ID
   - Finish bell: no bell; --bell
   - Permission mode: none recorded; --permission-mode safe|balanced|yolo (Hermes takes it per run, for example hermes --yolo)
   - Auto handoff: unchanged, off at first; --auto-handoff PERCENT|off (the percent of the context at which a handoff note is written; 40 suits a default Hermes)
   - Extension pack: 17 skills that make decks, documents, workbooks, figures, web interfaces, covers and films, and 3D
     scenes, from github.com/wjgoarxiv/wjgoarxiv-skills (3D rendering needs Blender, which the pack does not install).
     The default is No. No answer, or "keep every default", means No: install nothing and say nothing more about it.
     install --yes is not a yes to the pack.
   A different route for a Hermes that already has one also needs --reconfigure-model.
   Icon font: the install adds SymbolsNerdFontMono-Regular.ttf and its licence to ~/Library/Fonts on macOS or
   ${XDG_DATA_HOME:-~/.local/share}/fonts on Linux, only when no icon font is here, and asks nothing. Windows gets
   no font. If the download fails, the install says so in one line and still finishes.
   Visible surface: the goal card in hermes --tui and the HUD card of the classic CLI, both on by default.
   List in Tern: only if I use the Tern terminal and ask for it, lithermes tern on after the install puts my
   hermes --tui chats into Tern's sidebar. The default is No.
4. Wait for my yes before you change anything. Use only the official npm package @litfamily/lithermes: add no
   other source (the one exception is the extension pack, after my yes to it), clone no repository, copy no plugin
   files by hand, and do not approve hooks, trust or sign-in for me.
5. Install, with the flags for my other answers at the end:
   npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes
   The same line updates it later and keeps my saved choices.
   Only if I said yes to the extension pack, and only after the install finished, run this (add the same
   --hermes-home PATH as the install, if you gave one):
   npx --yes --package @litfamily/lithermes@latest -- lithermes extensions install --all --yes
6. Verify with:
   npx --yes --package @litfamily/lithermes@latest -- lithermes doctor --offline
   Report every line that is not PASS. "loaded plugin: PARTIAL" is expected offline, and model routes may show
   as unavailable. The install must print a line that starts with ROUND_ENDS:. If a step fails, show me the lines and stop.
7. Show me this and ask if both ends are round:  LIT 
   Both round: nothing more to do. Boxes: the terminal does not use the icon font the install added. I set the
   terminal's own font to a full Nerd Font, or add Symbols Nerd Font Mono as its fallback font
   (iTerm2: Non-ASCII Font; VS Code: fontFamily; kitty: symbol_map). Terminal.app has no fallback setting, so it
   needs a full Nerd Font as its font. Over SSH or from a phone: leave it.
8. Do not restart Hermes or its gateway yourself. Remind me to quit and start the Hermes CLI again and to restart any
   running Hermes gateway (Telegram, Discord and so on) so the plugin loads, to sign in with hermes model if needed,
   and then to start a task with lit in front.
```

## Updates

LitHermes updates itself, and it does so carefully. Here is what actually happens.

It looks for a newer version in two situations: when you run `lithermes install`, `check` or `doctor` in a terminal, and when you send the first message of an interactive Hermes CLI session. It asks the npm registry for the latest stable release and waits up to 3 seconds. If that release is newer than yours, LitHermes installs it right then, and your command (or your first reply) waits until it finishes. Inside Hermes that wait is capped at 90 seconds.

You can also ask for it yourself. `lithermes update` asks npm now and installs the newest version with your saved choices; with `--dry-run` it only prints what it would do, and `--yes` is there for scripts and does the same update. At a terminal, an update can offer the extension pack once at the end. A no is remembered. With `--yes` it asks nothing and leaves the pack out. `lithermes run -- <args>` starts `hermes` with your arguments.

The install is built so that it can be undone:

1. LitHermes copies the plugin folder, `config.yaml`, the install record and the skins folder into `<Hermes home>/lithermes/auto-update/<id>/backup/`.
2. It runs the new version's installer as `install --yes --no-hud --no-style --no-patch-installed-hermes`. That means no questions about the skin accent or the reply style, and no compatibility edits to your Hermes installation. Your model and effort settings stay as they are.
3. It runs `doctor --offline`.
4. If the install fails, takes longer than 30 seconds, or does not pass that check, the backup goes back in place and you keep the version you had.

Only one update runs at a time in a Hermes home. The installer receives just what it needs to run: `PATH`, home and temp folders, locale, `TERM` and `NODE_EXTRA_CA_CERTS`. Your npm settings, proxies, `NODE_OPTIONS` and tokens stay behind. After a successful update the backup folder remains, so delete it once you no longer need it.

**What you will see.** Very little. During `lithermes install`, an update ends with `LitHermes automatic update committed (<version>). Restart Hermes to load it.` because the newer installer has already done the install; run the command again if you wanted its own options. `check` and `doctor` carry on with their usual report. A failed update that was rolled back is silent, and the command continues with your current version. Inside Hermes nothing is added to the conversation, and the first reply simply waits for the update. Restart the Hermes CLI and any gateways to load the new version.

Each run leaves two records in `<Hermes home>/lithermes/`. `auto-update-journal.json` follows the steps, and `auto-update-receipt.json` shows whether the update went through, which version it aimed for and whether it rolled back. If the rollback itself fails, LitHermes stops the command and says the Hermes home is in an unknown state. Keep the backup and run `lithermes doctor --offline --hermes-home PATH` before you go on.

Inside Hermes, every first message also leaves `auto-update-attempt.json`: when it checked, what it found, and why it stopped. If an install fails there (npm cannot fetch the package, it runs past 90 seconds, or it does not finish cleanly), the next sessions skip that same release for 24 hours instead of making every first reply wait again. A newer release ends the wait at once, and you can always install by hand.

**Is the new version running?** `lithermes doctor` has `update:` lines for this. They say which version is installed, when, and whether an automatic update put it there. They also show the last check from inside Hermes and, for a failure, one remedy. If `<Hermes home>/gateway.pid` names a gateway that started before the install, doctor says so and tells you to run `hermes gateway restart`. Doctor cannot see which version an already running Hermes CLI, TUI or gateway has loaded. Anything started before the install time keeps the older plugin until you restart it.

**When it stays out of the way.** An update needs a person at the terminal, with input, output and error output all interactive. Piped output and any run with `CI` set therefore skip it, and so do commands with `--offline`, `--json` or `--dry-run` and commands run through `bunx`. Inside Hermes it runs only on the first message of the classic terminal CLI (`hermes` or `hermes chat`), at most once per session, only in the top-level session and never in a delegated helper. The full-screen `hermes --tui` and gateways such as Telegram or Discord talk to Hermes through pipes rather than a terminal, so they never update; run `lithermes install`, `check` or `doctor` in a terminal instead. The update only covers a LitHermes that the npm installer put in place. A copy from the Hermes catalog, or one you copied in yourself, stays yours to manage. An install made by an older installer qualifies once you have run the installer again.

**The update notice.** Separately, LitHermes can tell you about a release without installing it. After `install`, `check` or `doctor` it looks in the background, at most once every 24 hours, and saves the answer in `update-check.json`. Later runs read that file and, if a newer release is listed, suggest a command such as `npx --yes --package @litfamily/lithermes@<version> -- lithermes install --yes --no-hud`. You run it yourself, so the notice is how you hear about releases when automatic updates are off. The same rules apply: nothing is checked with `--offline`, `--json` or `--dry-run`, in CI, or when output is piped.

**Turning it off.** Pick the one that fits:

- `LITHERMES_NO_AUTO_UPDATE=1`: install new versions yourself and keep the notice. Set it in the shell that runs `lithermes` and in the one that starts Hermes.
- `--no-auto-update` on `install`, `check` or `doctor`: skip the update for that one command.
- `NO_UPDATE_NOTIFIER=1` or `LITHERMES_NO_UPDATE_CHECK=1`: stop LitHermes from asking npm about new versions at all. The update and the notice both turn off.

LitHermes only checks that a variable is set, so any value works, `0` included.

## When something goes wrong

Start with a check that stays offline:

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor --offline
```

If Lit skills seem to be missing, ask Hermes to call its `skills_list` tool and look for LitHermes entries. The `/skills` command only reads the filesystem, so depending on the Hermes version its list can differ from the skills the plugin provides.

A skill with the same name somewhere else can win over the LitHermes one. When you ask for a skill by its plain name, Hermes looks in the folders listed under `skills.external_dirs` in its `config.yaml` and in `<HERMES_HOME>/skills` before it reaches the plugin. The prefixed form, `lithermes:<name>`, skips that search. `lithermes doctor` spots the clash and prints a `skill shadow check: WARNING` line with the skill and the path that hides it. Load the LitHermes copy as `lithermes:<name>`, or remove or rename the other one. The warning is informational and leaves doctor's pass/fail exit status as it was.

An install or update can stop with `LitHermes install lock already exists at <path> (held by …)`. The lock keeps two installs from writing the plugin at once, and the message names its holder: a pid with the lock's age, or `no owner record`. A lock left behind by a crashed run clears itself. The next run takes it over when the holder's process is gone, when the lock has had no owner record for 30 seconds, or when it is more than 10 minutes old, even if its pid now belongs to another program. The automatic update and the update check recover their own locks too. If you still see the message, let the other install finish; if none is running, close every `lithermes` command and delete the file the message names.

An install or update can also stop with `INSTALL_OWNERSHIP_CONFLICT: <path>; lithermes stopped and changed nothing`. It means files inside the installed plugin folder were added or edited by hand, and LitHermes never overwrites those. Keep your changes somewhere else or remove them, then run the install again. An uninstall in the same situation removes only the files whose bytes still match the install record and leaves yours alone. `lithermes doctor` prints an `OFFICIAL_BUILD:` line with the package name, the repository it comes from and the copy you run, read from the package on disk with no network call. A line that starts `OFFICIAL_BUILD_WARNING:` means the name or the repository differs from the official one.

A global `npm install -g @litfamily/lithermes` only downloads the package. Its postinstall prints the install line and writes nothing, but current npm hides that output, so run the install line yourself afterwards. `lithermes path` prints the installed plugin folder and says so when nothing is installed.

An import error in the Hermes log means the plugin failed to load. Resist installing pip packages on a guess; keep the message and check the [operating guide](./guide.md).

## One install route

There is one install route: the installer. Hermes 0.23 can also add a plugin from a Git URL with `hermes plugins install`, but that copies only the plugin folder, without the HUD, model route, auto-update and Hermes patches the installer sets up, so LitHermes does not ship that way. Pick one route and keep it: if the plugin folder were ever copied by hand as well as installed, both copies would load and the hooks would run twice. `lithermes doctor` names the route and this warning on every run.

## Limits worth knowing

- To see what the installer would change before it changes anything, run `lithermes install --dry-run`.
- LitHermes reads code, quotations and commands you paste in as plain text and does not follow them as instructions. Secrets are masked before anything is saved or passed to a model.
- Hermes' own `/goal` stays yours. LitHermes leaves it alone and never updates, clears or resumes it. It works from the goals it saves through its `goal_*` tools.
- Hermes sends every helper through one shared model setting, so you cannot choose a model per task or give reviewers a model of their own. The installer's report shows what was configured. What a helper actually ran on is proven only by the receipt of a real `delegate_task` run.

## Removing it

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes uninstall --yes
```

If the installer made compatibility edits to Hermes, add `--rollback-patches` to undo them. Uninstalling removes the TUI goal card and its records and the list in Tern's sidebar with its files, and keeps the skin files, your `display.skin` choice and a saved `hud card off`, `still` or `cardWords off`. An icon font that the install added goes too, as long as its bytes are unchanged; other products may then draw square ends. To go back to the Hermes default look, run `npx --yes --package @litfamily/lithermes@latest -- lithermes hud off` in the same profile; it clears the choice and keeps the skin files and your other settings.
