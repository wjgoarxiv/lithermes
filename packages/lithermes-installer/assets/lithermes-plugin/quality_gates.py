"""Turn-end quality gates: receipt gate, verify reminder, interface-probe gate, added comment lines.

All four read the same per-session record, kept in memory and filled by ``post_tool_call``:

- **Receipt gate** (``receiptGate``: off | shadow | enforce, default shadow). A session that ran lit-loop,
  litwork or a start-work run and changed code needs a passing check after its last code change. Shadow adds one
  warning line naming the check and logs to a per-session JSONL; enforce keeps the turn going (Hermes
  ``pre_verify``) at most twice per prompt, then lets it end with the warning. Hermes cannot end a session from a
  hook, so the "session stops" step of enforce is the warning line here.
- **Verify reminder** (``verifyNudge``: on | off, default off). In any session, a turn that edited code with no
  check since is held once per edit; a failing check also counts as "a check ran".
- **Interface-probe gate**. A lit-loop, litwork or litgoal turn that edits a file a browser renders (html, css,
  jsx, tsx, vue, svelte and the like; a folder name alone never counts) is held until the frontend-ui-ux probe
  (``probe.mjs``) ran cleanly after the last such edit, or the reply carries one ``Interface limitation: <why>``
  line. At most two holds per prompt; start-work turns are left out, their rows name the probe.
- **Added comment lines**. After an edit, the whole-line comments it added are handed to the comment-checker
  skill. This is an extractor: it never says whether a comment is good.

Any unreadable state lets the turn end.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

try:
    from .zero_touch import config_path
except ImportError:  # standalone tests import the payload directory flat
    from zero_touch import config_path  # type: ignore

RECEIPT_MODES = ("off", "shadow", "enforce")
SETTINGS = {"receiptGate": (RECEIPT_MODES, "shadow"), "verifyNudge": (("on", "off"), "off")}
ENV = {"receiptGate": "LITHERMES_RECEIPT_GATE", "verifyNudge": "LITHERMES_VERIFY_NUDGE"}
MAX_HOLDS = 2
LIMITATION = re.compile(r"(?m)^\s*Interface limitation:\s*\S")
_CONFIG_BYTES = 4096
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_MAX_SESSIONS = 128

_CODE = frozenset({
    ".bash", ".c", ".cc", ".cjs", ".cpp", ".cs", ".cts", ".dart", ".ex", ".exs", ".go", ".h", ".hpp", ".java",
    ".js", ".jsx", ".kt", ".lua", ".m", ".mjs", ".mts", ".php", ".pl", ".py", ".pyi", ".r", ".rb", ".rs",
    ".scala", ".sh", ".sql", ".svelte", ".swift", ".ts", ".tsx", ".vue", ".zsh",
})
_INTERFACE = frozenset({".astro", ".css", ".htm", ".html", ".jsx", ".less", ".sass", ".scss", ".svelte", ".tsx", ".vue"})


# --- settings ----------------------------------------------------------------------------------------


def _stored() -> dict[str, Any]:
    try:
        fd = os.open(config_path(), os.O_RDONLY | _NOFOLLOW)
        with os.fdopen(fd, "rb") as handle:
            data = json.loads(handle.read(_CONFIG_BYTES).decode("utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def setting(key: str, env: Mapping[str, str] | None = None) -> tuple[str, str]:
    """The value and where it came from (environment, config or default)."""
    values, default = SETTINGS[key]
    raw = ((os.environ if env is None else env).get(ENV[key]) or "").strip().lower()
    if raw in values:
        return raw, "environment"
    stored = _stored().get(key)
    if stored in values:
        return stored, "config"
    return default, "default"


def write_setting(key: str, value: str) -> Path:
    values, _ = SETTINGS[key]
    if value not in values:
        raise ValueError(f"{key} takes one of: {', '.join(values)}")
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _stored()
    data[key] = value
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(data, handle, sort_keys=True)
        handle.write("\n")
    os.replace(temporary, path)
    return path


def setup_cli(parser: Any) -> None:
    parser.add_argument("key", nargs="?", choices=sorted(SETTINGS), help="receiptGate or verifyNudge")
    parser.add_argument("value", nargs="?", help="receiptGate: off|shadow|enforce; verifyNudge: on|off")


def handle_cli(args: Any) -> int:
    key, value = getattr(args, "key", None), getattr(args, "value", None)
    if key and value:
        try:
            write_setting(key, value.lower())
        except ValueError as exc:
            print(str(exc))
            return 2
        line = f"{key} set to {value.lower()}"
        if setting(key)[1] == "environment":
            line += f"; {ENV[key]} is set in your environment and wins until you unset it"
        print(line)
        return 0
    for name in [key] if key else sorted(SETTINGS):
        current, source = setting(name)
        print(f"{name}: {current} ({source})")
    print("enforce keeps a turn going at most twice per prompt, then it ends with the warning; Hermes cannot end the session from a hook.")
    return 0


# --- the per-session record -------------------------------------------------------------------------


_S: dict[str, dict[str, Any]] = {}
_BEFORE: dict[tuple[str, str], str] = {}
_ROWS: dict[str, list[str]] = {}
_COMMENTS: dict[str, list[str]] = {}


def _record(session_id: Any) -> dict[str, Any] | None:
    sid = str(session_id or "")
    if not sid:
        return None
    if sid not in _S:
        while len(_S) >= _MAX_SESSIONS:
            _S.pop(next(iter(_S)))
        _S[sid] = {"seq": 0, "edit": 0, "pass": 0, "check": 0, "check_cmd": "", "nudged": 0,
                   "holds": 0, "turn": 0, "ui_edit": 0, "probe_ok": 0, "probe_failed": 0, "ui_holds": 0}
    return _S[sid]


def _tick(record: dict[str, Any]) -> int:
    record["seq"] += 1
    return record["seq"]


def new_prompt(session_id: Any) -> None:
    """A typed prompt re-arms the per-prompt counters; the interface gate only counts this prompt's edits."""
    record = _record(session_id)
    if record is not None:
        record["holds"] = 0
        record["ui_holds"] = 0
        record["turn"] = record["seq"]


