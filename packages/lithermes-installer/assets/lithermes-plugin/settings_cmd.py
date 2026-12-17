"""``hermes lithermes config``: one command that shows and changes every LitHermes setting.

``config`` alone lists each key, its current value and its choices, and writes nothing. ``config <key>`` prints
that key's row. ``config <key> <value>`` changes one key and prints ``KEY: value``; a wrong key or value prints
the allowed choices, exits 64 and writes nothing. Each value stays in the file its feature already reads:

- ``autonomy``, ``receiptGate``, ``verifyNudge``, ``mark``, ``club``, ``agentFile``, ``autoUpdate``,
  ``permissionMode``: ``lithermes/config.json``;
- ``look`` (the TUI card mode) and ``glyphs`` (round caps): ``lithermes/tui-card.json``, read live by the card;
- ``notice`` (one message per parked step): ``lithermes/park-ping.json``;
- ``autoHandoff``: ``lithermes/auto-handoff.json``.

``mark`` is the output-mark choice for files that LitFamily extension engines make (on: visible mark and
metadata, meta: metadata only, off: neither); engines read ``mark`` from ``config.json`` and
``LITHERMES_MARK`` wins over it. Keys Hermes cannot honour (``attribution``) are listed as ``host-no`` with the
reason, and ``bell`` lives in Hermes' own ``config.yaml``, which only the installer edits. The key list, choices
and defaults come from ``settings-keys.json``, which the installer's ``lithermes config`` reads too: one key set,
one set of files. ``permissionMode`` is stored only; Hermes takes it per run, so the line names the host's flag.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable

try:
    from . import agent_block, auto_handoff, park_ping, quality_gates, zero_touch
    from .core_runtime import get_hermes_home
except ImportError:  # standalone tests import the payload directory flat
    import agent_block  # type: ignore
    import auto_handoff  # type: ignore
    import park_ping  # type: ignore
    import quality_gates  # type: ignore
    import zero_touch  # type: ignore
    from core_runtime import get_hermes_home  # type: ignore

USAGE_EXIT = 64
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
# The key list, choices and defaults are shared with the installer's `lithermes config` (src/lib/settings.js).
SPEC: dict[str, dict[str, Any]] = json.loads((Path(__file__).resolve().parent / "settings-keys.json").read_text(encoding="utf-8"))
_PRODUCT = {key: (tuple(item["choices"]), item["default"]) for key, item in SPEC.items() if item.get("file") == "config.json"}
HOST_NO = {key: item["hostNo"] for key, item in SPEC.items() if "hostNo" in item}
POINTER = {"bell": "Hermes config.yaml display.bell_on_complete; change it with: lithermes config bell on"}
PERMISSION_HINTS = {
    "safe": "Hermes asks before each dangerous command (plain `hermes`)",
    "balanced": "`hermes approvals suggest` proposes allowlist entries from your own past approvals; you pick them",
    "yolo": "start Hermes with `hermes --yolo`",
}
CARD_FILE = "tui-card.json"


def _json_file(path: Path) -> dict[str, Any]:
    try:
        fd = os.open(path, os.O_RDONLY | _NOFOLLOW)
        with os.fdopen(fd, "rb") as handle:
            data = json.loads(handle.read(4096).decode("utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(data, handle, sort_keys=True)
        handle.write("\n")
    os.replace(temporary, path)


def _card_path() -> Path:
    return get_hermes_home() / "lithermes" / CARD_FILE


def value(key: str) -> str:
    """The value a product key has now: environment (mark only), config file, else its default."""
    values, default = _PRODUCT[key]
    if key == "mark":
        raw = (os.environ.get("LITHERMES_MARK") or "").strip().lower()
        if raw in values:
            return raw
    stored = _json_file(zero_touch.config_path()).get(key)
    return stored if stored in values else default


def mark() -> str:
    return value("mark")


def _look() -> str:
    mode = _json_file(_card_path()).get("mode")
    return mode if mode in ("on", "still", "off") else "on"


def _glyphs() -> str:
    glyphs = _json_file(_card_path()).get("glyphs")
    return glyphs if glyphs in ("round", "square") else "auto"


def _auto_handoff() -> str:
    setting = auto_handoff.resolve()
    return str(setting.percent) if setting.on and setting.percent else "off"


def _set_product(key: str, choice: str) -> list[str]:
    path = zero_touch.config_path()
    data = _json_file(path)
    data[key] = choice
    _write_json(path, data)
    return []


def _set_card(key: str, choice: str) -> list[str]:
    data = _json_file(_card_path())
    if key == "look":
        data["mode"] = choice
    elif choice == "auto":
        data.pop("glyphs", None)
    else:
        data["glyphs"] = choice
    data.setdefault("mode", "on")
    _write_json(_card_path(), data)
    return ["A running `hermes --tui` picks this up within a second."]


def _set_autonomy(_: str, choice: str) -> list[str]:
    zero_touch.write_autonomy_mode(choice)
    return []


def _set_gate(key: str, choice: str) -> list[str]:
    quality_gates.write_setting(key, choice)
    return []


def _set_notice(_: str, choice: str) -> list[str]:
    park_ping._write(choice == "on")
    return []


def _set_auto_handoff(_: str, choice: str) -> list[str]:
    saved, _warning = auto_handoff._read_saved()
    if choice == "off":
        auto_handoff._write_saved(False, saved["percent"], saved["save"])
    else:
        auto_handoff._write_saved(True, int(choice), saved["save"])
    return []


def _set_permission(_: str, choice: str) -> list[str]:
    _set_product("permissionMode", choice)
    return [f"Hermes takes this per run; LitHermes writes no Hermes setting: {PERMISSION_HINTS[choice]}."]


def _set_agent_file(_: str, choice: str) -> list[str]:
    soul = get_hermes_home() / "SOUL.md"
    status, _changed = agent_block.apply(soul, choice == "on", create=False)
    if status == "absent":
        raise _Refused(f"AGENT_FILE: {soul} does not exist; LitHermes does not create SOUL.md, because Hermes "
                       "reads it as the agent's identity. Nothing written.")
    if status.startswith("left"):
        raise _Refused(f"AGENT_FILE: {soul} is {status[6:]}; left as it is. Nothing written.")
    _set_product("agentFile", choice)
    return [{"written": f"block written to {soul}", "removed": f"block removed from {soul}",
             "unchanged": f"{soul} already as asked"}[status]]


class _Refused(Exception):
    pass


Key = tuple[tuple[str, ...], Callable[[], str], Callable[[str, str], list[str]], str]
KEYS: dict[str, Key] = {
    "autonomy": (zero_touch.MODES, lambda: zero_touch._configured() or "zero-touch", _set_autonomy,
                 zero_touch.ENV_NAME),
    "receiptGate": (quality_gates.RECEIPT_MODES, lambda: quality_gates.setting("receiptGate")[0], _set_gate,
                    quality_gates.ENV["receiptGate"]),
    "verifyNudge": (("on", "off"), lambda: quality_gates.setting("verifyNudge")[0], _set_gate,
                    quality_gates.ENV["verifyNudge"]),
    "mark": (_PRODUCT["mark"][0], mark, _set_product, "LITHERMES_MARK"),
    "look": (("on", "still", "off"), _look, _set_card, ""),
    "glyphs": (("auto", "round", "square"), _glyphs, _set_card, ""),
    "notice": (("on", "off"), lambda: "on" if park_ping.enabled()[0] else "off", _set_notice, park_ping.FLAG),
    "autoHandoff": (("off", "1-99"), _auto_handoff, _set_auto_handoff, auto_handoff.FLAG),
    "club": (_PRODUCT["club"][0], lambda: value("club"), _set_product, ""),
    "agentFile": (_PRODUCT["agentFile"][0], lambda: value("agentFile"), _set_agent_file, ""),
    "autoUpdate": (_PRODUCT["autoUpdate"][0], lambda: value("autoUpdate"), _set_product, ""),
    "permissionMode": (_PRODUCT["permissionMode"][0], lambda: value("permissionMode"), _set_permission, ""),
}
ALL_KEYS = tuple(SPEC)
assert set(ALL_KEYS) == set(KEYS) | set(HOST_NO) | set(POINTER), "settings-keys.json and settings_cmd.py disagree"


def _row(key: str) -> str:
    if key in HOST_NO:
        return f"{key:<14} {'-':<10} (host-no: {HOST_NO[key]})"
    if key in POINTER:
        return f"{key:<14} {'-':<10} ({POINTER[key]})"
    choices, current, _setter, _env = KEYS[key]
    return f"{key:<14} {current():<10} ({', '.join(choices)})"


def _valid(key: str, choice: str) -> bool:
    if key == "autoHandoff" and choice != "off":
        return auto_handoff.parse_percent(choice) is not None
    return choice in KEYS[key][0]


def _shout(key: str) -> str:
    return "".join(f"_{ch}" if ch.isupper() else ch for ch in key).upper()


def setup_cli(parser: Any) -> None:
    parser.add_argument("key", nargs="?", help=f"one of: {', '.join(ALL_KEYS)}")
    parser.add_argument("value", nargs="?", help="the new value; without it the key's row is printed")


def handle_cli(args: Any) -> int:
    key, choice = getattr(args, "key", None), getattr(args, "value", None)
    if key and key not in ALL_KEYS:
        print(f"Unknown key {key!r}. Keys: {', '.join(ALL_KEYS)}.")
        return USAGE_EXIT
    if not key:
        for name in ALL_KEYS:
            print(_row(name))
        print("Change one: hermes lithermes config <key> <value>. It applies from your next message "
              "(look and glyphs: within a second in a running TUI).")
        return 0
    if choice is None:
        print(_row(key))
        return 0
    if key in HOST_NO or key in POINTER:
        reason = f"host-no: {HOST_NO[key]}" if key in HOST_NO else POINTER[key]
        print(f"{key}: {reason}. Nothing written.")
        return USAGE_EXIT
    choice = choice.strip().lower()
    if not _valid(key, choice):
        print(f"{key} takes one of: {', '.join(KEYS[key][0])}. Nothing written.")
        return USAGE_EXIT
    if key == "autoHandoff" and choice != "off":
        choice = str(auto_handoff.parse_percent(choice))
    _choices, _current, setter, env = KEYS[key]
    try:
        extra = setter(key, choice)
    except _Refused as exc:
        print(str(exc))
        return 1
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"{key}: could not save ({type(exc).__name__}); the previous value stays.")
        return 1
    print(f"{_shout(key)}: {choice}")
    for line in extra:
        print(line)
    if env and (os.environ.get(env) or "").strip():
        print(f"{env} is set in your environment and wins until you unset it.")
    return 0
