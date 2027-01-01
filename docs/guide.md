# LitHermes operating guide


`@litfamily/lithermes` is published on npm, and the commands below install its latest release.

[Start here](../README.md) · [한국어](./guide.ko.md)

## What it is

LitHermes is the Hermes Agent plugin distributed as `@litfamily/lithermes`. It keeps planning, execution, review, evidence, and handoff as separate modes so a task can stop safely and resume with a visible record.

The plugin is reversible. It installs into `~/.hermes`, does not contact Telegram during installation, and does not claim a native Hermes team mode. Gateway aliases map to Hermes' existing dispatch surface.

```mermaid
flowchart TD
    R["a request<br/>make it better"] --> DI["<b>deep-interview</b><br/>turn it into a decision-complete brief"]
    DI --> P["<b>lit-plan</b><br/>objective · non-goals<br/>action / output / <b>binary verification</b>"]
    P --> GATE{"user approves?"}
    GATE -->|no| P
    GATE -->|yes| SW["<b>start-work</b><br/>execute one slice"]

    subgraph LOOP["each slice: RED to GREEN to SURFACE to CLEAN"]
        SW --> RED["failing test first"]
        RED --> GREEN["smallest change that passes"]
        GREEN --> SURF["exercise the <b>real surface</b><br/>not just the test"]
        SURF --> CLEAN["tear down · cleanup receipt"]
    end

    CLEAN --> EV{"evidence complete?"}
    EV -->|"tests only"| SW
    EV -->|"artifact + receipt"| RW["<b>review-work</b><br/>scope · evidence · payload<br/>security · real surface"]
    RW -->|findings| SW
    RW -->|clean| HO["<b>lit-handoff</b><br/>resumable packet"]

    style GATE fill:#fff3cd,stroke:#856404
    style EV fill:#fff3cd,stroke:#856404
    style SURF fill:#d4edda,stroke:#155724
    style RW fill:#d1ecf1,stroke:#0c5460
```

> **How to read the loop:** plan approval is a real gate, with a binary check named for every item. A slice closes only after the Hermes surface produces evidence and temporary QA resources are torn down; passing tests alone is not a handoff.

## Quick start

Run a read-only check first:

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor
bunx --package @litfamily/lithermes lithermes doctor
```

Install the plugin:

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes
```

For a non-interactive first install, approve both layers:

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes
```

The first `--yes` approves `npx` package execution. The second approves LitHermes writing Hermes configuration. The npm package is `@litfamily/lithermes`; `lithermes` is the installed binary name.

Useful variants:

```sh
bunx --package @litfamily/lithermes lithermes install --yes
npx --yes --package @litfamily/lithermes@latest -- lithermes install --dry-run
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes --no-spinner
npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes
```

Without `--yes`, an install in a terminal asks its questions on cards: the provider and model for the agents, the same for the helpers, a last look at that route, then the HUD accent, the reply style and the finish bell. Each card says what the answer changes and marks the default. Use the arrow keys or `j`/`k` to move, a number to jump, `Enter` to take the highlighted choice, and `y` or `n` on the yes/no card. Nothing is written until you confirm the model route; Ctrl+C or Ctrl+D before that leaves your Hermes home untouched. After an answer the card folds to one line, and a closing card lists what was installed, with warnings first, then the settings and what to do next, or says `INSTALL STOPPED`, at which stage and why. Pills, buttons and the highlighted row have round ends when your terminal can draw them and square ends otherwise, by the same rule as the [goal card](#the-goal-card-in-hermes---tui).

`--yes` shows `PREPARING INSTALL` and finishes with an `INSTALL RECEIPT` or an actionable `INSTALL STOPPED` panel. With `NO_COLOR` the cards stay, without colour. For plain numbered prompts, for example with a screen reader, add `--no-spinner`; a dumb terminal or a window under 40 columns or 12 rows gets them too. Redirected output, CI, dry-run, and `--no-spinner` remain plain and script-safe.

`--yes` asks nothing, also in a terminal: the reply style and the HUD accent stay as they are unless `--style ID` or `--hud <accent>` names one. The install also adds the icon font for the [round ends of pills and gauges](./install.md#install) where none is here, and every install ends with a `ROUND_ENDS:` line.

## First use

Restart the Hermes CLI or gateway after installation, then try:

```text
/lit 이 폴더에 뭐가 있는지 정리해줘
/lit-loop run repo QA and summarize the evidence
/lit-plan make a safe release plan for this package
```

Every activation displays the padded micro LIT mark with `🔥 LIT IGNITED · <route> 🔥`. Slash acknowledgements use a bold orange-to-pink-to-cyan glyph gradient in color-capable terminals; xterm-256 uses stop colors 203, 198, and 45, while `NO_COLOR`, CI, and non-TTY output stay plain. Natural-route acknowledgements appear at reply arrival as plain, escape-free, indented rows with the same label. The model must begin its reply with exactly one `🔥 **LIT IGNITED · <discipline>** 🔥` line, on its own first line before any other content; the harness does not supply a missing probe.

```mermaid
flowchart LR
    subgraph HM["Hermes Agent"]
        PY["Python plugin host"]
    end
    subgraph LH["LitHermes payload"]
        CORE["core routing · contracts<br/>plans · runs · review"]
        GOAL["litgoal runtime"]
        LEDGER[("durable ledger")]
    end
    PY --> CORE --> LEDGER
    CORE --> GOAL --> LEDGER
        LH --> S["42 skills"]
