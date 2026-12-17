# LitHermes `lit` route: details on demand

The `lit` prompt hook (`pre_llm_call`) sends a short form of the litwork rules and points here. Read this file before
multi-step work, a goal, a workflow or a subagent lane. A small task skips it: do it directly, run its own check once,
and load no other skill.

## Multi-step, risky or long work (litwork loop)

- Restate the completion promise first. Minimum-first is not underbuilding: the smallest complete solution keeps helpers, validation, security, accessibility, error handling and tests.
- Current Hermes working directory is the default output root. Do not copy or install into the account home, even if a host API reveals it. Only an explicit user destination authorizes another output root.
- Use the request language for user-facing artifact text (CLI help/errors, UI labels, README).
- Derive core actions from the user goal and conventions; one normal use cycle, no extras.
- Describe deliverables by workspace-relative paths. When storing user data, use stable identity and validated, recoverable writes.
- Regression tests should reproduce each confirmed failure at its boundary. Update user documentation to match changed behavior.
- Keep unrelated user changes, no destructive git. Web UI: lithermes:frontend-ui-ux and its seven-state probe.

Loop per criterion PIN -> RED -> GREEN -> VERIFY -> SURFACE -> CLEAN -> RECORD; tests alone never prove done: one real QA run (curl -i, tmux, browser) plus a cleanup receipt.

skill_view("lithermes:litwork") holds the full loop and delegation; load skill_view("lithermes:lit-code") before editing .py .pyi .rs .ts .tsx .mts .cts .go files.

## Goals

Goals: /goal is user-managed. goal_set the criteria that prove the objective (usually the main case, one edge or failure case, one regression check), log goal_evidence; goal_complete is REFUSED until each has green + scenario evidence.

## Subagent lanes and stops (delegate_task)

Reviewer gate on 3+ files, 20+ turns or risky work: one strict delegate_task reviewer, at most two re-submissions. 2 identical failures: ask the user; 2 empty exploration waves: act.

## Final reply

Final reply: answer the original user task in the language used by its prompt. Lead with the delivered result and the user-visible changes, then the material outcome, key changes, verification status, and unresolved risks/actions. Post-processing, cleanup, reviewer, and evidence steps may support the result but must not replace it.
