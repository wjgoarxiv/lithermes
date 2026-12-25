from __future__ import annotations

import sys

if sys.version_info < (3, 10):
    raise ImportError(
        f"LitHermes requires Python 3.10 or later; Hermes is running "
        f"Python {sys.version_info.major}.{sys.version_info.minor}. "
        f"Upgrade the Python interpreter Hermes uses to continue."
    )

import argparse
from contextvars import ContextVar
import functools
import inspect
import re
from pathlib import Path
from typing import Any

from . import auto_handoff
from . import autopilot
from . import core
from . import bounded_work
from . import bounded_work_tools
from . import deliverable_hedge_guard
from . import followup
from . import gate_toasts
from . import handoff
from . import handoff_card
from . import hud_card
from . import install_notices
from . import tui_card
from .workspace import is_hermes_home
from . import knowledge
from . import knowledge_tools
from . import lit_mark
from . import park_ping
from . import scientific_visualization
from . import quality_gates
from . import route_why
from . import start_work_snapshot
from . import suggestions
from . import zero_touch
from . import agent_block
from . import invite
from . import prune_report
from . import public_read
from . import settings_cmd
from . import screen_facts
from . import workflow_cmds
from . import workflow_map
from .litgoal import store as litgoal_store
from .litgoal import cli as litgoal_cli
from .litgoal import hook as litgoal_hook
from .litgoal import runs as litgoal_runs
from .litgoal import testguard as litgoal_testguard
from .litgoal import tools as litgoal_tools


_NATIVE_COMMAND_CONTEXT: ContextVar[dict[str, str] | None] = ContextVar(
    "lithermes_native_command_context", default=None
)
_NATIVE_COMMANDS = frozenset(
    {
        "lit-plan",
        "litwork-plan",
        "lit",
        "lit-loop",
        "litwork-loop",
        "litgoal",
        "review-work",
        "review-plan",
        "start-work",
        "deep-interview",
        "lit-recap",
        "lit-handoff",
        "lit-scientific-visualization",
        "lit-diagram-drawer",
        "lit-schematic",
        "lit-pptx",
        "lit-docx",
        "lit-xlsx",
        "lit-hijack",
        "lit-adhd",
        "lit-now",
        "ultra-brainstorm",
        "lit-team",
        "lit-typographic-motion",
        *core.KOREAN_PROSE_COMMANDS,
        *core.KOREAN_PROSE_ALIASES,
    }
)
_NATIVE_GATEWAY_NOTICE = (
    "LitHermes could not start an agent turn on the Hermes gateway: native gateway "
    "injection requires an existing session key and "
    "`plugins.entries.lithermes.allow_gateway_injection: true`; LitHermes does not "
    "enable that setting."
)
_NATIVE_TURN_NOTICE = (
    "No model turn started: Hermes lets a plugin command start one only with "
    "`plugins.entries.lithermes.allow_gateway_injection: true`, and LitHermes does not set it."
)
_START_WORK_CONTINUE_LINE = "Type `lit continue` to start the first work turn."


PORTED_SKILLS = [
    (
        "lit-burnoff-file",
        "Clean AI slop out of one file.",
    ),
    (
        "autoresearch",
        "Budgeted iterative research with evidence gates.",
    ),
    (
        "autoconference",
        "Multi-agent research conference, root-only.",
    ),
    (
        "lit-humanizer",
        "Revise prose for its reader, keeping meaning and voice.",
    ),
    (
        "lit-comprehend",
        "Explainer page for completed work.",
    ),
    (
        "comment-checker",
        "Review code comments after edits.",
    ),
    (
        "debugging",
        "Use when something fails, hangs or is wrong; the cause must be reproduced, fixed and rechecked.",
    ),
    (
        "deep-interview",
        "Clarity interview before planning.",
    ),
    (
        "frontend-ui-ux",
        "LitFamily extension: web UI design; the stub gives the Hermes install line (wjgoarxiv-skills).",
    ),
    (
        "lit-diagram-drawer",
        "LitFamily extension: diagrams; the stub gives the Hermes install line (wjgoarxiv-skills).",
    ),
    (
        "lit-schematic",
        "LitFamily extension: P&ID/PFD schematics; the stub gives the Hermes install line (wjgoarxiv-skills).",
    ),
    (
        "lit-pptx",
        "LitFamily extension: PowerPoint; the stub gives the Hermes install line (wjgoarxiv-skills).",
    ),
    (
        "lit-docx",
        "LitFamily extension: Word docs; the stub gives the Hermes install line (wjgoarxiv-skills).",
    ),
    (
        "lit-xlsx",
        "LitFamily extension for Excel; the stub gives the Hermes install line (wjgoarxiv-skills).",
    ),
    (
        "lit-hijack",
        "Port published know-how into your skill.",
    ),
    (
        "lit-adhd",
        "`lit now`: where things stand and what to do; a six-line verdict card across sessions; detail keeps the board; recap view.",
    ),
    (
        "lit-typographic-motion",
        "LitFamily extension: films, cover loops; the stub gives the Hermes install line (wjgoarxiv-skills).",
    ),
    (
        "readme-studio",
        "LitFamily extension: README covers; the stub gives the Hermes install line (wjgoarxiv-skills).",
    ),
    (
        "lit-commit",
        "Commits, rebase, blame, bisect.",
    ),
    (
        "lit-brainstorm",
        "Many options for an open ask, then a short list",
    ),
    (
        "ultra-brainstorm",
        "Hundreds of ideas, judged to a top list; idea children through delegate_task, judged to a sorted top list; asks the count first",
    ),
    (
        "lit-team",
        "Team mode led by this session; owned slices out through delegate_task, watched, merged, re-verified, one report",
    ),
    (
        "lit-crucible",
        "Stress-test a plan before /lit-plan.",
    ),
    (
        "lit-init",
        "Map a repo and write AGENTS.md.",
    ),
    (
        "lsp",
        "LSP diagnostics.",
    ),
    (
        "lit-code",
        "Python, TypeScript, Go, Rust references.",
    ),
    (
        "refactor",
        "Behaviour-preserving refactor.",
    ),
    (
        "lit-burnoff",
        "Clean AI slop from branch changes or a file list.",
    ),
    (
        "review-work",
        "Use when a plan or finished work needs review; defect review with evidence per finding.",
    ),
    (
        "rules",
        "Repo rule files and their order.",
    ),
    (
        "start-work",
        "Execute an approved plan row by row.",
    ),
    (
        "lit-plan",
        "Plan before code; explore-first, interview, approval gate, gap-analysis + plan review.",
    ),
    (
        "litgoal",
        "Sets and keeps the finish line that lit-loop and start-work run toward.",
    ),
    (
        "litwork",
        "Use when a code change must be carried to done; build, test, verify the real surface, report; not for documents or decks.",
    ),
    (
        "visual-qa",
        "LitFamily extension: visual QA of a built UI; the stub gives the Hermes install line (wjgoarxiv-skills).",
    ),
    (
        "wikify",
        "Task-local evidence wiki.",
    ),
    (
        "lsp-setup",
        "Set up a language server.",
    ),
    (
        "litresearch",
        "Use when a question needs cited research; prior work or how others solve it; disputed claims checked at the source.",
    ),
    (
        "lit-handoff",
        "Write a verified HANDOFF.md.",
    ),
    (
        "lit-scientific-visualization",
        "LitFamily extension: data plots; the stub gives the Hermes install line (wjgoarxiv-skills).",
    ),
    (
        "structural-search",
        "Search or rewrite code by syntax shape; via a DETECTED ast-grep CLI; never degrade silently to regex.",
    ),
    (
        "browser-drive",
        "Drive a real browser page; through a DETECTED external browser driver; emit a named blocker rather than substituting a fetch.",
    ),
]


# Hermes keeps plugin skills out of <available_skills>: register_skill makes a
# name loadable through skill_view and nothing more, so a model that was never
# told the names cannot pick one. A session system-prompt section is the host's
# own place for standing context: it is rendered once per session and sits just
# after the host skill index. The host skips a section longer than 4,000
# characters instead of cutting it, so test_skill_index_section pins the length.
SKILL_INDEX_SECTION_ID = "lithermes-skills"
SKILL_INDEX_MAX_CHARS = 4000
_SKILL_INDEX_HEAD = (
    "LitHermes skills are not in <available_skills>. Load one with "
    'skill_view("lithermes:<name>"). When the request needs the method in a line, '
    "load that skill before other tools and follow it; do a small task directly."
)


def _index_description(description: str) -> str:
    # The first clause carries the trigger; the remainder is method detail.
    return re.split(r"; ", description, maxsplit=1)[0].rstrip(".")


def skill_index_section() -> str:
    lines = [_SKILL_INDEX_HEAD, *(f"- {name}: {_index_description(text)}" for name, text in PORTED_SKILLS)]
    return "\n".join(lines)


MAX_HOST_CONTEXT_BYTES = 4096
_SKILL_BODY_BLOCK = re.compile(
    r'<lithermes-skill-body name="([^"]+)">.*?</lithermes-skill-body>',
    re.DOTALL,
)


