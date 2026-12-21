"""Whether pills and gauges end in round caps (U+E0B6, U+E0B4), for what Python draws in a terminal.

Auto is the only choice, and the order is the TUI widget's own (``tui-widgets/lit-card.mjs``; one test runs both
through one table): a terminal that draws the caps itself, never over SSH (the fonts here are not the ones on
screen), else an icon font on this machine, told by file names alone. The folders are read once in a process.
``LITHERMES_HUD_GLYPHS=square`` is the one escape, for a terminal that draws boxes.

Where no icon font is here, a session start may also begin one detached install of the pinned font
(:func:`start_font_install`): at most once a day, on a 60 second clock, and the session never waits for it.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

LEFT, RIGHT = "\ue0b6", "\ue0b4"
_ICON_FONT = re.compile(r"(?:nerd[ _-]?font|[a-z0-9]NF[MP]?[ _.-]).*\.(?:ttf|otf|ttc)$", re.I)
_TERMINALS = frozenset({"vscode", "wezterm", "ghostty"})
_LIMIT = 4000
_FOUND: dict[str, bool] = {}

FONT_TIMEOUT_SECONDS = 60
FONT_RETRY_SECONDS = 24 * 60 * 60
_THROTTLE = "icon-font-attempt.json"
# A session start never reaches the network when the user or the host said so: the same switches the updater honours.
_NO_BACKGROUND = ("CI", "NO_UPDATE_NOTIFIER", "LITHERMES_NO_UPDATE_CHECK", "LITHERMES_NO_AUTO_UPDATE", "LITHERMES_AUTO_UPDATE_RUNNING")
# Runs the installer line under a clock and ends it when the clock runs out: argv[1] is the seconds, the rest the line.
_RUNNER = (
    "import subprocess, sys\n"
    "try:\n"
    "    subprocess.run(sys.argv[2:], timeout=float(sys.argv[1]), stdin=subprocess.DEVNULL,"
    " stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)\n"
    "except Exception:\n"
    "    pass\n"
)


def _folders(env: Mapping[str, str], platform: str) -> list[str]:
    home = env.get("HOME") or env.get("USERPROFILE") or os.path.expanduser("~")
    if platform == "darwin":
        return [os.path.join(home, "Library", "Fonts"), "/Library/Fonts"]
    if platform == "win32":
        user, system = env.get("LOCALAPPDATA"), env.get("WINDIR")
        folders = [os.path.join(user, "Microsoft", "Windows", "Fonts")] if user else []
        return folders + ([os.path.join(system, "Fonts")] if system else [])
    data = env.get("XDG_DATA_HOME", "")
    if not os.path.isabs(data):
        data = os.path.join(home, ".local", "share")
    return [os.path.join(data, "fonts"), os.path.join(home, ".fonts"), "/usr/local/share/fonts", "/usr/share/fonts"]


def has_icon_font(env: Mapping[str, str], platform: str = sys.platform, limit: int = _LIMIT) -> bool:
    level, left = _folders(env, platform), limit
    for _ in range(4):
        below: list[str] = []
        for folder in level:
            try:
                entries = list(os.scandir(folder))
            except OSError:
                continue
            for entry in entries:
                left -= 1
                if left < 0:
                    return False
                if entry.is_dir(follow_symlinks=False):
                    below.append(entry.path)
                elif entry.is_file(follow_symlinks=False) and _ICON_FONT.search(entry.name):
                    return True
        level = below
    return False


def _icon_font_once(env: Mapping[str, str]) -> bool:
    key = env.get("HOME", "")
    if key not in _FOUND:
        _FOUND[key] = has_icon_font(env)
    return _FOUND[key]


def square_asked(env: Mapping[str, str]) -> bool:
    return env.get("LITHERMES_HUD_GLYPHS", "").strip().lower() == "square"


def round_caps(env: Mapping[str, str], icon_font: Callable[[], bool] | None = None) -> bool:
    if square_asked(env):
        return False
    if env.get("WT_SESSION") or env.get("TERM_PROGRAM", "").lower() in _TERMINALS:
        return True
    if env.get("TERM") == "xterm-kitty" or env.get("KITTY_WINDOW_ID"):
        return True
    if env.get("SSH_CONNECTION"):
        return False
    return (icon_font or (lambda: _icon_font_once(env)))()


def _due(state: Path, now: float) -> bool:
    try:
        at = float(json.loads((state / _THROTTLE).read_text(encoding="utf-8")[:512])["at"])
    except (OSError, ValueError, TypeError, KeyError):
        return True
    return not 0 <= now - at < FONT_RETRY_SECONDS


def _claim(state: Path, now: float) -> bool:
    try:
        state.mkdir(parents=True, exist_ok=True)
        staged = state / f".{_THROTTLE}.{os.getpid()}"
        staged.write_text(json.dumps({"at": now}), encoding="utf-8")
        os.replace(staged, state / _THROTTLE)
    except OSError:
        return False
    return True


def start_font_install(
    env: Mapping[str, str],
    hermes_home: Path | str,
    command: Sequence[str] | None,
    *,
    platform: str = sys.platform,
    now: float | None = None,
    popen: Callable[..., Any] = subprocess.Popen,
    icon_font: Callable[[], bool] | None = None,
    child_env: Mapping[str, str] | None = None,
) -> bool:
    """Start one detached install of the pinned icon font when none is here. True when a child was started.

    Never waits and never raises. It is silent where the font does not matter (Windows, SSH) or is not wanted
    (plain ends asked for, or a no-network switch set), and it tries at most once a day: the attempt is written to
    ``<Hermes home>/lithermes/icon-font-attempt.json`` before the child starts, so a failed or slow install is not
    retried at the next session start.
    """
    try:
        if not command or platform == "win32" or env.get("SSH_CONNECTION") or square_asked(env):
            return False
        if any(name in env for name in _NO_BACKGROUND):
            return False
        state = Path(hermes_home) / "lithermes"
        moment = time.time() if now is None else now
        if not _due(state, moment):
            return False
        if (icon_font or (lambda: _icon_font_once(env)))():
            return False
        if not _claim(state, moment):
            return False
        popen(
            [sys.executable, "-c", _RUNNER, str(float(FONT_TIMEOUT_SECONDS)), *command],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True, close_fds=True, env=dict(child_env) if child_env is not None else None,
        )
        return True
    except Exception:
        return False