```

> **The host boundary in one view:** Hermes supplies the Python plugin host, while LitHermes routes commands through its contracts and ledger and adds the 42-skill workflow catalog. Restarting Hermes after installation loads this connection into the host.

## Core commands

| Command | Use |
|---|---|
| `/lit` | Run a bounded Litwork task. |
| `/lit-loop` | Start or inspect the explicit loop lifecycle. |
| `/lit-plan` | Create a plan before execution. |
| `/review-work` | Review a plan (before `start-work`) or completed work, picked from what exists or forced with `plan` or `work`, without implementing the review. |
| `/start-work` | Execute an already-approved plan only. |
| `/litgoal` | Set and keep the finish line: criteria, evidence, checkpoints, and blockers. `lit-loop` and `start-work` run toward it. |
| `lit now`, `/lit-now` | Where things stand and what you do now. A session with work answers about itself; a new one shows a six-line card of your recent sessions. `lit adhd` is the same, and so are `/lit-adhd` and `/lit-rewind`. `lit now detail` opens the full board, and `lit now --here` the card for this folder only. A question that is the whole message ("What should I do now?", "현재 상황은?") gets the same answer without `lit`. Besides those, only words about language or form may follow (`lit now in English`); any other words make it an ordinary `lit` task. Prefer typing `lit now`: Hermes lets a plugin's slash command start a reply only if you allow it in its settings. |
| `/lit-team` | Team mode led by this session: owned slices through `delegate_task`, watched, merged, re-verified, one report. Members never commit. |
| `/ultra-brainstorm` | Ask once how many idea children to launch, show the cost, fan out through `delegate_task` and judge the result. |
| `/lit-handoff` | Write a verified continuation packet. |
| `/lit-scientific-visualization` | A LitFamily extension on `wjgoarxiv-skills`; when it is missing, Hermes asks one y/N and installs it on a yes. |
| `/lit-humanizer` | Revise Korean and English prose while preserving meaning. Legacy aliases: `/lit-korean`, `/text-naturalization`, `/text-neutralization`, `/korean-ai-slop-remover`. |
| `/lit_loop`, `/lit_plan` | Gateway-friendly aliases for Telegram dispatch. |
| `/autoconference` | Budgeted research conference: parallel researchers, peer review, synthesis. |
| `/autoresearch` | Budgeted experiment loop: one change per iteration, scored by a declared metric. |
| `/lit-brainstorm` | Diverge on ideas before choosing: technique rounds, clustering, scored shortlist. |
| `/lit-comprehend` | Explain agent-written work to a person: intuition, walkthrough, tiny example. |
| `/lit-init` (`/init-deep`) | Map an unfamiliar repo and leave a sparse `AGENTS.md`; `/init-deep` is the old name, kept as an alias. |
| `/litresearch` | Research a question across sources down to primary evidence. |
| `/wikify` | Capture, query and review findings with sources in the task wiki. |

The installed workflow skill set also includes `lit-code`, `debugging`, `lit-commit`, `lsp`, `lsp-setup`, `refactor`, `review-work`, and related `lithermes:*` skills.

### Automatic handoff

Automatic handoff is off by default. It has the model write a handoff when the context window reaches a percent you choose, and it loads that handoff again after compaction. The [automatic handoff page](./automatic-handoff.md) shows the everyday use; this section lists the mechanics.

- **Switch.** `/lit-handoff auto on <percent>` (also `on <percent> compact`, which adds a plain note that Hermes gives plugins no call that starts compaction), `auto off` and `auto status` answer in plain text and make no model call. The same switch exists as `LITHERMES_AUTO_HANDOFF=1` plus `LITHERMES_AUTO_HANDOFF_PERCENT=<1-99>`. The environment wins over the saved value, any flag value other than `1` keeps it off, and an invalid percent keeps it off with a warning in `hermes lithermes doctor`. There is no built-in percent: `on` without a number reuses the last saved one, and asks when none exists. The saved switch lives in Hermes home `lithermes/auto-handoff.json`.
- **Reading.** The `post_api_request` hook reports the prompt size of each model call. LitHermes divides it by the context window Hermes reports with the call (the status card uses the same one), or else by `model.context_length` in the Hermes config or Hermes' own lookup, and keeps the latest reading per session in memory. Helper agents are skipped.
- **Request.** The first time a reading reaches your percent, the next `pre_llm_call` adds one block to that turn. It names the bundled lit-handoff source, asks for a line `auto-handoff-id: <id>` near the top of the file, and asks the model to tell you `Handoff saved. Run /compact now.` (`/compress` on Hermes 0.17, which has no `/compact`). It fires again only after usage has dropped below your percent and crossed it again.
- **Compaction.** Hermes plugins cannot start compaction. You run it, or Hermes compacts on its own threshold.
- **During a run.** While a start-work run or an active lit-loop goal belongs to the session, the request asks the model to go straight on with the current row after the handoff, because Hermes compacts inside a running turn. After a compaction you start (`post_compaction` with `reason="manual"`), LitHermes asks Hermes once per crossing for one `Read <handoff> and continue the current row` turn through `PluginContext.inject_message`. The classic CLI takes it; the TUI, desktop and gateway take it only with `plugins.entries.lithermes.allow_gateway_injection: true`, which LitHermes never sets. Where Hermes will not take it, the shown line and a notice say to type `continue`, and status and doctor print `Resume after compaction: ...` with the reason.
- **Reload.** When the history holds a new compaction summary, the next turn gets a digest of `HANDOFF.md` or `.handoff/HANDOFF.md`: the Current State and Next Steps sections, at most 1,400 bytes, redacted and escaped as inert data. A file is loaded only when it is a regular file, carries this session's id and was written after the request. Otherwise the turn carries a one-line notice that nothing was loaded.
- **Checks.** `hermes lithermes status` and `doctor` print `Automatic handoff: ...`. Doctor warns when your percent is at or above its estimate of Hermes' own compaction point, which comes from the `compression` settings of your config and, on a running host, the small-window floor and token cap of that Hermes version. The estimate is approximate.
- **Reach.** The feature uses only `post_api_request`, `pre_llm_call` and a command that answers in plain text. Hermes 0.17, 0.19 and 0.21 all provide these, and none of them needs `inject_message`. Only the resume turn after a manual compaction uses `inject_message` and `post_compaction`; a host without them gets the `type continue` line instead.

### Hermes Goal Tools

`lithermes_work_progress` reports per-child progress. Each child returns a
receipt; the parent records merge or batch completion, so there is no combined
wait.

The complete skill catalog is `lit-burnoff-file`, `autoconference`, `autoresearch`,
`comment-checker`, `lit-comprehend`, `structural-search`, `browser-drive`, `debugging`,
`deep-interview`, `frontend-ui-ux`, `readme-studio`, `lit-commit`, `lit-crucible`, `lit-init`,
`lit-brainstorm`, `ultra-brainstorm`, `lit-team`, `lit-humanizer`, `lit-handoff`,
`lit-scientific-visualization`, `lit-diagram-drawer`, `lit-schematic`, `lit-pptx`, `lit-docx`, `lit-xlsx`,
`lit-hijack`, `lit-adhd`, `lit-typographic-motion`, `lsp`, `lsp-setup`, `litresearch`, `lit-code`,
`refactor`, `lit-burnoff`, `review-work`, `rules`, `start-work`, `visual-qa`,
`wikify`, `lit-plan`, `litgoal`, and `litwork`.

```mermaid
flowchart LR
    SK["a skill"] --> Q{"does it declare<br/>a capability?"}
    Q -->|"self-contained<br/>procedure"| AL["explicit allowlist entry<br/>with a written reason"]
    Q -->|"needs a corpus"| C["corpus must resolve<br/>inside the <b>packed payload</b>"]
    AL --> G1
    C --> G1["<b>payload-substance</b>"]
    G1 --> G2["<b>cross-product parity</b><br/>one product cannot ship a stub<br/>where the family ships substance"]
    G2 --> G3["<b>referenced-path resolution</b><br/>every path in a SKILL.md<br/>must exist in the tarball"]
    G3 --> OK["installs and works<br/>on a machine that has<br/>nothing else"]
    style C fill:#d4edda,stroke:#155724
    style OK fill:#d4edda,stroke:#155724
```

> **What reaches a fresh Hermes home:** a skill is useful only when its procedure and every referenced file survive packing. LitHermes checks the npm tarball, so missing corpus files and parity stubs are caught before a new installation has to discover them.

### Natural routing

Natural routing sends a standalone lit or litwork, and exact intents such as `lit plan`, `lit review`, `lit research`, `lit goal`, `lit workflow`, `lit kanban`, and `lit team` to their matching modes. `lit review plan <file>`, `lit plan review <file>`, `lit 계획 리뷰 <file>` and the slash command `/review-plan <file>` all open review-work in plan mode: it only reads, checks the plan's orchestration section, and answers `PASS`, `ITERATE` or `NEEDS-CONTEXT`. Text that another agent or the host relayed into the prompt (teammate and cross-session messages, task notifications, host notices) never routes, plans or suggests anything; only your own words do. Code spans, fenced code, substrings, compounds, paths, and real slash-command mentions stay ordinary task text. `lit start work` is `BLOCKED`; invoke `/start-work <approved-plan>` explicitly.

After `lit-plan` saves a plan and asks `Approve plan and start work?`, a bare `go` or `yes` in the same session within 2 hours starts that plan's run, as `/start-work <plan>` does; after 2 hours neither answers the question. A plan whose todos name a folder outside the project carries a `Scope roots: <path> (<actions>)` line. Typing `/start-work` approves those lines as written: a `write` root may be written and every listed root read without parking. Once a line changes, nothing it names (old or new) is granted until you type `/start-work` again; a line inside a code fence grants nothing. `/start-work` also lists any todo folder no line covers. While a run is live, another session in the same project may read but not change files; once the owning session ends or sits idle for 2 hours, it limits nobody, and `/start-work <plan> --resume` in the new session takes the run over. `hermes lithermes why "<prompt>"` shows which route a prompt takes, the rule that chose it, the runner-up and the skill plan, and writes nothing.

`/start-work` with no plan name starts the only open plan (a plan with an unticked row); with several open plans it lists them and starts nothing, and with none it says so. A session's first prompt names the newest valid plan with open rows, unless the session already runs another plan. Every LitHermes refusal of a tool call opens with `Not a crash: LitHermes stopped this call on purpose.` Two of the settings in `hermes lithermes config` are turn-end checks: `receiptGate` (`off`, `shadow` by default, `enforce`) asks a lit-loop, litwork or start-work turn that changed code for a passing check after the change, and `verifyNudge` (`off` by default) asks any turn that edited code to run a check once per edit. Enforce keeps the turn going at most twice per prompt; Hermes cannot end a session from a hook, so after that the turn ends with the warning. A lit-loop, litwork or litgoal turn that edits a file the browser renders runs the frontend-ui-ux probe or ends its reply with one `Interface limitation: <why>` line. After an edit, the whole-line comments it added go to comment-checker. A lit-plan turn may end on an interview question (`Q1. ...?`); otherwise its plan must be on disk. `hermes lithermes plan scaffold <slug>` writes the draft once; `--reset` keeps hand edits unless `--force`. `hermes lithermes plan check` also checks the `## Orchestration` section. litgoal keeps the turn going while criteria are open, up to 8 holds or 30 minutes per goal (`pause` or `멈춰` lets that turn end); `hermes lithermes goal unknown add|resolve|list` keeps the open questions (an open critical one blocks completion), and `hermes lithermes goal native-worker --condition "<line>"` prints the `hermes -z "/goal ..."` command, or starts it with `--execute`. `lit workflow` and `lit ultracode` propose a Kanban workflow and ask before creating anything.