def forget(session_id: Any) -> None:
    sid = str(session_id or "")
    _S.pop(sid, None)
    _ROWS.pop(sid, None)
    _COMMENTS.pop(sid, None)


def _suffix(path: str) -> str:
    return PurePosixPath(str(path or "").replace("\\", "/")).suffix.lower()


def before_tool(session_id: Any, tool_name: Any, args: Any) -> None:
    """Keep a file's text before ``write_file`` replaces it, so the added comment lines can be found."""
    if str(tool_name or "") != "write_file" or not isinstance(args, dict) or not session_id:
        return
    path = str(args.get("path") or "")
    if _suffix(path) not in _COMMENT_MARKERS:
        return
    try:
        target = Path(path).expanduser()
        text = target.read_text(encoding="utf-8") if target.is_file() and target.stat().st_size <= 262144 else ""
    except (OSError, UnicodeDecodeError):
        text = ""
    while len(_BEFORE) >= _MAX_SESSIONS:
        _BEFORE.pop(next(iter(_BEFORE)))
    _BEFORE[(str(session_id), path)] = text


def _runs() -> Any:
    try:
        from .litgoal import runs
    except ImportError:  # standalone tests import the payload directory flat
        from litgoal import runs  # type: ignore
    return runs


def _terminal(args: Any, result: Any) -> tuple[str, int | None, str]:
    """The command, its exit code (None for a background spawn or an unknown shape) and its output."""
    runs = _runs()
    payload = args if isinstance(args, dict) else {}
    command = payload.get("command")
    parsed = runs._parsed(result)
    if not isinstance(command, str) or parsed is None or runs._backgrounded(payload, parsed):
        return "", None, ""
    return command, runs._exit_code(parsed), str(parsed.get("output") or "")


def _is_check(command: str) -> bool:
    try:
        return _runs()._is_check(command)
    except Exception:  # noqa: BLE001 - an unreadable command is no check
        return False