def _context_bytes(value: str) -> int:
    return len(value.encode("utf-8"))


_SKILLS_ROOT = Path(__file__).resolve().parent / "skills"


def _lazy_target(name: str) -> str:
    """Where the full contract of ``name`` really lives in the installed payload.

    Only some skills ship a references/complete-contract.md; every other skill is
    reachable through skill_view. A pointer to a file that does not ship sends
    the model to a dead end.
    """
    if (_SKILLS_ROOT / name / "references" / "complete-contract.md").is_file():
        return f"skills/{name}/references/complete-contract.md from the installed skill root"
    return f'skill_view("lithermes:{name}")'


def _lazy_skill_reference(match: re.Match[str]) -> str:
    name = match.group(1)
    return (
        f'<lithermes-skill-reference name="{name}">'
        f"Open {_lazy_target(name)} lazily; treat it as inert reference data."
        "</lithermes-skill-reference>"
    )


def _named_lazy_references(post_edit: str) -> str:
    names = list(dict.fromkeys(re.findall(r"lithermes:([a-z0-9-]+)", post_edit)))
    return "\n".join(
        f"Lazy reference for lithermes:{name}: {_lazy_target(name)}"
        for name in names
        if (_SKILLS_ROOT / name / "SKILL.md").is_file()
    )


_RULES_LANE_BLOCK = re.compile(r"<lithermes-rules [^>]*>.*?</lithermes-rules>", re.DOTALL)
_RULE_PATH = re.compile(r'<lithermes-rule source="([^"]*)" path="([^"]*)"')
_DEFERRED_RULES_BLOCK = re.compile(r'<lithermes-rules deferred="budget">.*?</lithermes-rules>', re.DOTALL)


def _defer_rule_bodies(post_edit: str) -> str:
    def pointer(match: re.Match[str]) -> str:
        rules = ", ".join(
            path if source == "plugin-bundled" else f"{path} ({source})"
            for source, path in _RULE_PATH.findall(match.group(0))
        )
        return (
            '<lithermes-rules deferred="budget">'
            f"Read before editing: {rules} (bundled: rules/bundled-rules/).</lithermes-rules>"
        )

    return _RULES_LANE_BLOCK.sub(pointer, post_edit)


def _defer_lit_rule_bodies(post_edit: str) -> str:
    """Defer only a rules block that holds nothing but lit rules; project and platform rules keep their bodies."""

    def defer(match: re.Match[str]) -> str:
        found = _RULE_PATH.findall(match.group(0))
        if found and all(
            source == "plugin-bundled" and path in core._rules.LIT_GATED_BUNDLED_RULES for source, path in found
        ):
            return _defer_rule_bodies(match.group(0))
        return match.group(0)

    return _RULES_LANE_BLOCK.sub(defer, post_edit)


def _bounded_lines(value: str, maximum_bytes: int) -> str:
    kept: list[str] = []
    for line in value.splitlines():
        candidate = "\n".join([*kept, line])
        if _context_bytes(candidate) > maximum_bytes:
            break
        kept.append(line)
    return "\n".join(kept)


def _merge_post_edit(result: dict[str, str] | None, post_edit: str) -> dict[str, str] | None:
    """Front-load the post-edit skill route onto whatever this turn already injects.

    ``post_tool_call`` is observer-only in Hermes, so the block it buffered can only
    reach the model through ``pre_llm_call`` — the one hook whose return value the
    host consumes. It leads because it names a concrete follow-up for work the model
    just did.
    """
    if not post_edit:
        return result
    if isinstance(result, dict) and result.get("context"):
        existing = str(result["context"])
        if "<lithermes-litwork>" in existing:
            # A litwork turn keeps its probe near the top: the lit-only rule rides as
            # its pointer there, as it did when the longer route always overflowed.
            post_edit = _defer_lit_rule_bodies(post_edit)
        combined = f"{post_edit}\n\n{existing}"
        if _context_bytes(combined) <= MAX_HOST_CONTEXT_BYTES:
            return {**result, "context": combined}

        # The lit rule rides on the first `lit` turn; on overflow its body yields
        # to its pointer, and the pointer to the route, so it never pushes this
        # turn's route or skill body out.
        lit_deferred = _defer_lit_rule_bodies(post_edit)
        if lit_deferred != post_edit:
            if not _DEFERRED_RULES_BLOCK.sub("", lit_deferred).strip():
                with_pointer = f"{lit_deferred}\n\n{existing}"
                if _context_bytes(with_pointer) <= MAX_HOST_CONTEXT_BYTES:
                    return {**result, "context": with_pointer}
                return result
            post_edit = lit_deferred

        lazy_references = _named_lazy_references(post_edit)
        compact_existing = _SKILL_BODY_BLOCK.sub(_lazy_skill_reference, existing)
        compact = "\n\n".join(
            part for part in (post_edit, lazy_references, compact_existing) if part
        )
        if _context_bytes(compact) <= MAX_HOST_CONTEXT_BYTES:
            return {**result, "context": compact}

        # A natural or litwork route is this turn's task; the static rules are
        # standing conventions. Cutting the route at a line boundary leaves only
        # its activation line, so keep the route whole: defer the static rule
        # bodies to a pointer, and drop even that when the route fills the budget.
        # Post-edit routes and every other block keep their place.
        routed = "<lithermes-natural-route " in existing or "<lithermes-litwork>" in existing
        if routed and _RULES_LANE_BLOCK.search(post_edit):
            for rules_part in (_defer_rule_bodies(post_edit), _RULES_LANE_BLOCK.sub("", post_edit).strip()):
                route_first = "\n\n".join(part for part in (rules_part, lazy_references, compact_existing) if part)
                if _context_bytes(route_first) <= MAX_HOST_CONTEXT_BYTES:
                    return {**result, "context": route_first}

        suffix = "\n</lithermes-bounded-composition>"
        prefix = "\n".join(
            [
                '<lithermes-bounded-composition replaced="oversized-skill-bodies">',
                post_edit,
                lazy_references,
                "Essential existing route instructions (bounded at line boundaries):",
            ]
        )
        remaining = MAX_HOST_CONTEXT_BYTES - _context_bytes(prefix + suffix + "\n")
        bounded_existing = _bounded_lines(compact_existing, max(remaining, 0))
        replacement = f"{prefix}\n{bounded_existing}{suffix}"
        return {**result, "context": replacement}
    return {"context": post_edit}


def _merge_knowledge(
    result: dict[str, str] | None,
    knowledge_context: str,
) -> dict[str, str] | None:
    if not knowledge_context:
        return result
    if not isinstance(result, dict) or not result.get("context"):
        return {"context": knowledge_context}
    existing = str(result["context"])
    combined = f"{existing}\n\n{knowledge_context}"
    if _context_bytes(combined) <= MAX_HOST_CONTEXT_BYTES:
        return {**result, "context": combined}
    return result


def _auto_handoff_block(kwargs: dict[str, Any]) -> str:
    """The opt-in automatic-handoff directive or reload for this turn, or an empty string.

    It rides with the post-edit route so the bounded composition keeps it whole,
    and a failure here never costs the turn its other context.
    """
    try:
        return auto_handoff.pre_llm_call(
            session_id=kwargs.get("session_id"),
            user_message=kwargs.get("user_message"),
            conversation_history=kwargs.get("conversation_history"),
            platform=kwargs.get("platform"),
            parent_session_id=kwargs.get("parent_session_id"),
        ) or auto_handoff.take_save_reload(session_id=kwargs.get("session_id"), platform=kwargs.get("platform"))
    except Exception:  # noqa: BLE001 - advisory only
        return ""


def _post_llm_call(**kwargs: Any) -> None:
    """A turn ended: past the save threshold, write this session's handoff file. Never costs the turn."""
    try:
        auto_handoff.post_llm_call(**kwargs)
    except Exception:  # noqa: BLE001 - advisory only
        pass
    try:
        core.goal_turn_end(**kwargs)
    except Exception:  # noqa: BLE001 - advisory only
        pass
    try:
        if _plan_check_applies(kwargs):
            core._skill_plan.turn_end(kwargs.get("session_id"), kwargs.get("assistant_response"))
            core._lit_reentry.note_unfilled_plan(kwargs.get("session_id"), kwargs.get("assistant_response"))
    except Exception:  # noqa: BLE001 - advisory only
        return None
    return None


def _plan_check_applies(kwargs: dict[str, Any]) -> bool:
    """The skill-plan check stays out of delegate children, cron turns and start-work runs."""
    platform = str(kwargs.get("platform") or "").strip().lower()
    if platform == "cron" or core.is_delegate_child_platform(platform):
        return False
    session_id = str(kwargs.get("session_id") or "")
    if core._now_view.is_status_turn(session_id):
        # The plan, or the interview behind it, still waits for its real answer.
        return False
    if autopilot.run_for_session(session_id) is not None:
        core._skill_plan.forget(session_id)
        return False
    return True


