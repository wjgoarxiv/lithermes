"""Unknown register for a litgoal goal: open questions with a probe, closed only with evidence.

Kinds: KK (known known), KU (known unknown), UK (unknown known), UU (unknown unknown). An open KU, UK or UU
needs a deterministic probe (a command or check that answers it), or `ask_user` when only the user can answer.
An open critical item keeps the quality gate closed. When the open critical items are all user questions, the
goal moves to `needs_user_decision`, so the session stops with those questions. Stored per goal session in
`unknowns.json` beside `goals.json`.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from . import store

KINDS = ("KK", "KU", "UK", "UU")
MAX_ITEMS = 64


def path(workspace: Path, session_id: Any = "") -> Path:
    return store.state_dir(workspace, session_id) / "unknowns.json"


def items(workspace: Path, session_id: Any = "") -> list[dict[str, Any]]:
    try:
        data = json.loads(path(workspace, session_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []


def open_items(workspace: Path, session_id: Any = "") -> list[dict[str, Any]]:
    return [item for item in items(workspace, session_id) if item.get("status") == "open"]


def _save(workspace: Path, session_id: Any, entries: list[dict[str, Any]]) -> None:
    target = path(workspace, session_id)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".unknowns.{os.getpid()}.tmp")
    temporary.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, target)


def add(workspace: Path, session_id: Any, *, kind: str, question: str, probe: str = "", critical: bool = False,
        ask_user: bool = False) -> dict[str, Any]:
    kind = str(kind or "").upper()
    question = " ".join(str(question or "").split())[:300]
    probe = " ".join(str(probe or "").split())[:300]
    if kind not in KINDS:
        raise ValueError(f"--kind takes one of {', '.join(KINDS)}")
    if not question:
        raise ValueError("--question is required")
    if kind != "KK" and not probe and not ask_user:
        raise ValueError(f"an open {kind} item needs a deterministic probe (--probe <command or check>), or --ask-user")
    entries = items(workspace, session_id)
    if len(entries) >= MAX_ITEMS:
        raise ValueError(f"the register holds at most {MAX_ITEMS} items")
    item = {"id": f"U{len(entries) + 1:03d}", "kind": kind, "question": question, "probe": probe,
            "critical": bool(critical), "ask_user": bool(ask_user), "status": "open", "evidence": ""}
    entries.append(item)
    _save(workspace, session_id, entries)
    return item


def resolve(workspace: Path, session_id: Any, item_id: str, evidence: str) -> dict[str, Any]:
    evidence = " ".join(str(evidence or "").split())[:500]
    if not evidence:
        raise ValueError("closing an unknown needs evidence (--evidence <what answered it>)")
    entries = items(workspace, session_id)
    for item in entries:
        if item.get("id") == item_id:
            item["status"], item["evidence"] = "closed", evidence
            _save(workspace, session_id, entries)
            return item
    raise ValueError(f"no unknown {item_id}")


def gate_reasons(workspace: Path, session_id: Any = "") -> list[str]:
    return [
        f"open critical unknown {item['id']} ({item['kind']}): {item['question']}"
        for item in open_items(workspace, session_id) if item.get("critical")
    ]


def only_user_questions(workspace: Path, session_id: Any = "") -> bool:
    critical = [item for item in open_items(workspace, session_id) if item.get("critical")]
    return bool(critical) and all(item.get("ask_user") for item in critical)