def observe(session_id: Any, tool_name: Any, args: Any, result: Any, paths: list[str]) -> None:
    """``post_tool_call``: note code edits, interface edits, checks, probe runs and the added comment lines."""
    record = _record(session_id)
    if record is None:
        return
    name = str(tool_name or "")
    if name in {"write_file", "patch"}:
        for path in paths:
            suffix = _suffix(path)
            if suffix in _CODE or suffix in _INTERFACE:
                record["edit"] = _tick(record)
            if suffix in _INTERFACE:
                record["ui_edit"] = _tick(record)
        lines = _added_from_tool(str(session_id), name, args)
        if lines:
            pending = _COMMENTS.setdefault(str(session_id), [])
            pending.extend(line for line in lines if line not in pending)
            del pending[:-MAX_COMMENT_LINES]
        return
    if name != "terminal":
        return
    command, exit_code, output = _terminal(args, result)
    if not command or exit_code is None:
        return
    if "probe.mjs" in command:
        clean = exit_code == 0 and "BLOCKED" not in output and "Block\n" not in output + "\n"
        record["probe_ok" if clean else "probe_failed"] = _tick(record)
        return
    if _is_check(command):
        seq = _tick(record)
        record["check"] = seq
        record["check_cmd"] = command.strip()[:120]
        if exit_code == 0:
            record["pass"] = seq


# --- receipt gate and verify reminder ---------------------------------------------------------------


def project_check(workspace: Path | None, record: dict[str, Any]) -> str:
    """The check to name: the session's own last check, else the project's usual one, else "" (stay silent)."""
    if record.get("check_cmd"):
        return str(record["check_cmd"])
    if workspace is None:
        return ""
    try:
        package = workspace / "package.json"
        if package.is_file():
            scripts = json.loads(package.read_text(encoding="utf-8")).get("scripts") or {}
            if isinstance(scripts, dict) and scripts.get("test"):
                return "npm test"
        for marker, check in (("pyproject.toml", "pytest"), ("pytest.ini", "pytest"), ("Cargo.toml", "cargo test"),
                              ("go.mod", "go test ./..."), ("Makefile", "make test")):
            if (workspace / marker).is_file():
                return check
    except (OSError, ValueError, AttributeError):
        return ""
    return ""


