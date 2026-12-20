# Automatic handoff

[← Back to the README](../README.md) · [한국어](./automatic-handoff.ko.md)

A long session fills the model's context window, and when it is full Hermes compacts the conversation and older detail is lost. Automatic handoff has the model write a handoff before that happens, and brings it back afterwards. It is off by default, and the percent is yours to choose: LitHermes has no built-in value.

Turn it on inside a session with a percent of your own:

```
/lit-handoff auto on 60
```

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/handoff/auto-handoff-switch-dark.webp" /><img src="./assets/handoff/auto-handoff-switch-light.webp" width="960" alt="Terminal card titled demo — hermes. &quot;/lit-handoff auto on 60&quot; answers &quot;Automatic handoff is ON at 60%. Once a model call passes 60% of the context window, your next message carries a request to write a handoff, and you then run /compact. It starts with your next message.&quot; and &quot;Hermes' own compaction point is about 64% of the window, above yours.&quot;. &quot;/lit-handoff auto status&quot; answers &quot;Automatic handoff: ON at 60% (percent from your saved setting)&quot;, &quot;Last reading in this session: 41% (164,000 of 400,000 tokens)&quot; and &quot;Hermes' own compaction point is about 64% of the window, above yours.&quot;. Then &quot;/lit-handoff auto off&quot; answers &quot;Automatic handoff is off. Your last percent, 60%, is remembered for the next time you turn it on.&quot;." /></picture></p>

From then on, once a model call uses more than 60% of the context window, your next message carries a short request to write a handoff with the lit-handoff procedure. The model saves the file and tells you one line: `Handoff saved. Run /compact now.` (On Hermes 0.17 the command is `/compress`.) After you compact, the next message carries a short digest of that handoff, so the work picks up where it stopped.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/handoff/auto-handoff-turn-dark.webp" /><img src="./assets/handoff/auto-handoff-turn-light.webp" width="960" alt="A terminal with a Hermes session, after the last model call used 61% of the window, past the chosen 60%. The message &quot;add the CSV export to the reports page&quot; gets the reply &quot;Handoff saved. Run /compact now.&quot;, and the work goes on. Then the user types &quot;/compact&quot;, and after the compaction the next message, &quot;carry on with the CSV export&quot;, brings the handoff back." /></picture></p>

Hermes lets a plugin watch and ask, and only you or Hermes can compact. These are the four steps and who does each one here:

| Step | Who does it on Hermes |
|---|---|
| Measure how full the context is | Automatic. LitHermes reads the token count of every model call. |
| Ask the model for the handoff | Automatic request, on the first message after the percent is passed. The model still has to follow it. |
| Compact the conversation | You, with `/compact`, or Hermes on its own threshold. A plugin cannot start compaction on Hermes. |
| Load the handoff again | Automatic, on the first message after compaction. It loads only a file that carries this session's id and was written after the request; otherwise LitHermes says it found nothing to load. |

### During a start-work run or a lit-loop goal

A run should not stop because the context filled up. While a start-work run or an active lit-loop goal belongs to the session, the request asks the model to write the handoff and then carry straight on with the current row: Hermes compacts inside a running turn on its own threshold, and that turn goes on by itself. The line you see then reads `Handoff saved. LitHermes cannot start compaction; Hermes compacts on its own threshold, and after a /compact the start-work run resumes by itself.`

If you run `/compact` yourself between turns, nothing would start the next one, so LitHermes asks Hermes for a single turn, `Read <handoff> and continue the current row`, through `PluginContext.inject_message` (Hermes 0.21 and later). That happens once per crossing, only after a compaction you started, and only while a run or goal is active. The classic `hermes` CLI accepts it. The TUI, the desktop app and the messaging gateway accept a plugin's turn only when your config sets `plugins.entries.lithermes.allow_gateway_injection: true`, which LitHermes never sets for you. Without it, the line says `type continue` and names the reason, and a notice after the compaction says the same. `hermes lithermes status` and `doctor` print a `Resume after compaction:` line with these facts.

