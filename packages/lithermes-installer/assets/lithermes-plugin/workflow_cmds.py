"""Read-mostly project commands of the plugin CLI.

- ``sessions``: one row per session of this project seen in the last 7 days, newest first: id, last seen, whether
  it owns a live start-work or bounded run, and its litgoal goal. Reads only.
- ``start-work-next``: the one line that continues the newest plan with open rows. Reads only.
- ``workflow-check``: Hermes' readiness for the lit workflows (native ``/goal``, ``delegate_task`` helpers, the
  ``pre_verify`` hook), pass or fail per gate. Reads only; never changes a host setting.
- ``workflow-stage <family> <stage>``: the model's optional refinement of the workflow map row. It writes one small
  record per session under ``.hermes/lithermes/workflow-stage/`` holding only family, stage, counts, unit and
  verdicts (no path, command or prompt); the map row draws from it while it is the newest workflow record.
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import os
import re
import time
from pathlib import Path
from typing import Any

try:
    from . import bounded_work
    from .core_workflow_commands import open_plans, project_root
    from .core_runtime import utc_now
    from .litgoal import store as litgoal_store
    from .workflow_map import STAGES, stage_path
except ImportError:  # standalone tests import the payload directory flat
    import bounded_work  # type: ignore
    from core_workflow_commands import open_plans, project_root  # type: ignore
    from core_runtime import utc_now  # type: ignore
    from litgoal import store as litgoal_store  # type: ignore
    from workflow_map import STAGES, stage_path  # type: ignore

LIVE_DAYS = 7
FAMILIES = ("loop", "plan", "work", "goal", "review")
_VERDICT = re.compile(r"^([A-Za-z0-9_.-]{1,32})=(pass|fail)$")
_PLAIN = re.compile(r"^[A-Za-z0-9 _.-]{0,24}$")


def _workspace() -> Path:
    here = Path.cwd().resolve()
    return project_root(here) or here


def _ago(seconds: float) -> str:
    seconds = max(0, int(seconds))
    if seconds < 3600:
        return f"{seconds // 60}m ago"
    if seconds < 86400:
        return f"{seconds // 3600}h ago"
    return f"{seconds // 86400}d ago"


def _newest_mtime(folder: Path) -> float:
    newest = 0.0
    try:
        for path in folder.rglob("*"):
            if path.is_file() and not path.is_symlink():
                newest = max(newest, path.stat().st_mtime)
    except OSError:
        pass
    return newest


def _goal_of(folder: Path) -> tuple[str, bool]:
    """(objective, ended) of a litgoal session folder."""
    try:
        data = json.loads((folder / "goals.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "", False
    goals = [goal for goal in data.get("goals") or [] if isinstance(goal, dict)] if isinstance(data, dict) else []
    active = next((goal for goal in goals if goal.get("id") == data.get("active_goal_id")), None)
    if active is None:
        return "", bool(goals)
    text = re.sub(r"[\x00-\x1f\x7f]", " ", str(active.get("objective") or ""))[:60]
    return text, active.get("status") in ("complete", "cancelled")


def session_rows(workspace: Path, now: float | None = None, include_ended: bool = False) -> list[dict[str, Any]]:
    now = time.time() if now is None else now
    rows: dict[str, dict[str, Any]] = {}
    for session in litgoal_store.list_sessions(workspace):
        folder = litgoal_store.state_dir(workspace, session)
        goal, ended = _goal_of(folder)
        rows[session] = {"session": session, "seen": _newest_mtime(folder), "run": "", "goal": goal, "ended": ended}
    for run_dir in bounded_work._run_dirs(workspace):
        try:
            state = bounded_work._peek_state(run_dir)
        except (OSError, ValueError):
            continue
        owner = str((state or {}).get("active_session_id") or "")
        if not owner or (state or {}).get("status") not in ("active", "paused"):
            continue
        row = rows.setdefault(owner, {"session": owner, "seen": 0.0, "run": "", "goal": "", "ended": False})
        row["run"] = "run"
        row["ended"] = False
        try:
            row["seen"] = max(row["seen"], (run_dir / "state.json").stat().st_mtime)
        except OSError:
            pass
    live = [
        row for row in rows.values()
        if (include_ended or not row["ended"]) and now - row["seen"] <= LIVE_DAYS * 86400
    ]
    return sorted(live, key=lambda row: row["seen"], reverse=True)


def sessions_cli(_args: Any) -> int:
    rows = session_rows(_workspace(), include_ended=True)
    if not rows:
        print("No session of this project was seen in the last 7 days.")
        return 0
    now = time.time()
    print(f"{'session':<28} {'state':<8} {'last seen':<10} {'run':<4} goal")
    for row in rows:
        state = "ended" if row["ended"] else "running" if row["run"] else "idle"
        print(f"{row['session'][:28]:<28} {state:<8} {_ago(now - row['seen']):<10} {row['run'] or '-':<4} {row['goal'] or '-'}")
    return 0


def start_work_next_cli(_args: Any) -> int:
    plans = open_plans(_workspace())
    if not plans:
        print("There is no open plan in this project (no plans/*.md with an unticked row).")
        return 0
    newest = max(plans, key=lambda path: path.stat().st_mtime)
    print(f"/start-work {newest.stem}")
    return 0


# --- workflow-check ----------------------------------------------------------------------------------------------


def _host_has_command(name: str) -> bool:
    try:
        return bool(importlib.import_module("hermes_cli.commands").resolve_command(name))
    except Exception:  # noqa: BLE001 - outside a host the gate fails
        return False


def _host_has_hook(name: str) -> bool:
    for module in ("hermes_cli.plugins", "plugins"):
        try:
            hooks = getattr(importlib.import_module(module), "VALID_HOOKS", None)
        except Exception:  # noqa: BLE001
            continue
        if hooks is not None:
            return name in hooks
    return False


def _host_has_module(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def probe_gates() -> dict[str, tuple[bool, str]]:
    return {
        "goal": (_host_has_command("goal"), "Hermes' native /goal command"),
        "delegation": (_host_has_module("tools.delegate_tool"), "delegate_task helper children"),
        "pre_verify": (_host_has_hook("pre_verify"), "the pre_verify hook that holds a turn for a check"),
    }


def workflow_check_cli(args: Any) -> int:
    gates = probe_gates()
    passed = all(ok for ok, _ in gates.values())
    missing = [name for name, (ok, _) in gates.items() if not ok]
    if getattr(args, "json", False):
        print(json.dumps({"pass": passed, "gates": {name: {"pass": ok, "what": what} for name, (ok, what) in gates.items()},
                          "missing": missing}))
    else:
        print("WORKFLOW_CHECK_PASS" if passed else "WORKFLOW_CHECK_FAIL")
        for name, (ok, what) in gates.items():
            print(f"{name}={'pass' if ok else 'fail'}  ({what})")
        if missing:
            print(f"missing={','.join(missing)}")
    return 0 if passed else 1


# --- workflow-stage ----------------------------------------------------------------------------------------------


def workflow_stage_cli(args: Any) -> int:
    family, stage = str(getattr(args, "family", "")).lower(), str(getattr(args, "stage", "")).lower()
    if family not in FAMILIES:
        print(f"Unknown family {family!r}; families: {', '.join(FAMILIES)}.")
        return 64
    if stage not in STAGES:
        print(f"Unknown stage {stage!r} for {family}; stages: {', '.join(STAGES)}.")
        return 64
    session = str(getattr(args, "session", None) or os.environ.get("HERMES_SESSION_ID") or "")
    if not session:
        print("workflow-stage needs --session ID (or HERMES_SESSION_ID).")
        return 64
    verdicts: dict[str, str] = {}
    for item in getattr(args, "verdict", None) or []:
        match = _VERDICT.match(item)
        if not match:
            print(f"--verdict takes name=pass or name=fail, not {item!r}.")
            return 64
        verdicts[match.group(1)] = match.group(2)
    unit = str(getattr(args, "unit", None) or "")
    if not _PLAIN.match(unit):
        print("--unit takes a short plain word.")
        return 64
    n, total = getattr(args, "n", None), getattr(args, "total", None)
    if (n is not None and n < 0) or (total is not None and total < 0):
        print("--n and --total take whole numbers from 0.")
        return 64
    record = {"family": family, "stage": stage, "n": n, "total": total, "unit": unit, "verdicts": verdicts,
              "at": utc_now().isoformat()}
    path = stage_path(_workspace(), session)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(json.dumps(record, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)
    print(f"WORKFLOW_STAGE: {family} {stage}" + (f" {n}/{total}" if n is not None and total else ""))
    return 0


def setup_cli(sub: Any) -> None:
    sub.add_parser("sessions", help="list this project's sessions of the last 7 days (reads only)")
    sub.add_parser("start-work-next", help="print the line that continues the newest open plan")
    check = sub.add_parser("workflow-check", help="report Hermes' readiness for the lit workflows (reads only)")
    check.add_argument("--json", action="store_true")
    stage = sub.add_parser("workflow-stage", help="move the workflow map row: <family> <stage> (plan, work, review, done)")
    stage.add_argument("family", help=", ".join(FAMILIES))
    stage.add_argument("stage", help=", ".join(STAGES))
    stage.add_argument("--n", type=int)
    stage.add_argument("--total", type=int)
    stage.add_argument("--unit")
    stage.add_argument("--verdict", action="append", help="name=pass or name=fail; repeatable")
    stage.add_argument("--session")


HANDLERS = {
    "sessions": sessions_cli,
    "start-work-next": start_work_next_cli,
    "workflow-check": workflow_check_cli,
    "workflow-stage": workflow_stage_cli,
}