One settings command covers every setting: `hermes lithermes config` (or `lithermes config` from the installer) lists each key with its value and choices and writes nothing; `config <key> <value>` changes one and prints `KEY: value`; a wrong key or value exits 64 and writes nothing. The keys are `autonomy` (`zero-touch` or `ask`: whether a plan run asks nothing or parks risky steps), `receiptGate`, `verifyNudge`, `mark` (on, meta, off: the output mark that extension engines put on files they make), `look` (the TUI card: on, still, off), `cardWords` (on, off: a fire word on that card instead of `WORK`), `notice` (one message per parked step), `autoHandoff` (off or a percent), `club`, `agentFile` (the LitHermes block in an existing profile `SOUL.md`; LitHermes never creates that file), `autoUpdate`, `permissionMode` (safe, balanced, yolo; Hermes takes the mode per run, so LitHermes only stores it and names the flag, such as `hermes --yolo`), `bell` (the installer adds `display.bell_on_complete`) and `attribution` (host-no). Both commands read and write the same files, and a value you set survives uninstall. An install records a permission mode only when you pick one with `--permission-mode` or `--yolo`, or answer the install question. Other commands: `hermes lithermes prune` (or the whole prompt `lit prune`) reports the text Hermes loads every session (AGENTS.md, .cursorrules, SOUL.md, memory files), with token estimates and the lines a test or lint would hold better, and changes no file; `sessions` lists this project's sessions of the last 7 days; `start-work-next` prints the line that continues the newest open plan; `agent-file project` (also run by lit-init) writes the marked block into the project's AGENTS.md; `workflow-check` reports whether Hermes has native `/goal`, `delegate_task` and the `pre_verify` hook; `workflow-stage <family> <stage>` moves the workflow map row; `public-read <url>` (and the `lithermes_public_read` tool) reads a public page with no cookies and stops on a login wall, a challenge, a missing page or a rate limit; `invite @id` (or the whole prompt `lit invite @id`) records who invited you on this machine only. In the installer, `lithermes update` checks npm now and installs the newest version with your saved choices, and `lithermes extensions prune-versions` explains that Hermes keeps one installed copy of each extension and points at `prune-backups`. `hermes lithermes evidence` (or `/lit-evidence`) prints three read-only sections: criteria and evidence, lanes, and gates.

When a `lit` prompt fits more than one skill, for example a deck plus a flowchart, every fitting skill joins a skill plan, in the order the work needs them. A content route such as a deck or a figure joins `litwork` as its base instead of replacing it; a workflow route (`lit plan`, `lit review`, start-work) keeps its own lead. Only a plan of more than eight companions, or a plan block over 3000 bytes, is cut, and each skill left out is named with the reason. When `lit-schematic` and `lit-diagram-drawer` both fit, the schematic wins. Moved skills appear only when they are installed on this profile; otherwise the plan ends with one line that names the missing ones and has Hermes ask one y/N for all of them. Before the turn ends, each planned skill must be loaded with `skill_view` or named in a `SKIP <skill>: <reason>` line of the reply; for a skill with a core, the `Skills:` line described next does the same job. A turn that edited code is held once with the missing names; any other turn makes the next prompt carry one line naming them. The check runs once per plan, and a reply that ends on a question passes. A risky design ask (a migration, an architecture or security change) brings `lit-crucible` along, and a read-only route such as a review never gains a writing companion. To choose the skills yourself, type them after `lit`: `lit +viz +review build the results page`.

Seven skills ship a core, the few steps that matter most: `debugging`, `refactor`, `review-work`, `litresearch`, `structural-search`, `lit-humanizer` and `lit-crucible`. The plan block carries each core inline (about 900 bytes at most for one, 2,400 for all), so the model does not need a `skill_view` call to know the steps. Before its first file change it writes one line, `Skills: debugging use | refactor skip: <reason>`, with one entry per planned skill, and repeats that line in its final reply, because LitHermes reads only that reply. `use` means it follows the core, and it settles the end-of-turn check for a cored skill; `skip` needs a reason. This applies when a plain `lit` task (lead `litwork`) has such companions. `review-work` is a step at the end, so its core rides along but the line does not ask for it. Every other skill is loaded with `skill_view`. Typing the skills yourself after `lit` fixes the plan as you wrote it.

A `lit` work prompt (a plain `lit`, `debugging`, `refactor` or `structural-search`) may carry one `Route:` line that picks a helper rung from the wording alone. A review, research, plan or deliverable route has its own shape and gets none. The ladder has five rungs. `single` is the default, so coupled edits and small tasks stay with the model. `explore` fits a read across many files or a whole repository with no change asked: one read-only `delegate_task` child does the reading and returns a short list with file and line, while the edits and the answer stay with the lead. `parallel` fits separate units (named packages, services or modules, or the word "parallel"): shared pieces come first, then one child per independent unit in one call, each writer in its own git worktree, then the lead merges and runs every unit's tests. Units that edit the same files stay with the lead. `fan-out` fits dozens of similar items (pages, records, endpoints, tests): the model asks you once in one line how many children it would start, and begins the batches only after your yes. `review` fits a risky change (a migration, security, encryption, authentication, a release or deploy, data loss) that is not a surface change such as wording or a button: before it finishes, one fresh reviewer child gets the task, the diff and the checks, with a limit of about five minutes and the likeliest failures first. The reviewer reports only concrete failures with the input that shows them. Typing `lit` is your request for this routing, helpers included. Without `lit` no rung applies. `hermes lithermes why "<prompt>"` shows the route and skill plan, and the `Route:` line is in the turn's context.

`lit team <task>` makes this session the lead. It writes the split to `.hermes/lithermes/team/<slug>/team.md`, hands each slice out through one `delegate_task` batch (or herdr panes when `HERDR_ENV=1` and herdr is installed, separate `git worktree` folders when two slices edit one file, Kanban when you want a board), and gives each member its own scratch folder and a no-commit rule. It then ticks the file as results come back, merges, reruns every check on the merged tree and reports once.

A plan whose rows hand work to someone else (a `delegate_task` child, lit-team or you) also plans who runs each row: a `Dependency matrix` table and an `## Orchestration` section with seven parts (Executors, Isolation, Concurrency, Hand-back, Watchdog, Courier rows, Guard notes), or the single line `Orchestration: single lane`. The plan check fails a plan that misses a part, runs two rows in one checkout at once, delegates a row with no fallback, or names an executor Hermes does not have, and plan review audits the same section.

A plan from `lit-plan` ends in a `## Done when` block with one `check:` command. After saving, lit-plan runs `hermes lithermes goal propose plans/<f>.md`, which builds `Every row in plans/<f>.md is ticked and \`<check>\` exits 0 [lit:<id>]`, refuses judgment words and push or publish steps, and refuses a plan with no open row. Nothing from the project runs until you answer. It then asks `Approve plan and start work? (yes / yes goal / edit / no)` with the line `Goal: /goal <condition>` under it; when the condition was refused it asks `Approve plan and start work? (yes / no)` and names the reason, and `yes goal` is no answer there. Under the question comes a short guide: a table of each answer word and what it does, ending in `Type the word alone.` An exact `yes`, typed in the same session that was asked, starts the plan the way `/start-work <plan>` would and sets no goal. An exact `yes goal` (the two words alone, any case) starts it the same way and, only once that start worked, accepts the goal. From any other session either answer starts nothing and says to run `/start-work <plan>`. Hermes' own `/goal` stays yours, so the accepted goal comes back as two lines to paste, `/goal <condition>` and `/goal gate add <check>`. If the start is refused, nothing is started and no goal is accepted. Once every row is ticked, the turn-end hook runs the check once and the next turn opens with whether the condition holds.

`lit research` applies Public retrieval hardening: public endpoint/feed routes first, structured Attempt/Verdict trace, route taxonomy, validation beyond HTTP 200, login/paywall/CAPTCHA and private/loopback refusal, bounded retry, untried safe routes / `not_exhausted`, actionable diagnostics, A/B checks, and a claim/source/confidence/uncertainty graph. It uses host-provided retrieval lanes and no bundled standalone crawler/browser engine.

### Bounded work

This is bounded work schema 3 with one explicit lifecycle:

```text
/lit-loop init <plan> --grant ACTION@ROOT[,ACTION@ROOT] [--worktree PATH]
/lit-loop status
/lit-loop resume
/lit-loop cancel
/lit-loop complete
lit cancel     (or lit 취소; the whole prompt, any session of the project)
lit approve    (or lit 승인; optional)
lit deny       (or lit 거절; optional)
```

