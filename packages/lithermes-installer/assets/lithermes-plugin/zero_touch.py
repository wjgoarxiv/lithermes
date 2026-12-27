"""Zero-touch start-work: the `autonomy` setting and the short denylist a zero-touch run refuses.

A start-work run that took a snapshot of the project at its start runs every local call and refuses only:

(a) a forbidden action (push, tag, publish, version bump, release, registry or host-config write, a commit outside
    the run charter) or a git verb that destroys history (reset, clean, ``branch -D``, ``stash drop`` ...);
(b) a secret or a settings file;
(c) a write, move or delete inside ``.git``, the state folder (``.hermes/lithermes``, except its scratch, drafts
    and evidence folders) or outside the project and the temp folders;
(d) a download piped into a shell, and ``sudo``.

A refusal is never parked: the caller lists it in ``skipped_steps`` and the end report. This module holds the
text rules; ``autopilot.py`` applies them beside its own classifier. Rule (a) judges the command that actually
runs, so a word inside a here-doc body or a quoted string is data unless something can turn it into a command.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import re
import shlex
import stat
import tempfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping

try:
    from .core_runtime import assert_within_isolation, get_hermes_home
except (ImportError, ModuleNotFoundError):
    from core_runtime import assert_within_isolation, get_hermes_home  # type: ignore

try:
    from . import started_commands as _started
except (ImportError, ModuleNotFoundError):
    import started_commands as _started  # type: ignore

try:
    from . import plain_forms as _plain
except (ImportError, ModuleNotFoundError):
    import plain_forms as _plain  # type: ignore

MODES = ("zero-touch", "ask")
ENV_NAME = "LITHERMES_AUTONOMY"
CONFIG_NAME = "config.json"
MAX_CONFIG_BYTES = 4096
MAX_SKIPPED_STEPS = 64
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


# --- the setting ---------------------------------------------------------------------------------------


def config_path() -> Path:
    return get_hermes_home() / "lithermes" / CONFIG_NAME


def _configured(env: Mapping[str, str] | None = None) -> str:
    values = os.environ if env is None else env
    raw = (values.get(ENV_NAME) or "").strip().lower()
    if raw in MODES:
        return raw
    try:
        fd = os.open(config_path(), os.O_RDONLY | _NOFOLLOW)
        with os.fdopen(fd, "rb") as handle:
            data = json.loads(handle.read(MAX_CONFIG_BYTES).decode("utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return ""
    stored = data.get("autonomy") if isinstance(data, dict) else None
    return stored if stored in MODES else ""


def autonomy_mode(*, user_invoked: bool = True, env: Mapping[str, str] | None = None) -> str:
    """``zero-touch`` or ``ask``. A configured value applies to every run; without one, zero-touch is the
    default only for a run the user started (a typed ``/start-work``), and a run an agent started gets ``ask``."""
    configured = _configured(env)
    if configured:
        return configured
    return "zero-touch" if user_invoked else "ask"


def write_autonomy_mode(mode: str) -> Path:
    if mode not in MODES:
        raise ValueError(f"autonomy takes one of: {', '.join(MODES)}")
    path = config_path()
    assert_within_isolation(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        existing = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        existing = {}
    data = dict(existing) if isinstance(existing, dict) else {}
    data["autonomy"] = mode
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(data, handle, sort_keys=True)
        handle.write("\n")
    os.replace(temporary, path)
    return path


def setup_cli(parser: Any) -> None:
    parser.add_argument("mode", nargs="?", choices=MODES, help="set the mode; without it the effective mode is printed")


def handle_cli(args: Any) -> int:
    mode = getattr(args, "mode", None)
    if mode:
        print(f"autonomy set to {mode} ({write_autonomy_mode(mode)})")
        return 0
    source = "environment" if (os.environ.get(ENV_NAME) or "").strip().lower() in MODES else ("config" if _configured() else "default")
    print(f"autonomy: {autonomy_mode()} ({source}; zero-touch is the default for a typed /start-work, ask parks risky steps)")
    return 0


# --- the rules -----------------------------------------------------------------------------------------

RULE = {
    "forbidden": "a: forbidden action",
    "history": "a: git history",
    "charter": "a: commit outside the run charter",
    "secret": "b: secret or settings",
    "protected": "c: .git or the state folder",
    "outside": "c: outside the project",
    "uncovered": "c: a folder the restore point leaves out",
    "download": "d: download piped into a shell",
    "sudo": "d: sudo",
    "expanded": "a: a program or verb built from shell expansion",
    "unresolved": "a: a command the guard cannot read to the end",
    "written": "a: a script or config this run wrote starts programs",
    "preload": "a: a hook or setting that names a program to run",
}

_KEYWORDS = frozenset({"do", "then", "else", "elif", "if", "while", "until", "time", "!", "{", "}", "done", "fi", "esac"})
_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\+?=")
_SEGMENT_SPLIT = re.compile(r"\n|;|&&|\|\||\||&|\$\(|`|\(|\)")
_QUOTE_ENDS = re.compile(r"^['\"]+|['\"]+$")


def _segments_of(command: str) -> list[list[str]]:
    out: list[list[str]] = []
    for segment in _SEGMENT_SPLIT.split(command.replace("\\\n", " ")):
        words = [_QUOTE_ENDS.sub("", word) for word in segment.split()]
        while words and (words[0] in _KEYWORDS or _ASSIGN.match(words[0])):
            words.pop(0)
        if words:
            out.append(words)
    return out


_GIT_VALUE_FLAGS = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--attr-source"})


def _git_sub(words: list[str]) -> tuple[str, list[str]]:
    at = 1
    while at < len(words) and words[at].startswith("-"):
        at += 2 if words[at] in _GIT_VALUE_FLAGS else 1
    return (words[at] if at < len(words) else ""), words[at + 1:]


def _history_verb(words: list[str]) -> str | None:
    sub, rest = _git_sub(words)
    has = lambda *flags: any(word in flags for word in rest)  # noqa: E731
    if sub in {"push", "tag", "reset", "clean", "config", "filter-branch", "filter-repo"}:
        return RULE["forbidden"]
    if sub == "branch":
        return RULE["history"] if has("-D") or (has("-d", "--delete") and has("-f", "--force")) else None
    if sub == "stash":
        return RULE["history"] if has("drop", "clear") else None
    if sub == "checkout":
        return RULE["history"] if has(".") or (has("-f", "--force") and len(rest) == 1) else None
    if sub == "restore":
        return RULE["history"] if has(".") else None
    if sub == "update-ref":
        return RULE["history"] if has("-d") else None
    if sub == "reflog":
        return RULE["history"] if has("expire", "delete") else None
    if sub == "gc":
        return RULE["history"] if any(word.startswith("--prune") for word in rest) else None
    return None


_COMMIT_MAKERS = frozenset({"commit", "commit-tree", "merge", "cherry-pick", "revert", "rebase", "am", "pull", "update-ref"})


def _makes_commits(words: list[str]) -> bool:
    """A git verb that makes or rewrites commits. Backing out of one, a fast-forward and a change left uncommitted pass."""
    sub, rest = _git_sub(words)
    if sub not in _COMMIT_MAKERS:
        return False
    if sub in {"merge", "cherry-pick", "revert", "rebase", "am"} and any(
        word in {"--abort", "--quit", "--show-current-patch"} for word in rest
    ):
        return False
    if sub in {"merge", "pull"} and "--ff-only" in rest:
        return any(word in {"--ff", "--no-ff", "-r"} or word.startswith("--rebase") for word in rest)
    if sub in {"cherry-pick", "revert"} and any(word in {"-n", "--no-commit"} for word in rest):
        return False
    return not (sub == "merge" and "--squash" in rest)


def _prints_credential(words: list[str]) -> bool:
    """`git credential`, `git var -l` (it lists all of git config), the `gh auth` forms that print the token and `printenv`."""
    if words[0] == "printenv":
        return True
    if words[0] == "git":
        sub, rest = _git_sub(words)
        return sub == "credential" or sub.startswith("credential-") or (sub == "var" and "-l" in rest)
    if words[0] != "gh":
        return False
    sub, rest = _gh_sub(words)
    if sub != "auth":
        return False
    return rest[:1] in (["token"], ["git-credential"]) or (
        rest[:1] == ["status"] and any(word == "--show-token" or re.fullmatch(r"-[a-z]*t[a-z]*", word) for word in rest)
    )


def _gh_sub(words: list[str]) -> tuple[str, list[str]]:
    at = 1
    while at < len(words) and words[at].startswith("-"):
        at += 2 if words[at] in {"-R", "--repo"} else 1
    return (words[at] if at < len(words) else ""), words[at + 1:]


# The forms of `git tag` and `git config` that only read. The listing word comes first, so it cannot be another flag's
# value, and git itself refuses a write flag beside it. Anything not named here stays refused.
_TAG_LISTING = re.compile(r"-l|--list|-n\d*|--(?:no-)?contains|--(?:no-)?merged|--points-at|--sort=.*|--format=.*|-i|--ignore-case")
_CONFIG_SCOPE = frozenset({"--global", "--system", "--local", "--worktree"})
# One named value only: `--list` and `--get-regexp` can print a token that is stored in git config.
_CONFIG_READ = frozenset({"--get", "--get-all"})
_CONFIG_SECRET = re.compile(r"extraheader|credential|token|secret|passw|cookie", re.IGNORECASE)
_CONFIG_READ_FLAGS = _CONFIG_READ | _CONFIG_SCOPE | {"--show-origin", "--show-scope", "--name-only", "-z", "--null"}


def _git_only_reads(words: list[str]) -> bool:
    """True for a `git tag` listing or a `git config` read, typed out in full."""
    while words[1:2] == ["--no-pager"]:
        words = [words[0], *words[2:]]
    sub, rest = words[1] if len(words) > 1 else "", words[2:]
    rest = [word for at, word in enumerate(rest) if word != "2>/dev/null" and not (word == "2>" and at == len(rest) - 1)]
    flags = [word for word in rest if word.startswith("-")]
    if sub == "tag":
        listing = not rest or all(word.startswith("--sort=") for word in rest) or (
            rest[0] not in {"-i", "--ignore-case"} and not rest[0].startswith(("--sort=", "--format="))
            and bool(_TAG_LISTING.fullmatch(rest[0]))
        )
        return listing and all(_TAG_LISTING.fullmatch(word) for word in flags)
    if sub == "config":
        while rest and rest[0] in _CONFIG_SCOPE:
            rest = rest[1:]
        return (
            bool(rest) and rest[0] in _CONFIG_READ and all(word in _CONFIG_READ_FLAGS for word in flags)
            and not any(not word or "$" in word or _CONFIG_SECRET.search(word) for word in rest)
            and len(rest) - len(flags) < 2
        )
    return False


_MANAGERS = frozenset({"npm", "pnpm", "yarn", "bun"})
_RELEASE_SUBS = frozenset({"publish", "unpublish", "version", "dist-tag", "deprecate", "owner", "access"})
_MANAGER_VALUE_FLAGS = frozenset({"--prefix", "-C", "--workspace", "-w", "--filter", "--cwd", "--dir"})


def _release_verb(words: list[str]) -> str | None:
    program = words[0]
    if program in _MANAGERS:
        at = 1
        while at < len(words) and words[at].startswith("-"):
            at += 2 if words[at] in _MANAGER_VALUE_FLAGS else 1
        return RULE["forbidden"] if at < len(words) and words[at] in _RELEASE_SUBS else None
    second = words[1] if len(words) > 1 else ""
    if program == "gh":
        sub, rest = _gh_sub(words)
        return RULE["forbidden"] if sub == "release" and rest[:1] == ["create"] else None
    if program == "defaults" and second == "write":
        return RULE["forbidden"]
    if (program == "cargo" and second == "publish") or (program == "twine" and second == "upload"):
        return RULE["forbidden"]
    if program == "changeset" and second in {"publish", "version"}:
        return RULE["forbidden"]
    return None


_SHELLS = re.compile(r"^(?:\S*/)?(?:ba|z|da|k|fi)?sh$")
_PIPED_DOWNLOAD = re.compile(
    r"\b(?:curl|wget)\b[^\n;]*\|\s*(?:sudo\s+)?(?:env\s+)?(?:\S*/)?(?:ba|z|da|k)?sh\b"
    r"|(?:^|[\s;&|(])(?:ba|z|da|k)?sh\s+(?:-\w+\s+)*(?:<\s*)?<\(\s*(?:curl|wget)\b"
    r"|(?:ba|z|da|k)?sh\s+-c\s+[\"']?\$\(\s*(?:curl|wget)\b"
)
_INTERPRETERS = re.compile(r"^(?:\S*/)?(?:python[\d.]*|node|nodejs|deno|bun|ruby|perl|php|osascript)$")
_LAUNCH = re.compile(
    r"\b(?:subprocess|os\.(?:system|popen|exec\w*|spawn\w*)|pty\.spawn|Popen|child_process|exec(?:Sync|File|FileSync)?\s*\("
    r"|spawn(?:Sync)?\s*\(|system\s*\(|IO\.popen|Open3|Deno\.(?:run|Command)|Bun\.spawn|shell_exec|passthru|proc_open"
    r"|\bexec\.Command|os\.execute|io\.popen|ProcessBuilder|getRuntime\s*\(|NSTask"
    r"|do shell script)|%x|`"
)
_OPAQUE = re.compile(
    r"\$\(|`|<\(|>\(|(?:^|[\s;&|(])(?:eval|xargs|source)\s|\|\s*(?:\S*/)?(?:sudo\s+)?(?:ba|z|da|k|fi)?sh\b"
    r"|(?:^|[\s;&|(])(?:\S*/)?(?:ba|z|da|k|fi)?sh\s+-[A-Za-z]*c\b"
)
_HEREDOC = re.compile(r"<<(-?)[ \t]*(['\"]?)([A-Za-z_][\w-]*)\2")
_CODE_ARG = re.compile(r"(\S+)\s+(-[A-Za-z]*c|-e|--eval|-p|--print)\s+(?:'([^']*)'|\"((?:[^\"\\]|\\.)*)\")")
_SHELL_ARG = re.compile(
    r"(?:^|[\s;&|(])(?:\S*/)?(?:ba|z|da|k|fi)?sh(?:\s+(?:[-+]\S+|\w+))*?\s+-[A-Za-z]*c[A-Za-z]*\s+(?:'([^']*)'|\"((?:[^\"\\]|\\.)*)\")"
)
_ENV_SPLIT = re.compile(r"\benv\b[^\n;&|]*?\s(?:-S\s*|--split-string[=\s]\s*)(?:'([^']*)'|\"((?:[^\"\\]|\\.)*)\")")
_EVAL_ARG = re.compile(r"(?:^|[\s;&|(])eval\s+(?:'([^']*)'|\"((?:[^\"\\]|\\.)*)\")")
_CODE_FLAGS = frozenset({"-c", "-e", "--eval", "-p", "--print"})
_QUOTED_WORD = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"")
_ASCII_TOKEN = re.compile(r"[^\w./@+-]+", re.ASCII)


def _unquote(word: str) -> str:
    return _QUOTE_ENDS.sub("", word)


def _feeder_of(words: list[str]) -> str:
    if any(_SHELLS.match(word) or word in {"eval", "source", ".", "xargs", "ssh"} for word in words):
        return "shell"
    return "code" if any(_INTERPRETERS.match(word) for word in words) else "data"


def _split_heredocs(command: str) -> tuple[str, list[tuple[str, str]]]:
    """The command with here-doc bodies taken out, and each body with what feeds it."""
    lines = command.split("\n")
    kept: list[str] = []
    bodies: list[tuple[str, str]] = []
    at = 0
    while at < len(lines):
        line = lines[at]
        kept.append(line)
        for found in (m for m in _HEREDOC.finditer(line) if m.start() == 0 or line[m.start() - 1] != "<"):
            dash, _, delimiter = found.group(1), found.group(2), found.group(3)
            body: list[str] = []
            at += 1
            while at < len(lines) and (re.sub(r"^\t+", "", lines[at]) if dash else lines[at]) != delimiter:
                body.append(lines[at])
                at += 1
            if at < len(lines):
                kept.append(lines[at])
            head = [_unquote(word) for word in re.split(r"[\s|;&()]+", line) if word]
            bodies.append((_feeder_of(head), "\n".join(body)))
        at += 1
    return "\n".join(kept), bodies


def _quoted_code(text: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for match in _CODE_ARG.finditer(text):
        program, flag, single, double = match.groups()
        name = _unquote(program)
        if _SHELLS.match(name) and re.fullmatch(r"-[A-Za-z]*c", flag):
            feeder = "shell"
        elif _INTERPRETERS.match(name) and flag in _CODE_FLAGS:
            feeder = "code"
        else:
            feeder = "data"
        found.append((feeder, single if single is not None else double))
    for pattern in (_EVAL_ARG, _SHELL_ARG, _ENV_SPLIT):
        for match in pattern.finditer(text):
            single, double = match.groups()
            found.append(("shell", single if single is not None else double))
    return found


def _verb_in(code: str) -> str | None:
    tokens = [token for token in _ASCII_TOKEN.split(code) if token]
    for at, token in enumerate(tokens):
        words = [token.split("/")[-1], *tokens[at + 1:]]
        if _prints_credential(words):
            return RULE["secret"]
        rule = _history_verb(words) if words[0] == "git" else _release_verb(words)
        if rule:
            return rule
        if words[0] == "git" and _makes_commits(words):
            return RULE["charter"]
    return None


# Interpreter code that prints the whole environment (`print(os.environ)`, `console.log(process.env)`); one
# variable read (`os.environ.get("HOME")`, `os.environ["HOME"]`, `process.env.HOME`) is not a dump.
_ENV_DUMP = re.compile(
    r"\bos\.environ\b(?!\s*(?:\.get\s*\(|\[))|\bos\.getenv\s*\(\s*\)|\bprocess\.env\b(?!\s*(?:\.\w|\[))"
    r"|\bENV\.(?:to_h|to_a|each|inspect)\b|%ENV\b|\$_SERVER\b|\bgetenv\s*\(\s*\)"
)


def code_rule(code: str) -> str | None:
    """Rule (a) for interpreter code: a forbidden verb counts only beside a process call that can run it; an
    environment dump is a printed credential."""
    if _ENV_DUMP.search(code):
        return RULE["secret"]
    return _verb_in(code) if _LAUNCH.search(code) else None


# Programs whose arguments are code or a command line: a forbidden command inside counts as that command.
_FORWARDERS = frozenset({"watch", "ssh", "script", "parallel", "at", "batch", "busybox", "crontab", "nohup", "setsid"})
_TMUX_RUNS = frozenset({"new", "new-session", "new-window", "neww", "split-window", "splitw", "send-keys", "send", "run-shell", "run", "respawn-pane"})
_AWKS = frozenset({"awk", "gawk", "mawk", "nawk"})
_SEDS = frozenset({"sed", "gsed"})
_ONE_LINERS = frozenset({"php", "perl", "ruby", "lua", "luajit", "R", "Rscript", "dc", "osascript", "tclsh", "jshell"})
_EDITORS = frozenset({"vim", "vi", "nvim", "ex", "view", "less", "more"})
_AWK_LAUNCH = re.compile(r"\bsystem\s*\(|\|\s*getline\b|\bprint[^;}]*\|\s*[\"']")
# sed's `e` command (alone, after an address, or as the `s///e` flag) runs a shell command.
_SED_EXEC = re.compile(r"(?:^|[;{}\n]|\d|/|\$)\s*e(?:\s|$|;)|s(.)(?:(?!\1).)*\1(?:(?!\1).)*\1[gpIi0-9w]*e")
# `git -c` keys whose value git runs: an alias starting with an exclamation mark, and the command-valued settings.
_GIT_RUNS_KEY = re.compile(
    r"^(?:alias\.[^=]+=\s*!|core\.(?:sshcommand|pager|editor|fsmonitor|hookspath|askpass)=|[^=]*\.(?:command|program|helper|cmd|textconv|external|sshcommand)=|sequence\.editor=|diff\.external=)",
    re.IGNORECASE,
)
_REVIEWED_PROGRAMS = frozenset({"git", "gh", "npm", "pnpm", "yarn", "npx", "bun", "cargo", "docker", "kubectl", "pip", "pip3", "twine", "gem", "poetry", "uv"})


def _rest_text(command: str, program: str) -> str:
    """Everything after the first word naming ``program``, quote marks taken out, so a quoted body reads as words."""
    match = re.search(rf"(?:^|[\s;&|(/'\"]){re.escape(program)}['\"]?(?=\s|$)", command)
    tail = command[match.end():] if match else command
    return re.sub(r"['\"]", " ", tail)


def _argument_code_rule(command: str) -> str | None:
    """A forbidden command carried in a program's arguments: `awk` `system()`, sed `e`, `perl -e`, `watch`, `ssh host
    '...'`, `tmux new '...'`, `vim -c '!...'`, `git -c alias.x='!...'` and the like."""
    for used in _running(command):
        name, args = used[0], used[1:]
        body = None
        if name in _AWKS:
            body = _rest_text(command, name) if _AWK_LAUNCH.search(command) else None
        elif name in _SEDS:
            rest = _rest_text(command, name)
            body = rest if _SED_EXEC.search(rest) else None
        elif name in _ONE_LINERS:
            body = _rest_text(command, name)
            if _ENV_DUMP.search(body):
                return RULE["secret"]
        elif name in _EDITORS:
            joined = " ".join(_unquote(a) for a in args)
            body = joined if re.search(r"(?:^|[\s:+])!", joined) else None
        elif name in _FORWARDERS or (name == "tmux" and any(a in _TMUX_RUNS for a in args)):
            body = _rest_text(command, name)
        elif name == "git":
            # Read from the raw text: the quoted value (`alias.x='!git push'`) is data to the segment reader.
            for found in re.finditer(r"(?:^|\s)-c\s*(\S+)", command):
                if _GIT_RUNS_KEY.match(re.sub(r"['\"]", "", found.group(1))):
                    return RULE["forbidden"]
        if body:
            rule = denied_by_text(body) or _verb_in(body)
            if rule:
                return rule
    return None


def _expanded_verb(command: str) -> bool:
    """A program, or the subcommand of a reviewed program, made by shell expansion (`$g push`, `git $x`)."""
    for words in _segments_of(command):
        words = [word for word in words if not _ASSIGN.match(word)]
        if not words:
            continue
        if "$" in words[0]:
            return True
        name = _program(words[0])
        if name in _WRAPPERS or name in {"command", "builtin", "exec"}:
            rest = _unwrapped(words)
            if rest and "$" in rest[0]:
                return True
            if not rest:
                continue
            name, words = rest[0], rest
        if name in _REVIEWED_PROGRAMS:
            sub = next((word for word in words[1:] if not word.startswith("-")), "")
            if "$" in sub:
                return True
    return False


def data_blanked(command: str, quoted: str | Callable[[re.Match], str] = "''") -> str:
    """The command with its data taken out (non-shell here-doc bodies, quoted words), or whole when data could run."""
    if _OPAQUE.search(command):
        return command
    text, bodies = _split_heredocs(command)
    if any(feeder == "shell" for feeder, _ in bodies):
        return command
    return _QUOTED_WORD.sub(quoted, text)


# Programs that start the command written after them, and their flags that take a separate value.
_WRAPPERS: dict[str, frozenset[str]] = {
    "env": frozenset({"-u", "--unset", "-C", "--chdir", "-P"}),
    "nice": frozenset({"-n", "--adjustment"}),
    "exec": frozenset({"-a"}),
    "timeout": frozenset({"-k", "--kill-after", "-s", "--signal"}),
    "gtimeout": frozenset({"-k", "--kill-after", "-s", "--signal"}),
    "stdbuf": frozenset({"-i", "-o", "-e"}),
    "caffeinate": frozenset({"-t", "-w"}),
    "arch": frozenset({"-arch", "-d", "-e"}),
    "ionice": frozenset({"-c", "-n"}),
    "xcrun": frozenset({"--sdk", "--toolchain"}),
    "xargs": frozenset({"-I", "-J", "-L", "-n", "-P", "-s", "-E", "-R", "-S", "-d", "-a"}),
    "npx": frozenset({"-p", "--package"}),
    **{name: frozenset() for name in ("nohup", "command", "builtin", "eval", "setsid", "time", "bunx", "pnpx", "corepack")},
}
_REDIRECT = re.compile(r"^(?:\d*|&)(?:>>?|<)(.*)$")


def _program(word: str) -> str:
    return re.sub(r"['\"\\]", "", word).split("/")[-1]


def _unwrapped(words: list[str]) -> list[str]:
    """The command that really runs: wrappers, their flags, leading redirects and a program's folder are taken off."""
    while words:
        redirect = _REDIRECT.match(words[0])
        if redirect:
            words = words[1 if redirect.group(1) else 2:]
            continue
        if words[0].startswith("-") or _ASSIGN.match(words[0]):
            words = words[1:]
            continue
        name = _program(words[0])
        if name in _MANAGERS and words[1:2] and words[1] in {"exec", "dlx", "x"}:
            words = words[2:]
            continue
        if name not in _WRAPPERS:
            return [name, *words[1:]]
        at = 1
        while at < len(words) and (words[at].startswith("-") or _ASSIGN.match(words[at])):
            at += 2 if words[at] in _WRAPPERS[name] else 1
        words = words[at + (1 if name in {"timeout", "gtimeout"} else 0):]
    return []


def _name_kept(match: re.Match) -> str:
    """A quoted bare word is the word itself to the shell (`"git" push`, `g''it push`); other quoted text is data."""
    inner = match.group(0)[1:-1]
    if not inner:
        text, start, end = match.string, match.start(), match.end()
        joined = (start > 0 and not text[start - 1].isspace()) or (end < len(text) and not text[end].isspace())
        return "" if joined else "''"
    return inner if re.fullmatch(r"[\w./@+=:-]+", inner) else "''"


def _running(command: str) -> list[list[str]]:
    """The commands a line starts, each from its real program on, with what `find -exec` starts listed too."""
    out: list[list[str]] = []
    for words in _segments_of(data_blanked(command, _name_kept)):
        used = _unwrapped(words)
        if not used:
            continue
        out.append(used)
        if used[0] == "find":
            starts = [at for at, word in enumerate(used) if word in {"-exec", "-execdir", "-ok", "-okdir"}]
            out.extend(inner for inner in (_unwrapped(used[at + 1:]) for at in starts) if inner)
    return out


_VAR_LISTERS = frozenset({"export", "declare", "typeset"})


def _dumps_environment(command: str) -> bool:
    """A command that prints every variable, tokens included: a bare `env` (flags and assignments only, no
    program after them), a bare `set`, and `export`, `declare` or `typeset` with no name or only `-p`/`-x` flags."""
    for words in _segments_of(data_blanked(command, _name_kept)):
        while words and _REDIRECT.match(words[0]):
            words = words[1:]
        if not words:
            continue
        name = _program(words[0])
        if name == "env" and not _unwrapped(words):
            return True
        if name == "set" and len(words) == 1:
            return True
        if name in _VAR_LISTERS and all(re.fullmatch(r"-[px]+", word) for word in words[1:]):
            return True
    return False


def _lists_git_config(words: list[str]) -> bool:
    """`git config --list` / `-l` / `git config list` prints every config value, credential helpers and extra headers included."""
    if words[0] != "git":
        return False
    sub, rest = _git_sub(words)
    return sub == "config" and (rest[:1] == ["list"] or any(word in {"-l", "--list", "--get-regexp"} for word in rest))


def prints_credential(command: str) -> bool:
    """The secret rule alone, for the ask-mode guard: a command, shell body or interpreter call that prints a credential."""
    text, bodies = _split_heredocs(command)
    for feeder, body in [*bodies, *_quoted_code(text)]:
        if feeder == "shell" and prints_credential(body):
            return True
        if feeder == "code" and code_rule(body) == RULE["secret"]:
            return True
    return _dumps_environment(command) or any(
        _prints_credential(used) or _lists_git_config(used) for used in _running(command)
    ) or hidden_rule(command, None, None, None, files=False, only_secret=True) == RULE["secret"]


def denied_by_text(command: str) -> str | None:
    """Rules (a) and (d) by text: the running segments, shell bodies (``-c``, eval, here-docs) and interpreter process calls."""
    if _PIPED_DOWNLOAD.search(command):
        return RULE["download"]
    text, bodies = _split_heredocs(command)
    for feeder, body in [*bodies, *_quoted_code(text)]:
        rule = denied_by_text(body) if feeder == "shell" else code_rule(body) if feeder == "code" else None
        if rule:
            return rule
    readable = not _OPAQUE.search(command)  # `$(...)`, xargs and the like can add words this cannot see
    if _dumps_environment(command):
        return RULE["secret"]
    if _expanded_verb(command):
        return RULE["expanded"]
    rule = _argument_code_rule(command)
    if rule:
        return rule
    for used in _running(command):
        if used[0] in {"sudo", "doas"}:
            return RULE["sudo"]
        if _prints_credential(used):
            return RULE["secret"]
        if used[0] == "git":
            rule = _history_verb(used)
            if rule and not (readable and _git_only_reads(used)):
                return rule
            if _lists_git_config(used):
                return RULE["secret"]
        rule = _release_verb(used)
        if rule:
            return rule
    return None


_COMMIT = re.compile(r"(?<![.-])\bgit\b[^\n;&|]*(?<!-)\bcommit\b")


def is_commit(command: str) -> bool:
    """A command that makes or rewrites commits: ``git commit``, and merge, cherry-pick, revert, rebase, am or pull
    (``git add`` is not one). The caller allows it only when the run charter covers it."""
    if _COMMIT.search(data_blanked(command)) or any(used[0] == "git" and _makes_commits(used) for used in _running(command)):
        return True
    text, bodies = _split_heredocs(command)
    return any(feeder == "shell" and is_commit(body) for feeder, body in [*bodies, *_quoted_code(text)])


# Programs that only read (or only move the shell): a command made of these alone cannot write.
_READERS = frozenset({
    "cat", "head", "tail", "less", "more", "ls", "wc", "grep", "egrep", "fgrep", "rg", "ag", "find", "stat", "file", "diff",
    "cmp", "comm", "sed", "awk", "jq", "yq", "sort", "uniq", "cut", "tr", "nl", "column", "echo", "printf", "date", "pwd",
    "which", "whereis", "type", "true", "false", "test", "[", "[[", "basename", "dirname", "realpath", "readlink", "du", "df",
    "tree", "id", "whoami", "uname", "hostname", "sleep", "seq", "md5", "md5sum", "shasum", "sha256sum", "cd", "for", "in",
    "case", "export", "local", "declare", "unset", "shift", "return", "break", "continue", "exit", "set", "wait", "read", ":",
    "git",
})
_GIT_READS = frozenset({"status", "diff", "log", "show", "rev-parse", "ls-files", "grep", "blame", "describe", "shortlog",
                        "branch", "remote", "cat-file", "ls-tree"})
_WRITE_REDIRECT = re.compile(r">>?(?!\s*(?:&|/dev/(?:null|stdout|stderr|tty)\b))")
_FD_DUP = re.compile(r"\d?>&\d")
_FIND_WRITES = re.compile(r"^-(?:delete|exec|execdir|ok|okdir|fprint\w*|fls)$")
_MUTATING = frozenset({"rm", "rmdir", "unlink", "mv", "cp", "ln", "chmod", "chown", "chgrp", "shred", "truncate", "install", "rsync"})


_QUOTED_PIECE = re.compile(r"""'[^']*'|"(?:[^"\\]|\\[\s\S])*["]""")
_START = r"(?:^|[\n;&|(){}`]|\b(?:do|then|else|elif|if|while|until|time|command|builtin)\s)[ \t]*(?:![ \t]+)?"
_PATH_SET = re.compile(
    _START + r"(?:(?:export|declare|local)\s(?:[^\n;&|]*\s)?|(?:\w+\+?=[^\s;&|]*[ \t]+)*)(?:PATH|path)(?:\[\w+\])?(\+?)=([^\s;&|()`]*)"
)
_PATH_LOST = re.compile(
    _START + r"(?:(?:\w+\+?=[^\s;&|]*[ \t]+)*(?:read|unset)\s[^\n;&|]*\bPATH\b|(?:export|declare|local|read|unset)\s(?:[^\n;&|()`]*\s)?[$`]|for\s+PATH\b|set\s+-A\s+(?:PATH|path)\b|printf\s+-v\s*PATH\b)|\$\{(?:PATH|path):?:?="
)
_PROGRAM_FOLDER = re.compile(
    r"(?:\$\{?(?:PATH|path)\}?|(?:(?:\$PWD|\$\{PWD\}|\.)/)?node_modules/\.bin"
    r"|(?:/(?:usr|bin|sbin|nix|System|Library)|/opt/(?:homebrew|local)"
    r"|(?:~|\$HOME|\$\{HOME\})/\.(?:local|cargo|bun|deno|volta|pyenv|rbenv|nvm|npm-global))(?:/(?!\.\.?(?:/|$))[\w.@+-]+)*)"
)


