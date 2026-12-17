from __future__ import annotations

import json
import re
from pathlib import Path

try:
    from . import autopilot
    from .core_commands import _join_positional
    from .core_contract import (
        LITGOAL_MEANING, _skill_body_block, conditional_uiux_skill_blocks, contract_route_block,
        reader_facing_contract_block,
    )
    from .core_plans import (
        _outside_fence_lines, plan_orchestration_issues, plan_placeholder_issues, plan_structure_issues, scope_root_issues,
        scaffold_plan, unchecked_items,
    )
    from .core_reader_args import parse_reader_facing_command_args
    from .core_routing import bind_goal_marker
    from .core_runs import build_run_agent_message, find_plan, latest_start_work_run, load_run_state, write_run_state
    from .core_runtime import _clamp_task, lithermes_dir, parse_args, plan_dir, slugify, workspace_from_option
except (ImportError, ModuleNotFoundError):
    import autopilot
    from core_commands import _join_positional
    from core_contract import (
        LITGOAL_MEANING, _skill_body_block, conditional_uiux_skill_blocks, contract_route_block,
        reader_facing_contract_block,
    )
    from core_plans import (
        _outside_fence_lines, plan_orchestration_issues, plan_placeholder_issues, plan_structure_issues, scope_root_issues,
        scaffold_plan, unchecked_items,
    )
    from core_reader_args import parse_reader_facing_command_args
    from core_routing import bind_goal_marker
    from core_runs import build_run_agent_message, find_plan, latest_start_work_run, load_run_state, write_run_state
    from core_runtime import _clamp_task, lithermes_dir, parse_args, plan_dir, slugify, workspace_from_option

def command_litgoal(raw_args: str) -> dict[str, str]:
    reader_args = parse_reader_facing_command_args(raw_args)
    args = parse_args(reader_args.command_args)
    workspace = workspace_from_option(args.options.get("worktree"))
    objective = _clamp_task(_join_positional(args.positional))
    intro = (
        "Opened the LitHermes litgoal durable runtime."
        if objective
        else "LitHermes litgoal runtime."
    )
    agent_lines = [
        objective or "Inspect and drive the active LitHermes litgoal.",
        "",
        "<lithermes-litgoal-command>",
        contract_route_block("litgoal", surface="slash-command"),
        f"workspace: {workspace}",
        LITGOAL_MEANING,
        "Durable goal state lives under .hermes/lithermes/litgoal/ (goals.json + ledger.jsonl + evidence/).",
        "Drive it through the model-facing goal tools, not prose:",
        "- goal_status to read the active objective, criteria, evidence, and quality gate;",
        "- goal_set to declare the objective and upfront success criteria (happy/edge/regression);",
        "- goal_add_criterion / goal_evidence (red|green|scenario|cleanup) / goal_criterion_status as you work;",
        "- goal_steer to redirect, goal_checkpoint to snapshot for resume;",
        "- goal_complete only succeeds once the quality gate passes (every criterion has green + scenario",
        "  evidence and no unresolved review blocker). Inspect anytime with: hermes lithermes goal status.",
        "The litgoal skill follows; it is already loaded.",
        _skill_body_block("litgoal"),
        "</lithermes-litgoal-command>",
        reader_facing_contract_block(
            reader_args.requested_mode,
            authority=reader_args.authority,
            compact=True,
        ),
    ]
    # Keep the legacy objective marker as a bounded route envelope. pre_llm_call
    # recognizes it without observing or mutating user-managed native /goal state.
    # Inspect-only /litgoal (no objective) emits no marker.
    marker = bind_goal_marker(objective)
    if marker:
        agent_lines.append(marker)
    return {
        "display": f"{intro}\nState dir: {lithermes_dir(workspace) / 'litgoal'}",
        "agent_message": "\n".join(agent_lines),
    }