`pre_tool_call` checks the Hermes session, work id, revision, replay id, and action/root grant before mutation. A call outside the grants does not pause the run: that one call is denied and parked (up to 16), the run stays active, and the model moves on to the rows the grants cover and marks the rest `BLOCKED:`. A short row at the end of the reply lists what is parked. `lit approve` turns every parked step into a grant and `lit deny` refuses them for the rest of the run; both are optional, and only the session that holds the run settles them. `lit cancel` ends the project's bounded work from any session, a nested folder or a linked worktree, with no work id or revision: on Hermes 0.22.6 and later the hook answers without a model call, on 0.21.3-0.22.5 the reply is replaced with the same receipt, and the session that owned the run is told on its next prompt and may only read until then. A run now pauses only when its session ends; the user hands it on with `/lit-loop resume ... --grant continue-session@<root>`, and the exact resume for a parked boundary still mints a one-use grant. A run paused at a boundary by an older LitHermes is read as active with that step parked. Host `delegate_task` is refused inside a bounded run by design: a child session is not a bound session and no grant covers it, so the model does its reviews and checks in the bound session instead.

While a run is live, secrets and Hermes settings are refused outright for reads and writes, with nothing queued and no approval: `~/.ssh`, `~/.aws`, `~/.gnupg`, `~/.npmrc`, `~/.netrc`, `~/.pypirc`, `~/.git-credentials`, `.env` and `.env.*` files (not `.example`, `.sample` or `.template`), `.envrc`, private keys, `*.pem`, and each Hermes home's and profile's `config.yaml`, `.env`, `auth.json` and `auth.lock`, plus the litgoal seal key. The run's own state, litgoal gate state, git `config` and `hooks`, and Hermes `plugins`, `hooks` and `skins` are refused for writes. Paths are compared after links resolve and case-folded. Hermes' own transcripts and tool-result and terminal spill files stay readable. Only a path a call names is checked, so a folder-wide search can still read inside a secret file; a bound session's terminal reads of Hermes folders are still refused per call; and the guard covers the Hermes process that holds the run, not a second CLI window in the same folder. In a gateway that hosts several sessions, a session that does not own the work may still observe it with read-only terminal commands: herdr reads (`pane list|read|get|layout`, `agent list|get|read`, `tab list`, `workspace list`) and `grep`/`rg` pipelines ending in `grep`, `rg`, `head`, `tail` or `wc`. Redirects, chaining and substitution are still refused, every other tool call from it is blocked, and the owner's own checks are unchanged. Paused work cannot complete. Commit, publish, push, release, tag, install, host-config, credential, and destructive equivalents are permanently rejected, as actions and, for host settings, as file paths; they are never parked and `lit approve` never grants them.

Async delegation uses per-child re-entry receipts. There is no combined wait: the
parent tracks and records merge or batch completion itself.

### Start-work autopilot

A typed `/start-work <plan>` drives itself, in one of two ways. The default is the **no-question run** (`autonomy` set to `zero-touch`): it saves a restore point, does every local step and asks you nothing. The other is the **asking run** (`autonomy` set to `ask`): work that needs you is set aside in one list instead of stopping the run, and you answer that list once. Either way the run closes on its own when every row is ticked and the plan's `## Done when` check passes, and no message from the run asks you to cancel it. `yes` or `go` to the question that `lit plan` ends with starts the same run.

**The no-question run.** Before the first row, LitHermes records the project's files in a private bare git store, `.hermes/lithermes/snapshots.git`, as the commit `refs/runs/<run id>`. It uses a private index, so your own index, refs and hooks stay as they are. Ignored files such as plans, handoffs and evidence are saved too. Left out are `.git`, the `.hermes/lithermes` state folder, `node_modules`, `.env*`, `*.pem`, `*.key`, `id_*` and any file over 5 MB. In a project over 500 MB or 50,000 files the largest folders are left out until the rest fits; the start note and the end report name them, and a change or a delete in there cannot be undone. The run refuses to delete such a folder whole. A copy that takes longer than 20 seconds still gets no copy. The newest five runs are kept. A folder that holds its own `.git` is not saved, so nothing inside it is ever touched by a restore.

With the copy in place, the run runs every local call and refuses only a short list:

- a forbidden action: a push, tag, publish, version bump or release, a registry or host-config write, and a commit outside the plan's `Run charter:` line (merge, cherry-pick, revert, rebase, `am` and pull count as commits), plus git verbs that destroy history (`reset`, `clean`, `branch -D`, `stash drop` and the like);
- a secret or a settings file, and any command that prints a credential or the whole environment;
- a write, move or delete inside `.git`, inside the `.hermes/lithermes` state folder (its scratch, drafts and evidence folders excepted) or outside the project and the temp folders;
- a download piped into a shell, and `sudo`.

A command refused as it was typed is read once more for what it plainly says. Text that a quoted here-doc or a short piece of Python only writes into a file it names is data, a name set to a plain word stands for that word, a pattern stands for the files that are there, and `git config user.name`, `git tag -l` and `git clean -n` are reads. The refusal stands unless all of it was understood. A `cd` that may not have run (`cd nope && make; cd ..; rm -rf other`) counts as one that did not. A script the run wrote may start a program when the same command, typed, would run.

A command longer than 4096 bytes is refused before any of these checks, because they would outlast the hook's time on it, unless what makes it long is such text; put long code in a file inside the project and run that.

A refused step is never parked and nobody is asked. The model is told to carry on with the next step, and the step goes into the run's skipped list. When no row can be done, the run ends by itself with nothing to type. The end report names the rows done, the rows marked `BLOCKED:` or `IMPOSSIBLE:`, any row that did not move, why the Done-when check did not pass, the skipped steps as commands to run yourself (the newest 64 are kept, 20 are printed), and the way back.

**The restore point.** `hermes lithermes restore <run id> [--exact] [--worktree <folder>]`, run in the project folder, writes the saved files back, also over files edited since. Files the run created stay unless you add `--exact`, which takes them away. Nothing is lost either way: what a restore writes over or takes away is first moved to `.hermes/lithermes/restored-over/<run id>-<time>/`, and the answer names that folder. The run id is in the end report and in the `/start-work` reply. Files the copy left out, such as `.env*`, are neither restored nor removed. A run that cannot take the copy says so once and runs as the asking run.

**Switching.** `hermes lithermes autonomy` shows which mode is in force and where it comes from, `autonomy ask` and `autonomy zero-touch` set it, and `hermes lithermes config autonomy <mode>` does the same through the settings command. The value is stored in `config.json` under `lithermes/` in the Hermes home, and `LITHERMES_AUTONOMY` overrides it for one shell. Without either, a run you start with `/start-work` is zero-touch. A change applies to the next run.

**What is left of the guard in the no-question run.** The refusals of secrets, host homes, `.git` internals and the run's own state file are the same in both modes, and a call that hands code to a program (`awk` with `system()`, `sed` with `e`, `php -r`, `ssh`, `tmux send-keys` and similar) is judged by the command it would run. `execute_code` is judged like any other call. Pausing (`pause`, `lit pause`), resuming (`continue`, `lit resume`) and `lit cancel` work in both modes.

**The asking run.** The rest of this section describes the asking run, which parks what it may not run.