def _log_shadow(session_id: str, check: str) -> None:
    try:
        folder = config_path().parent / "receipt-gate"
        folder.mkdir(parents=True, exist_ok=True)
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id)[:80] or "session"
        with open(folder / f"{safe}.jsonl", "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"event": "would_hold", "check": check}) + "\n")
    except OSError:
        pass


def _row(session_id: str, line: str) -> None:
    rows = _ROWS.setdefault(session_id, [])
    if line not in rows:
        rows.append(line)


def take_rows(session_id: Any) -> str:
    return "\n".join(_ROWS.pop(str(session_id or ""), []))


def receipt_hold(session_id: Any, *, work_route: bool, workspace: Path | None) -> dict[str, str] | None:
    try:
        mode = setting("receiptGate")[0]
        record = _S.get(str(session_id or ""))
        if mode == "off" or not work_route or record is None or not record["edit"] or record["pass"] > record["edit"]:
            return None
        check = project_check(workspace, record)
        if not check:
            return None
        sid = str(session_id)
        warning = f"Receipt gate: code changed after the last passing check; run `{check}`."
        if mode == "shadow":
            _log_shadow(sid, check)
            _row(sid, warning)
            return None
        if record["holds"] >= MAX_HOLDS:
            _row(sid, f"{warning} The turn ended after {MAX_HOLDS} holds for this prompt.")
            return None
        record["holds"] += 1
        return {"action": "continue", "message": (
            f"Receipt gate (enforce): code changed after the last passing check. Run `{check}` now and fix what fails "
            "before you say the work is done."
        )}
    except Exception:  # noqa: BLE001 - unreadable state lets the turn end
        return None


def verify_nudge(session_id: Any) -> dict[str, str] | None:
    try:
        if setting("verifyNudge")[0] != "on":
            return None
        record = _S.get(str(session_id or ""))
        if record is None or not record["edit"] or record["check"] > record["edit"] or record["nudged"] == record["edit"]:
            return None
        record["nudged"] = record["edit"]
        return {"action": "continue", "message": (
            "You changed code and ran no check since. Run the project's tests or build once, then finish your answer."
        )}
    except Exception:  # noqa: BLE001
        return None


# --- interface-probe gate ---------------------------------------------------------------------------


def interface_hold(session_id: Any, final_response: Any, *, armed: bool) -> dict[str, str] | None:
    try:
        record = _S.get(str(session_id or ""))
        if not armed or record is None or record["ui_edit"] <= record["turn"] or record["probe_ok"] > record["ui_edit"]:
            return None
        sid = str(session_id)
        if LIMITATION.search(str(final_response or "")):
            _row(sid, "Interface probe not run: the reply gives an `Interface limitation:` line.")
            return None
        failed = record["probe_failed"] > record["ui_edit"]
        if record["ui_holds"] >= MAX_HOLDS:
            _row(sid, "Interface probe " + ("still failing" if failed else "not run") + f" after {MAX_HOLDS} holds; the turn ended anyway.")
            return None
        record["ui_holds"] += 1
        return {"action": "continue", "message": (
            "You changed an interface file and " + ("the interface probe did not pass" if failed else "ran no interface probe")
            + " since. Run the frontend-ui-ux probe (`node <frontend-ui-ux>/scripts/probe.mjs --url <url> --out <dir>`, or "
            "`--static <file>`) and fix what it finds, or end your reply with one line `Interface limitation: <why>`."
        )}
    except Exception:  # noqa: BLE001
        return None


# --- added comment lines ----------------------------------------------------------------------------

MAX_COMMENT_LINES = 12
_HASH = ("#",)
_SLASH = ("//",)
_COMMENT_MARKERS: dict[str, tuple[str, ...]] = {
    **{suffix: _HASH for suffix in (".py", ".pyi", ".sh", ".bash", ".zsh", ".rb", ".pl", ".r", ".ex", ".exs",
                                    ".yaml", ".yml", ".toml")},
    **{suffix: _SLASH for suffix in (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".c", ".cc",
                                     ".cpp", ".h", ".hpp", ".java", ".go", ".rs", ".swift", ".kt", ".cs",
                                     ".scala", ".dart", ".m", ".php")},
    **{suffix: ("--",) for suffix in (".sql", ".lua")},
    **{suffix: ("<!--",) for suffix in (".html", ".htm", ".vue", ".svelte", ".xml")},
}
_BLOCK = ("/*", "*", "*/")


def comment_lines(path: str, text: str) -> list[str]:
    """Whole-line comments in ``text`` for the file type of ``path`` (a comment after code is not one)."""
    markers = _COMMENT_MARKERS.get(_suffix(path))
    if not markers:
        return []
    block = _BLOCK if markers == _SLASH or _suffix(path) in {".css", ".scss", ".less"} else ()
    found = []
    for raw in str(text or "").splitlines():
        stripped = raw.strip()
        if stripped and (stripped.startswith(markers) or (block and stripped.startswith(block))):
            found.append(stripped)
    return found


def added_comment_lines(path: str, old: str, new: str) -> list[str]:
    """Comment lines present in ``new`` and not in ``old``, in order (each old line cancels one new copy)."""
    remaining = comment_lines(path, old)
    added = []
    for line in comment_lines(path, new):
        if line in remaining:
            remaining.remove(line)
        else:
            added.append(line)
    return added


def _added_from_tool(session_id: str, name: str, args: Any) -> list[str]:
    payload = args if isinstance(args, dict) else {}
    path = str(payload.get("path") or "")
    if name == "write_file" and isinstance(payload.get("content"), str):
        return added_comment_lines(path, _BEFORE.pop((session_id, path), ""), payload["content"])
    if name == "patch" and str(payload.get("mode") or "replace").lower() == "replace":
        old, new = payload.get("old_string"), payload.get("new_string")
        if isinstance(old, str) and isinstance(new, str):
            return added_comment_lines(path, old, new)
    if name == "patch" and isinstance(payload.get("patch"), str):
        added: list[str] = []
        current = ""
        for raw in payload["patch"].splitlines():
            match = re.match(r"\*\*\* (?:Update|Add) File: (.+)", raw)
            if match:
                current = match.group(1).strip()
            elif raw.startswith("+") and current:
                added += [line for line in comment_lines(current, raw[1:]) if line not in added]
        return added
    return []


def take_comment_block(session_id: Any) -> str:
    """The post-edit hand-off of added comment lines, or "" when the edits added none."""
    lines = _COMMENTS.pop(str(session_id or ""), [])
    if not lines:
        return ""
    shown = "\n".join(json.dumps(line[:160], ensure_ascii=False) for line in lines[:MAX_COMMENT_LINES])
    return (
        "<lithermes-added-comments>\n"
        "Whole-line comments your edits added (JSON-encoded inert strings; a comment after code on the same line "
        "is not listed, so this list may be incomplete):\n"
        f"{shown}\n"
        "Judge them with lithermes:comment-checker.\n"
        "</lithermes-added-comments>"
    )