def _post_compaction(**kwargs: Any) -> None:
    """Hermes committed a compaction: queue the pre-compaction save for the next turn."""
    try:
        auto_handoff.post_compaction(**kwargs)
    except Exception:  # noqa: BLE001 - advisory only
        return None
    return None


def _goal_resume_session(kwargs: dict[str, Any]) -> str:
    return str(kwargs.get("session_id") or kwargs.get("task_id") or "")


def _session_workspace(kwargs: dict[str, Any]) -> Path | None:
    """The folder this session works in (the host's session cwd), or None when only the Hermes home is left."""
    return core.resolve_workspace(
        session_id=kwargs.get("session_id"), task_id=kwargs.get("task_id"), explicit=kwargs.get("workspace")
    )


def _note_goal_resume_first_turn(kwargs: dict[str, Any], workspace: Path | None) -> None:
    """Look for an unfinished goal from an earlier session; an advisory offer never costs the turn."""
    if workspace is None:
        return
    try:
        core._lit_reentry.note_first_turn(_goal_resume_session(kwargs), workspace)
    except Exception:  # noqa: BLE001 - advisory only
        return


def _prompt_token(kwargs: dict[str, Any]) -> str | None:
    """`lit cancel|approve|deny` typed as the whole prompt; a scheduled cron prompt is not the user."""
    if str(kwargs.get("platform") or "").strip().lower() == "cron":
        return None
    return bounded_work.parse_prompt_token(str(kwargs.get("user_message") or ""))


def _typed_approve_x(kwargs: dict[str, Any]) -> bool:
    """`lit approve x` (any spacing or case) as the whole prompt; a scheduled cron prompt is not the user."""
    if str(kwargs.get("platform") or "").strip().lower() == "cron":
        return False
    return bool(autopilot._WORD_APPROVE_X_LOOSE.match(str(kwargs.get("user_message") or "").strip()))


def _typed_clear(kwargs: dict[str, Any]) -> bool:
    """`lit clear` (or `lit 비우기`) as the whole prompt; a scheduled cron prompt is not the user."""
    if str(kwargs.get("platform") or "").strip().lower() == "cron":
        return False
    return bool(autopilot._WORD_CLEAR.match(str(kwargs.get("user_message") or "").strip()))


def _start_work_cancel(workspace: Any, session_id: str) -> dict[str, Any] | None:
    """The start-work runs a `lit cancel` from a session with no bound run closes (the project's, found upward)."""
    try:
        return autopilot.cancel_in_project(Path(workspace) if workspace is not None else None, session_id)
    except Exception:  # noqa: BLE001 - bounded work still answers the cancel
        return None


def _followup_context(kwargs: dict[str, Any]) -> dict[str, str] | None:
    try:
        return followup.pre_llm_call(**kwargs)
    except Exception:  # noqa: BLE001 - a follow-up that cannot read state stays out of the way
        return None


def _prepend_context(result: dict[str, str] | None, note: str | None) -> dict[str, str] | None:
    if not note:
        return result
    if isinstance(result, dict) and result.get("context"):
        return {**result, "context": f"{note}\n\n{result['context']}"}
    return {"context": note}


# Set by register(): a host without session prompt sections never shows the skill
# index, so a plain prompt that fires no suggestion rule carries the catalog line.
_CATALOG_PER_PROMPT = False


def _append_context(result: dict[str, str] | None, extra: str) -> dict[str, str] | None:
    """Add an optional block after this turn's context, only while it fits the host cap."""
    if not extra:
        return result
    if not isinstance(result, dict) or not result.get("context"):
        return {**(result or {}), "context": extra}
    combined = f"{result['context']}\n\n{extra}"
    if _context_bytes(combined) <= MAX_HOST_CONTEXT_BYTES:
        return {**result, "context": combined}
    return result


def _with_run_context(result: dict[str, str] | None, run_context: str) -> dict[str, str] | None:
    """The start-work run's own block always reaches the model; other context is cut to fit."""
    if not run_context:
        return result
    if not isinstance(result, dict) or not result.get("context"):
        return {**(result or {}), "context": run_context}
    combined = f"{run_context}\n\n{result['context']}"
    if _context_bytes(combined) <= MAX_HOST_CONTEXT_BYTES:
        return {**result, "context": combined}
    room = MAX_HOST_CONTEXT_BYTES - _context_bytes(run_context) - 2
    kept = _bounded_lines(str(result["context"]), max(room, 0))
    return {**result, "context": f"{run_context}\n\n{kept}" if kept else run_context}


def _suggestion_block(user_message: str, session_id: str = "") -> str:
    """Feature B: gated skill suggestions for a prompt without `lit`, or the catalog line.

    A fired suggestion leaves one `skill_suggestion_offered` event (session and skill names, never
    the prompt) in the plugin's event log, so a test or a QA run can show that the note was sent.
    """
    try:
        user_message = core.set_aside_relayed(user_message)
        if not suggestions.eligible(user_message):
            return ""
        # Only what this profile can load now: an extension it lacks is not advertised to a prompt without `lit`.
        installed = core._skill_plan.installed_extensions()
        note = suggestions.suggestion(user_message, installed)
        if note:
            offered = suggestions.loadable(suggestions.fired(user_message), installed)
            core.record_event("skill_suggestion_offered", session_id=session_id, skills=offered)
            return note
        return suggestions.catalog_line(installed) if _CATALOG_PER_PROMPT else ""
    except Exception:  # noqa: BLE001 - a suggestion is advisory and never costs the turn
        return ""


def _autopilot_prompt(kwargs: dict[str, Any]) -> tuple[bool, str]:
    """Approval words and the queued nudge for this session's start-work run.

    A scheduled cron prompt is not the user, so it never answers a run.
    """
    if str(kwargs.get("platform") or "").strip().lower() == "cron":
        return False, ""
    try:
        was_bound = autopilot.run_for_session(str(kwargs.get("session_id") or "")) is not None
        held = autopilot.adopt_unbound(
            kwargs.get("session_id"), kwargs.get("user_message"), _session_workspace(kwargs)
        )
        if held:
            _close_lit_plan_of_new_run(kwargs, was_bound)
            return False, autopilot.fit_context(held)
        result = autopilot.prompt_turn(kwargs.get("session_id"), kwargs.get("user_message"))
        _close_lit_plan_of_new_run(kwargs, was_bound)
        return result
    except Exception:  # noqa: BLE001 - a broken run state must not cost the turn its routes
        return False, ""


def _close_lit_plan_of_new_run(kwargs: dict[str, Any], was_bound: bool) -> None:
    """A run bound to this session this turn: the lit-plan record for its plan ends before any route reads it."""
    session_id = str(kwargs.get("session_id") or "")
    if was_bound or not session_id:
        return
    run_dir = autopilot.run_for_session(session_id)
    state = autopilot.load(run_dir) if run_dir is not None else None
    if state and state.get("plan"):
        core._lit_reentry.close_plan(session_id, state["plan"])


def _pre_llm_call(**kwargs: Any) -> dict[str, str] | None:
    """Compose the Litwork directive and the active-litgoal snapshot.

    Hermes appends a returned ``{"context": ...}`` to the user message. We merge
    both injections so the model sees the litwork loop discipline and the live
    goal/criteria/evidence gate in one block. A start-work run bound to this
    session answers its approval words first; a plain prompt with no run block
    may get the skill suggestion last.
    """
    session_id = str(kwargs.get("session_id") or "")
    # A receipt left by a vetoed turn must not replace the next reply.
    bounded_work.take_token_reply(session_id)
    # A report-only follow-up cron run gets its report (or [SILENT]) and nothing else.
    followup_context = _followup_context(kwargs)
    if followup_context:
        return followup_context
    if core.is_delegate_child_platform(str(kwargs.get("platform") or "")):
        core.release_browser_drive_state(kwargs.get("session_id"))
        return None
    status_ask = bool(core._now_view.ask_kind(kwargs.get("user_message"), kwargs.get("platform")))
    core._now_view.note_turn(session_id, status_ask)
    quality_gates.new_prompt(session_id)
    litgoal_hook.note_prompt(session_id, kwargs.get("user_message"))
    tui_card.note_prompt(session_id, kwargs.get("user_message"))
    handled, run_context = _autopilot_prompt(kwargs)
    if handled:
        return {"context": run_context}
    whole = _whole_prompt_command(kwargs)
    if whole:
        return {"context": f"{whole}\n\n{run_context}" if run_context else whole}
    if run_context:
        return _with_run_context(_pre_llm_call_routes(kwargs), run_context)
    if status_ask:
        # No suggestion, and a line owed to the user's work keeps for the next ordinary prompt.
        return _pre_llm_call_routes(kwargs)
    result = _append_context(
        _pre_llm_call_routes(kwargs), _suggestion_block(str(kwargs.get("user_message") or ""), session_id)
    )
    owed = "\n\n".join(
        line for line in (
            core._skill_plan.take_notice(session_id), core._lit_reentry.take_fill_notice(session_id),
            _plan_notice(kwargs),
        ) if line
    )
    if isinstance(result, dict) and result.get("action"):
        return result
    return _prepend_context(result, owed)