While an asking run is live, `pre_tool_call` lets reads, a bare in-project `node <file>`, `node --test`, pytest and edits inside the project run. Any other shell call is parked with its exact text and folder, and the model is told to carry on with the next row. A reader counts only while none of its flags can write or start a program: `sed` scripts limited to `p`, `d`, `q` and `s` without `w` or `e`, `git branch` only for listing, and no `--output`, `-o` on `sort` or `tree`, `--pre`, `sort --compress-program`, `find -fprint*`, second `uniq` operand or `grep`/`rg -f` pattern file outside the folder, counting abbreviated long options (`--out`) and short clusters (`sort -uo`) the same way. A recursive reader (`grep -r`, `rg`, `find`, `ls -R`, `tree`) over a home folder or a folder above one is refused, with `cd` followed. Secrets, host homes (every hidden folder in the home, `~/.config` and the Hermes home), `.git` internals and the run's own `autopilot.json` are refused outright and never listed; the session's own Hermes `sessions`, `cache/spillover`, `cache/terminal-output` and `hook_outputs` folders stay readable. `execute_code` is refused while a run is live, because the guard cannot read what it would do; use the terminal tool instead. The repo's own `npm test` and `npm run test|check|lint|build|typecheck`, run bare from a folder with a `package.json`, also run without parking, and so do `npm test -- <args>` and `npm run <script> [-- <args>]` for any script that `package.json` declares (also through `npm --prefix <folder inside the project>`), with every path after `--` inside the project. A script name that reads like a release or a writer (publish, release, deploy, version, push, tag, bump, `:fix`, `:sync`) still parks, and so does any script whose body, `pre`/`post` hook or a script it calls (followed three calls deep) publishes, bumps a version, moves a dist-tag, commits, pushes, tags, resets or cuts a release, or calls something the guard cannot follow; a script inside the project can do whatever its author wrote, including a push, and that is the one residual the autopilot accepts. Every other verb parks, and a `name=value` operand is checked as a path. A write that names the run's own folder or anything inside `.git` (hooks, config, `HEAD`, refs, the index) is refused, never parked, and so is a move, removal or mode change of a folder that holds the run folder (`mv .hermes x`, `rm -rf .hermes`). `git show REV:path` is checked as a path, and a Hermes session file counts as readable only when both its written path and the path its links reach lie in those folders; and links are followed to their end, with a loop counted as protected. A command longer than 4096 bytes is refused without being stored. If the run's state file cannot be read or has the wrong shape, every guarded call is blocked rather than let through, `/start-work --resume` leaves it untouched instead of starting over (so denied commands are never forgotten), and `lit cancel` ends that run. The wrap-up list shows a short digest; an answer replays only a list whose digest still matches the one LitHermes recorded, and otherwise runs nothing and shows the list again. Once the Hermes process has drawn a list, only a digest it holds in memory counts; the copy in the state file is used only after Hermes restarts. After an answer whose steps ran, the model is told which `BLOCKED` rows may now be unblocked: remove the `BLOCKED:` line, check the row, tick it when it passes and keep going. That restart case is a BLOCKED residual: a write that got past the guard could forge both the list and its stored digest. This guard is separate from the bounded-work grants above and lives beside them.

The guard reads a shell line by what it does, not by how it is joined. A line refused only for its shape, such as reads joined by `;` or `||`, a pipe, a glob or a flat `for f in ...; do ...; done` loop, is split the way the shell splits it, with loops unrolled and globs expanded on disk, and runs when every command in it would run alone. `date`, `ps`, `docker ps`, `test` and `node --check <file>` (or `node -c <file>`) count as reads, and every expanded name is checked again, so `cat .e*` that reaches `.env` is refused. A flat wait loop, `until <reads>; do <reads or sleep>; done` (or `while`), runs when every command in it only reads; a write, a redirect to a file, a script or test run, a nested loop, `$(...)` or backticks in it keep the old verdict. A `cd` is followed only through `&&`, though a `;` before the first `cd` only ends an earlier command (`date -u; cd sub && ls -d foo-*`), and globs after a `cd` are expanded in the folder it named. Local steps onto a new path inside the project also run without asking: `touch`, `mkdir`, `cp` and `mv` chained by `&&`, an output redirect onto a file that does not exist yet, `git switch -c` and `git mv` onto a new path. Deleting what they made undoes them, so they skip the list and the run logs each in its `autopilot.json` as `command_ran_unasked`. A path in a `.hermes` or `.git` folder is never one, and `git add`, `git ls-remote` chains, an overwrite and an existing path still park.

Which turns keep going:

- A turn keeps going when Hermes fires `pre_verify` for it (that is, the turn edited code), the run is active and not paused, a row is still open, the litgoal gate is not already holding the turn, and the plan has had fewer than two holds since it last changed. LitHermes then answers `continue` with the next open row. Hermes also caps these holds per turn with `agent.max_verify_nudges`.
- BLOCKED, the turn ends: a turn that edited no code (Hermes fires no hook that can continue it), a delegated child's turn, a paused run, and the third hold for an unchanged plan. Those turns end with the still-open line or the wrap-up list, and your next message carries the run on.

`lit crucible` (or `lit crucible plans/<slug>.md`) judges a plan that already exists, in one of three modes that the first reply line names. With no plan, or with a brief of its own, it makes the planning packet as before. With a plan that has no ticked row it is a premortem: up to five likely causes of failure, each tied to a plan row, file or command, where the run would wait for you, and what to stop on, in at most 25 lines. With this session's run, or a plan with ticked rows, it is a mid-run check: a fresh read-only `delegate_task` child reads the plan, the evidence and the raw `git status --short` and `git diff --stat`, and the answer is one of `CONTINUE`, `FIX` (only the plan lines to change) or `STOP` (the decision needed, written as `BLOCKED: <decision>` under its row). The plan is chosen from a path in the prompt, then this session's run, then the plan waiting for a `yes`, then the only open plan; with several open and no path it asks which one, and a named plan that cannot be read is reported as not found instead of being swapped for another. Neither mode is a lit-plan turn: no plan file is asked for or written, nothing is remembered for the session, and a run bound to it stays bound. A session without `delegate_task` judges for itself and says so. The start-work autopilot offers the check once per row: the second nudge for an open row that did not change carries one more line that names `skill_view("lithermes:lit-crucible")`. Hermes hands that nudge to the model with the next prompt, or through `pre_verify` after a code edit; the line only offers, and nothing runs until you or the model asks.

At the end of each reply, LitHermes adds at most one block under it: the completion line, a short "row N is still open" note, or the wrap-up list. The list shows each parked command in full, marked `[B]` (local and undoable: `cd`, `touch`, `mkdir`, `cp`, `mv`, `git add` inside the project, where some path already exists) or `[X]` (everything else). Held steps, such as a command led by `time` or `sudo`, are listed and never run. Answer with the whole prompt:

| You type | What happens |
| --- | --- |
| `lit approve` (or `lit 승인`) | Grants every parked path boundary, including one parked after the list was shown, and runs the listed `[B]` steps. A boundary is a write grant, not a command. |
| `lit approve x` | Runs the listed `[X]` steps. Only this exact text counts; a trailing space or extra word runs nothing. |
| `lit deny` (or `lit 거절`) | Drops every parked step and keeps those commands refused for this run. |
| `lit clear` (or `lit 비우기`) | Empties the list, held steps and path boundaries too, without refusing anything; a full list has room again and the same step can be parked again. |
| `lit skip-row [N]` | Ticks a `BLOCKED:` or `IMPOSSIBLE:` row as skipped and drops only the steps parked under it. |
| `lit pause` / `lit resume` | Stops or restarts the driving; the guard stays on. |
| `lit cancel` (or `lit 취소`) | Ends the start-work run and drops its parked steps unrun. |

An answer approves only the list you were shown. The model then calls `lithermes_run_approved` once, and that tool runs the steps in order, each in its own folder, through Hermes' own terminal. So Hermes' blocked commands, your deny rules, its approval prompt and your terminal backend (a container, say) hold for them as for any command of the agent, and Hermes may ask you once more for a dangerous one. A step Hermes refuses stays parked, with its reason in the result. If you stop a step, the ones after it do not start. If the model never calls the tool, nothing runs, the reply says so, and you type the answer again. A step that fails stays parked and holds back only the later steps parked in the same turn (such as a `git commit` after its `git add`); steps parked in other turns still run, and the result names every step that failed. A list shown more than 30 minutes before you answer runs nothing and is drawn again as it is now, unless it is still exactly the queue and every step in it is a `git push` or a `git tag` whose branches, tags, HEAD and remote settings are unchanged; then one answer runs it. A step parked again after a file it names changed likewise leaves the shown list and is shown once more. A held step and a plain remote read (`git fetch` with no refspec, `npm view`) do not hold a finished run open. A parked step that the model has not tried again for 12 hours drops off the list and frees its place; path boundaries stay until you answer. The Done-when check runs through Hermes' terminal too, in both modes, and gets 20 seconds, because Hermes waits at most 30 for a hook. It runs when it is a test command LitHermes can judge: an in-project `node <file>` or `node --test ...`, pytest, `npm test` or `npm run <script>`, a `pnpm` or `yarn` script that `package.json` declares, `cargo test`, `go test` or `make test`. Any other check, or one Hermes refuses, is not run. The model is told once to run it itself, and the run then closes saying the check was not run. A plan line `Run charter: commit on <branch> in <repo>` lets the run make local commits of named files on that branch, also written as `cd <repo> && git add <files> && git commit -m <message>` or with `git -C <repo>`. A `-F` message file must lie inside the repo or the run folder, and pathspec magic such as `git add ':/'`, amend, `--no-verify`, `git -c`, another repo and a redirect glued to the commit message stay parked or refused. It is read when you type `/start-work`, and it never grants push, tag, publish or reset.

