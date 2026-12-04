"""Shell-call classification for start-work autopilot runs on Hermes.

Hermes hands ``pre_tool_call`` the ``terminal`` tool's ``command`` string and
optional ``workdir``. This module reads that string without running it and
answers one question: may the call run now, is it parked for the user (tier B,
tier X, or held), or is it refused outright?

- ``allow``: a reader, an in-project script runner, or a charter commit.
- ``B``: every ``&&`` step is cd/touch/mkdir/cp/mv/git add on real paths inside
  the project, outside ``.git`` and outside every protected path. Replayed by
  plain ``lit approve``, natively in Python, never through a shell.
- ``X``: parked, and replayed only by the exact typed prompt ``lit approve x``.
- ``held``: parked with a reason; this reader cannot follow the command (a
  prefix verb, an assignment, a glob, an expansion, a nested shell...). Listed,
  never replayed.
- ``refused``: secrets, host homes, ``.git`` internals and denied commands.
  Never stored.

Nothing here executes a command. Replays live in ``autopilot.py``.
"""

from __future__ import annotations

import errno
import os
import re
import shlex
import sys
from dataclasses import dataclass, field
from pathlib import Path

CASE_FOLD = sys.platform in {"darwin", "win32"}

READERS = frozenset(
    {"cat", "head", "tail", "wc", "grep", "rg", "ls", "pwd", "stat", "file", "diff", "sort", "uniq", "cut", "jq", "find", "sed", "tree", "du"}
)
GIT_READERS = frozenset({"status", "diff", "log", "show", "blame", "ls-files", "rev-parse", "branch"})
# The plugin's own CLI calls that run during a run. The three reads only print the litgoal state of the
# current folder; `goal propose <plans/x.md>` (see `_own_goal_propose`) writes only the project's own litgoal
# consent file and dry-runs the plan's allowlisted check. `set`, `clear`, `complete` and the rest park like any other step.
_OWN_CALLS = (
    ["lithermes", "goal", "status"],
    ["lithermes", "goal", "sessions"],
    ["lithermes", "goal", "show"],
)
# `git ls-remote` is read only, but it reaches the network, so it parks as [B]; the park reply tells the model to go on.
NETWORK_READ_WHY = "it reads the remote's refs over the network (read only)"
_LS_REMOTE_FLAGS = frozenset({"--heads", "--tags", "--refs", "-q", "--quiet", "--exit-code"})
B_VERBS = frozenset({"cd", "touch", "mkdir", "cp", "mv"})
SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ksh", "fish", "csh", "tcsh"})
# Verbs whose next word runs as another verb, or that move the shell somewhere
# the reader does not follow. A command led by one of these is held.
PREFIX_VERBS = frozenset(
    {
        "time", "nice", "nohup", "timeout", "stdbuf", "ionice", "chroot", "doas", "!", "sudo", "env",
        "command", "builtin", "exec", "eval", "source", ".", "xargs", "alias", "unalias", "set", "shopt",
        "trap", "enable", "pushd", "popd", "export", "unset", "declare", "typeset", "local", "readonly",
        "coproc", "then", "do", "if", "while", "until", "for", "case", "function", "watch", "parallel",
    }
)
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\+?=")
_DECODERS = (
    ("base64", ("-d", "--decode", "-D")),
    ("xxd", ("-r",)),
    ("openssl", ("enc", "-d", "base64")),
    ("uudecode", ()),
)
HOME_SECRET_PARTS = (
    ".ssh", ".aws", ".gnupg", ".npmrc", ".netrc", ".pypirc", ".git-credentials", ".docker", ".kube",
    ".bashrc", ".bash_profile", ".bash_login", ".zshrc", ".zprofile", ".zshenv", ".zlogin", ".profile",
    ".hermes", ".config", ".azure", ".terraformrc", ".vault-token",
)
_ENV_SAFE_SUFFIXES = (".example", ".sample", ".template", ".dist")
SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".keystore")
SECRET_NAMES = frozenset({".envrc", ".mcp.json", "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "credentials.json"})


@dataclass
class Verdict:
    kind: str  # allow | B | X | held | refused | hint
    reason: str = ""
    hint_parts: list[str] = field(default_factory=list)
    outward: bool = True


def _fold(text: str) -> str:
    return text.lower() if CASE_FOLD else text


def account_homes() -> list[Path]:
    """Every home this account owns: the replaced ``HOME`` and the real one."""
    homes: list[Path] = []
    try:
        import pwd

        homes.append(Path(pwd.getpwuid(os.getuid()).pw_dir))
    except (ImportError, KeyError, OSError, AttributeError):
        pass
    for name in ("HOME", "USERPROFILE"):
        value = os.environ.get(name)
        if value:
            homes.append(Path(value))
    seen: list[Path] = []
    for home in homes:
        for candidate in (home, _real(home)):
            if candidate not in seen:
                seen.append(candidate)
    return seen


def _real(path: Path) -> Path:
    try:
        return Path(os.path.realpath(path))
    except (OSError, ValueError):
        return path


def link_loop(path: Path) -> bool:
    """True when following ``path``'s links loops; ``_real`` follows a whole chain otherwise."""
    try:
        os.path.realpath(path, strict=True)
    except OSError as exc:
        return exc.errno == errno.ELOOP
    except (ValueError, TypeError):
        return False
    return False


def _inside(path: Path, root: Path) -> bool:
    a, b = _fold(str(path)), _fold(str(root))
    return a == b or a.startswith(b.rstrip(os.sep) + os.sep)


def _hidden_home_entries(home: Path, path: Path) -> list[Path]:
    """The hidden top-level entry of ``home`` that ``path`` falls in, as a host home.

    Agent hosts, shells and tools keep their settings and logins in dot folders
    directly under the home, so every one of them counts, by shape rather than
    by a list of names. The entry that holds the current folder is the project
    itself and stays open.
    """
    try:
        here: Path | None = Path(os.getcwd())
    except OSError:
        here = None
    entries: list[Path] = []
    for candidate in {path, _real(path)}:
        for base in {home, _real(home)}:
            try:
                relative = candidate.relative_to(base)
            except ValueError:
                continue
            if not relative.parts or not relative.parts[0].startswith(".") or relative.parts[0] in {".", ".."}:
                continue
            entry = base / relative.parts[0]
            if here is not None and (_inside(here, entry) or _inside(_real(here), _real(entry))):
                continue
            entries.append(entry)
    return entries


# Folders of a Hermes home (or one of its profiles) that hold the session's own
# transcripts and spilled tool output; a run may read them back, never write them.
_HERMES_READABLE = (("sessions",), ("cache", "spillover"), ("cache", "terminal-output"), ("hook_outputs",))


def _hermes_homes() -> list[Path]:
    homes = [home / ".hermes" for home in account_homes()]
    if os.environ.get("HERMES_HOME"):
        homes.insert(0, Path(os.environ["HERMES_HOME"]))
    return homes


def hermes_session_file(path: Path) -> bool:
    """True for a file under the Hermes home's session, spill or hook-output folders.

    Both the path as written and the path its links lead to must fall there, so a
    link cannot carry a read out of those folders or into them.
    """
    return _in_hermes_readable(path) and _in_hermes_readable(_real(path))


def _in_hermes_readable(candidate: Path) -> bool:
    for hermes in _hermes_homes():
        for base in {hermes, _real(hermes)}:
            try:
                parts = tuple(_fold(part) for part in candidate.relative_to(base).parts)
            except ValueError:
                continue
            if len(parts) > 2 and parts[0] == "profiles":
                parts = parts[2:]
            if ".." in parts:
                continue
            if any(parts[: len(folder)] == folder and len(parts) > len(folder) for folder in _HERMES_READABLE):
                return True
    return False


def protected_reason(path: Path, *, extra: tuple[Path, ...] = (), reading: bool = False) -> str:
    """Why touching ``path`` is refused outright, or an empty string.

    ``reading`` opens the session's own Hermes transcript and spill folders (S-A2-10).
    """
    if link_loop(path):
        return "a link loop, which cannot be followed to its end"
    name = _fold(path.name)
    if name == ".env" or (name.startswith(".env.") and not name.endswith(_ENV_SAFE_SUFFIXES)):
        return "an environment secrets file"
    if name in SECRET_NAMES or name.endswith(SECRET_SUFFIXES) or name.startswith(("id_rsa", "id_ed25519")):
        return "a secret or key file"
    if reading and hermes_session_file(path):
        return ""
    hermes_home = os.environ.get("HERMES_HOME")
    roots = [*extra]
    if hermes_home:
        roots.append(Path(hermes_home))
    for home in account_homes():
        roots.extend(home / part for part in HOME_SECRET_PARTS)
        roots.extend(_hidden_home_entries(home, path))
    for candidate in {path, _real(path)}:
        for root in roots:
            for variant in {root, _real(root)}:
                if _inside(candidate, variant):
                    return "a secret, host settings file or real host home"
    return ""


def git_internal(path: Path) -> bool:
    """True when any component of the lexical or real path is ``.git`` (case-folded)."""
    for candidate in (path, _real(path)):
        if any(part.lower() == ".git" for part in candidate.parts):
            return True
    return False


# --- splitting ---------------------------------------------------------------------------------


@dataclass
class Segment:
    text: str
    operator_before: str  # "" for the first segment


def split_command(command: str) -> tuple[list[Segment], str]:
    """Split on unquoted ``&&``, ``||``, ``;``, ``|`` and ``&``.

    Returns ``(segments, problem)``; ``problem`` names an unpaired quote.
    """
    segments: list[Segment] = []
    buf: list[str] = []
    quote = ""
    operator = ""
    i = 0
    while i < len(command):
        ch = command[i]
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = ""
            elif ch == "\\" and quote == '"' and i + 1 < len(command):
                buf.append(command[i + 1])
                i += 1
            i += 1
            continue
        if ch in "'\"":
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if ch == "\\" and i + 1 < len(command):
            buf.append(ch)
            buf.append(command[i + 1])
            i += 2
            continue
        pair = command[i : i + 2]
        if pair in {"&&", "||"}:
            segments.append(Segment("".join(buf), operator))
            buf, operator = [], pair
            i += 2
            continue
        if ch in ";|":
            segments.append(Segment("".join(buf), operator))
            buf, operator = [], ch
            i += 1
            continue
        if ch == "&" and not (i > 0 and command[i - 1] in "<>") and command[i + 1 : i + 2] != ">":
            segments.append(Segment("".join(buf), operator))
            buf, operator = [], "&"
            i += 1
            continue
        buf.append(ch)
        i += 1
    if quote:
        return [], "its quotes do not pair"
    segments.append(Segment("".join(buf), operator))
    return segments, ""


def _unquoted(text: str) -> str:
    """The characters of ``text`` that sit outside quotes (escapes kept)."""
    out: list[str] = []
    quote = ""
    for ch in text:
        if quote:
            if ch == quote:
                quote = ""
            continue
        if ch in "'\"":
            quote = ch
            continue
        out.append(ch)
    return "".join(out)


_SAFE_REDIRECTS = re.compile(r"\s+2>&1\b|\s+2>/dev/null\b")
# `grep -rn x src --include=*.mjs`: a glob in a search filter's value can only expand to another
# filter of the same search, so on grep and rg it is read as typed. Braces, subshells and the rest
# still make the step uncheckable.
_READER_GLOB_VALUE = re.compile(r"(?:^|(?<=\s))--(?:include|exclude|exclude-dir|glob|iglob)=[^\s{}()<>~]*(?=\s|$)")


def _reader_glob_values_removed(bare: str) -> str:
    first = bare.split(maxsplit=1)[:1]
    if first and os.path.basename(first[0]) in {"grep", "rg"}:
        return _READER_GLOB_VALUE.sub(" ", bare)
    return bare


def uncheckable(segment: str) -> str:
    """Why the word reader cannot follow this segment, or an empty string."""
    raw = segment
    if "\n" in raw or "\r" in raw:
        return "it spans several lines"
    if "$" in raw or "`" in raw:
        return "it expands a variable or runs a nested command"
    if "\\" in raw:
        return "it uses an escape the reader does not decode"
    bare = _unquoted(_SAFE_REDIRECTS.sub("", raw))
    if re.search(r"[<>]", bare):
        return "it redirects input or output"
    if re.search(r"[*?\[\]]", _reader_glob_values_removed(bare)):
        return "it uses a glob"
    if re.search(r"[{}]", bare):
        return "it uses brace expansion"
    if re.search(r"[()]", bare):
        return "it opens a subshell"
    if re.search(r"(^|\s)~", bare):
        return "it uses ~ home expansion"
    return ""


def words_of(segment: str) -> list[str] | None:
    try:
        return shlex.split(_SAFE_REDIRECTS.sub("", segment), posix=True)
    except ValueError:
        return None


_SYSTEM_BINS = frozenset({"/bin", "/usr/bin", "/usr/local/bin", "/opt/homebrew/bin"})


def plain_verb(word: str) -> str:
    """The program a first word names, or "" when its spelling could start something else.

    `A=/cat` is an assignment, and `./cat` or `tools/cat` is a file of the project: neither is the reader
    or runner its last path part is called. Only a bare word or a path in a system bin folder names a verb.
    """
    if not word or _ASSIGNMENT.match(word):
        return ""
    if "/" not in word:
        return word
    return os.path.basename(word) if os.path.dirname(word) in _SYSTEM_BINS else ""


def verb_hold(words: list[str]) -> str:
    """Hold reasons that depend on the parsed verb."""
    if not words:
        return "it has an empty step"
    first = words[0]
    if _ASSIGNMENT.match(first):
        return "an assignment before the verb still changes how it runs"
    base = os.path.basename(first)
    if first in PREFIX_VERBS or base in PREFIX_VERBS:
        return f"`{first}` runs or moves past another verb the reader does not follow"
    if base in SHELLS and any(word.startswith("-") and "c" in word for word in words[1:]):
        return "it starts a nested shell"
    for decoder, flags in _DECODERS:
        if base == decoder and (not flags or any(flag in words for flag in flags)):
            return "it decodes data that may become a command"
    if base == "cd" and len(words) > 1 and words[1] == "-":
        return "`cd -` goes to a folder the reader does not track"
    return ""


# --- protected-path scan ---------------------------------------------------------------------------


def _expand_user(word: str) -> Path | None:
    if word == "~" or word.startswith("~/"):
        homes = account_homes()
        return (homes[-1] if homes else Path.home()) / word[2:]
    return None


def resolve_word(word: str, cwd: Path) -> Path:
    expanded = _expand_user(word)
    if expanded is not None:
        return Path(os.path.normpath(expanded))
    path = Path(word)
    if not path.is_absolute():
        path = cwd / path
    return Path(os.path.normpath(path))


def _path_values(word: str) -> list[str]:
    """Every spelling of a path a word may carry: itself, after a redirect, after ``=``."""
    bare = re.sub(r"^\d*[<>]+&?", "", word)
    values = [] if word.startswith("-") else [bare]
    if "=" in bare:
        values.append(bare.split("=", 1)[1])
    attached = re.fullmatch(r"-[A-Za-z]([~/.].*)", word)
    if attached:
        values.append(attached.group(1))
    return values


def _scan_roots(words: list[str], cwd: Path) -> list[Path] | None:
    """The folders a recursive reader walks, or None when the reader does not recurse."""
    verb = os.path.basename(words[0])
    args = words[1:]
    operands = [w for w in args if not w.startswith("-")]
    letters = "".join(_short_letters(w) for w in args)
    named_pattern = any(w in {"-e", "--regexp", "-f", "--file"} or w.startswith(("--regexp=", "--file=")) for w in args)
    if verb in {"grep", "egrep", "fgrep"}:
        recurse = "r" in letters or "R" in letters or any(
            w in {"--recursive", "--dereference-recursive", "--directories=recurse", "-drecurse"} for w in args
        ) or any(w in {"-d", "--directories"} and args[i + 1 : i + 2] == ["recurse"] for i, w in enumerate(args))
        if not recurse:
            return None
        operands = [w for w in operands if w != "recurse"]
        if not named_pattern:
            operands = operands[1:]
    elif verb == "rg":
        if not named_pattern and "--files" not in args:
            operands = operands[1:]
    elif verb == "diff":
        if "r" not in letters and "R" not in letters and "--recursive" not in args:
            return None
    elif verb == "find":
        operands = []
        index = 0
        # Leading -H, -L, -P (link handling) and -D/-O options come before the start folders.
        while index < len(args) and (args[index] in {"-H", "-L", "-P"} or re.fullmatch(r"-O\d*", args[index])):
            index += 1
        while index < len(args) and args[index] == "-D":
            index += 2
        for w in args[index:]:
            if w.startswith(("-", "(", "!")):
                break
            operands.append(w)
    elif verb == "ls":
        if "R" not in letters and "--recursive" not in args:
            return None
    elif verb not in {"tree", "du"}:
        return None
    return [resolve_word(w, cwd) for w in operands] or [cwd]


def _recursive_home_scan(words: list[str], cwd: Path) -> bool:
    roots = _scan_roots(words, cwd)
    if not roots:
        return False
    homes = [*account_homes(), *_hermes_homes()]
    for root in roots:
        for home in homes:
            if _inside(home, root) or _inside(_real(home), _real(root)):
                return True
    return False


_FILTER_OPTIONS = frozenset({"--include", "--exclude", "--exclude-dir", "--glob", "--iglob"})


def _glob_filter_indices(words: list[str], cwd: Path) -> set[int]:
    """The words whose glob names files: a grep or rg search filter, and `git grep` pathspecs.

    A search pattern such as `'api.*key'` is a regex, not a file name, so it is never glob-stripped.
    """
    found: set[int] = set()
    if not words:
        return found
    verb = os.path.basename(words[0])
    if verb in {"grep", "egrep", "fgrep", "rg"}:
        for i, word in enumerate(words):
            option = word.split("=", 1)[0]
            if option in _FILTER_OPTIONS:
                found.add(i if "=" in word else i + 1)
            elif verb == "rg" and word == "-g":
                found.add(i + 1)
        return found
    if verb == "git":
        _, inner, _ = git_globals(words, cwd)
        if inner[1:2] != ["grep"]:
            return found
        offset = len(words) - len(inner)
        pattern = False
        k = 2
        while k < len(inner):
            item = inner[k]
            if item == "--":
                found.update(offset + rest for rest in range(k + 1, len(inner)))
                break
            if item == "-e" or item in {"-A", "-B", "-C"}:
                pattern = pattern or item == "-e"
                k += 2
                continue
            if not item.startswith("-"):
                if pattern:
                    found.add(offset + k)
                pattern = True
            k += 1
    return found


_SEARCH_VALUE_OPTIONS = frozenset({
    "-m", "-A", "-B", "-C", "-d", "-D", "-g", "-t", "-T", "-j", "-M", "-E", "-r",
    "--include", "--exclude", "--exclude-dir", "--glob", "--iglob", "--type", "--type-not",
    "--max-count", "--max-depth", "--context", "--after-context", "--before-context",
})


def _search_pattern_index(words: list[str], cwd: Path) -> int | None:
    """Where the regex sits in a grep, rg or `git grep` with no `-e` or `-f`, else None."""
    if not words:
        return None
    verb = os.path.basename(words[0])
    if verb == "git":
        _, inner, _ = git_globals(words, cwd)
        if inner[1:2] != ["grep"]:
            return None
        start, offset = 2, len(words) - len(inner)
        args = inner
    elif verb in {"grep", "egrep", "fgrep", "rg"}:
        start, offset, args = 1, 0, words
    else:
        return None
    if any(re.match(r"(-[ef]|--regexp|--file)(=|$)", w) or re.fullmatch(r"-[A-Za-z]*[ef].*", w) for w in args[start:] if w.startswith("-")):
        return None
    k = start
    while k < len(args):
        item = args[k]
        if item == "--":
            # grep and rg read the pattern after `--`; `git grep` reads pathspecs there.
            return offset + k + 1 if verb != "git" and k + 1 < len(args) else None
        if item in _SEARCH_VALUE_OPTIONS:
            k += 2
            continue
        if item.startswith("-"):
            k += 1
            continue
        return offset + k
    return None


def refusal_for(command: str, cwd: Path, *, extra_protected: tuple[Path, ...] = ()) -> str:
    """A refusal reason when the command names a protected path (cd followed)."""
    segments, problem = split_command(command)
    if problem:
        segments = [Segment(command, "")]
    current = cwd
    for segment in segments:
        words = words_of(segment.text)
        if words is None:
            words = segment.text.replace('"', "").replace("'", "").split()
        if words and words[0] == "cd" and len(words) == 1:
            return "bare `cd` goes to the real home"
        reading = bool(words) and reader_allowed(words)
        if reading and _recursive_home_scan(words, current):
            return "it searches a home folder (or a folder above one) recursively"
        if words and words[0] == "git":
            target, inner, _ = git_globals(words, current)
            history = git_grep_revisions(inner[2:], target or current) if inner[1:2] == ["grep"] else []
            if history:
                return (
                    f"its `git grep` names `{history[0]}`, which is no file or folder here, so git would read it as a "
                    "revision and search git history, which can hold secrets the files no longer do; "
                    "search the working tree instead"
                )
        filters = _glob_filter_indices(words, current)
        pattern_at = _search_pattern_index(words, current) if reading else None
        for index, word in enumerate(words):
            if index == pattern_at and not os.path.lexists(resolve_word(word, current)):
                # A search regex such as `'.env.*'` names no file; a real file there is still checked.
                continue
            if word.startswith("~") and not (word == "~" or word.startswith("~/")):
                return "`~user` names another account's home"
            if word.startswith("-") and "=" not in word and not re.fullmatch(r"-[A-Za-z][~/.].*", word):
                continue
            values = _path_values(word)
            # A search filter or pathspec such as `--include=.env*` or `'*.pem'` matches a secret's
            # name once its glob is set aside, so that name is checked too. Only filter values and
            # `git grep` pathspecs: a search pattern like `'api.*key'` is a regex, not a name.
            if index in filters:
                values.extend(re.sub(r"[*?\[\]]", "", value) for value in list(values) if re.search(r"[*?\[\]]", value))
            if words[0] == "git" and ":" in word and not word.startswith("-"):
                # `git show REV:path` and `git cat-file -p REV:path` print a tracked file.
                values.append(word.split(":", 1)[1])
                values.append(word.rsplit(":", 1)[1])
            for value in values:
                if not value or value.startswith(("http://", "https://")):
                    continue
                target = resolve_word(value, current)
                reason = protected_reason(target, extra=extra_protected, reading=reading)
                if reason:
                    return f"it touches {reason}"
        if words and words[0] == "cd" and len(words) >= 2 and words[1] != "-":
            current = resolve_word(words[1], current)
    return ""


# --- B allowlist -------------------------------------------------------------------------------


def _dangling_on_path(path: Path, root: Path) -> bool:
    """True when the path or any of its ancestors is a link whose target is missing."""
    probe = path
    while True:
        if os.path.lexists(probe) and not os.path.exists(probe):
            return True
        if probe == probe.parent or not _inside(probe, root):
            return False
        probe = probe.parent


def _local_path(path: Path, root: Path) -> bool:
    real_root = _real(root)
    if _dangling_on_path(path, root):
        return False
    if git_internal(path) or protected_reason(path):
        return False
    real = _real(path)
    return _inside(path, root) and _inside(real, real_root)


def _holds_state(path: Path) -> bool:
    """A path that is, holds or lies in a `.hermes` or `.git` folder (any case)."""
    if any(_fold(part) in {".hermes", ".git"} for part in path.parts):
        return True
    try:
        return any(_fold(entry.name) in {".hermes", ".git"} for entry in path.iterdir()) if path.is_dir() else False
    except OSError:
        return True


def _link_dotdot(word: str, cwd: Path) -> bool:
    """True when a path word steps `..` out of a link. The shell follows the link first, so the real folder is
    the link target's parent, while the lexical form (`resolve_word`) lands in the folder that holds the link."""
    parts = Path(word).parts
    if ".." not in parts:
        return False
    here = Path("/") if word.startswith("/") else cwd
    for part in parts:
        if part == "/":
            continue
        if part == "..":
            if os.path.islink(here):
                return True
            here = here.parent
        else:
            here = here / part
    return False


def _b_segment(words: list[str], cwd: Path, root: Path) -> tuple[bool, Path]:
    verb, args = words[0], words[1:]
    if any(_link_dotdot(item, cwd) for item in args if not item.startswith("-")):
        return False, cwd
    if verb == "cd":
        if len(args) != 1:
            return False, cwd
        target = resolve_word(args[0], cwd)
        return (target.is_dir() and _local_path(target, root)), target
    if verb == "git":
        if len(args) < 2 or args[0] != "add":
            return False, cwd
        files = args[1:]
        if any(item.startswith("-") or item in {".", ".."} for item in files):
            return False, cwd
        for item in files:
            target = resolve_word(item, cwd)
            if not target.is_file() or not _local_path(target, root):
                return False, cwd
        return True, cwd
    if verb == "touch":
        if not args or any(item.startswith("-") for item in args):
            return False, cwd
        return all(_local_path(resolve_word(item, cwd), root) for item in args), cwd
    if verb == "mkdir":
        paths = [item for item in args if item != "-p"]
        if not paths or any(item.startswith("-") for item in paths):
            return False, cwd
        return all(_local_path(resolve_word(item, cwd), root) for item in paths), cwd
    if verb in {"cp", "mv"}:
        allowed = {"-r", "-R", "-p"} if verb == "cp" else set()
        paths = [item for item in args if item not in allowed]
        if len(paths) < 2 or any(item.startswith("-") for item in paths):
            return False, cwd
        *sources, destination = paths
        dest = resolve_word(destination, cwd)
        for source in sources:
            src = resolve_word(source, cwd)
            if not os.path.lexists(src) or not _local_path(src, root) or (verb == "mv" and _holds_state(src)):
                return False, cwd
            final = dest / src.name if dest.is_dir() and not dest.is_symlink() else dest
            if os.path.lexists(final) or not _local_path(final, root) or _holds_state(final):
                return False, cwd
        if len(sources) > 1 and not dest.is_dir():
            return False, cwd
        return True, cwd
    return False, cwd


def b_tier(command: str, cwd: Path, root: Path) -> bool:
    segments, problem = split_command(command)
    if problem or not segments:
        return False
    current = cwd
    for segment in segments:
        if segment.operator_before not in {"", "&&"}:
            return False
        words = words_of(segment.text)
        if not words or (words[0] not in B_VERBS and words[0] != "git"):
            return False
        ok, current = _b_segment(words, current, root)
        if not ok:
            return False
    return True


# --- direct allow ------------------------------------------------------------------------------


def _in_project_file(word: str, cwd: Path, root: Path) -> bool:
    target = resolve_word(word, cwd)
    return target.is_file() and _local_path(target, root)


_VENV_TOOL = re.compile(r"python3?(?:\.\d+)?|pytest")


def _venv_tool(word: str, cwd: Path, root: Path) -> str:
    """`python`, `python3` or `pytest` when the word is the project's own `.venv/bin/` or `venv/bin/` tool, else "".

    The folder must really lie inside the project (a `.venv` that is a link out of it does not count); the tool
    itself is normally a link to a system interpreter, so only its folder is resolved. No `..` and no assignment.
    """
    if _ASSIGNMENT.match(word) or "/" not in word or ".." in Path(word).parts:
        return ""
    path = resolve_word(word, cwd)
    if not _VENV_TOOL.fullmatch(path.name) or not path.is_file():
        return ""
    real_root = _real(root)
    for name in (".venv", "venv"):
        folder = root / name / "bin"
        if path.parent == folder and _inside(_real(folder), real_root):
            return "pytest" if path.name == "pytest" else ("python3" if path.name.startswith("python3") else "python")
    return ""


def runner_allowed(words: list[str], cwd: Path, root: Path) -> bool:
    """An in-project script runner: the only code the run starts without asking."""
    if not words:
        return False
    verb = plain_verb(words[0])
    args = words[1:]
    if not verb:
        # The project's own virtualenv keeps its test runners: `.venv/bin/python -m pytest|unittest` and `.venv/bin/pytest`.
        verb = _venv_tool(words[0], cwd, root)
        if verb in {"python", "python3"} and args[:2] not in (["-m", "pytest"], ["-m", "unittest"]):
            return False
    # A script runs bare: an extra argument such as `--write x` turns a check into a tool.
    if verb == "node":
        if args[:1] == ["--test"]:
            return all(not item.startswith("-") and _local_path(resolve_word(item, cwd), root) for item in args[1:])
        return len(args) == 1 and not args[0].startswith("-") and _in_project_file(args[0], cwd, root)
    if verb in {"python", "python3"}:
        if args[:2] in (["-m", "pytest"], ["-m", "unittest"]):
            return all(not item.startswith("-") or item in {"-q", "-v"} for item in args[2:])
        return len(args) == 1 and not args[0].startswith("-") and _in_project_file(args[0], cwd, root)
    if verb == "pytest":
        return all(not item.startswith("-") or item in {"-q", "-v", "-x"} for item in args)
    if verb == "npm":
        # The repo's own test and check scripts (C-1), run bare from a folder inside the project.
        own = args == ["test"] or (len(args) == 2 and args[0] == "run" and args[1] in _NPM_CHECK_SCRIPTS)
        return own and _inside(_real(cwd), _real(root)) and (cwd / "package.json").is_file()
    return False


_NPM_CHECK_SCRIPTS = frozenset({"test", "check", "lint", "build", "typecheck"})


_GIT_BRANCH_LIST_FLAGS = frozenset(
    {"--list", "-l", "-a", "--all", "-r", "--remotes", "-v", "-vv", "--verbose", "--show-current", "--no-color", "--color"}
)
_GIT_REFUSED_FLAGS = ("-c", "-C", "--output", "--ext-diff", "--exec-path", "--git-dir", "--work-tree", "--namespace")
# jq programs that read the process environment or name the files they read.
_JQ_ENV = re.compile(r"\$ENV|\$__loc__|\b(?:env|input_filename|halt_error)\b")
_FIND_ACTIONS = frozenset({"-exec", "-execdir", "-delete", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls", "-files0-from"})
# One sed command: an optional address or range, optionally negated, then p, d, q, Q, =, n, N
# or an s command whose flags never include w (write) or e (execute).
_SED_ADDRESS = r"(?:\d+|\$|/(?:[^/\\]|\\.)*/[IM]*)(?:,(?:\d+|\$|/(?:[^/\\]|\\.)*/[IM]*))?!?\s*"
_SED_SIMPLE = re.compile(rf"^(?:{_SED_ADDRESS})?[pdqQ=nN]$")
_SED_ADDRESSED_S = re.compile(rf"^(?:{_SED_ADDRESS})?s(.*)$", re.DOTALL)


def _sed_s_ok(body: str) -> bool:
    if not body or body[0] in "\\\n" or body[0].isalnum():
        return False
    delim, rest, parts, current, escaped = body[0], body[1:], [], "", False
    for char in rest:
        if escaped:
            current += char
            escaped = False
        elif char == "\\":
            current += char
            escaped = True
        elif char == delim and len(parts) < 2:
            parts.append(current)
            current = ""
        else:
            current += char
    return len(parts) == 2 and re.fullmatch(r"[gpiIm0-9]*", current) is not None


def _sed_script_ok(script: str) -> bool:
    for command in re.split(r"[;\n]", script):
        command = command.strip()
        if not command:
            continue
        if _SED_SIMPLE.match(command):
            continue
        matched = _SED_ADDRESSED_S.match(command)
        if not (matched and _sed_s_ok(matched.group(1))):
            return False
    return True


def _sed_allowed(words: list[str]) -> bool:
    scripts: list[str] = []
    operands: list[str] = []
    index = 1
    while index < len(words):
        word = words[index]
        if word in {"-e", "--expression"}:
            if index + 1 >= len(words):
                return False
            scripts.append(words[index + 1])
            index += 2
            continue
        if word.startswith("--expression="):
            scripts.append(word.split("=", 1)[1])
        elif word.startswith("-e") and len(word) > 2:
            scripts.append(word[2:])
        elif word in {"-n", "--quiet", "--silent", "-E", "-r", "--regexp-extended", "-u", "--unbuffered", "-s", "--separate", "-z", "--null-data", "--posix", "--"}:
            pass
        elif word.startswith("-"):
            return False
        else:
            operands.append(word)
        index += 1
    if not scripts:
        if not operands:
            return False
        scripts.append(operands.pop(0))
    return all(_sed_script_ok(script) for script in scripts)


# Long options that write a file or start a program. GNU tools accept any unique
# prefix (`--out` for `--output`), so a word that abbreviates one of these counts too.
_REFUSED_LONG_NAMES = ("output", "pre", "hostname-bin", "compress-program", "compile")


def _refused_long(word: str) -> bool:
    if not word.startswith("--") or len(word) == 2:
        return False
    name = word[2:].split("=", 1)[0]
    return bool(name) and any(full.startswith(name) for full in _REFUSED_LONG_NAMES)


def _names_from_list(word: str) -> bool:
    """`--files0-from=LIST` and `--files-from LIST` (any abbreviation of six letters or more) read file names from a list."""
    if not word.startswith("--"):
        return False
    name = word[2:].split("=", 1)[0]
    return len(name) >= 6 and any(full.startswith(name) for full in ("files0-from", "files-from"))


def _short_letters(word: str) -> str:
    """The option letters of a short cluster such as `-uo` (empty for long options and operands)."""
    if not word.startswith("-") or word.startswith("--"):
        return ""
    return re.match(r"-([A-Za-z]*)", word).group(1)


def _pattern_files_local(words: list[str]) -> bool:
    """grep and rg read patterns from `-f FILE`; such a file must be a plain path below the folder."""
    files: list[str] = []
    for index, word in enumerate(words[1:], start=1):
        if word.startswith("--file="):
            files.append(word.split("=", 1)[1])
        elif word == "--file" or re.fullmatch(r"-[A-Za-z]*f", word):
            files.append(words[index + 1] if index + 1 < len(words) else "")
        elif re.match(r"-[A-Za-z]*f.", word) and not word.startswith("--"):
            files.append(word[word.index("f") + 1 :])
    return all(f and not f.startswith(("/", "~")) and ".." not in Path(f).parts for f in files)


_GIT_GREP_FLAGS = frozenset({"-n", "-i", "-w", "-v", "-E", "-F", "-l", "-c", "--cached"})


def git_grep_allowed(args: list[str]) -> bool:
    """`git grep` as a plain search: listed flags, the pattern before the first `--`, then paths or revisions."""
    pattern = paths = dashdash = False
    i = 0
    while i < len(args):
        item = args[i]
        if item == "--" and not dashdash:
            if not pattern:
                return False
            dashdash = paths = True
            i += 1
            continue
        if paths:
            if item.startswith("-"):
                return False
            i += 1
            continue
        if item == "-e":
            if i + 1 >= len(args):
                return False
            pattern = True
            i += 2
            continue
        if item in {"-A", "-B", "-C"}:
            if i + 1 >= len(args) or not args[i + 1].isdigit():
                return False
            i += 2
            continue
        if item in _GIT_GREP_FLAGS or re.fullmatch(r"-[ABC]\d+|-[niwvEFlc]+", item):
            i += 1
            continue
        if item.startswith("-"):
            return False
        if pattern:
            paths = True
        pattern = True
        i += 1
    return pattern


def git_grep_revisions(args: list[str], folder: Path) -> list[str]:
    """The operands of a `git grep` that name a revision rather than a path in ``folder``.

    After the pattern and before `--`, git reads a word as a revision when no such path
    exists; a revision searches history, which can still hold a secret the files no longer do.
    """
    revisions: list[str] = []
    pattern = False
    i = 0
    while i < len(args):
        item = args[i]
        if item == "--":
            break
        if item == "-e" or item in {"-A", "-B", "-C"}:
            pattern = pattern or item == "-e"
            i += 2
            continue
        if item.startswith("-"):
            i += 1
            continue
        if pattern and not os.path.lexists(resolve_word(item, folder)):
            revisions.append(item)
        pattern = True
        i += 1
    return revisions


_GH_READ_VERBS = frozenset({("pr", "list"), ("pr", "view"), ("run", "view")})


def gh_reader_allowed(words: list[str]) -> bool:
    """`gh api <path>` as a GET, `gh pr list`, `gh pr view` and `gh run view`, with --json, --jq and -R only."""
    if len(words) < 2 or plain_verb(words[0]) != "gh":
        return False
    api = words[1] == "api"
    if not api and tuple(words[1:3]) not in _GH_READ_VERBS:
        return False
    args = words[2:] if api else words[3:]
    positional = 0
    i = 0
    while i < len(args):
        item = args[i]
        name, eq, attached = item.partition("=") if item.startswith("--") else (item, "", "")
        if name in {"--json", "--jq", "-R", "--repo"} or (api and name in {"-X", "--method"}):
            value = attached if eq else (args[i + 1] if i + 1 < len(args) else None)
            if value is None or (name in {"-X", "--method"} and value.upper() != "GET"):
                return False
            if name == "--jq" and _JQ_ENV.search(value):
                return False
            i += 1 if eq else 2
            continue
        if item.startswith("-"):
            return False
        positional += 1
        i += 1
    return positional == 1 if api else positional <= (0 if words[2] == "list" else 1)


def git_globals(words: list[str], cwd: Path) -> tuple[Path | None, list[str], bool]:
    """Leading `git -C <dir>` and `--no-pager`: the folder git reads (None for the current one), the
    command without them, and False when a `-C` names no folder."""
    i, target = 1, None
    while i < len(words) and words[i] in {"-C", "--no-pager"}:
        if words[i] == "-C":
            if i + 1 >= len(words) or not words[i + 1].strip():
                return target, ["git", *words[i + 2 :]], False
            target = resolve_word(words[i + 1], target or cwd)
            i += 2
        else:
            i += 1
    return target, ["git", *words[i:]], True


def _own_goal_propose(words: list[str], cwd: Path, root: Path) -> bool:
    """`hermes lithermes goal propose plans/<name>.md` when the call runs nothing the guard would park.

    `propose` really runs the plan's `check:` once, so the call runs at once only for one plan path below the
    project (a plain file, no link, no flag, no second word) whose `check:` line is absent or is itself a command
    `runner_allowed` lets run. A plan that names any other check parks the call like any other step.
    """
    if words[:4] != ["hermes", "lithermes", "goal", "propose"] or len(words) != 5:
        return False
    plan = Path(words[4])
    if (
        words[4].startswith(("-", "~")) or plan.is_absolute() or ".." in plan.parts
        or plan.suffix != ".md" or plan.parts[:1] != ("plans",)
    ):
        return False
    path = resolve_word(words[4], cwd)
    try:
        if path.is_symlink() or not path.is_file() or not _local_path(path, root) or path.stat().st_size > 1_000_000:
            return False
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    try:
        from . import goal_pipeline
    except ImportError:
        import goal_pipeline  # type: ignore
    done = goal_pipeline.parse_done_when(text)
    if not done["ok"]:
        return True
    check = str(done["check"])
    check_words = words_of(check)
    return bool(check_words) and not uncheckable(check) and not verb_hold(check_words) and runner_allowed(check_words, cwd, root)


def _own_plan_check(words: list[str], cwd: Path, root: Path) -> bool:
    """`hermes lithermes plan check <plan>` for one plan of the project: it only reads the plan, never runs its check.

    The plan is a path under `plans/` or a bare plan name; a flag, `~`, `..`, an absolute path, a link, a missing
    file or a second word parks the call like any other step.
    """
    if words[:4] != ["hermes", "lithermes", "plan", "check"] or len(words) != 5:
        return False
    word = words[4]
    candidates = [word] if "/" in word else [f"plans/{word}", f"plans/{word}.md"]
    for candidate in candidates:
        plan = Path(candidate)
        if (
            candidate.startswith(("-", "~")) or plan.is_absolute() or ".." in plan.parts
            or plan.suffix != ".md" or plan.parts[:1] != ("plans",)
        ):
            continue
        path = resolve_word(candidate, cwd)
        try:
            if not path.is_symlink() and path.is_file() and _local_path(path, root) and path.stat().st_size <= 1_000_000:
                return True
        except OSError:
            continue
    return False


def _ls_remote_allowed(inner: list[str]) -> bool:
    """`git ls-remote` with listed flags and one remote name or path; `ext::` transports run programs."""
    args = inner[2:]
    operands = [item for item in args if not item.startswith("-")]
    return len(operands) == 1 and "::" not in operands[0] and all(
        item in _LS_REMOTE_FLAGS for item in args if item.startswith("-")
    )


_STATUS_LABEL = re.compile(r'[ \t]*echo "[A-Za-z][A-Za-z0-9_-]*:\$\?"[ \t]*')


def status_label(text: str) -> bool:
    """`echo "<label>:$?"` with a literal word label: `$?` is the only `$` and nothing follows the closing quote."""
    return _STATUS_LABEL.fullmatch(text) is not None


def network_read_chain(command: str, cwd: Path, root: Path, read_roots: tuple[Path, ...] = ()) -> bool:
    """True for a `&&` chain of reads, plain `echo` labels and at least one read-only `git ls-remote`.

    A read part may be followed by `; echo "<label>:$?"` (see `status_label`), the exit-code label models
    like to add, but only when no `cd` part came before it; any other `;` keeps the chain out. Such a chain
    only looks at the remote, so it parks as [B];
    a chain that also holds any other step (a push, a fetch, a write) is not one and parks as that step's own tier.
    """
    segments, problem = split_command(command)
    if problem or not segments:
        return False
    labels = [status_label(s.text) for s in segments]
    for index, segment in enumerate(segments):
        if labels[index]:
            if segment.operator_before != ";" or index == 0 or labels[index - 1]:
                return False
        elif segment.operator_before not in {"", "&&"}:
            return False
    roots = (root, *read_roots)
    current = cwd
    seen = moved = False
    for segment, is_label in zip(segments, labels):
        if is_label:
            # A failing `cd` skips only up to the `;`, so the steps after a label would run in the start folder
            # while this reader judged them in the folder the `cd` named: after a `cd` no label is neutral.
            if moved:
                return False
            continue
        if uncheckable(segment.text):
            return False
        words = words_of(segment.text)
        if not words or verb_hold(words):
            return False
        if words[0] == "cd" and len(words) == 2:
            target = resolve_word(words[1], current)
            if _link_dotdot(words[1], current) or not target.is_dir() or not _inside_any(target, roots):
                return False
            current = target
            moved = True
            continue
        if words[0] == "echo":
            if any(re.fullmatch(r"-[neE]+", item) for item in words[1:]):
                return False
            continue
        if words[0] != "git":
            return False
        target, inner, named = git_globals(words, current)
        if not named or (target is not None and (not target.is_dir() or not _inside_any(target, roots))):
            return False
        if inner[1:2] == ["ls-remote"]:
            if not _ls_remote_allowed(inner):
                return False
            seen = True
        elif not reader_allowed(inner):
            return False
    return seen


def reader_allowed(words: list[str]) -> bool:
    """A command that only reads: no flag in it can write a file or start a program."""
    if not words:
        return False
    verb = plain_verb(words[0])
    if not verb:
        return False
    if verb == "node" and words[1:] in (["-v"], ["--version"]):
        return True
    if verb == "hermes":
        return words[0] == "hermes" and words[1:] in _OWN_CALLS
    if verb == "git":
        if len(words) >= 2 and words[1] == "grep":
            return git_grep_allowed(words[2:])
        if len(words) >= 2 and words[1] == "remote":
            return _local_git_remote(words[1:])
        if len(words) < 2 or words[1] not in GIT_READERS:
            return False
        if any(w == flag or w.startswith(flag + "=") or (flag == "--output" and w.startswith(flag)) for w in words for flag in _GIT_REFUSED_FLAGS):
            return False
        if any(_refused_long(w) for w in words[2:]):
            return False
        return words[1] != "branch" or all(w in _GIT_BRANCH_LIST_FLAGS for w in words[2:])
    if verb not in READERS:
        return False
    if any(
        w.startswith(("--output", "--hostname-bin")) or w == "--pre" or w.startswith("--pre=") or _refused_long(w) or _names_from_list(w)
        for w in words[1:]
    ):
        return False
    if verb == "jq" and any(
        w in {"-f", "--from-file"} or (not w.startswith("-") and _JQ_ENV.search(w)) for w in words[1:]
    ):
        return False
    if verb == "find" and any(w in _FIND_ACTIONS for w in words):
        return False
    if verb == "sed":
        return _sed_allowed(words)
    if verb in {"sort", "tree"} and any(w.startswith("-o") or "o" in _short_letters(w) for w in words[1:]):
        return False
    if verb == "sort" and any(w.startswith("--compress") for w in words[1:]):
        return False
    if verb in {"grep", "rg"} and not _pattern_files_local(words):
        return False
    if verb == "uniq" and len([w for w in words[1:] if not w.startswith("-") or w == "-"]) > 1:
        return False
    if verb == "file" and any(w == "-C" or w == "--compile" or "C" in _short_letters(w) or "f" in _short_letters(w) for w in words[1:]):
        return False
    return True


def _inside_any(path: Path, roots: tuple[Path, ...]) -> bool:
    real = _real(path)
    return any(_inside(real, _real(root)) for root in roots)


def direct_allowed(
    command: str,
    cwd: Path,
    root: Path,
    *,
    charter: dict | None = None,
    read_roots: tuple[Path, ...] = (),
    owner: bool = True,
) -> bool:
    """Reads and the repo's own checks that run at once.

    A folder a read moves to (`cd <dir> &&`, `git -C <dir>`) lies in the project or in
    ``read_roots`` (the charter repo and the folders granted to the run). GitHub reads run
    only for the session that owns the run.
    """
    segments, problem = split_command(command)
    if problem or not segments:
        return False
    if charter_commit_allowed(command, cwd, root, charter):
        return True
    roots = (root, *read_roots)
    current = cwd
    for index, segment in enumerate(segments):
        if uncheckable(segment.text):
            return False
        words = words_of(segment.text)
        if not words or verb_hold(words):
            return False
        if index and segment.operator_before == "|":
            if not reader_allowed(words):
                return False
            continue
        if index and segment.operator_before != "&&":
            return False
        if words[0] == "cd" and len(words) == 2:
            target = resolve_word(words[1], current)
            if _link_dotdot(words[1], current) or not target.is_dir() or not _inside_any(target, roots):
                return False
            current = target
            continue
        if words[0] == "git":
            target, inner, named = git_globals(words, current)
            if not named or (target is not None and (not target.is_dir() or not _inside_any(target, roots))):
                return False
            if inner != words:
                if not reader_allowed(inner):
                    return False
                continue
        if gh_reader_allowed(words):
            if not owner:
                return False
            continue
        if not (
            reader_allowed(words) or runner_allowed(words, current, root)
            or _own_goal_propose(words, current, root) or _own_plan_check(words, current, root)
        ):
            return False
    return True


_OUTSIDE_READ = (
    "it reads a folder outside the project, the charter repo and the folders granted to this run. "
    "If a row needs that folder, add a `BLOCKED: <reason>` line under it and continue with the next row; do not stop to ask"
)


def read_refusal(
    command: str, cwd: Path, root: Path, *, read_roots: tuple[Path, ...] = (), owner: bool = True
) -> str:
    """Why a read the guard will not run is refused, or "" when the command is not a read.

    A stored read would run later in the user's shell, where its output never reaches the
    model, so a read is refused with its reason and never parked. Anything that is not a
    plain read (a write, a push, `gh api -X POST`) gets "" and parks as before.
    """
    segments, problem = split_command(command)
    if problem or not segments or any(s.operator_before not in {"", "&&", "|"} for s in segments):
        return ""
    roots = (root, *read_roots)
    current = cwd
    reason = ""
    for index, segment in enumerate(segments):
        words = words_of(segment.text)
        if uncheckable(segment.text) or not words:
            return ""
        if words[0] == "cd" and len(words) == 2 and index == 0 and len(segments) > 1 and words[1] != "-":
            current = resolve_word(words[1], current)
            if not current.is_dir() or not _inside_any(current, roots):
                reason = reason or _OUTSIDE_READ
            continue
        if words[0] == "git":
            target, inner, named = git_globals(words, current)
            sub = inner[1] if len(inner) > 1 else ""
            if sub != "grep" and sub != "remote" and sub not in GIT_READERS:
                return ""
            if sub != "grep" and not reader_allowed(inner):
                return ""
            if not named:
                reason = reason or "its `git -C` names no folder"
            elif target is not None and (not target.is_dir() or not _inside_any(target, roots)):
                reason = reason or _OUTSIDE_READ
            elif sub == "grep" and not git_grep_allowed(inner[2:]):
                reason = reason or (
                    "its `git grep` is not a plain search: use only -n -i -w -v -E -F -l -c, -A/-B/-C <n>, "
                    "-e <pattern> and --cached, with the pattern before the first `--`"
                )
            continue
        if gh_reader_allowed(words):
            if not owner:
                reason = reason or "a GitHub read runs only in the session that owns this run, never in a delegated child"
            continue
        if not reader_allowed(words):
            return ""
    return reason


# --- charter commit ----------------------------------------------------------------------------


def current_branch(repo: Path) -> str:
    git = repo / ".git"
    try:
        if git.is_file():
            text = git.read_text(encoding="utf-8").strip()
            if not text.startswith("gitdir:"):
                return ""
            gitdir = Path(text.split(":", 1)[1].strip())
            git = gitdir if gitdir.is_absolute() else (repo / gitdir)
        head = (git / "HEAD").read_text(encoding="utf-8").strip()
    except OSError:
        return ""
    prefix = "ref: refs/heads/"
    return head[len(prefix) :] if head.startswith(prefix) else ""


def _git_toplevel(start: Path) -> Path | None:
    probe = _real(start)
    while True:
        if (probe / ".git").exists():
            return probe
        if probe == probe.parent:
            return None
        probe = probe.parent


_COMMIT_FLAGS_WITH_VALUE = {"-m", "-F", "--message", "--file"}
_COMMIT_FLAGS = {"-a", "-q", "--all", "--quiet"}


def charter_commit_allowed(command: str, cwd: Path, root: Path, charter: dict | None) -> bool:
    verdict = charter_commit_verdict(command, cwd, root, charter)
    return verdict is not None and verdict.kind == "allow"


def _chartered_repo(here: Path, charter: dict) -> Path | None:
    repo = _git_toplevel(here) if here.is_dir() else None
    if repo is None or _fold(str(repo)) != _fold(str(_real(Path(charter["repo"])))):
        return None
    return repo if current_branch(repo) == charter["branch"] else None


def charter_commit_verdict(
    command: str, cwd: Path, root: Path, charter: dict | None, *, message_dirs: tuple[Path, ...] = ()
) -> Verdict | None:
    """The charter's answer for ``git add <named files>`` and ``git commit -m ...``; None when it grants nothing.

    The steps may run in the repo's folder, after one leading ``cd <repo>``, or as
    ``git -C <repo> add|commit``, always on the charter branch. Pathspec magic (``:/``)
    is refused. A ``-F`` message file must lie in the repo or a run folder: a secret
    file is refused and any other file parks the commit with its resolved path.
    """
    if not charter or not charter.get("branch") or not charter.get("repo"):
        return None
    segments, problem = split_command(command)
    if problem or not segments or any(s.operator_before not in {"", "&&"} for s in segments):
        return None
    current = cwd
    committed = staged = False
    park = ""
    for index, segment in enumerate(segments):
        # shlex keeps `-m x>f` as one word, but the shell reads the `>` as a redirect: an unquoted
        # redirect, glob, brace or `~` anywhere in the step means the charter grants nothing.
        if "$" in segment.text or "`" in segment.text or "\\" in segment.text or uncheckable(segment.text):
            return None
        words = words_of(segment.text)
        if not words:
            return None
        if words[0] == "cd" and index == 0 and len(words) == 2 and len(segments) > 1:
            current = resolve_word(words[1], cwd)
            if _chartered_repo(current, charter) is None:
                return None
            continue
        if words[0] != "git" or len(words) < 2:
            return None
        rest, here = words[1:], current
        if rest[0] == "-C":
            if len(rest) < 3 or not rest[1].strip():
                return None
            here, rest = resolve_word(rest[1], current), rest[2:]
        repo = _chartered_repo(here, charter)
        if repo is None:
            return None
        if rest[0] == "add":
            if any(item.startswith(":") for item in rest[1:]):
                return Verdict("refused", "it stages through a git pathspec (`:/`, `:(glob)` and the like), which reaches past the named files")
            ok, _ = _b_segment(["git", *rest], here, repo)
            if not ok:
                return None
            staged = True
            continue
        if rest[0] != "commit" or committed:
            return None
        flags = rest[1:]
        i = 0
        while i < len(flags):
            item = flags[i]
            if item in _COMMIT_FLAGS_WITH_VALUE:
                if i + 1 >= len(flags):
                    return None
                if item in {"-F", "--file"}:
                    message = _real(resolve_word(flags[i + 1], here))
                    reason = protected_reason(message)
                    if reason:
                        return Verdict("refused", f"its commit message file is {reason}")
                    if not (_inside(message, repo) or any(_inside(message, _real(folder)) for folder in message_dirs)):
                        park = f"its commit message file {message} lies outside the repo and the run folder"
                i += 2
                continue
            if item in _COMMIT_FLAGS or re.fullmatch(r"-[aq]+", item):
                i += 1
                continue
            if re.fullmatch(r"-[aq]*m", item) and i + 1 < len(flags):
                i += 2
                continue
            return None
        committed = True
    if not (committed or staged):
        return None
    return Verdict("X", park, outward=False) if park else Verdict("allow")


# --- split hint for shape-refused self-checks ----------------------------------------------------


_HARMLESS = frozenset({"echo", "printf", "true", "false", ":"})


def split_hint(command: str, cwd: Path, root: Path) -> list[str]:
    """Parts to run one by one when a self-check was refused only for its shape."""
    stripped = _SAFE_REDIRECTS.sub("", command)
    parts = [part.strip() for part in re.split(r"\s*(?:&&|\|\||;)\s*", stripped)]
    if len(parts) < 2 and stripped == command:
        return []
    kept: list[str] = []
    for part in parts:
        if not part:
            return []
        words = words_of(part)
        if not words:
            return []
        if words[0] in _HARMLESS:
            # Dropped only while it can neither write a file nor feed another command.
            if any(mark in part for mark in (">", "|", "<")):
                return []
            continue
        if "$" in part or "`" in part or not direct_allowed(part, cwd, root):
            return []
        kept.append(part)
    return kept


# --- outward classification for completion -----------------------------------------------------


_LOCAL_VERBS = frozenset({"node", "python", "python3", "deno", "touch", "mkdir", "cp", "mv", "cat", "echo", "ls", "cd", "printf"})


def _local_git_remote(args: list[str]) -> bool:
    """`git remote`, `git remote -v` and `git remote get-url` read only the local config.

    `git remote show`, `update` and `prune` reach the remote, and the other forms write config.
    """
    if not args or args[0] != "remote":
        return False
    rest = args[1:]
    if all(word in {"-v", "--verbose"} for word in rest):
        return True
    if rest[:1] == ["get-url"]:
        names = [word for word in rest[1:] if word not in {"--push", "--all"}]
        return len(names) == 1 and not names[0].startswith("-")
    return False


def outward(command: str, root: Path) -> bool:
    """True when a parked step may reach outside the project or cannot be undone.

    Such a step keeps a finished run in wrap-up instead of being set aside.
    """
    segments, problem = split_command(command)
    if problem or not segments:
        return True
    for segment in segments:
        words = words_of(segment.text) or segment.text.split()
        if not words:
            continue
        verb = os.path.basename(words[0])
        if verb == "git" and _local_git_remote(words[1:]):
            continue
        if verb not in _LOCAL_VERBS:
            return True
        for word in words[1:]:
            if ".." in Path(word).parts:
                return True
            if word.startswith("/") and not _inside(Path(word), root):
                return True
    return False


def classify(
    command: str,
    cwd: Path,
    root: Path,
    *,
    charter: dict | None = None,
    extra_protected: tuple[Path, ...] = (),
    write_protected: tuple[Path, ...] = (),
    read_roots: tuple[Path, ...] = (),
    owner: bool = True,
) -> Verdict:
    """The guard's whole decision for one ``terminal`` command."""
    text = str(command or "")
    if not text.strip():
        return Verdict("held", "it is empty")
    refusal = (
        refusal_for(text, cwd, extra_protected=extra_protected)
        or _settings_write_refusal(text, cwd, write_protected)
        or _hermes_asks_refusal(text, cwd)
    )
    if refusal:
        return Verdict("refused", refusal)
    for path_word in _write_targets(text, cwd):
        if git_internal(path_word):
            return Verdict("refused", "it writes inside .git")
    chartered = charter_commit_verdict(text, cwd, root, charter, message_dirs=write_protected)
    if chartered is not None:
        return chartered
    if charter and charter.get("repo"):
        read_roots = (*read_roots, Path(charter["repo"]))
    if direct_allowed(text, cwd, root, charter=charter, read_roots=read_roots, owner=owner):
        return Verdict("allow")
    not_run = read_refusal(text, cwd, root, read_roots=read_roots, owner=owner)
    if not_run:
        return Verdict("refused", not_run)
    hint = split_hint(text, cwd, root)
    if hint:
        return Verdict("hint", "a self-check refused only for its shape", hint_parts=hint)
    if network_read_chain(text, cwd, root, read_roots):
        return Verdict("B", NETWORK_READ_WHY, outward=False)
    segments, problem = split_command(text)
    if problem:
        return Verdict("held", problem, outward=outward(text, root))
    for segment in segments:
        if not segment.text.strip():
            return Verdict("held", "it has an empty step", outward=outward(text, root))
        reason = uncheckable(segment.text)
        if not reason:
            words = words_of(segment.text)
            reason = "its quotes do not pair" if words is None else verb_hold(words)
        if reason:
            return Verdict("held", reason, outward=outward(text, root))
    if b_tier(text, cwd, root):
        return Verdict("B", outward=False)
    return Verdict("X", outward=outward(text, root))


def _write_targets(command: str, cwd: Path) -> list[Path]:
    """Paths a touch/mkdir/cp/mv step would write, for the ``.git`` refusal."""
    segments, _ = split_command(command)
    targets: list[Path] = []
    current = cwd
    for segment in segments:
        words = words_of(segment.text)
        if not words:
            continue
        if words[0] == "cd" and len(words) == 2:
            current = resolve_word(words[1], current)
            continue
        if words[0] in {"touch", "mkdir"}:
            targets.extend(resolve_word(w, current) for w in words[1:] if not w.startswith("-"))
        elif words[0] in {"cp", "mv"}:
            paths = [w for w in words[1:] if not w.startswith("-")]
            if paths:
                targets.append(resolve_word(paths[-1], current))
    return targets


def git_settings(path: Path) -> bool:
    """True for a path in a ``.git`` folder's ``hooks`` or its ``config`` (lexical or real)."""
    for candidate in (path, _real(path)):
        parts = [part.lower() for part in candidate.parts]
        for index, part in enumerate(parts[:-1]):
            if part == ".git" and parts[index + 1] in {"hooks", "config"}:
                return True
    return False


# Verbs that remove, move, relink or change the mode of the paths they name.
_MUTATING_ALL = frozenset({"mv", "rm", "rmdir", "unlink", "chmod", "chown", "chgrp", "chflags", "shred", "truncate"})
# Verbs whose last operand is the one written.
_MUTATING_LAST = frozenset({"cp", "ln", "install", "rsync"})


def _mutated_paths(words: list[str], cwd: Path) -> list[Path]:
    verb = os.path.basename(words[0])
    operands = [w for w in words[1:] if not w.startswith("-")]
    if verb in _MUTATING_ALL:
        return [resolve_word(w, cwd) for w in operands]
    if verb in _MUTATING_LAST and operands:
        return [resolve_word(operands[-1], cwd)]
    return []


def _settings_write_refusal(command: str, cwd: Path, write_protected: tuple[Path, ...]) -> str:
    """C-4: a step that is not a pure reader and names the run's state, git hooks or git config."""
    segments, problem = split_command(command)
    if problem:
        segments = [Segment(command, "")]
    current = cwd
    for segment in segments:
        words = words_of(segment.text)
        if words is None:
            words = segment.text.replace('"', "").replace("'", "").split()
        if not words:
            continue
        if words[0] == "cd" and len(words) == 2:
            current = resolve_word(words[1], current)
            continue
        redirects = [m.group(1) for m in re.finditer(r"\d*>+&?\s*([^\s;&|<>]+)", segment.text)]
        if reader_allowed(words) and not redirects:
            continue
        for target in _mutated_paths(words, current):
            for root in write_protected:
                if _inside(root, target) or _inside(_real(root), _real(target)):
                    return "it moves, removes or overwrites a folder that holds the run's own state"
        # A `git commit -F <file>` only reads its message file, so a message kept in the run folder is no write there.
        message_files = (
            {words[i + 1] for i in range(len(words) - 1) if words[i] in {"-F", "--file"}}
            if words[0] == "git" and "commit" in words
            else set()
        )
        for value in [*redirects, *(v for word in words[1:] for v in _path_values(word))]:
            if not value or value.startswith(("http://", "https://")):
                continue
            target = resolve_word(value, current)
            if value in message_files and not git_internal(target) and not git_settings(target):
                continue
            if git_settings(target):
                return "it writes git hooks or git config"
            if git_internal(target):
                return "it writes inside .git"
            for root in write_protected:
                if _inside(_real(target), _real(root)) or _inside(target, root):
                    return "it writes the run's own state"
    return ""


# Hermes always asks a person before write_file or patch lands in one of these, even under auto-approve (its
# protected agent-instruction gate): the four basenames in any folder, and a file directly inside a `.hermes`
# folder. An unattended run stops on that screen, so the guard refuses the write first, with a reason.
_HERMES_ASKS_NAMES = frozenset({"agents.md", "claude.md", "soul.md", ".cursorrules"})
HERMES_ASKS_REASON = (
    "Hermes asks a person before writing here, which stops an unattended run. "
    "Use `hermes lithermes plan check <plan>` to check a plan"
)


def hermes_asks_path(path: Path) -> bool:
    for candidate in {path, _real(path)}:
        if candidate.name.lower() in _HERMES_ASKS_NAMES or _fold(candidate.parent.name) == ".hermes":
            return True
    return False


# Verbs that write the file they name (all of its paths), and verbs whose last operand is written.
_WRITING_VERBS = frozenset({"tee", "touch", "truncate", "dd", "sed", "perl", "curl", "wget", "patch"})
_WRITING_TO_LAST = frozenset({"cp", "mv", "ln", "install", "rsync"})
_REDIRECT_TARGET = re.compile(r"\d*>+&?\s*([^\s;&|<>]+)")


def _written_values(words: list[str], text: str, cwd: Path) -> list[str]:
    values = [match.group(1).strip("'\"") for match in _REDIRECT_TARGET.finditer(text)]
    verb = os.path.basename(words[0])
    if verb in _WRITING_VERBS and not reader_allowed(words):
        values.extend(value for word in words[1:] for value in _path_values(word))
    elif verb in _WRITING_TO_LAST:
        operands = [word for word in words[1:] if not word.startswith("-")]
        if len(operands) > 1:
            destination = operands[-1]
            values.append(destination)
            # `cp a b .hermes/` and `mv a .hermes`: into a folder, each source keeps its name.
            if destination.endswith("/") or resolve_word(destination, cwd).is_dir():
                values.extend(f"{destination}/{Path(source).name}" for source in operands[:-1])
    return values


def _hermes_asks_refusal(command: str, cwd: Path) -> str:
    """A step that redirects, tees, copies or moves into a path Hermes always asks about."""
    segments, problem = split_command(command)
    if problem:
        segments = [Segment(command, "")]
    current = cwd
    for segment in segments:
        words = words_of(segment.text)
        if words is None:
            words = segment.text.replace('"', "").replace("'", "").split()
        if not words:
            continue
        if words[0] == "cd" and len(words) == 2:
            current = resolve_word(words[1], current)
            continue
        for value in _written_values(words, segment.text, current):
            if value and not value.startswith(("http://", "https://")) and hermes_asks_path(resolve_word(value, current)):
                return HERMES_ASKS_REASON
    return ""


def write_refusal(path: Path, root: Path, *, state_file: Path | None = None) -> str:
    """Why a write_file/patch target is refused outright, or an empty string."""
    reason = protected_reason(path)
    if reason:
        return f"it writes {reason}"
    if git_internal(path):
        return "it writes inside .git"
    if hermes_asks_path(path):
        return HERMES_ASKS_REASON
    if state_file is not None and (_inside(_real(path), _real(state_file.parent)) or _inside(path, state_file.parent)):
        return "it writes the run's own state"
    return ""
