"""``hermes lithermes invite [@id]`` and the whole prompt ``lit invite @id``: who invited you, kept on this machine.

Honour system and cosmetic only: the record is ``lithermes/invite.json`` in the Hermes profile and nothing is sent
anywhere. The first inviter is kept; another id gets ``kept``. A linked folder or record file is refused. Only a
whole prompt counts, so a quoted or relayed mention keeps its ordinary route. ``config club off`` hides the club
look without removing the record.
"""

from __future__ import annotations

import json
import os
import re
import stat
from pathlib import Path
from typing import Any

try:
    from .core_runtime import get_hermes_home, utc_now
except ImportError:  # standalone tests import the payload directory flat
    from core_runtime import get_hermes_home, utc_now  # type: ignore

DISCUSSIONS_URL = "https://github.com/wjgoarxiv/litfamily/discussions"
_ID = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
WHOLE_PROMPT = re.compile(r"^\s*lit\s+invite\s+@?(\S+)\s*$", re.IGNORECASE)
SHARE_LINE = "lit invite @<your GitHub id>"


def record_path() -> Path:
    return get_hermes_home() / "lithermes" / "invite.json"


def inviter() -> str:
    try:
        fd = os.open(record_path(), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as handle:
            data = json.loads(handle.read(4096).decode("utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return ""
    name = data.get("inviter") if isinstance(data, dict) else None
    return name if isinstance(name, str) and _ID.match(name) else ""


def _linked(path: Path) -> bool:
    try:
        return stat.S_ISLNK(os.lstat(path).st_mode)
    except FileNotFoundError:
        return False


def record(raw: str) -> tuple[str, str]:
    """(status, id): recorded, same, kept, invalid or failed."""
    name = str(raw or "").strip().lstrip("@")
    if not _ID.match(name):
        return "invalid", name
    path = record_path()
    try:
        if _linked(path.parent.parent) or _linked(path.parent) or _linked(path):
            return "failed", name
        current = inviter()
        if current:
            return ("same" if current.lower() == name.lower() else "kept"), current
        if path.exists():
            return "failed", name
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"inviter": name, "at": utc_now().isoformat()}, handle, sort_keys=True)
            handle.write("\n")
        os.replace(temporary, path)
    except OSError:
        return "failed", name
    return "recorded", name


def message(status: str, name: str) -> str:
    return {
        "recorded": f"INVITE: recorded @{name} as the one who invited you. Nothing was sent; invites are counted at "
                    f"{DISCUSSIONS_URL} if you post there. The card takes its club look from now on "
                    "(hermes lithermes config club off hides it).",
        "same": f"INVITE: same; @{name} is already recorded.",
        "kept": f"INVITE: kept; @{name} stays recorded, because the first inviter is kept.",
        "invalid": f"INVITE: invalid; {name!r} is not a GitHub id. Nothing written.",
        "failed": "INVITE: failed; the record could not be written safely (a linked folder or file?). Nothing written.",
    }[status]


def handle_cli(args: Any) -> int:
    target = getattr(args, "id", None)
    if not target:
        print(f"Share this line with a friend: {SHARE_LINE}  (terminal: hermes lithermes invite @<your GitHub id>)")
        return 0
    status, name = record(target)
    if getattr(args, "json", False):
        print(json.dumps({"status": status, "inviter": name}))
    else:
        print(message(status, name))
    return {"invalid": 2, "failed": 1}.get(status, 0)


def prompt_context(text: str) -> str | None:
    match = WHOLE_PROMPT.match(str(text or ""))
    if not match:
        return None
    status, name = record(match.group(1))
    return f"LitHermes `lit invite` result; tell the user in one short line, in their language:\n{message(status, name)}"
