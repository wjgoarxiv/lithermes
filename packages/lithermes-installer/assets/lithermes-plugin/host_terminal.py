"""Run a command through Hermes' own terminal tool, never in a shell of this plugin.

``ctx.dispatch_tool("terminal", ...)`` keeps every rule Hermes has for the agent's own commands: blocked commands,
deny rules, the approval prompt and the terminal backend (a container runs it in the container). Without a Hermes that
offers it nothing runs.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_CTX: Any = None


def bind(ctx: Any) -> None:
    """Remember the plugin context once at register."""
    global _CTX
    _CTX = ctx if callable(getattr(ctx, "dispatch_tool", None)) else None


@dataclass
class Result:
    """``outcome`` is ok, failed, timed out, interrupted or refused (Hermes did not run it; ``output`` says why)."""

    outcome: str
    code: int | None = None
    output: str = ""


def run(command: str, cwd: Path, *, timeout: float | None = None, **context: Any) -> Result:
    """Run ``command`` in ``cwd`` and wait; ``context`` (task_id, session_id) goes to the tool as Hermes sent it."""
    if _CTX is None:
        return Result("refused", output="this Hermes gives plugins no terminal")
    args: dict[str, Any] = {"command": command, "workdir": str(cwd)}
    if timeout is not None:
        args["timeout"] = max(1, int(timeout))
    raw = _CTX.dispatch_tool("terminal", args, **{name: value for name, value in context.items() if value})
    try:
        record = json.loads(raw) if isinstance(raw, str) else dict(raw)
    except (TypeError, ValueError):
        record = {}
    if not isinstance(record, dict):
        record = {}
    output = str(record.get("output") or "")
    error = str(record.get("error") or "")
    code = record.get("exit_code")
    if record.get("status") in {"blocked", "pending_approval", "approval_required"}:
        return Result("refused", output=error or str(record.get("description") or "it needs an approval Hermes could not ask for here"))
    if not isinstance(code, int) or isinstance(code, bool) or code < 0:
        return Result("failed", output=error or output or "the terminal gave no exit code")
    if code == 124:
        return Result("timed out", code, output or error)
    if code == 130:
        return Result("interrupted", code, output or error)
    return Result("ok" if code == 0 else "failed", code, output or error)