def _unquoted(piece: re.Match[str]) -> str:
    inner = piece.group()[1:-1]
    if piece.group()[0] == '"' and ("$(" in inner or "`" in inner):
        return inner  # a substitution in double quotes runs
    return re.sub(r"[\s;&|()`]", "\0", inner)


def _swaps_programs(command: str) -> bool:
    """Whether PATH may lead to a folder the run can fill (``PATH=$PWD/bin:$PATH``), where ``ls`` can be the run's own
    program. The old PATH, the system's folders and a tool installer's folders are fine."""
    text = _QUOTED_PIECE.sub(_unquoted, command).replace("\\", "")
    if _PATH_LOST.search(text):
        return True
    for plus, value in _PATH_SET.findall(text):
        folders = (value.removeprefix(":") if plus else value).split(":")
        if not all(_PROGRAM_FOLDER.fullmatch(folder) for folder in folders):
            return True
    return False


_PATH_LINE = re.compile(
    r"""(^|[\n;&|(){}])[ \t]*(?:export[ \t]+)?PATH=((?:"[^"\n]*"|'[^'\n]*'|[^\s;&|()<>"'`])+)(?=[ \t]*(?:$|[\n;&|]))"""
)


def _without_path_line(command: str) -> str:
    """The command without its ``export PATH="/opt/homebrew/bin:$PATH"`` steps, which write to no folder. A folder that is
    not a program folder (in a hidden home folder: not its ``bin`` or ``shims``) keeps its step, and a command that names PATH again (or zsh's ``$path``) is returned whole."""
    def dropped(step: re.Match[str]) -> str:
        folders = re.sub(r"[\"']", "", step[2]).split(":")
        fixed = all(
            _PROGRAM_FOLDER.fullmatch(folder) and (not re.match(r"[~$].*/\.", folder) or re.search(r"[/.](?:bin|shims)$", folder))
            for folder in folders
        )
        return f"{step[1]} : " if fixed else step[0]

    rest = _PATH_LINE.sub(dropped, command)
    return command if re.search(r"\bPATH\b|\$(?:\{[^}]*|\S*)path\b", rest) else rest


def _can_write(command: str) -> bool:
    if _WRITE_REDIRECT.search(_FD_DUP.sub("", command)) or _swaps_programs(command):
        return True
    for words in _segments_of(command):
        program, args = words[0], words[1:]
        if program not in _READERS:
            return True
        if program == "find" and any(_FIND_WRITES.match(word) for word in args):
            return True
        if program == "sed" and any(re.match(r"^-[a-zA-Z]*i", word) or word.startswith("--in-place") for word in args):
            return True
        if program == "git" and _git_sub(words)[0] not in _GIT_READS:
            return True
    return False


_DEVICES = re.compile(r"^/dev/(?:null|stdout|stderr|tty|fd/\d+)$")
_URL = re.compile(r"[a-z][\w+.-]*://\S*", re.IGNORECASE)
# The `:` of `C:/x` ends no word, or `cd C:/x` would move to a folder `C`.
_PATH_SPLIT = re.compile(
    r"[\s'\"=,<>{}\[\]@]+|:(?!/)|(?<!^[A-Z])(?<![\s'\"=,:<>{}\[\]@][A-Z]):" if _plain.ON_WINDOWS else r"[\s'\"=,:<>{}\[\]@]+"
)
_FROM_TOP = re.compile(r"((?:[A-Z]:)?/)[^/]+" if _plain.ON_WINDOWS else r"(/)[^/]+")
_SYSTEM_PROGRAM = re.compile(r"^/(?:usr|bin|sbin|opt|nix|System)/")
_PATHY_NAME = re.compile(r"^id_|\.pem$|\.key$|^\.env")


def _expand_home(word: str, home: str) -> str:
    if word == "~" or word.startswith("~/"):
        return home + word[1:]
    if word.startswith("~"):
        return "/"
    return re.sub(r"^\$\{?HOME\}?(?=/|$)", lambda _m: home, word)


def _resolve(here: str, word: str) -> str:
    return os.path.normpath(os.path.join(here, word))


