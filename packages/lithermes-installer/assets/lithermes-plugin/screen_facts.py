"""Facts the status card and the evidence view draw.

Every figure comes from a value the caller already has. A missing limit, cache
field or version is left out; nothing here invents a percent or writes a file.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

QUIET_SECONDS = 10 * 60
_VERSION = re.compile(r"^version:\s*(\S+)\s*$", re.MULTILINE)
_STATES = ("running", "idle", "ended")


def _text(value: Any, limit: int) -> str:
    """Plain text. Control and format characters become spaces, then the line is clipped."""
    raw = "".join(" " if unicodedata.category(ch) in ("Cc", "Cf") else ch for ch in str(value or ""))
    plain = " ".join(raw.split())
    return plain if len(plain) <= limit else plain[: max(0, limit - 1)] + "…"


def clip_prompt(text: Any, limit: int = 48) -> str:
    """The last prompt, controls blanked, clipped."""
    return _text(text, limit)


def window_label(tokens: int) -> str:
    if tokens >= 1_000_000:
        shown = f"{tokens / 1_000_000:.1f}".rstrip("0").rstrip(".")
        return f"{shown}m"
    if tokens >= 1000 and tokens % 1000 == 0:
        return f"{tokens // 1000}k"
    if tokens >= 1000:
        shown = f"{tokens / 1000:.1f}".rstrip("0").rstrip(".")
        return f"{shown}k"
    return str(tokens)


def compact_tokens(count: int) -> str:
    count = max(0, int(count))
    if count < 1000:
        return str(count)
    scale, suffix = (1_000_000, "M") if count >= 1_000_000 else (1000, "k")
    shown = f"{count / scale:.1f}".rstrip("0").rstrip(".")
    return f"{shown}{suffix}"


def _percent(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value < 0 or value > 100:
        return None
    return int(round(value))


def _count(value: Any) -> int:
    """A usage count. A negative, missing or non-numeric value counts as 0."""
    if isinstance(value, bool) or isinstance(value, str) or value is None:
        return 0
    if isinstance(value, int):
        return value if value > 0 else 0
    if isinstance(value, float) and value.is_integer() and value > 0:
        return int(value)
    return 0


def status_bits(host: dict[str, Any] | None) -> dict[str, Any]:
    """Card fields the host actually sent. Limits and a run-out appear only then."""
    host = host or {}
    out: dict[str, Any] = {}
    model = host.get("model")
    if isinstance(model, str) and model.strip():
        name = _text(model, 40)
        effort = host.get("effort")
        if isinstance(effort, str) and effort.strip():
            name = _text(f"{name} {effort}", 52)
        out["model"] = name
    used, window = host.get("prompt_tokens"), host.get("context_length")
    if (
        isinstance(used, int) and not isinstance(used, bool) and used >= 0
        and isinstance(window, int) and not isinstance(window, bool) and window > 0
    ):
        out["context"] = round(min(100.0, used * 100 / window), 1)
        out["window"] = window_label(window)
    for key in ("five_hour", "weekly"):
        if key in host:
            percent = _percent(host.get(key))
            if percent is not None:
                out[key] = percent
    run_out = _run_out(host.get("five_hour"), host.get("five_hour_elapsed_s"), host.get("five_hour_window_s"))
    if run_out and "five_hour" in out:
        out["run_out"] = run_out
    branch = host.get("branch")
    if isinstance(branch, str) and branch.strip():
        out["branch"] = _text(branch, 60)
    if "last_prompt" in host:
        out["prompt"] = clip_prompt(host.get("last_prompt"))
    return out


def _run_out(percent: Any, elapsed_s: Any, window_s: Any) -> str | None:
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in (percent, elapsed_s, window_s)):
        return None
    if elapsed_s <= 0 or window_s <= elapsed_s or percent <= 0 or percent >= 100:
        return None
    to_full = (100 - percent) / (percent / elapsed_s)
    if to_full >= window_s - elapsed_s:
        return None
    hours = to_full / 3600
    if hours >= 48:
        return f"runs out in ~{max(1, round(hours / 24))}d"
    return f"runs out in ~{max(1, round(hours))}h"


def turn_line(usages: list[Any] | None) -> str | None:
    """``turn +1.7k · cache 91%``. Cache stays off when no request reported cache fields."""
    added = read = total = 0
    saw_cache = False
    seen = False
    for item in usages or []:
        if not isinstance(item, dict):
            continue
        seen = True
        cached = any(key in item for key in ("read", "created", "cache_read_tokens", "cache_write_tokens"))
        if "input" in item or "input_tokens" in item:
            uncached = _count(item.get("input", item.get("input_tokens")))
        else:
            uncached = _count(item.get("prompt_tokens"))
        if cached:
            saw_cache = True
            write = _count(item.get("created", item.get("cache_write_tokens")))
            got = _count(item.get("read", item.get("cache_read_tokens")))
            added += uncached + write
            read += got
            total += uncached + write + got
        else:
            added += uncached
            total += uncached
    if not seen or (added == 0 and read == 0):
        return None
    line = f"turn +{compact_tokens(added)}"
    if saw_cache and total > 0:
        line += f" · cache {round(100 * read / total)}%"
    return line


def wait_state(*, parked: int = 0, runnable: int = 0, open_tasks: int = 0, blocked: int = 0, reply: str = "") -> dict[str, Any]:
    """The card's wait. Parked steps alone leave the run going."""
    text = str(reply or "").lstrip()
    asked = text.startswith("WAITING-ON-USER:")
    if parked and open_tasks and blocked < open_tasks:
        return {"text": f"{parked} parked", "your_turn": False, "amber": False}
    if parked and open_tasks and blocked >= open_tasks and runnable:
        return {"text": "paused · approval needed", "your_turn": False, "amber": False}
    if parked and open_tasks and blocked >= open_tasks and not runnable:
        return {"text": "paused · waiting on you", "your_turn": True, "amber": True}
    if asked:
        return {"text": "YOUR TURN", "your_turn": True, "amber": True}
    return {"text": "", "your_turn": False, "amber": False}