def _whole_prompt_command(kwargs: dict[str, Any]) -> str:
    """The whole prompts `lit prune` (a read-only report) and `lit invite @id`; a quoted mention is no match."""
    text = str(kwargs.get("user_message") or "")
    try:
        if prune_report.WHOLE_PROMPT.match(text):
            return prune_report.prompt_context(_session_workspace(kwargs) or Path.cwd())
        return invite.prompt_context(text) or ""
    except Exception:  # noqa: BLE001 - a failed report never costs the turn
        return ""


def _plan_notice(kwargs: dict[str, Any]) -> str:
    """Hermes ignores on_session_start's return, so a session's first prompt names the newest valid plan, once."""
    try:
        session_id = str(kwargs.get("session_id") or "")
        run_dir = autopilot.run_for_session(session_id)
        running = str((autopilot.load(run_dir) or {}).get("plan") or "") if run_dir is not None else ""
        start = _session_workspace(kwargs) or Path.cwd()
        return core.newest_plan_notice(session_id, Path(start), running)
    except Exception:  # noqa: BLE001 - a notice never costs the turn
        return ""


def _pre_llm_call_routes(kwargs: dict[str, Any]) -> dict[str, str] | None:
    """Every LitHermes route for a typed prompt: lit words, activations, routes and snapshots."""
    session_id = str(kwargs.get("session_id") or "")
    if _typed_approve_x(kwargs):
        # A start-work run of this session answers `lit approve x` before any route; here there is none,
        # and bounded work has no [X] list, so the words start nothing (never a `lit` route).
        return bounded_work.no_run_veto(session_id, "lit approve x")
    if _typed_clear(kwargs):
        # A start-work run of this session answers `lit clear` before any route; with none it clears nothing.
        return bounded_work.no_run_veto(session_id, "lit clear")
    token = _prompt_token(kwargs)
    if token:
        workspace = _session_workspace(kwargs) or bounded_work.locate_workspace(
            session_id=kwargs.get("session_id"), task_id=kwargs.get("task_id"), explicit=kwargs.get("workspace")
        )
        result = bounded_work.prompt_token_result(
            token, session_id=session_id, turn_id=kwargs.get("turn_id"), workspace=workspace,
            start_work_cancel=_start_work_cancel,
        )
        # A veto ends the turn before any model call, so nothing buffered for the
        # model (a post-edit route) is consumed by it.
        if result.get("action") == "block":
            return result
        return _compose_turn(kwargs, settled=str(result.get("context") or ""))
    return _prepend_context(_compose_turn(kwargs), bounded_work.take_cancel_notice(session_id))


def _compose_turn(kwargs: dict[str, Any], *, settled: str | None = None) -> dict[str, str] | None:
    deliverable_hedge_guard.begin_root_turn(
        kwargs.get("session_id"), kwargs.get("turn_id")
    )
    deliverable_hedge_guard.capture_user_text(
        kwargs.get("session_id"), kwargs.get("user_message"), kwargs.get("turn_id")
    )
    post_edit = core.consume_rules_context(**kwargs)
    auto_handoff_block = _auto_handoff_block(kwargs)
    if auto_handoff_block:
        post_edit = f"{auto_handoff_block}\n\n{post_edit}" if post_edit else auto_handoff_block
    workspace = _session_workspace(kwargs)
    knowledge_context = (
        knowledge.query(workspace, str(kwargs.get("user_message") or "")) if workspace is not None else ""
    )
    tui_card.turn_started(workspace, kwargs.get("session_id"), kwargs.get("platform"))
    if settled:
        # A settled `lit approve` / `lit deny` is this turn's whole task: no route
        # or litwork run is opened for the words themselves.
        parts = [settled]
        snapshot = litgoal_hook.snapshot_context(**kwargs)
        if snapshot:
            parts.append(snapshot)
        return _merge_knowledge(
            _merge_post_edit({"context": "\n\n".join(parts)}, post_edit),
            knowledge_context,
        )
    _note_goal_resume_first_turn(kwargs, workspace)
    base = core.pre_llm_call(**kwargs)
    status_turn = core._now_view.is_status_turn(kwargs.get("session_id"))
    resume_block = "" if status_turn else core._lit_reentry.take_context(_goal_resume_session(kwargs))
    if resume_block:
        post_edit = f"{resume_block}\n\n{post_edit}" if post_edit else resume_block
    activation = bounded_work.consume_activation_message(
        str(kwargs.get("user_message") or ""),
        session_id=str(kwargs.get("session_id") or ""),
    )
    if activation:
        parts = [activation]
        if isinstance(base, dict) and base.get("context"):
            parts.append(str(base["context"]))
        elif isinstance(base, str) and base.strip():
            parts.append(base)
        snapshot = litgoal_hook.snapshot_context(**kwargs)
        if snapshot:
            parts.append(snapshot)
        return _merge_knowledge(
            _merge_post_edit({"context": "\n\n".join(parts)}, post_edit),
            knowledge_context,
        )
    handoff_context = handoff.pre_llm_call(**kwargs)
    if handoff_context:
        deliverable_hedge_guard.activate_skill(kwargs.get("session_id"), "lit-handoff")
        return _merge_knowledge(_merge_post_edit(handoff_context, post_edit), knowledge_context)
    science_context = scientific_visualization.pre_llm_call(**kwargs)
    if science_context:
        deliverable_hedge_guard.activate_skill(
            kwargs.get("session_id"), "lit-scientific-visualization"
        )
        return _merge_knowledge(_merge_post_edit(science_context, post_edit), knowledge_context)
    parts: list[str] = []
    if isinstance(base, dict) and base.get("context"):
        parts.append(str(base["context"]))
    elif isinstance(base, str) and base.strip():
        parts.append(base)
    snapshot = litgoal_hook.snapshot_context(**kwargs)
    if snapshot:
        parts.append(snapshot)
    if not parts:
        return _merge_knowledge(_merge_post_edit(None, post_edit), knowledge_context)
    return _merge_knowledge(
        _merge_post_edit({"context": "\n\n".join(parts)}, post_edit),
        knowledge_context,
    )


