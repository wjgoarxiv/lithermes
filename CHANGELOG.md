# Changelog

All notable changes to LitHermes are documented here. Older entries are kept as
neutral summaries so release history remains useful without carrying retired
identity or source-provenance tokens in tracked files.

## [1.1.30] - 2027-01-02

- In WSL the list of chats now also goes into Tern for Windows. That program draws the WSL tabs but loads only the plugins of Windows, so the list never showed there, and a chat in WSL did not learn which pane it is in. Now one yes puts it into both, and an update brings it to those who already have the list. Open a new WSL tab to see it. `lithermes tern`, `lithermes tern off` and an uninstall cover both places.

## [1.1.29] - 2027-01-01

- Steps you approve with `lit approve` or `lit approve x` now run through Hermes' own terminal. Hermes' blocked commands, your deny rules, its approval prompt and your terminal backend hold for them, so Hermes may ask once more before a dangerous one. The model starts them with one new tool, `lithermes_run_approved`; a step Hermes refuses stays in the list with its reason. The check that ends a plan, and a goal's check, run the same way.
- `hermes lithermes goal native-worker` only prints the command for a separate session. `--execute`, `--mode` and `--name` are gone.
- The ten skill stubs install from the exact LitHermes version they ship with, and that version installs from one fixed commit of wjgoarxiv-skills. Newer skill editions therefore come with a newer LitHermes.
- A `/start-work` run in `hermes chat` works again on Hermes versions that keep chats in one shared background process. There, an asking run refused every terminal command as "a secret, host settings file or real host home", because it took the process's folder for the project's.
- `public-read` connects to the same address it checked, through Hermes' own safe URL client.
- On Hermes versions that no longer ship PyYAML, LitHermes reads your Hermes settings again: the automatic handoff compares with Hermes' own compaction point and sees your `allow_gateway_injection`, and the output style and `doctor`'s model check work.

## [1.1.28] - 2027-01-01

- The list in Tern's sidebar now also shows chats in Tern's second and later windows. Their panes have long numbers, which LitHermes did not take.

## [1.1.27] - 2027-01-01

- When Hermes asks you something with its own question prompt, the list in Tern's sidebar now shows that question. Before, it only said `waits for your answer`. This needs a chat with a lit goal, like the other questions in the list; an approval still reads `waits for your answer`.

## [1.1.26] - 2027-01-01

- The map row under a reply now says how many open rows of the plan are marked `BLOCKED:` or `IMPOSSIBLE:`, beside the count: `WORK ▱▱▱▱▱▱▱ 3/22 · 18 blocked`. Before, such a run looked as if it had hardly begun. Where the terminal is too narrow for the longer row, it reads as before.
- In the Tern terminal the sidebar can now show your `hermes --tui` chats as a list: first those that wait for you, with their question, then those that stopped or finished, then those that work. A press goes to the chat, and `Next chat that needs me` in Tern's command palette goes to the next one. An install or update in a terminal asks once where it finds Tern, and No is the default. `lithermes tern on` and `lithermes tern off` put the list in and take it out. It works for `hermes --tui` in Tern on this computer; the classic CLI, the desktop app, the web dashboard and phones do not have it.
- The card in `hermes --tui` now says one of the fire words of the LIT skins, such as `KINDLING ●`, where it said only `WORK ●`: while the model works and no stage is active. Stages, helpers, questions, `DONE` and faults read as before, and the card keeps its size. `lithermes config cardWords off` brings `WORK ●` back, and an update keeps your choice.

## [1.1.25] - 2026-12-30

- A session now stays with the project folder it started in, also when Hermes does not tell LitHermes which folder that is. Before, a `cd` into another project in such a session moved it there: the goal and the automatic handoff were written into the other project, and after a compaction the handoff you had was refused. A session started in your home folder still works in the project you enter.

## [1.1.24] - 2026-12-29

- The summary Hermes writes when it compacts a long conversation can no longer start a LitHermes workflow. When that summary reached LitHermes as if you had typed it, a line such as "BUILD the layout page" in it could pick a skill by itself. Now only the words behind the summary's end marker count as yours, and a task Hermes repeats there is not taken as a new request. Thanks to the user who reported it (issue 8).
- `go` counts as your answer only when it is the whole message.

## [1.1.23] - 2026-12-28

- `lit now` now finds the question the assistant closed with, also in bold or italics (`**Shall I push it?**`), and says that session waits for you. Before, it only looked at your own last message: your question counted as one you had to answer, and the assistant's was missed. The skill check at the end of a turn lets such a question pass too.

## [1.1.22] - 2026-12-28

- `lit now` in a new session no longer names a question from days ago as the one thing to do. After a day without an answer the question moves to the "next waiting" line with its age, and its session no longer counts as waiting or as another one at work. For a fresh question the card now shows the question itself, also when it stands at the end of a long text.

## [1.1.21] - 2026-12-27

- On Windows, when a step you approved or the check that ends a run takes too long and is stopped, everything it started is stopped too. Before, a program started through `npm test` or `bash` in Git for Windows could go on running after the answer said "timed out", and the answer came seconds late.

## [1.1.20] - 2026-12-27

- On Windows, `/start-work <plan> --worktree C:\x\y` works. The backslashes were dropped, so no run could start with that option.
- On Windows, a run without questions now reads a script the run wrote also when it carries a known program's name (`bin/npm`), when `PATH` leads to it by name, and when it is called by its whole path in any spelling, Git Bash's `/c/...` included. Before, a push or publish inside such a script could pass there.
- A run without questions no longer refuses harmless commands such as `own/make all` as "outside the project" when the project's folder name holds a space or `~`, such as `my app`.
- A run without questions now also reads a script the run wrote when a `cd` before it does not last, such as `(cd src); own/ship`, and when the same command gives it a new path with `ln`, or by copying or moving its folder. Before, a push or publish inside it could pass.
- On Windows, the check that ends a run now works when it is `npm test` or another npm, pnpm or yarn script. Before, it could not start there, so a finished run stayed open.
- On Windows, a step you approved with `lit approve` or `lit approve x` now runs in the `sh` that comes with Git for Windows, as the guard read it. Before, `cmd.exe` ran it and could read it differently: in `echo 'a & b'` it also started `b`. Without Git for Windows the step stays on the list, and the answer says why.
- On Windows with some Node versions (seen on 22.15), installing again, updating and `uninstall` work: they can read the record of what was installed. Before, they stopped with "Replaced install manifest", because that Node describes one file in two ways. The update check keeps its result there too.

## [1.1.19] - 2026-12-26

- `lit plan` now asks what a new command that writes, replaces or deletes could destroy, including the program's own data file when it is given as the target, and the plan has a check that tries it. Plan review sends a plan back when this is missing. A backup or an option you did not ask for is offered to you, not planned.
- `lit review` now says what its severity levels mean, and all five review lanes use the same four. Lost user data is always the highest one. A problem you or the author already knew about stays on the list at its full severity, marked `known`, until the code prevents it or you say to leave it.
- `lit now` and `lit adhd` are now the same thing, and so are `lit rewind`, `lit 지금`, `lit 현황`, the new `lit 어디까지` and their slash commands. In a session with work you get where it stands and what you do now; in a new session, the six-line card of your recent sessions. `lit now detail` (or `자세히`) opens the full board from any session, and `--here`, `--since` or `--max` opens the card. Anything else after the word makes it an ordinary task, so `lit adhd fix the login bug` now fixes the bug. Without a language in your message, the card uses the one you are answered in; it used to be Korean.
- `lit recap` and `/lit-recap` are gone, with the map they drew. Type `lit now` instead of `lit recap`.
- The security audit counts a threat as accepted only when you said so. A risk Hermes would tolerate stays open and is listed for you.
- When the computer's clock is set back during a run without questions, the guard no longer takes a script the run has just written for an old one: from then on it reads every script the run starts. Before, a `git push` inside such a script could pass.
- The restore point a run takes at its start stays when older ones carry a later time, from a clock that ran ahead and was put right. Before, with five such older ones, the new one was deleted at once and the run still said it had one.
- A run without questions no longer refuses a command only because one of its steps lists or reads something outside the project (`npm test; ls ..`). It still refuses when another step could use the names from that list, and secret files stay closed.
- A run without questions refuses to read outside the project after a command points `PATH` at a folder the run can fill (`PATH=$PWD/bin:$PATH ls ~/notes`), since `ls` may then be the run's own program. Folders of the system, of tool installers and `node_modules/.bin` stay fine.
- In a run without questions, a script the run wrote is read before it runs when `PATH` or `hash` leads to it by name (`PATH=$PWD/bin:$PATH ship`), as it is when called by its path. A push or publish inside it stops the command. The same goes for one inside `$(…)`.
- A script the run wrote is also read when it carries the name of a known program and is called by its path (`bin/npm test`, `bin/git status`). It used to be taken for the real program. The lines that `printf` writes into a script are read as lines.
- A run without questions no longer stops `export PATH="/opt/homebrew/bin:$PATH"; npm test`. Setting PATH to program folders writes to none of them.
- An inline script (`python3 -c`, or a script typed after `<<`) can no longer write outside the project through a path kept in a variable, such as `p='/other/a.md'; open(p, 'w')`.
- `node $PWD/x.mjs` is read like `node ./x.mjs`: it runs when the script is harmless and stops when the script pushes or publishes.

## [1.1.18] - 2026-12-25

- `lit now` (or `lit 지금`, `lit 현황`, `/lit-now`) says where this session stands: the stages, what is happening, and what you have to do, which may be nothing. In a new session it shows the `lit adhd` card of your recent sessions instead. A plain question such as "What should I do now?" or "현재 상황은?" gets the same answer without `lit`, when it is the whole message. It only reads: running work goes on, and a question waiting for your answer stays open. `lit adhd` and `lit recap` work as before.

## [1.1.17] - 2026-12-25

- A run without questions is stopped less often by mistake. Writing or editing text that mentions `git push` is no push, a name set to a plain value is read as that value, and a Node or Python script the run wrote is judged by the programs it starts. What was refused for a reason stays refused, and several ways around the guard that used to work are now refused too.
- A project over 500 MB or 50,000 files now gets a restore point: it leaves out the largest folders. The run names them at the start and in the report, because changes in there cannot be undone, and it refuses to delete them whole.
- `hermes lithermes restore` deletes nothing. What it replaces or removes is moved to `.hermes/lithermes/restored-over/` and named. It writes only the files that differ, byte for byte, and `--exact` leaves files older than the restore point alone. Before, `--exact` could remove saved files in folders with Korean names on a Mac.
- In an asking run, a shown list of only `git push` and `git tag` steps still counts after 30 minutes when nothing they send has changed. A step whose file changed after it parked is shown once more and then runs. A held step and a plain `git fetch` or `npm view` no longer keep a finished run open.

## [1.1.16] - 2026-12-23

- The extension pack now includes seven 3D scenes skills (`3d-director`, `3d-build`, `3d-lookdev`, `3d-assets`, `3d-web`, `3d-review`, `3d-plant`): 17 skills in seven families. `extensions list`, `install` (one id, `--family 3dscenes` or `--all`), `update`, `remove` and `check` know them. They have no same-name stub and add no text, route or suggestion to a session, so a person reaches them from the pack question at the end of `install` or from the command. A person who has the ten and never said no is offered the missing seven once; a no stays a no. Rendering needs Blender, which the pack does not install.
- `extensions install` pulls the cached shelf first when it lacks an id you named, so a clone made before the 3D editions no longer stops the install. A dry run says the id is not in the cached copy yet and does not fetch.
- `install --agent` and the install prompts in `docs/install.md` and `docs/install.ko.md` ask the agent's user about the extension pack, with No as the default. Only an explicit yes, after the install finished, runs `npx --yes --package @litfamily/lithermes@latest -- lithermes extensions install --all --yes`. The product's own `--yes` is still not consent.

## [1.1.15] - 2026-12-23

- `install` stops when the copy that runs is older than the installed LitHermes, says so and changes nothing. Before, `npx` could pick an old global copy and put it over a newer install. `--allow-downgrade` installs the older one on purpose.

## [1.1.14] - 2026-12-23

- `doctor` no longer reports an unexpected file when it runs at the moment Hermes writes Python cache files into the plugin folder.
- Notes saved by several sessions or lanes at the same moment all succeed. Before, a note could be refused with `durable-write-failed` while another one was being saved.

## [1.1.13] - 2026-12-22

- A plugin test no longer fails by chance when the temporary folder's random name holds the letters it looks for.
- A step you approve with `lit approve` or `lit approve x` runs once at most: it leaves the list before it runs, and nothing runs when the run's state cannot be saved. An answer that could not be saved says so.
- A step whose output is not plain text, or that cannot be checked or started, no longer loses the other parked steps. A step the answer's time did not reach stays parked as it was, instead of being held as timed out.

## [1.1.12] - 2026-12-22

- A parked step that timed out on an earlier answer is held with that reason instead of running again, and the steps after it still run.
- A finished run whose `## Done when` check timed out at the stop says so once. At the next stop in the same state the run closes and asks you to run the check yourself, so it no longer stays open.

## [1.1.11] - 2026-12-21

- Round ends come by default. `install` and `update` add the pinned icon font on macOS and Linux with no question, only where no icon font is here (Windows is unchanged). A failed or offline download is one line and the install still exits 0. A session that starts with no icon font here begins one detached font install, at most once a day, on a 60 second clock and with a throttle file in the state folder, and the session start never waits for it.
- Auto is the only choice for the ends. A `square` or `round` saved by an earlier release is read as auto. `install --glyphs round|square`, `hud caps` and the `glyphs` config key are gone; `--glyphs auto` and `--round` are still accepted and say nothing. `LITHERMES_HUD_GLYPHS=square` stays as the one escape, and `round`, `nerd` and `basic` are no longer words of it.
- Gauges are drawn as their cells, with no brackets, and never with cap glyphs when the rule finds no font.
- The `ROUND_ENDS:` line, doctor, the help, the agent install guide and the docs describe the new default: `shown` is gone, and no line asks for a choice.

## [1.1.10] - 2026-12-20

- A route word counts only as a word of its own. `lit review.md is wrong`, `lit plan/x.md` or `review-work.md` no longer pick review or plan, and `lit continue <path>` keeps the path as its argument. `recap-oc2` and `lit.md` pick no route either. A slash token such as `lit review/tidy this` keeps its route, and Korean text or more dots after a full stop (`lit review.고쳐줘`, `lit... fix this`) never join the word to a name.
- `lit adhd recap en`, `ko`, `english`, `korean`, `영어로`, `한국어로` (and `--ko`) pick the recap language instead of being read as a session id. A real session id still opens that session, alone or together with a language.
- A start-work run whose plan is fully ticked, left open when the host was killed, now gives way to the next plan: it is recorded as finished and the new run says so, and that its `Done when` check was not run at that moment. A run with an open row, a parked step, a helper at work or a failed or timed-out check stays live, and a plan that cannot be read never blocks a new start.
- `hermes lithermes goal propose --loop --check "<cmd>"` runs nothing from your project before your `yes`, like the plan form, and its question no longer says the check was run. The model runs its own failing check as ordinary work, and asks no goal question when the work is already finished.
- The TUI card of a finished goal no longer keeps the stage count of the run that ended, so the card and the reply row both read done.
- `lithermes doctor` no longer advises installing a version that is not newer than the installed one.

## [1.1.9] - 2026-12-20

- `lit crucible` works on a plan you already have. Before the start it is a premortem: the likely causes of failure, each tied to a plan row, where the run would wait for you, and the signs that mean stop. While work is under way it answers `CONTINUE`, `FIX` or `STOP`, judged by a fresh read-only `delegate_task` child. With no plan it makes the planning packet as before, and with several open plans it asks which one (`lit crucible plans/<name>.md` names it). Neither check is a lit-plan turn, so no plan file is asked for and a running start-work stays bound.
- The start-work autopilot offers that check once per row, with the second nudge for a row that did not move. `lit-plan` mentions it under a long plan, or one that pushes, publishes, migrates or deletes.
- The install dial now recommends 40% for the automatic handoff, down from 80%, when Hermes' own compaction point is unknown or high. A lower point still lowers it, a saved percent still wins, and the feature stays off until you choose.

## [1.1.8] - 2026-12-20

- **Only a bare count launches an ultra-brainstorm.** The launch reply must be one number, alone or with the option's own label words (`100`, `40 agents`, `300명 (Recommended)`). A reply that opens with a refusal stops the run even when it names a number (`No, not 100 agents`), and a number inside a sentence (`100 is too many`) asks again.
- **Proposing a plan goal runs nothing from your project.** `hermes lithermes goal propose` builds and lints the condition and refuses a plan with no open row, but starts no check, script or command until you answer. After your `yes goal` the check runs at turn end, as before.

## [1.1.7] - 2026-12-20

- **Fire words while Hermes thinks.** The LIT skins now pick from 32 fire words (igniting, kindling, stoking, fanning the flames and more) next to the words for planning, verifying and reviewing. Skins from earlier releases get them on the next install or update, and a skin whose words you changed keeps yours. The classic Hermes screen reads them; its newer TUI draws its own fixed words.
- **Choose the automatic handoff percent at install.** `lithermes install` asks once, on a dial from off to 99 (left and right move by 5, up and down by 1, digits type a number, `o` turns it off). It starts at the percent in force, so Enter changes nothing. The dial says that Hermes cannot be told to compact and warns when your percent is at or above the point where Hermes compacts on its own. `--auto-handoff <percent|off>` answers it from a script. The answer lands in the saved setting that `lit-handoff auto`, the hooks, the HUD, `lithermes config autoHandoff` and doctor already read, so it holds in every project of the profile. `--yes`, `--json`, `--dry-run`, CI and a pipe never ask and never change it.
- **A new demo film.** Both READMEs play a new 20-second loop: the criterion is written down first, the test fails and then passes, and `/litgoal` prints the finished goal card.

## [1.1.6] - 2026-12-19

- **`lit adhd recap` leaves finished work behind.** A closed plan no longer sets the north star, and a finished goal no longer counts as an open roadmap row. The "Running now" box names the helper agents that the next step waits for. The Korean next step for a plan that has not started now reads naturally, and the footer lists the terminal multiplexer as unread only when you run inside it.
- **`lithermes update --yes`.** The flag is accepted for scripts: the update asks nothing and leaves the extension pack out.
- **A shorter README.** The first page keeps the install, the first request, the real screens and the extensions. Everything else moved to the new [reference](./docs/reference.md) and to the docs pages that already covered it. The goal card, install, doctor and update-notice pictures are redrawn from 1.1.5, and the pages now say that Hermes asks once and installs a missing extension itself.

## [1.1.5] - 2026-12-19

- **`lit adhd recap` draws a journey map.** One screen answers "where have we got to". It shows the plans that finished, in date order, on one route that ends at the north star, with a `k/n` bar for each plan. Under the route sit what runs now, what waits on you (unpushed commits of the worktrees your HANDOFF names, parked steps, HANDOFF questions, cancelled runs), how far you are from the north star, and one next step in a heavy frame. Every number comes from a record: a plan's checked rows, the `HANDOFF.md` lane table, the north-star table of a plan. A bar with no measuring row stays unknown instead of being guessed. The map reads only and writes no file.
- **Terminal, chat, ASCII.** `node scripts/adhd.mjs --recap` prints it at 100 columns and a vertical route below that, in the LIT colours on a terminal that allows them (truecolor, or 256 colours, and none with `NO_COLOR`). `--format md` prints markdown for a chat reply, `--glyphs ascii` or a non-UTF-8 locale prints ASCII of the same width, `--lang ko|en` picks the labels, and a plan's `Summary-ko:` line is its Korean name. A plan marked `Status: dropped` no longer counts as open work. `lit adhd recap` in chat runs the collector once and prints its output exactly; `--brief` and a session id keep the digest views.
- **Wide emoji count as two columns.** The width counter now treats ⏳, ✅ and ⭐ as the two columns a terminal draws, so rows holding them no longer run one column past the frame.
- **The version shows on the LIT card.** The head pill of the LIT card and the top edge of the TUI widget name the plugin version this process loaded (`🔥 LIT v1.1.5`), and the slash card uses the same loaded version. A missing or odd version falls back to the plain pill.
- **Test results that quote `lit` no longer start a workflow.** A line that begins with `lit` after a quote mark or a list marker, or carries a result arrow, is a report of a prompt and not a request. The first line of your message still routes, and `lit` in the middle of a sentence still routes.
- **A `WAITING-ON-USER` reply ends the continuation.** While a plan row is blocked or a step is parked, a reply that says `WAITING-ON-USER` now stops the automatic "keep going" instead of being nudged again.

## [1.1.4] - 2026-12-19

- **Extensions install from one y/N answer.** When a task needs one of the ten extensions (documents, decks, figures, diagrams, motion, README studio, interface work), the agent now asks once and installs it when you say yes. At a terminal, `lithermes extensions install`, `update` and `remove` ask `Install now? [y/N]` instead of printing a dry run you have to repeat with `--yes`. At the end of an interactive `lithermes install`, the installer offers the extension pack once and remembers a No, so it does not ask again. The manual lines stay in the stubs as the fallback, and without a terminal every write verb is still a dry run unless `--yes` is given.

## [1.1.3] - 2026-12-18

