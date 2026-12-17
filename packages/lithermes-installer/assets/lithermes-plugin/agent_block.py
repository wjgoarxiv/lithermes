"""The LitHermes block in a memory file: the project's AGENTS.md, or the profile's SOUL.md.

The block (``agent-block.md``, shared with the installer) sits between two marker lines. Writing it replaces only what lies between the markers (or adds it at
the end); removing it takes out only the block and the blank line put before it. Text outside the markers is never
changed. A linked, non-regular or non-UTF-8 file is left as it is. ``hermes lithermes agent-file project`` writes
the project block, and lit-init runs it; ``hermes lithermes config agentFile on|off`` adds or removes the block in
an existing SOUL.md and never creates that file, because Hermes reads SOUL.md as the agent's identity.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path

BEGIN = "<!-- lithermes:begin -->"
END = "<!-- lithermes:end -->"
# The block text is shared with the installer (src/lib/agentFile.js), so both write the same bytes.
BLOCK = (Path(__file__).resolve().parent / "agent-block.md").read_text(encoding="utf-8").rstrip("\n")
MAX_BYTES = 1_000_000


def _read(path: Path) -> tuple[str | None, str]:
    """The file's text ('' when absent), or None and why it is left alone."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return "", ""
    except OSError as exc:
        return None, f"unreadable ({type(exc).__name__})"
    if stat.S_ISLNK(info.st_mode):
        return None, "a link"
    if not stat.S_ISREG(info.st_mode):
        return None, "not a regular file"
    if info.st_size > MAX_BYTES:
        return None, "too large"
    try:
        return path.read_bytes().decode("utf-8"), ""
    except UnicodeDecodeError:
        return None, "not UTF-8"
    except OSError as exc:
        return None, f"unreadable ({type(exc).__name__})"


def _write(path: Path, text: str) -> None:
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.replace(temporary, path)
    except OSError:
        try:
            temporary.unlink()
        except OSError:
            pass
        raise


def _span(text: str) -> tuple[int, int] | None:
    start = text.find(BEGIN)
    end = text.find(END, start + 1) if start != -1 else -1
    if start == -1 or end == -1:
        return None
    end += len(END)
    if text[end:end + 1] == "\n":
        end += 1
    return start, end


def with_block(text: str) -> str:
    span = _span(text)
    if span:
        start, end = span
        return text[:start] + BLOCK + "\n" + text[end:]
    if text and not text.endswith("\n"):
        text += "\n"
    return text + ("\n" if text else "") + BLOCK + "\n"


def without_block(text: str) -> str:
    span = _span(text)
    if not span:
        return text
    start, end = span
    head = text[:start]
    if head.endswith("\n\n"):
        head = head[:-1]
    return head + text[end:]


def apply(path: Path, on: bool, *, create: bool) -> tuple[str, bool]:
    """('written' | 'removed' | 'unchanged' | 'absent' | 'left: <why>', changed)."""
    text, why = _read(path)
    if text is None:
        return f"left: {why}", False
    if not text and not path.exists():
        if not on:
            return "unchanged", False
        if not create:
            return "absent", False
    wanted = with_block(text) if on else without_block(text)
    if wanted == text:
        return "unchanged", False
    _write(path, wanted)
    return ("written" if on else "removed"), True


def project_cli(args) -> int:
    folder = Path(getattr(args, "dir", None) or ".").resolve()
    target = folder / "AGENTS.md"
    status, _ = apply(target, True, create=True)
    if status.startswith("left"):
        print(f"AGENT_FILE: {target} is {status[6:]}; left as it is.")
        return 1
    if status == "unchanged":
        print(f"AGENT_FILE: project block in {target} unchanged.")
    else:
        print(f"AGENT_FILE: project block written to {target}; text outside the markers is untouched.")
    return 0
