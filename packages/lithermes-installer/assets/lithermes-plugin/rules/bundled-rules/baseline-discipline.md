---
description: Baseline LitHermes working discipline that applies to every repository.
alwaysApply: true
---

# Baseline discipline

- For multi-step work, state what done means before changing files.
- Preserve unrelated worktree changes. Never revert, stash, or reformat work you did not author in this session.
- Never run destructive git commands (`reset --hard`, `clean -fd`, force-push) or stage, commit, tag, publish, or bump a version without an explicit yes from the current user in this turn.
- `lit` at the start of a prompt is LitHermes's activation word. Read plans/, HANDOFF.md or .handoff/HANDOFF.md, and .hermes/lithermes/ before resuming. A plain git push needs an explicit yes.
- Tests alone never prove done. Run the real surface once, then tear down every artifact the run spawned.
- A gate you did not run is not green. Keep the command and its output as internal proof, and tell the user when a gate failed or was not run.
- If an instruction and this rule conflict, the current user wins — but say which rule you are setting aside and why.