def command_deep_interview(raw_args: str) -> dict[str, str]:
    reader_args = parse_reader_facing_command_args(raw_args)
    args = parse_args(reader_args.command_args)
    workspace = workspace_from_option(args.options.get("worktree"))
    # `--quick|--standard|--deep` are bare profile flags, but parse_args greedily
    # binds the next bare word as a flag value — so `--quick build a widget` would
    # consume "build". Recover any such word back into the idea text.
    profile = "standard"
    for flag in ("deep", "quick", "standard"):
        value = args.options.get(flag)
        if value:
            profile = flag
            if isinstance(value, str):
                args.positional.insert(0, value)
            break
    idea = _join_positional(args.positional)
    agent_lines = [
        idea or "Run a deep-interview clarification pass before planning.",
        "",
        "<lithermes-deep-interview-command>",
        contract_route_block("deep-interview", surface="slash-command"),
        f"workspace: {workspace}",
        f"profile: {profile}",
        "Run the LitHermes deep-interview clarity gate — load the lithermes:deep-interview skill",
        "and follow it. This is a requirements mode, NOT implementation:",
        "- one Socratic question per round, intent before detail; re-score ambiguity each round;",
        "- gather repo facts with read-only search / delegate_task before asking the user;",
        "- keep Non-goals + Decision Boundaries explicit and run one pressure pass before crystallizing;",
        "- persist state under .hermes/lithermes/deep-interview/<slug>-state.json so it can resume.",
        "When the spec is ready, do NOT build here — hand off: /lit-plan to plan it, or /lit-loop to",
        "execute it, carrying the non-goals, decision boundaries, and acceptance criteria forward.",
        "</lithermes-deep-interview-command>",
        reader_facing_contract_block(
            reader_args.requested_mode,
            authority=reader_args.authority,
            compact=True,
        ),
    ]
    return {
        "display": (
            f"Opened the LitHermes deep-interview clarity gate ({profile} profile).\n"
            "Requirements mode — clarifies, then hands off to /lit-plan or /lit-loop."
        ),
        "agent_message": "\n".join(agent_lines),
    }


def open_plans(workspace: Path) -> list[Path]:
    """Plan files (regular, not links) with at least one unticked row, by name."""
    folder = plan_dir(workspace)
    found = []
    try:
        for path in sorted(folder.glob("*.md")):
            if path.is_symlink() or not path.is_file():
                continue
            try:
                if unchecked_items(path.read_text(encoding="utf-8")):
                    found.append(path)
            except (OSError, UnicodeDecodeError):
                continue
    except OSError:
        return []
    return found


_PLAN_NOTICE_BYTES = 262144
_PLAN_SLUG = re.compile(r"^[a-z0-9][a-z0-9._-]{0,120}\.md$")
_NOTICED: set[str] = set()


def project_root(start: Path) -> Path | None:
    """The nearest folder at or above ``start`` that holds `plans/` or `.git`."""
    for folder in (start, *start.parents):
        if (folder / "plans").is_dir() or (folder / ".git").exists():
            return folder
    return None


def newest_plan_notice(session_id: str, start: Path, running_plan: str = "") -> str:
    """One line naming the newest valid plan with open rows, for a session's first turn; "" otherwise.

    A valid plan is a regular file `plans/<slug>.md` under the size cap that passes the plan structure check.
    A session already running a plan is not pointed at another one. Any read failure gives no notice."""
    if not session_id or session_id in _NOTICED:
        return ""
    _NOTICED.add(session_id)
    try:
        root = project_root(start.resolve())
        if root is None:
            return ""
        best: tuple[float, Path, int] | None = None
        for path in (root / "plans").glob("*.md"):
            if not _PLAN_SLUG.match(path.name) or path.is_symlink() or not path.is_file():
                continue
            if path.stat().st_size > _PLAN_NOTICE_BYTES:
                continue
            text = path.read_text(encoding="utf-8")
            rows = len(unchecked_items(text))
            if not rows or plan_structure_issues(text) or plan_placeholder_issues(text):
                continue
            if best is None or path.stat().st_mtime > best[0]:
                best = (path.stat().st_mtime, path, rows)
        if best is None or (running_plan and Path(running_plan).name != best[1].name):
            return ""
        return (
            f"Newest plan in this project: plans/{best[1].name} ({best[2]} open row{'s' if best[2] != 1 else ''}). "
            "If the user says to go on, that is the plan; `/start-work` runs it."
        )
    except (OSError, UnicodeDecodeError, ValueError):
        return ""