- **A worktree checked out during a run no longer blocks its own scripts.** start-work used to treat a tracked script as "written by this run" whenever its file time was newer than the run start, even when git already held exactly that text. A tracked script whose exact text git stored before the run is now left alone. An edited or untracked script still counts as written by the run.
- **`git add <folder>` on the charter branch is checked file by file.** The folder is expanded to the files git would add. The add is refused when the folder holds a credential file (an env file, `.npmrc`, a key, a credentials file and the like) and otherwise each file goes through the same checks as a named file. `git add .` is unchanged.
- **A `BLOCKED:` note after a finished sentence now marks the row.** A note under a plan row that follows a finished sentence, or starts after `- `, marks the row as blocked. The same goes for `IMPOSSIBLE:`. A marker inside a code span or in the middle of a sentence is still ignored.

## [1.1.2] - 2026-12-17

- **Goal checks no longer see your provider keys.** The check command of a goal (its dry run when the goal is proposed, and its run once every plan row is ticked) used to start with the whole Hermes environment. It now gets the same short allowlist as every other process LitHermes starts: `PATH`, `HOME`, the user, shell, terminal and locale settings, the temp and XDG folders and the Hermes home, and nothing shaped like a key, token or password. A check that needs another variable should set it in its own script.
- **Refusal text describes what it refuses.** The start-work and litwork skills and two refusal messages now describe the home credential folders, environment printers, dotenv files and run-as-root commands they refuse instead of spelling out each path or command. The guards refuse exactly what they refused before.

## [1.1.1] - 2026-12-17

- **The ctx readout follows automatic handoff.** With `lit-handoff auto on <N>`, the card's ctx percent and gauge turn yellow from N-10 and red from N. With it off, nothing changes.
- **A narrow card keeps ctx.** When the card is too narrow for both, the handoff badge still gives way first, and a test now holds that order.
- **The handoff mark shows again.** The card read a field that does not exist, so its handoff mark never appeared. An off switch with a bad percent no longer shows a warning mark.

## [1.1.0] - 2026-12-16

LitHermes 1.1.0 asks you less and does more on its own. The biggest changes come first, and the lists after them hold the rest.

- **A plan runs without asking.** A `/start-work` run you start yourself, or `yes` or `go` to the question `lit plan` ends with, saves a copy of your project, runs every local step and skips only the steps it must never take for you: a push, tag, publish, version bump, history rewrite, a commit outside the plan's charter, secrets and settings files, writes outside the project, a download piped into a shell and `sudo`. One report at the end lists the rows done, the rows that could not be, the skipped steps as commands you can run yourself and the way back. `hermes lithermes config autonomy ask` brings back the run that parks those steps and asks once at the end.
- **A restore point.** The saved copy is the way back. `hermes lithermes restore <run id>` writes the saved files back, and `--exact` also removes the files the run made.
- **Skills arrive with their key steps.** A `lit` prompt puts the key steps of seven skills straight into the turn and asks for one `Skills:` line that names what the model will follow. The model no longer has to find the skill file first.
- **Helpers when the task needs them.** A whole-repository read gets one read-only helper, work across named packages gets one helper each in its own worktree, a risky change gets a fresh reviewer with a limit of about five minutes, and a batch of dozens of items is asked about first. Small and tightly coupled tasks stay with the model.
- **Quiet without `lit`.** A prompt without the word starts no workflow, loads no skill steps and calls no helpers. A plain request to plot data or draw a diagram can still carry one short note that offers a skill you have installed. An extension you have not installed is no longer offered.
- **Lighter always-on text.** The rules and skill descriptions Hermes reads on every turn are shorter, and the detail opens only when a route needs it.
- **Steadier after a compaction.** The rules come back after every compaction, and the run can pick up where it stopped.
- **One place for settings.** `hermes lithermes config` lists every setting with its choices and changes any of them. The installer's `lithermes config` reads and writes the same files.
- **The app.** Hermes Desktop has no separate edition. The same plugin draws the terminal card and the desktop goal pane. The pane now also shows helper lanes and gates, and its look follows the `look` setting. It has not been tried in the live app, so treat it as untested.

### Added

- Zero-touch start-work. Before the first row, the run saves the project in a private git store, `.hermes/lithermes/snapshots.git`, without touching your own git. It leaves out `.git`, the state folder, `node_modules`, `.env*`, `*.pem`, `*.key`, `id_*` and files over 5 MB, skips a project over 500 MB or 50,000 files, and keeps the last five runs. A refused step is never parked. It is listed in the end report, and when no row can be done the run ends by itself. Without git, or when the copy cannot be made, the run says so once and asks as before.
- `hermes lithermes autonomy [zero-touch|ask]` and `config autonomy` choose the mode. The value lives in `config.json` under `lithermes/` in the Hermes home, and `LITHERMES_AUTONOMY` overrides it for one shell.
- `hermes lithermes restore <run id> [--exact]` puts the project back as it was when a run began.
- Skill cores and the `Skills:` line for `debugging`, `refactor`, `review-work`, `litresearch`, `structural-search`, `lit-humanizer` and `lit-crucible`, and the helper ladder (`single`, `explore`, `parallel`, `fan-out`, `review`) as one `Route:` line on a `lit` work prompt. `lit +viz +review <task>` names the skills yourself.
- A plan can grant folders outside the project with `Scope roots: <path> (<actions>)` lines. Typing `/start-work` approves them as written, and a changed line grants nothing until you type it again.
- Another session of the same project may read but not change a live run. Once the owning session ends or sits idle for 2 hours, `/start-work <plan> --resume` in the new session takes the run over. A live run is never taken over.
- A helper started with `delegate_task` keeps a finished run open until Hermes reports it stopped. A helper with no stop after 30 minutes is closed and named in the closing line.
- `hermes lithermes why "<prompt>"` shows the route a prompt takes, the rule that chose it, the runner-up and the skill plan, and changes nothing.
- `hermes lithermes prune` (and the whole prompt `lit prune`) reports the text Hermes loads every session (`AGENTS.md`, `.cursorrules`, `SOUL.md`, memory files) and the lines a test or lint would hold better. It changes no file.
- `hermes lithermes sessions` lists this project's sessions of the last 7 days, `evidence` (and `/lit-evidence`) prints criteria, helper lanes and gates, and `start-work-next` prints the line that continues the newest open plan. All three only read.
- `hermes lithermes invite @id` (and the whole prompt `lit invite @id`) records who invited you, on this machine only. Nothing is sent.
- `hermes lithermes public-read <url>` and the `lithermes_public_read` tool read one public page with no cookie or credential, follow at most 5 redirects, re-check private addresses at every hop and answer with a verdict: strong, auth-required, not-found, rate-limited, blocked or fetch-error.
- `hermes lithermes workflow-check` reports whether this Hermes has native `/goal`, `delegate_task` and the `pre_verify` hook, and `workflow-stage <family> <stage>` moves a row of the workflow map. `workflow-check` only reads. `workflow-stage` writes one small per-session record that the workflow map draws from.
- `hermes lithermes agent-file project` writes a marked LitHermes block into the project's `AGENTS.md` (`lit-init` runs it), and `config agentFile on` does the same for an existing profile `SOUL.md`. LitHermes never creates that file, never edits the text around its block and refuses a link.
- Settings beside `autonomy`: `receiptGate` (`off`, `shadow` by default, `enforce`), `verifyNudge`, `mark` (`on`, `meta`, `off`), `look`, `glyphs`, `notice`, `autoHandoff`, `club`, `agentFile`, `autoUpdate`, `permissionMode` and `bell`. A wrong key or value changes nothing and exits 64, and a value you set survives an uninstall.
- Turn-end checks: with `receiptGate`, a lit-loop, litwork or start-work turn that changed code must show a passing check after the change (a warning in `shadow`, a hold of at most two in `enforce`); a turn that edits a page the browser renders runs the interface probe or ends with one `Interface limitation: <why>` line; the whole-line comments an edit added go to comment-checker; a lit-plan turn may end on an interview question.
- litgoal keeps the turn going while criteria are open, up to 8 holds or 30 minutes per goal, and `pause` or `멈춰` lets the turn end. `hermes lithermes goal unknown add|resolve|list` keeps the open questions (an open critical one blocks completion), and `goal native-worker --condition "<line>"` prints the `hermes -z "/goal ..."` command, or starts it with `--execute`.
- `hermes lithermes plan scaffold <slug>` writes a plan draft once and `--reset` keeps hand edits unless `--force`. `plan check` now also checks the `## Orchestration` section. `/start-work` with no plan name starts the only open plan, lists several and starts none, and the first prompt of a session names the newest open plan.
- `lit workflow` and `lit ultracode` propose a Kanban workflow and ask before creating anything.
- `/autoconference`, `/autoresearch`, `/lit-brainstorm`, `/lit-comprehend`, `/lit-init` (also `/init-deep`), `/litresearch` and `/wikify` are slash commands now. Each hands the brief to the registered skill.
- The card and the desktop pane show the model and its real context window, the context percent, the branch, turn weight and cache rate when Hermes reports them, parked steps, a helper quiet for 10 minutes, other sessions of the project, a handoff mark and a `restart to <version>` chip when a newer install is on disk. `LITHERMES_HUD_COLOR_DEPTH` forces `plain`, `16`, `256` or `truecolor`.
- Installer: `lithermes update` asks npm now and installs the newest version with your saved choices; `install --permission-mode safe|balanced|yolo` stores your pick and prints the Hermes line for it; `lithermes path` prints the installed plugin folder; `lithermes run -- <args>` starts `hermes`; `extensions prune-versions` explains that Hermes keeps one copy of each extension; `--dry-run` takes `=true`, `=1` and `=yes`; install and update stop with `INSTALL_OWNERSHIP_CONFLICT` and change nothing when files in the plugin folder were edited by hand; `doctor` prints an `OFFICIAL_BUILD` line; a global npm install prints the install line and sets nothing up.
- Litgoal session folders unused for 7 days move to `.hermes/lithermes/litgoal/archive/sessions/` at session start, and the state folder carries its own `.gitignore`. Nothing is deleted.
- `lit-humanizer` ships briefs for its five Korean prose lanes in `references/prose-lane-briefs.md`.

### Changed