def asked(reply: Any) -> str:
    """The question a reply leaves with the user, as one plain line of at most 80 letters; "" when it asks nothing.

    It is what stands after ``WAITING-ON-USER:``, or the last sentence of the reply when that is a question.
    """
    text = str(reply or "").strip()
    waits = text.startswith("WAITING-ON-USER:")
    lines = [re.sub(r"[*`]+", "", line).strip(" #>_") for line in text.removeprefix("WAITING-ON-USER:").strip().splitlines()]
    if waits:
        return _text(lines[0] if lines else "", 80) or "waits for your answer"
    last = re.split(r"(?<=[.!?。？！])\s+", lines[-1])[-1] if lines else ""
    return _text(last, 80) if last.rstrip(")\"'”’").endswith(("?", "？")) else ""


def from_run(state: dict[str, Any] | None, reply: str = "") -> dict[str, Any]:
    steps = [step for step in (state or {}).get("steps") or [] if isinstance(step, dict) and not step.get("held")]
    open_tasks = blocked = 0
    for row in (state or {}).get("rows") or []:
        if isinstance(row, dict):
            ticked, is_blocked = row.get("ticked"), row.get("blocked")
        elif isinstance(row, (list, tuple)) and len(row) >= 3:
            ticked, is_blocked = row[1], row[2]
        else:
            continue
        if ticked:
            continue
        open_tasks += 1
        if is_blocked:
            blocked += 1
    runnable = sum(1 for step in steps if step.get("runnable", step.get("tier") in ("B", "X")) is not False)
    return wait_state(parked=len(steps), runnable=runnable, open_tasks=open_tasks, blocked=blocked, reply=reply)


def quiet_for(silent_s: float | None) -> str | None:
    try:
        silent = float(silent_s or 0)
    except (TypeError, ValueError):
        return None
    if silent < QUIET_SECONDS:
        return None
    return f"quiet for {int(silent // 60)}m"


def evidence_text(data: dict[str, Any] | None) -> str:
    """Three read-only sections. This function writes nothing."""
    data = data or {}
    lines = ["criteria and evidence"]
    criteria = [item for item in data.get("criteria") or [] if isinstance(item, dict)]
    lines.append("empty" if not criteria else "")
    lines = [line for line in lines if line != ""]
    if not criteria:
        if lines[-1] != "empty":
            lines.append("empty")
    else:
        lines = ["criteria and evidence"]
        for item in criteria:
            evidence = _text(item.get("evidence"), 80)
            lines.append(f"- {_text(item.get('status'), 40)} {_text(item.get('text'), 120)}" + (f" · {evidence}" if evidence else ""))
    lines.append("lanes")
    lanes = [item for item in data.get("lanes") or [] if isinstance(item, dict)]
    if not lanes:
        lines.append("empty")
    for lane in lanes:
        quiet = quiet_for(lane.get("silent_s"))
        lines.append(f"- {_text(lane.get('name'), 40)} {_text(lane.get('state'), 24)}" + (f" {quiet}" if quiet else ""))
    lines.append("gates")
    gates = [item for item in data.get("gates") or [] if isinstance(item, dict)]
    if not gates:
        lines.append("empty")
    for gate in gates:
        lines.append(f"- {_text(gate.get('name'), 40)} {_text(gate.get('outcome'), 80)}")
    return "\n".join(lines)