def command_start_work(raw_args: str) -> str | dict[str, str]:
    reader_args = parse_reader_facing_command_args(raw_args)
    args = parse_args(reader_args.command_args)
    workspace = workspace_from_option(args.options.get("worktree"))
    plan_name = _join_positional(args.positional)
    dry_run = bool(args.options.get("dry-run"))
    resume = bool(args.options.get("resume"))
    if plan_name.strip():
        plan = find_plan(plan_name, workspace)
    else:
        # No plan named: only the one open plan may start; with several the user picks, never the newest.
        opened = open_plans(workspace)
        if len(opened) != 1:
            msg = (
                "BLOCKED: /start-work names no plan and " + (
                    f"{len(opened)} plans are open: " + ", ".join(f"plans/{path.name}" for path in opened[:12])
                    + ". Ask the user which one to run, then `/start-work <plan>`; nothing was started."
                    if opened else f"there is no open plan in {plan_dir(workspace)} (no plan with an unticked row)."
                )
            )
            if dry_run:
                return msg
            raise ValueError(msg)
        plan = opened[0]

    if plan is None:
        target = plan_name
        msg = (
            f"BLOCKED: /start-work is execution-only for approved plans. No plan named "
            f"'{target}' was found in {plan_dir(workspace)}. Run /lit-plan first, approve "
            "the plan, then invoke /start-work <plan-name>."
        )
        if dry_run:
            return msg
        raise ValueError(msg)

    text = plan.read_text(encoding="utf-8")
    plan_issues = plan_placeholder_issues(text) + plan_structure_issues(text)
    if plan_issues:
        shown = "; ".join(plan_issues[:3]) + (f"; and {len(plan_issues) - 3} more" if len(plan_issues) > 3 else "")
        msg = f"BLOCKED: /start-work plan structure is invalid for {plan}: {shown}."
        if dry_run:
            return msg
        raise ValueError(msg)
    conditional_uiux = conditional_uiux_skill_blocks(text)
    open_items = unchecked_items(text)
    outside = scope_root_issues(text, workspace)
    scope_note = (
        "\nScope roots advisory (a todo path no `Scope roots:` line covers is not granted; add the line or settle it "
        "with the user before the todos reach them):\n" + "\n".join(f"- {issue}" for issue in outside[:8])
        if outside else ""
    )
    if dry_run:
        preview = "\n".join(f"- {item}" for item in open_items[:8]) or "- no unchecked items found"
        if resume:
            run_dir = latest_start_work_run(workspace, plan)
            if not run_dir:
                return f"BLOCKED: /start-work --resume found no prior run for {plan}."
            return f"LitHermes resume dry-run for {plan}: would resume {run_dir}\n{preview}{scope_note}"
        return f"LitHermes dry-run for {plan}:\n{preview}{scope_note}"

    if resume:
        run_dir = latest_start_work_run(workspace, plan)
        if not run_dir:
            raise ValueError(f"BLOCKED: /start-work --resume found no prior run for {plan}.")
        first_items = "\n".join(f"- {item}" for item in open_items[:5]) or "- no unchecked items found"
        pilot, token = autopilot.arm(run_dir, plan=plan, worktree=workspace)
        display = (
            f"Resumed LitHermes work run from approved plan: {run_dir}\n"
            f"Plan: {plan}\n"
            f"Open items:\n{first_items}\n"
            f"{autopilot.start_display(pilot)}"
        )
        return {
            "display": display,
            "agent_message": "\n\n".join(
                part
                for part in (
                    build_run_agent_message(
                        load_run_state(run_dir),
                        return_mode=reader_args.requested_mode,
                        return_mode_authority=reader_args.authority,
                    ),
                    conditional_uiux,
                    autopilot.envelope(run_dir, token),
                )
                if part
            ),
        }

    run_dir = write_run_state(
        workspace,
        task=f"Start work from {plan.name}",
        command="start-work",
        plan=plan,
    )
    # A typed /start-work approves the plan as it stands; its charter is read once here.
    pilot, token = autopilot.arm(run_dir, plan=plan, worktree=workspace)
    first_items = "\n".join(f"- {item}" for item in open_items[:5]) or "- no unchecked items found"
    display = (
        f"Started LitHermes work run from approved plan: {run_dir}\n"
        f"Plan: {plan}\n"
        f"Open items:\n{first_items}{scope_note}\n"
        f"{autopilot.start_display(pilot)}"
    )
    return {
        "display": display,
        "agent_message": "\n\n".join(
            part
            for part in (
                build_run_agent_message(
                    load_run_state(run_dir),
                    return_mode=reader_args.requested_mode,
                    return_mode_authority=reader_args.authority,
                ),
                conditional_uiux,
                autopilot.envelope(run_dir, token),
            )
            if part
        ),
    }


