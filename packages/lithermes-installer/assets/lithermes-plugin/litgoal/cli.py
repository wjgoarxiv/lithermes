"""`hermes lithermes goal ...` CLI surface for the litgoal durable runtime.

Registered via ctx.register_cli_command("goal", help, setup_fn, handler_fn).
setup_fn receives an argparse subparser; handler_fn(args) dispatches.
"""

from __future__ import annotations

import json
import re
import shlex
import subprocess
from pathlib import Path

from . import model, runtime, store, unknowns
from .tools import NATIVE_GOAL_CAPABILITY

try:
    from ..child_env import scrubbed_env
except ImportError:  # standalone litgoal tests import this package at top level
    from child_env import scrubbed_env  # type: ignore


def _ws(args) -> Path:
    val = getattr(args, "workspace", None)
    return Path(val).expanduser().resolve() if val else Path.cwd()


def _session(args) -> str:
    return str(getattr(args, "session_id", "") or "")


def _force(args) -> bool:
    return bool(getattr(args, "force", False))


def setup(parser) -> None:
    parser.add_argument("--workspace", help="workspace root (default: cwd)")
    parser.add_argument(
        "--session-id",
        dest="session_id",
        default="",
        help="scope state to .hermes/lithermes/litgoal/sessions/<id>/ so new work "
             "opens new state instead of writing into a finished aggregate",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="allow mutating a COMPLETED goal, overwriting finished evidence. "
             "Prefer --session-id <new-id> for new work.",
    )
    sub = parser.add_subparsers(dest="goal_cmd")

    p_set = sub.add_parser("set", help="create the active goal")
    p_set.add_argument("--objective", required=True)
    p_set.add_argument("--title", default="")
    p_set.add_argument("--criterion", action="append", default=[],
                       help="scenario|qa_channel|test_ref (repeatable)")

    sub.add_parser("status", help="show the active goal + quality gate")
    sub.add_parser("show", help="dump raw goals.json")

    p_crit = sub.add_parser("criterion", help="add a success criterion")
    p_crit.add_argument("--scenario", required=True)
    p_crit.add_argument("--qa-channel", default="")
    p_crit.add_argument("--test-ref", default="")

    p_ev = sub.add_parser("evidence", help="attach evidence to a criterion")
    p_ev.add_argument("criterion_id")
    p_ev.add_argument("--kind", required=True, choices=["red", "green", "scenario", "cleanup", "note"])
    p_ev.add_argument("--ref", required=True)
    p_ev.add_argument("--detail", default="")

    p_st = sub.add_parser("criterion-status", help="set a criterion status")
    p_st.add_argument("criterion_id")
    p_st.add_argument("status", choices=list(model.CRITERION_STATUSES))

    p_steer = sub.add_parser("steer", help="record a steering directive")
    p_steer.add_argument("directive")
    p_steer.add_argument("--kind", default="redirect", choices=list(model.STEERING_KINDS),
                         help="add_criterion is structural; every other kind is annotation-only")
    p_steer.add_argument("--evidence", required=True,
                         help="REQUIRED: what you observed that forced the change")
    p_steer.add_argument("--rationale", required=True,
                         help="REQUIRED: why that observation changes the plan")

    p_gs = sub.add_parser("goal-status", help="set the active goal status (not completion)")
    p_gs.add_argument("status", choices=[s for s in model.GOAL_STATUSES if s != "complete"])

    sub.add_parser("sessions", help="list session-scoped litgoal states")

    p_cp = sub.add_parser("checkpoint", help="record a checkpoint")
    p_cp.add_argument("summary")
    p_cp.add_argument("--active-criterion", default="")

    p_bl = sub.add_parser("blocker", help="add a review blocker")
    p_bl.add_argument("detail")
    p_rb = sub.add_parser("resolve-blocker", help="resolve a review blocker")
    p_rb.add_argument("blocker_id")

    sub.add_parser("complete", help="attempt to complete the goal (gated)")

    p_unk = sub.add_parser("unknown", help="the unknown register: add, resolve, list")
    unk = p_unk.add_subparsers(dest="unknown_cmd")
    p_ua = unk.add_parser("add", help="record an open question (KU/UK/UU need --probe or --ask-user)")
    p_ua.add_argument("--kind", required=True)
    p_ua.add_argument("--question", required=True)
    p_ua.add_argument("--probe", default="", help="the deterministic check that answers it")
    p_ua.add_argument("--critical", action="store_true", help="an open critical item blocks completion")
    p_ua.add_argument("--ask-user", action="store_true", help="only the user can answer it")
    p_ur = unk.add_parser("resolve", help="close an item with the evidence that answered it")
    p_ur.add_argument("item_id")
    p_ur.add_argument("--evidence", default="")
    unk.add_parser("list", help="list the register")

    p_nw = sub.add_parser(
        "native-worker", help="print (default) or, with --execute, start a separate Hermes session on a /goal"
    )
    p_nw.add_argument("--condition", required=True, help="one line: the goal condition")
    p_nw.add_argument("--mode", choices=["print", "bg"], default="print")
    p_nw.add_argument("--name", default="", help="required with --mode bg: the worker's log name")
    p_nw.add_argument("--execute", action="store_true", help="really start it; without this only the command is printed")

    p_prop = sub.add_parser(
        "propose",
        help="build and lint the goal condition of an approved plan, running nothing from the project (or, with --loop --check, a lit-loop's); print the consent line",
    )
    p_prop.add_argument("words", nargs="*", help="plans/<slug>.md inside the workspace, or with --loop the objective")
    p_prop.add_argument("--loop", action="store_true", help="ask the lit-loop goal question instead of a plan's")
    p_prop.add_argument("--check", default="", help="with --loop: the failing test command that proves the objective")


