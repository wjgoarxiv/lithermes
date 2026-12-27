"""What the zero-touch guard reads a second time, once it has refused a command as it was typed.

The guard's rules read text, so words that are only written somewhere (a Python here-doc that puts ``git push`` into a
document) and names that stand for a plain word (``for p in a b; do git -C lanes/$p log; done``) stop ordinary steps.
``plain_forms`` gives the commands that say the same thing plainly; the guard judges each of them by the same rules.

Nothing here makes a verdict, and nothing is guessed. The shell is read by a tokenizer and Python by ``ast``, both with
a short list of what they accept. Anything else gives None, and the refusal of the typed command stands.

``other_readings`` and ``folders_entered`` work the other way: they show the rules what a command can also mean (a
here-doc marker that opens nothing, a ``cd`` that may not have run), so more is refused, never less.
"""

from __future__ import annotations

import ast
import fnmatch
import itertools
import os
import re
import tempfile
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable

MAX_READ = 200_000
MAX_FORMS = 16
MAX_FORM_BYTES = 4096
MAX_TOTAL_BYTES = 3 * MAX_FORM_BYTES


class Unread(Exception):
    """The reader met something it does not follow."""


# --- the shell reader ----------------------------------------------------------------------------


@dataclass
class Word:
    start: int
    end: int = 0
    text: str = ""
    quotes: int = 0
    bare: bool = False  # some of it stands outside quotes
    expands: bool = False
    glob: bool = False  # an unquoted `*`, `?` or `[`


@dataclass
class Segment:
    words: list
    before: str
    after: str
    depth: int
    end: int


@dataclass
class Body:
    marker: Word
    words: list  # the list of its segment's words, by identity
    quoted: bool
    dash: bool
    start: int
    end: int
    after: int


@dataclass
class Use:
    start: int
    end: int
    name: str
    odd: bool  # `$p:h` and `$p[1]` are more than the name in zsh


@dataclass
class Shell:
    segments: list = field(default_factory=list)
    bodies: list = field(default_factory=list)
    uses: list = field(default_factory=list)
    made: list = field(default_factory=list)  # spans of `$(mktemp -d)`
    tokens: list = field(default_factory=list)  # Word or operator text, in order


_NAME = re.compile(r"\$(?:([A-Za-z_]\w*)|\{([A-Za-z_]\w*)\})", re.ASCII)
_HEREDOC_OPEN = re.compile(r"<<(-?)[ \t]*(?:(['\"])([A-Za-z_]\w*)\2|([A-Za-z_]\w*))(?=[\s;&|)>]|$)", re.ASCII)
_MAKES_FOLDER = re.compile(r"\$\(mktemp -d(?: -t [\w.-]+| (?:/tmp/)?[\w.-]+)?\)", re.ASCII)
_ASSIGN = re.compile(r"([A-Za-z_]\w*)(\+?)=([\s\S]*)", re.ASCII)


def read_shell(command: str) -> Shell | None:
    """The command as the shell splits it, or None when it holds something this reader does not follow (a
    substitution, a here-string, an open quote, an escape of the `$'…'` kind)."""
    try:
        return _read_shell(command)
    except Unread:
        return None


def _read_shell(command: str) -> Shell:
    if "\0" in command or "\r" in command:
        raise Unread
    shell = Shell()
    words: list = []
    word: Word | None = None
    before = ""
    depth = 0
    pending: list = []
    at, size = 0, len(command)

    def begin() -> Word:
        nonlocal word
        if word is None:
            word = Word(at)
        return word

    def close() -> None:
        nonlocal word
        if word is not None:
            word.end = at
            words.append(word)
            shell.tokens.append(word)
        word = None

    def cut(operator: str) -> None:
        nonlocal words, before
        close()
        if words:
            shell.segments.append(Segment(words, before, operator, depth, at))
        # An empty segment (`&&` then a newline) keeps the operator that really joins the two commands.
        if words or operator != "\n" or before == "":
            before = operator
        words = []
        if operator:
            shell.tokens.append(operator)

    def dollar() -> None:
        nonlocal at
        found = _NAME.match(command, at)
        if found:
            begin().expands = True
            word.text += found.group(0)
            follows = re.compile(r":[A-Za-z]|\[").match(command, found.end())
            shell.uses.append(Use(at, found.end(), found.group(1) or found.group(2), bool(follows)))
            at = found.end()
            return
        made = _MAKES_FOLDER.match(command, at)
        if made and word is not None and re.fullmatch(r"[A-Za-z_]\w*=", word.text, re.ASCII):
            shell.made.append((at, made.end()))
            word.expands = True
            word.text += made.group(0)
            at = made.end()
            return
        if command[at + 1:at + 2] and command[at + 1] in "({'\"[":
            raise Unread
        begin().expands = True
        word.text += "$"
        at += 1

    while at < size:
        ch, following = command[at], command[at + 1:at + 2]
        if ch == "`":
            raise Unread
        if ch == "\\":
            if not following:
                raise Unread
            if following != "\n":
                begin().text += following
                word.bare = True
            at += 2
        elif ch == "'":
            end = command.find("'", at + 1)
            if end < 0 or (pending and "\n" in command[at:end]):
                raise Unread
            begin().text += command[at + 1:end]
            word.quotes += 1
            at = end + 1
        elif ch == '"':
            begin().quotes += 1
            at += 1
            while command[at:at + 1] != '"':
                inner = command[at:at + 1]
                if not inner or inner == "`" or (inner == "\n" and pending):
                    raise Unread
                if inner == "$":
                    dollar()
                elif inner == "\\" and command[at + 1:at + 2] and command[at + 1] in '$`"\\\n':
                    if command[at + 1] != "\n":
                        word.text += command[at + 1]
                    at += 2
                else:
                    word.text += inner
                    at += 1
            at += 1
        elif ch == "$":
            dollar()
            word.bare = True
        elif ch == "#" and word is None:
            end = command.find("\n", at)
            end = size if end < 0 else end
            # Where comments are off, a quote or a here-doc marker in one would count.
            if re.search(r"['\"\\<$`;&|()]", command[at:end]):
                raise Unread
            at = end
        elif ch == "<" and following == "<":
            opened = _HEREDOC_OPEN.match(command, at)
            if not opened or (word is not None and not word.text.isdigit()):
                raise Unread
            close()
            marker = begin()
            marker.text = "<<"
            at = opened.end()
            close()
            pending.append((marker, words, opened))
        elif ch in "<>" and following == "(":
            raise Unread
        elif ch in "<>" or (ch == "&" and (following == ">" or command[at - 1:at] in {"<", ">"})) or (ch == "|" and command[at - 1:at] == ">"):
            begin().text += ch
            word.bare = True
            at += 1
        elif ch == "\n":
            cut("\n")
            at += 1
            for marker, owner, opened in pending:
                start = at
                while True:
                    if at >= size:
                        raise Unread
                    stop = command.find("\n", at)
                    stop = size if stop < 0 else stop
                    line = command[at:stop]
                    if (line.lstrip("\t") if opened.group(1) else line) == (opened.group(3) or opened.group(4)):
                        after = min(size, stop + 1)
                        shell.bodies.append(Body(marker, owner, bool(opened.group(2)), bool(opened.group(1)), start, at, after))
                        at = after
                        break
                    at = stop + 1
            pending = []
        elif ch in ";&|()":
            if ch == "(" and (following == "(" or word is not None):
                raise Unread
            operator = ch * 2 if following == ch and ch not in "()" else "|&" if ch == "|" and following == "&" else ch
            cut(operator)
            depth += {"(": 1, ")": -1}.get(ch, 0)
            at += len(operator)
        elif ch.isspace():
            close()
            at += 1
        else:
            begin().text += ch
            word.bare = True
            word.glob = word.glob or ch in "*?["
            at += 1
    if pending:
        raise Unread
    cut("")
    return shell


_KEYWORDS = frozenset({"do", "then", "else", "elif", "if", "while", "until", "!", "{", "}", "done", "fi", "time"})


def _command_words(words: list) -> list:
    return list(itertools.dropwhile(lambda word: word.text in _KEYWORDS and not word.quotes, words))