These switches set it up:

- `/lit-handoff auto on <percent>` turns it on at a whole number from 1 to 99. Without a number it reuses the last one you chose, and asks for one if you never chose.
- `/lit-handoff auto on <percent> compact` turns it on the same way and says plainly that Hermes gives a plugin no call that starts a compaction, so the reminder to run `/compact` stays with you. `on compact` with no percent changes nothing.
- `/lit-handoff auto off` turns it off and remembers the percent for next time.
- `lithermes install` asks for the percent once, on a dial from off to 99: left and right move by 5, up and down by 1, digits type a number, `o` turns it off, and Enter keeps what is in force. `lithermes install --auto-handoff 40` (or `--auto-handoff off`) answers it from a script. Both write the saved setting these commands use, so the percent holds in every project of that Hermes profile, and `lithermes config autoHandoff <percent|off>` changes it later. `--yes`, `--json`, `--dry-run`, CI and a run without a terminal never ask and never change it, and `uninstall` leaves it in place like your other saved settings. The dial warns when your percent is at or above the point where Hermes compacts on its own.
- `/lit-handoff auto status` shows whether it is on, the latest reading of this session and how it compares with Hermes' own compaction point.
- `LITHERMES_AUTO_HANDOFF=1` together with `LITHERMES_AUTO_HANDOFF_PERCENT=60` sets the same thing from the environment Hermes runs in, which suits a shell profile. The environment wins over the command. Any other value of the first variable keeps the feature off, and a percent that is not a whole number from 1 to 99 also keeps it off and shows up as a warning in `hermes lithermes doctor`.

Choose a percent below the point where Hermes compacts on its own. On current Hermes that is about half of the window by default, raised to 75% for windows under 512K tokens, and lowered to a fixed token count when your Hermes config sets a cap. If your percent is at or above that point, Hermes compacts first and no handoff is written. `hermes lithermes doctor` and `/lit-handoff auto status` compare the two and warn you.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/handoff/auto-handoff-shell-dark.webp" /><img src="./assets/handoff/auto-handoff-shell-light.webp" width="960" alt="Terminal card titled demo — zsh. &quot;export LITHERMES_AUTO_HANDOFF=1 LITHERMES_AUTO_HANDOFF_PERCENT=60&quot;, then &quot;hermes lithermes status | grep 'Automatic handoff'&quot; prints &quot;Automatic handoff: on at 60%&quot;, and &quot;hermes lithermes doctor | grep 'Automatic handoff'&quot; prints &quot;[OK] Automatic handoff: on at 60% (Hermes compacts at about 64% of the window)&quot;." /></picture></p>

The request goes out once each time usage crosses your percent, never inside a tool call and never to helper agents. LitHermes saves only your switch and last percent, in `~/.hermes/lithermes/auto-handoff.json`, so the choice follows you from project to project. The handoff itself is the usual `HANDOFF.md` (or `.handoff/HANDOFF.md`) in your project.

## The quiet save before compaction

Separately from the request above, LitHermes keeps a small save of its own, and this one is on unless you turn it off. A plugin cannot act inside Hermes' compaction, so it saves a little earlier: when a turn ends with the context at 40% of the window or more, LitHermes writes `.hermes/lithermes/handoff/auto-<session>.md` in your project from what it already holds (the open start-work plan with its current row, the litgoal card, and your last request and the last reply). No model call is involved, and the file is redacted and bounded. After Hermes compacts, the first message carries a short digest of that file once, so the model knows where the work stood.

- `/lit-handoff auto save off` turns it off, and `/lit-handoff auto save on` turns it back on. `/lit-handoff auto status` shows which.
- `LITHERMES_HANDOFF_SAVE=0` (or `1`) sets the same from the environment and wins over the command.
- Helper agents and cron runs never save. A compaction before any turn reached 40% has nothing to load.