def _read_json(path: Path, limit: int) -> Any:
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
            return None
        data = json.loads(path.read_text(encoding="utf-8")[:limit])
    except (OSError, ValueError):
        return None
    return data


def _goal_files(root: Path) -> list[Path]:
    base = Path(root) / ".hermes" / "lithermes" / "litgoal"
    found: list[Path] = []
    legacy = base / "goals.json"
    if legacy.is_file() and not legacy.is_symlink():
        found.append(legacy)
    sessions = base / "sessions"
    try:
        children = list(sessions.iterdir()) if sessions.is_dir() else []
    except OSError:
        children = []
    for child in children:
        path = child / "goals.json"
        if path.is_file() and not path.is_symlink():
            found.append(path)
    return sorted(found, key=lambda item: item.stat().st_mtime, reverse=True)


def load_view(root: Path) -> dict[str, Any]:
    """Criteria, lanes and gates from the goal store. Reads only; writes nothing."""
    files = _goal_files(root)
    criteria: list[dict[str, Any]] = []
    gates: list[dict[str, Any]] = []
    if files:
        data = _read_json(files[0], 100_000)
        goals = data.get("goals") if isinstance(data, dict) else None
        active = data.get("active_goal_id") if isinstance(data, dict) else None
        chosen = None
        for goal in goals or []:
            if isinstance(goal, dict) and goal.get("id") == active:
                chosen = goal
                break
        if chosen is None:
            for goal in reversed(goals or []):
                if isinstance(goal, dict):
                    chosen = goal
                    break
        for item in (chosen or {}).get("criteria") or []:
            if not isinstance(item, dict):
                continue
            evidence = ""
            found = item.get("evidence") or []
            if isinstance(found, list) and found:
                last = found[-1]
                evidence = last.get("ref") if isinstance(last, dict) else str(last)
            elif isinstance(found, str):
                evidence = found
            criteria.append({
                "text": item.get("scenario") or item.get("text") or "",
                "status": item.get("status") or "",
                "evidence": evidence,
            })
        gate = _read_json(files[0].parent / "gate.json", 100_000)
        if isinstance(gate, dict) and gate:
            gates.append({"name": "gate", "outcome": "open" if gate.get("open") else "closed"})
            for reason in (gate.get("reasons") or [])[:8]:
                if str(reason).strip():
                    gates.append({"name": "reason", "outcome": str(reason)})
    lanes: list[dict[str, Any]] = []
    stage_dir = Path(root) / ".hermes" / "lithermes" / "workflow-stage"
    try:
        stage_files = sorted(stage_dir.glob("*.json")) if stage_dir.is_dir() else []
    except OSError:
        stage_files = []
    for path in stage_files:
        record = _read_json(path, 4000)
        if isinstance(record, dict) and record.get("family"):
            lanes.append({"name": record.get("family"), "state": record.get("stage") or "", "silent_s": 0})
    if not criteria and not lanes and not gates:
        return {}
    return {"criteria": criteria, "lanes": lanes, "gates": gates}


def _fold(batch: list[str]) -> str:
    return batch[0] if len(batch) == 1 else f"{batch[0]} +{len(batch) - 1} more"