PLAN_CHECK_USAGE = "usage: hermes lithermes plan check <plan>   (reads a plan's structure; never runs its Done-when command)"
CHARTER_FORM = "Run charter: commit on <branch> in <repo>"


def plan_check_report(plan_name: str, workspace: Path) -> tuple[str, int]:
    """The read-only structure check behind `hermes lithermes plan check <plan>`: (report, exit code).

    It reads one plan of the project and prints its rows, its Done-when check line (never run) and its charter
    lines. It writes nothing and starts no process. Exit 0 for a sound plan, 1 for issues, 2 when no plan is read.
    """
    plan = find_plan(plan_name, workspace) if plan_name.strip() else None
    if plan is None:
        return f"PLAN CHECK: no plan named '{plan_name}' in {plan_dir(workspace)}", 2
    try:
        text = plan.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return f"PLAN CHECK: no plan read from {plan}: {exc.__class__.__name__}", 2
    info = autopilot.parse_plan(text, workspace)
    todo = [row for row in info.rows if not row.label.startswith("F")]
    final = [row for row in info.rows if row.label.startswith("F")]
    issues = plan_placeholder_issues(text) + plan_structure_issues(text) + plan_orchestration_issues(text)
    charters: list[str] = []
    for number, raw in _outside_fence_lines(text):
        stripped = raw.strip()
        found = autopilot._CHARTER_RE.match(stripped)
        if found:
            charters.append(found.group(1).strip("`'\""))
        elif stripped.startswith("Run charter:"):
            issues.append(f"line {number}: charter line does not read `{CHARTER_FORM}`")
    lines = [
        f"LitHermes plan check: {plan}",
        f"todo rows: {sum(1 for row in todo if not row.ticked)} open, {sum(1 for row in todo if row.ticked)} ticked",
        f"final-verifier rows: {len(final)}",
        f"Done when check: `{info.check}` (not run)" if info.check else "Done when check: none (the run is done when every row is ticked)",
        f"charter lines: {len(charters)} (the run reads the first: commit on {charters[0]})" if charters else "charter lines: none",
    ]
    lines += [f"- {issue}" for issue in issues]
    lines.append("PLAN CHECK: OK" if not issues else f"PLAN CHECK: {len(issues)} issue{'s' if len(issues) != 1 else ''}")
    return "\n".join(lines), (1 if issues else 0)


def plan_check_cli(args) -> int:
    if getattr(args, "plan_cmd", None) == "scaffold":
        workspace = Path(str(getattr(args, "worktree", ".") or ".")).expanduser().resolve()
        try:
            result = scaffold_plan(
                str(getattr(args, "slug", "") or ""), workspace,
                intent="clear" if getattr(args, "clear", False) else "unclear",
                review_required=bool(getattr(args, "review_required", False)),
                reset=bool(getattr(args, "reset", False)), force=bool(getattr(args, "force", False)),
            )
        except ValueError as exc:
            print(f"PLAN SCAFFOLD: {exc}")
            return 1
        print(json.dumps(result, sort_keys=True))
        return 0
    if getattr(args, "plan_cmd", None) != "check":
        print(PLAN_CHECK_USAGE)
        return 2
    workspace = Path(str(getattr(args, "worktree", ".") or ".")).expanduser().resolve()
    text, code = plan_check_report(str(getattr(args, "plan", "") or ""), workspace)
    print(text)
    return code