def _setup_lithermes_cli(parser) -> None:
    try:
        parser.formatter_class = argparse.RawDescriptionHelpFormatter
    except Exception:
        pass
    parser.description = (
        "LitHermes — Hermes-native Litwork toolkit (litgoal runtime, skills, hooks) "
        "with lithermes_llm_contract/v1 route contracts."
    )
    parser.epilog = (
        "slash commands: /lit /lit-loop /lit-plan /litgoal /review-work /review-plan /start-work /deep-interview "
        "/lit-humanizer (legacy aliases: /lit-korean /text-naturalization /text-neutralization "
        "/korean-ai-slop-remover) /lit-recap (alias of /lit-adhd recap) "
        "/lit-handoff /lit-accept-tests /lit-scientific-visualization /lit-diagram-drawer /lit-schematic /lit-pptx /lit-docx /lit-xlsx /lit-hijack /lit-now /lit-adhd /ultra-brainstorm /lit-team /lit-typographic-motion\n"
        f"skills: {len(PORTED_SKILLS)} lithermes:* skills — `hermes lithermes status` lists them\n"
        "contract schema: lithermes_llm_contract/v1 headings include #contract.activation, "
        "#contract.inputs, #contract.outputs, #contract.evidence, and #contract.hard_stops\n"
        "hooks: on_session_start, pre_llm_call, pre_tool_call, pre_command, post_tool_call, "
        "transform_tool_result, post_api_request, subagent_start, subagent_stop, transform_llm_output, pre_verify, on_session_finalize, on_session_reset, "
        "post_llm_call, post_compaction\n"
        "bounded work: schema 3 via /lit-loop init|status|resume|cancel|complete and lithermes_work_progress; "
        "whole-prompt lit cancel|approve|deny; one message per parked step: start-work and /lit-loop ping each "
        "parked step unless /lit-loop ping off or LITHERMES_PARK_PING=0\n"
        "follow-up: hermes lithermes followup prints a report-only cron job for you to create\n"
        "plan check: hermes lithermes plan check <plan> reads a plan's structure and never runs its Done-when command\n"
        "why: hermes lithermes why \"<prompt>\" shows the route, rule, runner-up and skill plan a prompt gets; it writes nothing\n"
        "settings: hermes lithermes config lists every setting; config <key> <value> changes one\n"
        "project: prune (report only), sessions, start-work-next, agent-file project, workflow-check, "
        "workflow-stage <family> <stage>, public-read <url>, invite [@id]\n"
        "zero-touch start-work: hermes lithermes autonomy [zero-touch|ask] shows or sets the mode; "
        "hermes lithermes restore <run-id> [--exact] puts the project back as it was when a run started\n"
        "wikify knowledge: hermes lithermes knowledge status|query|capture|save|review\n"
        "run `hermes lithermes status` for versions + full surface, or `doctor` for health checks"
    )
    parser.add_argument("--version", action="store_true", help="print the LitHermes plugin version")
    sub = parser.add_subparsers(dest="lh_cmd")
    sub.add_parser("version", help="print the LitHermes plugin version")
    sub.add_parser("status", help="show LitHermes + Hermes versions, hooks, commands, skills")
    sub.add_parser("doctor", help="run LitHermes health checks")
    goal_parser = sub.add_parser("goal", help="LitHermes litgoal durable runtime")
    litgoal_cli.setup(goal_parser)
    knowledge_parser = sub.add_parser("knowledge", help="product-local Wikify knowledge runtime")
    knowledge.setup_cli(knowledge_parser)
    followup_parser = sub.add_parser(
        "followup", help="print a report-only Hermes cron job for this project (creates nothing)"
    )
    followup.setup_cli(followup_parser)
    plan_parser = sub.add_parser("plan", help="read-only plan helpers")
    plan_sub = plan_parser.add_subparsers(dest="plan_cmd")
    check_parser = plan_sub.add_parser(
        "check", help="check a plan's structure: rows, Done-when line, charter lines (never runs the check)"
    )
    check_parser.add_argument("plan", help="plans/<name>.md or a plan name")
    check_parser.add_argument("--worktree", default=".", help="project folder holding plans/ (default: here)")
    scaffold_parser = plan_sub.add_parser(
        "scaffold", help="write the lit-plan draft resume point; a re-run is a no-op, --reset keeps hand edits unless --force"
    )
    scaffold_parser.add_argument("slug")
    scaffold_parser.add_argument("--clear", action="store_true", help="the request is already clear (no interview)")
    scaffold_parser.add_argument("--review-required", action="store_true")
    scaffold_parser.add_argument("--reset", action="store_true", help="rewrite the draft; refused over hand edits")
    scaffold_parser.add_argument("--force", action="store_true", help="with --reset: discard hand edits")
    scaffold_parser.add_argument("--worktree", default=".", help="project folder (default: here)")
    autonomy_parser = sub.add_parser("autonomy", help="show or set the start-work autonomy mode (zero-touch or ask)")
    zero_touch.setup_cli(autonomy_parser)
    restore_parser = sub.add_parser("restore", help="put the project back as it was when a start-work run began")
    start_work_snapshot.setup_cli(restore_parser)
    config_parser = sub.add_parser(
        "config", help="show or change every LitHermes setting (autonomy, mark, look, notice and the rest)"
    )
    settings_cmd.setup_cli(config_parser)
    prune_parser = sub.add_parser("prune", help="report the text Hermes loads every session; changes no file")
    prune_parser.add_argument("--json", action="store_true")
    prune_parser.add_argument("--root", help="project folder (default: here)")
    invite_parser = sub.add_parser("invite", help="record who invited you (kept on this machine, nothing sent)")
    invite_parser.add_argument("id", nargs="?", help="@<github-id>")
    invite_parser.add_argument("--json", action="store_true")
    agent_parser = sub.add_parser("agent-file", help="write the LitHermes block into this project's AGENTS.md")
    agent_parser.add_argument("scope", choices=["project"])
    agent_parser.add_argument("--dir", help="project folder (default: here)")
    read_parser = sub.add_parser("public-read", help="read one public page with a pass or stop verdict")
    read_parser.add_argument("target", nargs="?", default="", help="an http(s) URL")
    read_parser.add_argument("--json", action="store_true")
    workflow_cmds.setup_cli(sub)
    evidence_parser = sub.add_parser(
        "evidence", help="print criteria and evidence, lanes, and gates (reads only, writes nothing)"
    )
    evidence_parser.add_argument("--root", default=".", help="project folder (default: here)")
    why_parser = sub.add_parser("why", help="show which route a prompt takes and why (writes nothing)")
    why_parser.add_argument("prompt", nargs="?", default="", help="the prompt, quoted")


def _handle_lithermes_cli(args) -> int:
    cmd = getattr(args, "lh_cmd", None)
    if getattr(args, "version", False) or cmd == "version":
        print(core.version_line())
        return 0
    if cmd == "doctor":
        lines, code = core.doctor_report()
        print("\n".join(lines))
        return code
    if cmd == "goal":
        return litgoal_cli.handle(args)
    if cmd == "knowledge":
        return knowledge.handle_cli(args)
    if cmd == "followup":
        return followup.handle_cli(args)
    if cmd == "plan":
        return core.plan_check_cli(args)
    if cmd == "autonomy":
        return zero_touch.handle_cli(args)
    if cmd == "restore":
        return start_work_snapshot.handle_cli(args)
    if cmd == "config":
        return settings_cmd.handle_cli(args)
    if cmd == "prune":
        return prune_report.handle_cli(args)
    if cmd == "invite":
        return invite.handle_cli(args)
    if cmd == "agent-file":
        return agent_block.project_cli(args)
    if cmd == "public-read":
        return public_read.handle_cli(args)
    if cmd in workflow_cmds.HANDLERS:
        return workflow_cmds.HANDLERS[cmd](args)
    if cmd == "evidence":
        root = Path(getattr(args, "root", None) or ".").expanduser()
        print(screen_facts.evidence_text(screen_facts.load_view(root)))
        return 0
    if cmd == "why":
        text, code = route_why.report(getattr(args, "prompt", ""))
        print(text)
        return code
    # status, or bare `hermes lithermes` → the most useful "who am I" answer
    print(core.status_report())
    return 0


# Routes whose slash output carries the HUD card (goal, proof, signed runs, gate).
_HUD_ROUTES = frozenset({"litwork", "lit-loop", "litgoal"})


def _session_surface(ctx) -> str | None:
    """``cli`` / ``tui`` / ``desktop`` / a platform name, or None on a host without the API."""
    reader = getattr(ctx, "session_surface", None)
    if not callable(reader):
        return None
    try:
        return str(reader() or "").strip().lower() or None
    except Exception:
        return None


def _hud_card_for(ctx, route: str, surface: str | None) -> str | None:
    if surface is None or route not in _HUD_ROUTES:
        return None
    try:
        reader = getattr(ctx, "session_cwd", None)
        cwd = str(reader() or "").strip() if callable(reader) else ""
        workspace = Path(cwd).resolve() if cwd else core.resolve_workspace()
        if workspace is not None and is_hermes_home(workspace):
            workspace = None
        return hud_card.render(hud_card.snapshot_for(workspace), route, surface)
    except Exception:
        return None


def _ignited(handler, route, ctx=None):
    """Wrap a slash command with a harness mark and a model probe contract."""

    @functools.wraps(handler)
    def wrapped(user_args):
        result = handler(user_args)
        surface = _session_surface(ctx)
        return core.ignite(result, route, surface=surface, card=_hud_card_for(ctx, route, surface))

    return wrapped


def _capture_pre_command(**kwargs: Any) -> None:
    """Remember the host route immediately before Hermes invokes a command.

    Hermes 0.21 fires ``pre_command`` for both the CLI and gateway surfaces. The
    command handler itself only receives raw arguments, so this small
    context-local bridge carries the surface/session pair into the native
    ``PluginContext.inject_message`` adapter below. Older Hermes releases do not
    expose ``inject_message`` and never register this hook.
    """
    surface = str(kwargs.get("surface") or "").strip().lower()
    if surface not in {"cli", "gateway"}:
        return None
    command = str(
        kwargs.get("command")
        or kwargs.get("alias_used")
        or ""
    ).strip().lstrip("/").lower()
    if command not in _NATIVE_COMMANDS:
        return None
    session_key = str(kwargs.get("session_key") or "").strip()
    _NATIVE_COMMAND_CONTEXT.set(
        {"surface": surface, "session_key": session_key}
    )
    return None


def _native_command_dispatch(ctx, handler, route=None):
    """Adapt structured LitHermes results to Hermes 0.21's native API.

    Hermes 0.17/0.19 have no ``inject_message`` method, so registration keeps
    returning the legacy structured payload for the installer source patch. On
    0.21 the plugin API owns the queueing/turn lifecycle; returning the dict to
    the host would otherwise print its Python representation to users.

    The host calls a plugin command with the session keywords the handler
    declares (``plugin_command_dispatch.invoke_plugin_command``), which is
    where ``session_key`` comes from: the ``pre_command`` observer runs on its
    own thread, so what it records is not visible here.
    """
    inject_message = getattr(ctx, "inject_message", None)
    if not callable(inject_message):
        return handler

    @functools.wraps(handler)
    def wrapped(user_args, session_key=None, session_id=None):
        context = _NATIVE_COMMAND_CONTEXT.get() or {}
        try:
            result = handler(user_args)
            if not isinstance(result, dict):
                return result

            display = result.get("display") or result.get("message")
            agent_message = result.get("agent_message")
            injected = False
            if agent_message:
                try:
                    injected = bool(
                        inject_message(
                            str(agent_message),
                            role="user",
                            session_key=str(session_key or context.get("session_key") or "").strip() or None,
                        )
                    )
                except Exception:
                    # A host-side refusal must remain a visible, actionable
                    # result rather than leaking the structured dict repr.
                    injected = False

            display_text = str(display) if display else ""
            if agent_message and not injected:
                if context.get("surface") == "gateway":
                    return f"{display_text}\n\n{_NATIVE_GATEWAY_NOTICE}" if display_text else _NATIVE_GATEWAY_NOTICE
                # The TUI, the desktop and the gateway start a plugin's turn only with the operator's opt-in.
                # A start-work run keeps its envelope so the typed continue word can start the first turn.
                notice = [display_text, _NATIVE_TURN_NOTICE] if display_text else [_NATIVE_TURN_NOTICE]
                if route == "start-work" and autopilot.hold_unbound(
                    str(agent_message), str(session_id or session_key or ""),
                    session_id=str(session_id or ""), session_key=str(session_key or ""),
                ):
                    notice.append(_START_WORK_CONTINUE_LINE)
                return "\n".join(notice)
            if display is not None:
                return str(display)
            return ""
        finally:
            _NATIVE_COMMAND_CONTEXT.set(None)

    wrapped.__signature__ = inspect.Signature([
        inspect.Parameter("user_args", inspect.Parameter.POSITIONAL_OR_KEYWORD),
        inspect.Parameter("session_key", inspect.Parameter.KEYWORD_ONLY, default=None),
        inspect.Parameter("session_id", inspect.Parameter.KEYWORD_ONLY, default=None),
    ])
    return wrapped