class ToastBook:
    """At most one toast per second. The first status of a session is silent."""

    def __init__(self) -> None:
        self._prev: dict[str, dict[str, Any]] = {}
        self._gap: dict[str, list[Any]] = {}
        self._opened: dict[str, int] = {}

    def push(self, session: str, status: dict[str, Any] | None, now: float) -> str | None:
        status = dict(status or {})
        prev = self._prev.get(session)
        if prev is None:
            self._prev[session] = status
            return None
        if not status.get("discipline"):
            status["discipline"] = prev.get("discipline")
        changes: list[str] = []
        if status.get("discipline") not in (None, "") and status.get("discipline") != prev.get("discipline"):
            changes.append(str(status["discipline"]))
        if status.get("stage") not in (None, "") and status.get("stage") != prev.get("stage"):
            changes.append(f"{prev.get('stage') or ''} → {status['stage']}".strip())
        if status.get("goal") not in (None, "") and status.get("goal") != prev.get("goal"):
            changes.append(f"goal {status['goal']}")
        if status.get("lanes") not in (None, "") and status.get("lanes") != prev.get("lanes"):
            changes.append(f"lane {status['lanes']}")
        self._prev[session] = {**prev, **{key: value for key, value in status.items() if value not in (None, "")}}
        if not changes:
            return None
        gap = self._gap.get(session)
        if gap is None or now - gap[0] > 1:
            self._gap[session] = [now, changes]
            self._opened[session] = self._opened.get(session, 0) + 1
        else:
            gap[1].extend(changes)
        return _fold(self._gap[session][1])

    def gaps(self, session: str) -> int:
        return self._opened.get(session, 0)


def spinner_line(family: Any, done: Any, total: Any) -> str | None:
    if not isinstance(family, str) or not family.strip():
        return None
    if isinstance(done, bool) or isinstance(total, bool):
        return None
    if not isinstance(done, int) or not isinstance(total, int) or total <= 0 or done < 0:
        return None
    return f"{family.strip()[:24]} {done}/{total}"


def _triple(text: Any) -> tuple[int, int, int] | None:
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", str(text or "").strip()[:40])
    if not match:
        return None
    return tuple(int(part) for part in match.groups())  # type: ignore[return-value]


def restart_chip(loaded: Any, installed: Any) -> str | None:
    have, newer = _triple(loaded), _triple(installed)
    if not have or not newer or newer <= have:
        return None
    return f"restart to {str(installed).strip()[:40]}"


def read_version(path: Path) -> str:
    try:
        match = _VERSION.search(Path(path).read_text(encoding="utf-8")[:4000])
    except OSError:
        return ""
    return match.group(1)[:40] if match else ""


def handoff_mark(enabled: bool, percent: Any, warning: str) -> str | None:
    if warning:
        return "handoff ⚠"
    if enabled and isinstance(percent, int) and not isinstance(percent, bool) and 1 <= percent <= 99:
        return f"handoff@{percent}%"
    if enabled and percent is None:
        return "handoff ⚠"
    return None


def other_sessions(rows: list[Any] | None, current: Any) -> list[dict[str, str]]:
    """Sessions other than the one drawing the card. Ended sessions stay, marked ended."""
    current_id = str(current or "")
    items = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        if row.get("kind") == "pane":
            items.append(row)
            continue
        name = str(row.get("session") or row.get("name") or "")
        if not name or name == current_id:
            continue
        if row.get("ended"):
            state = "ended"
        elif row.get("run"):
            state = "running"
        elif row.get("state") in _STATES:
            state = row["state"]
        else:
            state = "idle"
        items.append({"name": name, "state": state, "kind": "session"})
    return project_rows(items)


def project_rows(items: list[Any] | None) -> list[dict[str, str]]:
    rows = []
    for item in items or []:
        if not isinstance(item, dict) or item.get("state") not in _STATES:
            continue
        name = _text(item.get("name"), 40)
        if not name:
            continue
        rows.append({"name": name, "state": str(item["state"]), "kind": "pane" if item.get("kind") == "pane" else "session"})
    return rows


def app_look(look: str, surface: str) -> dict[str, bool]:
    """Desktop motion. A terminal, and ``look off``, draw none of it."""
    if surface in ("terminal", "tui", "cli", "local", ""):
        return {"theme": False, "motion": False}
    if look == "off":
        return {"theme": False, "motion": False}
    if look == "still":
        return {"theme": True, "motion": False}
    return {"theme": True, "motion": True}


def card_bits(host: dict[str, Any] | None, usages: list[Any] | None = None) -> dict[str, Any]:
    """The optional record fields the TUI card understands. Empty values stay out."""
    bits = status_bits(host)
    line = turn_line(usages if usages is not None else (host or {}).get("usages"))
    if line:
        bits["turn"] = line
    limits = []
    if "five_hour" in bits:
        limits.append(f"5h {bits['five_hour']}%")
    if "weekly" in bits:
        limits.append(f"1w {bits['weekly']}%")
    if limits:
        bits["limits"] = " · ".join(limits)
    return {key: value for key, value in bits.items() if value not in (None, "", [])}