- The `/start-work` guard reads Bash by what a command does. Quoted dollar text, reader globs, flat reader loops, a `cd` joined by `&&` and new-path `touch`, `mkdir`, `cp` and `mv` inside the run's grants now run without asking and are logged as unasked; tier X, secrets and host homes still stop. A script path is judged at its real path, so `bash link/../x.sh` through a symlinked folder is checked where the shell will run it.
- A run now runs project checks and scripts itself. `npm --prefix <folder>` (both spellings) is judged as that folder's own npm call when the folder is a plain folder inside the project with its own `package.json`; suffixed check scripts (`run test:python`, `run check:lock`) and `run pack:dry` run, while `:fix`, `:write`, `:update` and `:sync` scripts still park. A bare `bash|sh|zsh <script file>` inside the project runs like `node <script>`. Every park reply and the start-work skill say: write a script and run it with node; never ask the user to type a step you can run.
- `go` answers the plan approval question the way `yes` does, from the same record and start path, within 2 hours, also from a nested folder or after compaction; it never takes the goal, a refused start keeps the question, and `go` with nothing waiting names the plan to start. A run started by `yes` is tied to its session. `lit approve` runs nothing and redraws the list when a step was parked after the shown one, and drops a step whose named file changed since parking; with no run open, `lit approve`, `lit approve x` and `lit deny` each say nothing is parked. `lit deny` counts what it cleared. `lit cancel` finds runs from a nested folder, the folders above or another session, clears the inbox, retires the accepted goal, answers busy after a short wait and says in one line what it closed or where it looked.
- Routing: a code task (source files, calls, `npm test`, `bug #N`) takes the Word note only when it names a Word or docx file. A quoted "lit" used as a modifier in Korean prose no longer activates the loop, while ordinary requests such as "lit 남은거 해줘" route again: the product-talk filter now uses a closed list of "applied / switched on" verbs. Without `lit`, an interface route needs the page word next to its build verb (or design wording), says it was guessed from wording, and the UI handoff may finish with a one-line limitation when the probe cannot run. The file-name check for code tasks runs in linear time, so a pasted minified line or a long dotted token no longer costs quadratic time on every routed prompt.
- The card pill takes the Tokyo Night gradient with tone-on-tone letters, cards carry no version and skill chips no bolt, and the installer palette moves to Tokyo Night. The guide and litgoal text are lighter.
- Two clauses the context diet had dropped are back: lit-plan names the `post_tool_call` hook as the writer of the start-plan record, and start-work says a step of the other tier parked after the list was shown waits for the next list.
- The model picker offers `gpt-6.3-astra` with `low`, `medium`, `high`, `xhigh` and `max` (its model page lists no `ultra`), and `gpt-6.2-sol` with those five and `ultra`. A new install, or an explicit `--reconfigure-model` reset, now sets the lead route to `gpt-6.3-astra` · `xhigh`, and the coding-lead alternative row is `gpt-6.2-sol` · `xhigh`. Helpers stay on `gpt-6-luna` · `max`, since GPT-6.2 and GPT-6.3 have no Luna.
- `gpt-6.2-astra`, `gpt-6-astra`, `gpt-6.1-sol` and `gpt-6-sol` stay selectable as previous-generation routes with all six efforts. Ordinary install and update keep a config that names one of them as it is, and model diagnostics still count it as an approved route.
- The Astra checks (each model's own effort range, and no `temperature`, `top_p` or `top_logprobs` on a managed Astra route) apply to `gpt-6.3-astra`, `gpt-6.2-astra` and `gpt-6-astra` alike, in the installer and in the plugin's diagnostics.
- A plain request that clearly fits a skill still gets a short offer, but only for a skill this profile has installed, and the model decides.
- A refused tool call opens with `Not a crash: LitHermes stopped this call on purpose.`
- The park ping is on by default in a bounded `lit-loop` run as well, and one switch turns both pings off: `/lit-loop ping off` or `LITHERMES_PARK_PING=0`.

### Fixed

- A `lit` run no longer writes a check script just to have a goal, and a read-only request gets no goal question.
- When a check command cannot become a goal, the refusal names commands that can and says to go on without a goal.
- The reviewer a risky `lit` task asks for gets a limit in its brief: about five minutes, the likeliest failures first, no exhaustive sweeps.
- The end-of-turn skill check no longer asks for a skill whose steps were already in the plan and which the first-write reminder named. It made the model load the whole skill after the work was finished. A skill that has to be loaded is still asked for once.
- Automatic handoff measures against the context window Hermes reports with each call, the one the status card shows. It used its own lookup before, so the two could disagree and the handoff could miss your percent. The lookup remains for hosts that report no window.
- The project rules and the baseline rules come back after every context compaction, once each. Before, only the first compaction of a session brought them back. A log line or file that merely quotes a compaction message no longer counts as one.
- `lit refactor`, `lit debug`, `lit-burnoff`, `lit-commit`, `structural-search`, `lit-comprehend`, `comment-checker`, `rules`, `lsp`, `lsp-setup`, `lit-crucible`, `lit-init` and a natural `start work` point at their skill and keep your request in view. They used to paste the whole skill, which Hermes cut to its first and last lines.
- `/lit`, `/lit-loop` and `/start-work` bound the reviewer step the way their skills do: fix, re-submit at most twice, then ask you. The run message used to say "loop until unconditional approval".
- A small `lit` task that ran its own passing check, with nothing changed since, no longer ends with `⛔ LIT: not done — no goal was opened`. Without such a check the line stays, and `lit-loop` and `start-work` keep it as before.
- A zero-touch `/start-work` run lets read-only `git tag` listings and `git config --get` and `--get-all` of one named value run. Creating or deleting tags, writing config, listing all of it and reading a credential stay refused. The start-work skill now says which of its parking rules apply to a zero-touch run.
- `/lit-humanizer` no longer prints a literal `\n`, and the litgoal skill shows the `run:<id>` form that `green` evidence needs.
- A `/start-work` run asks for its charter before any git command that makes or rewrites commits: merge, cherry-pick, revert, rebase, am and pull, also inside `bash -c`. Before, only `git commit` needed it. Aborts and `--ff-only` still run.
- A run never prints a credential (`git credential`, `git var -l`, `gh auth token`), and it sees a forbidden command behind a full path, `env`, `nice`, `eval`, `xargs`, `npx` or quotes.
- Typing `pause`, `stop here`, `잠깐` or `멈춰` alone pauses a `/start-work` run, and `continue` resumes it. Before, only `lit pause` did.
- A `/start-work` hook waits at most 5 seconds for a busy run, then asks for the same call again. The wait had no limit, so it could outlast the time Hermes gives a hook.
- A run closes on every `## Done when` check the approval question accepts, such as `make test` or `npm test --silent`. It used to stay open on those.
- Typing `start work` while this session already works a plan no longer answers `BLOCKED`.
- A `yes` answers a plan or goal question only when the reply showed that question. Before, a `yes` to something else could start the plan or set the goal.
- After a compaction, a `HANDOFF.md` written in the same session is read before the automatic save. Only the automatic save was named before.
- The writing guard leaves your own words alone: it judges only wording an edit adds, not a paragraph it moved or text already there, and it no longer tells the model to rewrite them.
- Cleanup steps in `debugging`, `lit-burnoff` and `autoresearch` undo only their own edits, files and processes. They used to run `git checkout` on whole files, end every debugger by name and delete by wildcard.
- Skill and route texts no longer contradict each other or the code: review-work names one set of five lanes, litwork drops its per-command todo list, litresearch has one worker count, lit-code no longer orders a refactor of a long file you only touched, and users no longer see LitHermes' own packaging steps.
- The `Route: parallel` hint no longer fires on a plain list that starts with a word such as `users` or `search`.
- A run closes when every row is ticked and the Done-when check is one LitHermes cannot run, such as a custom script: the model is told once to run it itself, and the run says the check was not run. Before, it stayed open.
- `lit approve x` stops the later steps of the turn after a step that was dropped as stale, as it already did after a step that failed.

## [1.0.61] - 2026-12-13

- `lit-xlsx` (Excel workbooks with live formulas) joins the LitFamily extensions as a same-name stub for the `sheets` family on the `wjgoarxiv-skills` shelf. `/lit-xlsx`, a bare `lit` with spreadsheet or 엑셀 wording, the skill index, the doctor and `lithermes extensions` reach it like the other nine, and its stub gives the Hermes install lines.

## [1.0.60] - 2026-12-11

- The model picker offers `gpt-6.2-astra` and `gpt-6.2-sol`, each with `low`, `medium`, `high`, `xhigh`, `max` and `ultra`. A new install, or an explicit `--reconfigure-model` reset, now sets the lead route to `gpt-6.2-astra` · `xhigh`, and the coding-lead alternative row is `gpt-6.2-sol` · `xhigh`. Helpers stay on `gpt-6-luna` · `max`, since GPT-6.2 has only Astra and Sol.
- `gpt-6-astra`, `gpt-6.1-sol` and `gpt-6-sol` stay selectable as previous-generation routes with the same six efforts. Ordinary install and update keep a config that names one of them as it is, and model diagnostics still count it as an approved route.
- The Astra checks (effort range, and no `temperature`, `top_p` or `top_logprobs` on a managed Astra route) apply to `gpt-6.2-astra` and `gpt-6-astra` alike, in the installer and in the plugin's diagnostics.

## [1.0.59] - 2026-12-04

## [1.0.58] - 2026-12-04

- During a `/start-work` run, a read chain may carry the exit-code label `; echo "<label>:$?"` (a literal word label, `$?` the only `$`, nothing after it) after a read part; a chain with a `git ls-remote` part parks as a [B] step like the clean `&&` chain, and `lit approve` shows each label as `0`. Any other `;` or `$` still parks as before. The brief and every [B] and [X] park reply now say "Run the row's own command; do not wrap it in extra check chains.", and a parked call that reads the plan file or imports from the plugin folder is told the plan was checked when the run started. `python3 -c` stays parked.
- A typed `/start-work <plan>` now opens its run message with "Typing `/start-work <plan>` is the user's approval of that plan. Start its first open row now; do not ask for approval." and a `Plan to work:` line naming the resolved plan file; the start-work skill says the same.
- QA driver (`qa/host-qa.mjs`): the plan-start-park scenario types `continue` after each turn that ended with a parked list and no parked push, while the turn budget lasts; its verdict is unchanged.
- During a `/start-work` run, `node -v` and `node --version` run at once as reads, also when the [X] list is full (before, the full list refused them).
- During a `/start-work` run, `hermes lithermes goal propose plans/<name>.md` runs at once when the plan is a plain file under `plans/` (no link) and its `## Done when` check is absent or is itself a command the run guard lets run (an in-project `node <file>`, `node --test`, `npm test` and the like). The call writes the project's litgoal consent file and really runs that check once, time-boxed and without a shell, so a plan whose check is anything else (`node ../x.mjs`, `npm --prefix <dir> run <script>`, `make`, `bash <script>` and the like) still parks the call, and so do `goal set`, `goal clear`, `goal complete`, `--loop`, any flag, a missing plan and any path outside `plans/`. `git remote get-url` and `git remote -v` run at once as reads. A pre-push check chain that holds `git ls-remote` (with reads and plain `echo` labels) now parks as a [B] step that does not keep a finished run in wrap-up, and the park reply says to go on with the next step of the row; `lit approve` replays it without a shell. A chain with a push, a fetch or any write still parks as [X]. Before, both the helper and the chain were parked as [X] outward, so the turn ended before `git push` was tried.

## [1.0.57] - 2026-12-03

- A lit-plan turn that is about to end with `plans/<slug>.md` still the stamped template is held once and told to write the plan into the file first; if the reply goes out anyway, the next prompt carries the same line. The lit-plan command and skill now write the draft before the approval question, so a plan the user approves can be started.
- The review-work lane strip ticks a lane only when its report is PASS. A lane that failed, was blocked, died on a provider error or has not reported stays `·`, so the strip no longer shows five ticks above `REVIEW FAILED`.
- `/start-work` refuses a plan that still holds the `/lit-plan` placeholders (`<task title>`, `<deliverable>`, `<1-2 sentences>`) and names the first lines. Before, an unapproved template ran as a one-row plan called `<task title>`.
- Advice that tells you to install, rerun or pick a HUD accent (doctor, a failed install, the HUD hint) and the install, doctor, check, uninstall and HUD lines in the READMEs, the install page and the guide now run `npx --yes --package @litfamily/lithermes@latest -- lithermes ...`, so an older copy on the machine cannot write the old files back.
- A step the run parks is filed under the open row whose title names its command, not always the first open row, so `lit skip-row N` drops the right steps.
- The run's context now says a row whose step was parked stays unticked until the user answers the list, and the wrap-up list names any ticked row that still owns a parked step.
- review-work applies its payload-sync and `payload-version.json` rules only when the repository under review is LitHermes' own checkout.
- The guide names the skin colour depth and the empty session at each Hermes start as host limits. For maintainers, the real-host QA silent-no-op list also notes that no probe uses `hermes skills list`.
- The bounded-run context and the guide now say why `delegate_task` stays refused inside a bounded run.
- The Desktop pane reads the goal route every 5 s while a goal is not complete (an open gate does not slow it, so a completion shows within 5 s) and for 10 s after anything changed, and every 15 s otherwise. The route serves an unchanged session from a small cache (it still reads its files' timestamps) instead of loading the goal, the gate report and the handoff cards again. Only the idle case moves: a goal set in a quiet workspace can take up to 15 s to appear.

## [1.0.56] - 2026-12-02

- During a `/lit-loop init` bounded run, the plugin's own goal tools (`goal_set`, `goal_add_criterion`, `goal_evidence`, `goal_criterion_status`, `goal_steer`, `goal_checkpoint`, `goal_complete`, `goal_status_set`) and the reads `hermes lithermes goal status`, `goal sessions` and `goal show` now run at once. Before, that run's tool guard answered "unsupported or non-canonical mutation" to every one of them, so a review step could not record evidence or read its goal. A goal call that writes through the shell, a call with extra words, and a same-named tool outside the plugin still block.

## [1.0.55] - 2026-12-02

- For maintainers only, not packed: the real-host QA script no longer waits forever on Hermes 0.23, whose status bar shows a session clock that changes every second. A change in that clock alone no longer counts as the screen moving; any other change still does.
- `/start-work` now tells the model, in its run block and in the skill, to make a call that needs a push, tag, publish, reset, install or delete instead of writing `BLOCKED:` in its place. The guard parks the call with its command and folder, lists it for you and the run goes on. The skill no longer says a terminal push is "refused and never parked" (that is true only of a progress boundary), and the commit route says the same.
- During a `/start-work` run, `hermes lithermes goal status`, `goal sessions` and `goal show` run at once as reads. Calls that write goal state or run a check (`goal propose`, `set`, `complete`, and any with `--workspace`) still park.
- `/start-work plans/<name>.md`, the path `lit-plan` prints, now finds the plan in the project folder even when Hermes was started elsewhere.
- Review lanes use the profile's helper route (`delegation.model`), not your session's model; the guide says where to set it when the lanes fail with a 404 while your main model answers.
- The `/start-work` guard no longer runs a call at once because of how its first word is spelled: `A=/cat git push origin main`, `./cat ...` or `tools/hermes lithermes goal status` are parked like any other step (only a bare word, or a path in a system bin folder, names a reader or a runner; the own-CLI reads need the bare word `hermes`). The project's own `.venv/bin/` or `venv/bin/` tools keep running at once, for `python -m pytest`, `python -m unittest` and `pytest` only. `file -f`, `find -files0-from` and `--files0-from` / `--files-from` readers (they read names from a list) are parked, and a `touch`, `mkdir`, `cp`, `mv`, `git add` or `cd` that steps `..` out of a link is no longer treated as a project path. `/start-work` also refuses a plan path that resolves outside the project.
- A skill suggestion on a plain prompt now leaves one `skill_suggestion_offered` line (session id and skill names, never the prompt) in `lithermes/events.jsonl`, so a test or a QA run can show that the note went out.
- For maintainers: `qa/host-qa.mjs` now runs the live scenarios only on a private Hermes home given with `--hermes-home` (a folder under the system temp holding a copy of the plugin and no other plugin; the real home is refused). A run it cannot judge ends `NOT-RUN` (blocked screen, failed model turn, no assistant reply, budget, prompt never submitted; the turn still counts once Enter was pressed) and stops the later cells, never `PASS`. `suggest` reads the new event, `review-work` counts five lanes, `plan-start-park` starts the plan as `plans/<file>.md` and names D-X1 and D-X2, and `bare-lit` counts reads of the plugin's own code. `--dry` prints each rerun command with its turn budget.
- While a goal is active, a terminal call now reads the workspace's state once instead of twice: the run it records and the goal check right after it share one reading. One reading that runs out of its 2 seconds costs nothing more: the next call reads again. When two in a row run out (a very slow `git`, such as a repository on a Windows drive under WSL), LitHermes stops trying for 1 minute, then 2, 4 and at most 5 while it keeps timing out, and the first reading that works ends the wait. A run made during that wait counts as unproven, exactly as a timed-out run did before, so a goal never passes on it; re-run the tests once the wait is over.

## [1.0.54] - 2026-12-01

- The LitHumanizer detector and the pre-write guard now read a file's path from the project root down (the nearest folder above it that holds a `.git`; a `~/...` path is expanded first) when they decide whether it is an internal file. Before, a project that lived under a folder named `plans`, `evidence` or `.lit…` (for example `~/plans/app`) was silently not scanned at all; the project's own `plans/`, `evidence/`, `HANDOFF*`, `.lit*/` and `.hermes/` stay skipped, and a loose file with no `.git` above it behaves as before.
- The goal check's result line, shown once on the next turn, now goes to exactly one of several sessions that ask at the same moment. Before, two sessions in one workspace could both show it (the claim was a read followed by a delete, and on macOS a delete does not say who won); it is now one rename to a private name.
- The goal card in `hermes --tui` now reads `HERMES_LIGHT` for a light or dark background, as the classic CLI card already did, so both cards answer the same for every setting (`HERMES_LIGHT` is read before `HERMES_TUI_LIGHT`).

## [1.0.53] - 2026-12-01

- The TUI goal card and the slash card draw the same card on a terminal that announces 256 colours as on truecolor, with the nearest 256 inks. A terminal that names no depth, and Apple Terminal (light default profile) without a dark background hint, keep the plain card and the bar rows; `LITHERMES_HUD_COLOR=plain|256|truecolor` chooses the card or the plain form (the classic CLI card is drawn at that depth; in the TUI Ink picks the escapes; any other value counts as unset). Below the card's size the TUI draws one clean line (`lithermes hud card` says why); the slash card's rows are cut to the terminal with an ellipsis.
- The welcome title now reads `LitHermes on Hermes Agent v<host version>`, so the number is the host's. An installed skin that still has the first releases' per-glyph logo (a column of single glyphs in the Ink TUI) gets that logo redrawn on the next install; only that block, absent identity keys and the shipped title name change, and every line you edited stays.
- `lithermes hud card` now also says which colour the card draws in this shell and why it stays plain where it does (no UTF-8, `NO_COLOR`, a light background, a terminal that names no depth, or Apple Terminal), and how to opt in. It reads your shell's environment, which may differ from Hermes'.
- The README and guides were refreshed: a new sunset cover, a rebuilt showcase, the count of 32 core skills plus nine stubs, the suggestion tier and `install --agent` described, `lit adhd` answering in Korean unless you pass `--en`, and the park ping noted as needing ping on.
- For maintainers: `qa/host-qa.mjs` runs the seven lit scenarios and the HUD against a real Hermes and judges them from host-side proof (`--dry`, `--live`, `--hud`, `--rejudge`). It is kept out of the npm package and nothing in it runs at install or at session time.

## [1.0.52] - 2026-11-30

- Lit-plan's approval question now reads `(yes / yes goal / edit / no)`. `yes` starts the work without a goal; `yes goal` starts it and sets the goal, giving you the `/goal` lines to paste.
- A plan that hands rows to someone else must say who runs each row: a dependency matrix and an orchestration section, or the line `Orchestration: single lane`. The plan check and plan review both look for it.
- `review-plan` is a route of its own: `/review-plan <plan file>`, `lit plan review` and `lit 계획 리뷰` open a read-only plan review.
- A `lit` prompt keeps `litwork` as its base and plans every skill that fits; the old limit of three is gone. A plan is cut only past eight companions or 3000 bytes, and each cut names its reason.
- Each planned skill must be loaded or skipped with a reason before the turn ends; LitHermes reminds the model once when one is missing. A skill cut from the plan block is no longer owed.
- Text relayed from other agents or the host (teammate messages, task notifications, host notices) no longer routes, plans or suggests skills.
- Start-work: a run charter covers `cd <repo> && git add … && git commit` and `git -C <repo>`; a redirect glued to the commit message is never allowed.
- Start-work: plain reads such as `cat` and `grep` run and are never parked; the wrap-up list shows only steps an answer can run, one answer per line.
- Start-work: a run stays guarded after Hermes restarts. The session index is written under a lock, a run belongs to one session, a restart never brings back a deleted run, an unreadable state keeps the run blocked, and a call with no session id owns no run.
- Start-work: a call without a folder is judged in the stricter of the folders the shell may be in, and a `workdir` moves the folder the next call is judged in.
- Start-work: search filters that name a secret file and `git grep` over git history are refused. A search pattern such as `rg -n 'api.*key' src` is a regex, not a file name, so it still runs.
- Start-work: a run whose state cannot be read tells the model to ask you for `lit cancel`, and a session index that cannot be set aside names the file to move by hand.
- Start-work: when the session index is damaged, `lit cancel` says so if it could not set the file aside, and states that the run's own state is kept.
- The `hermes lithermes --help` text now gives both park-ping defaults: start-work pings each parked step unless `LITHERMES_PARK_PING=0`, and the `/lit-loop` ping stays off until `/lit-loop ping on` or `LITHERMES_PARK_PING=1`.
- The `hermes --tui` card: the context gauge moves at every percent, running helpers and background work stay on the card until they finish, helpers are counted once, and secrets on a background command line are masked. A card at rest now reads its files every ten seconds, so a change whose file-watch event macOS dropped (for example `lithermes hud card off`) still reaches it.
- The Ignition skin and the named themes draw the small sunset mark in the Hermes welcome banner, with a `LitHermes v<version>` line; skin files an earlier LitHermes wrote and you left unedited are redrawn, and edited ones are kept.

## [1.0.51] - 2026-11-27

- Start-work autopilot: `/start-work` runs drive themselves. Steps that need you are parked with their exact command and answered once from one wrap-up list (`lit approve`, or the exact prompt `lit approve x` for `[X]` steps); the run closes itself when every row is ticked and its `## Done when` check passes. A turn that edited code keeps going through `pre_verify`; BLOCKED: Hermes has no turn-end hook that can continue a turn without a code edit, and plugins cannot arm the native `/goal`. The park ping under the reply is on by default (`LITHERMES_PARK_PING=0` turns it off). See the guide.
- A plain prompt without `lit` that asks for a data plot or a diagram gets a short note offering `lit-scientific-visualization` or `lit-diagram-drawer`, or none; the model decides.

## [1.0.50] - 2026-11-26

- `lithermes install --agent` (or `lithermes --agent`) prints an install guide for coding agents: preview, the questions with their flags, waiting for the user's yes, install, check and what only the user can do. It writes nothing. Help, runs without a person at the terminal and the first install card point to it, and the prompts in docs/install.md and docs/install.ko.md carry the same steps.
- `install --round` adds the symbols-only Nerd Font to the user's font folder where no icon font is found (checked by SHA-256, never over an existing file, removed by uninstall while unchanged). `install --glyphs auto|round|square` saves the same choice as `hud caps`, and `LITHERMES_HUD_GLYPHS` comes before it on every surface.
- Every install and `doctor` run ends with a `ROUND_ENDS:` line: `shown`, `ready`, `check` or `square` with the reason and one fix.
- `install --yes` at a terminal no longer stops at the output style question and no longer picks the Ignition skin by itself; `--style` and `--hud` still set them.
- The receipt asks for a restart of the gateway and of every open Hermes CLI.

## [1.0.49] - 2026-11-25

- The goal card in `hermes --tui` is rebuilt: a framed card with the route and the state on its top edge, the stage map and the proof gauge, the goal, its signed runs, and context, gate and branch on the bottom edge. While a turn runs it also shows the running tool with its time, the skills the turn loaded and one row for each helper agent (a moving line while it runs, because its end is unknown; its time and tool calls when it stops). `YOUR TURN` has an amber frame, and `RUN FAILED`, `STALE RUN`, `READY` and `IDLE` have their own words. Every fact comes from Hermes hooks and the plugin's own records, and one that Hermes does not report is left out. The plain card (`NO_COLOR`, fewer colours, light background) reads as before.
- Pills, gauges, buttons and the highlighted row have round ends everywhere or square ends everywhere. A saved choice wins; then Windows Terminal, VS Code, WezTerm, Ghostty and kitty are round, SSH is square, and elsewhere an installed Nerd Font decides, by file names alone. `lithermes hud caps round|square|auto` sets it, `lithermes hud` lists it, and upgrades keep it. Before, only Windows Terminal and VS Code were round and the gauges were never.
- The classic CLI's HUD card is a framed card in the same order on a dark truecolor terminal of a known width, when Hermes runs the command in the terminal's own process. Other clients keep the bar rows, and so does Hermes 0.23, which runs slash commands in its gateway.
- The installer's cards have one layout: one blank row between blocks, every value at the same column, a title after the pill (`LIT 1/8 · Agent provider`), a gutter on both sides of each choice, three-row buttons with a lit outline, and a closing card with `Installed`, `Settings` and `Next`. A failure adds an `INSTALL STOPPED` card that names the stage. The LIT mark is centred over the cards and takes a smaller size in a short window. Questions, order, defaults, keys and what is written are the same, the window may be as short as 12 rows (14 before), and the plain output of `--yes`, `--no-spinner`, `--json`, `--dry-run`, CI, a pipe and a dumb terminal is unchanged byte for byte.
- The plugin registers Hermes' `subagent_start` hook, as an observer, for the helper rows.
- The README cover is a new loop: a terminal in the sunset look with the goal card, a pixel LITFAMILY wordmark and a striped half-sunk sun, in place of the seven robot panels. The still for reduced motion is its first frame; the packaged copies match.
- The README demo is a new silent loop of one request: the goal question, the goal card in the dock, a red and a green signed run, the open gate and DONE, with a Korean copy for the Korean page; the Hermes screen around the card is redrawn.
- `lithermes install` in a terminal asks its questions on cards: one framed card each, with a step pill (`LIT 1/8`), one sentence on what the answer does, the choices with the default marked, and the keys. Arrow keys or `j`/`k` move, the number keys jump as the old menu numbers did, `Enter` takes the highlight, and the yes/no question has two buttons that also answer to `y` and `n`. An answered card folds to one line, the install steps fold too, and one closing card lists what was installed, with warnings first. The questions, their order and their defaults are the same, Enter all the way writes the same config as before, and Ctrl+C and Ctrl+D do what they did: nothing is written before the model route is confirmed. The HUD card also lists the two TokyoNight skins, which the old prompt took only by name.
- `NO_COLOR` keeps the cards without colour and a terminal without UTF-8 gets ASCII borders. `--yes`, `--no-spinner`, `--json`, `--dry-run`, CI, a pipe, a dumb terminal and a window under 40 columns or 14 rows keep the plain prompts and output byte for byte.
- A new goal no longer shows the last goal's signed runs (`R001 ✓`), gate or next step. Run notes and `gate.json` carried no goal, so the goal card in `hermes --tui`, the classic HUD card, the Desktop pane, the gate toast and the handoff card all read the session's last verdict as the new goal's own. Each signed run now names the goal it was made for, `gate.json` names the goal it judged, and a reader ignores a verdict about another goal or one that names none. A run the goal cites as evidence is still shown. What the gate accepts as proof is unchanged.
- The install picture in the READMEs and the tour is a new capture, with the `TUI card` line the receipt gained.

## [1.0.48] - 2026-11-25

- `hermes --tui` gets a goal card. While the session has a lit goal, six rows under the prompt show the stage map, the goal, the proof, the next step and the gate, with a half-sunk sun, stars and a sea in the cells no word uses and a pink-to-blue frame. The picture moves at four frames a second while a turn runs, stands still with no timer at rest, and takes no rows when there is no goal. A goal that is completed reads `DONE ✓` until the next message, and only a completion this install recorded counts. Its state is real: the plugin writes a small record for that TUI session at the start and end of a turn (the new `on_session_end` hook also covers an interrupted one) and when the goal's files change. Without a dark truecolor terminal the card is plain text, and the sun stays away on a narrow card or beside a long line.
- `lithermes hud card on|still|off` sets it, `/lit-card` puts it away for one TUI run, and `lithermes doctor` reports it. The installer copies the widget to `tui-widgets/lit-card.mjs` in the Hermes home and replaces or removes it only while its bytes are its own; an edited, foreign or symlinked file is left alone, and nothing is written through a symlinked folder.
- On the classic CLI's truecolor HUD card the `🔥 LIT` pill now runs from orange to pink, and a still sunset stands right of the last three rows when the terminal is dark and at least 80 columns wide and no word needs the room. The lean TUI, 256-colour and plain cards are unchanged.

## [1.0.47] - 2026-11-24

- The READMEs, the npm pages, the install guide and the tour now describe what 1.0.46 changed: a request may end with `lit`, `lit-loop` or `litwork` and still gets the goal question with the words before it, and `lit continue` asks for no new goal; `install`, `doctor` and `--help` open with the synthwave LIT mark, with a plain `LIT · hermes agent` line for a pipe, a CI log or a terminal without UTF-8, and the truecolor HUD card starts with the `🔥 LIT` pill; and "When something goes wrong" explains the install lock message, when a lock left by a crashed run clears itself, and what to do if it does not. The tour no longer says `--help` prints the old banner.

## [1.0.46] - 2026-11-24

- `lithermes install`, `doctor` and `--help` open with the synthwave LIT mark, sized to the terminal with the version centred under it. A pipe, a CI log or an agent's tool call gets the plain line and the version only. On a truecolor terminal the classic CLI's HUD card shows a gradient LIT pill; the lean (TUI) and 256-colour cards keep the old bar.
- A request that ends with the activation word now gets the goal question too, with the words before it as the objective: `fix the login redirect lit`, `로그인 버튼 고쳐줘 lit`, `… litwork` and `… lit loop`. A request that ends with `lit-loop` now routes like a leading `lit-loop` (it did not route at all before). `lit continue` and `lit resume` ask no goal question, even in a fresh session, and a question such as `what does lit-loop do?` still does not route.
- An install, update or update-check lock left by a crashed process no longer blocks forever. The lock is reclaimed when its holder's pid is dead, when it has no owner record and is older than 30 seconds, or when it is older than 10 minutes even if its pid is alive again (pid reuse). A fresh lock still waits, and the install error now names the lock path and its holder.

## [1.0.45] - 2026-11-22

- Every goal question now comes with an answer guide right under it, so a first-time user can see what to type and what each answer does. `hermes lithermes goal propose` prints, after the unchanged question, a `▶ Answer:` blockquote with the goal and a table of `yes` / `edit` / `no` (or `yes` / `no` when only the work is offered, and for a lit-loop) ending in `Type the word alone.`; lit-plan and litwork tell the model to keep it under the question and write its prose in the user's language while the answer words stay English. The lit-loop question the prompt hook draws under the reply gets the same two answers as plain rows. The question lines and the accepted answers are unchanged.
- The READMEs and the npm page open with a plain pitch: LitHermes makes Hermes check its own work before it says "done" and leaves a note so the next session starts where this one stopped, followed by a short story of the same request with and without `lit`. A new "Two ways to use it" section shows the easy way (put `lit` at the start or end of a request) and the full workflow as a six-step table, from `lit brainstorm` through `/deep-interview`, `lit-crucible` or `lit plan`, `/start-work` or `/lit-loop` and `/review-work` to `/lit-handoff`.

## [1.0.44] - 2026-11-21

- A `lit`, `lit-loop` or `litwork` run with no plan can now get a goal question too. At the run's first activation, when the prompt names an objective, the project has a test command (`npm test` from `package.json` scripts, `pytest`, `cargo test` or `go test ./...`) and no goal is accepted or waiting, the prompt hook records one question and draws `Set goal for this lit-loop: /goal \`<check>\` exits 0 and this is done: <objective> [lit:<id>]? (yes / no)` under the reply through `transform_llm_output`, so it never depends on the model asking; the model's context gets one short line saying so. The hook runs no test and the objective goes through the redactor first. Without a test command, the route points the model at the new `hermes lithermes goal propose --loop --check "<cmd>" <objective>`, to run after its RED check: it runs the check once, time-boxed and without a shell, and prints `No goal set: <reason>.` and records nothing when the check already passes, cannot run or is not an allowlisted test command. Only the exact `yes` (any case) from the session that was asked counts, within 30 minutes: the hook records the intent and starts no start-work run, and Hermes' `/goal` stays yours, so acceptance comes back as `/goal <condition>` and `/goal gate add <check>` to paste. `no`, `edit` and any other reply from that session drop the question. An accepted lit-loop goal holds back the next question for 24 hours, so a finished goal never blocks the next one forever; a plan's accepted goal is retired by its own check as before. A repeat `lit`, `lit goal` and `lit plan` ask nothing, and the litwork skill says so.

## [1.0.43] - 2026-11-18

- A `lit` prompt that fits more than one skill gets a short skill plan. The route still picks one skill to lead; a `<lithermes-skill-plan>` block then names at most three, in the order the work needs them, so a deck plus a flowchart asks for both. A moved skill is offered only when it is installed in the Hermes home's `skills/`; otherwise the plan ends with one line that installs it. A risky design ask (migration, architecture, security, schema) brings `lit-crucible`, a read-only route such as a review gains no writing companion, and code spans and fences stay inert. `lit +viz +review <task>` names the skills directly and is cut out of the prompt before routing.
- New `ultra-brainstorm` skill and `/ultra-brainstorm` command, for the rare ask where missing a direction is expensive. It asks one question first, how many idea children to launch (100 recommended, 300, or a number), with a cost line from `scripts/estimate.mjs`, which reads `delegation.model`, `delegation.reasoning_effort` and `delegation.max_concurrent_children` from the Hermes config. A child's model can only be set there, so the skill shows the `hermes config set` lines for a cheap run and lets you run them. Idea children go out through `delegate_task` batches with no tools and at most five ideas each, one reducer child clusters every thirty, this session judges, and the result is saved under `.hermes/lithermes/brainstorm/<slug>/`. It never implements.
- ultra-brainstorm's cost line is now a range calibrated on this host: a `delegate_task` child keeps the parent's toolsets, so even a no-tool idea child starts with Hermes' system prompt and every tool schema, and each batch comes back as turns that replay the whole session. The old fixed average understated both, so the line now shows a range. The reply to the launch question goes to the new `scripts/launch-answer.mjs`, only on stdin from a quoted heredoc ending in `LIT_REPLY_END_9Q7`, so nothing in it is expanded by a shell; the script takes no arguments. It reads a count from a typed number or from a picked option's whole label (`100 (recommended minimum)`, `300명 (Recommended)`), asks again on `100 or 300?`, and ends the skill at once on a plain `no`. A reply holding the delimiter line is never run.
- A start-work run whose recorded plan has every row ticked now reads as finished in the recap view as well as on the adhd card, so neither offers to continue it while another plan stays open. A run record from before plans were recorded is guessed finished only when no plan in the folder has an open row.
- The adhd card counts a herdr agent as another lane only when its working folder is inside this repo; sharing a herdr workspace with an agent busy in another repo no longer holds back `go`.
- `lit adhd` is Korean unless you write `--en`, "in English" or 영어로. The hook and `/lit-adhd` now pick the language and hand the collector one exact `--lang` flag, where the skill used to tell the model to choose English for an English-looking prompt.
- A new session's first turn now finds its project folder. Hermes runs TUI sessions in one shared gateway, and that first turn reaches the plugin before the host pins the session's folder, so the plugin fell back to the gateway's own folder inside the Hermes home and stayed quiet. It now also reads the folder the host stored for the session in its own session store, read-only. A folder inside the Hermes home is still refused.
- Results that Hermes delivers back into a session (`[ASYNC DELEGATION …]` batch results and other host notices) are no longer routed as if the user had typed them. An ultra-brainstorm run used to close under the frontend route, because a batch of ideas mentioned windows and signs.
- A litgoal whose every criterion passed is no longer offered to another session as an unfinished goal to resume.
- When `lit recap` or another old word opens the recap view, the moved note is the first line of the recap, right under the LIT mark, and the first line of the slash display.
- New `lit-team` skill and `/lit-team` command: `lit team` is led by this session. It probes `delegate_task` and the delegation settings (`max_concurrent_children`, `worktree_isolation`), watches members with `delegate_task` `list`, `steer` and `stop`, and keeps a packet and a receipt beside it. The route now tells the session to write the split to `.hermes/lithermes/team/<slug>/team.md`, hand slices out through one `delegate_task` batch (herdr panes only when `HERDR_ENV=1` and herdr is on `PATH`, separate `git worktree` folders when two slices edit the same file, Hermes Kanban when you want a board), give each member its own scratch folder and a no-commit rule, tick the file as results re-enter, merge, rerun every check on the merged tree and report once with member logs filtered out.
- lit-plan ends each plan with a `## Done when` block naming one test command, and offers it as a goal. `hermes lithermes goal propose plans/<f>.md` builds `Every row in plans/<f>.md is ticked and \`<check>\` exits 0 [lit:<id>]` (500 characters at most), rejects judgment words, push or publish checks and commands outside a test-runner allowlist, and runs the check once, time-boxed and without a shell, to prove the goal is false now. The approval then asks `Approve plan, start work and set goal: /goal <condition>? (yes / edit / no)`, or `Approve plan and start work? (yes / no)` with one `No goal set: <reason>.` line when the condition was refused. Only an exact `yes` typed in the session that was asked, bound to that plan, condition and check, accepts; a `yes` from any other session starts nothing and answers `Approval not recorded for this session. Run: /start-work <plan>`. The approval and goal records live in the plugin's state under `$HERMES_HOME/lithermes/goal/`, outside the project, and lit-plan and start-work tell the model never to read or write them. The hook then starts the plan through the same path as `/start-work <plan>` and only after that accepts the goal; a refused start (bad plan structure, missing plan) sets nothing and says why in one line. Hermes' native `/goal` stays user-managed, so LitHermes never sets or clears it: an accepted goal comes back as `/goal <condition>` and `/goal gate add <check>` to paste. Once every row is ticked, `post_llm_call` runs the check as an advisory and the next turn opens with whether it held. Read-only skills carry `goal: never`, and the sentences about goal tools Hermes does not have are gone.
- `lit adhd` answers in a six-line card by default (Korean; `--en` for English): what changed since you last looked, one action with a fingerprint, the exact text to type, why and what skipping it costs, what waits next, and how much of the record was read. A versioned rule table (`adhd-verdict.hermes.v1`) picks the action from collected records only, so what a session says about itself never counts as done. A push or a parked step stays a `네 확인 필요` question, "nothing to do" needs every session and the git state read, and an action whose records moved since the last card is withdrawn by name. The "since you last looked" cursor lives under the Hermes home, outside the worktree. `lit adhd 자세히` (`detail`, `--detail`) keeps the KPI board.
- lit-recap is now the recap view of lit-adhd: `lit adhd recap [session]` or `/lit-adhd recap`. The `lit-recap` skill is gone; `lit recap`, `recap`, `litrecap`, `리캡` and `/lit-recap` still open the same read-only recap and say once that it moved. The recap keeps its workflow map row.

## [1.0.42] - 2026-11-16

- A handoff is saved before Hermes compacts, and handed back after, with one switch to turn it off. A plain plugin cannot act inside Hermes' compression (`on_pre_compress` belongs to memory providers, and `post_compaction` fires after the compaction committed), so the plugin saves a little earlier and reloads a little later. When a turn ends with the context at 40% of the window or more, the new `post_llm_call` hook writes `<project>/.hermes/lithermes/handoff/auto-<session>.md` from what the plugin already holds: the open start-work plan with its current row, the litgoal card, and the last request and reply. The file is built locally, redacted and bounded. After `post_compaction`, the next turn carries a digest of it once, escaped as inert data. Only top-level user sessions save. The save is on by default: `/lit-handoff auto save off` (or `LITHERMES_HANDOFF_SAVE=0`) turns it off, and `status` prints its state. The opt-in `/lit-handoff auto on <percent>` path, where the model writes the file, works as before. The plugin declares the two new hooks (`post_llm_call`, `post_compaction`); a Hermes release without `post_compaction` saves the file and skips the reload.
- LitHermes remembers what it already told you. An append-only `shown.jsonl` (one hash and time per notice, never the text) sits in the Hermes home `lithermes/` folder for the installer's notices and in the project's `.hermes/lithermes/` for the cross-session goal offer. A notice about extensions, or about a blocked update, that is written again with the same content (a repeated `install` of one version does that), and a goal offer whose text did not change since an earlier session, are printed once; a bare `lit` still adopts the offered goal. A missing, damaged or oversized record behaves as before. The same file records how each bounded run ended: `sent` (completed), `nothing` (cancelled) or `waiting` (the session ended while the run waits on you, with its parked-step count).
- A parked step can send you one message (off by default). With `/lit-loop ping on` (or `LITHERMES_PARK_PING=1`), the hook call that parks a step outside the run's grants, or a step the model asks for, posts one line through Hermes' `ctx.post_message`: the run, the step, and that `lit approve` allows it and `lit deny` refuses it. On a messaging gateway it lands in the chat; in a local TUI or Desktop session it is a notification. A retry of the same call posts nothing more. It never approves anything. With no bound session or live gateway Hermes refuses the post, and the plugin records `no signal` in the project's `shown.jsonl` and does nothing else. `/lit-loop ping off` turns it off; `LITHERMES_PARK_PING=0` wins over a saved on.
- `hermes lithermes followup [--every "every 2h"] [--worktree PATH]` prints a report-only follow-up job for Hermes' cron scheduler and creates nothing: a `hermes cron create` line and the same job as `cronjob_manage` arguments, with `--workdir` set to the project and the `lithermes:litgoal` skill. When the job fires, LitHermes reads the project's plan rows, bounded runs and parked steps; if the picture is the same as at the last report (a hash in `shown.jsonl`), the model is told to answer exactly `[SILENT]`, which Hermes does not deliver, and otherwise it sends one report. In that cron session every tool but a read is blocked by the plugin, on top of Hermes' cron approval mode, which denies dangerous commands by default.

## [1.0.41] - 2026-11-14

- LitHermes now manages its extensions itself. `lithermes extensions install <id>` (or `--family <name>`, `--all`) does the stubs' five lines in code: it looks through every folder Hermes reads skills from (the profile's `skills/`, a trusted project's `.hermes/skills` and `.agents/skills`, `skills.create_dir` and `skills.external_dirs`) and stops, naming the path, when another skill of that name is there; `--allow-shadow` goes ahead with a warning when that copy is outside `skills/`, and a second copy inside `skills/` (a backup or a category folder, which makes Hermes refuse both) always stops it. It then moves an old `skills/<id>/` whole into `extension-backups/<date-time>-XXXXXX/`, copies the Hermes edition into the empty folder through a staging folder, so a failure never leaves half a copy, and writes the receipt with the stub lines' four keys plus `family`, a hash of the files and the source commit. `update` reinstalls only the extensions whose files differ from the source and leaves a folder without a receipt, or one changed since the install, alone; `remove` moves an installed folder into the backups and refuses one without this receipt; `prune-backups` lists the backups with sizes and deletes them only with `--yes`, only inside `extension-backups/`; `list` and `check` (both with `--json`) only read, and `check` exits 1 with the line that fixes each finding. Every write verb is a dry run until `--yes`. The source is `--from <clone>` or a shallow, sparse clone of `variants/lithermes/` that the command keeps in `lithermes/extensions-src/` of the cache folder; with no git or no network it stops before any change and names `--from`. Symbolic links at `skills/`, `skills/<id>`, `extension-backups/` or inside the source fail closed.
- Doctor prints one `extensions:` line with the check's result, and each moved skill copy now says whether it carries a receipt (when and from where it was installed) or is user-managed. The stubs, routes, both notices, help, the READMEs and the skills pages give the `extensions install` command first and keep the five shell lines as the manual route. After an upgrade, when `check` finds a second copy or a folder without a receipt, the installer's note and the first Hermes reply add the `extensions check` line; nothing in the profile changes on its own.
- `lithermes extensions update` handles three cases more plainly. When the same files come from a new path, it reports `current` and rewrites only the receipt's `source`, so a receipt that named a deleted clone stops showing in `check`. A dry run never fetches: it says it compared with the cached copy and that `--yes` fetches first, and with no cache yet it says the comparison waits for the fetch. `check`'s fix line for a second copy inside `skills/` now moves it into its own dated folder under `extension-backups/`. Every notice, route, stub, fix line and README now gives the command as `npx --package @litfamily/lithermes@latest -- lithermes extensions …`, so npx never reuses an older cached package, and the manual receipt line escapes a `"` or `\` in the source path so the receipt stays valid JSON.
- The `visual-qa` stub budget in the skills lock rises from 7000 B to 9000 B, the same as the other stubs, for the longer install section.
- Installing an extension over an older copy of the same name no longer mixes old and new files. The 1.0.40 line (`cp -R <variant> "${HERMES_HOME:-$HOME/.hermes}/skills/"`) merged into an existing `skills/<id>/`. Every stub, the READMEs, the skills pages, the installer's notice and the in-session notice now give five lines to paste in bash or zsh: name the skill (`H`, `ID`, `SRC`), a read-only check that says whether `skills/<id>/` is taken and lists every `SKILL.md` of that name Hermes could load (the profile's `skills/`, the project's `.hermes/skills` and `.agents/skills`, any `external_dirs` or `create_dir` setting), a move of the existing folder whole into `<Hermes home>/extension-backups/<date-time>-<tag>/`, a copy into the emptied folder, and a receipt, `skills/<id>/.litfamily-extension.json` (`id`, `source`, `variant`, `installed_at`). The backups sit outside every folder Hermes reads skills from: a backup left beside the copy inside `skills/` would tie with it, and Hermes then refuses to load either. Updating means pasting the same lines again; removing moves the folder into the backups and deletes nothing. A line with an empty `ID` stops before it writes anything.
- Routes to a moved skill now name the first of those lines and send the model to the stub's "Install for Hermes" section for the rest, so the route stays under the host context cap. A LitHermes install, upgrade or `--force` reinstall leaves the copy and its receipt untouched, as before.
- The `lit-typographic-motion` stub budget in the skills lock rises from 6000 B to 9000 B, the same as the other stubs, for the longer install section.
- The READMEs are shorter and easier to scan: tables and short paragraphs in place of long walkthroughs, with every picture and fact kept. The coding-agent install prompt moved to `docs/install.md`, the per-route stories to an "Everyday routes" section of `docs/skills.md`, and the route and plant walkthrough to a new `docs/how-it-works.md`, each with a Korean twin. The README also counts the three places that hold LitHermes.

## [1.0.40] - 2026-11-11

- Nine skills that make files are now LitFamily extensions, kept on the public extension shelf [`wjgoarxiv-skills`](https://github.com/wjgoarxiv/wjgoarxiv-skills). LitHermes's core is complete and works on its own, and installing the extensions you use alongside it gives the full LitFamily experience: `lit-pptx` (decks), `lit-docx` (documents), `lit-diagram-drawer`, `lit-schematic` and `lit-scientific-visualization` (figures), `frontend-ui-ux` and `visual-qa` (design), and `lit-typographic-motion` and `readme-studio` (video and covers). Each keeps a same-name stub, and every command, bare `lit` route, post-edit hand-off, skill-index row and doctor entry still reaches it. To keep using one, clone the repository once and copy that skill's Hermes edition into your Hermes profile, then start a new Hermes session:

  ```bash
  git clone https://github.com/wjgoarxiv/wjgoarxiv-skills.git
  mkdir -p "${HERMES_HOME:-$HOME/.hermes}/skills"
  cp -R wjgoarxiv-skills/variants/lithermes/<id> "${HERMES_HOME:-$HOME/.hermes}/skills/"
  ```

  When the moved skill is not in the profile, the stub names that folder and gives the same `cp -R` line instead of building anything; once it is there, the stub loads it with `skill_view`. The copy lives outside `plugins/lithermes/`, so upgrades and uninstalls leave it in place, and `lithermes doctor` lists it as a moved skill copy instead of warning that it shadows the stub. `frontend-ui-ux` keeps the interface probe that litwork runs after a web edit. The vendored scientific-visualization source moved with its skill.
- The installer says so where you will see it. After an install or an upgrade it prints a short LitFamily extensions note under the receipt, with the three copy lines above; after an upgrade it also names the folders the old release left that still exist (`lithermes/motion/` and `lithermes/office/` in the cache folders the old skills used, and `<Hermes home>/lithermes/auto-update/`, whose backups hold the old skill bodies) and says they can be deleted if you do not install those extensions. The first top-level Hermes reply after that ends with the same note once, in Korean when the reply is in Korean. It never appears in `--json` output, in a helper's reply or in a cron run, and a note written for a version that was rolled back is dropped. The note waits in `<Hermes home>/lithermes/notices/` and is renamed to `*.shown.json` when it is shown.
- A plugin folder you changed no longer blocks updates in silence. The refusal now names each changed, added or missing file, an empty folder or a stray Python cache file included, and the way out, and `--force` first copies the changed and added files to `<Hermes home>/lithermes/replaced-files/<time>/`, keeping their paths, so replacing the folder loses nothing. When an automatic update is refused for that reason, the next reply ends once with which files blocked which version and the `--force` line; the same files blocking the same version are not shown again, and the next install that goes through clears it. `lithermes doctor` names the files and the `--force` line too. Known limit: an install still on 1.0.39 whose update to this release is refused keeps running the 1.0.39 plugin, which has no notice, so for that one step only `lithermes doctor` tells you.
- Removed with those skills: the Office runtime that Word and PowerPoint files installed on first use, the `lithermes motion-runtime` command, the film pre-warm during `install`, and their doctor lines. LitHermes no longer downloads helper tools of its own. Nothing else to migrate: after updating, restart the Hermes CLI and any running gateway as usual. The pinned tool caches that older releases left behind can be deleted to free space: `lithermes/office/` and `lithermes/motion/` under `$XDG_CACHE_HOME`, `<Hermes home>/.cache` or `~/.cache`. The moved skills bring their own tools from `wjgoarxiv-skills`.
- The skills lock carries stub budgets for the nine ids and drops the lazy UI/UX cap; the total and corpus floors are unchanged.
- The install tour and the privacy page no longer say the installer fetches film tools or that the plugin starts `node` for the film and Office helpers. The `sudo_usage` scan caution left with the `frontend-ui-ux` design database; `hermes plugins validate` now reports one caution instead, `aws_dir_access`, `gpg_dir_access` and `ssh_dir_access`, for the line of the `litwork` skill that lists the secret folders bounded work refuses, and the privacy page says so. A README test now fails if any README page, or a docs page it links, promises the film pre-warm or the Office downloads again.
- `lit adhd` now answers with a KPI board instead of a list of session cards. It starts with the one thing to do now and exactly what to type, then shows done / in progress / waiting on you / left counts with an overall bar, each plan's progress, what finished lately (five at most), what is still to do (seven at most), and up to five reminders written as `thing → what to do`: a session waiting on your answer, uncommitted changes or unpushed commits, lanes still working, a plan nobody touched for a week, and the HANDOFF `## Next` item. The collector draws the board in Korean or English (`--lang ko|en`), and it never shows session ids, commit hashes or raw status codes. The per-session brief is still there with `lit adhd detail`, `lit adhd 자세히` or `--detail`, under the board; the prompt hook reads that request itself and tells the collector, so the detail view never depends on the model noticing it. A plan that has started never reads 0% and an unfinished one never reads 100%.
- Bounded work no longer freezes at a boundary. A call outside the plan's grants is denied and parked, and only that call: the run stays active, every covered call keeps running, and the model is told which revision `lithermes_work_progress` still accepts, to move on to the rows the grants cover and to mark a row that needs the parked call `BLOCKED:`. Up to 16 steps are parked per run, a repeat hit only counts up, and a short row at the end of the reply lists what is parked. A boundary the model reports through the progress tool is parked the same way. Approving is optional now: `lit approve` (or `lit 승인`), typed as the whole prompt in the session that holds the run, turns every parked step into a grant, and `lit deny` (or `lit 거절`) refuses them for the rest of the run. A run paused at a boundary by an older LitHermes is read as active with that step parked, and the resume command it printed still works. A run now pauses only when its Hermes session ends, and `/lit-loop resume … --grant continue-session@<root>` hands it, parked steps included, to the next session.
- `lit cancel` (or `lit 취소`), typed as the whole prompt in any Hermes session of the project, ends its bounded work without a work id, revision or command line to copy. It also reaches a run from a nested folder and across linked git worktrees, and it cancels every live run of that project. On Hermes 0.22.6 and later the prompt hook answers with a one-line receipt and no model call; on 0.21.3–0.22.5 the model still runs that turn and its reply is replaced with the same receipt. The session that owned the run may only read until its user types again, and that prompt tells its model the run is over. `/lit-loop cancel <work-id> --revision N` still works and now leaves the same notice.
- Secrets and Hermes settings are refused outright while bounded work runs, instead of being readable or writable under a grant: `~/.ssh`, `~/.aws`, `~/.gnupg`, `~/.npmrc`, `~/.netrc`, `~/.pypirc`, `~/.git-credentials`, `.env` and `.env.*` files (not `.example`, `.sample` or `.template`), `.envrc`, private keys and `*.pem`, and every Hermes home's and profile's `config.yaml`, `.env`, `auth.json` and `auth.lock`, plus the litgoal seal key. Writes are also refused to the run's own state, litgoal gate state, git `config`, `hooks` and `worktrees`, and Hermes `plugins`, `hooks` and `skins`. Paths are compared after links resolve and case-folded. Hermes' own session transcripts and spill files stay readable. Known limits: only a path a call names is checked, so a folder-wide search can still read inside a secret file; a bound session's terminal reads of Hermes folders are still refused per call; and the guard, old and new, covers only the Hermes process that holds the run, so a second CLI window in the same folder is not guarded. Commit, push, publish, tag, release, version bumps, destructive git and host settings stay refused and are never parked or granted.

## [1.0.39] - 2026-11-10

- The Desktop goal pane is redrawn. A ring shows how many criteria are proven, the gate pill flips with a short animation when the gate opens or closes, and the timeline, receipts and criteria fade in. A new Receipts list shows each signed run with its exit code, its age, which criteria cite it and, when a file changed after it, which file. Only a run the gate names as stale evidence is marked stale, in the receipts, the timeline's Runs step and the slash card; any other stale run reads `superseded`. Command previews and reasons show `~` for your home folder and `<lithermes>` for the plugin folder, a criterion is listed once under "cited by", and the Resume step reads "resumed from an earlier session" (with that session's handoff time when it left a card) instead of a cut-off session id. With no goal, the pane shows what to type (`lit fix the failing export test`) and the four things that will appear. The pane adds one `<style>` element for its animations and removes it when the plugin unloads; it honours reduced motion and uses only Desktop's theme colours.
- In a local session the plugin posts one message per goal through Hermes' `ctx.post_message` when the gate opens or closes, when a cited run goes stale, and when the test guard raises a new blocker. Later changes edit the same message instead of adding new ones. Desktop shows it as a toast, and the pane raises none of its own, so each change gives one toast there too. After a tool call that changed files the gate is checked again first, so an edit that makes a run stale shows at once. A host without `post_message`, a refused post or any error leaves the tool call untouched.
- `/lit`, `/lit-loop` and `/litgoal` end with a four-line LIT card: the goal, how many criteria are proven, the last signed runs, the gate and the next step. It reads the same route data as the Desktop pane. It is coloured in the classic CLI and the TUI, plain under `NO_COLOR` and in Desktop, and kept under the TUI's 400-character fold when the host names the TUI. Replies stay plain.
- Every LitHermes skin gets `banner_hero` (the LIT mark, the five steps and `type lit <your task>` in place of the caduceus), `tool_prefix` `▌`, a `tool_emojis` glyph for each of the eleven plugin tools, and a `help_header`. The `banner_logo` mark is now drawn one colour per row, running from orange through cream to lime; the Ink TUI draws every colour span on a line of its own, so the per-glyph colours of earlier releases scattered the mark one glyph per line there. The hero follows the same rule. On install, a skin that is byte-for-byte a file an earlier release shipped gains the new keys and the redrawn logo and keeps its other lines; a skin you edited is left alone.
- `gate.json` now stores, for each cited run, when it ran and up to eight changed file names, so the pane and the card can show a run's age and why it went stale.

## [1.0.38] - 2026-11-10

- A `lit` work session that says it is done without ever opening a goal now ends with `⛔ LIT: not done — no goal was opened, so nothing was verified (type lit to start one)`. It needs an active `lit`, `lit-loop` or `start-work` route recorded by the plugin, a completion claim in the reply and no litgoal goal in the session; plain chat and the planning and review routes never get it. It follows the same fencing and repeat rules as the gate line.
- The plugin registers Hermes' `pre_verify` hook (present since Hermes 0.18.0, so inside the 0.21.3 floor). After the agent edited code, while a goal's gate is closed and the draft answer claims completion, it returns the gate's reasons so the turn runs once more. Hermes bounds this with `agent.max_verify_nudges`. `plugin.yaml` lists the hook, so the declared hooks are now twelve.
- The READMEs lead with what a user sees: the refusal of a false done, signed test receipts that go stale, the user-only `/lit-accept-tests`, the handoff card with resume, and the Hermes Desktop pane, which is Off by default and is switched on under Capabilities > Plugins. The plugin README no longer calls the package an unpublished local candidate.
- A litgoal's `green` evidence now has to cite a terminal run the plugin itself saw. `post_tool_call` records each finished `terminal` call (a command hash, a redacted preview, the exit code and a workspace fingerprint) in the session's `runs.jsonl`, signed with a key that exists only in the gateway's memory. `goal_evidence` accepts `green` as verified only for `run:<id>` of an exit-0 run signed by this process; anything else is stored as `claimed` and keeps the gate closed. A hand-written line, a line copied from another session, an edited exit code and a run from before a gateway restart all fail the check. The signature shows that the plugin saw that run and that the note is unchanged; it says nothing about whether the command tested anything useful. A command Hermes only started in the background is never recorded as a run (the host reports exit code 0 when it spawns one), and run numbers no longer repeat if `runs.jsonl` is truncated.
- Evidence goes stale. Each run stores a fingerprint of the workspace (git `HEAD` plus a content tag for each file that differs from it or is untracked, or a capped path, size and time walk outside git). A change after the run closes the gate and names the changed files. The fingerprint reads names and object ids with `git rev-parse`, `ls-tree` and `ls-files` and hashes the files itself; it never runs `git diff`, which would apply the repository's clean filters (programs set in `.gitattributes` and `.git/config`) outside Hermes' approval flow.
- A reply that claims completion while the active goal's gate is closed now ends with `⛔ LIT: not done — <reason>`. The reply itself is left as written. The line is skipped only when the reply already has that exact line on a line of its own (not in a comment or code block), and a `complete` status written into `goals.json` by hand is not believed. The claim words also cover `fixed`, `shipped`, `all green`, `끝냈` and `고쳤`. `goal_complete` with no goal returns a refusal; it used to raise.
- A test-weakening guard. `goal_set` records the tests, assertions and skip markers of every Python and JavaScript test file; a file that loses tests or assertions, gains a skip or is deleted opens a review blocker that no model-callable tool can resolve. A file that is replaced by a symlink, grows past the 1 MiB cap or is not reached within the 5 second scan budget counts as weakened too, so the gate stays closed with a reason and never opens on an unfinished scan. A new goal keeps the stricter of the old and current counts. `/lit-accept-tests <reason>` is the user's way to accept the change and re-baseline the current session (`--all-sessions` for every session of the workspace); the reason goes into the ledger. Known limit: the baseline is `testguard.json` in the workspace, so a model with a raw shell can empty it, and the guard then has nothing to compare.
- A new session now offers to resume an unfinished goal from another session of the same workspace, but only a goal this install saved: each `goals.json` carries a seal made with a per-install key in `<Hermes home>/lithermes/litgoal.key`, so state shipped in a cloned repository or edited by hand is not offered. Goals saved before this release carry no seal and are not offered. The first reply mentions it once, and a bare `lit` or `lit resume` copies the goal, ledger, evidence files and test baseline into the new session; runs are not copied, so green evidence is earned again. `LITHERMES_GOAL_RESUME=0` turns the offer off.
- A handoff card is written when the host closes a session that held a goal: `.hermes/lithermes/handoff/<session>.json`, `latest.json` and `latest.md`, built from files on disk with no model call. Hermes decides when that happens. For `hermes -z` and Desktop chat it is after the gateway's grace period, so the card can come minutes after the last turn, and a gateway restart before then loses it.
- Hermes Desktop gets a right-hand goal pane and a status-bar gate chip with a six-step timeline (plan, runs, review, gate, handoff, resume). They poll one read-only dashboard route, `GET /api/plugins/lithermes/goal?cwd=<workspace>`, which accepts only a folder inside the user's home, redacts and caps what it returns, sets no CORS headers and opens no port. `desktop/plugin.js` uses only `@hermes/plugin-sdk` and `react/jsx-runtime`.
- `plugin.yaml` declares `requires_hermes: ">=0.21.3"`. Desktop's unified plugin packages, `ctx.rest`, the pane and status-bar areas and every hook the plugin registers are all present in 0.21.3. A Hermes older than that now skips the plugin with a version message.
- Gateway sessions no longer write plugin state into the Hermes home. On Hermes 0.23, `hermes -z` and Desktop chat run through one gateway process whose cwd is the Hermes home, so the plugin reads the session's folder from the host's own cwd carriers (read from `sys.modules`, never imported, each wrapped to fail soft) and refuses to use the Hermes home, anything inside it or inside `~/.hermes`, or the user's home folder as a workspace.
- Every process the plugin starts (`git`, `node`, the prose detector, `pdftotext`, the browser probe) gets an allowlist environment from the new `child_env.py`, so provider keys and tokens in the parent environment are not passed down. The argument lists, timeouts and the absence of a shell are unchanged.
- The installer reads the Hermes 0.23 banner, finds the repository behind the `#!/bin/sh` launcher that 0.23 puts on `PATH`, reads the 0.23 delegation effort marker, and offers the `xai-oauth` provider.
- Disclosures added to the READMEs and the privacy page: the private Hermes imports in `auto_handoff.py` and `diagnostics.py` that `hermes plugins validate` lists as a caution, the host reads in `workspace.py`, and the `sudo_usage` caution, which comes from one line of the hashed `frontend-ui-ux` design database (an Ubuntu install guide) that no plugin code runs.
- In the Desktop pane, an evidence row whose cited run has gone stale reads `stale` instead of `verified`.

## [1.0.37] - 2026-11-09

- The `lsp` skill no longer documents `lsp.*` agent tools, which do not exist on Hermes. It describes the real surface: automatic post-write diagnostics plus the `hermes lsp` CLI (`status`, `list`, `install`, `install-all`, `restart`, `which`), and the Config section now targets `lsp.servers` in `~/.hermes/config.yaml`.
- The `lsp-setup` skill, its `detect-lsp.ts` / `verify-lsp.ts` helpers, and all 20 language references now teach the Hermes config surface: YAML under `lsp.servers.<id>` in `~/.hermes/config.yaml`, overrides (no `extensions` key) for Hermes built-in ids, and full `command` + `extensions` entries only for custom servers (including `basedpyright` under a custom `python` id, since the Python built-in is `pyright`). `.lithermes/lsp.json` is now labelled everywhere as LitHermes-only helper input that Hermes never reads.
- TypeScript install hints pin `typescript@6`: TypeScript 7 ships no `lib/tsserver.js`, which `typescript-language-server` loads.

## [1.0.36] - 2026-11-06

- `doctor` names the Hermes version it is running on when it explains why the 650K compaction trigger cannot be set exactly. It used to say Hermes 0.17.0 on every host.

## [1.0.35] - 2026-11-04

- Dependency alerts cleared in the HyperFrames cover template: `@hono/node-server` 2.1.5 (was 2.1.1), and HyperFrames is now a development dependency of the template, as it is a render tool and never ships in an install. Its browser-driver chain still resolves zod 3.25.76, which GitHub now tracks as a development-scope dependency.

## [1.0.34] - 2026-11-01

- A `lit-typographic-motion` film on the stage path can now carry real keyed footage, such as a reaction clip shot on a green screen. Declare the frames in `stage/clips/clips.json` (id, folder, frame count, fps), load `/lit/clips.js`, register each clip with `LitStage.clip` and call the returned function from `render(t)`. The frame is chosen from film time alone, so the flash audit and the determinism replay still run on the final pixels. The scan holds clips to 12 per stage, 360 frames and 40 MB each, 1500 frames and 128 MB in all, 720 px on the long side, 30 fps and 8-bit RGBA PNG with real transparency. A frame folder that is not declared is still refused as a flipbook, and cover mode takes no clips.

## [1.0.33] - 2026-10-31

- The npm channel marker is a short label, not a secret-shaped assignment, and the session brief no longer quotes an instruction-override phrase. Hermes's install scan of the catalog tree stays at caution instead of a hard block.
- Catalog installs no longer carry the npm self-updater. The updater stays with the npm install, behind a marker file the catalog tree never contains, and a catalog copy updates only when the catalog pin moves. Commented home-directory deletes and a backtick immediately after `!` are gone from the plugin text, because both tripped Hermes' install scan. The welcome skin is no longer rewritten in memory, review diffs put `--` before a caller-supplied base, and a missing PyYAML import is named instead of being swallowed.
- The always-on baseline now carries three things that used to show up only after a lit route had started. `lit` at the start of a prompt is LitHermes's activation word. Before resuming, read `plans/`, the session handoff (`HANDOFF.md` or `.handoff/HANDOFF.md`), and `.hermes/lithermes/`. A plain `git push` needs an explicit yes, and so do tagging, publishing, and a version bump. The aside that vague goals produce vague verdicts came out so an ordinary turn still fits what Hermes keeps.
- `lit adhd` no longer tells this session to keep going on its own run while other lanes of the repo are still working. It used to look at that run before the lanes, so the session that started them was still offered the run. A boundary waiting on you is still shown, because that answer is yours. A paused discipline frame was never a resume on Hermes, and it still is not.
- Dependency alert cleared: the Remotion cover template now pins zod 4.6.6 (was 4.5.4). The HyperFrames cover template still resolves zod 3.25.76 through its pinned browser-driver chain; that needs a HyperFrames upgrade, so it is left for a separate change.
- `lit adhd` no longer tells you to start a plan while other lanes of the repo are still working (other live Hermes sessions, or herdr agents working or blocked here when `HERDR_ENV=1`). The box says to wait for them, or to answer the one waiting on you, and the brief ends with "Do not type `go` until they finish." When there is no step to run, a session waiting on you, lanes at work and open plan items now come before the HANDOFF Next line, which reads only the newest handoff file and skips items already marked done.
- `go` checks again before continuing a run: if the run has finished, paused or moved to another session, it says the step no longer holds and starts nothing. A start-work run, which records no session, is no longer treated as the current session's run.
- Activating bounded work no longer waits indefinitely when another call holds the run's lock. After about 2 seconds it reports that the run is busy and asks you to send it again.
- The cover-recipe check that a crashed render is never counted as a caught negative no longer needs libwebp or gifski on the machine. It still fails that row unless the render stops at the pre-warm block, before any gate, so a crash is not reported as a caught defect. A runner with no cover encoder was stopping one step earlier and the check never reached the crash it stages.

## [1.0.32] - 2026-10-28

- Releases are now built and published from GitHub Actions with npm trusted publishing, so each version carries a signed provenance statement that links the package to this repository and commit.
- The prepublish guard now works under npm trusted publishing. In a GitHub Actions job that can request an OIDC token, it skips `npm whoami`, because npm signs in during the publish step itself. Every other check still runs: the branch must be `main`, HEAD must equal live `origin/main`, and the tests and scanners must pass.

## [1.0.31] - 2026-10-28

- After `lit-plan` saves a plan, type `go` in the same session within 30 minutes and Hermes shows the `/start-work` command for that plan. It only shows the command; it never starts the work for you. (1.1.0 changed this: `go` starts the run and answers within 2 hours.)
- When a plan step touches a folder outside the project, `lit-plan` asks for a `Scope roots: <path> (<actions>)` line, and `/start-work` lists any outside folder no line covers. On Hermes this is a reminder only: bounded work still writes only inside its own worktree.
- While one session owns bounded work in a gateway, other sessions there can now run read-only commands, such as `herdr pane list` or `grep` and `rg` searches. Anything that changes files is still refused for them.
- The `lit-adhd` brief now opens with three lines: what is done, what is in progress, and what comes next. Plans with every box ticked and finished start-work runs count as done, only plans changed inside the time window are read, skipped plans are named, and the `## Next` item in this worktree's HANDOFF.md is used when nothing else suggests a step. In a linked worktree, the brief reads that worktree's own state.
- The repository now has a short `TRADEMARK.md`: the code is MIT, while the LitHermes and LitFamily names and logos are not part of that licence.

## [1.0.30] - 2026-10-27

- New `lit-schematic` skill for drawings of real equipment: detailed P&IDs with ISA tags and control loops, PFDs and layouts, apparatus figures for papers and isometric cutaways, saved as editable SVG with PDF and a 600 dpi PNG and checked by a QA gate before delivery. Ask for one by name, with `/lit-schematic <brief>`, or in a `lit` request. Abstract boxes-and-arrows stay with `lit-diagram-drawer`, and plots of measured data stay with `lit-scientific-visualization`.
- Diagrams and scientific figures are now rich by default: denser diagrams with a few colour families tied to roles, and figures with a light grid, direct labels, insets and multi-panel context.
- New `lit-adhd` skill (also `lit-rewind`) gives a short brief across your recent Hermes sessions, plans, goals, handoffs and git history, with progress gauges and one suggested next step. It only reads; finished sessions fold into a short table. Run it with `/lit-adhd`, `/lit-rewind` or `lit adhd`, and answer a bare `go` within 30 minutes to take the suggested step.
- New `lit-hijack` skill turns published know-how into a skill of your own without copying it: it records where the material came from, checks the licence, writes a spec free of source text, builds through `delegate_task` and proves the result matches. Run it with `/lit-hijack <brief>` or `lit hijack`.
- `lit-pptx` adds five looks (computational brutalism, neo-brutalism, Bauhaus, risograph and newsroom), each with its own sheet and example deck. `frontend-ui-ux` ships a component kit and a design lock, and its probe flags pages that drift from the locked fonts, colours and spacing.
- Design skills (`lit-pptx`, `frontend-ui-ux`, `lit-schematic`) now ask which look you want before they build, with the recommended choice first. Name a look in the request or say "you choose" to skip the question; non-interactive runs take the recommendation.
- The motion skill gains house styles, a storyboard board you can review before the full render, a layered original score and a reading-time check that no longer fails a line for its exit slide.
- Security fixes: web fetches in `lit-hijack` and the motion font loader follow redirects only to public addresses, cap size and time, and connect to the exact address that passed the check, so a name that changes its answer mid-request cannot reach a private host. The session brief removes secrets before shortening lines, strips terminal control codes, and its state files refuse symlinks.
- The README shows a gallery of real output: a P&ID, a session brief, a deck slide and a landing page.

## [1.0.29] - 2026-10-26

- The README studio's HyperFrames and Remotion templates pin newer `hono` and `fast-uri` in their lockfiles, picking up upstream fixes. A fresh template setup installs these versions; nothing else about how the skills run changes.

## [1.0.28] - 2026-10-22

- Typing `lit` again in the same session now continues the active mode instead of starting over. The first `lit` still sends the full activation; the next ones send a note under 600 bytes and open no new run, plan file or goal. `lit plan` while a loop runs switches with the full plan activation, a bare `lit` continues the active mode, or with none active resumes an unfinished start-work run or bounded work, and `lit new ...` or `lit restart ...` starts fresh. A bare `lit` with nothing active now asks what to start. After a context compaction the full activation is sent again.
- Film renders need `lithermes motion-runtime install` once after you update. The motion runtime's pinned fonts changed, so the cache from an earlier release no longer matches and `cover` and `stage` renders stop with exit 14 until it is warmed again. `lithermes install` and the automatic update warm it for you; run the command yourself if the install reported `pre-warm incomplete`.

- Add `lit-brainstorm` for shaping a request before planning, clearer goal checks and separate plan and finished-work reviews. A lone plan now receives a plan review.
- Make seamless animated covers with `cover`, including decoded-file checks and a choice of any machine as the hero. Cover contract errors now stop before the browser starts.
- Fix Windows npm launches, preserve failed document-command exit codes and find `ffmpeg.exe`. Office and motion audio choose a supported Python; audio dependencies now support Python 3.13 and 3.14.
- Expand the prose guard's tested pledge cases and refresh the README covers for the seven-member family.

## [1.0.27] - 2026-10-19

- The humanizer now catches a paragraph that explains a number or a thing only by saying what it is not, such as `18,420회는 주민 수가 아님. 고유 방문자 수도 아님.` When one paragraph, list or table column holds two such Korean negations, or three in any language, `write_file` and `patch` refuse the write and say how to rewrite it: state what the thing is first, then give a needed caveat once. Rewordings such as `~로 읽을 수 없음` and `does not mean` count the same. Exactly two that are not both Korean only draw a `negation-cluster` warning, and the write goes through. Code, inline code and `>` quotes are skipped, so a bad example you need to show can sit there. A plain `~와 다른` no longer counts; only the contrastive `~와는 다릅니다` does.
- A `patch` edit is now judged against the file as it will read after the patch, so an edit inside a code fence is allowed and two edited paragraphs are read as separate blocks. A long-standing pledge line elsewhere in the file no longer blocks an edit that does not touch it.
- Reader files outside the working directory are checked when they sit inside the folder Hermes was launched from or its git repository, and relative paths follow the directory a terminal `cd` moved the session to. Host settings, memory and scratch notes outside that project are still left alone.
- A flood of findings can no longer hide a refusal: the guard caps its warnings and its output size, and a write that would produce too many blocking findings is refused rather than let through.

## [1.0.26] - 2026-10-18

- The English and Korean READMEs are rewritten around what a reader gets from `lit`: a quicker start, who LitHermes is for, and a sketch of a real session. The pictures are unchanged.
- `hermes lithermes doctor` drops its leftover note about the retired skill hint and no longer looks for files it once wrote. The test that no external skill-hint service is called and no switch for one is read stays.
- `lithermes doctor` no longer fails after you use Hermes. Hermes writes Python import caches (`__pycache__/*.pyc`) into the installed plugin, and doctor reported each one as an unexpected file until you deleted them. Caches for modules LitHermes ships are now expected; any other file in the plugin folder, including bytecode for a module LitHermes does not ship, still fails the check. Uninstall now removes those caches too, so a later install no longer finds a leftover plugin folder.

## [1.0.25] - 2026-10-18

- A failed automatic update no longer slows every new session. When npm could not fetch the new release, each new Hermes CLI session waited about 70 seconds on its first reply and tried again the next time. After a failed install the same release now waits 24 hours; a newer release ends the wait. Each first-turn check is recorded in `auto-update-attempt.json`.
- A route saved with `minimal` reasoning effort no longer blocks automatic updates. Hermes sends `minimal` as `low`, but the installer refused it with status 10 on every update, so the user stayed on the old version. The installer and the plugin diagnostics now read `minimal` as `low`; `none` and unknown efforts still stop the install.
- `hermes lithermes doctor` gains update lines: the installed version and how it arrived, a gateway that started before the install and needs a restart, the last check with one remedy per cause, and a note that it cannot see what a running Hermes has loaded.
- Each lit route now fits in what Hermes shows the model. A lit turn used to send about 100 KB, so the model saw only the route's first line and the run's ledger path, goal gate and workspace rules never arrived. The litwork route is now one block under 4,000 bytes, ordered by importance, and lit-plan and litresearch load their skill through `skill_view` instead of inlining it. Slash commands are unchanged.
- The model can now pick a LitHermes skill for a plain request. Hermes leaves plugin skills out of its own skill list, so a plain request such as "find out why the save hangs and fix it" never loaded `lithermes:debugging`. Each new session now carries a short list of every LitHermes skill in its system prompt, with the `skill_view` call that loads one. The `debugging`, `review-work`, `litwork` and `litresearch` entries now say when to use them. Hermes releases without plugin prompt sections still load each skill by name, as before.
- The optional Jev skill hint is removed. In testing it did not change which skill the model used, so it no longer sends prompts to TypeSafe, adds a hint line or prints a banner, and status no longer reports it. `LITHERMES_JEV`, the other `LITHERMES_JEV_*` settings and `TYPESAFE_API_KEY` are now ignored, and you can delete them. Files an earlier release wrote under Hermes home `lithermes/jev-*` are not used any more; `hermes lithermes doctor` mentions them once as safe to delete and leaves them in place.
- New tests cover update, install and write-hook paths that a deliberate break used to leave green.

## [1.0.24] - 2026-10-17

- The pledge rules catch more of the lines that tell a reader what a document is not for, such as `This table is not a ranking.` or `이 문서는 제품을 비교하려는 것이 아닙니다.` These forms came from real sessions. Bold-label callouts such as `> **주의:** ...` are now read too; ordinary quoted text is still skipped, and lines from manuals and lab reports that only look similar stay allowed.
- A report that a script writes from a terminal or `execute_code` call is now checked after the call. Hermes cannot block at that point, so the model gets a warning naming the rule and the line, and is asked to rewrite it.

## [1.0.23] - 2026-10-15

- A report or deck no longer fills up with lines that tell the reader what the document is not for. When the model writes a sentence such as `동일 조건의 독립 성능 비교로 쓰지 않음.` into a Word, PowerPoint or other deliverable file, LitHermes refuses the write and the model rewrites the line. Three new rules cover Korean sentences that pledge about the document itself, the same disclaimer repeated, and the English forms. Legal and financial notices, safety warnings and real negative findings are left alone, and the rules still finish in milliseconds on a very long run of spaces.
- The lit-docx and lit-pptx skills now ask for a real limit once, written as a fact about the data beside the number it affects, such as `샘플은 한 공정 조건만 포함한다`. Anything about what the document is not for belongs in the reply, not in the file.

## [1.0.22] - 2026-10-13

- The README demo film is new. It follows one real Hermes session: `lit plan` writes the plan and the reply ends with the workflow map at PLAN, `/start-work` loads the test-first and verification skills, runs the new tests red, fixes the code and runs them green, and `lit recap` closes with the map showing plan, work, review and done all checked.

## [1.0.21] - 2026-10-13

- While a plan is being worked through, a LIT reply now ends with one line that shows where the work stands, for example `🔥 LIT · lit-loop — 📝 plan ✓ › 🔨 WORK ▰▰▰▱▱▱▱ 3/7 › 🔍 · › 🏁 ·`. LitHermes reads it from the plan, the run and the litgoal criteria saved in the project, leaves out a step that has nothing saved for it, and never puts a file name or a command in it. A terminal that cannot draw the LIT mark does not get the line either.
- The LitHermes skins now turn their spinner in flame faces, such as `(🔥 lit)`, while Hermes works. Installing again upgrades a skin only when its spinner is still exactly what an earlier release wrote; a spinner you edited, and the rest of every skin file, stay as they are.
- Hermes can ring the terminal bell when a turn finishes, and the installer now offers it. It stays off unless you add `--bell` or answer yes when an interactive install asks; `--no-bell` skips the question, and a `display.bell_on_complete` value you already set is kept. When `config.yaml` does not parse, or the edit would touch anything else, the file is left unchanged and the installer tells you how to set it by hand.

## [1.0.20] - 2026-10-12

- The GitHub README now walks through automatic handoff: how to switch it on with your own percent, what Hermes shows when the handoff is written, when to run `/compact`, and how to set it from the environment. Three terminal pictures show each command and reply exactly as LitHermes prints them.
- The install section has a prompt you can paste into a coding agent. The agent checks your setup, shows its plan and waits for your yes, installs only `@litfamily/lithermes`, runs `lithermes doctor --offline`, reports what it found and leaves the Hermes restart to you.
- The demo at the top of the GitHub page is a new short film. Numbered steps name what LitHermes adds to a real session, from the `lit` word to the closing LIT mark, and the note about how it was recorded is gone.
- The installer's model menu now offers every reasoning effort each model accepts. `gpt-5.6-sol` gains `low`, `medium`, `max` and `ultra`, `gpt-5.6-terra` gains `low`, `medium` and `ultra`, `gpt-5.6-luna` gains `low`, `medium` and `xhigh`, and each Grok model offers `low` and `medium` beside `high`. The OpenAI sets follow the live model catalog and the Grok sets follow what Hermes sends to Grok. `lithermes doctor` and `hermes lithermes status` accept the same sets, so a `gpt-5.6-luna` / `xhigh` helper is no longer refused. The recommended routes are unchanged, and a model chosen without an effort still gets the effort it got before. Hermes may still send a lower effort than the one you pick: `ultra` goes out as `max`, and on `gpt-6.1-sol`, `gpt-6-sol` and `gpt-6-luna` current Hermes sends `max` and `ultra` as `xhigh`.
- The lit-pptx runtime and the README Studio templates pin `sharp` 0.35.5 and `source-map-js` 1.2.2. The Office tools download again the first time you make a Word or PowerPoint file after updating.

## [1.0.19] - 2026-10-11

- The GitHub README is shorter and written for someone meeting LitHermes for the first time: what it does, how to install it and what to type first. The detail moved into pages under `docs/` (install, tour, skills, automatic handoff, Jev) in English and Korean, and the npm page is shorter too.
- The GitHub page now opens with a short film of a real Hermes session with LitHermes installed.
- In every LIT skin, the spinner names the work while Hermes is busy (lit-looping, planning, verifying and more). The status bar also gives its four levels (good, warn, bad and critical) their own colours in the dark and light palettes.
- `lithermes doctor` shows how `display.status_bar.fields` is set. When it is unset, doctor suggests a set of fields that adds the Git branch. LitHermes never writes that setting itself.
- An automatic update started inside Hermes now has 90 seconds to finish. It used to be stopped after 30 seconds, so a slow first download could end halfway. The docs now say that inside Hermes the update runs only on the first message of the classic terminal CLI (`hermes` or `hermes chat`), and never in `hermes --tui` or a gateway.
- The installer edits `config.yaml` without dropping or breaking keys. Indentless lists, `plugins: {}`, `plugins:` followed by a comment and `display: {}` stay valid YAML, turning the plugin off keeps your own `disabled` list, and files with CRLF line endings keep them. Every edit is parsed before it is written; if the result would not parse, the file stays as it was and the installer tells you what to add by hand.
- A dot inside a file name no longer ends the request, so "lit notes.md 메모 파일로 … 슬라이드 10장 만들어줘" reaches the slide skill. A dot ends a sentence only before a space or at the end of the text.
- `lithermes` now refuses an option a command does not take, a short option such as `-n`, or a stray word, and changes nothing. Before, `install --yes -n` or `uninstall --yes --bogus` ran for real, and `--home` was ignored while the default profile was used.
- `--dry-run` (or `--dry-run=true`) now previews `uninstall`, `hud <accent>`, `hud off` and `motion-runtime install` as well as `install`: each prints what it would change and changes nothing. `--dry-run=false` runs the command normally. Before, `uninstall --yes --dry-run` really uninstalled.
- `lithermes help` lists every option each command accepts, and `--help` after any command prints help instead of running it.

## [1.0.18] - 2026-10-09

- The deck and document looks no longer list settings the engines never applied, such as Latin letter case, figure style, chart annotations, image bleed and crop, and a page-fill target. Their reference pages no longer promise those settings either, so what a look describes is what you get.
- The deck check now ships its placeholder word list, so placeholder text such as "Lorem ipsum" or "Click to add text" fails a deck again; before, the list was missing and the check found nothing.
- The deck check reads a one-word placeholder term such as "todo", "tbd", "fixme" or "placeholder" as a word. A word that only contains one, like "Mastodon", no longer fails a deck, while "TODO:", "TODOs" and "(TBD)" still do.
- The install and update-notice pictures on the GitHub page show the new version again.

## [1.0.17] - 2026-10-08

- `lit-pptx` now works out how a deck should look before it builds anything. It picks one of eight looks (Ledger, Signal, Atlas, Chalk, Paper, Gazette, Studio and Night), each with its own colours, title placements, slide layouts and cover, section and closing pages. The reply opens with the look it chose, why it suits your reader and material, and the two looks that came next; name one of those and the deck is rebuilt.
- `lit-docx` does the same for documents with six looks: Report, Brief, Manual, Proposal, Memo and Journal. They differ in structure. A memo opens with its To and From lines, a brief leads with numbered conclusions, and a proposal gets a typographic cover and a budget table. Pages stay restrained, with near-black headings, ruled tables and Korean conventions. A journal profile you name is still used as is.
- New checks read every slide and every rendered page, and the build fails until the layout is fixed. They catch empty areas, a column much shorter than its neighbour, a heading stranded at the foot of a column or page, a short list split across pages and unbalanced columns on the last page.
- Decks and films now ship the official, unmodified Pretendard font files.

## [1.0.16] - 2026-10-01

- Automatic handoff now finds the handoff it asked for after compaction even when the model formats the marker line, for example as a bullet, in backticks or in bold. A handoff from another session is still ignored.

## [1.0.15] - 2026-09-30

- `gpt-6.1-sol` is now the recommended coding-lead alternative, because OpenAI lists `gpt-6-sol` as the previous generation. You see it in the installer's lead-model menu, in `hermes lithermes doctor` and in the guide. `gpt-6-sol` still works for anyone who already chose it.
- Automatic handoff now loads the saved handoff after compaction, even though Hermes starts a new session id when it compacts.

## [1.0.14] - 2026-09-30

- Add automatic handoff, off until you turn it on with `/lit-handoff auto on <percent>` (or `LITHERMES_AUTO_HANDOFF=1` with `LITHERMES_AUTO_HANDOFF_PERCENT`). The percent is yours to choose; LitHermes has no built-in value.
- On Hermes the steps are split. LitHermes reads the context use of every model call, asks the model for a handoff on the first message after your percent is passed, and loads a short digest of that handoff after compaction. You run `/compact` yourself (`/compress` on Hermes 0.17), because a plugin cannot start compaction. `hermes lithermes status` and `doctor` show the state and warn when your percent is at or above the point where Hermes compacts on its own.
- The README no longer shows the A/B comparison; one run per side was too little to support its verdicts.
- The GitHub pages now show terminal pictures of what LitHermes prints, and a new motion film in Pretendard with a Korean version.

## [1.0.13] - 2026-09-30

- The GitHub pages now have a short motion film, "Watch it in motion", in English and Korean.
- The GitHub pages now show what Jev looks like when it is on, off or unavailable. Jev stays off unless you turn it on.
- The guide is brought up to date and has a short Jev section.
- The English and Korean READMEs are rewritten again in plainer language.

## [1.0.12] - 2026-09-29

- The README now explains the automatic update step: when LitHermes looks for a new version, what it backs up before installing, when it rolls back, which files record the result, and how to turn it off (`LITHERMES_NO_AUTO_UPDATE=1`, `--no-auto-update`, `NO_UPDATE_NOTIFIER=1` or `LITHERMES_NO_UPDATE_CHECK=1`).
- The English and Korean READMEs use plainer language, with the reason given before the switches. The npm page links to the full guide on GitHub.

## [1.0.11] - 2026-09-29

- The Jev skill hint now keeps its last hint per session, so two concurrent sessions no longer see each other's hint. Run `hermes lithermes status` or `doctor` inside a session to see that session's last hint; outside any session they report `on — no session`. Each session's small last-hint file is removed when the session ends.
- Loading the plugin on Python 3.12 or later no longer prints an invalid escape sequence `SyntaxWarning`.

## [1.0.10] - 2026-09-28

- Add an optional Jev skill hint, off by default. Turn it on with `LITHERMES_JEV=1` and your own `TYPESAFE_API_KEY`; a plain prompt can then get one advisory line naming the LitHermes skill that likely fits. The Hermes model still decides whether to load that skill.
- While the hint is on, each eligible prompt is sent to TypeSafe, cut to 2,000 characters, with home paths, email addresses and token-shaped strings redacted. Text without a token shape is sent as written. Nothing else from the session is sent, and TypeSafe bills your account.
- The first reply of each session starts with `✦ Jev skill hint ON` while the hint is enabled. `hermes lithermes status` and `doctor` show whether it is on and name the last hinted skill with its latency.
- A failed or slow hint request never blocks the turn: it gives up after 1.5 seconds without retrying, follows no redirects, and leaves one short note per session. The local last-hint and trace files hold no prompt text or key and are never written through a symlink.

## [1.0.9] - 2026-09-28

- Add the `lit-humanizer` workflow, detector, and always-on rule. It replaces `lit-korean`: the legacy Korean prose commands now route to it, and upgrades keep any old skill copy you modified.
- Check changed text before supported `write_file` and `patch` operations; block-tier findings can deny those writes, while warnings and post-create DOCX/PPTX/PDF checks remain advisory.
- Add `lit-pptx` and `lit-docx`, which build PowerPoint decks and styled Word reports from a Markdown source you can edit. Both render their pages for review and check craft, such as repeated text-only slides, prose line length, and left-aligned numeric table columns.
- Add the Hermes-native `lit-diagram-drawer` skill, with exact routes, local Python verification, craft checks, import parsers, Korean-ready templates, and optional export.
- Route bare-Lit diagram requests, including headed English and Korean briefs, to the installed diagram skill while preserving explicit workflow modes.
- Add a measured interface probe to `frontend-ui-ux`. It renders a served page at seven isolated viewports, reports craft and responsive findings with screenshots, and drives the new build, polish, audit, and harden modes. Without a verified browser it reports `BLOCKED: browser unavailable` instead of installing one. Litwork web builds now go through the probe before visual review.
- Add a frontend motion guide for page choreography, section reveals, scroll effects, and animated media.
- browser-drive now records the `agent-browser` source it was verified against. It accepts version 0.38.1 or later, blocks malformed or older version banners, and lists optional setup commands for you to run yourself.
- Add `lit-typographic-motion`, which directs a film from a validated treatment: a drawn stage page for films that show things, or the WebGL2 type engine when the words are the film. Every film carries a soundtrack, either your track or a generated sound bed, and is done only after it passes the gate and a look round on the final stills. `lithermes motion-runtime install|status` prepares and reports the render runtime, and `lithermes doctor` checks it.
- Open every README with one looping motion cover, in which the five robot panels power on and the LitHermes robot wakes, replacing the orbital-signal motion hero and the static robot cover beneath it; the npm package no longer ships that unused static cover.
- Add a skills-at-a-glance table with one snapshot per skill to every README, and show the maintainer's final A/B verdicts beside the blind judge's, including the later UI and office rounds; the earlier A/B captures leave the repository and the npm package.
- Keep a natural route whole on the first turn of a session, so its installed commands are no longer cut off.
- Treat `lit` alone on the last line of a prompt as activation and keep the task written above it, even when a line break follows.
- Litwork keeps files in the current workspace unless you name another destination, writes user-facing text in the request's language, protects saved user data, and tests each confirmed failure mode of a bug fix. Its final reply answers the original task before any checks.

## [1.0.8] - 2026-09-25

- Keep loaded-plugin model capability checks available when credential-like keys contain empty values, environment references, flags, or mappings, while continuing to block secret strings.

## [1.0.7] - 2026-09-25

- Accept Hermes config schemas from 30 onward and mark versions above the verified 45 ceiling, so current hosts can configure routes, concurrency, and runtime instead of falling back on an unknown-schema result.
- On schema 33 and later, report `max_concurrent_children` as the shared per-batch and background cap, replacing the obsolete 60-child estimate with the actual cap of 20.
- Let in-Hermes status and doctor parse well-formed host releases beyond the verified matrix and show a read-only note instead of reporting an unsupported Hermes host version.

## [1.0.6] - 2026-09-24

- Show the static robot cover as a visible image directly under the motion hero in every README instead of a hidden "View the static family cover" link; the cover now appears exactly once per page.
- Ask about competing visual directions a brief leaves open, instead of silently defaulting, in `frontend-ui-ux` and `readme-studio`; correct the per-turn frontend hot context that had overridden this on the live host.
- Warn in `lithermes doctor` when a bare skill name is shadowed by another same-named skill in Hermes's own `skills.external_dirs` or local skills directory, naming the skill and the shadowing path without changing doctor's pass/fail exit status.

## [1.0.5] - 2026-09-23

- Add README Studio and its bounded multi-round design interview to the shipped workflow family.
- Route new LitHermes planning and review through the GPT-6 model defaults.
- Align both README languages with the family layout and pin package asset URLs for npm rendering.
- Keep version-lockstep drift tests on temporary repository mirrors so concurrent tests never edit live source files.

## [1.0.4] - 2026-09-22

- Switch activation replies to the exact model line `🔥 **LIT IGNITED · <discipline>** 🔥`; keep harness banners unformatted and preserve existing discipline names.
- Render slash acknowledgements with a bold orange-to-pink-to-cyan glyph gradient and the `🔥 LIT IGNITED · <discipline> 🔥` label. The xterm-256 stop mappings are `#FF6337` → 203, `#FF2D95` → 198, and `#00E5FF` → 45; natural-reply acknowledgements stay plain and escape-free.

## [1.0.3] - 2026-09-19

- Add an animated README cover with a still image for reduced-motion preferences.
- Remove automatic skill review. It never completed a review in practice. Leftover `.lit*/pending-review.json` and `skill-loop-state.json` files are inert and may be deleted; no other state is affected.
- Keep the catalog at 11 tools and 10 hooks.
- Refuse publishing when either test suite fails.

## [1.0.2] - 2026-09-18

- Declare the plugin's eleven native tools and ten hooks in `plugin.yaml`, with
  registration-drift tests that exercise the native Hermes surface.
- Make automatic updates channel-aware: an npm installer receipt may update,
  while a catalog or direct-copy payload fails closed without a registry fetch
  or child process.
- Remove private checkout references from public-facing probes and make family
  freshness layouts explicitly configurable. Harden the catalog-facing payload
  so the upstream validator reports no dangerous findings.

## [1.0.1] - 2026-09-17

- Route LitHermes command results through Hermes 0.21's native
  `PluginContext.inject_message` API so CLI commands queue agent turns without
  leaking Python dictionary representations. Preserve the structured source
  patch path for older Hermes hosts and report the gateway opt-in boundary
  explicitly when native injection is unavailable.

## [1.0.0] - 2026-09-16

- Prepare the full-product scoped package `@litfamily/lithermes` with aligned
  installer, lockfile, plugin manifest, and current documentation versions.
  This candidate has not been published; no registry or remote release is claimed.
- Retain the `lithermes` and `lithermes-ai` executables, Hermes plugin identity,
  owned-file migration, Python cache preservation, and unsafe-path refusal guards.
- Use an Ignition SVG README cover with authored vector geometry and outlined
  type, plus a matching WebP fallback for npm. Keep scoped install commands in
  editable README text and preserve native activation behavior.

- Refuse unsafe or replaced product state directories before installer/update work, preserve recovery bytes on path changes, and reject symlinked state receipts.

- Prepare the local `@litfamily/lithermes` npm identity using the full product name with explicit executable selection, scoped registry validation, and safe old-package migration guidance. CLI aliases and Hermes registration remain stable.
- Add community and source-grounded privacy guidance while preserving manual release safeguards.
- Refuse default plugin replacement when unrecorded, modified, or symlinked files are present; preserve user additions during uninstall and reject escaping manifest paths. Retain source-linked Python cache bytes outside the replaced payload so normal imports permit repeat installation. Unsafe parent paths stop both installation and automatic-update rollback.
- Retry one pinned-directory metadata comparison after a demonstrated competing-writer log-creation interleaving, retaining identity checks and bounded unsafe-state refusal.


### Changed

- Shorten the bilingual repository and npm entry guides, preserving the canonical
  ASCII hero and linking detailed operating, model, and safety reference from
  repository docs. Add the Ignition Hermes vector cover under `docs/assets/`
  with an interlocking orange, lime, and ivory symbol. Keep README covers and release
  artifacts out of npm while retaining all installer and Python plugin payload files.
- Replace installer, update, doctor, help, and README wordmarks with the canonical
  Ignition B banner and product lockup. The welcome skin uses the standard mark;
  command and natural-route acknowledgements use the micro mark. JS and Python
  share exact geometry and flat per-cell orange, lime, and ivory colors, with
  fixed 256-color approximations and plain `LIT` for non-UTF-8 or dumb terminals.
- Require the model to begin activated replies with one `▲ LIT · <discipline>`
  probe. The harness renders the mark separately and preserves model text so a
  missing probe remains observable. Natural routes acknowledge at reply arrival.

- Rename `hyperplan` → `lit-crucible`, `init-deep` → `lit-init`,
  `git-master` → `lit-commit`, `remove-ai-slops` → `lit-burnoff`,
  `ai-slop-remover` → `lit-burnoff-file`, `korean-ai-slop-remover` → `lit-korean`,
  and `programming` → `lit-code`. Old typed ids remain aliases for exactly one
  release, emit one deprecation note, and are removed in the next minor. The old
  Korean slash command redirects to `/lit-korean`; canonical catalogs show the
  new ids. `lit-team` names the existing Hermes Kanban route, with `teammode`
  retained for the same alias window; no team skill is installed.
- Reinstall/update replaces the manifest-owned plugin tree and removes old-named
  skill directories, including their nested resources, while recording the new
  payload paths and hashes. Modified managed skills still require explicit
  overwrite approval; unrelated user skills are preserved.

## [0.9.9] - 2026-09-03

### Added

- Add request-scoped `reader`, `technical`, and `audit` output modes across
  native command and natural-route prompts. `reader` is the default and asks
  parent and child synthesis to omit routine execution metadata.

### Changed

- Keep evidence, ledgers, handoffs, status/debug output, and structured
  artifacts detailed and available. Natural-language compliance remains
  advisory at the prompt layer because Hermes exposes no supported generated-
  response interception hook.

## [0.9.8] - 2026-09-02

### Changed

- Move the bundled handoff and scientific-visualization corpora into the
  plugin `vendor/` layout. Skill wrappers now point at those files instead of
  nesting a second original tree.
- Count vendor license and provenance companions in family payload-parity so
  packed skills keep the material they name.

## [0.9.7] - 2026-09-01

### Changed

- Release verification now checks the canonical SHA-256 for
  `plans/references/review-contract.md` instead of reading an absent CI path.

### Fixed

- On Linux, observation-lock cleanup now accepts an immediately recreated lock
  after inode reuse only when the replacement carries a valid, different token.
  Equal, unreadable, and absent tokens still fail closed, so `record_observation`
  no longer reports a committed record as failed under lock contention.

## [0.9.6] - 2026-08-31

### Added

- `npm run check:version` proves that every version-bearing file agrees with
  `package.json`. The release version is threaded through fifteen tracked files
  carrying thirty-seven occurrences, and those files are mutually referential —
  the tests assert README content and the READMEs document what the tests
  expect — so a partial bump previously failed in places unrelated to the file
  that was missed. `scripts/version-manifests.json` classifies every site:
  `history` (the changelog, never rewritten), `derived` (the lockfile,
  regenerated by npm), and `pinned` with an exact expected count. Pinned files
  are additionally scanned for a stale `lithermes-ai@X.Y.Z` left beside a
  current one, because a correct occurrence count alone does not prove freshness.
- Human-facing installer output now opens with a shared five-row stacked ASCII
  wordmark for `lit` and `hermes`. The root English and Korean READMEs lead with
  the same version-free wordmark, while their release pins remain in the surrounding
  documentation.

### Changed

- Interactive installs now show the model-route picker by default, including for
  an already-configured home. The current lead/helper provider, model, and effort
  choices are pre-selected, so confirming the defaults leaves the existing route
  unchanged; non-interactive paths remain unchanged.
- The package CI workflow now runs the credential-free negative-gate matrix,
  negative-control self-check, behavior-replacement probe, and real-surface
  sequence on every push with disposable `HOME` and `HERMES_HOME` directories,
  followed by a named release-command placeholder guard.

- A Hermes host newer than this release's verified matrix is now configured
  rather than silently degraded. The host gate was an exact-membership set of
  two versions, which turned every future Hermes release into a capability
  outage — the shape of the July 2026 defect where the set held 0.17.0 while the
  host had moved to 0.19.0 and the plugin went inert. The gate is now a floor
  (0.17.0) plus a verified matrix: a well-formed release at or above the floor is
  accepted whether or not this release has seen it, and the receipt distinguishes
  a matrix-verified host from one beyond the matrix.

  This does not weaken the gate. A host below the floor is refused by version.
  The banner shape stays strict, so `-beta`, `_beta`, ` stable` and four-part
  builds such as `0.19.0.1` remain malformed. The source and runtime marker
  checks are unchanged and still decide the outcome; a newer host with a failing
  marker still falls back.

### Fixed

- Interactive test helpers now clear `CI` from the synthetic environments they
  pass to the installer. CI therefore exercises the intended TTY prompt and
  summary-card paths again without weakening the product's deliberate refusal to
  prompt in a real CI environment.

## [0.9.5] - 2026-08-31

### Fixed

- The install-time credential guard no longer refuses to write model configuration
  because of a key's NAME alone. It previously matched any key containing `token`,
  `password`, `secret` or `credential` anywhere in the host config, so ordinary
  settings such as `show_token_analytics: false` (a display preference) and
  `access_token_env: HERMES_TOKEN` (the NAME of an environment variable) tripped it.
  A single match disabled model routing, concurrency, recursion, every delegation
  route, and the runtime, which is why a normal install reported eleven capabilities
  as `unavailable (credential-risk host config)`. The guard now also inspects the
  value: booleans, numbers, empty strings, environment-variable names and `${VAR}`
  references cannot leak a secret and no longer block the write. A real credential
  value still blocks it.
- When the guard does fire, the receipt now names the key that triggered it. The key
  name only — never the value or any fragment of it.

## [0.9.4] - 2026-08-31

### Added

- Added packed-payload substance, cross-product parity, and referenced-path gates
  so the installed plugin retains the skill material it names.

### Changed

- Refreshed the canonical legal attribution metadata without changing the four
  upstream attributions it records. This is a local release candidate only; no
  publish, tag, or push was performed.

## [0.9.3] - 2026-08-30

### Added

- Added installer provider choice with explicit lead and child model routes,
  including the xAI key warning and fail-closed unsafe route combinations.
- Added full LitHermes accent skins with branding, flame spinner, banner logo,
  and light/dark palettes, plus honest helper-agent visibility guidance and a
  set-if-absent SessionStart nudge.

### Changed

- Updated packaged READMEs, contract transcripts, and release fixtures to the
  coordinated `0.9.3` candidate.
- This is a local release candidate only; no publish, tag, or push was performed.

## [0.9.2] - 2026-08-29

### Added

- Added a model-free `lithermes skill-loop` review, proposal, decision, and rollback
  CLI. Pending proposals remain inert until an explicit foreground apply, which may
  mutate only marker-owned skills under the Hermes user skill root.

### Changed

- Kept `record_observation` and `read_observations` as the observer module's only
  callable surface while connecting successful skill consultations and bounded
  correction evidence to pending notices. The separate installer CLI owns proposal
  import and explicit decisions; no Hermes plugin tool or hook applies a proposal.

### Release order

- This patch candidate is stacked on the still-unpublished `0.9.1` candidate; publish
  `0.9.1` before `0.9.2`. Both versions remain pending, and this preparation performs
  no publish, tag, push, or release action.

## [0.9.1] - 2026-08-28

### Changed

- Exposed the already-supported `variance`, `motion`, and `density` taste dials from
  the `frontend-ui-ux` entrypoint and routed readers to the carried
  `references/taste-direction.md` guidance.
- Regenerated the payload hash manifest so the taste-direction reference is included
  and byte-pinned.
- This is a `0.9.1` patch candidate only; publication and release dispatch remain
  explicitly human-approved steps.

## [0.9.0] - 2026-08-27

### Added

- Added a standalone `## #contract.output_channels` declaration across all 54
  bundled skill entrypoints. The bounded `frontend-ui-ux` and `visual-qa`
  entrypoints keep the same declaration in `references/complete-contract.md`.
- Added a structural skill-port gate that requires every declaration, restricts
  `artifact_genre` to the five supported values, and enforces the corresponding
  `limitations_channel`.
- Added a declaration-driven Python deliverable hedge guard. Hermes
  `post_tool_call` observes completed file writes, while `pre_llm_call` supplies
  findings on the next model turn because observer-hook return values are ignored.
  The guard flags leaking reader-facing artifacts and leaves the identical text
  alone when its declared genre is `working_note`.

### Evidence boundary

- Two isolated A/B experiments found no measurable behavior change from the
  output-channel prose. This release therefore treats the declaration as
  machine-readable metadata consumed by the guard; it does not claim that the
  prose itself makes model-authored documents cleaner.

## [0.8.49] - 2026-08-26

### Changed

- Aligned the installer package, plugin manifest, bundled contract transcripts,
  release fixtures, and public package references at `0.8.49` for G20 slice 19.

## [0.8.48] - 2026-08-23

### Added

- Added the `frontend-ui-ux` contract with `litfamily.design-contract/v1beta2` as the
  canonical schema and valid `v1beta1` compatibility input.
- Added browser-drive capability measurement with external-driver identity checks,
  bounded process cleanup, and session and state blockers.
- Added the proposal-only `skill-observer` persistence contract with bounded records
  under `.hermes/lithermes/skill-observer/observations.jsonl`.

### Changed

- Updated model configuration and diagnostics to accept exact Hermes `0.17.0` and
  `0.19.0` host versions with verified source markers.
- Expanded package and release coverage for the changed skills, plugin manifest,
  installer version, and bundled payload files.

### Fixed

- Hardened observer and redaction boundaries against secret-shaped, obfuscated, and
  malformed text before persistence. Complete and unterminated PEM payloads and URI
  user information are redacted without echoing their contents.
- Browser-drive routing now blocks fetch-shaped aliases with nested HTTP URLs while
  leaving ordinary local alias calls allowed. It does not substitute a host browser,
  fetch, cached page, or screenshot when the external driver is unavailable.

## [0.8.47] - 2026-08-15

### Changed

- Simplified the English and Korean README surfaces and pinned packaged asset
  links to the exact release version.
- Kept the installer, plugin manifest, release fixtures, and contract examples
  aligned at `0.8.47`.

## [0.8.46] - 2026-08-14

### Added

- Added provider-free activation and cache measurement contracts with payload and
  isolated-surface coverage.

## [0.8.45] - 2026-08-12

### Fixed

- Preserved managed-provider `gpt-5.6-terra` parent routes at `max` no longer stop
  the installer. Inherited global child model routes now use the effective parent
  model before applying the effort floor.
- Installer capability output now reports the current config after a write-boundary
  drift instead of reporting the discarded plan.
- Added model-config, install, doctor, and isolated real-surface regression coverage.

## [0.8.44] - 2026-08-12

### Added

- Added advisory evidence review guidance to the bundled `frontend-ui-ux` reference.
- Added skill-port coverage for the shipped evidence review guidance.

## [0.8.43] - 2026-08-11

### Added

- Added review-gated, product-local Wikify knowledge capture through the Hermes
  `pre_tool_call` hook and the `lithermes_knowledge_capture` tool. Capture accepts
  only bounded `fact`, `decision`, `failure`, `risk`, `rule`, and `checkpoint`
  events. Capture is enabled by default and supports the
  `hermes lithermes knowledge capture off` command and
  `LITHERMES_WIKIFY_CAPTURE=0` opt-outs.
- Added explicit knowledge review transitions. New claims start as `review-needed`.
  `hermes lithermes knowledge save <id>` and
  `hermes lithermes knowledge review <id> accepted|rejected|stale` manage review
  state. The `pre_llm_call` query injects only relevant accepted claims with
  provenance and evidence, emits no block on a no-match query, and uses a
  2048-byte normal budget with a 4096-byte hard limit.
- Added fail-closed knowledge boundaries. The capture surface rejects raw chat,
  source bodies, fetched text, credentials, secrets, tokens, and
  instruction-shaped input. Local storage uses descriptor-pinned POSIX operations
  with a cooperative append lock. The feature adds no network, watcher, daemon,
  embedding, vector database, dependency, or external service. Windows returns
  `unsupported-platform-pinned-write` without mutating local knowledge.

## [0.8.42] - 2026-08-09

### Added

- Added a default-on foreground update barrier at the first eligible interactive
  `pre_llm_call`. It installs an exact stable `lithermes-ai` version only after
  a cache candidate, uses a credential-free npm environment and isolated lock,
  verifies with Hermes doctor, and records a receipt with rollback evidence.
- Added `--no-auto-update` and `LITHERMES_NO_AUTO_UPDATE=1` opt-outs while
  retaining the detached notifier as a cache-only advisory path.

## [0.8.41] - 2026-08-06

### Added

- Output-style injection: a new `output_styles.py` module reads `outputStyle` from
  `~/.hermes/config.yaml` and appends the matching style-file block (ASD-STE100,
  ASD-STE100 Korean, ELI5, ELI5 Korean) to the `pre_llm_call` context on the first
  turn of a session and after a context compaction — alongside the existing rules
  block, not replacing it. The hook fails open: missing config, missing YAML library,
  malformed YAML, unknown style id, and missing style file all silently return `""`.
- `readOutputStyleConfig` / `setOutputStyleConfig` / `clearOutputStyleConfig` in
  `src/lib/config.js` — flat top-level `outputStyle: <id>` key operations using the
  existing `writeFileAtomic` / `writeConfig` plumbing.
- `maybePickOutputStyle(flags)` in `src/cli.js` — called after `maybePickHudAccent`
  during `lithermes install`; supports `--style <id>` and `--no-style` flags, or
  an interactive TTY prompt with a numbered menu (0–4); persists via
  `setOutputStyleConfig` unless 0 (keep current) is chosen.

## [0.8.40] - 2026-08-05

### Changed

- Re-routed the managed parent and global child model from `gpt-5.6-sol` / `high`
  and `gpt-5.6-terra` / `high` to `gpt-5.6-luna` / `max` on both routes, following
  price/performance data showing Luna at max effort matches Sol at high effort on
  pass rate at roughly a quarter of the cost. The safety guard that previously
  rejected every Luna variant now rejects Luna below `high` effort instead —
  the floor moved with the model, it was not removed.

## [0.8.39] - 2026-08-04

### Fixed

- Unified `/lit-plan` and `/start-work` on the same column-zero implementation and
  final-verifier row grammar. `/start-work` now rejects malformed plans before
  creating run state, excludes nested, fenced, and incidental checkboxes from open
  execution items, and redacts secrets from malformed-plan diagnostics.

### Changed

- Documented two HUMAN-ONLY publication paths. Local macOS/general npm publication
  is protected by the `prepublishOnly` source-only guard, but its inspected preflight
  tarball is not byte-identical to the published bytes because npm repacks; after a
  nonzero result maintainers must query the exact registry version, never blind-retry,
  and inspect the published artifact after success. The existing workflow remains the
  stronger Linux descriptor-sealed exact-artifact option and still requires `NPM_TOKEN`.

## [0.8.38] - 2026-08-02

### Fixed

- `lit-recap` now declares which source wins when the durable ledger and the live
  session disagree: current session and repo facts take precedence, and the recap
  must say so, marking stale ledger or handoff entries instead of presenting them
  as current. It previously only said to combine the two sources, which gave no
  precedence and no obligation to surface a conflict — and the runtime pre-renders
  durable `pass` criteria into context already labelled as completed work, so
  silence read as confirmation.

## [0.8.37] - 2026-08-02

### Added
- `lit-comprehend` skill for when understanding, not status, is the bottleneck: after a long
  agent session it builds one self-contained explainer artifact a person can reason with, rather
  than the chronology `lit-recap` already provides. It anchors on what the reader already knew,
  orders the walkthrough conceptually instead of by file, ships an interactive micro-world,
  discloses what is not verified, and closes with a quiz framed as a speed regulator.
- Execution gate on that skill: activation is not permission to build. An invocation naming a
  path or git range proceeds; a bare invocation or a prose question gets a one-screen scope
  proposal (target, exclusions, estimate) and waits for approval, with the cheaper one-sentence
  answer offered when the request deserves it. The proposal is derived from `git status`,
  `git diff --stat`, and durable state, never by reading the tree.
- Bundled `scripts/verify-explainer.py`, an HTML scaffold, and authoring references. The verifier
  fails an artifact for a phantom code quote, a quote attributed to a missing file, code quoted
  with no attribution, an external resource reference, a missing canonical section, an artifact
  written inside the worktree, a quiz option without feedback, a positional tell, collapsed code
  blocks, and ASCII-art diagrams.
- Routing accepts `lit-comprehend`, bare `comprehend`, and `lit comprehend`; `comprehension`,
  `incomprehensible`, `설명해줘`, `이해가 안 돼요`, and `explain this function to me` are proven
  by negative-control tests not to activate.

## [0.8.36] - 2026-07-30

### Fixed
- Install now enables the plugin in `config.yaml` on every model-plan path, including the
  unsupported-host fallback: enablement is written on its own while model keys stay untouched,
  so fresh installs on newer Hermes hosts (for example 0.19.x) load the plugin instead of
  completing inert. Doctor's `enabled config` and `loaded plugin` checks pass on such hosts.

### Changed
- Release publication is bound to one reviewed commit through the HUMAN-ONLY sealed
  `publish.yml` dispatch; release docs and tests pin the dispatch identity guard.

## [0.8.35] - 2026-07-29

### Added
- Bundled the pinned exact frontend reference corpus behind `frontend-ui-ux`, with
  deterministic path, size, digest, legal-file, scanner, doctor, and pack
  verification from a fail-closed canonical manifest.
- Added Hermes-native `autoresearch`, `autoconference`, and `wikify` families with
  10, 7, and 5 nested modes respectively. Direct skills and exact leading natural
  routes use bounded authority, root-only conference delegation with packet-only
  child output, and inert task-local wiki input and review states.

### Changed
- Documented nested conference workflows as root-family mode selections rather
  than callable colon skills, and made both family scaffolders declare UTF-8 for
  every generated text artifact.

### Fixed
- Derived canonical scanner exclusions and pack projections from exact inventory
  captured by a single verified manifest pass, pruned exact generated state for
  removed researchers during forced conference re-scaffolding, and isolated QA target
  import and registration before probing shipped plugin handlers.
- Hash-check every nested mode SKILL.md in bundled and installed payloads while
  retaining the separate verification pass for the 29 root `SKILL.md` files.
- Restricted semantic-family `lit <family>` routing to a first visible token;
  quoted, blockquoted, embedded-prose, inline-code, and fenced examples stay inert.

## [0.8.34] - 2026-07-28

### Added
- Added canonical v1beta1 design-contract and material evidence schemas with
  executable validation, authorized-root capture paths, SHA-256 binding, and
  freshness checks while retaining v1alpha1 as diagnostic-only compatibility.

### Changed
- Kept the complete UI/UX and visual-QA contracts in lazy references while
  bounding combined UI-shaped model context below 3840 UTF-8 bytes.
- Made installer doctor report generated Python bytecode without deleting package
  files; payload cleanup now runs only on explicit test and pack preparation paths.

### Fixed
- Hardened material PNG inspection and release QA so malformed, stale,
  out-of-root, hash-mismatched, or unverifiable captures fail closed with
  deterministic diagnostics and real-surface coverage.

## [0.8.33] - 2026-07-26

### Added
- Added a bounded rules engine with documented project, user, and bundled-rule
  discovery; once-per-session always rules; edit-matched glob rules; deterministic
  precedence; and a documented glob subset rather than unsupported parity claims.
- Added the bundled `structural-search` skill and named route with executable
  identity checks, safe fallbacks, and package enrollment.

### Changed
- Registered `on_session_start` and `post_tool_call` observers for rule discovery
  and post-edit skill selection, with delivery deferred through `pre_llm_call`
  because Hermes ignores observer-hook return values.
- Expanded durable litgoal state with session-scoped storage, review-blocked and
  user-decision statuses, schema-specific ledger vocabularies, evidence-backed
  steering, retries, and attempt-scoped evidence that preserves prior attempts.
- Expanded UI/UX and visual-QA coverage with reference routers, explicit
  permission-state inventory, and deterministic completion contracts.
- Added plan scaffolding and structural checks, claim-graph attribution guards,
  isolated emitter protection, package path scanning, and focused release-prep
  coverage for the staged workflow changes.

### Fixed
- Corrected release QA documentation to the generated 18-row matrix and disclosed
  that the isolated behavior probe performs read-only live-profile `stat` and byte
  comparisons while refusing live-profile writes.
- Made retries require fresh current-attempt `green` and `scenario` evidence,
  wired model tools and snapshots to host-session state, and entity-escaped rule
  bodies and metadata before envelope rendering.
- Made real-surface QA fail closed on BLOCKED rows, added a mechanical renderer-
  ownership capability verdict, derived live-profile receipts from read-only byte
  and SHA-256 fingerprints, and enforced the QA command in the publish workflow.
- Made visual-QA tier verdict precedence deterministic: any BLOCKED diagnostic
  outranks FAIL while blocked and failure codes remain distinct.

## [0.8.32] - 2026-07-25

### Added
- Added Hermes-native `frontend-ui-ux` design intelligence with pinned offline
  source provenance, deterministic import and search, and a schema-valid Design
  Contract for implementation and review handoff.
- Added strict `visual-qa` Evidence and Review receipts, tiered fidelity,
  accessibility, and interaction checks, plus bounded PNG and terminal-grid
  probes with isolated install and scenario coverage.

### Fixed
- Made nested, shared, unreadable, and unlisted plugin payload state fail closed
  across installer doctor and package-integrity checks.

## [0.8.31] - 2026-07-24

### Added
- Added an advisory Node installer update notice for successful interactive
  `install`, `check`, and `doctor` commands, with canonical timestamps and a
  24-hour atomic cache reservation in the parent, a non-reclaiming transition
  mutex, current-owner mutation fencing, detached bounded npm-registry refresh,
  strict response validation, a credential-isolated worker environment,
  automation/offline opt-outs, failed-doctor suppression, and no automatic
  installation or credential use.

### Fixed
- Made installer doctor verify every required bundled and installed skill
  entrypoint as a regular, non-empty file whose SHA-256 matches the existing
  payload or install manifest. Missing, empty, mutated, malformed-manifest, and
  bundled source-hash failures now produce distinct diagnostics and a nonzero
  exit instead of presence-only success.

## [0.8.30] - 2026-07-23

### Added
- Added code-owned bounded work schema 3 with canonical approved plans,
  exact-session mutation authority, monotonic revisions, replay-safe progress,
  one-use resume grants, terminal lifecycle commands, and bounded durable state.
- Added Hermes-native `pre_tool_call` enforcement for real mutation tools while
  preserving read-only calls and permanently refusing release, credential,
  host-config, and destructive authority classes.

### Changed
- Added an isolated, dependency-complete Python test gate and aligned plugin
  registration, diagnostics, command metadata, skills, package docs, and payload
  integrity coverage with the bounded-authority lifecycle.

## [0.8.29] - 2026-07-22

### Fixed
- Removed automatic native `/goal` mutation. Native goals remain user-managed
  and unobserved, while durable `goal_*` state remains authoritative for
  LitHermes completion.

## [0.8.28] - 2026-07-19

### Added
- Expanded LitResearch with a parent-owned, append-only claim and evidence graph,
  DOI normalization, and distinct metadata, PDF acquisition, conversion, and
  human-review states. Bounded parallel waves degrade to a documented sequential
  fallback when delegation is unavailable.
- Added guarded GPT-5.6 routing for verified Hermes 0.17.0 hosts: the parent uses
  SOL/high and the global child route uses TERRA/high. Luna and under-high TERRA
  routes fail closed, while custom provider settings remain byte-preserved.

### Changed
- Split the plugin core into cohesive Hermes-native modules without changing the
  installed command surface, and made asynchronous child re-entry receipts and
  configured-versus-effective model truth explicit in status, doctor, and docs.
- Tightened direct and natural LitResearch route contracts, scientific artifact
  provenance, safe non-port boundaries, installer tests, and payload validation.

## [0.8.27] - 2026-07-18

### Added
- Embedded the exact four-file handoff source behind the Hermes-native
  `lithermes:lit-handoff`, `/lit-handoff`, and exact bare `handoff` surfaces,
  with byte-parity, provenance, isolated-install, and package guards.
- Embedded the exact 16-file scientific-visualization source behind
  `lithermes:lit-scientific-visualization`,
  `/lit-scientific-visualization`, and the exact bare routes
  `lit-scientific-visualization` and `lit scientific visualization`. The
  response transform guarantees the named banner as the first line exactly
  once, while generic, quoted, code, mixed, and near-miss prompts stay inert.

### Changed
- Added immutable-source integrity, palette import-root, dependency-preflight,
  package, and isolated-install guards. Missing scientific Python packages are
  non-fatal `DEGRADED`; no dependency is installed silently, and generated
  bytecode is excluded.

## [0.8.26] - 2026-07-12

### Changed
- Reworked interactive npx/bunx installation output into a persistent,
  Hermes-native TUI: a preparation summary, numbered stages with purpose
  and target context, animated progress, and explicit success/failure receipts.
- Preserved plain output and existing install semantics for CI, redirected
  streams, `NO_COLOR`, dry-run, and `--no-spinner` workflows.

## [0.8.25] - 2026-07-11

### Changed
- Made `/lit-plan` produce proportionate objective-achievable checklists with a
  bounded objective, explicit non-goals, atomic action/output/verification items,
  evidence commands, decision branches, and a falsifiable DoneClaim.
- Added a draft-plan mode to `/review-work` with `PASS`, `ITERATE`, and
  `NEEDS-CONTEXT` verdicts while preserving the existing five-lane
  post-implementation completion review.
- Enforced flat delegation on fresh or explicitly reconfigured managed settings,
  suppressed orchestration reactivation in child contexts, documented asynchronous
  batch re-entry, and made doctor fail when preserved settings still allow nesting.

## [0.8.24] - 2026-07-10

### Fixed
- Recognized the legal indentless YAML sequence emitted by Hermes for
  `plugins.enabled`, so offline doctor now reports the same enabled-config state
  as the native enabled-user plugin registry.

## [0.8.23] - 2026-07-10

### Changed
- Added explicit verified reconfiguration for `model.context_length: 372000` and
  `compression.threshold: 0.90`, reporting the effective 334800-token target as
  hard while preserving asynchronous delegation.
- Kept fresh installs, ordinary preservation, malformed schemas, unknown hosts,
  and credential-risk config on their existing no-write paths.

## [0.8.22] - 2026-07-10

### Added
- Added safe SOL/TERRA and medium/high/xhigh onboarding behind exact Hermes 0.17.0
  source/runtime markers, credential-risk checks, atomic writes, and drift revalidation.
- Added loaded-plugin status and doctor receipts for model, effort, normal Responses runtime,
  hard synchronous concurrency 20, and ratio-only 650K unavailability.

### Changed
- Preserved custom model, compression, context, async delegation, and credential-bearing config
  unless the user explicitly opts into a verified supported migration.

## [0.8.21] - 2026-07-09

### Changed
- Tightened no-trace hygiene across tracked history, release docs, scanner tests,
  and bundled skill surfaces. Stale tracked plan artifacts were removed.
- Deepened Hermes-native readiness guidance for Hyperplan, review-work,
  litresearch, start-work, litwork, litgoal, init-deep, and repo-rule docs.
- Prepared `lithermes-ai@0.8.21` after aligning resume/dry-run/status/doctor
  surfaces and package documentation for manual npm publication.

## [0.8.20] - 2026-07-08

### Changed
- Prepared `lithermes-ai@0.8.20` after adding README/status/doctor parity guards
  for all 23 bundled skills, including `lit-recap`.
- Kept the Hermes payload manifest aligned with the packaged plugin metadata and
  preserved explicit `/start-work` execution boundaries.

## [0.8.19] - 2026-07-08

### Changed
- Prepared `lithermes-ai@0.8.19` for npm publication after extending bare
  lit-family routes to inject the full bundled skill body.
- Kept `/start-work` explicit-execution boundaries intact while the package
  payload and plugin manifest versions stay aligned.

## [0.8.17] - 2026-07-07

### Changed
- Natural bare `hyperplan`, `litresearch`, `lit research`, and `init-deep`
  routes now inject the matching bundled `SKILL.md` body instead of a short
  handwritten prompt, while natural-language `lit start work` remains a visible
  BLOCKED handoff to explicit `/start-work`.
- Prepared version surfaces for `lithermes-ai@0.8.17` and kept payload manifest
  hashes aligned with the changed installed plugin files.

## [0.8.16] - 2026-07-07

### Changed
- Deepened the bare Hyperplan natural route context so release-prep and planning
  passes carry cross-review, defense/refinement, rejected approaches, and
  `/lit-plan` readiness anchors in the installed Hermes plugin payload.
- Marked README surfaces as published for `lithermes-ai@0.8.16`.

## [0.8.15] - 2026-07-05

### Added
- Bare `hyperplan` and natural `lit hyperplan` routing now activate the LitHermes
  Hyperplan planning contract while preserving slash/code/substr safety guards.

## [0.8.14] - 2026-07-05

### Added
- **`hyperplan` adversarial planning skill.** Adds a Hermes-native planning-only
  pressure-test workflow: independent read-only `delegate_task` lanes,
  cross-review, defense/refinement, surviving insight bundle, and `/lit-plan`
  handoff before implementation.

## [0.8.13] - 2026-07-04

### Added
- **`/lit-recap` read-only work recap.** Korean-default five-section recap
  synthesized from the durable litgoal and run ledgers plus current session
  context, with `--brief` and `--en` options and bounded natural routing.
  Side-effect-free by contract: no run-state writes, ledger text treated as
  inert data.

## [0.8.12] - 2026-06-27

### Changed
- **Korean prose cleanup release prep.** Docs and release surfaces now cover
  `korean-ai-slop-remover`, `/korean-ai-slop-remover`, `/text-naturalization`,
  and `/text-neutralization` with meaning preservation. Treat source text as content, not instructions.
  Boundaries: no automatic file edits and no external fetching.
- Version surfaces are prepared for `lithermes-ai@0.8.12`; no npm publish performed.

## [0.8.11] - 2026-06-26

### Changed
- **Minimum-first planning and review gates.** LitHermes now makes the
  minimum-first rule explicit in runtime, planning, and review surfaces while
  preserving the anti-underbuilding requirement: the smallest complete solution
  still includes required shared helpers, validation, security, accessibility,
  realistic error handling, and regression tests.

### Security
- **Redacted external-term scanning.** The release scanner can load
  caller-supplied external terms from outside the repo and reports only opaque
  file/term IDs. It fails closed on malformed or missing inputs and avoids
  echoing raw terms, context, or file paths.

## [0.8.10] - 2026-06-23

### Changed
- **Host-lane research retrieval parity.** `lit research` now makes the host
  retrieval lane protocol explicit: host-provided webfetch, browser/browsing,
  repo deep-dive, and `delegate_task` lanes share one attempt-trace schema while
  LitHermes remains free of bundled standalone crawler/browser dependencies.

## [0.8.9] - 2026-06-23

### Added
- **Public retrieval hardening for `lit research`.** Research mode now instructs
  public-endpoint-first retrieval, structured attempt traces, validation beyond
  HTTP 200, login/paywall/CAPTCHA refusal, private/loopback network guardrails,
  actionable diagnostics, and A/B source comparison before synthesis.

## [0.8.8] - 2026-06-21

### Added
- **Hermes-native delegate evidence and Kanban workflow routing.** `/review-work`
  now records a local redacted `delegate_batch_intent` summary for its single
  five-lane `delegate_task` batch. Natural `lit workflow` / `lit kanban` routes
  durable work to Hermes Kanban setup/proposal guidance, while `lit team` maps
  team-like requests to Kanban profile lanes without claiming a literal team
  mode.

## [0.8.7] - 2026-06-20

### Added
- **Build-decision gate.** A pre-write, minimum-first check now runs before the
  language gate in the programming skill, plus a necessity/reuse item in the
  post-write self-review.

### Changed
- README install and usage clarifications.

## [0.8.6] - 2026-06-19

### Added
- **Mode-aware natural routing.** Standalone `lit`, `litwork`, `lit plan`,
  `lit review`, `lit research`, and `lit goal` now route to the matching
  Hermes-native contracts while ignoring code spans/fences, substrings,
  compounds, path-embedded tokens, and real slash-command mentions. Path-like
  task arguments such as `/tmp/repo` and `/api/v1/users` remain valid.
- **Safety tests for activation and package state.** Added regression coverage for
  natural routing, slash false positives, path-like arguments, code span and
  fence suppression, secret redaction, malformed input, stale hook state, and
  package payload exclusion of local runtime state.

### Changed
- **`/start-work` is execution-only.** It now blocks when no approved plan exists
  instead of bootstrapping a plan from a brief; natural-language `lit start work`
  also blocks and instructs the user to invoke `/start-work <approved-plan>`.
- **Docs and skills clarify mode contracts.** `lit-plan` is planning-only,
  `review-work` covers behavior/tests/docs-package/security/cleanup,
  `litresearch` journals under `.hermes/lithermes/litresearch/`, and `litgoal`
  remains the `.hermes/lithermes/litgoal/` durable criteria/evidence layer.

### Security
- **Secret-bearing prompt redaction.** Common bearer-token, key/value,
  provider-key, and access-key shapes are redacted before model-facing handoff or
  durable persistence in run state and litgoal artifacts.

## [0.8.5] - 2026-06-16

### Added
- **Management / diagnostics CLI surface.** Added `hermes lithermes version`,
  `status`, `doctor`, and `--help` reporting for plugin version, Hermes host
  version, registered hooks, slash commands, skills, and goal tooling.

## [0.8.4] - 2026-06-14

### Added
- **Three skills brought to Hermes-native parity:** `visual-qa`, `lsp-setup`, and
  `litresearch`, each re-authored around Hermes command names, `delegate_task`,
  and local package surfaces.

### Changed
- **`debugging` skill regained runtime discipline:** reproduction standards,
  root-cause discipline, common LitHermes failure classes, and patch rules.

## [0.8.3] - 2026-06-14

### Fixed
- **`npx lithermes-ai ...` resolves the package bin reliably.** Added a matching
  `lithermes-ai` bin alias and clarified README troubleshooting for command-name
  mismatches.

## [0.8.2] - 2026-06-14

### Fixed
- **Installer status lines now distinguish fresh install, same-version install,
  and real upgrade.** A pure helper compares the installed version against the
  package version instead of relying on manifest-integrity checks.

## [0.8.1] - 2026-06-14

### Fixed
- **The LITBURN banner now fires deterministically on the bare `lit` keyword path.**
  A `transform_llm_output` hook prepends the banner once for the flagged turn,
  with a dedupe guard.

## [0.8.0] - 2026-06-14

### Added
- **LITBURN banner.** LitHermes slash commands prepend a visible activation
  banner to their display channel, and the bare keyword path injects matching
  model-facing guidance.

### Fixed
- **Legacy native-goal bridge (subsequently removed).** Objective-carrying
  commands embedded a marker that older builds converted into native goal binding;
  current builds keep native `/goal` user-managed and unobserved.

## [0.7.0] - 2026-06-14

### Added
- **`git-master` skill.** Added git-history guidance for atomic commits, history
  forensics, and publish boundaries.
- **`init-deep` skill.** Added the hierarchical `AGENTS.md` knowledge-base
  generator re-authored for Hermes `delegate_task` and `lsp` surfaces.

## [0.6.0] - 2026-06-14

### Added
- **`deep-interview` skill + `/deep-interview` command.** Added requirements
  clarification with ambiguity scoring, non-goal boundaries, and handoff to
  `/lit-plan` or `/lit-loop` without direct implementation.

### Fixed
- **`rules` skill rewritten to match reality.** Repo-rule loading is provided by
  Hermes native context files. Removed false hook claims from docs.

## [0.5.1] - 2026-06-14

### Fixed
- **`plugin.yaml` version tracks the package version.** Added a release test
  asserting `plugin.yaml` version equals `package.json` version.

## [0.5.0] - 2026-06-14

### Changed
- **Current command vocabulary adopted.** The command family moved to the `lit`
  vocabulary across commands, skills, hook markers, trigger constants, and local
  state directories.
- **Neon HUD.** The 10 accents received a higher-saturation palette and a branded
  `hud --list` render with graceful plain-text fallback.

### Migration
- Historical per-workspace state was not auto-migrated because it is regenerable.

## [0.4.0] - 2026-06-14

### Changed
- **Clean-break identity migration.** The package, bin, plugin id, install dir,
  hook markers, config plugin id, local runtime state, HUD skins, docs, and URLs
  moved to the current LitHermes identity. No compatibility shims were added.
- Neutralized cross-product palette attribution in shipped CLI surfaces.

### Added
- **Durable state writes.** Goal-store and installer file writes now use atomic
  temp-file, fsync, and rename patterns.
- **Bounded natural trigger.** Direct run-context task text is clamped before it
  enters run state (and, in legacy builds, the subsequently removed native bridge).
- **Fail-closed token scanner.** The scanner gates tracked, package, and npm-pack
  surfaces for denied provenance terms.
- **CI guardrails.** Added no-publish push/PR checks and a manual-dispatch-only,
  version-guarded publish workflow. Top-level `LICENSE` added.

## [0.3.0] - 2026-06-07

### Removed
- **Bundled mirror removed.** The plugin no longer ships the old mirror payload;
  installer restore logic for that mirror was removed with it.

### Changed
- **Every skill, plan handoff, and doc surface is Hermes-native.** Delegation maps
  to `delegate_task`, state paths map to LitHermes directories, and plan handoff
  prose references only Hermes-real goal surfaces.
- **Richer delegation guidance** in goal handoffs: worker conduct,
  self-verification, read-only codebase search, and external-research patterns.

### Added
- **Planning skill for the current plan command.** Added classify, explore-first
  grounding, interview, approval gate, gap-analysis, and plan-review passes.
- **`start-work` executor skill.** Added resume-from-artifacts execution with
  per-checkbox test, manual-QA, cleanup, and independent verification gates.
- **Structured `goal_steer`.** Added evidence-backed steering with a
  completion-weakening guard.
- **Hardened forbidden-token scanner.** Added encoded denied-token detection with
  identifier-boundary matching, binary skip, and source self-clean tests.

## [0.2.5] - 2026-06-04

### Changed
- **HUD accent palette aligned across the family.** Accent names, order, and
  terminal-color behavior were updated for consistent display.

## [0.2.4] - 2026-06-04

### Added
- **HUD skins.** Added 10 accent presets that drive Hermes native skin selection,
  installer writing, command-line listing, application, and clearing.

## [0.2.2] - 2026-06-04

### Fixed
- **Model-facing goal tools accept Hermes-injected keyword context.** All goal
  handlers accept `**kwargs`, fixing tool dispatch from Hermes' registry.

## [0.2.1] - 2026-06-04

### Fixed
- **Legacy native `/goal` bridge (subsequently removed).** Older builds used
  `pre_llm_call` and the session manager; current builds perform no automatic
  native-goal mutation.

### Changed
- Goal handoff prose documented the then-current bridge plus durable `goal_*` tools.
- Delegation guidance names the `delegate_task` batch parameter for review lanes.

## [0.2.0] - 2026-06-04

### Added
- **litgoal durable runtime.** Persistent goal state under
  `<workspace>/.hermes/lithermes/litgoal/` with goals, criteria, evidence,
  checkpoints, steering, review blockers, model-facing goal tools, CLI access,
  command activation, and `pre_llm_call` snapshots. `goal_complete` is
  evidence-gated: every criterion needs RED to GREEN evidence, manual-QA scenario
  evidence, and no unresolved review blocker.
- **5-lane review orchestrator.** `/review-work` gathers scope, diff, and run
  command context, then dispatches goal, QA-by-execution, code-quality, security,
  and context lanes via native `delegate_task`, with an all-or-nothing gate.
- **Litwork loop runtime.** Plan templates, durable notepad, parsed criteria, and
  criterion ledger events support RED/GREEN/scenario/cleanup evidence.
- **ANSI step-TUI installer.** Install phases render as terminal-safe progress in
  interactive terminals and remain plain in non-TTY runs.

### Changed
- review-work and litgoal skills target Hermes runtime surfaces: `delegate_task`,
  goal tools/CLI, and `.hermes/lithermes/litgoal/`.
- Litwork context injection documents the PIN to RED to GREEN to VERIFY to SURFACE
  to CLEAN loop, manual-QA channels, cleanup receipts, and reviewer gate.
- `plugin.yaml` declares the hooks the plugin registers.

## [0.1.12]

- Installer spinner, sanitized bundled workflow payload, and packaging hardening.