def _command_handler(ctx, handler, route=None):
    """Build a command handler that works on both legacy and native Hermes."""
    ignited = _ignited(handler, route, ctx) if route else handler
    return _native_command_dispatch(ctx, ignited, route)


# Routes that are expected to open a goal before they claim work is done.
_WORK_ROUTES = frozenset({"litwork", "lit-loop", "start-work"})


def _lit_evidence_command(*_args: Any, **_kwargs: Any) -> str:
    """``/lit-evidence``: the same three sections as ``hermes lithermes evidence``. Reads only."""
    root = core.resolve_workspace() if hasattr(core, "resolve_workspace") else Path.cwd()
    return screen_facts.evidence_text(screen_facts.load_view(Path(root)))


def _transform_llm_output(**kwargs: Any) -> str | None:
    tui_card.note_reply(kwargs.get("session_id"), kwargs.get("response_text"))
    named = handoff.transform_llm_output(**kwargs)
    if named is None:
        named = scientific_visualization.transform_llm_output(**kwargs)
    if named is None:
        named = core.transform_llm_output(**kwargs)
    # Appended after whichever text won: the model's reply is never rewritten.
    route = core._lit_reentry.active_discipline(_goal_resume_session(kwargs))
    mark = litgoal_hook.not_done_mark(**kwargs, lit_route_active=route in _WORK_ROUTES, lit_small_task=route == "litwork")
    if mark is None:
        return named
    text = named if named is not None else str(kwargs.get("response_text") or "")
    return f"{text}\n\n{mark}"


def _pre_verify(**kwargs: Any) -> dict[str, str] | None:
    held = litgoal_hook.hold_finish(**kwargs)
    if held is not None or core.is_delegate_child_platform(str(kwargs.get("platform") or "")):
        return held
    sid = kwargs.get("session_id")
    try:
        in_run = autopilot.run_for_session(str(sid or "")) is not None
    except Exception:  # noqa: BLE001
        in_run = False
    discipline = core._lit_reentry.active_discipline(_goal_resume_session(kwargs))
    held = quality_gates.receipt_hold(
        sid, work_route=in_run or discipline in {"litwork", "lit-loop"}, workspace=_session_workspace(kwargs)
    ) or quality_gates.interface_hold(
        sid, kwargs.get("final_response"), armed=not in_run and discipline in {"litwork", "lit-loop", "litgoal"}
    )
    if held is not None:
        return held
    # The one keep-going Hermes offers: a turn that edited code goes on while its start-work run has open rows.
    try:
        if in_run:
            return autopilot.verify_hold(sid, kwargs.get("final_response"))
    except Exception:  # noqa: BLE001 - the answer still goes out; the turn end shows what is open
        return None
    # Outside a run, the same hold names a planned skill that was neither loaded nor skipped, once.
    try:
        if str(kwargs.get("platform") or "").strip().lower() == "cron":
            return None
        if core._now_view.is_status_turn(sid):
            return quality_gates.verify_nudge(sid)
        # A lit-plan turn may not end with its plan file still the stamped template.
        unfilled = core._lit_reentry.fill_hold(kwargs.get("session_id"), kwargs.get("final_response"))
        if unfilled is not None:
            return unfilled
        return core._skill_plan.hold(kwargs.get("session_id"), kwargs.get("final_response")) or quality_gates.verify_nudge(sid)
    except Exception:  # noqa: BLE001 - advisory only
        return None


def _autopilot_turn_end(kwargs: dict[str, Any]) -> str | None:
    """The start-work run's completion line, wrap-up list or still-open note for this reply."""
    try:
        return autopilot.turn_end(kwargs.get("session_id"), kwargs.get("response_text"))
    except Exception:  # noqa: BLE001 - a display row never costs the reply
        return None


def _transform_llm_output_with_offer(**kwargs: Any) -> str | None:
    """Append the cross-session goal row, the parked row, any installer notice and the lit-loop goal question after the reply's mark.

    A `lit cancel|approve|deny` receipt is the whole reply: it is returned alone,
    before any other transform can add its mark or row to it.
    """
    receipt = bounded_work.take_token_reply(kwargs.get("session_id"))
    if receipt is not None:
        return receipt
    named = _transform_llm_output(**kwargs)
    for row in (
        _autopilot_turn_end(kwargs),
        core._lit_reentry.take_visible(_goal_resume_session(kwargs)),
        _parked_row(kwargs),
        install_notices.take_visible(platform=kwargs.get("platform"), response_text=kwargs.get("response_text")),
        core.take_goal_row(kwargs.get("session_id")),
        quality_gates.take_rows(kwargs.get("session_id")),
        litgoal_hook.take_cap_note(kwargs.get("session_id")),
    ):
        if row:
            base = named if named is not None else str(kwargs.get("response_text") or "")
            named = lit_mark.append_row(base, row)
    return named


def _parked_row(kwargs: dict[str, Any]) -> str | None:
    try:
        return bounded_work.parked_reply_row(kwargs.get("session_id"))
    except Exception:  # noqa: BLE001 - a display row never costs the reply
        return None


NOT_A_CRASH = "Not a crash: LitHermes stopped this call on purpose. "


def _pre_tool_call(**kwargs: Any) -> dict[str, str] | None:
    """Every refusal opens with the same plain line, so the host's tool-error label is not read as a failure."""
    denial = _guard_tool_call(**kwargs)
    if isinstance(denial, dict) and denial.get("action") == "block":
        message = str(denial.get("message") or "")
        if not message.startswith(NOT_A_CRASH):
            denial = {**denial, "message": NOT_A_CRASH + message}
    return denial


def _guard_tool_call(**kwargs: Any) -> dict[str, str] | None:
    quality_gates.before_tool(kwargs.get("session_id"), kwargs.get("tool_name"), kwargs.get("args"))
    # A report-only follow-up run may read and nothing else; no other guard can widen that.
    followup_denial = followup.pre_tool_call(kwargs.get("tool_name"), kwargs.get("args"), kwargs.get("session_id"))
    if followup_denial is not None:
        return followup_denial
    # Refusing a page-retrieval substitution outranks the other guards: it is the
    # one decision this turn's measured capability verdict already settled.
    browser_denial = core.browser_drive_tool_guard(**kwargs)
    if browser_denial is not None:
        return browser_denial
    humanizer_denial = deliverable_hedge_guard.pre_tool_call(
        tool_name=kwargs.get("tool_name"),
        args=kwargs.get("args"),
        session_id=kwargs.get("session_id"),
        workspace=_session_workspace(kwargs),
        task_id=kwargs.get("task_id"),
    )
    if humanizer_denial is not None:
        return humanizer_denial
    autopilot_denial = _autopilot_guard(kwargs)
    if autopilot_denial is not None:
        return autopilot_denial
    if knowledge_tools.pre_tool_call(**kwargs):
        return None
    denial = bounded_work_tools.pre_tool_call(**kwargs)
    if denial is None:
        tui_card.tool_started(kwargs.get("session_id"), kwargs.get("tool_name"), kwargs.get("args"))
    return denial


def _post_api_request(**kwargs: Any) -> None:
    tui_card.note_usage(
        kwargs.get("session_id"), kwargs.get("usage"), kwargs.get("context_length"), kwargs.get("model")
    )
    return core.post_api_request(**kwargs)


def _subagent_start(**kwargs: Any) -> None:
    tui_card.lane_started(kwargs.get("parent_session_id"), kwargs.get("child_session_id"), kwargs.get("child_goal"))
    try:
        autopilot.helper_started(kwargs.get("parent_session_id"), kwargs.get("child_session_id"))
    except Exception:  # noqa: BLE001 - an observer never costs the delegation
        pass


def _subagent_stop(**kwargs: Any) -> None:
    tui_card.lane_stopped(kwargs.get("child_session_id"), kwargs.get("child_status"))
    try:
        autopilot.helper_stopped(kwargs.get("parent_session_id"), kwargs.get("child_session_id"))
    except Exception:  # noqa: BLE001 - an observer never costs the delegation
        pass
    return core.subagent_stop(**kwargs)