def _operands(words: list) -> list:
    """The words of a command past its redirects and their targets."""
    out = []
    for at, word in enumerate(words):
        if re.match(r"(?:\d*|&)[<>]", word.text) and not word.quotes:
            continue
        if at and not words[at - 1].quotes and re.fullmatch(r"(?:\d*|&)(?:<|>>?|>\||<>|[<>]&)", words[at - 1].text):
            continue
        out.append(word)
    return out


def _edited(command: str, edits: list) -> str:
    for start, end, text in sorted(edits, reverse=True):
        command = command[:start] + text + command[end:]
    return command


# --- Python that only reads and writes files it names ----------------------------------------------

_PY_MODULES = {
    "re": frozenset({"sub", "subn", "findall", "finditer", "search", "match", "fullmatch", "split", "escape", "compile"}),
    "json": frozenset({"load", "loads", "dump", "dumps"}),
    "textwrap": frozenset({"dedent", "indent", "fill", "wrap", "shorten"}),
    "pathlib": frozenset({"Path"}),
}
_PY_CONSTANTS = {"re": frozenset({"M", "MULTILINE", "S", "DOTALL", "I", "IGNORECASE", "X", "VERBOSE", "A", "ASCII", "U", "UNICODE"})}
_PY_BUILTINS = frozenset({
    "print", "open", "len", "str", "int", "float", "bool", "sorted", "reversed", "enumerate", "range", "zip", "sum", "min",
    "max", "any", "all", "list", "dict", "set", "tuple", "repr", "abs", "round",
})
# Methods of text, numbers, containers, matches and files. None of them starts a program or names a file.
_PY_METHODS = frozenset({
    "split", "rsplit", "splitlines", "partition", "rpartition", "strip", "lstrip", "rstrip", "join", "count", "find", "rfind",
    "index", "rindex", "startswith", "endswith", "lower", "upper", "title", "capitalize", "casefold", "center", "ljust", "rjust",
    "zfill", "isdigit", "isalpha", "isalnum", "isspace", "isupper", "islower", "removeprefix", "removesuffix", "encode", "decode",
    "append", "extend", "insert", "pop", "get", "items", "keys", "values", "setdefault", "update", "add", "discard", "sort",
    "reverse", "copy", "clear", "group", "groups", "groupdict", "span", "start", "end", "sub", "subn", "findall", "finditer",
    "search", "match", "fullmatch", "read", "readline", "readlines", "write", "writelines", "close", "flush",
})
_PY_PATH_METHODS = {
    "read_text": "r", "read_bytes": "r", "write_text": "w", "write_bytes": "w", "exists": "", "is_file": "", "is_dir": "",
}
_PY_PATH = re.compile(r"[\w.@+/][\w.@+/-]*")
_MAX_VALUES = 32


class _Python:
    """One pass over the tree with a list of what is accepted; anything else raises ``Unread``.

    A name stands for every value it is given anywhere in the code, so the order of the statements does not matter. A
    file may be opened only when each value its path can have is known."""

    def __init__(self, tree: ast.Module, code: str):
        self.code = code
        self.reads: list[str] = []
        self.writes: list[str] = []
        self.modules: dict[str, str] = {}
        self.functions: dict[str, tuple[str, str]] = {}
        self.names: dict[str, list] = {}  # name -> the expressions it is set to; None for one that is only data
        self.known: dict[int, ast.AST] = {}
        self._bind_all(tree)
        taken = [*self.modules, *self.functions, *self.names]
        if len(taken) != len(set(taken)) or any(name in _PY_BUILTINS or name.startswith("__") for name in taken):
            raise Unread
        for statement in tree.body:
            self._statement(statement)

    # What each name stands for.
    def _bind(self, target: ast.AST, value) -> None:
        if isinstance(target, ast.Name):
            self.names.setdefault(target.id, []).append(value)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for item in target.elts:
                self._bind(item, None)
        elif not isinstance(target, ast.Subscript):
            raise Unread

    def _bind_all(self, tree: ast.Module) -> None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for name in node.names:
                    if name.name not in _PY_MODULES:
                        raise Unread
                    self._module(name.asname or name.name, name.name)
            elif isinstance(node, ast.ImportFrom):
                if node.level or node.module not in _PY_MODULES:
                    raise Unread
                for name in node.names:
                    if name.name not in _PY_MODULES[node.module]:
                        raise Unread
                    wanted = (node.module, name.name)
                    if self.functions.setdefault(name.asname or name.name, wanted) != wanted:
                        raise Unread
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    self._bind(target, node.value)
            elif isinstance(node, ast.AugAssign):
                self._bind(node.target, None)
            elif isinstance(node, (ast.For, ast.comprehension)):
                listed = node.iter.elts if isinstance(node.iter, (ast.List, ast.Tuple)) else [None]
                for item in listed or [None]:
                    self._bind(node.target, item)
            elif isinstance(node, ast.With):
                for item in node.items:
                    if item.optional_vars is not None:
                        self._bind(item.optional_vars, None)
            elif isinstance(node, ast.Lambda):
                given = node.args
                if given.posonlyargs or given.kwonlyargs or given.vararg or given.kwarg or given.defaults:
                    raise Unread
                for each in given.args:
                    self.names.setdefault(each.arg, []).append(None)

    def _module(self, name: str, module: str) -> None:
        if self.modules.setdefault(name, module) != module:
            raise Unread

    # The values a path expression can have.
    def _values(self, node, seen: tuple = ()) -> list[str]:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return [node.value]
        if isinstance(node, ast.Name) and node.id in self.names and node.id not in seen:
            found = [value for each in self.names[node.id] for value in self._values(each, (*seen, node.id))]
        elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Div)):
            glue = "" if isinstance(node.op, ast.Add) else "/"
            left, right = self._values(node.left, seen), self._values(node.right, seen)
            if glue and any(value.startswith("/") for value in right):
                raise Unread
            found = [a + glue + b for a in left for b in right]
        elif isinstance(node, ast.Call) and self._called(node.func) == ("pathlib", "Path") and len(node.args) == 1 and not node.keywords:
            found = self._values(node.args[0], seen)
        else:
            raise Unread
        if not found or len(found) > _MAX_VALUES:
            raise Unread
        return found

    def _paths(self, node) -> list[str]:
        found = self._values(node)
        if not all(_PY_PATH.fullmatch(path) for path in found):
            raise Unread
        return found

    def _called(self, func) -> tuple[str, str] | None:
        if isinstance(func, ast.Name):
            return self.functions.get(func.id)
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id in self.modules:
            module = self.modules[func.value.id]
            if func.attr not in _PY_MODULES[module]:
                raise Unread
            return module, func.attr
        return None

    def _statement(self, node) -> None:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.Pass, ast.Break, ast.Continue)):
            return
        if isinstance(node, ast.Expr):
            self._value(node.value)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                self._target(target)
            self._value(node.value)
        elif isinstance(node, ast.AugAssign):
            self._target(node.target)
            self._value(node.value)
        elif isinstance(node, ast.Assert):
            self._value(node.test)
            self._value(node.msg)
        elif isinstance(node, (ast.If, ast.While)):
            self._value(node.test)
            self._statements(node.body, node.orelse)
        elif isinstance(node, ast.For) and node.type_comment is None:
            self._target(node.target)
            self._value(node.iter)
            self._statements(node.body, node.orelse)
        elif isinstance(node, ast.With):
            for item in node.items:
                self._value(item.context_expr)
                if item.optional_vars is not None:
                    self._target(item.optional_vars)
            self._statements(node.body)
        else:
            raise Unread

    def _statements(self, *blocks) -> None:
        for block in blocks:
            for statement in block:
                self._statement(statement)

    def _target(self, node) -> None:
        if isinstance(node, (ast.Tuple, ast.List)):
            for item in node.elts:
                self._target(item)
        elif isinstance(node, ast.Subscript):
            self._value(node.value)
            self._value(node.slice)
        elif not isinstance(node, ast.Name):
            raise Unread

    def _value(self, node) -> None:
        if node is None or isinstance(node, ast.Constant):
            return
        if isinstance(node, ast.Name):
            if node.id not in self.names:
                raise Unread  # a module, a function or a builtin is no plain value
        elif isinstance(node, ast.Call):
            self._call(node)
        elif isinstance(node, ast.Lambda):
            self._value(node.body)
        elif isinstance(node, ast.JoinedStr):
            self._joined(node)
        elif isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            for each in node.generators:
                if each.is_async:
                    raise Unread
                self._target(each.target)
                self._all([each.iter, *each.ifs])
            self._all([node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt])
        elif isinstance(node, ast.Attribute):
            module = self.modules.get(node.value.id) if isinstance(node.value, ast.Name) else None
            if module:
                if node.attr not in _PY_CONSTANTS.get(module, ()):
                    raise Unread
            elif node.attr in {"name", "stem", "suffix"}:
                self._value(node.value)
            else:
                raise Unread
        elif isinstance(node, (ast.BinOp, ast.BoolOp, ast.UnaryOp, ast.Compare, ast.IfExp, ast.Subscript, ast.Slice, ast.List, ast.Tuple, ast.Set, ast.Dict)):
            self._all(child for child in ast.iter_child_nodes(node) if isinstance(child, ast.expr))
        else:
            raise Unread

    def _all(self, nodes) -> None:
        for node in nodes:
            self._value(node)

    def _joined(self, node: ast.JoinedStr) -> None:
        # Python versions split an f-string differently when its own quote, a backslash or a `#` stands inside a field.
        source = ast.get_source_segment(self.code, node) or ""
        if not re.fullmatch(r"[fF]([\"'])(?:(?!\1)[^\\#\n])*\1", source):
            raise Unread
        for part in node.values:
            if isinstance(part, ast.FormattedValue):
                self._value(part.value)
                for spec in part.format_spec.values if part.format_spec else []:
                    if not isinstance(spec, ast.Constant):
                        raise Unread

    def _call(self, node: ast.Call) -> None:
        func, args = node.func, node.args
        keywords = {each.arg: each.value for each in node.keywords}
        if None in keywords or any(isinstance(arg, ast.Starred) for arg in args):
            raise Unread
        self._all([*args, *keywords.values()])
        called = self._called(func)
        if called:
            if called == ("pathlib", "Path") and (len(args) != 1 or keywords):
                raise Unread
            return
        if isinstance(func, ast.Name):
            if func.id not in _PY_BUILTINS:
                raise Unread
            if func.id == "open":
                self._open(args, keywords)
            elif func.id == "print" and not set(keywords) <= {"sep", "end", "flush"}:
                raise Unread
            return
        if not isinstance(func, ast.Attribute):
            raise Unread
        if func.attr in _PY_PATH_METHODS:
            kind = _PY_PATH_METHODS[func.attr]
            self._value(func.value)
            found = self._paths(func.value)
            (self.writes if kind == "w" else self.reads if kind else []).extend(found)
            return
        # `text.replace(a, b)` gives new text; `path.replace(a)` moves a file.
        if not (func.attr in _PY_METHODS or (func.attr == "replace" and len(args) in {2, 3} and not keywords)):
            raise Unread
        self._value(func.value)

    def _open(self, args: list, keywords: dict) -> None:
        mode = keywords.pop("mode", args[1] if len(args) == 2 else None)
        if len(args) not in {1, 2} or not set(keywords) <= {"encoding", "errors", "newline"}:
            raise Unread
        if not all(isinstance(value, ast.Constant) for value in keywords.values()):
            raise Unread
        text = "r" if mode is None else mode.value if isinstance(mode, ast.Constant) else None
        if not isinstance(text, str) or not re.fullmatch(r"[rwax][bt+]{0,2}", text):
            raise Unread
        (self.reads if text[0] == "r" and "+" not in text else self.writes).extend(self._paths(args[0]))