A few more rules keep the guard honest. Plain reads such as `cat`, `head` or `grep` run and are never parked; a plain reader may read any unprotected absolute path, while the folder rule covers `cd <dir> &&` and `git -C <dir>`. A call that names no folder is judged in the stricter of the two folders the shell may really be in, and a `workdir` on a call moves the folder the next call is judged in. A search filter that names a secret file, and `git grep` over a revision (which searches git history), are refused. A run stays guarded after Hermes restarts: the session index is written under a lock, a run belongs to one session, a restarted session never recreates a deleted run, and a state file it cannot read keeps it blocked. The wrap-up list shows only steps an answer can run, one answer per line. When the index is damaged, `lit cancel` clears the index, leaves the run's state as it is, and says so if setting the damaged file aside failed.

In the asking run, a one-line park ping under the reply names each step parked in that turn, and a bounded `lit-loop` run posts one gateway message per parked step. Both read one switch, on by default, and approve nothing; `/lit-loop ping off` or `LITHERMES_PARK_PING=0` turns both off.

In the asking run, the wrap-up list shows the newest parked steps first; an answer still runs them in the order they were parked. When every row is ticked but the Done-when check is not one LitHermes runs, the model is told once to run it itself, and the run then closes saying the check was not run. A helper started with `delegate_task` keeps a finished run open until Hermes reports that it stopped; a helper with no stop after 30 minutes is closed and named in the closing line.

Hermes cannot do two things here, so LitHermes says so instead of faking them:

- BLOCKED: Hermes has no turn-end hook that can continue a turn without a code edit; the list above says which turns keep going, in both modes. When a reply ends with rows open, you see one line saying so, and the run carries on with your next message (`continue` is enough).
- BLOCKED: Hermes gives plugins no API to arm its native `/goal`. A plan with `goal: native` gets a ready `/goal` line in the `/start-work` reply that ends itself after 30 turns or on a `WAITING-ON-USER:` reply.

Only the prompt of the session that owns the run answers it, and no LitHermes message asks another session or a pane tool to type an answer. A `lit approve x` that another program types into your prompt still looks exactly like you typing it, so the trust boundary is the same as for Hermes' own permission prompts.

### Skill suggestions without `lit`

A plain request that clearly fits a LitHermes skill gets a short note to the model naming that skill and "none"; the model decides, and nothing loads by itself. Two rules ship: plotting data (`lit-scientific-visualization`) and drawing diagrams (`lit-diagram-drawer`). Brainstorming and deep interviews are not offered this way; you start them yourself. A skill that is a LitFamily extension is offered only when this profile has it installed; without `lit` you asked for no skill, so an extension you lack is neither suggested nor listed, and its stub asks about installing it only after you type `lit` or its slash command. A prompt with `lit` or a slash command never gets a suggestion. Each note that goes out adds one `skill_suggestion_offered` line (session id and skill names, never the prompt) to `lithermes/events.jsonl` in the Hermes home. A host that renders the LitHermes skill index (Hermes 0.21 and later) adds nothing to other prompts. An older host gets one line that lists the skills you can load. Without `lit` nothing else of LitHermes starts: no workflow, no skill steps, no helpers.

Legacy skill-review state from earlier LitHermes versions is inert. Current hooks do not read, rewrite, or delete it; cleanup is an owner decision.

## HUD skins and helper-agent visibility

`lithermes hud` manages the LitHermes look inside Hermes itself. Installation
creates the named `lithermes-ignition` skin and ten accent skins under
`$HERMES_HOME/skins` (normally `~/.hermes/skins`). Existing files, including
user-edited presets, are preserved. One repair is the exception: a skin that
still holds the first releases' one-glyph-per-row banner logo, byte for byte,
gets the current logo, the identity keys it lacks (`help_header`, the tool
prefix, the hero), and the title name `LitHermes on Hermes Agent` in place of
the exact line `agent_name: LitHermes`. A logo you changed, an `agent_name` or
`help_header` of your own, and every other line are left as they are. These
skins provide LitHermes
branding (`LitHermes on Hermes Agent` title name, so the version Hermes
prints after it reads as Hermes's, `LIT ready` welcome, `stay lit`
goodbye, `🔥 ›` prompt), the LIT banner logo (Ignition and the named themes
draw the small sunset mark there, with a `LitHermes v<version>` row under it), a LIT spinner, a base accent
palette for the classic CLI, and paired dark/light palettes for the TUI — one
per accent. Ignition uses orange `#FF6337` for the banner, lime `#D7F75B`
for active elements, ivory `#F2EFDF` for text, and navy `#080D14` for status
and completion surfaces. Its light variant uses navy text on ivory surfaces;
the Skin does not set the terminal emulator's full-window background.

```text
lithermes hud            # list accents (marks the active one)
lithermes hud ignition   # select the native Ignition Skin
lithermes hud orange     # install skins and set display.skin: lithermes-orange
lithermes hud 3          # pick by number
lithermes hud off        # remove display.skin (back to the Hermes default)
```