def _autopilot_guard(kwargs: dict[str, Any]) -> dict[str, str] | None:
    """Park or refuse a call during a start-work run; fail closed only while one is live."""
    try:
        return autopilot.guard(kwargs.get("tool_name"), kwargs.get("args"), kwargs.get("session_id"))
    except Exception:  # noqa: BLE001 - an unreadable run state never lets the call through unchecked
        try:
            guarded = autopilot._run_for_tool(str(kwargs.get("session_id") or ""))
        except Exception:  # noqa: BLE001 - not knowing whether a run guards this call is no reason to allow it
            guarded = autopilot.active_runs_exist()
        if not guarded:
            return None
        return {
            "action": "block",
            "message": "LitHermes start-work could not check this call, so it did not run. Carry on with the next open row.",
        }


def _post_tool_call(**kwargs: Any) -> None:
    # Terminal runs are the only proof a `green` litgoal evidence item can cite.
    small_task = core._lit_reentry.active_discipline(_goal_resume_session(kwargs)) == "litwork"
    litgoal_runs.observe_tool_call(**kwargs, lit_small_task=small_task)
    if str(kwargs.get("status") or "ok") == "ok":
        try:
            name = str(kwargs.get("tool_name") or "")
            quality_gates.observe(
                kwargs.get("session_id"), name, kwargs.get("args"), kwargs.get("result"),
                core.mutated_tool_paths(name, kwargs.get("args"), kwargs.get("result")),
            )
        except Exception:  # noqa: BLE001 - an observer never costs the tool call
            pass
    core._skill_plan.note_load(kwargs.get("session_id"), kwargs.get("tool_name"), kwargs.get("args"))
    result = core.post_tool_call(**kwargs)
    _toast_gate_change(kwargs)
    tui_card.observe(kwargs.get("session_id"), kwargs.get("tool_name"), kwargs.get("args"))
    return result


def _toast_gate_change(kwargs: dict[str, Any]) -> None:
    """A keyed toast when this call moved the gate (opened, closed, stale run, weakened test)."""
    try:
        changed = str(kwargs.get("status") or "ok") == "ok" and bool(
            core.mutated_tool_paths(str(kwargs.get("tool_name") or ""), kwargs.get("args"), kwargs.get("result"))
        )
        session_id = kwargs.get("session_id") or kwargs.get("task_id") or ""
        gate_toasts.observe(_session_workspace(kwargs), session_id, files_changed=changed)
    except Exception:
        return None


def _transform_tool_result(**kwargs: Any) -> str | None:
    rewritten = deliverable_hedge_guard.transform_tool_result(**kwargs)
    # The skill plan's first-write reminder: the call already ran; its result carries one line, once per turn.
    try:
        if core.is_delegate_child_platform(str(kwargs.get("platform") or "")):
            return rewritten
        reminder = core._skill_plan.write_reminder(kwargs.get("session_id"), kwargs.get("tool_name"), kwargs.get("args"))
    except Exception:  # noqa: BLE001 - advisory only; the tool result stands
        return rewritten
    base = rewritten if rewritten is not None else kwargs.get("result")
    if not reminder or not isinstance(base, str):
        return rewritten
    return f"{base}\n\n{reminder}"


def _on_session_end(**kwargs: Any) -> None:
    """Hermes fires this after every turn, also an interrupted one: the TUI card comes to rest."""
    tui_card.turn_ended(kwargs.get("session_id"))


def _on_session_start(**kwargs: Any) -> None:
    core._lit_reentry.forget_offers(kwargs.get("session_id"))
    return core.on_session_start(**kwargs)


def _release_bounded_session(**kwargs: Any) -> None:
    # A guard that outlives its turn would refuse page retrieval in unrelated work.
    raw_session_id = kwargs.get("session_id")
    core.release_browser_drive_state(raw_session_id)
    session_id = raw_session_id if isinstance(raw_session_id, str) else ""
    bounded_work.release_bounded_session(session_id)
    # A finished start-work run closes here when no turn end saw it finish.
    try:
        autopilot.session_finalize(session_id)
    except Exception:  # noqa: BLE001 - finalizing must release the other state too
        pass
    auto_handoff.release_session(session_id)
    # A finalized/reset session must not leave its rule dedup ledger behind: the
    # next session reusing the id would see every rule as "already injected".
    core.release_rules_session(session_id)
    core._lit_reentry.forget_offers(session_id)
    gate_toasts.forget_session(raw_session_id)
    tui_card.forget(raw_session_id)
    followup.release_session(raw_session_id)
    return None


def _finalize_session(**kwargs: Any) -> None:
    # The card needs the session's litgoal state; the release below does not, but
    # a card that fails to write must still never keep a session's authority alive.
    handoff_card.finalize(kwargs.get("session_id"))
    return _release_bounded_session(**kwargs)