def handle(args) -> int:
    ws = _ws(args)
    sid = _session(args)
    force = _force(args)
    cmd = getattr(args, "goal_cmd", None)
    if cmd == "set":
        criteria = []
        for raw in args.criterion:
            parts = (raw.split("|") + ["", "", ""])[:3]
            criteria.append({"scenario": parts[0], "qa_channel": parts[1], "test_ref": parts[2]})
        runtime.create_goal(ws, args.objective, title=args.title, criteria=criteria, session_id=sid)
        return _print_status(ws, sid)
    if cmd == "sessions":
        sessions = store.list_sessions(ws)
        print("\n".join(sessions) if sessions else "no session-scoped litgoal state")
        return 0
    if cmd in (None, "status"):
        return _print_status(ws, sid)
    if cmd == "show":
        path = store.goals_path(ws, sid)
        print(path.read_text(encoding="utf-8") if path.exists() else "{}")
        return 0
    if cmd == "criterion":
        crit = runtime.add_criterion(
            ws, args.scenario, qa_channel=args.qa_channel, test_ref=args.test_ref,
            session_id=sid, force=force,
        )
        print(f"added {crit.id}")
        return _print_status(ws, sid)
    if cmd == "evidence":
        runtime.add_evidence(
            ws, args.criterion_id, args.kind, args.ref, args.detail, session_id=sid, force=force
        )
        return _print_status(ws, sid)
    if cmd == "criterion-status":
        attempt = runtime.set_criterion_status(
            ws, args.criterion_id, args.status, session_id=sid, force=force
        )
        print(f"{args.criterion_id} attempt {attempt}")
        return _print_status(ws, sid)
    if cmd == "steer":
        try:
            runtime.record_steering(
                ws, args.directive, kind=args.kind, evidence=args.evidence,
                rationale=args.rationale, session_id=sid, force=force,
            )
        except ValueError as exc:
            runtime.record_steering_rejection(
                ws, args.directive, str(exc), kind=args.kind, session_id=sid
            )
            print(f"steering rejected: {exc}")
            return 1
        return _print_status(ws, sid)
    if cmd == "goal-status":
        runtime.set_goal_status(ws, args.status, session_id=sid, force=force)
        return _print_status(ws, sid)
    if cmd == "checkpoint":
        runtime.record_checkpoint(
            ws, args.summary, active_criterion=args.active_criterion, session_id=sid, force=force
        )
        return _print_status(ws, sid)
    if cmd == "blocker":
        b = runtime.add_review_blocker(ws, args.detail, session_id=sid, force=force)
        print(f"blocker {b.id}")
        return _print_status(ws, sid)
    if cmd == "resolve-blocker":
        runtime.resolve_review_blocker(ws, args.blocker_id, session_id=sid, force=force)
        return _print_status(ws, sid)
    if cmd == "propose":
        try:
            from .. import goal_pipeline
        except ImportError:  # standalone test import via PYTHONPATH
            import goal_pipeline  # type: ignore
        if args.loop:
            out = goal_pipeline.propose_loop(ws, args.check, " ".join(args.words))
        else:
            out = goal_pipeline.propose(ws, args.words[0] if args.words else "")
        print(out["line"] + (f"\n\n{out['guide']}" if out.get("guide") else ""))
        return 0
    if cmd == "unknown":
        return _handle_unknown(args, ws, sid)
    if cmd == "native-worker":
        return native_worker(args, ws)
    if cmd == "complete":
        result = runtime.complete_goal(ws, session_id=sid, force=force)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("completed") else 1
    return _print_status(ws, sid)