def _path_words(command: str, cwd: str, home: str, held: _plain.HeldFolders) -> list[str]:
    words: list[str] = []
    here = cwd
    for segment in _segments_of(_URL.sub(" ", command)):
        # `${HOME}` is read as `$HOME` first: the split below breaks words at `{` and `}`.
        tokens = [token for word in segment for token in _PATH_SPLIT.split(word.replace("${HOME}", "$HOME")) if token]
        tokens = [held.path(token) for token in tokens]
        if not tokens:
            continue
        base = here
        if tokens[0] == "cd":
            here = _resolve(here, _expand_home(tokens[1] if len(tokens) > 1 else "~", home))
        mutating = tokens[0] in _MUTATING
        if tokens[0] == "ln":
            checked = tokens[-1:]
        else:
            checked = [token for index, token in enumerate(tokens)
                       if index > 0 or (re.search(r"[/~]", token) and not _SYSTEM_PROGRAM.match(token))]
        for token in checked:
            expanded = _expand_home(token, home)
            if re.fullmatch(r"/+", expanded) and not mutating:
                continue
            if _DEVICES.match(expanded) or expanded.startswith("-"):
                continue
            top = _FROM_TOP.match(expanded)
            if top and not os.path.exists(top[0]):
                continue
            pathy = expanded.startswith(("/", ".")) or "/" in expanded or bool(_PATHY_NAME.search(expanded))
            if pathy:
                words.append(_resolve(base, expanded))
    # F2 #4: a home path kept in a variable (`X=$HOME/.netrc; cat $X`, `X="${HOME}/.netrc"`) is read like a `~` path;
    # the segments above drop assignment words.
    for match in _HOME_ASSIGN.finditer(command):
        words.append(os.path.normpath(_expand_home(match.group(1).replace("${HOME}", "$HOME"), home)))
    return words


_HOME_ASSIGN = re.compile(r"(?:^|[\s;&|(])[A-Za-z_]\w*=[\"']?((?:\$HOME|\$\{HOME\}|~)(?:/[^\s;&|()\"'`]*)?)")


_SHELL_TOKEN = re.compile(
    r"""'[^']*'|"(?:[^"\\`$]|\\[\s\S]|\$\{\w+\}|\$(?![({]))*"|\d?>&\d|&>|&&|\|\||\|&|\$\{\w+\}|\$(?![({'"])|<(?![<(])"""
    r"""|(?<=[^\s;&|])#|[^'"\\`(){}#$<]"""
)
_LOOK = re.compile(r"(?:/(?:usr/)?bin/)?(?:ls|cat|head|tail|wc|stat|du|grep)(?=\s|$)")
_LEAD = re.compile(r"^\s*(?:(?:command|builtin)\s+(?:-\w+\s+)*|\w+\+?=\S*\s+)*")
_CHANGES_SHELL = re.compile(
    r"(?:\S*[\0$]|\w*aliases\[|functions\[|(?:alias|hash|enable|autoload|eval|source|exec|trap|function|coproc|declare|typeset"
    r"|local|for|while|until|if|case|select|repeat|do|then|else|elif|fi|done|esac|time|!|\.)(?=\s|$))"
)
_TO_NULL = re.compile(r"[\d&]?>>?\s*/dev/null(?![^\s|])")
_NAMES_GO_ON = re.compile(r"\$_(?!\w)|\$\{_\}|(?<![$\w{])(?:PATH\b|path\+?=)")


def _only_looks(bare: str) -> bool:
    return not re.search(r"[<>]", _TO_NULL.sub("", bare)) and all(_LOOK.match(part.strip()) for part in bare.split("|"))


def _without_looks(command: str) -> str:
    """The command with every statement that only looks (``ls ~/notes``, ``cat a.md | head``) made a no-op: beside a step
    that may write, what it names is still not written. Unchanged when a later step could take the names up (a
    substitution, a group, a loop, a here-doc, ``$_``) or when ``ls`` may mean something else by then."""
    if _NAMES_GO_ON.search(command):
        return command
    kept: list[str] = []
    text = bare = ""
    at = 0
    while at <= len(command):
        found = _SHELL_TOKEN.match(command, at)
        if found is None and at < len(command):
            return command
        token = found.group() if found else ""
        # A line that ends in a pipe goes on in the next one.
        if token in ("", "&&", "||", ";", "&") or (token == "\n" and not bare.rstrip().endswith("|")):
            if _CHANGES_SHELL.match(_LEAD.sub("", bare)):
                return command
            kept += [" : " if _only_looks(bare) else text, token]
            text = bare = ""
        else:
            text += token
            if token[0] in "'\"":
                bare += "\0"  # one mark, so an operator inside quotes is text
            elif re.fullmatch(r"\d?>&\d", token):
                bare += " "
            else:
                bare += "|" if token == "|&" else token
        at += len(token) or 1
    return "".join(kept)


_INLINE_CODE = re.compile(
    r"""((?:^|[\s;&|(])(?:\S*/)?(?:python[\d.]*|node|nodejs|deno|bun|ruby|perl|php|osascript|lua)(?:\s+[^\s;&|'"]+){0,8}?"""
    r"""\s+(?:-[A-Za-z]*[cepr]|--eval|--print|eval)[\s=]*\$?)('[^']*'|"(?:[^"\\]|\\[\s\S])*")"""
)
_CODE_NAME = re.compile(r"""(^|[\n;(|&`'"{])([ \t]*[A-Za-z_]\w*\+?)=(?!=)""")


def _with_code_names(command: str) -> str:
    """The command with each name a script sets apart from its value. `_path_words` drops a leading ``NAME=value`` as the
    shell's own, and a script handed to an interpreter may keep a path in one (``p='/x/a.md'``)."""
    def apart(script: str) -> str:
        return _CODE_NAME.sub(r"\1\2 = ", script)

    text = _INLINE_CODE.sub(lambda found: found[1] + apart(found[2]), command)
    for feeder, body in _split_heredocs(text)[1]:
        if feeder == "code" and "=" in body:
            text = text.replace(body, apart(body))
    return text


def denied_unread(
    command: str, cwd: str, *, secret: Callable[[str], bool], writable: Callable[[str], bool],
    protected: Callable[[str], bool], home: str | None = None,
) -> str | None:
    """Rules (b) and (c) for a command the classifier cannot read: every path-like word is checked for secrets, and in a
    command that can write, a word inside ``.git`` or the state folder, or outside the writable roots, refuses it."""
    command = _plain.drives_spelled(command)
    held, home = _plain.HeldFolders(cwd), _plain.placed(home or os.path.expanduser("~"))
    read = _without_path_line(held.hold(_with_code_names(command)))
    paths = _path_words(read, cwd, home, held)
    if any(secret(path) for path in paths):
        return RULE["secret"]
    if not _can_write(command):
        return None
    targets = _path_words(_without_looks(read), cwd, home, held)
    if any(protected(path) for path in targets):
        return RULE["protected"]
    if any(not writable(path) for path in targets):
        return RULE["outside"]
    return None


def left_folder_rule(
    command: str, cwd: str, *, writable: Callable[[str], bool], protected: Callable[[str], bool], home: str | None = None,
) -> str | None:
    """Rule (c) for a command whose `cd` may not have run (`cd nope && make; cd ..; rm -rf other`): refused when it can
    write and one of the folders it may then stand in is not the run's to write."""
    entered = _plain.folders_entered(command, cwd, home or os.path.expanduser("~"), _can_write)
    if not entered or not _can_write(command):
        return None
    if any(protected(folder) for folder in entered):
        return RULE["protected"]
    return None if all(writable(folder) for folder in entered) else RULE["outside"]


_OPEN_STATE_FOLDERS = frozenset({"scratch", "evidence", "drafts"})


def inside_protected(path: str | Path) -> bool:
    """``.git`` anywhere, and the state folder (``.hermes/lithermes``) except its scratch, drafts and evidence folders and
    the evidence folder of each run."""
    parts = [part for part in re.split(r"[\\/]", str(path))]
    if ".git" in parts:
        return True
    for at in range(len(parts) - 1, 0, -1):
        if parts[at] == "lithermes" and parts[at - 1] == ".hermes":
            rest = parts[at + 1:]
            if rest and rest[0] in _OPEN_STATE_FOLDERS:
                return False
            if len(rest) >= 3 and rest[0] == "runs" and rest[2] == "evidence":
                return False
            return True
    return False


def covers(root: str | Path, path: str | Path) -> bool:
    root, path = str(root), str(path)
    try:
        relative = os.path.relpath(path, root)
    except ValueError:
        return False
    return relative == "." or not (relative == ".." or relative.startswith(".." + os.sep) or os.path.isabs(relative))


def _real(path: str | Path) -> str:
    try:
        return os.path.realpath(path)
    except (OSError, ValueError):
        return os.path.normpath(str(path))


def writable_check(projects: list[str | Path], extra: list[str | Path] = ()) -> Callable[[str], bool]:
    """Where a zero-touch call may write: the project, the roots the user granted, and the system temp folders,
    except the siblings of a project that itself sits in one."""
    roots = [_real(item) for item in [*projects, *extra]]
    project_roots = [_real(item) for item in projects]
    temps = [_real(item) for item in (tempfile.gettempdir(), "/tmp", "/var/tmp")]

    def writable(path: str) -> bool:
        target = _real(path)
        if any(covers(root, target) for root in roots):
            return True
        return any(covers(temp, target) for temp in temps) and not any(
            covers(os.path.dirname(project), target) and not covers(project, target) for project in project_roots
        )

    return writable


# --- hidden shell bodies, launchers and scripts the run wrote ----------------------------------------------
#
# The text rules above judge the words a command line spells out. The checks below read the command the way the shell
# does: quotes, ANSI-C `$'..'` words, adjacent pieces and backslash escapes are resolved first, then every segment is
# peeled down to the program that really runs, and what that program carries is judged: a shell body (`bash -c`,
# `eval`, `env -S`, `flock -c`, `su -c`, a here-string, a pipe or a file on its input), a launcher, a setting that
# names a program, a script or makefile or package script the run wrote after its snapshot, a file written and run in
# the same line, `alias`, `trap`, git verbs that run or send, publishers, outward `gh` calls, recursive deletes
# outside the project, and secrets printed or sent from any of those. Anything the reader cannot resolve (an
# expansion where a program or script belongs, a wrapper flag it does not know, quotes that do not pair) is refused
# as unresolved, never allowed. Known limits: a script the run wrote can still read a secret in its own text; code
# a script imports, programs the run compiled and workspace packages' scripts are not followed.


@dataclass
class _Word:
    text: str  # the word as the program receives it: quotes, escapes and ANSI-C text resolved
    raw: str  # the source text of the word
    expands: bool = False  # `$name`, `${..}`, `$(..)`, backticks, `<(..)` or a brace list outside single quotes
    names: tuple = ()  # the variables it names
    subs: tuple = ()  # the command substitutions it holds
    glob: bool = False  # an unquoted `*`, `?` or `[`
    qualifier: str | None = None  # a zsh glob qualifier group glued to a pattern, `(..)`
    indirect: bool = False  # `${!name}`, `${(P)name}`, `${name@P}`, `${~name}`, `${(e)name}`


@dataclass
class _Seg:
    words: list
    redirs: list  # (operator, word or None)
    before: str = ""
    after: str = ""


