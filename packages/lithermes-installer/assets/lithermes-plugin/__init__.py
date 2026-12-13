from __future__ import annotations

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
from . import suggestions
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
        "Remove AI-generated slop with the LitHermes cleanup discipline.",
    ),
    (
        "autoresearch",
        "Run a budgeted Hermes-native iterative research family with bounded authority and evidence gates.",
    ),
    (
        "autoconference",
        "Run a root-only Hermes research conference when real multi-agent delegation is available.",
    ),
    (
        "lit-humanizer",
        "Revise prose for its reader and genre while preserving meaning, voice, and material limits.",
    ),
    (
        "lit-comprehend",
        "Build a self-contained explainer artifact so a human can reason about completed work.",
    ),
    (
        "comment-checker",
        "Review comments after edits using the LitHermes comment policy.",
    ),
    (
        "debugging",
        "Use when something fails, hangs or returns a wrong result; the cause must be reproduced, fixed and rechecked.",
    ),
    (
        "deep-interview",
        "Run the Socratic deep-interview clarity gate before planning.",
    ),
    (
        "frontend-ui-ux",
        "LitFamily extension for interface building and design (wjgoarxiv-skills); the stub gives the Hermes install line.",
    ),
    (
        "lit-diagram-drawer",
        "LitFamily extension for diagrams (wjgoarxiv-skills); the stub gives the Hermes install line.",
    ),
    (
        "lit-schematic",
        "LitFamily extension for P&IDs, PFDs and equipment schematics (wjgoarxiv-skills); the stub gives the Hermes install line.",
    ),
    (
        "lit-pptx",
        "LitFamily extension for PowerPoint decks (wjgoarxiv-skills); the stub gives the Hermes install line.",
    ),
    (
        "lit-docx",
        "LitFamily extension for Word documents (wjgoarxiv-skills); the stub gives the Hermes install line.",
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
        "Where things stand across sessions: a six-line verdict card with one next step; detail keeps the board; recap view.",
    ),
    (
        "lit-typographic-motion",
        "LitFamily extension for films and README cover loops (wjgoarxiv-skills); the stub gives the Hermes install line.",
    ),
    (
        "readme-studio",
        "LitFamily extension for READMEs and covers (wjgoarxiv-skills); the stub gives the Hermes install line.",
    ),
    (
        "lit-commit",
        "Run the git-history specialist for commits, rebases, blame and bisect.",
    ),
    (
        "lit-brainstorm",
        "Many options for an open ask, then a short list",
    ),
    (
        "ultra-brainstorm",
        "Hundreds of idea children through delegate_task, judged to a sorted top list; asks the count first",
    ),
    (
        "lit-team",
        "This session leads a team: owned slices out through delegate_task, watched, merged, re-verified, one report",
    ),
    (
        "lit-crucible",
        "Stress-test a plan with delegate_task lanes before handing off to /lit-plan.",
    ),
    (
        "lit-init",
        "Generate a hierarchical AGENTS.md knowledge base with the LitHermes onboarding workflow.",
    ),
    (
        "lsp",
        "Use Hermes' native LSP diagnostics with LSP guidance.",
    ),
    (
        "lit-code",
        "Use programming references for Python, TypeScript, Go and Rust.",
    ),
    (
        "refactor",
        "Use the LitHermes refactoring workflow and safety checks.",
    ),
    (
        "lit-burnoff",
        "Clean branch changes or an explicit file list with Lit Burnoff and regression evidence.",
    ),
    (
        "review-work",
        "Use when a plan needs review before start-work, or finished work needs defect review with evidence per finding.",
    ),
    (
        "rules",
        "Read and apply repo-local Hermes guidance files using the LitHermes rules discipline.",
    ),
    (
        "start-work",
        "Execute a LitHermes plan checkbox-by-checkbox with test + manual-QA + cleanup gates.",
    ),
    (
        "lit-plan",
        "Run the LitHermes planning process: explore-first, interview, approval gate, gap-analysis + plan review.",
    ),
    (
        "litgoal",
        "Sets and keeps the finish line that lit-loop and start-work run toward.",
    ),
    (
        "litwork",
        "Use when a defined code change must be carried to done: build, test, verify the real surface, report; not for documents or decks.",
    ),
    (
        "visual-qa",
        "LitFamily extension for visual verification of a built interface (wjgoarxiv-skills); the stub gives the Hermes install line.",
    ),
    (
        "wikify",
        "Maintain a task-local evidence-linked wiki with inert inputs and explicit local review states.",
    ),
    (
        "lsp-setup",
        "Configure a language server for LitHermes LSP diagnostics across 20+ languages.",
    ),
    (
        "litresearch",
        "Use when a question needs broad cited research into prior work or how others solve it; disputed claims checked at the source.",
    ),
    (
        "lit-handoff",
        "Create or update a durable HANDOFF.md continuation packet from verified live state.",
    ),
    (
        "lit-scientific-visualization",
        "LitFamily extension for publication plots of measured data (wjgoarxiv-skills); the stub gives the Hermes install line.",
    ),
    (
        "structural-search",
        "Search or rewrite source by syntax shape via a DETECTED ast-grep CLI; never degrade silently to regex.",
    ),
    (
        "browser-drive",
        "Drive a running page through a DETECTED external browser driver; emit a named blocker rather than substituting a fetch.",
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
    'skill_view("lithermes:<name>"). Check this list as you check that one: when the '
    "request fits a line, load that skill before other tools and follow it."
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
        combined = f"{post_edit}\n\n{existing}"
        if _context_bytes(combined) <= MAX_HOST_CONTEXT_BYTES:
            return {**result, "context": combined}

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
            core._lit_reentry.note_unfilled_plan(kwargs.get("session_id"))
    except Exception:  # noqa: BLE001 - advisory only
        return None
    return None


def _plan_check_applies(kwargs: dict[str, Any]) -> bool:
    """The skill-plan check stays out of delegate children, cron turns and start-work runs."""
    platform = str(kwargs.get("platform") or "").strip().lower()
    if platform == "cron" or core.is_delegate_child_platform(platform):
        return False
    session_id = str(kwargs.get("session_id") or "")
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
        note = suggestions.suggestion(user_message)
        if note:
            core.record_event("skill_suggestion_offered", session_id=session_id, skills=suggestions.fired(user_message))
            return note
        return suggestions.catalog_line() if _CATALOG_PER_PROMPT else ""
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
    handled, run_context = _autopilot_prompt(kwargs)
    if handled:
        return {"context": run_context}
    if run_context:
        return _with_run_context(_pre_llm_call_routes(kwargs), run_context)
    result = _append_context(
        _pre_llm_call_routes(kwargs), _suggestion_block(str(kwargs.get("user_message") or ""), session_id)
    )
    owed = "\n\n".join(
        line for line in (core._skill_plan.take_notice(session_id), core._lit_reentry.take_fill_notice(session_id)) if line
    )
    if isinstance(result, dict) and result.get("action"):
        return result
    return _prepend_context(result, owed)


def _pre_llm_call_routes(kwargs: dict[str, Any]) -> dict[str, str] | None:
    """Every LitHermes route for a typed prompt: lit words, activations, routes and snapshots."""
    session_id = str(kwargs.get("session_id") or "")
    token = _prompt_token(kwargs)
    if token:
        workspace = _session_workspace(kwargs) or bounded_work.locate_workspace(
            session_id=kwargs.get("session_id"), task_id=kwargs.get("task_id"), explicit=kwargs.get("workspace")
        )
        result = bounded_work.prompt_token_result(
            token, session_id=session_id, turn_id=kwargs.get("turn_id"), workspace=workspace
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
    resume_block = core._lit_reentry.take_context(_goal_resume_session(kwargs))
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
        "/lit-handoff /lit-accept-tests /lit-scientific-visualization /lit-diagram-drawer /lit-schematic /lit-pptx /lit-docx /lit-xlsx /lit-hijack /lit-adhd /ultra-brainstorm /lit-team /lit-typographic-motion\n"
        f"skills: {len(PORTED_SKILLS)} lithermes:* skills — `hermes lithermes status` lists them\n"
        "contract schema: lithermes_llm_contract/v1 headings include #contract.activation, "
        "#contract.inputs, #contract.outputs, #contract.evidence, and #contract.hard_stops\n"
        "hooks: on_session_start, pre_llm_call, pre_tool_call, pre_command, post_tool_call, "
        "transform_tool_result, post_api_request, subagent_start, subagent_stop, transform_llm_output, pre_verify, on_session_finalize, on_session_reset, "
        "post_llm_call, post_compaction\n"
        "bounded work: schema 3 via /lit-loop init|status|resume|cancel|complete and lithermes_work_progress; "
        "whole-prompt lit cancel|approve|deny; one message per parked step: start-work pings each parked step "
        "unless LITHERMES_PARK_PING=0, and the /lit-loop ping is off unless /lit-loop ping on or LITHERMES_PARK_PING=1\n"
        "follow-up: hermes lithermes followup prints a report-only cron job for you to create\n"
        "plan check: hermes lithermes plan check <plan> reads a plan's structure and never runs its Done-when command\n"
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


def _transform_llm_output(**kwargs: Any) -> str | None:
    named = handoff.transform_llm_output(**kwargs)
    if named is None:
        named = scientific_visualization.transform_llm_output(**kwargs)
    if named is None:
        named = core.transform_llm_output(**kwargs)
    # Appended after whichever text won: the model's reply is never rewritten.
    work_route = core._lit_reentry.active_discipline(_goal_resume_session(kwargs)) in _WORK_ROUTES
    mark = litgoal_hook.not_done_mark(**kwargs, lit_route_active=work_route)
    if mark is None:
        return named
    text = named if named is not None else str(kwargs.get("response_text") or "")
    return f"{text}\n\n{mark}"


def _pre_verify(**kwargs: Any) -> dict[str, str] | None:
    held = litgoal_hook.hold_finish(**kwargs)
    if held is not None or core.is_delegate_child_platform(str(kwargs.get("platform") or "")):
        return held
    # The one keep-going Hermes offers: a turn that edited code goes on while its start-work run has open rows.
    try:
        if autopilot.run_for_session(str(kwargs.get("session_id") or "")) is not None:
            return autopilot.verify_hold(kwargs.get("session_id"))
    except Exception:  # noqa: BLE001 - the answer still goes out; the turn end shows what is open
        return None
    # Outside a run, the same hold names a planned skill that was neither loaded nor skipped, once.
    try:
        if str(kwargs.get("platform") or "").strip().lower() == "cron":
            return None
        # A lit-plan turn may not end with its plan file still the stamped template.
        unfilled = core._lit_reentry.fill_hold(kwargs.get("session_id"))
        if unfilled is not None:
            return unfilled
        return core._skill_plan.hold(kwargs.get("session_id"), kwargs.get("final_response"))
    except Exception:  # noqa: BLE001 - advisory only
        return None


def _autopilot_turn_end(kwargs: dict[str, Any]) -> str | None:
    """The start-work run's completion line, wrap-up list or still-open note for this reply."""
    try:
        return autopilot.turn_end(kwargs.get("session_id"))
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


def _pre_tool_call(**kwargs: Any) -> dict[str, str] | None:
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
    tui_card.note_usage(kwargs.get("session_id"), kwargs.get("usage"), kwargs.get("context_length"))
    return core.post_api_request(**kwargs)


def _subagent_start(**kwargs: Any) -> None:
    tui_card.lane_started(kwargs.get("parent_session_id"), kwargs.get("child_session_id"), kwargs.get("child_goal"))


def _subagent_stop(**kwargs: Any) -> None:
    tui_card.lane_stopped(kwargs.get("child_session_id"), kwargs.get("child_status"))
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
    litgoal_runs.observe_tool_call(**kwargs)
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
    return deliverable_hedge_guard.transform_tool_result(**kwargs)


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

    # `hermes lithermes goal ...` CLI surface.
    ctx.register_cli_command(
        "lithermes",
        "LitHermes workflow runtime (litgoal durable goal CLI; lithermes_llm_contract/v1)",
        _setup_lithermes_cli,
        _handle_lithermes_cli,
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