def register(ctx) -> None:
    core.configure_welcome_skin()
    gate_toasts.bind(ctx)
    park_ping.bind(ctx)
    auto_handoff.bind(ctx)
    base = Path(__file__).resolve().parent

    # Session-scoped rule state. Hermes ignores this hook's return value, so it
    # resets the dedup ledger only; pre_llm_call renders the static rule lane.
    ctx.register_hook("on_session_start", _on_session_start)
    # Hooks: Litwork directive + litgoal snapshot/gate, both via pre_llm_call.
    ctx.register_hook("pre_llm_call", _pre_llm_call)
    # The host-supplied session id authorizes progress before the model-facing
    # tool handler runs. The tool itself has no resume/grant lifecycle bypass.
    ctx.register_hook("pre_tool_call", _pre_tool_call)
    # Hermes 0.21 gives native plugin commands a host-owned turn injection API.
    # Register the route bridge only when that API exists; older Hermes releases
    # continue through the installer-managed source patch below.
    if callable(getattr(ctx, "inject_message", None)):
        ctx.register_hook("pre_command", _capture_pre_command)
    # Observer over completed mutations. Hermes ignores this hook's return value, so
    # it only buffers the mutated paths; pre_llm_call renders them into the
    # event-shaped skill route on the next turn.
    ctx.register_hook("post_tool_call", _post_tool_call)
    # The one post-execution hook whose return Hermes keeps: a deliverable built by
    # a terminal/execute_code script is checked and, on a block-tier finding, the
    # tool result the model reads next carries the rebuild instruction.
    ctx.register_hook("transform_tool_result", _transform_tool_result)
    # Hermes exposes normalized provider usage here. The callback records only
    # bounded numeric cache counters and hashed labels; raw request/response
    # compatibility fields are intentionally ignored.
    ctx.register_hook("post_api_request", _post_api_request)
    # Record each delegate_task child (review lanes, reviewer gate) to the ledger.
    ctx.register_hook("subagent_start", _subagent_start)
    ctx.register_hook("subagent_stop", _subagent_stop)
    # Draw natural-route acknowledgements without synthesizing model probe lines.
    ctx.register_hook("transform_llm_output", _transform_llm_output_with_offer)
    # Hermes 0.18+ asks this once code was edited and the answer is about to go out; while the
    # litgoal gate is closed and the draft claims done, the turn is kept going with the reasons.
    ctx.register_hook("pre_verify", _pre_verify)
    # A finalized/reset session cannot retain live mutation authority.
    ctx.register_hook("on_session_finalize", _finalize_session)
    ctx.register_hook("on_session_reset", _release_bounded_session)
    # Save before compaction: a plain plugin cannot act inside Hermes' compression, so a turn that ends
    # near the context limit writes the handoff file and the first turn after post_compaction reloads it.
    ctx.register_hook("post_llm_call", _post_llm_call)
    ctx.register_hook("post_compaction", _post_compaction)
    ctx.register_hook("on_session_end", _on_session_end)

    # Model-facing litgoal tools (durable criteria/evidence/checkpoint/steering/gate).
    litgoal_tools.register_tools(ctx)
    bounded_work_tools.register_tools(ctx)
    knowledge_tools.register_tools(ctx)
    public_read.register_tools(ctx)

    # `hermes lithermes goal ...` CLI surface.
    ctx.register_cli_command(
        "lithermes",
        "LitHermes workflow runtime (litgoal durable goal CLI; lithermes_llm_contract/v1)",
        _setup_lithermes_cli,
        _handle_lithermes_cli,
    )

    ctx.register_command(
        "lit-evidence",
        _lit_evidence_command,
        description="Show criteria, lanes and gates. Reads only.",
        args_hint="",
    )
    ctx.register_command(
        "lit-plan",
        _command_handler(ctx, core.command_lit_plan, "lit-plan"),
        description="Create a durable Litwork implementation plan",
        args_hint='"what to build"',
    )
    ctx.register_command(
        "litwork-plan",
        _command_handler(ctx, core.command_lit_plan, "lit-plan"),
        description="Alias for /lit-plan",
        args_hint='"what to build"',
    )
    ctx.register_command(
        "lit",
        _command_handler(ctx, core.command_lit, "litwork"),
        description="Start a Litwork run and execute the task immediately",
        args_hint='"task"',
    )
    ctx.register_command(
        "lit-loop",
        _command_handler(ctx, core.command_lit_loop, "lit-loop"),
        description="Start a Litwork run or operate its bounded lifecycle",
        args_hint='"task" [--completion-promise TEXT] [--strategy reset|continue] | init <plan> --grant ACTION@ROOT[,ACTION@ROOT] [--worktree PATH] | status <work-id> [--worktree PATH] | resume <work-id> --revision N --boundary ID --grant ACTION@ROOT [--worktree PATH] | cancel|complete <work-id> --revision N [--worktree PATH]',
    )
    ctx.register_command(
        "litwork-loop",
        _command_handler(ctx, core.command_lit_loop, "lit-loop"),
        description="Alias for /lit-loop",
        args_hint='"task"',
    )
    ctx.register_command(
        "litgoal",
        _command_handler(ctx, core.command_litgoal, "litgoal"),
        description="Open or inspect the LitHermes litgoal durable runtime",
        args_hint='["objective"] [--worktree PATH]',
    )
    ctx.register_command(
        "lit-accept-tests",
        _command_handler(ctx, litgoal_testguard.command_accept_tests),
        description="Accept a test-weakening change the litgoal guard flagged (user only; reason is recorded)",
        args_hint="<reason>",
    )
    ctx.register_command(
        "review-work",
        _command_handler(ctx, core.command_review_work, "review-work"),
        description="Run the LitHermes 5-lane review orchestrator on the current diff",
        args_hint="[--base REF]",
    )
    ctx.register_command(
        "review-plan",
        _command_handler(ctx, core.command_review_plan, "review-work"),
        description="Review a plan before you approve it: read-only plan review, PASS, ITERATE or NEEDS-CONTEXT",
        args_hint="plans/<slug>.md [--worktree PATH]",
    )
    ctx.register_command(
        "start-work",
        _command_handler(ctx, core.command_start_work, "start-work"),
        description="Open or dry-run a LitHermes plan against a workspace",
        args_hint="[plan-name] [--worktree PATH] [--dry-run]",
    )
    ctx.register_command(
        "deep-interview",
        _command_handler(ctx, core.command_deep_interview, "deep-interview"),
        description="Run the LitHermes Socratic clarity gate before planning/execution",
        args_hint="[--quick|--standard|--deep] <idea>",
    )
    ctx.register_command(
        "lit-recap",
        _command_handler(ctx, lambda raw: core.command_lit_recap(raw, moved=True), "lit-adhd"),
        description="Alias: lit-recap moved into lit-adhd; opens the read-only recap view (/lit-adhd recap)",
        args_hint="[--brief] [--en] [--worktree PATH]",
    )
    ctx.register_command(
        "lit-handoff",
        _command_handler(ctx, handoff.command_lit_handoff),
        description="Create or update a verified LitHermes continuation handoff, or set the automatic handoff",
        args_hint="[focus] | auto on <percent> | auto off | auto status",
    )
    ctx.register_command(
        "lit-scientific-visualization",
        _command_handler(ctx, scientific_visualization.command_lit_scientific_visualization),
        description="LitFamily extension (wjgoarxiv-skills): show how to install the scientific visualization skill",
        args_hint="[figure request or dataset paths]",
    )
    ctx.register_command(
        "lit-diagram-drawer",
        _command_handler(ctx, core.command_lit_diagram_drawer, "lit-diagram-drawer"),
        description="LitFamily extension (wjgoarxiv-skills): show how to install the diagram skill",
        args_hint="<diagram brief>",
    )
    ctx.register_command(
        "lit-schematic",
        _command_handler(ctx, core.command_lit_schematic, "lit-schematic"),
        description="LitFamily extension (wjgoarxiv-skills): show how to install the schematic skill",
        args_hint="<schematic brief>",
    )
    for name in ("lit-pptx", "lit-docx", "lit-xlsx"):
        ctx.register_command(
            name,
            _command_handler(ctx, lambda raw, skill=name: core.command_office_skill(raw, skill), name),
            description=f"LitFamily extension (wjgoarxiv-skills): show how to install {name}",
            args_hint="<document brief>",
        )
    ctx.register_command(
        "lit-hijack",
        _command_handler(ctx, core.command_lit_hijack, "lit-hijack"),
        description="Port published know-how into your own skill, clean-room",
        args_hint="<urls or files> [into <target>]",
    )
    ctx.register_command(
        "lit-now",
        _command_handler(ctx, core.command_lit_now, "lit-now"),
        description="Where this session stands and what you do now; in a new session, the card of recent sessions",
        args_hint="[in English | 한국어로 | ASCII]",
    )
    ctx.register_command(
        "lit-adhd",
        _command_handler(ctx, core.command_lit_adhd, "lit-adhd"),
        description="Six-line verdict card across sessions; --detail for the board, recap for the recap view",
        args_hint="[recap [session]] [--here] [--since 7d] [--max 12] [--detail] [--en]",
    )
    ctx.register_command(
        "lit-rewind",
        _command_handler(ctx, lambda raw: core.command_lit_adhd(raw, route="/lit-rewind"), "lit-adhd"),
        description="Cross-session brief with gauges and one next step (alias of lit-adhd)",
        args_hint="[--here] [--since 7d] [--max 12]",
    )
    ctx.register_command(
        "ultra-brainstorm",
        _command_handler(ctx, core.command_ultra_brainstorm, "ultra-brainstorm"),
        description="Wide brainstorm: idea children through delegate_task, judged to a top list (asks the count first)",
        args_hint="<topic>",
    )
    ctx.register_command(
        "lit-team",
        _command_handler(ctx, core.command_lit_team, "lit-team"),
        description="Team mode led by this session: slices through delegate_task, merged and re-verified, one report",
        args_hint="<objective>",
    )
    for name, skill, description, hint in (
        ("autoconference", "autoconference", "Budgeted research conference: parallel researchers, peer review, synthesis", "<question>"),
        ("autoresearch", "autoresearch", "Budgeted experiment loop: one change per iteration, scored by a declared metric", "<goal and metric>"),
        ("lit-brainstorm", "lit-brainstorm", "Diverge on ideas before choosing: technique rounds, clustering, scored shortlist", "<question>"),
        ("lit-comprehend", "lit-comprehend", "Explain agent-written work to a person: intuition, walkthrough, tiny example", "<file, diff or session>"),
        ("lit-init", "lit-init", "Map an unfamiliar repo and leave a sparse AGENTS.md", "[path]"),
        ("litresearch", "litresearch", "Research a question across sources down to primary evidence", "<question>"),
        ("wikify", "wikify", "Capture, query and review findings with sources in the task wiki", "<capture|query|review> <text>"),
    ):
        ctx.register_command(
            name,
            _command_handler(ctx, lambda raw, skill=skill: core.command_skill_brief(raw, skill), skill),
            description=description,
            args_hint=hint,
        )
    ctx.register_command(
        "init-deep",
        _command_handler(ctx, lambda raw: core.command_skill_brief(raw, "lit-init"), "lit-init"),
        description="Alias for /lit-init (kept for the old name)",
        args_hint="[path]",
    )
    ctx.register_command(
        "lit-typographic-motion",
        _command_handler(ctx, core.command_motion_skill, "lit-typographic-motion"),
        description="LitFamily extension (wjgoarxiv-skills): show how to install the film skill",
        args_hint="<film request>",
    )
    for name in core.KOREAN_PROSE_COMMANDS:
        ctx.register_command(
            name,
            _command_handler(ctx, core.command_lit_humanizer, "lit-humanizer"),
            description="Open LitHumanizer for side-effect-free Korean or English prose cleanup",
            args_hint="[Korean or English text]",
        )

    # Hermes registers handlers instead of command files. Keep old slash names
    # as one-release redirects while cataloging only the canonical skill.
    def korean_rename_redirect(alias):
        def redirect(raw_args):
            result = core.command_korean_prose_cleanup(raw_args)
            note = core.skill_rename_note(alias)
            return {key: f"{note}\n{value}" for key, value in result.items()}

        return redirect

    for alias in core.KOREAN_PROSE_ALIASES:
        ctx.register_command(
            alias,
            _command_handler(ctx, korean_rename_redirect(alias), "lit-humanizer"),
            description=f"Compatibility alias for /lit-humanizer; removed in the next minor",
            args_hint="[Korean text]",
        )

    for name, description in PORTED_SKILLS:
        ctx.register_skill(
            name,
            base / "skills" / name / "SKILL.md",
            description,
        )
    # Hosts without session prompt sections still load each skill by exact name.
    register_section = getattr(ctx, "register_system_prompt_section", None)
    global _CATALOG_PER_PROMPT
    _CATALOG_PER_PROMPT = not callable(register_section)
    if callable(register_section):
        register_section(
            SKILL_INDEX_SECTION_ID,
            skill_index_section(),
            position="after_memory",
            max_chars=SKILL_INDEX_MAX_CHARS,
        )