_ANSI_SIMPLE = {"a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\v", "\\": "\\", "'": "'", '"': '"', "?": "?"}
_REDIR_AT = re.compile(r"(?:\d+|&)?(?:<<<|<<-?|>>|>&|<&|<>|>\||[<>])|&>>?")
_NAME_AT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|[0-9@*#?$!-]")
_SAFE_VARS = frozenset({"HOME", "PATH", "PWD", "USER", "SHELL", "TMPDIR", "LANG", "TERM", "NODE_ENV", "CI", "OLDPWD", "?", "$", "#"})
_SECRET_NAME = re.compile(r"TOKEN|SECRET|KEY|PASSWORD|PASS|AUTH|CREDENTIAL", re.IGNORECASE)


def _decode_ansi_c(body: str) -> str:
    """The text of a bash `$'..'` word; bash ends the string at a NUL."""
    out: list[str] = []
    at = 0
    while at < len(body):
        char = body[at]
        if char != "\\" or at + 1 >= len(body):
            out.append(char)
            at += 1
            continue
        nxt = body[at + 1]
        at += 2
        if nxt in _ANSI_SIMPLE:
            out.append(_ANSI_SIMPLE[nxt])
        elif nxt == "x" and re.match(r"[0-9A-Fa-f]", body[at:at + 1]):
            digits = re.match(r"[0-9A-Fa-f]{1,2}", body[at:]).group(0)
            out.append(chr(int(digits, 16)))
            at += len(digits)
        elif nxt in "01234567":
            digits = re.match(r"[0-7]{1,3}", body[at - 1:]).group(0)
            out.append(chr(int(digits, 8) & 0xFF))
            at += len(digits) - 1
        elif nxt in "uU" and re.match(r"[0-9A-Fa-f]", body[at:at + 1]):
            digits = re.match(r"[0-9A-Fa-f]{1,%d}" % (4 if nxt == "u" else 8), body[at:]).group(0)
            try:
                out.append(chr(int(digits, 16)))
            except (ValueError, OverflowError):
                pass
            at += len(digits)
        elif nxt == "c" and at < len(body):
            out.append(chr(ord(body[at]) & 0x1F))
            at += 1
        else:
            out.append("\\" + nxt)
    text = "".join(out)
    return text.split("\x00", 1)[0]


def _balanced(text: str, at: int, opener: str, closer: str) -> int:
    """The index just after the closer that matches the opener at ``text[at]``, or -1; quoted text is skipped."""
    depth, i = 0, at
    while i < len(text):
        char = text[i]
        if char == "\\":
            i += 2
            continue
        if char == "'":
            end = text.find("'", i + 1)
            if end < 0:
                return -1
            i = end + 1
            continue
        if char == '"':
            i += 1
            while i < len(text) and text[i] != '"':
                i += 2 if text[i] == "\\" else 1
            i += 1
            continue
        if char == opener:
            depth += 1
        elif char == closer:
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return -1


def _lex(text: str) -> list | None:
    """Tokens of a command line: ``("w", _Word)``, ``("op", operator)`` and ``("re", redirect)``. None when quotes do not pair."""
    tokens: list = []
    i, n = 0, len(text)
    while i < n:
        char = text[i]
        if char in " \t":
            i += 1
            continue
        if char == "\\" and text[i + 1:i + 2] == "\n":
            i += 2
            continue
        if char == "\n":
            tokens.append(("op", "\n"))
            i += 1
            continue
        if char == "#" and (i == 0 or text[i - 1] in " \t\n;&|()"):
            while i < n and text[i] != "\n":
                i += 1
            continue
        redirect = _REDIR_AT.match(text, i)
        if redirect and not (text[redirect.end():redirect.end() + 1] == "(" and redirect.group(0) in {"<", ">"}):
            tokens.append(("re", redirect.group(0)))
            i = redirect.end()
            continue
        for op in ("&&", "||", "|&", ";;", ";", "|", "&", "(", ")"):
            if text.startswith(op, i):
                tokens.append(("op", op))
                i += len(op)
                break
        else:
            parsed = _lex_word(text, i)
            if parsed is None:
                return None
            word, i = parsed
            tokens.append(("w", word))
    return tokens


def _lex_word(text: str, start: int) -> tuple[_Word, int] | None:
    n = len(text)
    i = start
    out: list[str] = []
    names: list[str] = []
    subs: list[str] = []
    expands = glob = indirect = False
    qualifier: str | None = None

    def variable(at: int) -> int:
        """Handle a `$` outside single quotes at ``text[at]``; returns the index after the expansion."""
        nonlocal expands, indirect
        nxt = text[at + 1:at + 2]
        if nxt == "(":
            end = _balanced(text, at + 1, "(", ")")
            if end < 0:
                raise ValueError
            body = text[at + 2:end - 1]
            subs.append(body[1:-1] if body.startswith("(") and body.endswith(")") else body)
            expands = True
            out.append(text[at:end])
            return end
        if nxt == "{":
            end = _balanced(text, at + 1, "{", "}")
            if end < 0:
                raise ValueError
            inner = text[at + 2:end - 1]
            expands = True
            if inner.startswith(("!", "(", "~")) or "@P" in inner or inner.endswith("@P"):
                indirect = True
            found = _NAME_AT.search(inner.lstrip("!(~)"))
            if found:
                names.append(found.group(0))
            out.append(text[at:end])
            return end
        found = _NAME_AT.match(text, at + 1)
        if found:
            expands = True
            names.append(found.group(0))
            out.append(text[at:found.end()])
            return found.end()
        out.append("$")
        return at + 1

    try:
        while i < n:
            char = text[i]
            if char in "<>" and text[i + 1:i + 2] == "(":
                end = _balanced(text, i + 1, "(", ")")
                if end < 0:
                    return None
                subs.append(text[i + 2:end - 1])
                expands = True
                out.append(text[i:end])
                i = end
                continue
            if char in " \t\n;&|<>)":
                break
            if char == "(":
                if out and glob and out[-1][-1:] in {"*", "?", "]"}:
                    end = _balanced(text, i, "(", ")")
                    if end < 0:
                        return None
                    qualifier = text[i + 1:end - 1]
                    out.append(text[i:end])
                    i = end
                    continue
                break
            if char == "\\":
                if i + 1 >= n:
                    i += 1  # a backslash at the very end joins the next line, which is nothing
                    continue
                if text[i + 1] == "\n":
                    i += 2
                    continue
                out.append(text[i + 1])
                i += 2
                continue
            if char == "'":
                end = text.find("'", i + 1)
                if end < 0:
                    return None
                out.append(text[i + 1:end])
                i = end + 1
                continue
            if char == '"':
                i += 1
                while True:
                    if i >= n:
                        return None
                    c = text[i]
                    if c == '"':
                        i += 1
                        break
                    if c == "\\" and i + 1 < n:
                        if text[i + 1] in '"\\$`':
                            out.append(text[i + 1])
                        elif text[i + 1] == "\n":
                            pass
                        else:
                            out.append("\\" + text[i + 1])
                        i += 2
                        continue
                    if c == "$":
                        i = variable(i)
                        continue
                    if c == "`":
                        end = text.find("`", i + 1)
                        if end < 0:
                            return None
                        subs.append(text[i + 1:end])
                        expands = True
                        out.append(text[i:end + 1])
                        i = end + 1
                        continue
                    out.append(c)
                    i += 1
                continue
            if char == "$":
                if text[i + 1:i + 2] == "'":
                    end = i + 2
                    while end < n and text[end] != "'":
                        end += 2 if text[end] == "\\" else 1
                    if end >= n:
                        return None
                    out.append(_decode_ansi_c(text[i + 2:end]))
                    i = end + 1
                    continue
                if text[i + 1:i + 2] == '"':
                    i += 1
                    continue
                i = variable(i)
                continue
            if char == "`":
                end = text.find("`", i + 1)
                if end < 0:
                    return None
                subs.append(text[i + 1:end])
                expands = True
                out.append(text[i:end + 1])
                i = end + 1
                continue
            if char == "{" and i + 1 < n and text[i + 1] not in " \t\n":
                end = _balanced(text, i, "{", "}")
                if end > 0 and not re.search(r"[\s]", text[i:end]) and (re.search(r",", text[i:end]) or ".." in text[i:end]):
                    expands = True
                    names.append("{}")
            if char in "*?[":
                glob = True
            out.append(char)
            i += 1
    except ValueError:
        return None
    if i == start:
        return None
    joined = "".join(out)
    if joined in {"[", "[[", "]", "]]"}:
        glob = False  # the test command and its closer, not a pattern
    return _Word(joined, text[start:i], expands, tuple(names), tuple(subs), glob, qualifier, indirect), i


def _segments(tokens: list) -> list[_Seg]:
    segs: list[_Seg] = []
    words: list = []
    redirs: list = []
    pending: str | None = None
    prev = ""

    def close(after: str) -> None:
        nonlocal words, redirs, prev
        if words or redirs:
            segs.append(_Seg(words, redirs, prev, after))
        words, redirs, prev = [], [], after

    for kind, value in tokens:
        if kind == "w":
            if pending is not None:
                redirs.append((pending, value))
                pending = None
            else:
                words.append(value)
        elif kind == "re":
            if pending is not None:
                redirs.append((pending, None))
            pending = value
        else:
            if pending is not None:
                redirs.append((pending, None))
                pending = None
            close(value)
    if pending is not None:
        redirs.append((pending, None))
    close("")
    return segs


def _base(text: str) -> str:
    return text.split("/")[-1]


@dataclass
class _Ctx:
    cwd: Path | None
    root: Path | None = None
    alternate: bool = False  # the folder is where the session's shell may stand after an earlier `cd`, not where this call starts
    start_ms: float | None = None
    roots: tuple = ()  # folders a recursive delete may touch: the project and the granted roots
    files: bool = True  # read scripts, makefiles and package.json; off for the credential-only pass
    only_secret: bool = False
    path_check: Callable[[str], str | None] | None = None
    writes: dict = field(default_factory=dict)
    home: str = ""
    stack: list = field(default_factory=list)
    fds: dict = field(default_factory=dict)  # fd number -> word it was opened from in this command (`3<file`)
    script_bytes: int = 0  # script text read for this one call, capped by _MAX_CALL_SCRIPT_BYTES
    renamed: list = field(default_factory=list)  # (new path, old path) of what `ln` names and of folders `cp` and `mv` place, oldest first

    def copy(self) -> "_Ctx":
        return _Ctx(self.cwd, self.root, self.alternate, self.start_ms, self.roots, self.files, self.only_secret, self.path_check, self.writes, self.home, list(self.stack), dict(self.fds), self.script_bytes, self.renamed)


_MAX_DEPTH = 6
_MAX_SCRIPT_BYTES = 1024 * 1024
_MAX_CALL_SCRIPT_BYTES = 800_000
_ASSIGN_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\+?=")
_SHELL_NAMES = frozenset({"sh", "bash", "zsh", "dash", "ksh", "ash", "fish", "csh", "tcsh", "rbash"})
_SHELL_VALUE_FLAGS = frozenset({"-O", "+O", "-o", "+o", "--rcfile", "--init-file"})
_SHELL_LONG = frozenset({"--norc", "--noprofile", "--posix", "--login", "--restricted", "--verbose", "--debug", "--noediting", "--version", "--help", "--rcfile", "--init-file"})
_PY_NAME = re.compile(r"python[\d.]*|pypy[\d.]*")
_NODE_NAMES = frozenset({"node", "nodejs", "tsx", "ts-node", "bun", "deno"})
_OTHER_RUNNERS = frozenset({"perl", "ruby", "php", "lua", "luajit", "Rscript", "osascript", "swift", "awk", "gawk", "mawk", "nawk", "java"})
_PRELOAD_FLAGS = frozenset({"-r", "--require", "--import", "--loader", "--experimental-loader", "--preload"})
_NODE_BOOL = re.compile(
    r"--(?:no-[\w-]+|trace-[\w-]+|enable-[\w-]+|harmony[\w-]*|use-strict|expose-gc|throw-deprecation|pending-deprecation|test|watch|"
    r"abort-on-uncaught-exception|preserve-symlinks|preserve-symlinks-main|stack-trace-limit=\d+|max-[\w-]+=\d+|"
    r"unhandled-rejections=\w+|input-type=[\w-]+|title=[\w.-]+|experimental-(?!loader)[\w-]+|env-file=[\w./-]+|"
    r"conditions=[\w.:-]+|inspect(?:-brk)?(?:=[\w.:]+)?|es-module-specifier-resolution=\w+|watch-path=[\w./-]+|"
    r"test-[\w-]+(?:=[\w./*-]+)?|disable-[\w-]+|allow-[\w-]+|permission|silent|bun|smol|hot|watch|inspect-wait|prefer-offline|elide-lines=\d+)"
)
_PY_BOOL = re.compile(r"-[BbdEiIOPqRsSuvx]+|--version|--help|-V|-h|-VV")
_PY_VALUE = frozenset({"-W", "-X", "-Q"})

_PROGRAM_VARS = re.compile(
    r"^(?:GIT_SSH|GIT_SSH_COMMAND|GIT_EXTERNAL_DIFF|GIT_ASKPASS|SSH_ASKPASS|GIT_PROXY_COMMAND|GIT_EXEC_PATH|GIT_CONFIG_PARAMETERS|"
    r"GIT_CONFIG_COUNT|GIT_CONFIG_KEY_\d+|GIT_CONFIG_VALUE_\d+|GIT_CONFIG|GIT_CONFIG_GLOBAL|GIT_CONFIG_SYSTEM|GIT_TEMPLATE_DIR|GIT_DIR|"
    r"GIT_COMMON_DIR|LESSOPEN|LESSCLOSE|PROMPT_COMMAND|ENV|ZDOTDIR|NODE_PATH|PERL5LIB|PERLLIB|RUBYLIB|"
    r"PYTHONSTARTUP|PYTHONHOME|LD_PRELOAD|LD_LIBRARY_PATH|DYLD_INSERT_LIBRARIES|DYLD_LIBRARY_PATH|DYLD_FRAMEWORK_PATH|RUBYOPT|PERL5OPT|BASH_ENV|"
    r"BUN_CONFIG_\w+|NPM_CONFIG_USERCONFIG)$"
    r"|^npm_config_(?:script[-_]shell|shell|editor|git|node[-_]options|userconfig|globalconfig|browser|viewer|call|onload[-_]script|init[-_]module)$",
    re.IGNORECASE,
)
_VIEWER_VARS = frozenset({"PAGER", "GIT_PAGER", "MANPAGER", "GIT_EDITOR", "GIT_SEQUENCE_EDITOR", "EDITOR", "VISUAL"})
_PLAIN_VIEWER = re.compile(r"^(?:(?:cat|less|more|true|:)(?:\s+-[\w-]+)*)?$")
_NODE_LOADER_WORD = re.compile(r"^(?:-r|--require|--import|--loader|--experimental-loader|--preload)(?:=|$)")
_MANAGER_CONFIGS = frozenset({".npmrc", ".yarnrc", ".yarnrc.yml", ".pnpmfile.cjs", "bunfig.toml"})
_NPM_PROGRAM_FLAG = re.compile(r"^--(?:script-shell|shell|editor|git|node-options|userconfig|globalconfig|browser|viewer|onload-script|init-module)(?:=|$)")
_SECRET_FILE = re.compile(
    r"(?:^|/)(?:\.env(?:\.[\w.-]*)?|id_[a-z0-9]+(?:\.pub)?|[^/]*\.(?:pem|key|p12|pfx|keystore|jks)|\.netrc|\.npmrc|\.pypirc|\.git-credentials|\.?credentials(?:\.json)?)$"
    r"|(?:^|/)\.(?:ssh|aws|gnupg|kube|docker)/|(?:^|/)\.config/gh/|(?:^|/)Library/Keychains/|^/proc/(?:self|thread-self|\d+)/environ$",
    re.IGNORECASE,
)
_SECRET_SAMPLES = (".env", ".env.local", ".envrc", "id_rsa", "id_ed25519", "server.pem", "private.key", "prod.env", "secrets.env", ".netrc", ".npmrc", ".pypirc", ".git-credentials", "credentials.json")
_GLOB_READERS = frozenset({"cat", "head", "tail", "less", "more", "cp", "ln", "mv", "curl", "scp", "rsync", "base64", "xxd", "od", "strings", "tar", "zip"})
_SECRET_PRINTERS = frozenset({"echo", "printf", "print", "cat", "tee", "logger", "curl", "wget", "http", "https", "xh", "xhs", "nc", "ncat", "netcat", "socat", "telnet"})
_PATH_READERS = frozenset({
    "cat", "head", "tail", "less", "more", "bat", "nl", "tac", "base64", "xxd", "od", "hexdump", "strings", "grep", "egrep", "fgrep",
    "rg", "ag", "sed", "awk", "cut", "sort", "uniq", "jq", "yq", "diff", "cmp", "comm", "cp", "mv", "ln", "install", "rsync", "tar",
    "zip", "curl", "wget", "scp", "ditto", "wc", "file", "stat", "open", "source", ".", "nc", "ncat", "socat",
})
_PATTERN_FIRST = frozenset({"grep", "egrep", "fgrep", "rg", "ag", "sed", "awk", "jq", "yq"})
_SUBCOMMAND_PROGRAMS = frozenset({"git", "gh", "npm", "pnpm", "yarn", "bun", "docker", "podman", "kubectl", "cargo", "helm", "gem", "uv", "poetry", "twine"})
_PUBLISHERS = frozenset({
    "docker push", "podman push", "helm push", "deno publish", "jsr publish", "uv publish", "poetry publish", "hatch publish",
    "flit publish", "gem push", "vsce publish", "ovsx publish", "lerna publish", "lerna version",
})
_REMOTE_OPERAND = re.compile(r"^(?:[\w.-]+@)?[\w.-]+:(?!//)|^\w+:\/\/")
_CRED_SECURITY = re.compile(r"find-(?:generic|internet)-password|dump-keychain|export|find-key")
_JQ_ENV = re.compile(r"\$ENV|\$__loc__|(?<![.\w\"'])(?:env|input_filename|halt_error)\b(?!\s*:)")
_CODE_SECRET_ENV = re.compile(
    r"os\.environ(?:\.get)?\s*[\[(]\s*[\"']([^\"']+)[\"']|os\.getenv\s*\(\s*[\"']([^\"']+)[\"']|process\.env\.([A-Za-z_]\w*)|"
    r"process\.env\[\s*[\"']([^\"']+)[\"']|ENV\[\s*[\"']([^\"']+)[\"']|\$ENV\{\s*[\"']?(\w+)|\bgetenv\s*\(\s*[\"']([^\"']+)[\"']"
)
_CODE_STRING = re.compile(r"\"((?:[^\"\\\n]|\\.)*)\"|'((?:[^'\\\n]|\\.)*)'")
_CODE_TREE_DELETE = re.compile(r"\b(?:rmtree|rmSync|rmdirSync|removedirs|remove_dir_all|rm_rf|rm_r|rimraf)\b|\bfsp?(?:\.promises)?\.rm\s*\(")
_CRED_IN_CODE = re.compile(
    r"\bprintenv\b|\bgh\s+auth\s+(?:token\b|status\b[^\"'\n]*(?:\s-t\b|--show-token))|\bgit\b[^\"'\n|;]*?\s(?:credential\b|var\s+-l\b|config\s+(?:-l|--list)\b)"
    r"|\bsecurity\s+(?:find-\w+-password|dump-keychain)|\blaunchctl\s+getenv\b|\bgcloud\s+auth\s+print-\w*token"
)
_TRAP_SPECS = frozenset({"EXIT", "ERR", "DEBUG", "RETURN", "0", "INT", "TERM", "HUP"})


def _is_assign(word: _Word) -> bool:
    return bool(_ASSIGN_WORD.match(word.raw))


def _name_of(word: _Word) -> str:
    return re.split(r"\+?=", word.raw, maxsplit=1)[0]


def _value_of(word: _Word) -> str:
    """The value of a `NAME=value` word, quotes resolved."""
    text = word.text
    at = text.find("=")
    return text[at + 1:] if at >= 0 else ""


def _flag(word: str) -> bool:
    return word.startswith("-") and len(word) > 1


# --- wrappers: what runs after `nice`, `env`, `timeout`, `xargs` and the like ------------------------------

# name -> (flags that take a separate value, unknown flags are unresolved, operands to skip before the command)
_WRAP: dict[str, tuple[frozenset, bool, int]] = {
    "nice": (frozenset({"-n", "--adjustment"}), True, 0),
    "nohup": (frozenset(), False, 0),
    "time": (frozenset({"-f", "--format", "-o", "--output"}), False, 0),
    "command": (frozenset(), False, 0),
    "builtin": (frozenset(), False, 0),
    "exec": (frozenset({"-a"}), False, 0),
    "setsid": (frozenset(), False, 0),
    "timeout": (frozenset({"-k", "--kill-after", "-s", "--signal"}), True, 1),
    "gtimeout": (frozenset({"-k", "--kill-after", "-s", "--signal"}), True, 1),
    "stdbuf": (frozenset({"-i", "-o", "-e"}), False, 0),
    "ionice": (frozenset({"-c", "-n", "-p", "-P", "-u"}), False, 0),
    "caffeinate": (frozenset({"-t", "-w"}), False, 0),
    "arch": (frozenset({"-arch"}), False, 0),
    "xcrun": (frozenset({"--sdk", "--toolchain", "-sdk", "-toolchain"}), False, 0),
    "sandbox-exec": (frozenset({"-f", "-p", "-n", "-D"}), False, 0),
    "unbuffer": (frozenset({"-p"}), False, 0),
    "coproc": (frozenset(), False, 0),
    "busybox": (frozenset(), False, 0),
    "xargs": (frozenset({"-I", "-J", "-L", "-n", "-P", "-s", "-E", "-R", "-S", "-d", "-a"}), True, 0),
}
_NICE_BOOL = re.compile(r"-\d+|--help|--version")
_TIMEOUT_BOOL = re.compile(r"--(?:foreground|preserve-status|verbose|help|version)|-v")
_XARGS_BOOL = re.compile(r"-[0oprtx]+|--(?:null|no-run-if-empty|verbose|interactive|open-tty|exit|show-limits|help|version)")
_ENV_BOOL = re.compile(r"-[i0v]+|--(?:ignore-environment|null|debug|help|version)")
_ENV_VALUE = {"u": 1, "C": 1, "P": 1, "S": 1}
_FLOCK_BOOL = re.compile(r"-[sxunoFv]+|--(?:shared|exclusive|unlock|nonblock|nb|no-fork|close|verbose|help|version)")


def _peel(words: list) -> tuple[list, list, str | None]:
    """(assignment words, the command words that really run, a rule when a wrapper's flags cannot be read)."""
    assigns: list = []
    rest = list(words)
    for _ in range(40):
        while rest and not rest[0].expands and rest[0].text in _KEYWORDS | {"{", "}", "!"}:
            rest.pop(0)
        while rest and _is_assign(rest[0]):
            assigns.append(rest.pop(0))
        if not rest:
            return assigns, [], None
        head = rest[0]
        if head.expands or head.glob or head.qualifier is not None:
            return assigns, rest, None
        name = _base(head.text)
        if name in {"sudo", "doas"}:
            return assigns, [], RULE["sudo"]
        if name == "env":
            outcome = _peel_env(rest[1:], assigns)
            if isinstance(outcome, str):
                return assigns, [], outcome
            rest = outcome
            continue
        if name == "flock":
            outcome = _peel_flock(rest[1:])
            if isinstance(outcome, str):
                return assigns, [], outcome
            rest = outcome
            continue
        if name == "script":
            args = rest[1:]
            at = 0
            while at < len(args) and _flag(args[at].text):
                if args[at].text in {"-c", "--command"} and at + 1 < len(args):
                    rest = [_Word("sh", "sh"), _Word("-c", "-c"), args[at + 1]]
                    break
                at += 2 if args[at].text in {"-F", "-t"} else 1
            else:
                rest = args[at + 1:]  # the typescript file, then the command
            continue
        spec = _WRAP.get(name)
        if spec is None:
            return assigns, rest, None
        values, strict, skip = spec
        at = 1
        while at < len(rest) and _flag(rest[at].text):
            flag = rest[at].text
            if flag == "--":
                at += 1
                break
            if name == "command" and flag in {"-v", "-V"}:
                return assigns, [], None
            if flag in values:
                at += 2
            elif "=" in flag or (len(flag) > 2 and flag[:2] in values and flag[1] != "-"):
                at += 1
            elif not strict or (
                (name == "nice" and _NICE_BOOL.fullmatch(flag)) or (name in {"timeout", "gtimeout"} and _TIMEOUT_BOOL.fullmatch(flag))
                or (name == "xargs" and _XARGS_BOOL.fullmatch(flag))
            ):
                at += 1
            else:
                return assigns, [], RULE["unresolved"]
        rest = rest[at + skip:]
    return assigns, [], RULE["unresolved"]


def _peel_env(args: list, assigns: list):
    """The words after `env`'s flags and assignments; a `-S` split string becomes a `sh -c` body. A rule string if unreadable."""
    at = 0
    split_text: str | None = None
    while at < len(args):
        word = args[at]
        text = word.text
        if _is_assign(word) or (_ASSIGN_WORD.match(word.raw) is None and "=" in text and not text.startswith("-")):
            assigns.append(word)
            at += 1
            continue
        if text == "-" or text == "--":
            at += 1
            continue
        if not _flag(text):
            break
        if text.startswith("--"):
            long = text.split("=", 1)[0]
            if long == "--split-string":
                if "=" in text:
                    split_text = text.split("=", 1)[1]
                    at += 1
                else:
                    if at + 1 >= len(args):
                        return RULE["unresolved"]
                    split_text = args[at + 1].text
                    at += 2
                break
            if long in {"--unset", "--chdir"}:
                at += 1 if "=" in text else 2
                continue
            if _ENV_BOOL.fullmatch(text):
                at += 1
                continue
            return RULE["unresolved"]
        cluster = text[1:]
        consumed_value = False
        for position, letter in enumerate(cluster):
            if letter in "i0v":
                continue
            if letter in _ENV_VALUE:
                attached = cluster[position + 1:]
                if letter == "S":
                    if attached:
                        split_text = attached
                        at += 1
                    elif at + 1 < len(args):
                        split_text = args[at + 1].text
                        at += 2
                    else:
                        return RULE["unresolved"]
                else:
                    at += 1 if attached else 2
                consumed_value = True
                break
            return RULE["unresolved"]
        if split_text is not None:
            break
        if not consumed_value:
            at += 1
    if split_text is not None:
        rest_words = args[at:]
        body = split_text.replace("\\_", " ")
        for word in rest_words:
            body += " " + (word.raw if word.expands or word.glob else shlex.quote(word.text))
        return [_Word("sh", "sh"), _Word("-c", "-c"), _Word(body, body)]
    return args[at:]


def _peel_flock(args: list):
    at = 0
    while at < len(args) and _flag(args[at].text):
        flag = args[at].text
        if flag in {"-c", "--command"} or flag.startswith("--command="):
            body = flag.split("=", 1)[1] if "=" in flag else (args[at + 1].text if at + 1 < len(args) else "")
            return [_Word("sh", "sh"), _Word("-c", "-c"), _Word(body, body)]
        if flag in {"-w", "-E", "--timeout", "--wait", "--conflict-exit-code"}:
            at += 2
        elif "=" in flag or _FLOCK_BOOL.fullmatch(flag):
            at += 1
        else:
            return RULE["unresolved"]
    at += 1  # the lock file or descriptor
    if at < len(args) and args[at].text in {"-c", "--command"} and at + 1 < len(args):
        body = args[at + 1].text
        return [_Word("sh", "sh"), _Word("-c", "-c"), _Word(body, body)]
    return args[at:]


# --- files the run wrote ---------------------------------------------------------------------------------


def _rpath(ctx: _Ctx, text: str) -> Path | None:
    if text == "~" or text.startswith("~/"):
        base = Path(ctx.home or os.path.expanduser("~"))
        return Path(os.path.normpath(str(base) + text[1:]))
    if text.startswith("~"):
        return None
    path = Path(_plain.drives_spelled(text))
    if path.is_absolute():
        return Path(os.path.normpath(path))
    if ctx.cwd is None:
        return None
    return Path(os.path.normpath(ctx.cwd / path))


def _regular_text(path: Path) -> tuple[str | None, bool]:
    """(text of a regular file up to 1 MB or None, whether it is a regular file). A FIFO or device is never read."""
    try:
        info = os.stat(path)
    except OSError:
        return None, False
    if not stat.S_ISREG(info.st_mode):
        return None, False
    try:
        with open(path, "rb") as handle:
            data = handle.read(_MAX_SCRIPT_BYTES)
    except OSError:
        return None, True
    if b"\x00" in data[:4096]:
        return None, True  # a compiled program is outside what this reads
    return data.decode("utf-8", "replace"), True


def _written_in_run(path: Path, ctx: _Ctx) -> bool:
    """True when the file's content or metadata changed at or after the run started (or when the start is unknown)."""
    try:
        info = os.stat(path)
    except OSError:
        return False
    if ctx.start_ms is None:
        return True
    return max(info.st_mtime, info.st_ctime) * 1000 >= ctx.start_ms


# A fresh checkout (a worktree the run made, say) gives tracked files a new time. A file whose exact bytes git already
# stored as an object before the run started is the project's own text, not a script this run wrote. The object store
# is read directly and no git runs, so no config, filter, pathspec, index flag or committer date the run could shape
# takes part. Only a loose object or pack index whose change time is older than the run counts (a process cannot set
# a change time back on the project's own disk), it must lie on the project's disk (a volume the run mounted could
# carry any time), and a loose object must inflate to bytes that hash to its own name. Any doubt counts as written.
_GIT_POINTER_BYTES = 4096
_MAX_LOOSE_OBJECT_BYTES = 8 * 1024 * 1024


def _object_store(file: str) -> tuple[str, str] | None:
    """(objects folder, "sha1" or "sha256") of the nearest repository above ``file``, or None."""
    at = os.path.dirname(file)
    while True:
        dot_git = os.path.join(at, ".git")
        try:
            info = os.lstat(dot_git)
        except OSError:
            info = None
        if info is not None:
            git_dir = dot_git
            try:
                if stat.S_ISREG(info.st_mode) and info.st_size <= _GIT_POINTER_BYTES:
                    with open(dot_git, encoding="utf-8") as handle:
                        found = re.search(r"^gitdir:[ \t]*(.+?)[ \t]*$", handle.read(), re.MULTILINE)
                    if not found:
                        return None
                    git_dir = os.path.normpath(os.path.join(at, found.group(1)))
                elif not stat.S_ISDIR(info.st_mode):
                    return None
            except (OSError, UnicodeDecodeError):
                return None
            common = git_dir
            try:
                with open(os.path.join(git_dir, "commondir"), encoding="utf-8") as handle:
                    common = os.path.normpath(os.path.join(git_dir, handle.read().strip()))
            except (OSError, UnicodeDecodeError):
                pass  # a main checkout has no commondir
            fmt = "sha1"
            try:
                with open(os.path.join(common, "config"), encoding="utf-8", errors="replace") as handle:
                    if re.search(r"^[ \t]*objectformat[ \t]*=[ \t]*sha256[ \t]*$", handle.read(), re.MULTILINE | re.IGNORECASE):
                        fmt = "sha256"
            except OSError:
                pass
            return os.path.join(common, "objects"), fmt
        parent = os.path.dirname(at)
        if parent == at:
            return None
        at = parent


def _old_object_file(path: str, start_ms: float, device: int) -> bool:
    try:
        info = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISREG(info.st_mode) and info.st_dev == device and info.st_ctime * 1000 < start_ms


def _loose_object_before(objects: str, fmt: str, oid: str, start_ms: float, device: int) -> bool:
    path = os.path.join(objects, oid[:2], oid[2:])
    if not _old_object_file(path, start_ms, device):
        return False
    try:
        if os.lstat(path).st_size > _MAX_LOOSE_OBJECT_BYTES:
            return False
        with open(path, "rb") as handle:
            packed = handle.read(_MAX_LOOSE_OBJECT_BYTES + 1)
        inflater = zlib.decompressobj()
        body = inflater.decompress(packed, _MAX_SCRIPT_BYTES + 64)
        if inflater.unconsumed_tail:
            return False
        return hashlib.new(fmt, body).hexdigest() == oid
    except (OSError, zlib.error, ValueError):
        return False


def _index_lists(path: str, want: bytes) -> bool:
    """True when the version-2 pack index at ``path`` (magic, version, 256-entry fan-out, sorted names) names ``want``."""
    try:
        with open(path, "rb") as handle:
            head = handle.read(8 + 1024)
            if len(head) != 8 + 1024 or head[:4] != b"\xfftOc" or int.from_bytes(head[4:8], "big") != 2:
                return False
            fan = lambda i: int.from_bytes(head[8 + i * 4 : 12 + i * 4], "big")  # noqa: E731
            low = fan(want[0] - 1) if want[0] else 0
            high = fan(want[0])
            while low < high:
                middle = (low + high) // 2
                handle.seek(len(head) + middle * len(want))
                name = handle.read(len(want))
                if len(name) != len(want):
                    return False
                if name == want:
                    return True
                if name < want:
                    low = middle + 1
                else:
                    high = middle
    except OSError:
        return False
    return False


def _packed_before(objects: str, oid: str, start_ms: float, device: int) -> bool:
    pack = os.path.join(objects, "pack")
    try:
        names = os.listdir(pack)
    except OSError:
        return False
    want = bytes.fromhex(oid)
    return any(
        name.endswith(".idx") and _old_object_file(os.path.join(pack, name), start_ms, device) and _index_lists(os.path.join(pack, name), want)
        for name in names
    )


def _stored_before_run(path: Path, ctx: _Ctx) -> bool:
    """True when the file's exact bytes were a git object on the project's disk before the run started."""
    if ctx.root is None or ctx.start_ms is None:
        return False
    try:
        device = os.stat(ctx.root).st_dev
        real = os.path.realpath(path)
        if not stat.S_ISREG(os.stat(real).st_mode):
            return False
        with open(real, "rb") as handle:
            data = handle.read(_MAX_SCRIPT_BYTES + 1)
    except OSError:
        return False
    if len(data) > _MAX_SCRIPT_BYTES:
        return False
    store = _object_store(real)
    if store is None:
        return False
    objects, fmt = store
    oid = hashlib.new(fmt, b"blob %d\x00" % len(data) + data).hexdigest()
    return _loose_object_before(objects, fmt, oid, ctx.start_ms, device) or _packed_before(objects, oid, ctx.start_ms, device)


def _came_from(path: Path, ctx: _Ctx) -> Path:
    """Where the file at ``path`` comes from when this command made that path: the newest rename first, each at most once."""
    for made, source in reversed(ctx.renamed):
        if path == made or made in path.parents:
            path = source / path.relative_to(made)
    return path


def _file_state(word: _Word, ctx: _Ctx) -> tuple[str, Any, Path | None]:
    """How a file operand reads: ("skip", None, path) when the run did not write it or it does not exist,
    ("text", text, path) when its text is known and the run wrote it, ("unresolved", None, path) otherwise."""
    if word.expands or word.glob or word.qualifier is not None:
        return "unresolved", None, None
    path = _rpath(ctx, word.text)
    if path is None:
        return "unresolved", None, None
    path = _came_from(path, ctx)
    key = str(path)
    if key in ctx.writes:
        text = ctx.writes[key]
        if text is not None:
            ctx.script_bytes += len(text.encode("utf-8", "replace"))
            if ctx.script_bytes > _MAX_CALL_SCRIPT_BYTES:
                return "unresolved", None, path
        return ("text", text, path) if text is not None else ("unresolved", None, path)
    if not ctx.files:
        return "skip", None, path
    try:
        os.lstat(path)
    except OSError:
        return "skip", None, path
    if path.is_dir():
        return "skip", None, path
    try:
        ctx.script_bytes += min(os.lstat(path).st_size, _MAX_SCRIPT_BYTES)
    except OSError:
        pass
    if ctx.script_bytes > _MAX_CALL_SCRIPT_BYTES:
        return "unresolved", None, path
    text, regular = _regular_text(path)
    if not regular:
        return "unresolved", None, path
    if not _written_in_run(path, ctx) and not _written_in_run(Path(os.path.realpath(path)), ctx):
        return "skip", None, path
    if _stored_before_run(path, ctx):
        return "skip", None, path
    if text is None:
        return "skip", None, path
    return "text", text, path


def _kind_of(path: Path | None, text: str, default: str) -> str:
    """A script's language: its shebang first, then its name."""
    first = text.split("\n", 1)[0]
    if first.startswith("#!"):
        line = first.lower()
        if re.search(r"python|node|deno|bun|perl|ruby|php|lua", line):
            return "code"
        return "shell"
    if path is not None:
        suffix = path.suffix.lower()
        if suffix in {".py", ".js", ".mjs", ".cjs", ".ts", ".mts", ".rb", ".pl", ".php", ".lua", ".r"}:
            return "code"
        if suffix in {".sh", ".bash", ".zsh", ".command"}:
            return "shell"
    return default


def _judge_file_text(text: str, kind: str, ctx: _Ctx, depth: int, path: Path | None = None) -> str | None:
    if kind == "shell":
        return denied_by_text(text) or _judge_text(text, ctx, depth + 1)
    runner = _runner_for(kind, path, text)
    return _code_rules(text, ctx, depth, runner=runner, file=str(path) if path else None)


def _script_rule(word: _Word, kind: str, ctx: _Ctx, depth: int) -> str | None:
    """A script operand: refused when it cannot be resolved, or when the run wrote it and its text starts programs."""
    state, text, path = _file_state(word, ctx)
    if state == "unresolved":
        return RULE["unresolved"]
    if state == "skip" or text is None:
        return None
    return _judge_file_text(text, _kind_of(path, text, kind), ctx, depth, path)


# --- code the run carries or wrote ----------------------------------------------------------------------


def _explicit_path(text: str) -> bool:
    """A path that names its place whatever the folder is: absolute, home-relative or climbing out."""
    return text.startswith(("/", "~")) or ".." in text.split("/")


def _outside_roots(path: Path, ctx: _Ctx) -> bool:
    roots = [r for r in (ctx.root, *ctx.roots) if r]
    return not roots or not any(covers(root, path) or covers(_real(root), _real(path)) for root in roots)


def _secret_literal(text: str, ctx: _Ctx) -> bool:
    candidate = text.replace("~/", "/HOME/", 1) if text.startswith("~/") else text
    name = _base(candidate)
    if re.search(r"\.(?:example|sample|template|dist)$", name, re.IGNORECASE):
        return False
    return bool(_SECRET_FILE.search(candidate))


def _env_loads(name: str, value) -> bool:
    """Whether setting `name` to `value` makes a program load or run something else."""
    if re.fullmatch(r"env", name or "", re.IGNORECASE):
        return False
    if isinstance(value, str) and "$UNKNOWN" in value:
        if name in ("PATH", "NODE_OPTIONS"):
            return True
        return _assignment_rule(name, "", expands=True) is not None
    if name == "NODE_OPTIONS":
        return _assignment_rule(name, value if isinstance(value, str) else "", expands=not isinstance(value, str)) is not None
    if name == "PATH":
        return True
    return bool(_PROGRAM_VARS.match(name or ""))


_HOME_RC_NAMES = frozenset({".bashrc", ".bash_profile", ".bash_login", ".zshrc", ".zprofile", ".zshenv", ".zlogin", ".profile"})
_SECRET_DIRS = frozenset({".ssh", ".aws", ".gnupg", ".kube", ".docker"})


def _judge_start(command: str, ctx: _Ctx, depth: int) -> str | None:
    """One started program judged as if typed: the text rules, the path rules, and one more script level for a runner."""
    folder = None
    rest = command
    if command.startswith("cd "):
        first, _, tail = command.partition("\n")
        folder = first[3:].strip().strip('"')
        rest = tail
        joined = f"cd {folder} && {rest}"
    else:
        joined = command
    rule = _verb_in(rest) or denied_by_text(rest)
    if rule:
        return rule
    words = rest.split()
    first = words[0].rsplit("/", 1)[-1] if words else ""
    if first in {"curl", "wget", "scp", "rsync", "sftp"} and any("$UNKNOWN" in word for word in words):
        return RULE["forbidden"]
    if ctx.path_check is not None:
        rule = ctx.path_check(joined)
        if rule:
            return rule
    else:
        rule = denied_unread(
            rest, str(ctx.cwd),
            secret=lambda path: _secret_literal(path, ctx) or Path(path).name in _HOME_RC_NAMES or any(part in _SECRET_DIRS for part in Path(path).parts),
            writable=lambda path: ctx.root is None or not _outside_roots(Path(path), ctx), protected=inside_protected,
        )
        if rule:
            return rule
    if depth < _MAX_DEPTH and ctx.files:
        return _judge_text(joined, ctx, depth + 1)
    return None


def _runner_for(kind: str, path: Path | None, text: str) -> str | None:
    first = text.split("\n", 1)[0].lower()
    if "python" in first and first.startswith("#!"):
        return "python3"
    if any(word in first for word in ("node", "deno", "tsx", "ts-node", "bun")) and first.startswith("#!"):
        return "node"
    suffix = path.suffix.lower() if path else ""
    if suffix == ".py":
        return "python3"
    if suffix in {".js", ".mjs", ".cjs", ".ts", ".mts"}:
        return "node"
    if kind == "python":
        return "python3"
    if kind == "javascript":
        return "node"
    return None


def _code_rules(code: str, ctx: _Ctx, depth: int = 0, runner: str | None = None, file: str | None = None) -> str | None:
    """Rule (a)/(b)/(c) for interpreter code. A script the run wrote (``file``) is judged by the programs it starts, each
    as if typed, and one that cannot be read is refused. Code on the command line meets the text rules as well."""
    if file is not None and runner is not None:
        return _script_code_rule(code, ctx, depth, runner, file) or _code_credential_rule(code)
    rule = code_rule(code)
    if rule:
        return rule
    if file is not None and _LAUNCH.search(code):
        return RULE["written"]  # a script in a language the reader does not know starts something
    if runner is not None:
        if runner == "python3" and _plain.looks_up_hidden(code):
            return RULE["expanded"]
        for start_command in _starts_of(code, ctx, runner, None) or []:
            rule = _judge_start(start_command, ctx, depth)
            if rule:
                return rule
    rule = _code_credential_rule(code)
    if rule:
        return rule
    literals = [a or b for a, b in _CODE_STRING.findall(code)]
    if any(literal and _secret_literal(literal, ctx) for literal in literals):
        return RULE["secret"]
    if _CODE_TREE_DELETE.search(code):
        for literal in literals:
            if literal.startswith(("/", "~")) or ".." in literal.split("/"):
                path = _rpath(ctx, literal)
                if path is None or _outside_roots(path, ctx):
                    return RULE["outside"]
    return None


def _starts_of(code: str, ctx: _Ctx, runner: str, file: str | None) -> list[str] | None:
    return _started.started_commands(
        code, runner, file=file, cwd=str(ctx.cwd) if ctx.cwd else None, loads=_env_loads, secret=lambda path: _secret_literal(path, ctx),
    )


def _script_code_rule(code: str, ctx: _Ctx, depth: int, runner: str, file: str) -> str | None:
    if re.search(r"\b(?:print|console\.(?:log|error|warn)|puts|pp)\s*\(\s*(?:os\.environ|process\.env)(?!\s*(?:\.get\s*\(|\[|\.\w))", code):
        return RULE["secret"]
    started = None if runner == "python3" and _plain.looks_up_hidden(code) else _starts_of(code, ctx, runner, file)
    if started is None:
        return RULE["written"]
    return next((rule for rule in (_judge_start(command, ctx, depth) for command in started) if rule), None)


def _code_credential_rule(code: str) -> str | None:
    if _CRED_IN_CODE.search(code):
        return RULE["secret"]
    for found in _CODE_SECRET_ENV.finditer(code):
        name = next((group for group in found.groups() if group), "")
        if name and _SECRET_NAME.search(name):
            return RULE["secret"]
    return None


def _runner_name(name: str) -> str | None:
    """The language the started-commands reader knows a program by, or None."""
    return "python3" if _PY_NAME.fullmatch(name) else "node" if name in _NODE_NAMES else None


def _heredoc_runners(segs: list) -> list:
    """What runs each here-doc body of a command, in order: the language the reader knows, or None."""
    runners = []
    for seg in segs:
        names = [_runner_name(_base(word.text)) for word in seg.words]
        found = next((name for name in names if name), None)
        runners += [found for operator, _ in seg.redirs if re.fullmatch(r"\d*<<-?", operator)]
    return runners


def _body_rule(body: str, ctx: _Ctx, depth: int) -> str | None:
    """A shell body (`-c`, eval, env -S, here-string, trap, alias): text rules, the path rules, then its own segments."""
    rule = denied_by_text(body)
    if rule:
        return rule
    if ctx.path_check is not None:
        rule = ctx.path_check(body)
        if rule:
            return rule
    return _judge_text(body, ctx, depth + 1)


def _word_body(word: _Word) -> str | None:
    """The text of a word handed to a shell or interpreter as code; None when an expansion makes it unreadable."""
    if word.subs or (word.expands and not set(word.names) <= _SAFE_VARS) or word.indirect:
        return None
    return word.text


# --- the segment walk -------------------------------------------------------------------------------------


def _literal_args(words: list) -> list[str] | None:
    if any(word.expands or word.glob for word in words):
        return None
    return [word.text for word in words]


def _producer_text(prev: _Seg | None, ctx: _Ctx) -> str | None:
    """The text a literal producer (`echo`, `printf`, `cat file`) feeds the next step in a pipe; None when unknown."""
    if prev is None or prev.before in {"|", "|&"}:
        return None
    _, rest, problem = _peel(prev.words)
    if problem or not rest or rest[0].expands:
        return None
    name = _base(rest[0].text)
    args = _literal_args(rest[1:])
    if args is None:
        return None
    if name in {"echo", "printf"}:
        text = " ".join(arg for arg in args if not (name == "echo" and arg in {"-n", "-e", "-E"}))
        return _decode_ansi_c(text) if name == "printf" else text
    if name == "cat" and args and ctx.files:
        texts = []
        for arg in args:
            if _flag(arg):
                continue
            path = _rpath(ctx, arg)
            text, regular = _regular_text(path) if path else (None, False)
            if not regular or text is None:
                return None
            texts.append(text)
        return "\n".join(texts) if texts else None
    return None


def _stdin_text(seg: _Seg, prev: _Seg | None, ctx: _Ctx) -> tuple[str | None, bool]:
    """(the text on a step's standard input, whether it has any input to read). Text is None when unreadable."""
    for operator, target in seg.redirs:
        if operator.endswith("<<<") and target is not None:
            body = _word_body(target)
            return (body, True) if body is not None else (None, True)
        if operator in {"<", "0<"} and target is not None:
            if target.expands or target.glob:
                return None, True
            path = _rpath(ctx, target.text)
            text, regular = _regular_text(path) if path and ctx.files else (None, False)
            return (text, True) if regular and text is not None else (None, True)
        if re.fullmatch(r"\d*<<-?", operator):
            return "", True  # a here-doc body is judged with the bodies of the whole command
    if seg.before in {"|", "|&"}:
        return _producer_text(prev, ctx), True
    return "", False


def _stdin_rule(seg: _Seg, prev: _Seg | None, kind: str, ctx: _Ctx, depth: int) -> str | None:
    text, has_input = _stdin_text(seg, prev, ctx)
    if not has_input:
        return None
    if text is None:
        return RULE["unresolved"]
    if not text:
        return None
    runner = next((found for found in (_runner_name(_base(word.text)) for word in seg.words) if found), None)
    return _body_rule(text, ctx, depth) if kind == "shell" else _code_rules(text, ctx, depth, runner=runner)


def _secret_var_word(word: _Word) -> bool:
    return word.indirect or any(_SECRET_NAME.search(name) for name in word.names if name != "{}")


def _assignment_rule(name: str, value: str, expands: bool) -> str | None:
    name = name.rstrip("+")
    if _PROGRAM_VARS.match(name):
        if name.upper() == "NODE_OPTIONS":
            return None
        return RULE["preload"]
    if name in _VIEWER_VARS:
        return RULE["preload"] if expands or not _PLAIN_VIEWER.match(value.strip()) else None
    if name == "NODE_OPTIONS":
        tokens = value.split()
        for at, token in enumerate(tokens):
            if _NODE_LOADER_WORD.match(token):
                return RULE["preload"]
            attached = token.split("=", 1)[1] if "=" in token and token.startswith("--") else None
            bare = attached if attached is not None else (token if at > 0 and tokens[at - 1].startswith("-") and "=" not in tokens[at - 1] else None)
            if bare and ("/" in bare or re.search(r"\.(?:[cm]?js|mjs|ts)$", bare)):
                return RULE["preload"]
            if not token.startswith("-") and at == 0:
                return RULE["preload"]
        return RULE["preload"] if expands else None
    if name == "IFS" and value != "":
        return RULE["unresolved"]
    return None


def _path_assign_rule(value: str, ctx: _Ctx) -> str | None:
    """`PATH=` that puts a relative, empty or project folder first lets a file the run wrote stand in for a program."""
    for entry in value.split(":"):
        if entry in {"node_modules/.bin", "./node_modules/.bin"}:
            continue  # the package manager fills it, as with `$PWD/node_modules/.bin`
        if entry in {"", "."} or not entry.startswith(("/", "$", "~")):
            return RULE["preload"]
        if entry.startswith("/") and ctx.root is not None and covers(_real(ctx.root), _real(entry)):
            return RULE["preload"]
    return None


def _manager_name(name: str) -> bool:
    return name in {"npm", "pnpm", "yarn", "bun", "npx", "bunx", "pnpx", "corepack"}


def _writes_of(segs: list, bodies: list, ctx: _Ctx) -> int | None:
    """Note every file this command writes, with its text when the text is literal, into ``ctx.writes``."""
    here = ctx.cwd
    body_at = 0
    unknown_at: int | None = None
    for index, seg in enumerate(segs):
        local = ctx.copy()
        local.cwd = here
        _, rest, problem = _peel(seg.words)
        name = _base(rest[0].text) if rest and not problem else ""
        args = rest[1:] if rest else []
        literal = _literal_args(args)
        heredoc_body = None
        heredoc_feeder = None
        for operator, _target in seg.redirs:
            if re.fullmatch(r"\d*<<-?", operator) and body_at < len(bodies):
                heredoc_feeder, heredoc_body = bodies[body_at]
                body_at += 1
        if heredoc_feeder == "code" and heredoc_body is not None and re.search(r"open\([^)]*['\"][wax]|writeFile|appendFile|write_text|write_bytes|\.write\(", heredoc_body):
            assigns = {found.group(1): found.group(3) for found in re.finditer(r"(?m)^\s*(\w+)\s*=\s*(['\"])([^'\"]+)\2", heredoc_body)}
            found_targets = []
            for found in re.finditer(r"(?:open|writeFileSync|appendFileSync)\(\s*(?:(['\"])([^'\"]+)\1|(\w+))", heredoc_body):
                lit = found.group(2) or assigns.get(found.group(3) or "")
                if lit:
                    found_targets.append(lit)
            for found in re.finditer(r"Path\(\s*(?:(['\"])([^'\"]+)\1|(\w+))\s*\)\s*\.\s*write_(?:text|bytes)", heredoc_body):
                lit = found.group(2) or assigns.get(found.group(3) or "")
                if lit:
                    found_targets.append(lit)
            if found_targets:
                for lit in found_targets:
                    target_path = _rpath(local, lit)
                    if target_path is not None:
                        ctx.writes[str(target_path)] = None
            else:
                unknown_at = index if unknown_at is None else unknown_at
        text: str | None = None
        if heredoc_body is not None:
            text = heredoc_body
        else:
            for operator, target in seg.redirs:
                if operator.endswith("<<<") and target is not None and not target.expands:
                    text = target.text + "\n"
        if text is None and name in {"echo", "printf"} and literal is not None:
            text = " ".join(arg for arg in literal if not (name == "echo" and arg in {"-n", "-e", "-E"}))
            text = _decode_ansi_c(text) if name == "printf" else text
        if text is None and seg.before in {"|", "|&"} and index > 0 and name in {"tee", "cat"}:
            text = _producer_text(segs[index - 1], local)
        targets: list[tuple[Path, str | None]] = []
        for operator, target in seg.redirs:
            if re.fullmatch(r"(?:\d*|&)>{1,2}\|?", operator) and target is not None and not target.text.startswith("&") and not target.text.startswith("/dev/"):
                path = _rpath(local, target.text) if not (target.expands or target.glob) else None
                if path is None:
                    unknown_at = index if unknown_at is None else unknown_at
                else:
                    targets.append((path, text if name in {"echo", "printf", "cat", "tee"} or heredoc_body is not None else None))
        if name == "tee":
            for arg in args:
                if not _flag(arg.text):
                    path = _rpath(local, arg.text) if not (arg.expands or arg.glob) else None
                    if path is not None:
                        targets.append((path, text))
        elif name in {"cp", "mv", "install", "rsync", "ln", "ditto"} and literal is not None:
            operands = [arg for arg in literal if not _flag(arg)]
            into = next((literal[at + 1] for at, arg in enumerate(literal[:-1]) if re.fullmatch(r"-[A-Za-z]*t|--target-directory", arg)), None)
            if into is not None and into in operands:
                operands.remove(into)
                operands.append(into)
            elif name == "ln" and len(operands) == 1:
                operands.append(".")
            if len(operands) >= 2:
                destination = _rpath(local, operands[-1])
                symbolic = name == "ln" and any(re.fullmatch(r"-[A-Za-z]*s[A-Za-z]*|--symbolic", arg) for arg in literal)
                for source in operands[:-1]:
                    src = _rpath(local, source)
                    dest = destination
                    if dest is not None and (dest.is_dir() or len(operands) > 2):
                        dest = dest / _base(source)
                    if dest is None:
                        continue
                    if symbolic and src is not None and not Path(source).is_absolute():
                        src = Path(os.path.normpath(dest.parent / source))
                    if src is not None and str(src) not in ctx.writes and ctx.files and not os.path.lexists(src):
                        continue  # nothing to copy from here: the copy fails and writes nothing
                    if src is not None and (name == "ln" or src.is_dir()):
                        ctx.renamed.append((dest, src))
                        continue
                    content = ctx.writes.get(str(src)) if src is not None and str(src) in ctx.writes else (
                        _regular_text(src)[0] if src is not None and ctx.files else None
                    )
                    targets.append((dest, content))
        elif name in {"sed", "gsed", "perl", "awk", "gawk"} and literal is not None and any(
            re.match(r"^-[A-Za-z]*i", arg) or arg.startswith("--in-place") or arg == "inplace" for arg in literal
        ):
            for arg in literal:
                if not _flag(arg):
                    path = _rpath(local, arg)
                    if path is not None and os.path.splitext(arg)[1]:
                        targets.append((path, None))
        elif name in {"tar", "unzip", "7z", "7zz", "bsdtar", "jar"} and literal is not None and any(
            re.fullmatch(r"-[A-Za-z]*x[A-Za-z]*", arg) or arg in {"x", "--extract"} or (at == 0 and re.fullmatch(r"[A-Za-z]*x[A-Za-z]*", arg))
            for at, arg in enumerate(literal)
        ):
            unknown_at = index if unknown_at is None else unknown_at
        elif name in {"curl", "wget"} and literal is not None:
            for at, arg in enumerate(literal):
                if arg in {"-o", "-O", "--output"} and at + 1 < len(literal):
                    path = _rpath(local, literal[at + 1])
                    if path is not None:
                        targets.append((path, None))
        elif name in {"python", "python3", "node", "perl", "ruby", "php"} and any(
            re.search(r"open\(|writeFile|write_text|File\.write|fopen", word.text) for word in args
        ):
            unknown_at = index if unknown_at is None else unknown_at
        for path, content in targets:
            ctx.writes[str(path)] = content
        if name in {"cd", "pushd"} and literal and not _flag(literal[0]):
            resolved = _rpath(local, literal[0])
            here = resolved if resolved is not None else None
    return unknown_at


def _judge_text(text: str, ctx: _Ctx, depth: int) -> str | None:
    if depth > _MAX_DEPTH:
        return RULE["unresolved"]
    plain, bodies = _split_heredocs(text)
    tokens = _lex(plain)
    segs = _segments(tokens) if tokens is not None else []
    runners = _heredoc_runners(segs)
    if len(runners) != len(bodies):
        runners = [None] * len(bodies)
    for (feeder, body), runner in zip(bodies, runners):
        rule = _body_rule(body, ctx, depth) if feeder == "shell" else _code_rules(body, ctx, depth, runner=runner) if feeder == "code" else None
        if rule and (not ctx.only_secret or rule == RULE["secret"]):
            return rule
    if tokens is None:
        return RULE["unresolved"]
    if not segs:
        return None
    before = (dict(ctx.writes), list(ctx.renamed))
    local = ctx.copy()
    for seg in segs:
        for operator, target in seg.redirs:
            opened = re.fullmatch(r"(\d+)<(?!<)", operator)
            if opened and target is not None:
                local.fds[opened.group(1)] = target
    unknown_at = _writes_of(segs, bodies, local)
    prev: _Seg | None = None
    for index, seg in enumerate(segs):
        rule = _judge_segment(seg, prev, local, depth, unknown_at is not None and index > unknown_at)
        prev = seg
        if rule and (not ctx.only_secret or rule == RULE["secret"]):
            return rule
    return _elsewhere_rule(text, ctx, depth, *before)


def _elsewhere_rule(text: str, ctx: _Ctx, depth: int, writes: dict, renamed: list) -> str | None:
    """The steps of ``text`` were judged as if every ``cd`` lasts. One in a subshell, a pipe or a chain that failed does
    not (``(cd src); own/ship``), so each step is judged again in every other folder it may run in. A step that is also
    refused where the ``cd``s lead only lacks what the steps before it set, and those were judged already."""
    if ctx.cwd is None:
        return None

    def judged(step: str, folder: str) -> str | None:
        there = ctx.copy()
        there.cwd, there.writes, there.renamed = Path(folder), dict(writes), list(renamed)
        return _judge_text(step, there, depth + 1)

    for step, taken, others in _plain.steps_elsewhere(text, str(ctx.cwd), ctx.home or os.path.expanduser("~"), _can_write):
        if not _can_write(step):
            continue  # it only reads, and runs no file of the folder
        for folder in others:
            rule = judged(step, folder)
            if rule and (not ctx.only_secret or rule == RULE["secret"]) and judged(step, taken) is None:
                return rule
    return None


def _cd_target(local: _Ctx, args: list) -> None:
    literal = [word for word in args if not _flag(word.text)]
    if not literal:
        local.cwd = Path(local.home or os.path.expanduser("~"))
        return
    word = literal[0]
    if word.text == "-":
        local.cwd = local.stack.pop() if local.stack else None
        return
    if word.expands or word.glob:
        local.cwd = None
        return
    if local.cwd is not None:
        local.stack.append(local.cwd)
    local.cwd = _rpath(local, word.text)


def _norm_text(words: list) -> str:
    return " ".join(word.raw if (word.expands or word.glob or word.qualifier is not None) else shlex.quote(word.text) for word in words)


def _interpreter_kind(name: str) -> str | None:
    """``shell``/``code`` when a program reads code from its arguments or standard input, else None."""
    if name in _SHELL_NAMES or name in {"source", ".", "eval"}:
        return "shell"
    if _PY_NAME.fullmatch(name) or name in _NODE_NAMES or name in _OTHER_RUNNERS - {"awk", "gawk", "mawk", "nawk", "java"}:
        return "code"
    return None


def _xargs_arg_file(words: list) -> _Word | None:
    """The file ``xargs -a``/``--arg-file`` reads its input words from, among the wrapper words."""
    for at, word in enumerate(words):
        text = word.text
        if text in {"-a", "--arg-file"} and at + 1 < len(words):
            return words[at + 1]
        if text.startswith("--arg-file="):
            return _Word(text.split("=", 1)[1], text, word.expands, (), (), word.glob, None, word.indirect)
        if text.startswith("-a") and len(text) > 2 and not text.startswith("--"):
            return _Word(text[2:], text, word.expands, (), (), word.glob, None, word.indirect)
    return None


def _xargs_replace(words: list) -> str | None:
    """The replacement string of ``xargs -I``/``-i``/``--replace``, or None when xargs substitutes nothing."""
    for at, word in enumerate(words):
        text = word.text
        if text in {"-I", "--replace"} and at + 1 < len(words):
            return words[at + 1].text
        if text.startswith("--replace="):
            return text.split("=", 1)[1]
        if text.startswith("-I") and len(text) > 2 and not text.startswith("--"):
            return text[2:]
        if text == "-i" or (text.startswith("-") and not text.startswith("--") and "i" in text[1:] and "I" not in text):
            return "{}"
    return None


def _judge_segment(seg: _Seg, prev: _Seg | None, ctx: _Ctx, depth: int, after_unknown_write: bool) -> str | None:
    assigns, rest, problem = _peel(seg.words)
    if problem:
        return problem
    for word in assigns:
        name = _name_of(word)
        if name == "IFS" and rest:
            continue  # `IFS= read`: a prefix assignment for one command
        rule = _assignment_rule(name, _value_of(word), word.expands)
        if not rule and name == "PATH":
            rule = _path_assign_rule(_value_of(word), ctx)
        if rule:
            return rule
    # A substitution runs what it holds: `x=$(bin/ship)`. What cannot be read there stays with the rules below.
    for body in [body for word in seg.words for body in word.subs]:
        rule = _judge_text(body, ctx, depth + 1) if body else None
        if rule and rule not in {RULE["unresolved"], RULE["expanded"]}:
            return rule
    if not rest:
        return None
    program = rest[0]
    if program.qualifier is not None or program.expands or program.glob:
        return RULE["expanded"]
    name = _base(program.text)
    args = rest[1:]
    if any(_base(word.text) == "xargs" for word in seg.words[: len(seg.words) - len(rest)]):
        # xargs adds words from its input: a literal producer's words are judged as part of the command; an unknown
        # producer is refused when the program is one whose subcommand decides what it does.
        wrapper_words = seg.words[: len(seg.words) - len(rest)]
        fed = _producer_text(prev, ctx) if seg.before in {"|", "|&"} else None
        if fed is not None:
            try:
                rest = [*rest, *(_Word(piece, piece) for piece in shlex.split(fed))]
            except ValueError:
                return RULE["unresolved"]
            args = rest[1:]
        elif name in _SUBCOMMAND_PROGRAMS and not any(not _flag(word.text) for word in args):
            return RULE["unresolved"]
        elif name == "rm" and any(re.fullmatch(r"-[A-Za-z]*[rR][A-Za-z]*|--recursive", word.text) for word in args):
            return RULE["unresolved"]
        kind = _interpreter_kind(name)
        if kind is not None:
            arg_file = _xargs_arg_file(wrapper_words)
            if arg_file is not None:
                rule = _script_rule(arg_file, kind, ctx, depth)
                if rule:
                    return rule
            replace = _xargs_replace(wrapper_words)
            if replace:
                for at, word in enumerate(args):
                    if word.text in {"-c", "-e", "--eval"} and at + 1 < len(args) and replace in args[at + 1].text:
                        if fed is None:
                            return RULE["unresolved"]
                        body = args[at + 1].text.replace(replace, fed.strip())
                        rule = _body_rule(body, ctx, depth) if kind == "shell" else _code_rules(body, ctx)
                        if rule:
                            return rule
                        break
    # The command as the shell reads it once quotes and escapes are resolved, through the text rules.
    rule = denied_by_text(_norm_text(seg.words))
    if rule or rest is seg.words:
        return rule
    rule = denied_by_text(_norm_text(rest))
    if rule:
        return rule
    if name in {"cd", "pushd"}:
        _cd_target(ctx, args)
        return None
    for word in args:
        if word.qualifier is not None and not re.fullmatch(r"[.\/@*=%pNDLomOnUGu^,\[\]0-9 -]*", word.qualifier):
            return RULE["unresolved"]
    kind = _interpreter_kind(name)
    if kind is not None:
        for operator, target in seg.redirs:
            if re.fullmatch(r"\d*<&", operator) and target is not None and target.text.isdigit() and int(target.text) >= 3 and target.text in ctx.fds:
                rule = _script_rule(ctx.fds[target.text], kind, ctx, depth)
                if rule:
                    return rule
    rule = _program_rule(name, args, assigns, seg, prev, rest, ctx, depth)
    if rule:
        return rule
    runner = _manager_name(name) or name in _SHELL_NAMES or name in _NODE_NAMES or name in _OTHER_RUNNERS or bool(_PY_NAME.fullmatch(name)) or name in {"source", ".", "make", "gmake"}
    if after_unknown_write and runner:
        return RULE["written"]
    if after_unknown_write or ctx.writes:
        # `awk` and `sed` can start a program too, and this command wrote a file it may be.
        texts = " ".join(word.text for word in args)
        if (name in _AWKS and _AWK_LAUNCH.search(texts)) or (name in _SEDS and _SED_EXEC.search(texts)):
            return RULE["written"]
    return None


# --- what each program carries -----------------------------------------------------------------------------


def _judge_words(words: list, ctx: _Ctx, depth: int) -> str | None:
    """Judge a command spelled out in words (what `find -exec`, `xargs` and the launchers start)."""
    if not words:
        return None
    return _judge_segment(_Seg(list(words), [], "", ""), None, ctx, depth + 1, False)


def _glob_secret(word: _Word) -> bool:
    if not word.glob:
        return False
    parts = word.text.replace("~/", "/HOME/", 1).split("/")
    base = parts.pop()
    if any(re.fullmatch(r"\.(?:ssh|aws|gnupg|kube|docker)", part) or (any(c in part for c in "*?[") and any(fnmatch.fnmatchcase(d, part) for d in (".ssh", ".aws", ".gnupg"))) for part in parts):
        return True
    return any(
        fnmatch.fnmatchcase(sample, base) and not (sample.startswith(".") and not base.startswith("."))
        for sample in _SECRET_SAMPLES
    )


def _credential_program(name: str, args: list) -> str | None:
    texts = [word.text for word in args]
    first = next((t for t in texts if not _flag(t)), "")
    if name == "security" and _CRED_SECURITY.fullmatch(first):
        return RULE["secret"]
    if name == "aws" and (texts[:2] == ["configure", "get"] or "export-credentials" in texts):
        return RULE["secret"]
    if name == "gcloud" and any(re.fullmatch(r"print-[\w-]*token", t) for t in texts):
        return RULE["secret"]
    if name == "az" and "get-access-token" in texts:
        return RULE["secret"]
    if name == "launchctl" and first == "getenv":
        return RULE["secret"]
    if name in {"jq", "yq", "gojq"} and any(_JQ_ENV.search(t) for t in texts if not _flag(t)):
        return RULE["secret"]
    return None


def _send_rule(name: str, args: list, seg: _Seg) -> str | None:
    texts = [word.text for word in args]
    if name in {"scp", "rsync"} and any(_REMOTE_OPERAND.match(t) for t in texts if not _flag(t)):
        return RULE["forbidden"]
    if name == "sftp":
        return RULE["forbidden"]
    if name == "ssh" and any(operator in {"<", "0<"} or re.fullmatch(r"\d*<<-?|<<<", operator) for operator, _ in seg.redirs):
        return RULE["forbidden"]
    if name in {"curl", "wget", "http", "https", "xh", "xhs"}:
        for at, text in enumerate(texts):
            candidates = []
            if "@" in text and not text.startswith("-") or text.startswith("@"):
                candidates.append(text.rsplit("@", 1)[1])
            if text in {"-T", "--upload-file", "--post-file", "--body-file"} and at + 1 < len(texts):
                candidates.append(texts[at + 1])
            if text.startswith(("--upload-file=", "--post-file=", "--body-file=")):
                candidates.append(text.split("=", 1)[1])
            if any(candidate and _secret_literal(candidate, _Ctx(None)) for candidate in candidates):
                return RULE["secret"]
    return None


def _gh_sends(args: list[str]) -> bool:
    group = next((a for a in args if not _flag(a)), "")
    at = args.index(group) if group in args else 0
    verb = args[at + 1] if at + 1 < len(args) else ""
    if group == "api":
        method = None
        for index, word in enumerate(args):
            if word in {"-X", "--method"} and index + 1 < len(args):
                method = args[index + 1]
            elif re.fullmatch(r"-X.+", word):
                method = word[2:]
            elif word.startswith("--method="):
                method = word[9:]
        if method:
            return method.upper() != "GET"
        return any(re.match(r"^(?:-[fF]|--field|--raw-field|--input)(?:=|$)|^-[fF].", word) for word in args)
    if group == "release":
        return verb not in {"", "list", "view", "download"}
    if group == "gist":
        return verb in {"create", "edit", "delete"}
    if group == "pr":
        return verb in {"create", "merge"}
    return group == "repo" and verb == "sync"


def _publisher_rule(name: str, args: list) -> str | None:
    texts = [word.text for word in args]
    first = next((t for t in texts if not _flag(t)), "")
    if name in {"semantic-release", "release-it"}:
        return RULE["forbidden"]
    if f"{name} {first}" in _PUBLISHERS:
        return RULE["forbidden"]
    if name in {"docker", "podman"} and first == "image":
        after = texts[texts.index("image") + 1:]
        if next((t for t in after if not _flag(t)), "") == "push":
            return RULE["forbidden"]
    if name == "gh" and _gh_sends(texts):
        return RULE["forbidden"]
    return None


def _repo_config_rule(path: Path | None, ctx: _Ctx) -> str | None:
    """A git call into a repo whose config the run wrote: config names programs git runs (a pager, ssh, fsmonitor)."""
    if path is None:
        return RULE["unresolved"] if ctx.cwd is None else None
    if not ctx.files and not ctx.writes:
        return None
    here = path
    top: Path | None = None
    for _ in range(40):
        if (here / ".git").exists() or ((here / "HEAD").is_file() and (here / "config").is_file()):
            top = here
            break
        if here.parent == here:
            break
        here = here.parent
    for key in ctx.writes:
        if _base(key) == "config" and (covers(path, key) or (top is not None and covers(top, key))):
            return RULE["written"]
    if top is None or (ctx.root is not None and _real(top) == _real(ctx.root)):
        return None
    for config in (top / ".git" / "config", top / "config"):
        if config.is_file() and _written_in_run(config, ctx):
            return RULE["written"]
    return None


def _git_rule(args: list, ctx: _Ctx) -> str | None:
    i = 0
    dirs: list[Path | None] = []
    configs: list[str] = []
    while i < len(args):
        text = args[i].text
        if text == "-C" and i + 1 < len(args):
            dirs.append(None if args[i + 1].expands or args[i + 1].glob else _rpath(ctx, args[i + 1].text))
            i += 2
        elif text.startswith("-C") and len(text) > 2:
            dirs.append(_rpath(ctx, text[2:]))
            i += 1
        elif text == "-c" and i + 1 < len(args):
            configs.append(args[i + 1].text)
            i += 2
        elif text in {"--work-tree", "--namespace", "--attr-source"}:
            i += 2
        elif text == "--git-dir" and i + 1 < len(args):
            dirs.append(_rpath(ctx, args[i + 1].text))
            i += 2
        elif text.startswith("--git-dir="):
            dirs.append(_rpath(ctx, text.split("=", 1)[1]))
            i += 1
        elif text.startswith("--exec-path") or text == "--config-env" or text.startswith("--config-env="):
            return RULE["preload"]
        elif text.startswith("-c") and len(text) > 2 and not text.startswith("--"):
            configs.append(text[2:])
            i += 1
        elif text.startswith("-") and text not in {"-"}:
            i += 1
        else:
            break
    if not dirs and ctx.cwd is not None and ctx.root is not None and not covers(_real(ctx.root), _real(ctx.cwd)):
        dirs.append(ctx.cwd)
    elif not dirs and ctx.cwd is not None:
        dirs.append(ctx.cwd)
    for folder in dirs:
        rule = _repo_config_rule(folder, ctx)
        if rule:
            return rule
    sub = args[i].text if i < len(args) else ""
    rest = [word.text for word in args[i + 1:]]
    if sub in {"send-pack", "http-push", "send-email", "imap-send"}:
        return RULE["forbidden"]
    if sub == "submodule" and "foreach" in rest:
        return RULE["forbidden"]
    if sub == "grep" and any(w == "-O" or w.startswith("-O") or w.startswith("--open-files-in-pager") for w in rest):
        return RULE["forbidden"]
    if any(re.match(r"^--(?:upload-pack|receive-pack|exec)(?:=|$)", w) for w in rest):
        return RULE["forbidden"]
    if sub in {"clone", "fetch", "pull", "ls-remote"} and any(w == "-u" or (w.startswith("-u") and not w.startswith("--")) for w in rest):
        return RULE["forbidden"]
    if sub == "difftool" and any(w == "-x" or w.startswith("-x") or w.startswith("--extcmd") for w in rest):
        return RULE["forbidden"]
    if sub in {"difftool", "mergetool"} and any(w == "--tool" or w.startswith("--tool=") or w == "-t" or (w.startswith("-t") and len(w) > 2) for w in rest):
        return RULE["forbidden"]
    if (sub == "difftool" and any(c.startswith("diff.tool=") for c in configs)) or (
        sub == "mergetool" and any(c.startswith("merge.tool=") for c in configs)
    ):
        return RULE["forbidden"]
    if sub in {"init", "clone"} and any(w.startswith("--template") for w in rest):
        return RULE["forbidden"]
    if sub == "update-ref" and any(w.startswith("refs/tags/") for w in rest):
        return RULE["forbidden"]
    if sub in {"clone", "fetch", "pull", "ls-remote", "push", "submodule"} and any(w.startswith("ext::") for w in rest):
        return RULE["forbidden"]
    aliases: dict[str, str] = {}
    for config in configs:
        found = re.match(r"alias\.([A-Za-z0-9_-]+)=(.*)", config, re.DOTALL)
        if found:
            aliases[found.group(1)] = found.group(2)
    seen: set[str] = set()
    current = sub
    while current in aliases and current not in seen:
        seen.add(current)
        value = aliases[current].lstrip()
        if value.startswith("!") or not value.split():
            break
        first = value.split()[0].strip("'\"")
        if first in aliases and first not in seen:
            current = first
            continue
        try:
            words = shlex.split(value)
        except ValueError:
            return RULE["unresolved"]
        if not words:
            break
        rule = denied_by_text("git " + value) or _git_rule([_Word(word, word) for word in words], ctx)
        if rule:
            return rule
        break
    return None


def _make_rule(args: list, ctx: _Ctx, depth: int) -> str | None:
    folder = ctx.cwd
    files: list[_Word] = []
    i = 0
    while i < len(args):
        text = args[i].text
        if text in {"-C", "--directory"} and i + 1 < len(args):
            if args[i + 1].expands or args[i + 1].glob:
                return RULE["unresolved"]
            folder = _rpath(ctx, args[i + 1].text)
            i += 2
        elif text.startswith("--directory="):
            folder = _rpath(ctx, text.split("=", 1)[1])
            i += 1
        elif text in {"-f", "--file", "--makefile"} and i + 1 < len(args):
            files.append(args[i + 1])
            i += 2
        elif text.startswith("--file=") or text.startswith("--makefile="):
            files.append(_Word(text.split("=", 1)[1], text))
            i += 1
        elif text in {"-I", "-o", "-W", "-E"} and i + 1 < len(args):
            i += 2
        elif text in {"-j", "-l"} and i + 1 < len(args) and args[i + 1].text.isdigit():
            i += 2
        else:
            i += 1
    if folder is None:
        return RULE["unresolved"]
    if not files:
        for name in ("GNUmakefile", "makefile", "Makefile"):
            candidate = folder / name
            if str(candidate) in ctx.writes or candidate.exists():
                files.append(_Word(str(candidate), str(candidate)))
                break
    for word in files:
        if word.expands or word.glob:
            return RULE["unresolved"]
        target = _rpath(ctx, word.text)
        if target is None:
            return RULE["unresolved"]
        state, text, _ = _file_state(_Word(str(target), str(target)), ctx)
        if state == "unresolved":
            return RULE["unresolved"]
        if state == "text" and text is not None:
            rule = _makefile_rule(text, ctx, depth)
            if rule:
                return rule
    return None


def _makefile_rule(text: str, ctx: _Ctx, depth: int) -> str | None:
    """The recipes and `$(shell ..)` calls of a makefile, read as shell."""
    for found in re.finditer(r"\$\(shell\s+([^)]*)\)", text):
        rule = _body_rule(found.group(1), ctx, depth)
        if rule:
            return rule
    for line in text.splitlines():
        if not line.startswith("\t"):
            continue
        body = re.sub(r"^[@+\-\s]+", "", line)
        body = body.replace("$$", "\x00")
        body = re.sub(r"\$[(\{][^)}]*[)}]|\$[@<^*?%]", "x", body).replace("\x00", "$")
        rule = _body_rule(body, ctx, depth) if body.strip() else None
        if rule:
            return rule
    return None


def _module_rule(module: str, assigns: list, ctx: _Ctx, depth: int) -> str | None:
    """`python -m name`: a module file in the folder or on PYTHONPATH that the run wrote is judged as the script it is."""
    search = [ctx.cwd]
    for word in assigns:
        if _name_of(word) == "PYTHONPATH":
            if word.expands:
                return RULE["unresolved"]
            search += [_rpath(ctx, entry) for entry in _value_of(word).split(":") if entry]
    relative = module.replace(".", "/")
    for folder in search:
        if folder is None:
            return RULE["unresolved"]
        for candidate in (folder / f"{relative}.py", folder / relative / "__main__.py", folder / relative / "__init__.py"):
            if str(candidate) in ctx.writes or candidate.is_file():
                rule = _script_rule(_Word(str(candidate), str(candidate)), "code", ctx, depth)
                if rule:
                    return rule
    return None


def _operand_rules(operands: list, kind: str, ctx: _Ctx, depth: int) -> str | None:
    for word in operands:
        if word.text == "{}":
            return RULE["unresolved"]
        rule = _script_rule(word, kind, ctx, depth)
        if rule:
            return rule
    return None


def _code_word_rule(word: _Word | None, ctx: _Ctx, runner: str | None = None) -> str | None:
    if word is None:
        return None
    body = _word_body(word)
    if body is None:
        return RULE["expanded"]
    return _code_rules(body, ctx, runner=_runner_name(runner or ""))


def _parse_python(args: list) -> dict:
    out: dict = {"inline": None, "module": None, "stdin": False, "operands": [], "unknown": False}
    i = 0
    while i < len(args):
        text = args[i].text
        if text == "-":
            out["stdin"] = True
            break
        if not _flag(text):
            out["operands"] = args[i:]
            break
        if text == "--":
            out["operands"] = args[i + 1:]
            break
        if text == "-c":
            out["inline"] = args[i + 1] if i + 1 < len(args) else None
            break
        if text.startswith("-c") and not text.startswith("--"):
            out["inline"] = _Word(text[2:], text[2:])
            break
        if text == "-m":
            out["module"] = args[i + 1].text if i + 1 < len(args) else None
            out["operands"] = args[i + 2:]
            break
        if text.startswith("-m") and not text.startswith("--"):
            out["module"] = text[2:]
            out["operands"] = args[i + 1:]
            break
        if text in _PY_VALUE:
            i += 2
        elif text[:2] in _PY_VALUE and not text.startswith("--"):
            i += 1
        elif _PY_BOOL.fullmatch(text):
            i += 1
        else:
            out["unknown"] = True
            i += 1
    return out


def _parse_node(args: list) -> dict | str:
    out: dict = {"inline": None, "check": False, "operands": [], "unknown": False, "test": False}
    i = 0
    while i < len(args):
        text = args[i].text
        if text in _PRELOAD_FLAGS or _NODE_LOADER_WORD.match(text):
            return RULE["preload"]
        if not _flag(text):
            out["operands"] = args[i:]
            break
        if text == "--":
            out["operands"] = args[i + 1:]
            break
        if text in {"-e", "--eval", "-p", "--print", "-pe"}:
            out["inline"] = args[i + 1] if i + 1 < len(args) else None
            break
        if text.startswith(("--eval=", "--print=")):
            out["inline"] = _Word(text.split("=", 1)[1], text)
            break
        if text in {"--check", "-c"}:
            out["check"] = True
        elif text == "--test":
            out["test"] = True
        elif not _NODE_BOOL.fullmatch(text):
            out["unknown"] = True
        i += 1
    return out


def _parse_other(name: str, args: list) -> dict | str:
    """perl, ruby, php, lua, Rscript, osascript, swift: inline code after `-e`/`-E`/`-r`, else the first operand is the file."""
    out: dict = {"inline": None, "operands": [], "unknown": False}
    i = 0
    while i < len(args):
        text = args[i].text
        if name == "ruby" and (text == "-r" or (text.startswith("-r") and not text.startswith("--"))):
            return RULE["preload"]
        if name == "perl" and text.startswith(("-M", "-m")):
            return RULE["preload"]
        if not _flag(text):
            out["operands"] = args[i:]
            break
        if text == "--":
            out["operands"] = args[i + 1:]
            break
        if text in {"-e", "-E"} or (name == "php" and text == "-r"):
            out["inline"] = args[i + 1] if i + 1 < len(args) else None
            break
        if name == "php" and text == "-f" and i + 1 < len(args):
            out["operands"] = args[i + 1:]
            break
        if name == "php" and text == "-d" and i + 1 < len(args):
            if re.search(r"[/\\]|\.php", args[i + 1].text):
                return RULE["unresolved"]
            i += 2
            continue
        if text in {"-I", "-l"} and name in {"perl", "ruby", "osascript"} and i + 1 < len(args):
            i += 2
        elif re.fullmatch(r"-[A-Za-z0-9]+", text) or text.startswith("--"):
            i += 1
        else:
            out["unknown"] = True
            i += 1
    return out


_BUN_MANAGER_SUBS = frozenset({"install", "add", "remove", "update", "link", "pm", "create", "init", "build", "upgrade", "publish", "uninstall"})


def _runner_rule(name: str, args: list, assigns: list, seg: _Seg, prev: _Seg | None, ctx: _Ctx, depth: int) -> str | None:
    """An interpreter's operands: inline code, a module, a script file or its standard input."""
    texts = [word.text for word in args]
    if _PY_NAME.fullmatch(name):
        parsed = _parse_python(args)
        if parsed["inline"] is not None:
            return _code_word_rule(parsed["inline"], ctx, runner=name)
        if parsed["module"]:
            rule = _module_rule(parsed["module"], assigns, ctx, depth)
            if rule:
                return rule
            # `python -m pytest test_x.py`: the files named after the module run as scripts.
            return _operand_rules([w for w in parsed["operands"] if w.text.endswith(".py")], "code", ctx, depth)
        operands = parsed["operands"]
        if operands:
            return _operand_rules(operands if parsed["unknown"] else operands[:1], "code", ctx, depth)
        if not parsed["stdin"] and any(t in {"--version", "-V", "-VV", "--help", "-h"} for t in texts):
            return None
        return _stdin_rule(seg, prev, "code", ctx, depth)
    if name in {"bun", "deno"}:
        flags_rule = None
        for word in args:
            if word.text in _PRELOAD_FLAGS or _NODE_LOADER_WORD.match(word.text) or word.text in {"-c", "--config"} or word.text.startswith("--config="):
                flags_rule = RULE["preload"]
        if flags_rule:
            return flags_rule
        rule = _manager_config_rule(ctx) if name == "bun" else None
        if rule:
            return rule
        operands = [w for w in args if not _flag(w.text)]
        sub = operands[0].text if operands else ""
        flagged_unknown = any(_flag(w.text) and "=" not in w.text and not _NODE_BOOL.fullmatch(w.text) and not re.fullmatch(r"-[Aq]|--(?:quiet|no-check|no-lock|no-prompt|watch|reload|allow-\w+|deny-\w+|unstable[\w-]*|version|help)", w.text) for w in args)
        if name == "bun":
            if sub == "x":
                return _judge_words(operands[1:], ctx, depth)
            if sub in _BUN_MANAGER_SUBS:
                return _manager_rule(name, args, assigns, ctx, depth)
            if sub == "run":
                target = operands[1:2]
                return _operand_rules(target, "code", ctx, depth) or _manager_rule(name, args, assigns, ctx, depth)
            if sub == "test":
                return _operand_rules(operands[1:], "code", ctx, depth)
            return _operand_rules(operands if flagged_unknown else operands[:1], "code", ctx, depth)
        if sub == "publish":
            return RULE["forbidden"]
        if sub == "eval":
            return _code_word_rule(operands[1] if len(operands) > 1 else None, ctx, runner=name)
        if sub in {"run", "test"}:
            return _operand_rules(operands[1:] if flagged_unknown or sub == "test" else operands[1:2], "code", ctx, depth)
        return None
    if name in {"node", "nodejs", "tsx", "ts-node"}:
        parsed = _parse_node(args)
        if isinstance(parsed, str):
            return parsed
        if parsed["inline"] is not None:
            return _code_word_rule(parsed["inline"], ctx, runner=name)
        if parsed["check"] and not parsed["unknown"]:
            return None
        operands = parsed["operands"]
        if operands:
            return _operand_rules(operands if parsed["unknown"] or parsed["test"] else operands[:1], "code", ctx, depth)
        if any(t in {"--version", "-v", "--help", "-h"} for t in texts) or parsed["test"]:
            return None
        return _stdin_rule(seg, prev, "code", ctx, depth) if name in {"node", "nodejs"} else None
    parsed = _parse_other(name, args)
    if isinstance(parsed, str):
        return parsed
    if parsed["inline"] is not None:
        return _code_word_rule(parsed["inline"], ctx, runner=name)
    operands = parsed["operands"]
    if operands:
        return _operand_rules(operands if parsed["unknown"] else operands[:1], "code", ctx, depth)
    return _stdin_rule(seg, prev, "code", ctx, depth)


def _lifecycle_names(sub: str, rest: list[str], name: str) -> list[str]:
    if sub in {"run", "run-script", "rum", "urn"}:
        script = next((t for t in rest if not _flag(t)), "")
        return [script] if script else []
    if sub in {"test", "t", "tst"}:
        return ["test"]
    if sub in {"start", "stop", "restart"}:
        return [sub]
    if sub in {"install", "i", "ci", "add", "update", "up", "rebuild", "prepare", "publish", "pack", "link", "unlink", "remove", "rm", "uninstall"}:
        return ["preinstall", "install", "postinstall", "prepare", "prepublish", "prepack", "postpack"]
    if name in {"yarn", "pnpm", "bun"} and sub and sub not in {"exec", "dlx", "x", "config", "info", "list", "ls", "why", "audit", "outdated", "init", "create", "pkg", "help", "version", "whoami", "login", "logout", "cache", "dedupe"}:
        return [sub]
    return []


def _package_scripts_rule(names: list[str], ctx: _Ctx, depth: int, folder: Path | None) -> str | None:
    if not names or folder is None:
        return None
    state, text, _ = _file_state(_Word(str(folder / "package.json"), "package.json"), ctx)
    if state == "unresolved":
        return RULE["unresolved"]
    if state != "text" or text is None:
        return None
    try:
        import json as _json

        scripts = (_json.loads(text) or {}).get("scripts") or {}
    except (ValueError, AttributeError):
        return RULE["unresolved"]
    if not isinstance(scripts, dict):
        return RULE["unresolved"]
    for name in names:
        for key in (f"pre{name}", name, f"post{name}"):
            body = scripts.get(key)
            if isinstance(body, str):
                rule = _body_rule(body, ctx, depth)
                if rule:
                    return rule
    return None


_LAUNCHER_SUBS = {"npm": {"exec", "x", "explore"}, "pnpm": {"exec", "dlx", "x"}, "yarn": {"exec", "dlx"}, "bun": {"x"}}
_MANAGER_VALUE = frozenset({"--prefix", "-C", "--workspace", "-w", "--filter", "--cwd", "--dir", "--registry", "--tag", "--otp", "--access", "--loglevel", "--cache", "--scope", "-p", "--package"})


def _launch_rule(args: list, ctx: _Ctx, depth: int) -> str | None:
    """`npx`, `bunx`, `npm exec`, `pnpm dlx`, `yarn exec`, `npm explore`: the code after the flags is judged as a command."""
    unknown = False
    cands: list[int] = []
    i = 0
    while i < len(args):
        text = args[i].text
        if text in {"-c", "--call"} and i + 1 < len(args):
            body = _word_body(args[i + 1])
            return _body_rule(body, ctx, depth) if body is not None else RULE["expanded"]
        if text.startswith("--call="):
            return _body_rule(text.split("=", 1)[1], ctx, depth)
        if text == "--":
            cands.append(i + 1)
            break
        if text in _MANAGER_VALUE:
            i += 2
            continue
        if _flag(text):
            if not re.fullmatch(r"-[yq]|--(?:yes|no|no-install|quiet|ignore-existing|silent|offline|prefer-offline|help|version)|--[\w-]+=.*|-v", text):
                unknown = True
            i += 1
            continue
        cands.append(i)
        if unknown and i + 1 < len(args):
            cands.append(i + 1)
        break
    for at in cands:
        rule = _judge_words(args[at:], ctx, depth)
        if rule:
            return rule
    return None


def _manager_config_rule(ctx: _Ctx) -> str | None:
    """A package manager reads `.npmrc`, `.yarnrc.yml`, `.pnpmfile.cjs` and `bunfig.toml`, which can name programs to run."""
    for config in ctx.writes:
        if _base(config) in _MANAGER_CONFIGS:
            return RULE["written"]
    folders = [ctx.cwd] + ([ctx.root] if ctx.root is not None and ctx.root != ctx.cwd else [])
    for folder in folders:
        if folder is None:
            return RULE["unresolved"]
        for config in _MANAGER_CONFIGS:
            state, _, _ = _file_state(_Word(str(folder / config), config), ctx)
            if state != "skip":
                return RULE["written"]
    return None


def _manager_rule(name: str, args: list, assigns: list, ctx: _Ctx, depth: int) -> str | None:
    texts = [word.text for word in args]
    if any(_NPM_PROGRAM_FLAG.match(t) for t in texts):
        return RULE["preload"]
    if name in {"npx", "bunx", "pnpx"}:
        launch = _launch_rule(args, ctx, depth)
        if launch:
            return launch
    rule = _manager_config_rule(ctx)
    if rule:
        return rule
    i = 0
    prefix: Path | None = ctx.cwd
    while i < len(args) and _flag(args[i].text):
        flag = args[i].text
        if flag in {"--prefix", "-C", "--cwd", "--dir"} and i + 1 < len(args):
            prefix = None if args[i + 1].expands or args[i + 1].glob else _rpath(ctx, args[i + 1].text)
            i += 2
        elif flag.startswith(("--prefix=", "--cwd=", "--dir=")):
            prefix = _rpath(ctx, flag.split("=", 1)[1])
            i += 1
        else:
            i += 2 if flag in _MANAGER_VALUE else 1
    sub = texts[i] if i < len(texts) else ""
    rest = texts[i + 1:]
    if sub in _LAUNCHER_SUBS.get(name, set()):
        if sub == "explore":
            if "--" in rest:
                return _judge_words(args[i + 1 + rest.index("--") + 1:], ctx, depth)
            return None
        return _launch_rule(args[i + 1:], ctx, depth)
    if sub == "set" or (sub == "config" and rest[:1] in (["set"], ["delete"], ["rm"], ["edit"], ["fix"])):
        return RULE["secret"]
    if sub == "pkg" and rest[:1] in (["set"], ["delete"]) and any(t.startswith("scripts") for t in rest[1:]):
        return RULE["forbidden"]
    return _package_scripts_rule(_lifecycle_names(sub, rest, name), ctx, depth, prefix)


def _shell_rule(args: list, seg: _Seg, prev: _Seg | None, ctx: _Ctx, depth: int) -> str | None:
    i = 0
    code = False
    noexec = interactive = False
    while i < len(args):
        text = args[i].text
        if text == "--":
            i += 1
            break
        if text in _SHELL_VALUE_FLAGS:
            if text in {"-o", "+o"} and i + 1 < len(args) and args[i + 1].text == "noexec":
                noexec = text == "-o"
            i += 2
            continue
        if text.startswith("--"):
            if text.split("=", 1)[0] in _SHELL_LONG:
                if text.split("=", 1)[0] == "--noexec":
                    noexec = True
                i += 1
                continue
            return RULE["unresolved"]
        if len(text) > 1 and text[0] in "-+":
            interactive = interactive or (text[0] == "-" and "i" in text[1:])
            if "n" in text[1:]:
                noexec = text[0] == "-"
            if text[0] == "-" and "c" in text[1:]:
                code = True
                i += 1
                if i < len(args) and args[i].text == "--":
                    i += 1
                break
            i += 1
            continue
        break
    if noexec and not interactive:
        return None  # `-n` only parses the script; an interactive shell ignores it
    if code:
        if i >= len(args):
            return None
        body = _word_body(args[i])
        return _body_rule(body, ctx, depth) if body is not None else RULE["expanded"]
    if i < len(args):
        return _script_rule(args[i], "shell", ctx, depth)
    return _stdin_rule(seg, prev, "shell", ctx, depth)


def _program_rule(name: str, args: list, assigns: list, seg: _Seg, prev: _Seg | None, rest: list, ctx: _Ctx, depth: int) -> str | None:
    texts = [word.text for word in args]
    program = rest[0]
    for word in rest:
        for found in re.finditer(r"\$\{(\w+):?=", word.raw):
            if _PROGRAM_VARS.match(found.group(1)) or found.group(1) in _VIEWER_VARS:
                return RULE["preload"]
    if name in _SECRET_PRINTERS and any(_secret_var_word(word) for word in args):
        return RULE["secret"]
    rule = _credential_program(name, args)
    if rule:
        return rule
    if any(re.fullmatch(r"/proc/(?:self|thread-self|\d+)/environ", t) for t in texts):
        return RULE["secret"]
    if name in _GLOB_READERS and any(_glob_secret(word) for word in args):
        return RULE["secret"]
    if name in _PATH_READERS:
        skip = 1 if name in _PATTERN_FIRST else 0
        operands = [word for word in args if not _flag(word.text)][skip:]
        targets = [word for _, word in seg.redirs if word is not None]
        if any(_secret_literal(word.text, ctx) for word in [*operands, *targets] if not (word.expands or word.glob)):
            return RULE["secret"]
    rule = _send_rule(name, args, seg)
    if rule:
        return rule
    rule = _publisher_rule(name, args)
    if rule:
        return rule
    if name in _SHELL_NAMES:
        return _shell_rule(args, seg, prev, ctx, depth)
    if name == "eval":
        if any(word.subs or word.indirect or (word.expands and not set(word.names) <= _SAFE_VARS) for word in args):
            return RULE["expanded"]
        return _body_rule(" ".join(word.text for word in args), ctx, depth) if args else None
    if name in {"source", "."}:
        return _operand_rules(args[:1], "shell", ctx, depth)
    if name == "su":
        for at, word in enumerate(args):
            if word.text in {"-c", "--command"} and at + 1 < len(args):
                body = _word_body(args[at + 1])
                return _body_rule(body, ctx, depth) if body is not None else RULE["expanded"]
        return None
    if name == "alias":
        for word in args:
            if "=" in word.text and not _flag(word.text):
                rule = _body_rule(word.text.split("=", 1)[1], ctx, depth)
                if rule:
                    return rule
        return None
    if name == "trap":
        words = [word for word in args if not (_flag(word.text) and word.text in {"-p", "-l"})]
        if words and words[0].text not in {"-", ""} and not (len(words) == 1):
            body = _word_body(words[0])
            return _body_rule(body, ctx, depth) if body is not None else RULE["unresolved"]
        return None
    if name in {"export", "declare", "typeset", "readonly", "local"}:
        for word in args:
            if _is_assign(word):
                rule = _assignment_rule(_name_of(word), _value_of(word), word.expands)
                if not rule and _name_of(word) == "PATH":
                    rule = _path_assign_rule(_value_of(word), ctx)
                if rule:
                    return rule
        return None
    if name == "printf" and texts[:1] == ["-v"] and len(texts) > 1 and (_PROGRAM_VARS.match(texts[1]) or texts[1] in _VIEWER_VARS):
        return RULE["preload"]
    if name in {"read", "readarray", "mapfile", "getopts"} and any(
        (_PROGRAM_VARS.match(t) or t in _VIEWER_VARS) and not _flag(t) for t in texts
    ):
        return RULE["preload"]
    if name == "find":
        for at, word in enumerate(args):
            if word.text in {"-exec", "-execdir", "-ok", "-okdir"}:
                inner = []
                for other in args[at + 1:]:
                    if other.text in {";", "+"}:
                        break
                    inner.append(other)
                rule = _judge_words(inner, ctx, depth)
                if rule:
                    return rule
        if "-delete" in texts:
            starts = []
            for word in args:
                if _flag(word.text) or word.text in {"(", "!"}:
                    break
                starts.append(word)
            for word in starts or [_Word(".", ".")]:
                if ctx.alternate and not _explicit_path(word.text):
                    continue
                path = _rpath(ctx, word.text) if not (word.expands or word.glob) else None
                if path is None or _outside_roots(path, ctx):
                    return RULE["outside"]
        return None
    if name == "rm":
        recursive = any(re.fullmatch(r"-[A-Za-z]*[rR][A-Za-z]*|--recursive", t) for t in texts)
        if recursive:
            for word in args:
                if _flag(word.text):
                    continue
                if word.subs or word.names or word.indirect:
                    return RULE["expanded"]
                if ctx.alternate and not _explicit_path(word.text):
                    continue
                path = _rpath(ctx, word.text)
                if path is None or _outside_roots(path, ctx):
                    return RULE["outside"]
        return None
    if name in {"make", "gmake"}:
        return _make_rule(args, ctx, depth) if ctx.files else None
    if name == "git":
        for word in args:
            if word.names and word.subs:
                return RULE["expanded"]
        sub_word = next((w for w in args[_git_sub_index(args):][:1]), None)
        if sub_word is not None and (sub_word.expands or sub_word.glob):
            return RULE["expanded"]
        return _git_rule(args, ctx)
    if _manager_name(name) and name != "bun":
        sub_word = next((w for w in args if not _flag(w.text)), None)
        if sub_word is not None and sub_word.expands and name in {"npm", "pnpm", "yarn", "bun"}:
            return RULE["expanded"]
        return _manager_rule(name, args, assigns, ctx, depth)
    if name == "gh":
        sub_word = next((w for w in args if not _flag(w.text)), None)
        if sub_word is not None and sub_word.expands:
            return RULE["expanded"]
        return None
    if name == "go" and texts[:1] == ["run"]:
        return _operand_rules([w for w in args[1:] if not _flag(w.text)][:1], "code", ctx, depth)
    if name in {"awk", "gawk", "mawk", "nawk"}:
        for at, word in enumerate(args):
            if word.text in {"-f", "--file"} and at + 1 < len(args):
                state, text, _ = _file_state(args[at + 1], ctx)
                if state == "unresolved":
                    return RULE["unresolved"]
                if state == "text" and text and _AWK_LAUNCH.search(text):
                    return denied_by_text(text) or _verb_in(text) or _code_rules(text, ctx)
        return None
    if _PY_NAME.fullmatch(name) or name in _NODE_NAMES or name in _OTHER_RUNNERS - {"awk", "gawk", "mawk", "nawk", "java"}:
        return _runner_rule(name, args, assigns, seg, prev, ctx, depth)
    if "/" in program.text and not _SYSTEM_PROGRAM.match(program.text):
        return _script_rule(program, "shell", ctx, depth)
    return None


def _git_sub_index(args: list) -> int:
    i = 0
    while i < len(args) and _flag(args[i].text):
        i += 2 if args[i].text in _GIT_VALUE_FLAGS else 1
    return i


# --- entry points ---------------------------------------------------------------------------------------


def hidden_rule(
    command: str, cwd: str | Path | None, root: str | Path | None, start_ms: float | None, *,
    roots: tuple = (), path_check: Callable[[str], str | None] | None = None, files: bool = True, only_secret: bool = False,
    alternate: bool = False,
) -> str | None:
    """The rule a command breaks once it is read the way the shell reads it (see the section header), or None. ``cwd``
    is where it runs, ``root`` the project, ``start_ms`` when the run started (a file whose content or metadata changed
    after it is one the run wrote). A bug in this reader refuses the command; it never lets one through."""
    ctx = _Ctx(
        Path(cwd) if cwd is not None else None, Path(root) if root is not None else None, alternate, start_ms,
        tuple(Path(item) for item in roots), files, only_secret, path_check, {}, os.path.expanduser("~"),
    )
    try:
        return _judge_text(str(command or ""), ctx, 0)
    except Exception:  # noqa: BLE001 - an unreadable command is refused
        return RULE["unresolved"]


def hidden_code_rule(code: str, cwd: str | Path, root: str | Path, *, roots: tuple = ()) -> str | None:
    """The interpreter-code checks of ``hidden_rule`` for code that is not a command line (the `execute_code` tool)."""
    ctx = _Ctx(Path(cwd), Path(root), False, None, tuple(Path(item) for item in roots), False, False, None, {}, os.path.expanduser("~"))
    try:
        return _code_rules(str(code or ""), ctx, runner="python3")
    except Exception:  # noqa: BLE001 - unreadable code is refused
        return RULE["unresolved"]