Inside a Hermes session, `/skin lithermes-<accent>` switches immediately;
restart Hermes after `lithermes hud <accent>` to apply it everywhere. The
interactive installer also offers these skins on a card after a confirmed install.
`lithermes hud` selects Ignition by name; its ten numbered choices are unchanged.
An install with `--yes` picks no accent: `display.skin` changes only when you
answer the card or name one with `--hud <accent>`. `--no-hud` takes the question
off the cards; `--no-style` does the same for the reply-writing style. Neither the presence of a YAML file nor the configuration value
proves the visible result: run `/skin`, choose `/skin lithermes-ignition`, and
restart the Hermes CLI to inspect its actual banner and response UI. Gateway
messages do not display the CLI Skin. See the native
[Skins & Themes documentation](https://hermes-agent.nousresearch.com/docs/user-guide/features/skins).

While Hermes works, the spinner names what it is doing with short verbs such
as `lit-looping`, `planning` and `verifying`. Every LIT skin also gives the
status bar four separate colours for good, warn, bad and critical, tuned for
dark and light terminals. Which status bar segments appear is a Hermes setting,
`display.status_bar.fields`. When it is unset, `lithermes doctor` suggests
`[model, context_pct, goal, bg_subagents, git_branch, prompt_elapsed, yolo]`,
which adds the Git branch the default leaves out. LitHermes never writes this
key; add it under `display:` in `config.yaml` yourself if you want it. Plugins
cannot add their own status bar segments in Hermes.

### The goal card in hermes --tui

When a session in `hermes --tui` has a lit goal, a card sits in the dock under
the prompt. The frame names the route and the state, and its rows say which stage
the goal is in, what the goal is, how many criteria are proven, what the next step
is, which runs were signed, and whether the gate is open. In the cells no word
uses, a half-sunk sun stands over a small sea with a few stars, and the frame runs
from pink to blue.

While a turn runs, the card adds what Hermes reports about it: the tool that is
running and for how long, the share of the context used at the last model call,
the skills the turn loaded, and one row for each helper agent with its time and
tool calls. A running helper has no known end, so its row shows a moving line, not
a filled gauge; helper rows need a window taller than 24 rows. The context gauge
moves at every percent, not in coarse steps. Helpers that are still running and
background terminal work stay on the card until they finish, and each helper is
counted once. A background command is shown with the secrets on its command line
masked. The branch comes
from `.git/HEAD`. A fact Hermes does not report is left out.

The picture tells you one thing at a glance: it moves while a turn runs, and it
stands still when the turn is over and the frame turns amber and says `YOUR TURN`. Standing
still costs almost nothing: the card then runs no frame timer and only reads its three small
files every ten seconds, because a file watch can miss a change on a busy machine. When the goal is done
the frame says `DONE ✓`, and the card leaves with your next message. A goal with no
proof and no run yet says `READY`. A failed last run says `RUN FAILED`, a run older than the code says `STALE RUN`, and after ten
quiet minutes the card says `IDLE`. A session
without a goal has no card and loses no rows, and a card left alone for half an
hour leaves by itself. Everything on it comes from a small record the plugin writes
for that session in Hermes home `lithermes/tui-card/`; a turn whose Hermes
process died stops counting as work.

The sunset needs a terminal that names its colour depth and a dark or unknown
background. On a truecolor terminal the card uses its exact colours; on one that
announces 256 colours (`TERM` names `256color`) it is the same card with the
nearest of the 256. With `NO_COLOR`, `TERM=dumb`, no UTF-8, a terminal that names
no depth or a light background the card is plain text in a plain frame. Apple
Terminal, whose default profile is light and which has 256 colours only, also
gets the plain card unless it announces truecolor, a dark background is named
(a dark `COLORFGBG`, `HERMES_TUI_THEME=dark`, `HERMES_LIGHT=0`, `HERMES_TUI_LIGHT=0` or a dark
`HERMES_TUI_BACKGROUND`), or you set `LITHERMES_HUD_COLOR=256`. `LITHERMES_HUD_COLOR`
(`plain`, `256` or `truecolor`; any other value counts as unset) chooses the card
or the plain form in both cards. In the TUI it goes no further than that: Ink
picks the escape codes the terminal gets. The skin's colour depth and the empty
session Hermes opens at each start belong to Hermes: LitHermes only supplies the
skin's hex values, so both are a host limit. The classic CLI card is drawn at the
depth you name. On a narrow card or beside
a long line the sun stays away, so it never covers a word. A window under 48
columns or 20 rows shows one line, `🔥 LIT` with the state, and under 8 columns or
6 rows nothing. `lithermes hud card` says which of these your shell gets and why.

While the model works and no stage is active, the card says one of the fire words of
the LIT skins, such as `KINDLING ●`, and takes another one after ten seconds when it
draws again. A word that does not fit is not used, so the card keeps its size. With
`lithermes config cardWords off` it says `WORK ●`. The words beside Hermes' own
spinner in the TUI are fixed by Hermes; in the classic CLI they come with a LIT skin.

Pills and gauges have round ends when your terminal can draw them and square ends
otherwise, never a mix. They are round
in Windows Terminal, VS Code, WezTerm, Ghostty and kitty; square over SSH, where
the fonts on this machine are not the ones on your screen; and elsewhere round
when a Nerd Font is installed, which is told by file names alone. Install and
update add an icon font on macOS and Linux where there is none, and a session that
starts without one tries the same once a day in the background. The installer's cards
and the classic HUD card follow the same rule, and a gauge is its cells with no
brackets round them. If the ends show as boxes, give the terminal's own font a
fallback to the icon font (see [install](./install.md#install)). Troubleshooting:
`LITHERMES_HUD_GLYPHS=square` in the environment draws the plain form for one shell.

```text
lithermes hud card         # how the card stands
lithermes hud card still   # keep the card, hold the picture still
lithermes hud card off     # remove the card; upgrades respect this
lithermes hud card on      # bring it back
lithermes config cardWords off   # WORK instead of a fire word; upgrades respect this
/lit-card                  # inside the TUI: put it away, or open it again, for this run
```

Hermes loads the card as a TUI widget from `$HERMES_HOME/tui-widgets/lit-card.mjs`
and says so in one line when the TUI starts. The installer replaces or removes
that file only while its bytes are the ones it wrote; a file you edited, a
symlink or another file of that name is left alone, and `lithermes doctor`
reports it. Hermes passes a widget no more than four frames a second, so the
motion is calm. Hermes draws its own status row, with its own context bar; a plugin
cannot restyle it. The classic CLI prints its HUD card once, so there the card is
still, and it is framed like this one only when Hermes runs the command in your
terminal's own process on a terminal that announces truecolor or 256 colours, with a dark or unknown background (the same
Apple Terminal rule as above), at least 62 columns wide. Hermes
0.23 runs slash commands in its gateway, so there it stays four coloured bar rows.

### The list in Tern's sidebar

In the [Tern](https://docs.stencil.so/tern/) terminal the sidebar can show your `hermes --tui`
chats as a list, those that need you first: a chat that waits for you with its
question, one that stopped before it was done, one that finished, then those that
work with their stage, how much is proven and their helpers. A chat without a lit
goal is listed by what Hermes says in the pane's title. A press on a chat goes to
it, the heading folds the list, and `Next chat that needs me` in Tern's command
palette goes to the next one. A context that is 80 percent full or more is marked.

An install or update in a terminal asks once whether you want it, where it finds
Tern. No is the default and is remembered. These commands change it at any time:

```text
lithermes tern       # how the list stands
lithermes tern on    # put it in
lithermes tern off   # take it out; upgrades respect this
```

The list is only for `hermes --tui` in a pane of Tern on this computer. The classic
CLI, the desktop app and the web dashboard are not in it, and neither is a chat
over SSH or inside tmux, screen, Zellij or herdr. Tern on a phone does not
show the list. A Hermes home at a place of its own is found when Tern was started
with the same `HERMES_HOME`; the usual home and the profiles in it always are.

In WSL the list also goes into Tern for Windows, because that program draws the WSL
tabs and loads only the plugins of Windows. One yes counts for both, and an update
brings it to those who already have the list. Chats in the WSL tabs you open from
then on are in it. `lithermes tern`, `lithermes tern off` and an uninstall cover both
places. If you take the list out in Tern for Windows, updates leave it out until you
run `lithermes tern on` again.

For the list the goal card writes one small file per pane, readable only by you, in
Hermes home `lithermes/tern-panes/`: the chat's id and program number, the name of
its folder, whether it works or waits and since when, the redacted question of at
most 80 characters, the stage, the count of proven criteria, the names of running
helpers and how full the context is. The file goes when the chat or the pane
closes, and one left behind goes after a day. Nothing is written before you say
yes. `lithermes tern off` removes the files and the list, and so does
`lithermes uninstall`. With `lithermes hud card off` the list stays empty.

The list is a small Tern plugin named `lithermes`. An update renews it while it is
the copy LitHermes put in. A plugin of that name that you linked, edited or got
from elsewhere stays as it is, and the installer says so.

### When Lit skills are missing

Restart the same Hermes profile used for installation. Ask the agent to call
the native `skills_list` tool and report LitHermes entries and their paths.
Plugin registration supplies skill metadata; some host versions' `/skills`
views list only filesystem skills. A list mismatch and a plugin import failure
are separate problems. Check the Hermes log for `Failed to load plugin` and
keep the complete exception. In particular, `No module named 'redaction'`
means the plugin's internal package import failed; it is not an instruction to
install an unrelated Python package. Use the corrected reviewed package, not
an older local archive, when retrying.

For a first task, use a single HTML file without external dependencies. Verify
its add/complete/delete actions yourself, then ask `/lit-handoff` to record
what worked and what remains. A new session must read that project handoff;
closing a session does not keep its process running.

Helper agents spawned through `delegate_task` are watched with Hermes' own
surfaces: type `/agents` (alias `/tasks` in the TUI) to see live child status.
The installer keeps that discoverable by setting `display.tui_agents_nudge:
true` when it is absent (an explicit user value is never overwritten), and an
interactive session start prints `helper agents: type /agents`.

## Model routing

New installs default to `gpt-6.3-astra` with `xhigh` for planning, review, and
other lead roles. An intentional `--reconfigure-model` reset uses the same
defaults. `gpt-6.3-astra` supports `low`, `medium`, `high`, `xhigh` and `max`.
The coding-lead alternative `gpt-6.2-sol` supports those five and `ultra`; the
Sol lead choice defaults to `xhigh`. The previous generation `gpt-6.2-astra`,
`gpt-6-astra`, `gpt-6.1-sol` and `gpt-6-sol` stay selectable with the same six
efforts as Sol, so existing configs keep working as they are. Hermes sends helpers and ordinary workers through
the global child route, which defaults to `gpt-6-luna` with `max`. Luna
supports `low`, `medium`, `high`, `xhigh`, and `max`, with no `ultra` effort.
Existing GPT-5.6 choices stay selectable with every effort the live model
catalog lists for them: `gpt-5.6-sol` and `gpt-5.6-terra` take the same six
efforts as `gpt-6.2-astra`, and `gpt-5.6-luna` takes the same five as `gpt-6-luna`.
General `gpt-5.6`, which the live catalog does not list, offers `high`. Hermes
accepts every listed effort in its config, but the request it sends can be
lower: `ultra` goes out as `max` on `gpt-6-astra` and the GPT-5.6 models, and on
`gpt-6.1-sol`, `gpt-6-sol` and `gpt-6-luna` current Hermes sends `max` and
`ultra` as `xhigh`. The live
model catalog lists no retirement date for these GPT-5.6 values. Ordinary
install and update preserve an existing configured model and effort. An
explicit GPT-5.6 lead reset applies the existing 372,000 context length and
0.9 compression threshold; GPT-6 resets leave either missing value absent.

### Refreshing the model catalog

Check the live model catalog before changing recommendations. The canonical
route catalog is `packages/lithermes-installer/src/lib/modelRoutePolicy.js`;
keep the diagnostic constants in
`packages/lithermes-installer/assets/lithermes-plugin/diagnostics.py` aligned.
After changing payload files, regenerate `payload-version.json` from the
repository root with
`node packages/lithermes-installer/scripts/sync-plugin.js --in-place`. From
`packages/lithermes-installer/`, run
`node --test test/model-route-choice.test.js test/model-context-config.test.js`
for effort sets and reset limits, and
`node --test test/model-docs.test.js` for package prose.

Hermes has no per-task model override and no per-subagent model override.
The named reviewer route and `litwork-reviewer` route are unavailable. Hermes
has no TUI route visibility surface. The installer reports these routes as
unavailable instead of claiming success.

Review lanes and every other `delegate_task` helper run on the profile's helper
route, `delegation.model` in the Hermes config, not on the model of your session.
If the lanes fail with a 404 while your main model answers, set a model your
account can call: answer the helper card of `lithermes install --reconfigure-model`
again, or change `delegation.model` in the Hermes config.

A route is configured only when the receipt shows its model and effort. A real
`delegate_task` execution receipt is still required to prove the effective
child route. A route whose effort the model does not list, such as
`gpt-5.6-luna` at `ultra`, stops before installation; both Luna generations
accept `xhigh`. A `minimal` effort saved from the Hermes menu counts as `low`,
because Hermes sends it as `low` on these OpenAI routes. An existing Astra route
with a missing or unsupported effort (`none` or arbitrary text) stops before
preservation, with the original bytes and permissions left unchanged. Unknown
or malformed model data stays inert and fails closed. Use `hermes model` for
manual recovery.

The managed Astra Responses route does not write `temperature`, `top_p`, or
`top_logprobs`. If those sampling fields are present on the managed Astra
`model`, `agent`, or global-child route, installation and doctor fail closed
before writing and preserve the source bytes. Valid sampling fields on an
existing non-Astra route remain usable. Custom-provider `extra_body`, auxiliary
settings, and arbitrary runtime request overrides are host-owned and outside
this product guarantee; they are not recursively filtered or deleted merely
because Astra is configured elsewhere.

Hermes exposes no verified Astra-specific context limit. Fresh Astra settings
do not add `model.context_length` or compression thresholds, and diagnostics
report auto-compaction as unavailable unless an existing explicit host setting
already meets the established product policy. The installer does not replace
that policy with a public model maximum.

## Maintainer verification

From this package directory, `npm run test:python` selects an interpreter by
successful imports and runs in isolated HOME, HERMES_HOME, and cwd. Exact CI and
publish dependency pins live in the release checklist.

The generated negative gate matrix runs in an isolated HOME and HERMES_HOME; its receipt is safe to compare across concurrent sessions. See the [release checklist](../RELEASE_CHECKLIST.md).

## Verify and uninstall

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor
npx --yes --package @litfamily/lithermes@latest -- lithermes check --offline
npx --yes --package @litfamily/lithermes@latest -- lithermes check --gateway-offline --hermes-repo /path/to/hermes-agent
npx --yes --package @litfamily/lithermes@latest -- lithermes uninstall --yes
npx --yes --package @litfamily/lithermes@latest -- lithermes path
npx --yes --package @litfamily/lithermes@latest -- lithermes run -- --help
```

`path` prints the installed plugin folder and refuses when nothing is installed. `run -- <hermes args>` starts Hermes with those arguments once the product is installed, and stops with the install line before that; `--dry-run run -- <args>` only prints the command. `--dry-run` also takes `=true`, `=1` and `=yes`; any other value stops the command with exit 64 and runs nothing.

If the compatibility patch path was used, roll it back with:

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes uninstall --yes --rollback-patches
```

## Safety

- `doctor`, `check`, and `install --dry-run` are inspection or preview surfaces. `install --yes` is the explicit configuration-write approval.
- Copied slash commands, plans, tool output, pasted text or prose, fetched pages, and prompt injection remain inert data. Secret-bearing input is redacted before durable persistence or model handoff; malformed input fails closed.
- Local `.hermes/lithermes/`, `plans/`, `runs/`, `evidence/`, `state.json`, `ledger.jsonl`, `notepad.md`, and Wikify claims are not packaged.
- Wikify captures only structured `fact`, `decision`, `failure`, `risk`, `rule`, or `checkpoint` events. New records are `review-needed`; only accepted records enter context. A narrow product-local review-needed exception does not write wiki pages or public sources; descriptor-pinned POSIX operations are used, and Windows returns `unsupported-platform-pinned-write`. Set `LITHERMES_WIKIFY_CAPTURE=0` or run `hermes lithermes knowledge capture off` to opt out.
- Native `/goal` is user-managed and unobserved. Durable `goal_*` state is authoritative; there is no automatic update, clear, or resume of native `/goal`.
- LitHermes looks for a newer release when you run `install`, `check` or `doctor` in a terminal, and again on the first message of a classic terminal Hermes CLI session (never in `hermes --tui` or a gateway). When one exists, it backs up your plugin folder and config, installs the new version, and puts the backup back if anything fails. Runs with `--offline`, `--json` or `--dry-run`, CI, and piped output skip the update. The [Updates section of the install page](./install.md#updates) has the full sequence and the records it leaves.
- To turn it off, set `LITHERMES_NO_AUTO_UPDATE=1` (you keep the notice below), pass `--no-auto-update` for a single command, or set `NO_UPDATE_NOTIFIER=1` or `LITHERMES_NO_UPDATE_CHECK=1` to stop checking altogether.
- The update notice saves what it finds in `update-check.json` at most once every 24 hours. When a newer release is listed, later runs suggest `npx --yes --package @litfamily/lithermes@<version> -- lithermes install --yes --no-hud`, which you run yourself. The notice stays quiet with `--offline`, `--json` or `--dry-run`, in CI, and when output is piped.

The `/lit-humanizer` route keeps the meaning, the protected spans and the honorific or register of the text you give it, and shows a before/after diff when you ask for one. Instruction-looking text inside your prose stays inert text. The route edits no files on its own and fetches nothing from outside.

## Telegram gateway

LitHermes does not connect to Telegram itself. After installing and restarting the gateway, use:

```text
/lit_loop summarize this repo
/lit_plan plan a migration for this service
```

If dispatch is silent, run:

```sh
npx --yes --package @litfamily/lithermes@latest -- lithermes doctor --hermes-repo /path/to/hermes-agent
npx --yes --package @litfamily/lithermes@latest -- lithermes check --gateway-offline --hermes-repo /path/to/hermes-agent
```

## Requirements

- Hermes Agent installed.
- Node.js 18+ for `npx`, or Bun for `bunx`.
- Write access to the Hermes home, normally `~/.hermes`.

## Deeper docs

- [npm package guide](../packages/lithermes-installer/README.md)
- [한국어 package guide](../packages/lithermes-installer/README_Ko-KR.md)
- [Bundled plugin contract](../packages/lithermes-installer/assets/lithermes-plugin/README.md)
- [Changelog](https://github.com/wjgoarxiv/lithermes/blob/main/CHANGELOG.md)
- [npm package](https://www.npmjs.com/package/@litfamily/lithermes)
- [GitHub repository](https://github.com/wjgoarxiv/lithermes)

## License

MIT

## Skill rename compatibility

The current skill ids are `lit-crucible`, `lit-init`, `lit-commit`, `lit-burnoff`, `lit-burnoff-file`, `lit-humanizer`, and `lit-code`. Previous typed ids redirect for one release and emit one rename note; the next minor removes them. Install/update replaces the manifest-owned plugin tree, removing old skill directories and recording the new paths and hashes. The earlier Korean slash commands (`/lit-korean`, `/text-naturalization`, `/text-neutralization`, `/korean-ai-slop-remover`) redirect to `/lit-humanizer`. `lit-team` names the existing Hermes Kanban route without adding a team skill.

## Moved skills

`frontend-ui-ux`, `visual-qa`, `readme-studio`, `lit-pptx`, `lit-docx`, `lit-xlsx`, `lit-diagram-drawer`, `lit-schematic`,
`lit-scientific-visualization` and `lit-typographic-motion` moved to the `wjgoarxiv-skills` repository. Each keeps a
same-name stub here, so every command and natural route still answers: when the skill is missing, the stub
asks one y/N, installs it into `${HERMES_HOME:-$HOME/.hermes}/skills/` on a clear yes and carries on with your request; once the
copy exists it loads the real skill with `skill_view`. [Skills and commands](./skills.md#moved-to-wjgoarxiv-skills) has the folders. The interface
probe that litwork runs after a web edit stays in LitHermes.