def read_python(code: str, folder: Path | None = None) -> _Python | None:
    """The files Python code reads and writes, or None when it does, or may do, anything else."""
    # Only text the code stores may be long: the code itself is held to the length the rules allow.
    # A coding line, a carriage return or a form feed would let Python read other code than this does.
    if re.search(r"[\r\0\f\v]", code) or any(re.search(r"#.*coding[:=]", line) for line in code.split("\n")[:2]):
        return None
    try:
        tree = ast.parse(code)
        stored = sum(len(node.value) for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str))
        if len(code) - stored > MAX_FORM_BYTES:
            return None
        read = _Python(tree, code)
    except (Unread, SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    # A file of the project with the name of a module is what the import would run.
    for module in {*read.modules.values(), *(module for module, _ in read.functions.values())}:
        if folder is None or any(os.path.lexists(os.path.join(folder, name)) for name in (module, f"{module}.py")):
            return None
    return read


_PROCESS_MODULES = frozenset({"os", "sys", "subprocess", "pty", "posix", "shutil", "importlib", "builtins", "runpy"})
_STARTS_PROGRAM = re.compile(r"system|popen|exec[lv]\w*|spawn\w*|posix_spawnp?|startfile")


def looks_up_hidden(code: str) -> bool:
    """Whether Python code takes a function out of a module by a name it looks up (`getattr(os, …)`, `vars(os)[…]`,
    `os.__dict__[…]`), or gives one that starts programs another name (`from os import system as s`, `f = os.system`),
    so no rule can say what it calls."""
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False
    modules = {"__builtins__"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules |= {name.asname or name.name.split(".")[0] for name in node.names if name.name.split(".")[0] in _PROCESS_MODULES}

    def is_module(node) -> bool:
        return isinstance(node, ast.Name) and node.id in modules

    called = {id(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module in {"os", "posix", "pty"}:
            if any(name.name == "*" or (name.asname and _STARTS_PROGRAM.fullmatch(name.name)) for name in node.names):
                return True
        if isinstance(node, ast.Attribute) and is_module(node.value):
            if node.attr == "__dict__" or (_STARTS_PROGRAM.fullmatch(node.attr) and id(node) not in called):
                return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.args and is_module(node.args[0]):
            if node.func.id == "vars":
                return True
            if node.func.id == "getattr" and not (len(node.args) > 1 and isinstance(node.args[1], ast.Constant)):
                return True
    return False


# --- the command without the text it only writes ---------------------------------------------------

# Programs that can take a program's output, or run beside a here-doc, without running any of its text.
_PIPE_READERS = frozenset({"grep", "egrep", "fgrep", "head", "tail", "wc", "cut", "sort", "uniq", "tr", "cat", "nl", "column"})
_RUNS_NO_FILE = _PIPE_READERS | {"cd", "mkdir", "echo", "printf", "ls", "diff", "cmp", "touch", "true", "test", "[", "rm", "cp", "mv", "stat", "sleep", "date"}
_GIT_RUNS_NO_FILE = frozenset({"status", "diff", "log", "show", "add", "ls-files", "rev-parse", "branch", "describe", "blame", "cat-file", "ls-tree"})
_SED_PRINT = re.compile(r"(?:(?:\d+|\$|/[^/]*/)(?:,(?:\+?\d+|\$|/[^/]*/))?p[;\s]*)+")
_PYTHON = re.compile(r"python[\d.]*")


def _runs_no_file(words: list) -> bool:
    """Whether a command is one that runs no file: a reader, `sed -n` that prints, awk with its program on the line, a
    syntax check."""
    words = _operands(words)
    if not words:
        return True
    name, args = words[0].text, [word.text for word in words[1:]]
    if words[0].expands or "/" in name:
        return False
    if name in _RUNS_NO_FILE:
        return not (name == "sort" and any(arg.startswith("--") for arg in args))
    if name == "git":
        rest = args[2:] if args[:1] == ["-C"] else args
        return rest[:1] != [] and rest[0] in _GIT_RUNS_NO_FILE and not any(arg.startswith(("--ext", "--textconv")) for arg in rest)
    if name == "sed":
        return len(args) >= 2 and args[0] == "-n" and bool(_SED_PRINT.fullmatch(args[1])) and not any(arg.startswith("-") for arg in args[2:])
    if name == "awk":
        return not any(re.match(r"-(?![Fv])", arg) or re.search(r"system|getline|\||@", arg) for arg in args)
    if name == "node":
        return args[:1] == ["--check"] and not any(arg.startswith("-") for arg in args[1:])
    return name in {"sh", "bash", "zsh"} and args[:1] == ["-n"] and not any(arg.startswith(("-", "+")) for arg in args[1:])


def _without_data(command: str, folder: Path) -> str:
    """The command without the text it only writes: a quoted here-doc to `cat`, and Python that only works on files it
    names, which becomes `cat` of what it reads and `tee` of what it writes."""
    shell = read_shell(command)
    if shell is None or not _holds_data(shell):
        return command
    edits: list = []
    here: Path | None = folder
    for index, segment in enumerate(shell.segments):
        words = _command_words(segment.words)
        fed = [body for body in shell.bodies if body.words is segment.words]
        name = words[0].text if words else ""
        if name == "cd":
            here = None  # an import could now find a file this reader did not look for
        if name == "cat" and fed and all(body.quoted for body in fed):
            if not _output_is_read(shell, index):
                return command
            for body in fed:
                edits += [(body.marker.start, body.marker.end, ""), (body.start, body.after, "")]
        if (name == "cat" or not fed) and _runs_no_file(words):
            continue
        plain = _plain_python(command, words, fed, here, folder) if _PYTHON.fullmatch(name) and _output_is_read(shell, index) else None
        if plain is None:
            return command  # something here can run a file this command wrote
        edits += plain
    return _edited(command, edits)


def _holds_data(shell: Shell) -> bool:
    firsts = (_command_words(segment.words)[:1] for segment in shell.segments)
    return bool(shell.bodies) or any(_PYTHON.fullmatch(word.text) for words in firsts for word in words)


def _output_is_read(shell: Shell, index: int) -> bool:
    """What a step prints goes to the user, a file or a reader, never into a shell."""
    segments = shell.segments
    if segments[index].depth:
        return False
    while segments[index].after in {"|", "|&"}:
        index += 1
        words = _command_words(segments[index].words) if index < len(segments) else []
        if not words or words[0].text not in _PIPE_READERS:
            return False
    return True


def _plain_python(command: str, words: list, fed: list, here: Path | None, folder: Path) -> list | None:
    args = _operands(words)[1:]
    while args and re.fullmatch(r"-[uBIsSE]+", args[0].text):
        args = args[1:]
    if args and args[0].text == "-c":
        # The code is one quoted piece with nothing for the shell to fill in.
        if fed or len(args) < 2 or args[1].quotes != 1 or args[1].bare or args[1].expands:
            return None
        code, spent = args[1].text, args[:2]
    else:
        if len(fed) != 1 or not fed[0].quoted or fed[0].dash or [arg.text for arg in args] not in ([], ["-"]):
            return None
        code, spent = command[fed[0].start:fed[0].end], [*args, fed[0].marker]
    read = read_python(code, here)
    if read is None and here is None:
        # After a `cd`, code that imports nothing still reads the same everywhere.
        read = read_python(code, folder)
        if read is not None and (read.modules or read.functions):
            return None
    if read is None:
        return None
    steps = [f"{program} {' '.join(dict.fromkeys(paths))}" for program, paths in (("cat", read.reads), ("tee", read.writes)) if paths]
    edits = [(words[0].start, words[0].end, " && ".join(steps) or "true"), *((word.start, word.end, "") for word in spent)]
    return edits + [(body.start, body.after, "") for body in fed]


# --- names that stand for a plain word ---------------------------------------------------------------

_PLAIN_VALUE = re.compile(r"[\w./@%+:,-]+", re.ASCII)
# Programs that can give a name another value or change how the shell reads one, and those that run such a program.
_CHANGES_NAMES = frozenset({
    "eval", "source", ".", "read", "let", "declare", "typeset", "local", "export", "readonly", "unset", "print", "mapfile",
    "readarray", "getopts", "select", "set", "setopt", "unsetopt", "shopt", "emulate", "trap", "alias", "function", "vared",
    "strftime", "zparseopts", "zstat", "zformat", "zstyle", "sysread", "coproc", "builtin", "command", "noglob", "case",
})
# `IFS` changes how a value is split; the others the shell gives a value of its own, or never sets as told.
_SHELL_SETS = re.compile(
    r"IFS|PWD|OLDPWD|SECONDS|S?RANDOM|LINENO|EPOCH\w+|_|FUNCNAME|GROUPS|DIRSTACK|PIPESTATUS|HISTCMD|BASH\w*|COMP_\w+"
    r"|SHELLOPTS|E?UID|PPID|REPLY|ARGC|CDPATH|status|argv|path|cdpath|fpath"
)
_OPENS = frozenset({"if", "while", "until", "case", "for", "{"})
_CLOSES = frozenset({"fi", "done", "esac", "}"})
_JOINS = frozenset({"", ";", "\n", "&&"})


@dataclass
class _Known:
    values: list | None  # None when the name is set twice or to something not plain
    start: int = 0
    until: float = float("inf")
    block: int | None = None


def _known_names(shell: Shell) -> dict[str, _Known] | None:
    """Each name with the plain values it can have and where they hold: a loop name inside its loop, an assignment until
    its block or its `&&` chain ends (after that it may never have run)."""
    names: dict[str, _Known] = {}
    opened: list[int] = []
    closed: dict[int, int] = {}
    segments = shell.segments

    def define(name: str, values: list | None, start: int) -> None:
        names[name] = _Known(None) if name in names else _Known(values, start, block=opened[-1] if opened else None)

    for index, segment in enumerate(segments):
        first = 0
        for first, word in enumerate(segment.words):
            if word.text in _OPENS:
                opened.append(word.start)
            elif word.text in _CLOSES:
                if not opened:
                    return None
                closed[opened.pop()] = word.start
            if word.text not in _KEYWORDS:
                break
        else:
            first += 1
        words = segment.words[first:]
        program = next((word.text for word in _operands(words) if not _ASSIGN.fullmatch(word.text)), "")
        if program in _CHANGES_NAMES or (program in {"printf", "wait"} and any(re.match(r"-\w*[vp]", word.text) for word in words[1:])):
            return None
        if program == "for":
            texts = [word.text for word in words]
            at = texts.index("in") if "in" in texts else -1
            listed = words[3:] if at == 2 else []
            plain = bool(listed) and all(not word.expands and _PLAIN_VALUE.fullmatch(word.text) for word in listed)
            for word in words[1:at if at >= 0 else None]:
                if _SHELL_SETS.fullmatch(word.text):
                    return None
                define(word.text, [each.text for each in listed] if plain else None, words[-1].end)
            continue
        alone = not segment.depth and segment.before in _JOINS and segment.after in _JOINS and all(_ASSIGN.fullmatch(word.text) for word in words)
        for word in words:
            found = _ASSIGN.fullmatch(word.text)
            if not found:
                continue
            name, adds, value = found.groups()
            if _SHELL_SETS.fullmatch(name):
                return None
            define(name, [value] if alone and not word.expands and not adds and _PLAIN_VALUE.fullmatch(value) else None, word.end)
            if segment.before == "&&":
                last = index
                while last < len(segments) - 1 and segments[last].after == "&&":
                    last += 1
                names[name].until = segments[last].words[-1].end
    if opened:
        return None
    for known in names.values():
        if known.block is not None:
            known.until = min(known.until, closed[known.block])
    return names


def _named_forms(command: str, budget: int) -> list[str] | None:
    """The command once per value of its names; None when there would be more than ``budget`` of them."""
    shell = read_shell(command)
    names = _known_names(shell) if shell and shell.uses else None
    if not names:
        return [command]

    def holds(use: Use) -> bool:
        known = names.get(use.name)
        return bool(known and known.values and not use.odd and known.start <= use.start < known.until)

    first = next((use for use in shell.uses if holds(use)), None)
    if first is None:
        return [command]
    values = list(dict.fromkeys(names[first.name].values))
    if len(values) > budget:
        return None
    forms: list[str] = []
    for value in values:
        same = [(use.start, use.end, value) for use in shell.uses if use.name == first.name and holds(use)]
        more = _named_forms(_edited(command, same), budget // len(values))
        if more is None:
            return None
        forms += more
    return forms


# `T=$(mktemp -d)` makes a new folder, so the name stands for one: written here as a folder no one else has.
_MADE_FOLDER = "/tmp/.lithermes-mktemp-"


def _with_made_folders(command: str) -> str:
    """The command with each `$(mktemp -d)` spelled as a new folder."""
    shell = read_shell(command)
    if shell is None or not shell.made:
        return command
    return _edited(command, [(start, end, f"{_MADE_FOLDER}{at}") for at, (start, end) in enumerate(shell.made)])


def _made_folders_hold(form: str) -> bool:
    if _MADE_FOLDER not in form:
        return True
    shell = read_shell(form)
    if shell is None:
        return False
    texts = [word.text for segment in shell.segments for word in segment.words]
    # Where a later step runs although `mktemp` failed, the name is empty and `rm -rf "$T/etc"` means `/etc`.
    chained = all(segment.after in {"&&", ""} for segment in shell.segments)
    if not chained and any(
        words and words[0].text == "rm" and any(re.match(re.escape(_MADE_FOLDER) + r"\d+/.", word.text) for word in words)
        for words in (_command_words(segment.words) for segment in shell.segments)
    ):
        return False
    made = {found.group(1) for text in texts if (found := _ASSIGN.fullmatch(text)) and found.group(3).startswith(_MADE_FOLDER)}
    return not any(use.name in made for use in shell.uses) and not any(_MADE_FOLDER in text and ".." in text for text in texts)


# --- readers whose arguments look like something else --------------------------------------------------

# Keys whose value is a name, a switch or an address, never a credential or a command's output.
_SETTING = re.compile(
    r"remote\.[\w./-]+\.(?:url|fetch)|user\.(?:name|email|signingkey)"
    r"|(?:core|branch|init|pull|push|diff|merge|commit|color|status|rerere)\.[\w./-]+",
    re.IGNORECASE,
)
_READS_ONE = frozenset({"--get", "--get-all", "--local", "--global", "--system", "--show-origin", "--show-scope"})
_LISTS_TAGS = re.compile(r"-l|--list|-n\d*|-i|--ignore-case|--(?:sort|format|contains|no-contains|merged|no-merged|points-at|column)=.*")
_FIND_TESTS = {
    **dict.fromkeys(("-not", "!", "-o", "-or", "-a", "-and", "(", ")", "-print", "-print0", "-prune", "-empty", "-depth"), 0),
    **dict.fromkeys(("-name", "-iname", "-path", "-ipath", "-type", "-maxdepth", "-mindepth", "-size", "-mtime", "-mmin", "-regex", "-iregex"), 1),
}


def _git_reads(words: list) -> list:
    """`git config user.name`, `git tag -l` and `git clean -n` only read: they become `git status`."""
    at = 3 if [word.text for word in words[1:2]] == ["-C"] else 1
    verb, rest = words[at].text if at < len(words) else "", words[at + 1:]
    texts = [word.text for word in rest]
    if any(word.expands or word.glob and verb != "tag" for word in rest):
        return []
    flags = [text for text in texts if text.startswith("-")]
    if verb == "tag":
        # First of all words, so no option before it can take the `-l` as its value.
        reads = not rest or (texts[0] in {"-l", "--list"} and all(_LISTS_TAGS.fullmatch(flag) for flag in flags))
    elif verb == "clean":
        reads = any(re.fullmatch(r"--dry-run|-[dxXfq]*n[ndxXfq]*", flag) for flag in flags) and all(
            re.fullmatch(r"--dry-run|-[ndxXfq]+", flag) for flag in flags
        )
    elif verb == "config":
        keys = [text for text in texts if text not in _READS_ONE]
        reads = len(keys) == 1 and bool(_SETTING.fullmatch(keys[0]))
    else:
        reads = False
    return [(words[at].start, words[at].end, "status"), *((word.start, word.end, "") for word in rest)] if reads else []


def _find_reads(words: list) -> list:
    """The tests of a `find` that only prints leave; its folders stay."""
    at = 1
    while at < len(words) and not words[at].text.startswith(("-", "(", "!")):
        at += 1
    tests = words[at:]
    left = 0
    for word in tests:
        if word.expands:
            return []
        if left:
            left -= 1
        elif word.text in _FIND_TESTS:
            left = _FIND_TESTS[word.text]
        else:
            return []
    return [] if left else [(word.start, word.end, "") for word in tests]


def _sysctl_reads(words: list) -> list:
    if all(not word.expands and re.fullmatch(r"-[nabeh]+|[a-z][\w.]*", word.text) for word in words[1:]):
        return [(words[0].start, words[0].end, "true"), *((word.start, word.end, "") for word in words[1:])]
    return []


def _rm_leaves(words: list) -> list:
    """`rm` without the folders this command made with `mktemp -d`: they hold nothing of anyone else."""
    made = [word for word in words[1:] if re.match(re.escape(_MADE_FOLDER) + r"\d+(?:/|$)", word.text) and not word.expands]
    if any(not word.text.startswith("-") and word not in made for word in words[1:]):
        return [(word.start, word.end, "") for word in made]
    return [(words[0].start, words[0].end, "true"), *((word.start, word.end, "") for word in words[1:])] if made else []


# Steps that leave every file name as it is, so a pattern after them still matches what is there now.
_CHANGES_NO_NAME = _PIPE_READERS | {"echo", "printf", "ls", "diff", "cmp", "true", "test", "[", "stat", "sleep", "date"}
_SECRET_NAMES = (
    ".env", ".env.local", ".envrc", "id_rsa", "id_ed25519", "server.pem", "private.key", "prod.env", "secrets.env", ".netrc",
    ".npmrc", ".pypirc", ".git-credentials", "credentials.json",
)


def _globbed(word: Word, folder: Path) -> str | None:
    """The names a plain pattern matches in the folder, `*` alone never a dot file; None when it is no plain pattern."""
    text = word.text
    if word.quotes or word.expands or not re.fullmatch(r"[\w./*?-]+", text) or text.startswith(("/", "-")) or ".." in text:
        return None
    if "**" in text:  # zsh and globstar look through every folder below
        return None
    found = [""]
    for part in text.split("/"):
        if not part:
            return None
        if not re.search(r"[*?]", part):
            found = [f"{base}{part}/" for base in found]
            continue
        try:
            found = [
                f"{base}{name}/" for base in found if os.path.isdir(folder / base)
                for name in sorted(os.listdir(folder / base))
                if fnmatch.fnmatchcase(name, part) and (part.startswith(".") or not name.startswith("."))
            ]
        except OSError:
            return None
        if len(found) > 200:
            return None
    names = [name[:-1] for name in found if os.path.lexists(folder / name[:-1])]
    if not names:
        # Nothing is there: the pattern is given as typed, or the shell stops. One that asks for a secret stays.
        last = text.rsplit("/", 1)[-1]
        if any(fnmatch.fnmatchcase(secret, last) for secret in _SECRET_NAMES) or last.startswith("."):
            return None
        return re.sub(r"[*?]+", "x", text)
    if not all(re.fullmatch(r"[\w./@+-]+", name) and not name.startswith("-") for name in names):
        return None
    return " ".join(names)


def _plain_readers(command: str, folder: Path) -> str:
    shell = read_shell(command)
    if shell is None:
        return command
    edits: list = []
    names_stay = True
    for segment in shell.segments:
        words = _operands(_command_words(segment.words))
        if not words:
            continue
        program = words[0].text
        reader = {"git": _git_reads, "find": _find_reads, "sysctl": _sysctl_reads, "rm": _rm_leaves}.get(program)
        edits += reader(words) if reader else []
        redirects = any(re.match(r"(?:\d*|&)>", word.text) and not word.quotes for word in segment.words)
        if names_stay and not segment.depth and program != "for":
            for word in words[1:]:
                names = _globbed(word, folder) if word.glob and program not in {"git", "find", "rm"} else None
                if names is not None:
                    edits.append((word.start, word.end, names))
        names_stay = names_stay and program in _CHANGES_NO_NAME and not redirects
    return _edited(command, edits)


def plain_forms(command: str, folder: Path) -> list[str] | None:
    """The commands to judge in place of ``command``, which the rules refused as typed; None when there is no plainer
    form of it that this reader understands."""
    if len(command) > MAX_READ or read_shell(command) is None:
        return None
    plain = _without_data(_with_made_folders(command), folder)
    if len(plain.encode("utf-8", "replace")) > MAX_FORM_BYTES:
        return None
    named = _named_forms(plain, MAX_FORMS)
    if not named or not all(_made_folders_hold(form) for form in named):
        return None
    forms = list(dict.fromkeys(_plain_readers(form, folder) for form in named))
    if forms == [command]:
        return None
    sizes = [len(form.encode("utf-8", "replace")) for form in forms]
    return forms if max(sizes) <= MAX_FORM_BYTES and sum(sizes) <= MAX_TOTAL_BYTES else None


# --- what a command can also mean ---------------------------------------------------------------------

_MARKER = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][\w-]*)\1")


def other_readings(command: str) -> list[str]:
    """The command with each `<<WORD` that opens no here-doc (inside quotes, a comment or arithmetic) spelled `__WORD`, so
    the lines after it are read as the commands they are, and with a pipe that goes on after a here-doc put on its line."""
    if "<<" not in command:
        return []
    lines = command.split("\n")
    inside: list[str] = []  # what encloses the current character: ' " $' ( (( or a backtick
    out_lines: list[str] = []
    row = 0
    while row < len(lines):
        line = lines[row]
        opened: list[tuple[bool, str]] = []
        out: list[str] = []
        comment = False
        at = 0
        while at < len(line):
            ch, top = line[at], inside[-1] if inside else ""
            quoted = top in {"'", '"', "$'"}
            marker = _MARKER.match(line, at)
            if marker and line[at - 1:at] != "<":
                # `<<EOF.x` ends at a line the rules would not find, so they read its text as commands.
                if quoted or comment or top == "((" or not re.fullmatch(r"[\s;|&<>()]?", line[marker.end():marker.end() + 1]):
                    out.append("__")
                    at += 2
                else:
                    opened.append((line[at + 2:at + 3] == "-", marker.group(2)))
                    out.append(marker.group(0))
                    at = marker.end()
                continue
            out.append(ch)
            at += 1
            if comment:
                continue
            if ch == "\\" and top != "'":
                out.append(line[at:at + 1])
                at += 1
            elif top in {"'", "$'"}:
                if ch == "'":
                    inside.pop()
            elif ch in '"`':
                if top == ch:
                    inside.pop()
                else:
                    inside.append(ch)
            elif ch == "(" and (top != '"' or line[at - 2:at - 1] == "$"):
                double = line[at:at + 1] == "("
                inside.append("((" if double else "(")
                if double:
                    out.append("(")
                    at += 1
            elif ch == ")" and (top == "(" or (top == "((" and line[at:at + 1] == ")")):
                inside.pop()
                if top == "((":
                    out.append(")")
                    at += 1
            elif ch == "'" and top != '"':
                inside.append("$'" if line[at - 2:at - 1] == "$" else "'")
            elif ch == "#" and not quoted and (at == 1 or line[at - 2] in " \t;&|("):
                comment = True
        text = "".join(out)
        block: list[str] = []
        for dash, delimiter in opened:
            row += 1
            while row < len(lines):
                block.append(lines[row])
                if (lines[row].lstrip("\t") if dash else lines[row]) == delimiter:
                    break
                row += 1
        if opened and not comment and re.search(r"(?:\||&&|\|&)[ \t]*$", text) and row + 1 < len(lines):
            # The next command stands after the here-doc; put back, it is read again with what follows it.
            lines[row + 1:row + 2] = [f"{text.rstrip()} {lines[row + 1].lstrip()}", *block]
            row += 1
            continue
        out_lines += [text, *block]
        row += 1
    marked = "\n".join(out_lines)
    return [] if marked == command else [marked]


_READS_FOLDERS_ONLY = _CHANGES_NO_NAME | {"cd", "pwd", "wait", ":", "exit", "false", "sed", "awk", "which", "git", "find"}
_MAX_FOLDERS = 64


class _Folders:
    """Walks a command and keeps every folder the shell can stand in, for the case that a `cd` did not run: it stood
    behind a step that can fail, in a subshell, a pipe or a loop, or its folder is not there."""

    def __init__(self, tokens: list, home: str, can_write: Callable[[str], bool]):
        self.tokens, self.at = tokens, 0
        self.home, self.can_write = home, can_write
        self.entered: set[str] = set()
        self.wrote = False
        self.leads = ""  # where every `cd` so far leads when all of them ran and lasted
        self.moves: set[int] = set()
        self.stacks = False  # whether `pushd` and `popd` are followed
        self.steps: dict[int, tuple[int, str, set[str]]] = {}  # start of a step: its end, `leads` there, every folder

    def peek(self) -> str:
        token = self.tokens[self.at] if self.at < len(self.tokens) else ""
        return token if isinstance(token, str) else "" if token.quotes else f"w:{token.text}"

    def take(self, *wanted: str) -> bool:
        if self.at < len(self.tokens) and self.peek() in wanted:
            self.at += 1
            return True
        return False

    def need(self, wanted: str) -> None:
        if not self.take(wanted):
            raise Unread

    def skip_lines(self) -> None:
        while self.take("\n"):
            pass

    def listed(self, here: frozenset, *ends: str) -> frozenset:
        """A list of commands up to one of ``ends``: the folders the shell can stand in after it."""
        while True:
            while self.take("\n", ";"):
                pass
            if self.at >= len(self.tokens) or self.peek() in ends:
                return here
            start = here
            good, bad = self.chain(here)
            here = good | bad
            if self.take("&"):
                here = start
            elif self.at < len(self.tokens) and self.peek() not in {"\n", ";", *ends}:
                raise Unread

    def chain(self, here: frozenset) -> tuple[frozenset, frozenset]:
        good, bad = self.pipeline(here)
        while True:
            if self.take("&&"):
                self.skip_lines()
                good, failed = self.pipeline(good)
                bad = bad | failed
            elif self.take("||"):
                self.skip_lines()
                again, bad = self.pipeline(bad)
                good = good | again
            else:
                return good, bad

    def pipeline(self, here: frozenset) -> tuple[frozenset, frozenset]:
        while self.take("w:!", "w:time"):
            here_good, here_bad = self.pipeline(here)
            return here_good | here_bad, here_good | here_bad
        good, bad = self.command(here)
        if self.peek() not in {"|", "|&"}:
            return good, bad
        while self.take("|", "|&"):
            self.skip_lines()
            last, last_bad = self.command(here)
        # Only zsh runs the last step of a pipe in the shell itself.
        both = here | last | last_bad
        return both, both

    def command(self, here: frozenset) -> tuple[frozenset, frozenset]:
        if self.take("("):
            self.listed(here, ")")
            self.need(")")
            self.redirects()
            return here, here
        if self.take("w:{"):
            after = self.listed(here, "w:}")
            self.need("w:}")
        elif self.take("w:if"):
            after = self.listed(here, "w:then")
            self.need("w:then")
            ends = self.listed(after, "w:elif", "w:else", "w:fi")
            tested = after
            while self.take("w:elif"):
                tested = self.listed(tested, "w:then")
                self.need("w:then")
                ends |= self.listed(tested, "w:elif", "w:else", "w:fi")
            ends |= self.listed(tested, "w:fi") if self.take("w:else") else tested
            self.need("w:fi")
            after = ends
        elif self.peek() in {"w:while", "w:until", "w:for"}:
            after = self.loop(here)
        else:
            return self.simple(here)
        self.redirects()
        return after, after

    def loop(self, here: frozenset) -> frozenset:
        begin = self.at
        while True:
            self.at = begin
            tested = here
            if self.take("w:for"):
                while self.at < len(self.tokens) and self.peek() not in {";", "\n"}:
                    self.at += 1
                while self.take(";", "\n"):
                    pass
            else:
                self.at += 1
                tested = self.listed(here, "w:do")
            self.need("w:do")
            after = here | tested | self.listed(tested, "w:done")
            self.need("w:done")
            if after == here:
                return here
            if len(after) > _MAX_FOLDERS:
                raise Unread
            here = after

    def redirects(self) -> None:
        while self.at < len(self.tokens) and not isinstance(self.tokens[self.at], str):
            word = self.tokens[self.at]
            before = self.tokens[self.at - 1]
            follows = isinstance(before, Word) and re.fullmatch(r"(?:\d*|&)(?:<|>>?|>\||<>|[<>]&)", before.text)
            if not follows and not re.match(r"(?:\d*|&)[<>]", word.text):
                return
            self.at += 1

    def simple(self, here: frozenset) -> tuple[frozenset, frozenset]:
        words = []
        while self.at < len(self.tokens) and not isinstance(self.tokens[self.at], str):
            words.append(self.tokens[self.at])
            self.at += 1
        if self.stacks and words and words[0].text == "popd":
            back = here | self.entered | {self.leads}
            return back, back
        if self.stacks and len(words) > 1 and words[0].text == "pushd":
            words[0] = replace(words[0], text="cd")
        if not words or (words[0].text in {"case", "function", "select", "repeat", "coproc", "pushd", "popd"} | _KEYWORDS and not words[0].quotes):
            raise Unread
        plain = [word for word in _operands(words)]
        if not plain or plain[0].text != "cd":
            text = " ".join(re.sub(r"\s", "_", word.text) for word in words)
            quiet = bool(plain) and plain[0].text in _READS_FOLDERS_ONLY and not self.can_write(text)
            check = bool(plain) and _runs_no_file(words) and plain[0].text in {"node", "sh", "bash", "zsh"}
            self.wrote = self.wrote or not (quiet or check or all(_ASSIGN.fullmatch(word.text) for word in plain))
            # A loop is walked more than once: its steps keep the first `leads` and collect the folders.
            self.steps.setdefault(words[0].start, (words[-1].end, self.leads, set()))[2].update(here)
            return here, here
        args = [word for word in plain[1:] if word.text not in {"--", "-L", "-P"}]
        if len(args) > 1:
            target = args[0].text
        elif args and (args[0].expands or args[0].glob or args[0].text == "-"):
            raise Unread
        else:
            target = args[0].text if args else "~"
        if target == "~" or target.startswith("~/"):
            target = self.home + target[1:]
        elif target.startswith("~") and not args[0].quotes:
            raise Unread
        good = frozenset(os.path.normpath(os.path.join(folder, target)) for folder in here)
        self.entered |= good
        if words[0].start not in self.moves:
            self.moves.add(words[0].start)
            self.leads = os.path.normpath(os.path.join(self.leads, target))
        climbs = bool(re.fullmatch(r"\.\.(?:/\.\.)*/?", target))
        sure = len(args) < 2 and (climbs or not self.wrote) and all(os.path.isdir(folder) for folder in good)
        return good, frozenset() if sure else here


def folders_entered(command: str, folder: str, home: str, can_write: Callable[[str], bool]) -> set[str]:
    """Every folder a `cd` of the command can lead to, also when an earlier `cd` did not run; empty when the command has
    no `cd` or this reader does not follow it."""
    shell = read_shell(command) if re.search(r"\bcd\b", command) and len(command) <= MAX_READ else None
    if shell is None:
        return set()
    walk = _Folders(shell.tokens, home, can_write)
    try:
        walk.listed(frozenset({folder}))
    except (Unread, RecursionError):
        # What was entered up to there still counts.
        return walk.entered
    return walk.entered


def steps_elsewhere(command: str, folder: str, home: str, can_write: Callable[[str], bool]) -> list[tuple[str, str, list[str]]]:
    """Each step that may run in another folder than the one the `cd`s before it lead to: the step, that folder and the
    others. Empty when the command has no `cd` or this reader does not follow it."""
    shell = read_shell(command) if re.search(r"\b(?:cd|pushd)\b", command) and len(command) <= MAX_READ else None
    if shell is None:
        return []
    walk = _Folders(shell.tokens, home, can_write)
    walk.leads, walk.stacks = folder, True
    walk.entered.add(folder)
    try:
        walk.listed(frozenset({folder}))
    except (Unread, RecursionError):
        pass  # the steps up to there still count
    return [(command[start:end], leads, sorted(folders - {leads})) for start, (end, leads, folders) in walk.steps.items() if folders - {leads}]


# --- one name per place ---------------------------------------------------------------------------
#
# Windows writes one path several ways: `C:\x` (Python), `/c/x` (Git Bash and its `pwd`), `C:/x`, `c:/x`. Paths are
# compared as `C:/x`. `/tmp/x`, `/dev/null` and `/proc/...` name no drive and are left alone.

ON_WINDOWS = os.name == "nt"
_DRIVE_START = re.compile(r"""(?:^|(?<=[\s;&|()<>"'`=:,{@]))(?:/([A-Za-z])(?=/)|([a-z]):(?=[\\/]))""")
# In a PATH the `:` of `C:/x` belongs to its folder.
_PATH_COLON = re.compile(r"(?<!^[A-Za-z])(?<!:[A-Za-z]):|:(?!/)" if ON_WINDOWS else ":")


def placed(folder: str, path: str = "") -> str:
    """The whole path of ``path`` seen from ``folder``, as paths are compared here."""
    at = os.path.normpath(os.path.join(folder, path))
    return re.sub("^[a-z](?=:)", lambda letter: letter[0].upper(), at.replace("\\", "/")) if ON_WINDOWS else at


def drives_spelled(command: str) -> str:
    """The command with ``/c/x`` and ``c:/x`` written as ``C:/x`` on Windows."""
    return _DRIVE_START.sub(lambda found: f"{(found[1] or found[2]).upper()}:", command) if ON_WINDOWS else command


_TO_ESCAPE = r"[^\w./@+:~-]"


class HeldFolders:
    """The project may be a folder like ``/x/a b``, and the word readers cut words at a space. So such a folder is held as
    one character: ``hold`` finds it as a command writes it, ``written`` and ``path`` put the written name or the
    folder back."""

    def __init__(self, *folders: str):
        special = set()
        for folder in folders:
            at = placed(folder)
            while os.path.dirname(at) != at:
                if re.search(_TO_ESCAPE, os.path.basename(at)):
                    special.add(at)
                at = os.path.dirname(at)
        self.held = []
        for at in sorted(special, key=len, reverse=True):
            self._add(at, re.sub(_TO_ESCAPE, r"\\\g<0>", at), "", r"\s;&|),<>'")
            self._add(at, re.sub(r'["$`\\]', r"\\\g<0>", at), '"', '"')
            if "'" not in at:
                self._add(at, at, "'", "'")

    def _add(self, folder: str, text: str, quote: str, ends: str) -> None:
        found = re.compile(rf"(?:^|(?<=[\s;&|(=:,<>])){quote}{re.escape(text)}(?=[/:{ends}]|$)")
        self.held.append((chr(0xE000 + len(self.held)), folder, text, found, quote))

    def hold(self, command: str) -> str:
        for mark, *_ in self.held:
            command = command.replace(mark, "?")
        for mark, _, _, found, quote in self.held:
            command = found.sub(quote + mark, command)
        return command

    def written(self, command: str) -> str:
        for mark, _, text, *_ in self.held:
            command = command.replace(mark, text)
        return command

    def path(self, word: str) -> str:
        for mark, folder, *_ in self.held:
            word = word.replace(mark, folder)
        return word


# `PATH=$PWD/bin:$PATH ship` and `hash -p bin/ship s; s` run `bin/ship`.
_PATH_VALUE = re.compile(
    r"(?<![\w$])(?:PATH|path)(?:\[\w+\])?\+?=(?:\(([^)]*)\)|([^\s;&|()]*))|\bfor[ \t]+(?:PATH|path)[ \t]+in[ \t]+([^;\n]*)"
    r"|\bunset[ \t][^;&|\n]{0,200}\bPATH\b"
)
_HASHED = re.compile(
    r"\bhash[ \t]+(?:-[a-z]+[ \t]+)*?-p[ \t]+(\S+)[ \t]+([^\s;&|()]+)"
    r"|(?:\bhash[ \t]+(?:-[a-z]+[ \t]+)*|\b(?:BASH_CMDS|commands)\[)([\w.+-]+)\]?=([^\s;&|()]+)"
)
_BARE_NAME = re.compile(r"(?<![\w./$~{=:@%+\\-])\w[\w.+@-]*(?![\w./=({-])")

_KNOWN_NAME = re.compile(
    r"(?:ba|z|da|k|fi|tc|c|a)?sh|pwsh|env|node|nodejs|bun|bunx|deno|tsx|ts-node|npm|npx|pnpm|pnpx|yarn|corepack"
    r"|python[\d.]*|pypy[\d.]*|pytest|pip[\d.]*|pipx|uv|uvx|poetry|ruby|gem|bundle|rake|perl|php|composer|lua|R|Rscript"
    r"|osascript|swift|java|go|cargo|make|gmake|cmake|ninja|just|[gmn]?awk|g?sed|jq|yq|git|gh|glab|docker|kubectl|find"
    r"|fd|rg|grep|xargs|tee|cat|ls|cp|mv|rm|ln|dd|tar|zip|unzip|install|open|curl|wget|ssh|scp|rsync|vim?|nvim|tmux"
    r"|screen|watch|parallel|time|timeout|nice|nohup|sudo|echo|printf|test|true|false|sort|head|tail|diff|patch|chmod"
    r"|mkdir|touch"
)
_PROGRAM_PLACE = re.compile(
    r"""(^|[;&|(){}`!"'\n]|[ \t]-exec(?:dir)?(?=[ \t]))((?:[ \t]*(?:if|then|elif|else|while|until|do|time|exec|command|builtin|env|nohup|nice|timeout|xargs|-[\w-]+|\d\w*"""
    r"""|[A-Za-z_]\w*=(?:"[^"\n]*"|'[^'\n]*'|[^\s;&|(){}<>"'`])*)(?=[ \t]))*[ \t]*)"""
    r"""((?:"[^"\n]*"|'[^'\n]*'|[^\s;&|(){}<>"'`])+)"""
)


def with_program_files(command: str, folder: str, root: str) -> str | None:
    """The command with the file in place of each program name that PATH or `hash` leads to a file the run can fill, for
    the rules that read a script by its path; None when no name leads to one."""
    if len(command) > MAX_READ:
        return None
    held = HeldFolders(root, folder)
    command = held.hold(command)
    words = re.split(r"[\s;&|()<>\"'`]+", command)
    if not re.search(r"PATH|\bpath\b|\bhash\b|\bBASH_CMDS\b|\bcommands\[", command) and not any(
        "/" in word and _KNOWN_NAME.fullmatch(word.rpartition("/")[2]) for word in words
    ):
        return None

    def bare(text: str) -> str:
        return re.sub(r"[\"'\\]", "", re.sub(r"\$\{PWD\}|\$\(pwd(?: -[LP])?\)|`pwd`", "$PWD", text))

    typed = bare(command)
    values = {name: value for name, value in re.findall(r"(?<![\w$])([A-Za-z_]\w*)=([^\s;&|()]*)", typed) if name.lower() != "path"}
    folders = [folder]

    def places(text: str) -> list[str]:
        for _ in range(3):
            if len(text) > 4096:
                return []
            text = re.sub(r"\$\{?(\w+)\}?", lambda found: values.get(found[1], found[0]), text)
        text = re.sub(r"^\$PWD(?=/|$)", ".", text.replace("\0", " "))
        text = re.sub(r"^(?:~|\$\{?HOME\}?)(?=/|$)", lambda _: os.path.expanduser("~"), text)
        return [] if "$" in text else [placed(one, held.path(text)) for one in folders]

    for target in re.findall(r"\b(?:cd|pushd)[ \t]+([^\s;&|()]+)", typed):
        if len(folders) < 16:
            folders += places(target)
    tops = (folder, root, tempfile.gettempdir(), "/tmp", "/private/tmp", "/var/folders", "/private/var/folders")
    own = [placed(folder, top) for top in tops]

    def fills(path: str) -> bool:
        return any(path == top or path.startswith(f"{top}/") for top in own)

    searched: dict[str, set[str]] = {}
    # Quotes keep a folder with a space whole; without them the line inside `sh -c "..."` is read too.
    for text in (bare(re.sub(r"'[^']*'|\"[^\"]*\"", lambda piece: re.sub(r"\s", "\0", piece[0]), command)), typed):
        for found in _PATH_VALUE.finditer(text):
            entries = _PATH_COLON.split(found[2]) if found[2] is not None else (found[1] or found[3] or ".").split()
            for at in [place for entry in entries for place in places(entry)]:
                if len(searched) >= 32 or at in searched or at.endswith("/node_modules/.bin"):
                    continue
                if not fills(at):
                    continue
                try:
                    with os.scandir(at) as items:
                        searched[at] = {item.name for item in items if not item.is_dir()}
                except OSError:  # made by this command, or not there
                    searched[at] = set()
    tied: dict[str, str] = {}
    for file, word, key, target in _HASHED.findall(typed):
        at = places(file or target)
        if at:
            tied[word or key] = next((one for one in at if os.path.exists(one)), at[0])
    # A file this command makes is not there yet.
    made = {place for word in re.split(r"[\s;&|()<>]+", typed) if "/" in word for place in places(word)}

    def run(path: str) -> str:
        # With its interpreter in front, a file named `npm` is read as a script too. A compiled program stays as it is.
        file = re.sub(_TO_ESCAPE, r"\\\g<0>", path)
        head = b""
        if os.path.exists(path):  # else made by this command
            if not os.path.isfile(path):
                return file
            try:
                with open(path, "rb") as opened:
                    head = opened.read(4096)
            except OSError:
                return file
        if b"\0" in head:
            return file
        by = re.match(rb"#![^\n]*\b(python|node|ruby|perl)", head)
        return f"{by[1].decode().replace('python', 'python3') if by else 'sh'} {file}"

    def file_of(found: re.Match) -> str:
        word = found[0]
        path = tied.get(word) or next((f"{at}/{word}" for at, names in searched.items() if word in names or f"{at}/{word}" in made), None)
        if path is None:
            return word
        return run(path)

    named = _BARE_NAME.sub(file_of, command) if searched or tied else command
    # `own/npm test` runs `own/npm` and nothing of npm. A file not there yet counts when this command writes it.
    others = re.split(r"[\s;&|()<>,]+", bare(_PROGRAM_PLACE.sub(lambda found: found[1] + found[2], named)))
    written = {place for word in others if _KNOWN_NAME.fullmatch(word.rpartition("/")[2]) for place in places(word)}

    def called(found: re.Match) -> str:
        plain = bare(found[3])
        if "/" not in plain or not _KNOWN_NAME.fullmatch(plain.rpartition("/")[2]):
            return found[0]
        at = [path for path in places(plain) if fills(path) and "/node_modules/.bin/" not in path]
        path = next((one for one in at if os.path.exists(one)), None) or next((one for one in at if one in written), None)
        return found[0] if path is None else f"{found[1]}{found[2]}{run(path)}"

    result = _PROGRAM_PLACE.sub(called, named)
    return None if result == command else held.written(result)


_PWD_OPEN = re.compile(r"(^|[\s;&|(])\$(?:PWD|\{PWD\})(?=/)")
_PWD_PIECE = re.compile(r"""["]\$(?:PWD|\{PWD\})["](?=/)|'[^']*'|"((?:[^"\\]|\\[\s\S])*)"|(?:[^'"\\]|\\[\s\S])+""")
_PWD_ELSEWHERE = re.compile(r"(?<!\S)-C|--(?:chdir|directory|cwd|prefix)\b|execdir|\b(?:chdir|ln)\b")


def from_here(command: str, cwd: str) -> str:
    """The shell keeps PWD on the folder it stands in, so ``$PWD/x`` is ``./x``, which every rule can follow. Beside a step
    that runs from another folder than the shell's (``env -C``) it is the whole path. A command that names PWD itself
    stays as typed."""
    if "PWD" not in command or re.search(r"(?<![$\w{])PWD\b", command):
        return command
    elsewhere = _PWD_ELSEWHERE.search(command)
    if elsewhere and re.search(r"\b(?:cd|pushd|popd)\b", command):
        return command
    folder = placed(cwd) if elsewhere else "."

    def spelled(text: str, unsafe: str) -> str:
        return _PWD_OPEN.sub(lambda found: found[1] + re.sub(unsafe, r"\\\g<0>", folder), text)

    def piece(found: re.Match) -> str:
        text, inner = found[0], found[1]
        opens = found.start() == 0 or command[found.start() - 1] in " \t\n;&|("
        if text[0] == "'" or (text[0] == '"' and not opens):
            return text  # a single-quoted `$PWD` is text
        if text[0] != '"':
            return spelled(text, _TO_ESCAPE) if opens else text[0] + spelled(text[1:], _TO_ESCAPE)
        return '"' + (spelled("$PWD/", r'["$`\\]')[:-1] if inner is None else spelled(inner, r'["$`\\]')) + '"'

    return _PWD_PIECE.sub(piece, command)