def _handle_unknown(args, ws: Path, sid: str) -> int:
    sub = getattr(args, "unknown_cmd", None)
    try:
        if sub == "add":
            item = unknowns.add(ws, sid, kind=args.kind, question=args.question, probe=args.probe,
                                critical=args.critical, ask_user=args.ask_user)
            print(f"{item['id']} {item['kind']} open{' critical' if item['critical'] else ''}: {item['question']}")
            if unknowns.only_user_questions(ws, sid) and runtime.get_active(ws, sid) is not None:
                runtime.set_goal_status(ws, "needs_user_decision", session_id=sid)
                print("goal status: needs_user_decision (only the user can answer the open critical questions)")
            return 0
        if sub == "resolve":
            item = unknowns.resolve(ws, sid, args.item_id, args.evidence)
            print(f"{item['id']} closed: {item['evidence']}")
            return 0
    except ValueError as exc:
        print(f"refused: {exc}")
        return 2
    entries = unknowns.items(ws, sid)
    for item in entries:
        print(f"{item['id']} {item['kind']} {item['status']}{' critical' if item.get('critical') else ''}: {item['question']}")
    if not entries:
        print("no unknowns recorded")
    return 0


_SECRET_LIKE = re.compile(
    r"(?i)\b(?:api[_-]?key|token|secret|passw(?:or)?d|bearer|authorization)\b\s*[:=]|\bsk-[A-Za-z0-9]{8,}|\bgh[pousr]_[A-Za-z0-9]{8,}"
)
EX_USAGE = 64


def native_worker(args, ws: Path) -> int:
    """`goal native-worker`: a separate Hermes session on `/goal <condition>`; a dry run unless --execute."""
    condition = str(getattr(args, "condition", "") or "")
    mode = getattr(args, "mode", "print") or "print"
    name = str(getattr(args, "name", "") or "")
    problem = (
        "--condition must not be empty" if not condition.strip()
        else "--condition must be one line" if "\n" in condition or "\r" in condition
        else "--condition must not start with a slash command" if condition.strip().startswith("/")
        else "--condition carries secret-like text" if _SECRET_LIKE.search(condition)
        else "--name is required with --mode bg" if mode == "bg" and not re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", name)
        else ""
    )
    if problem:
        print(f"refused: {problem}")
        return EX_USAGE
    command = ["hermes", "-z", f"/goal {condition.strip()}"]
    shown = " ".join(shlex.quote(part) for part in command)
    if not getattr(args, "execute", False):
        print(f"DRY_RUN: would launch native /goal worker ({mode}).")
        print(f"command: {shown}")
        print("note: a one-shot Hermes run auto-answers clarifying questions, so the worker decides alone.")
        return 0
    try:
        if mode == "bg":
            log = ws / ".hermes" / "lithermes" / "workers" / f"{name}.log"
            log.parent.mkdir(parents=True, exist_ok=True)
            with open(log, "ab") as handle:
                subprocess.Popen(command, cwd=ws, env=scrubbed_env(), stdin=subprocess.DEVNULL, stdout=handle, stderr=handle,
                                 start_new_session=True)
            print(f"Native /goal worker launched ({mode}). Log: {log}")
            return 0
        result = subprocess.run(command, cwd=ws, env=scrubbed_env(), stdin=subprocess.DEVNULL, check=False)
    except OSError as exc:
        print(f"Native /goal worker failed ({mode}): {type(exc).__name__}")
        return 1
    code = int(getattr(result, "returncode", 1) or 0)
    print(f"Native /goal worker {'launched' if code == 0 else 'failed'} ({mode}). exit {code}")
    return 0 if code == 0 else 1


def _print_status(ws: Path, session_id: str = "") -> int:
    capability = NATIVE_GOAL_CAPABILITY
    print(
        "native goal capability: "
        f"mode={capability['mode']} state={capability['state']}"
    )
    print(f"native goal reason: {capability['reason']}")
    if session_id:
        print(f"session: {session_id}")
    goal = runtime.get_active(ws, session_id)
    if goal is None:
        print("no active litgoal")
        return 0
    gate = runtime.quality_gate(ws, session_id=session_id)
    print(f"goal {goal.id} [{goal.status}]: {goal.objective}")
    for c in goal.criteria:
        kinds = ",".join(sorted({e.kind for e in c.evidence})) or "-"
        print(
            f"  {c.id} [{c.status}] {c.scenario}  channel={c.qa_channel or '-'} "
            f"attempt={c.attempt} evidence={kinds}"
        )
    for b in goal.review_blockers:
        flag = "resolved" if b.resolved else "OPEN"
        print(f"  blocker {b.id} [{flag}] {b.detail}")
    print(f"quality gate: {'PASS' if gate['passed'] else 'CLOSED'}")
    for r in gate["reasons"]:
        print(f"  - {r}")
    return 0


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="hermes lithermes goal")
    setup(parser)
    args = parser.parse_args(argv)
    return handle(args)
