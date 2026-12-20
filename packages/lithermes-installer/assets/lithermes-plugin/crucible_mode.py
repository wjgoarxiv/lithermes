"""Which of its three jobs lit-crucible does this turn, read from files that exist and never guessed.

``packet``     no plan to look at, or the prompt brings a brief of its own: the pre-planning packet
``premortem``  a plan with no ticked row: how it would probably fail, before it starts
``mid-run``    this session's start-work run, or a plan with ticked rows: continue, fix or stop
``ask``        the prompt points at a plan, several are open and nothing says which
``not_found``  the prompt points at a named plan that cannot be read

The order is a plan path in the prompt, this session's own run, the plan this session was asked to approve,
then the only open plan. Every read is of a regular file inside the workspace; a failure means ``packet``.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

try:
    from . import autopilot
    from . import goal_pipeline
    from .core_plans import IMPLEMENTATION_ROW, _TODOS_HEADING, _outside_fence_lines
    from .core_workflow_commands import open_plans, project_root
except (ImportError, ModuleNotFoundError):
    import autopilot
    import goal_pipeline
    from core_plans import IMPLEMENTATION_ROW, _TODOS_HEADING, _outside_fence_lines
    from core_workflow_commands import open_plans, project_root

MAX_PLAN_BYTES = 262144
MAX_POINTING = 80
SHOWN_PLANS = 3
# A plan path as people write it: inside backticks, brackets, bold or parentheses, after `@` or a label such as `plan:`, with
# `./`, `../` or an absolute prefix, and with a Korean particle glued to `.md`. The match stops before anything that goes on
# like a longer file name. It starts only at the left edge of a run of path characters, and only the first MAX_SCAN characters
# of a prompt are searched, so a pasted blob without spaces costs one pass, not one per position.
MAX_SCAN = 8000
_PLAN_PATH = re.compile(r"(?<![A-Za-z0-9_./~-])([A-Za-z0-9_./~-]*plans/[A-Za-z0-9_-][A-Za-z0-9._-]*?\.md)(?![A-Za-z0-9_-]|\.[A-Za-z0-9])")
_SAFE_NAME = re.compile(r"[\w./-]+")
# Words that only point at the plan or the run, ask about it, or ask for a check of it, as opposed to a brief of its own. The
# check words (premortem, mid-run) are taken out first, and what is left must be nothing but these.
_CHECK_WORDS = re.compile(r"\bpre-?mortem\b|프리\s?모템|사전\s?부검|\bmid-?run\b|중간\s?점검", re.IGNORECASE)
_POINTER_WORDS = (
    "on", "for", "of", "please", "the", "this", "that", "my", "our", "current", "approved", "active", "running", "check",
    "plan", "run", "work", "now", "again", "so far", "before (?:we|i) start",
    "a", "an", "any", "are", "is", "was", "how", "what", "does", "do", "going", "go", "good", "ok", "okay", "fine", "ready",
    "sound", "safe", "still", "right", "review", "look", "looks", "judge", "inspect", "verify", "risks?", "problems?", "issues?",
    "holes?", "weakness(?:es)?", "with", "in", "to", "about", "and", "or", "me", "can", "could", "you", "it", "its", "continue",
    "track", "status", "progress", "there", "wrong", "will", "might", "fail(?:s|ing)?", "start(?:ing)?",
    "이", "이번", "지금", "현재", "내", "우리", "계획", "플랜", "작업", "진행", "좀", "해줘", "해주세요", "점검", "봐줘", "확인", "확인해줘",
    "검토", "리뷰", "상황", "상태", "괜찮아", "괜찮은지", "괜찮을까", "괜찮나", "어때", "어떤지", "어떻게", "잘", "되고", "있어", "있는지",
    "있나", "없어", "없는지", "위험", "리스크", "문제점", "문제", "허점", "봐", "알려줘", "찾아줘", "맞아", "맞는지", "계속", "시작",
    "이대로", "해도", "돼", "될까", "한번", "다시", "실행",
)
_ONLY_POINTS = re.compile(rf"^(?:(?:{'|'.join(_POINTER_WORDS)})(?![A-Za-z])(?:서|을|를|은|는|이|가|에|도|중)?요?\s*)+$", re.IGNORECASE)


def points_at_plan(objective: str) -> bool:
    """True when the words after the route name no brief of their own: bare, or only about the plan or the run."""
    rest = re.sub(r"[\s.!?…,:]+", " ", str(objective or "")).strip()
    if len(rest) > MAX_POINTING:
        return False
    rest = _CHECK_WORDS.sub(" ", rest).strip()
    return not rest or bool(_ONLY_POINTS.match(rest))


def _tally(text: str) -> tuple[int, int]:
    """(ticked, open) implementation rows of the Todos section, the rows start-work counts."""
    ticked = unticked = 0
    section = ""
    for _, raw in _outside_fence_lines(text):
        if raw.startswith("## "):
            section = raw.strip()
        elif section == _TODOS_HEADING and IMPLEMENTATION_ROW.match(raw):
            ticked, unticked = (ticked + 1, unticked) if raw[3] in "xX" else (ticked, unticked + 1)
    return ticked, unticked


def _read_plan(workspace: Path, name: str, root: Path | None = None) -> dict[str, Any] | None:
    """The named plan as ``{plan, mtime, ticked, open}``, or None when it is not a plain file inside the project.

    ``name`` is relative to the workspace or absolute; ``plan`` is shown relative to the workspace (``../plans/a.md`` from a subfolder).
    """
    try:
        base = Path(workspace).resolve()
        limit = (root or base).resolve()
        path = base / name
        if path.is_symlink():
            return None
        resolved = path.resolve()
        resolved.relative_to(limit)
        shown = Path(os.path.relpath(resolved, base)).as_posix()
        if not resolved.is_file() or resolved.stat().st_size > MAX_PLAN_BYTES or not _SAFE_NAME.fullmatch(shown):
            return None
        ticked, unticked = _tally(resolved.read_text(encoding="utf-8"))
        return {"plan": shown, "mtime": resolved.stat().st_mtime, "ticked": ticked, "open": unticked}
    except (OSError, ValueError, UnicodeDecodeError):
        return None


def _judged(found: dict[str, Any], running: bool = False) -> dict[str, Any]:
    return {**found, "mode": "mid-run" if running or found["ticked"] > 0 else "premortem", "running": running}


def _run_plan(session_id: str) -> str:
    try:
        run_dir = autopilot.run_for_session(session_id) if session_id else None
        state = autopilot.load(run_dir) if run_dir is not None else None
    except Exception:  # noqa: BLE001 - an unreadable run falls through to what else is open
        return ""
    if not state or state.get("status") != "active" or not state.get("plan"):
        return ""
    return str(state["plan"])


def _waiting_plan(workspace: Path, session_id: str) -> str:
    """The absolute path of the plan this session was asked to approve, or ""."""
    try:
        folder = goal_pipeline.question_folder(workspace)
        consent = goal_pipeline._read_json(goal_pipeline.goal_dir(folder) / "consent.json")
        if not goal_pipeline.consent_is_intact(consent) or not session_id or consent.get("session") != session_id:
            return ""
        return str(Path(folder) / str(consent.get("plan") or ""))
    except (OSError, ValueError, TypeError):
        return ""


def judge(objective: str, workspace: Path | None, session_id: str = "", prompt: str = "") -> dict[str, Any]:
    """The mode for one `lit-crucible` turn: ``{"mode": "packet"}``, a judged plan, the question to ask, or ``not_found``.

    ``prompt`` is the whole message as typed: the route cuts code spans out of the objective, and a path in backticks counts.
    """
    packet: dict[str, Any] = {"mode": "packet"}
    if workspace is None:
        return packet
    workspace = Path(workspace)
    try:
        root = project_root(workspace.resolve()) or workspace
        named = _PLAN_PATH.search(str(prompt or objective or "")[:MAX_SCAN])
        run_plan = _run_plan(session_id)
        if named:
            found = _read_plan(workspace, named.group(1), root)
            if found and found["ticked"] + found["open"] > 0:
                running = bool(run_plan) and Path(run_plan).resolve() == (workspace / found["plan"]).resolve()
                return _judged(found, running)
            # A brief of its own may name the file its plan should go to; that is still the packet.
            rest = re.sub(re.escape(named.group(1)) + r"[`*\])\"'>]*(?:서|을|를|은|는|이|가|에|도)?(?![가-힣])", " ", str(objective or ""))
            leftover = re.sub(r"^\s*(?:서|을|를|은|는|이|가|에|도)(?![가-힣])", " ", re.sub(r"[`*\[\]()\"'<>@]+", " ", rest))
            if not points_at_plan(leftover):
                return packet
            # A named plan that cannot be read is said so; it never stands in for another plan or for a new one.
            shown = named.group(1) if _SAFE_NAME.fullmatch(named.group(1)) else "that path"
            return {"mode": "not_found", "name": shown}
        if not points_at_plan(objective):
            return packet
        found = _read_plan(workspace, run_plan, root) if run_plan else None
        if found:
            return _judged(found, True)
        waiting = _waiting_plan(workspace, session_id)
        found = _read_plan(workspace, waiting, root) if waiting else None
        if found and found["open"] > 0:
            return _judged(found)
        # The list start-work offers, so a plain checklist counts as a plan too.
        opened = [item for item in (_read_plan(workspace, str(path), root) for path in open_plans(root)) if item]
        opened.sort(key=lambda item: item["mtime"], reverse=True)
        if not opened:
            return packet
        if len(opened) == 1:
            return _judged(opened[0])
        return {
            "mode": "ask",
            "plans": [item["plan"] for item in opened[:SHOWN_PLANS]],
            "more": max(0, len(opened) - SHOWN_PLANS),
        }
    except (OSError, ValueError, TypeError):
        return packet


def mode_line(judged: dict[str, Any]) -> str:
    """The `Crucible mode:` line the route puts in front of the model; "" for the packet."""
    if judged["mode"] == "ask":
        more = f", and {judged['more']} more" if judged["more"] else ""
        return (
            f"Crucible mode: undecided. Several plans are open ({', '.join(judged['plans'])}{more}); "
            "ask which one in one question and stop."
        )
    if judged["mode"] == "packet":
        return ""
    if judged["mode"] == "not_found":
        return f"Crucible mode: not found. {judged['name']} is no readable plan in this project; say so in one line and stop. Do not pick another plan and write no new one."
    name = "mid-run check" if judged["mode"] == "mid-run" else "plan premortem"
    where = ", run active in this session" if judged["running"] else ""
    return f"Crucible mode: {name} ({judged['plan']}, {judged['ticked']} ticked and {judged['open']} open task row(s){where})."
