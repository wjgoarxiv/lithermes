"""The programs a script starts, each written as the shell command it amounts to.

A check or a test helper that runs ``git status`` or ffmpeg is an ordinary step, so zero-touch lets a script
the run wrote start a program when that same command, typed, would run. This module only reads: it returns the
commands (or None when one cannot be read), and the guard's own rules judge them. Python is read with the
standard ``ast`` module and real name scoping; JavaScript with a small tokenizer and the same scoping idea.

Nothing is guessed. A start this reader cannot follow gives None, and the script is then refused; a word it
cannot know becomes ``$UNKNOWN``, which the rules read as any other expansion.
"""

from __future__ import annotations

import ast
import fnmatch
import os
import re
import stat
from pathlib import Path

UNKNOWN = "$UNKNOWN"
MAX_CODE = 300_000
MAX_COMMANDS = 60
MAX_DEPTH = 5


class Unread(Exception):
    pass


def _fail():
    raise Unread()


def _word(text):
    return {"word": str(text)}


def _unknown(source=""):
    return {"unknown": True, "source": source}


def _missing():
    return {"unknown": True, "missing": True, "source": ""}


def _is_word(value):
    return isinstance(value, dict) and "word" in value


def _is_list(value):
    return isinstance(value, dict) and "list" in value


def _flatten(value):
    if _is_list(value):
        return list(value["list"])
    return [value]


def _base_name(word):
    return str(word or "").split("/")[-1]


# ---- Python, read with ast and real name scoping -------------------------------------------------

_PY_STARTS = {"run", "call", "check_call", "check_output", "Popen", "getoutput", "getstatusoutput"}
_PY_NAMES = _PY_STARTS | {"PIPE", "DEVNULL", "STDOUT", "CalledProcessError", "TimeoutExpired", "CompletedProcess", "SubprocessError"}
_PY_HIDES = re.compile(
    r"^(?:system|popen\w*|exec(?:file|[lv]\w*)?|spawn\w*|posix_spawn\w*|fork\w*|eval|compile|subprocess|pty|getattr|setattr"
    r"|vars|globals|locals|importlib|runpy|ctypes|builtins|multiprocessing|create_subprocess\w*|subprocess_\w+|__\w+__)$"
)
_PY_STARTERS = re.compile(r"^(?:pexpect|ptyprocess|plumbum|sh|git|dulwich|pygit2|fabric|invoke|paramiko)$")
_PY_OWN = [
    (re.compile(r"^(?:rmtree|remove|unlink|rmdir)$"), "rm -rf"),
    (re.compile(r"^(?:open|read_text|read_bytes)$"), "cat"),
    (re.compile(r"^write_(?:text|bytes)$"), "tee"),
    (re.compile(r"^(?:move|rename)$"), "mv"),
    (re.compile(r"^(?:copy2?|copyfile|copytree)$"), "cp -r"),
]
_OWN_REPO = {"add", "commit", "config", "checkout", "switch", "branch", "tag", "merge", "rm", "mv", "reset", "update-ref", "worktree", "stash"}
_OWN_SETTING = re.compile(r"^(?:user\.(?:name|email)|commit\.gpgsign|init\.defaultBranch|core\.autocrlf)=", re.I)
_HANDED_ON = re.compile(r"^(?:git|gh|npm|pnpm|yarn|npx|cargo|twine|docker|sudo|doas|security|printenv|env|pass|op|aws|gcloud|vault|defaults|rm|curl|wget|scp|rsync|(?:ba|z|da|k)?sh)$")
_NAMED_IN = re.compile(r"^(?:git|gh|npm|pnpm|yarn|npx|cargo|twine|docker|sudo)$")
_RUNNERS = re.compile(r"^(?:python[\d.]*|node|nodejs|bun|deno|tsx|ts-node|perl|ruby|php|lua\w*|osascript|(?:ba|z|da|k)?sh)$")
_MANAGERS = re.compile(r"^(?:npm|pnpm|yarn|bun|g?make)$")
_RUNS_ARGUMENTS = re.compile(r"^(?:ssh|osascript|g?make|just|npx|bunx|xargs|env|nohup|time|nice|parallel|watch|expect|script|docker|find|awk|gawk|sudo|exec|command|eval)$")
_CODE_UNKNOWN = re.compile(r"\s(?:-[A-Za-z]*[ce]|--eval|--print|--exec|--command)[\s=]+\"?[^\"]*\$UNKNOWN")
_PRINTS = re.compile(r"(?:^|[\n;|&(]\s*)(?:\S*\/)?(?:cat|tac|nl|head|tail|less|more|bat|[efrz]?grep|rg|sed|g?awk|cut|sort|uniq|jq|yq|diff|cp|mv|install|tar|zip|gzip|base64|xxdg|xxd|od|hexdump|strings|openssl|curl|wget|scp|rsync|source|\.)\s")
_WRITES = re.compile(r"write|append|copy|^cp|rename|^mv|move|link|dump|save|extract|unpack|chmod", re.I)
_BUILTINS = {
    "print", "len", "str", "repr", "open", "range", "list", "tuple", "set", "dict", "sorted", "reversed", "enumerate", "zip",
    "isinstance", "issubclass", "type", "id", "hash", "bool", "int", "float", "bytes", "bytearray", "abs", "min", "max", "sum",
    "any", "all", "map", "filter", "getattr", "setattr", "hasattr", "vars", "dir", "input", "format", "round", "divmod",
    "iter", "next", "slice", "super", "object", "property", "staticmethod", "classmethod", "Exception", "ValueError",
}
_STDLIB_TOP = {
    "os", "sys", "re", "json", "pathlib", "shutil", "tempfile", "subprocess", "string", "textwrap", "itertools", "functools",
    "collections", "typing", "math", "random", "time", "datetime", "hashlib", "io", "ast", "unittest", "pytest", "importlib",
}


class _Scope:
    def __init__(self, kind, node=None, parent=None):
        self.kind = kind  # module | function | class
        self.node = node
        self.parent = parent
        self.bindings = {}  # name -> {"kind":..., "value":expr node|None, "count":int, "func":node}
        self.children = []
        self.mixed = set()


def _target_names(target):
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, (ast.Tuple, ast.List)):
        out = []
        for elt in target.elts:
            out.extend(_target_names(elt))
        return out
    if isinstance(target, ast.Starred):
        return _target_names(target.value)
    return []


class _PyReader:
    def __init__(self, tree, file, cwd):
        self.tree = tree
        self.file = file
        self.cwd = cwd
        self.functions = []  # {node, scope(parent scope), name, params, method, outside, qual}
        self.module_scope = _Scope("module")
        self.scopes = [self.module_scope]
        self.scope_of_node = {}
        self._node_scope = {}
        self._build_scope(self.module_scope, tree.body, top=True)
        self._collect_functions(self.module_scope, tree.body, cls=False)
        self.helpers = set()
        self._collect_helpers()

    # -- scope construction --
    def _bind(self, scope, name, kind, node=None):
        cur = scope.bindings.get(name)
        if cur is None:
            scope.bindings[name] = {"kind": kind, "value": node, "count": 1, "nodes": [node] if node else []}
        else:
            cur["count"] += 1
            if node is not None:
                cur["nodes"].append(node)
            if kind in ("assign", "for", "with", "param", "del") and cur["kind"] not in ("param",):
                cur["kind"] = kind if cur["count"] == 1 else cur["kind"]

    def _build_scope(self, scope, body, top=False):
        """Walk statements of one scope (not nested scopes): record bindings and child scopes."""
        params = []
        if scope.kind == "function" and scope.node is not None:
            args = scope.node.args
            allargs = list(getattr(args, "posonlyargs", [])) + list(args.args)
            params = [a.arg for a in allargs]
            if args.vararg:
                params.append(args.vararg.arg)
            params += [a.arg for a in args.kwonlyargs]
            if args.kwarg:
                params.append(args.kwarg.arg)
            for name in params:
                self._bind(scope, name, "param")
        def visit(node):
            self._node_scope[id(node)] = scope
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self._bind(scope, node.name, "def", node)
                child = _Scope("function", node, scope)
                self.scopes.append(child)
                scope.children.append(child)
                self.scope_of_node[id(node)] = child
                self._build_scope(child, node.body)
                return
            if isinstance(node, ast.ClassDef):
                self._bind(scope, node.name, "class", node)
                child = _Scope("class", node, scope)
                self.scopes.append(child)
                scope.children.append(child)
                self.scope_of_node[id(node)] = child
                self._build_scope(child, node.body)
                return
            if isinstance(node, ast.Lambda):
                return
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self._bind(scope, alias.asname or alias.name.split(".")[0], "import-module", node)
                return
            if isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name == "*":
                        continue
                    self._bind(scope, alias.asname or alias.name, "import-name", node)
                return
            if isinstance(node, ast.Global):
                scope.mixed.update(node.names)
                return
            if isinstance(node, ast.Nonlocal):
                scope.mixed.update(node.names)
                return
            if isinstance(node, ast.Delete):
                for t in node.targets:
                    for name in _target_names(t):
                        self._bind(scope, name, "del")
                return
            if isinstance(node, ast.NamedExpr):
                for name in _target_names(node.target):
                    self._bind(scope, name, "assign", node.value)
            elif isinstance(node, ast.Assign):
                for t in node.targets:
                    for name in _target_names(t):
                        self._bind(scope, name, "assign", node.value)
            elif isinstance(node, ast.AnnAssign):
                for name in _target_names(node.target):
                    self._bind(scope, name, "assign", node.value)
            elif isinstance(node, ast.AugAssign):
                for name in _target_names(node.target):
                    self._bind(scope, name, "augassign", node.value)
            elif isinstance(node, (ast.For, ast.AsyncFor)):
                for name in _target_names(node.target):
                    self._bind(scope, name, "for")
            elif isinstance(node, (ast.With, ast.AsyncWith)):
                for item in node.items:
                    if item.optional_vars is not None:
                        for name in _target_names(item.optional_vars):
                            self._bind(scope, name, "with")
            elif isinstance(node, ast.comprehension):
                for name in _target_names(node.target):
                    self._bind(scope, name, "for")
            for child in ast.iter_child_nodes(node):
                visit(child)
        for node in body:
            visit(node)

    def _collect_functions(self, scope, body, cls):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                child = self.scope_of_node.get(id(node))
                args = node.args
                pos = [a.arg for a in list(getattr(args, "posonlyargs", [])) + list(args.args)]
                params = [{"name": name} for name in pos]
                if args.vararg:
                    params.append({"name": args.vararg.arg, "rest": True})
                params += [{"name": a.arg, "kwonly": True} for a in args.kwonlyargs]
                if args.kwarg:
                    params.append({"name": args.kwarg.arg, "kwargs": True})
                defaults = {}
                for name, default in zip(reversed(pos), reversed(args.defaults)):
                    defaults[name] = default
                self.functions.append({
                    "node": node, "scope": child, "parent": scope, "name": node.name,
                    "params": params, "defaults": defaults,
                    "method": bool(cls and pos and pos[0] in ("self", "cls")),
                    "outside": bool(node.decorator_list),
                })
                if child is not None:
                    self._collect_functions(child, node.body, cls=False)
            elif isinstance(node, ast.ClassDef):
                child = self.scope_of_node.get(id(node))
                if child is not None:
                    self._collect_functions(child, node.body, cls=True)
            else:
                for sub in ast.iter_child_nodes(node):
                    if isinstance(sub, ast.stmt):
                        self._collect_functions(scope, [sub], cls=cls)

    def _collect_helpers(self):
        for node in ast.walk(self.tree):
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
                top = module.split(".")[0]
                if node.level and node.level > 0 or (top and top not in _STDLIB_TOP):
                    for alias in node.names:
                        if alias.name != "*":
                            self.helpers.add(alias.asname or alias.name)
                if module == "subprocess" and any(a.name == "*" for a in node.names):
                    _fail()
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if _PY_STARTERS.match(alias.name.split(".")[0]):
                        _fail()

    def _resolve(self, scope, name):
        """(owner_scope, binding) for a name used in scope, following Python's local rules; None if free."""
        cur = scope
        innermost = True
        while cur is not None:
            if name in cur.mixed:
                _fail()
            binding = cur.bindings.get(name)
            if binding is not None:
                if cur.kind == "function" and innermost:
                    return cur, binding
                if cur.kind == "class" and not innermost:
                    cur = cur.parent
                    innermost = False
                    continue
                return cur, binding
            if cur.kind == "class":
                cur = cur.parent
                innermost = False
                continue
            cur = cur.parent
            innermost = False
        return None

    def _scope_of(self, node):
        return getattr(self, "_node_scope", {}).get(id(node), self.module_scope)

    # -- values --
    def _value(self, expr, scope, env, depth=0):
        if expr is None or depth > 16:
            return _unknown()
        if isinstance(expr, ast.NamedExpr):
            return self._value(expr.value, scope, env, depth + 1)
        if isinstance(expr, ast.Constant):
            if isinstance(expr.value, str):
                return {"word": expr.value, "at": [id(expr)]}
            if expr.value is None:
                return _missing()
            return _unknown(repr(expr.value))
        if isinstance(expr, ast.Name):
            value = self._name_value(expr.id, scope, env, depth)
            if isinstance(value, dict) and value.get("unknown") and "key" not in value:
                resolved = self._resolve(scope, expr.id)
                if resolved is not None and resolved[1]["kind"] == "assign" and resolved[1]["count"] > 1:
                    value = {**value, "key": f"{expr.id}@{id(expr)}"}
            return value
        if isinstance(expr, (ast.List, ast.Tuple, ast.Set)):
            items = []
            for elt in expr.elts:
                if isinstance(elt, ast.Starred):
                    inner = self._value(elt.value, scope, env, depth + 1)
                    if _is_list(inner):
                        items.extend(inner["list"])
                    else:
                        items.append({**inner, "spread": True})
                else:
                    items.append(self._value(elt, scope, env, depth + 1))
            return {"list": items}
        if isinstance(expr, ast.Dict):
            pairs = {}
            for key_node, val_node in zip(expr.keys, expr.values):
                if key_node is None:
                    inner = self._value(val_node, scope, env, depth + 1)
                    if isinstance(inner, dict) and "dict" in inner:
                        pairs.update(inner["dict"])
                    else:
                        return _unknown()
                else:
                    key = self._value(key_node, scope, env, depth + 1)
                    if not _is_word(key):
                        return _unknown()
                    pairs[key["word"]] = self._value(val_node, scope, env, depth + 1)
            return {"dict": pairs}
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
            left = self._value(expr.left, scope, env, depth + 1)
            right = self._value(expr.right, scope, env, depth + 1)
            if _is_list(left) or _is_list(right):
                return {"list": _flatten(left) + _flatten(right)}
            if _is_word(left) or _is_word(right):
                return {"word": _word_text(left) + _word_text(right), "at": list(left.get("at", [])) + list(right.get("at", []))}
            return _unknown()
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Div):
            left = self._value(expr.left, scope, env, depth + 1)
            right = self._value(expr.right, scope, env, depth + 1)
            if _is_word(left) and _is_word(right):
                return _word(os.path.join(left["word"], right["word"]) if not os.path.isabs(right["word"]) else right["word"])
            return _unknown()
        if isinstance(expr, ast.JoinedStr):
            parts = []
            for part in expr.values:
                if isinstance(part, ast.Constant) and isinstance(part.value, str):
                    parts.append(part.value)
                elif isinstance(part, ast.FormattedValue):
                    inner = self._value(part.value, scope, env, depth + 1)
                    parts.append(inner["word"] if _is_word(inner) else UNKNOWN)
                else:
                    parts.append(UNKNOWN)
            return _word("".join(parts))
        if isinstance(expr, ast.FormattedValue):
            return self._value(expr.value, scope, env, depth + 1)
        if isinstance(expr, ast.Attribute):
            return self._attribute_value(expr, scope, env, depth)
        if isinstance(expr, ast.Call):
            return self._call_value(expr, scope, env, depth)
        if isinstance(expr, ast.Subscript):
            return _unknown()
        return _unknown()

    def _name_value(self, name, scope, env, depth=0):
        if name == "__file__" and self.file:
            return _word(self.file)
        if name in env:
            return env[name]
        resolved = self._resolve(scope, name)
        if resolved is None:
            if name in _BUILTINS:
                return _unknown(name)
            return _unknown(name)
        owner, binding = resolved
        kind = binding["kind"]
        if kind == "param":
            return _unknown(name)
        if kind == "import-module":
            return {"module": name, "binding_scope": owner}
        if kind == "assign" and binding["count"] == 1 and binding.get("value") is not None:
            # A name set in an enclosing function is read through that function's own parameters, which
            # this place does not hold unless it is the same function.
            inner_env = env if owner is scope else {}
            return self._value(binding["value"], owner, inner_env, depth + 1)
        return _unknown(name)

    def _attribute_value(self, expr, scope, env, depth):
        parts = []
        cur = expr
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        parts.reverse()
        if isinstance(cur, ast.Name) and cur.id == "sys" and parts == ["executable"]:
            resolved = self._resolve(scope, "sys")
            if resolved and resolved[1]["kind"] == "import-module":
                return _word("python3")
            return _unknown()
        base = self._value(cur, scope, env, depth + 1)
        if _is_word(base):
            word = base["word"]
            for part in parts:
                if part == "parent":
                    word = os.path.dirname(word)
                else:
                    return _unknown()
            return _word(word)
        return _unknown()

    def _call_value(self, expr, scope, env, depth):
        fn = expr.func
        # Path(x), str(x), and path joins read as the word they build.
        dotted = _dotted(fn)
        if dotted in ("Path", "str", "os.fspath") and expr.args:
            return self._value(expr.args[0], scope, env, depth + 1)
        if dotted in ("os.path.join", "join") and expr.args:
            values = [self._value(arg, scope, env, depth + 1) for arg in expr.args]
            if all(_is_word(v) for v in values):
                word = values[0]["word"]
                for value in values[1:]:
                    word = value["word"] if os.path.isabs(value["word"]) else os.path.join(word, value["word"])
                return _word(word)
            return _unknown()
        if dotted == "Path.home" and not expr.args:
            return _word(str(Path.home()))
        if dotted in ("Path.home", "os.path.expanduser") and expr.args:
            inner = self._value(expr.args[0], scope, env, depth + 1)
            if _is_word(inner):
                return _word(os.path.expanduser(inner["word"]))
            if dotted == "Path.home":
                return _word(str(Path.home()))
            return _unknown()
        if dotted in ("os.getcwd", "Path.cwd"):
            return _word(self.cwd) if self.cwd else _unknown()
        if isinstance(fn, ast.Attribute) and fn.attr in ("resolve", "absolute"):
            base = self._value(fn.value, scope, env, depth + 1)
            return base if _is_word(base) else _unknown()
        if isinstance(fn, ast.Attribute) and fn.attr == "parent":
            return _unknown()
        return _unknown()

    # -- environments and calls --
    def _is_start_name(self, scope, name):
        resolved = self._resolve(scope, name)
        if resolved is None:
            return False
        owner, binding = resolved
        if binding["kind"] != "import-name":
            return False
        if owner is not self.module_scope and owner.kind == "function" and binding["kind"] == "param":
            return False
        node = binding.get("value")
        module = getattr(node, "module", "") or ""
        if module.split(".")[0] != "subprocess":
            return False
        original = name
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if (alias.asname or alias.name) == name:
                    original = alias.name
        return original in _PY_STARTS

    def _module_alias(self, scope, name):
        resolved = self._resolve(scope, name)
        if resolved is None:
            return None
        owner, binding = resolved
        if binding["kind"] != "import-module":
            return None
        node = binding.get("value")
        if isinstance(node, ast.Import):
            for alias in node.names:
                if (alias.asname or alias.name.split(".")[0]) == name:
                    return alias.name
        return name

    def _find_function(self, scope, name):
        resolved = self._resolve(scope, name)
        if resolved is None:
            return None
        owner, binding = resolved
        if binding["kind"] != "def":
            return None
        for fn in self.functions:
            if fn["node"] is binding.get("value") or (fn["name"] == name and fn["parent"] is owner):
                return fn
        return None

    def _call_env(self, fn, call, scope, env, depth):
        """Parameter values for fn at one call site, or None when the call cannot be followed."""
        if depth > MAX_DEPTH:
            return None
        args = call.args
        values = []
        for arg in args:
            if isinstance(arg, ast.Starred):
                inner = self._value(arg.value, scope, env)
                if not _is_list(inner):
                    return None
                values.extend(inner["list"])
            else:
                values.append(self._value(arg, scope, env))
        by_name = {}
        for kw in call.keywords:
            if kw.arg is None:
                inner = self._value(kw.value, scope, env)
                if not (isinstance(inner, dict) and "dict" in inner):
                    return None
                by_name.update(inner["dict"])
            else:
                by_name[kw.arg] = self._value(kw.value, scope, env)
        given = {}
        pos_params = [p for p in fn["params"] if not p.get("kwonly") and not p.get("kwargs")]
        rest = next((p for p in fn["params"] if p.get("rest")), None)
        rest_index = fn["params"].index(rest) if rest else None
        for index, param in enumerate(fn["params"]):
            name = param["name"]
            if param.get("kwargs"):
                given[name] = {"dict": {k: v for k, v in by_name.items() if k not in {p["name"] for p in fn["params"]}}}
                continue
            if param.get("kwonly"):
                if name in by_name:
                    given[name] = by_name[name]
                elif name in fn["defaults"]:
                    given[name] = self._value(fn["defaults"][name], fn["parent"], {})
                else:
                    given[name] = _missing()
                continue
            if rest is not None and index == rest_index:
                given[name] = {"list": values[index:]}
                continue
            if name in by_name:
                given[name] = by_name[name]
            elif index < len(values):
                given[name] = values[index]
            elif name in fn["defaults"]:
                given[name] = self._value(fn["defaults"][name], fn["parent"], {})
            else:
                given[name] = _missing()
        return given

    def _envs_at(self, fn, depth=0):
        if fn is None:
            return [{}]
        if fn["method"] or fn["outside"]:
            return [self._blind_env(fn)]
        callers = []
        for node in ast.walk(self.tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
                continue
            if node.func.id != fn["name"]:
                continue
            scope = self._scope_of(node)
            if self._find_function(scope, fn["name"]) is not fn:
                continue
            for env in self._envs_of_scope(scope, depth + 1):
                if env is None:
                    return [self._blind_env(fn)]
                given = self._call_env(fn, node, scope, env, depth + 1)
                if given is None:
                    return [self._blind_env(fn)]
                callers.append(given)
                if len(callers) > MAX_COMMANDS:
                    return [self._blind_env(fn)]
        if not callers:
            return [self._blind_env(fn)]
        return callers

    def _blind_env(self, fn):
        return {p["name"]: _unknown(p["name"]) for p in fn["params"]}

    def _envs_of_scope(self, scope, depth):
        if scope is None or scope.kind == "module":
            return [{}]
        fn = next((f for f in self.functions if f["scope"] is scope), None)
        if fn is None:
            return [{}]
        return self._envs_at(fn, depth)

    def _own_calls(self, scope):
        """Call nodes standing in scope itself (nested function and class bodies excluded)."""
        out = []
        def walk(node):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                for part in list(getattr(node, "decorator_list", [])) + list(node.args.defaults) + list(node.args.kw_defaults):
                    if part is not None:
                        walk(part)
                return
            if isinstance(node, ast.Lambda):
                return
            if isinstance(node, ast.Call):
                out.append(node)
            for child in ast.iter_child_nodes(node):
                walk(child)
        body = self.tree.body if scope.kind == "module" else (scope.node.body if scope.node else [])
        for node in body:
            if scope.kind == "module" and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            walk(node)
        return out

    def _check_hiding(self, loads):
        parents = {}
        for node in ast.walk(self.tree):
            for child in ast.iter_child_nodes(node):
                parents[id(child)] = node
        for node in ast.walk(self.tree):
            scope = self._scope_of(node)
            if isinstance(node, ast.ImportFrom):
                top = (node.module or "").split(".")[0]
                if _PY_STARTERS.match(top):
                    _fail()
                if top in {"subprocess"} and any(a.name == "*" for a in node.names):
                    _fail()
                continue
            if isinstance(node, ast.Name):
                name = node.id
                resolved = self._resolve(scope, name)
                shadowed = resolved is not None and resolved[1]["kind"] in ("param", "assign", "def", "class", "for", "with")
                parent = parents.get(id(node))
                member_base = isinstance(parent, ast.Attribute) and parent.value is node
                if name in ("eval", "exec", "compile", "__import__", "import_module") and not shadowed:
                    _fail()
                if name == "subprocess" and resolved is not None and resolved[1]["kind"] == "import-module" and not member_base and not isinstance(parent, (ast.Import, ast.ImportFrom)):
                    _fail()
                if name == "importlib" and resolved is not None and resolved[1]["kind"] == "import-module":
                    attr = parent.attr if isinstance(parent, ast.Attribute) and parent.value is node else None
                    if attr is not None and attr not in ("util", "metadata", "resources", "machinery"):
                        _fail()
                    if attr is None and not isinstance(parent, (ast.Import, ast.ImportFrom)):
                        _fail()
                if isinstance(node.ctx, ast.Load) and re.match(r"^__\w+__$", name) and name not in ("__file__", "__name__", "__doc__", "__version__"):
                    if not (isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))):
                        _fail()
                continue
            if isinstance(node, ast.Attribute):
                attr = node.attr
                base = node.value
                if re.match(r"^__\w+__$", attr) and attr not in ("__name__", "__file__", "__doc__", "__version__", "__init__", "__main__", "__future__", "__enter__", "__exit__", "__class__", "__dict__"):
                    _fail()
                if attr == "__class__":
                    _fail()
                if isinstance(base, ast.Name):
                    module = self._module_alias(scope, base.id)
                    if module == "subprocess" and attr not in _PY_NAMES:
                        _fail()
                    if module == "os" and re.match(r"^(?:exec\w*|spawn\w*|posix_spawn\w*|fork\w*|popen\w*|system)$", attr) and attr not in ("system", "popen"):
                        _fail()
                    if module == "os" and attr == "environ":
                        pass
                    if base.id == "re" and attr == "compile":
                        pass
                continue
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("getattr", "setattr"):
                if len(node.args) >= 2:
                    second = self._value(node.args[1], scope, {})
                    if _is_word(second) and re.fullmatch(r"\w+", second["word"]) and not _PY_HIDES.match(second["word"]):
                        continue
                _fail()
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Subscript) and isinstance(target.value, ast.Attribute) and target.value.attr == "environ":
                        key = self._value(target.slice, scope, {})
                        value = self._value(node.value, scope, {})
                        if not _is_word(key) or key["word"] not in ("PATH",) and loads(key["word"] if _is_word(key) else "", UNKNOWN):
                            if not (_is_word(value) and value["word"] in ("", "/dev/null")) and "missing" not in value:
                                _fail()
        # environment loaders passed to a start are checked where the start is read

    def _env_option_bad(self, value, loads):
        if not (isinstance(value, dict) and "dict" in value):
            return True
        for key, item in value["dict"].items():
            if not loads(key, item["word"] if _is_word(item) else UNKNOWN):
                continue
            if _is_word(item) and item["word"] in ("", "/dev/null"):
                continue
            if isinstance(item, dict) and item.get("missing"):
                continue
            if _is_word(item) and item["word"] == "os.environ":
                continue
            return True
        return False

    def _read_call(self, call, scope, env, what, loads, moved=False):
        by_name = {}
        for kw in call.keywords:
            if kw.arg is not None:
                by_name[kw.arg] = self._value(kw.value, scope, env)
        if "executable" in by_name or "preexec_fn" in by_name:
            _fail()
        if "env" in by_name and self._env_option_bad(by_name["env"], loads):
            _fail()
        if len(call.args) > 1 and not (call.args and isinstance(call.args[0], ast.Starred)):
            # subprocess takes one positional command (plus its keyword options); a second positional is unread.
            if what not in ("getoutput", "getstatusoutput"):
                _fail()
        folder = {"unknown": True, "source": ""} if moved else None
        if "cwd" in by_name:
            cwd_value = by_name["cwd"]
            if not (isinstance(cwd_value, dict) and cwd_value.get("missing")):
                folder = cwd_value
        first = by_name.get("args") or (self._value(call.args[0], scope, env) if call.args else _fail())
        shell_value = by_name.get("shell")
        shell_on = shell_value is not None and not (isinstance(shell_value, dict) and shell_value.get("missing")) and not (_is_word(shell_value) and shell_value["word"] in ("False", "false", "0"))
        as_text = what in ("getoutput", "getstatusoutput") or shell_on
        if as_text:
            parts = _flatten(first)
            text = " ".join(part["word"] if _is_word(part) else UNKNOWN for part in parts)
            return {"text": text, "folder": folder}
        return {"list": _flatten(first), "folder": folder}

    def _handed_on(self, name, values, pending):
        flat = []
        for value in values:
            flat.extend(_flatten(value))
        text = flat[0]["word"] if flat and _is_word(flat[0]) and " " in flat[0]["word"] else None
        in_name = next((part.lower() for part in re.split(r"_|(?=[A-Z])", name) if _NAMED_IN.match(part.lower())), None)
        if _HANDED_ON.match(name):
            pending.append({"list": [_word(name), *flat], "folder": None})
        elif in_name and flat and _is_word(flat[0]) and (flat[0]["word"].startswith("-") or re.fullmatch(r"[a-z][a-z-]*", flat[0]["word"])) and not _HANDED_ON.match(flat[0]["word"]):
            pending.append({"list": [_word(in_name), *flat], "folder": None})
        elif flat and _is_word(flat[0]) and _HANDED_ON.match(_base_name(flat[0]["word"].split(" ")[0])):
            if text:
                pending.append({"text": text, "folder": None})
            else:
                pending.append({"list": flat, "folder": None})

    def _own_work(self, call, scope, env):
        """The file work a call itself does, as a shell command, or None."""
        fn = call.func
        name = None
        receiver = None
        two = False
        if isinstance(fn, ast.Name):
            name = fn.id
            if self._find_function(scope, name) is not None:
                return None
        elif isinstance(fn, ast.Attribute):
            name = fn.attr
            receiver = fn.value
            if isinstance(receiver, ast.Name) and receiver.id == "os" and name == "remove":
                pass
            elif name == "remove" and not (isinstance(receiver, ast.Name) and receiver.id == "os"):
                return None
            if isinstance(receiver, ast.Name) and receiver.id in ("io",) and name == "open":
                pass
        if name is None:
            return None
        matched = next((cmd for pattern, cmd in _PY_OWN if pattern.match(name)), None)
        if matched is None:
            return None
        if name == "open" and isinstance(fn, ast.Name):
            mode = None
            if len(call.args) >= 2:
                mode_value = self._value(call.args[1], scope, env)
                mode = mode_value["word"] if _is_word(mode_value) else None
            for kw in call.keywords:
                if kw.arg == "mode":
                    mode_value = self._value(kw.value, scope, env)
                    mode = mode_value["word"] if _is_word(mode_value) else None
            matched = "tee" if mode and re.fullmatch(r"[rbt+]*[wax][bt+]*", mode) else "cat"
            files = call.args[:1]
        elif receiver is not None and name in ("read_text", "read_bytes", "write_text", "write_bytes", "unlink", "rmdir"):
            files = [receiver]
        elif name in ("move", "rename", "copy", "copy2", "copyfile", "copytree"):
            files = call.args[:2]
        else:
            files = call.args[:1]
        words = []
        places = []
        for expr in files:
            if isinstance(expr, ast.Starred):
                return None
            value = self._value(expr, scope, env)
            if not _is_word(value) or UNKNOWN in value["word"]:
                return None
            words.append(value["word"])
            places.extend(value.get("at", []))
        if not words:
            return None
        return {"text": f"{matched} " + " ".join(_quoted(word) for word in words), "folder": None, "places": places}

    def commands(self, loads, secret):
        self._check_hiding(loads)
        self._moved = any(
            isinstance(node, ast.Call) and ((isinstance(node.func, ast.Attribute) and node.func.attr == "chdir") or (isinstance(node.func, ast.Name) and node.func.id == "chdir"))
            for node in ast.walk(self.tree)
        )
        pending = []
        scopes = [self.module_scope] + [s for s in self.scopes if s.kind == "function"]
        for scope in scopes:
            fn = next((f for f in self.functions if f["scope"] is scope), None)
            envs = [{}] if scope.kind == "module" else self._envs_at(fn)
            for call in self._own_calls(scope):
                for env in envs:
                    own = self._own_work(call, scope, env)
                    if own is not None:
                        pending.append(own)
                        continue
                    self._classify_call(call, scope, env, pending, loads)
                if len(pending) > MAX_COMMANDS * 4:
                    _fail()
        for assign in ast.walk(self.tree):
            if not (isinstance(assign, ast.Assign) and isinstance(assign.value, ast.Lambda) and len(assign.targets) == 1 and isinstance(assign.targets[0], ast.Name)):
                continue
            lam = assign.value
            name = assign.targets[0].id
            scope = self._scope_of(assign)
            pos = [a.arg for a in list(getattr(lam.args, "posonlyargs", [])) + list(lam.args.args)]
            params = [{"name": p} for p in pos]
            if lam.args.vararg:
                params.append({"name": lam.args.vararg.arg, "rest": True})
            params += [{"name": a.arg, "kwonly": True} for a in lam.args.kwonlyargs]
            if lam.args.kwarg:
                params.append({"name": lam.args.kwarg.arg, "kwargs": True})
            defaults = {}
            for pname, default in zip(reversed(pos), reversed(lam.args.defaults)):
                defaults[pname] = default
            fake = {"params": params, "defaults": defaults}
            envs = []
            for node in ast.walk(self.tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == name and node is not assign:
                    given = self._call_env(fake, node, self._scope_of(node), {}, 0)
                    envs.append(given if given is not None else {})
            if not envs:
                envs = [{p["name"]: _unknown(p["name"]) for p in params}]
            for env in envs:
                for node in ast.walk(lam.body):
                    if isinstance(node, ast.Call):
                        own = self._own_work(node, scope, env)
                        if own is not None:
                            pending.append(own)
                        else:
                            self._classify_call(node, scope, env, pending, loads)
        return self._finish(pending, secret)

    def _classify_call(self, call, scope, env, pending, loads):
        fn = call.func
        # getattr(subprocess, "run")(...)
        if isinstance(fn, ast.Call) and isinstance(fn.func, ast.Name) and fn.func.id == "getattr" and len(fn.args) >= 2:
            target = self._value(fn.args[1], scope, env)
            module = self._value(fn.args[0], scope, env)
            if _is_word(target) and target["word"] in _PY_STARTS and isinstance(module, dict) and module.get("module"):
                pending.append(self._read_call(call, scope, env, target["word"], loads, moved=getattr(self, '_moved', False)))
                return
            _fail()
        if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name):
            base = fn.value.id
            module = self._module_alias(scope, base)
            if module == "subprocess" and fn.attr in _PY_STARTS:
                pending.append(self._read_call(call, scope, env, fn.attr, loads, moved=getattr(self, '_moved', False)))
                return
            if module == "os" and fn.attr in ("system", "popen"):
                pending.append(self._read_call(call, scope, env, "getoutput", loads, moved=getattr(self, '_moved', False)))
                return
            if fn.attr in self.helpers:
                values = [self._value(arg, scope, env) for arg in call.args]
                self._handed_on(fn.attr, values, pending)
            return
        if isinstance(fn, ast.Name):
            name = fn.id
            if self._is_start_name(scope, name):
                pending.append(self._read_call(call, scope, env, name, loads, moved=getattr(self, '_moved', False)))
                return
            if self._find_function(scope, name) is not None:
                return
            if name in self.helpers:
                values = []
                for arg in call.args:
                    values.append(self._value(arg.value if isinstance(arg, ast.Starred) else arg, scope, env))
                self._handed_on(name, values, pending)
                return
            if name in ("getoutput", "getstatusoutput") and self._is_start_name(scope, name):
                pending.append(self._read_call(call, scope, env, name, loads, moved=getattr(self, '_moved', False)))
            return

    def _folder_key(self, value):
        if value is None:
            return ""
        if _is_word(value):
            return value["word"]
        if isinstance(value, dict) and value.get("missing"):
            return ""
        if isinstance(value, dict) and value.get("key"):
            return value["key"]
        if isinstance(value, dict) and value.get("unknown"):
            return "unknown:" + str(value.get("source") or "")
        return ""

    def _finish(self, pending, secret):
        roots = set()
        for item in pending:
            words = item.get("list")
            if not words or _base_name(words[0]["word"] if _is_word(words[0]) else None) != "git":
                continue
            git = _git_parts(words)
            target_item = next((w for w in reversed(git["rest"][1:]) if not (_is_word(w) and w["word"].startswith("-"))), None)
            made = target_item or git["folder"] or item.get("folder")
            made_word = made["word"] if _is_word(made) else None
            already = bool(made_word and UNKNOWN not in made_word and self.cwd and os.path.exists(os.path.join(made_word if os.path.isabs(made_word) else os.path.join(self.cwd, made_word), ".git")))
            if git["verb"] == "init" and not already:
                roots.add(self._folder_key(made))
        found = []
        runs = {}
        others = False
        for item in pending:
            words = item.get("list")
            folder = item.get("folder")
            command = item.get("text")
            if words and _base_name(words[0]["word"] if _is_word(words[0]) else None) == "git":
                git = _git_parts(words)
                if git["folder"] is not None:
                    folder = git["folder"]
                key = self._folder_key(folder)
                if git["verb"] == "init" or (git["verb"] in _OWN_REPO and key and key in roots):
                    continue
                shown_words = [words[0], *git["rest"]] if git["folder"] is not None else words
                command = " ".join(w["word"] if _is_word(w) else UNKNOWN for w in shown_words)
            elif words:
                command = " ".join(w["word"] if _is_word(w) else UNKNOWN for w in words)
            if command is None:
                continue
            if "\0" in command or "\r" in command or _CODE_UNKNOWN.search(command):
                _fail()
            line_words = words if words else [{"word": w} for w in command.split() if w]
            program = _base_name(line_words[0]["word"] if line_words and _is_word(line_words[0]) else None)
            operands = [w["word"] for w in line_words[1:] if _is_word(w) and not w["word"].startswith("-")]
            if _is_fed([w["word"] if _is_word(w) else UNKNOWN for w in line_words]):
                _fail()
            if program in ("xargs", "parallel", "crontab", "at", "batch") or (program == "ssh" and len(operands) < 2):
                _fail()
            if _RUNNERS.match(program) and len(operands) == 0 and not any(_is_word(w) and re.fullmatch(r"-(?:c|e|p|-eval|-print|m|-version)", w["word"]) for w in line_words):
                _fail()
            if folder is not None and not _is_word(folder) and re.search(r"\brm\s(?:.*\s)?-(?:-recursive|\w*[rR])|\s-delete\b", command):
                _fail()
            if _RUNNERS.match(program) or _MANAGERS.match(program) or (line_words and _is_word(line_words[0]) and "/" in line_words[0]["word"]):
                named_operands = []
                if _RUNNERS.match(program) and operands:
                    first_item = next(w for w in line_words[1:] if _is_word(w) and not w["word"].startswith("-"))
                    named_operands.append((operands[0], list(first_item.get("at", []))))
                if _MANAGERS.match(program):
                    named_operands.append(("Makefile" if program.endswith("make") else "package.json", list(line_words[0].get("at", [])) if line_words else []))
                if line_words and _is_word(line_words[0]) and "/" in line_words[0]["word"]:
                    named_operands.append((line_words[0]["word"], list(line_words[0].get("at", []))))
                for word, places in named_operands:
                    if word and UNKNOWN not in word and _base_name(word):
                        runs.setdefault(_base_name(word), []).extend(places)
            else:
                others = True
            prefix = ""
            if folder is not None and _is_word(folder):
                prefix = f"cd {_quoted(folder['word'])}\n"
            elif folder is not None and isinstance(folder, dict) and folder.get("unknown"):
                prefix = f"cd {UNKNOWN}\n"
            found.append(prefix + command)
            if len(found) > MAX_COMMANDS:
                _fail()
        # A name the script writes and then runs.
        literals = []
        literal_places = []
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                literals.append(node.value)
                literal_places.append((node.value, id(node)))
        writes = others
        if not writes:
            for node in ast.walk(self.tree):
                if isinstance(node, ast.Call):
                    fname = node.func.id if isinstance(node.func, ast.Name) else (node.func.attr if isinstance(node.func, ast.Attribute) else "")
                    if _WRITES.search(fname or ""):
                        writes = True
                        break
                    if isinstance(node.func, ast.Name) and node.func.id == "open":
                        for arg in list(node.args[1:2]) + [kw.value for kw in node.keywords if kw.arg == "mode"]:
                            mode = arg.value if isinstance(arg, ast.Constant) else None
                            if isinstance(mode, str) and re.fullmatch(r"[rbt+]*[wax][bt+]*", mode):
                                writes = True
        if writes:
            write_places = set()
            for item in pending:
                if item.get("text", "").split()[0:1] and item["text"].split()[0] in ("tee", "cp", "mv"):
                    write_places.update(item.get("places", []))
            for name, places in runs.items():
                for literal, place in literal_places:
                    pieces = re.split(r"[\s/'\"=<>;&|()]+", literal)
                    named = name in pieces or (name == "Makefile" and any(re.fullmatch(r"(?:GNU)?makefile", p, re.I) for p in pieces))
                    if named and (place not in places or place in write_places):
                        _fail()
        # Secret names an unknown word may stand for, beside a printer.
        secrets = []
        for literal in literals:
            if len(literal) < 200 and secret(literal) and literal not in secrets:
                secrets.append(literal)
        secrets = secrets[:4]
        extra = []
        for command in found:
            if _PRINTS.search(command) and UNKNOWN in command:
                for name in secrets:
                    extra.append(re.sub(r"\"\$UNKNOWN\"|\$UNKNOWN(?!\w)", _quoted(name), command))
        found.extend(extra)
        return found


def _dotted(node):
    parts = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        return ".".join(reversed(parts))
    return ""


def _word_text(value):
    return value["word"] if _is_word(value) else UNKNOWN


def _quoted(text):
    text = str(text)
    return text if re.fullmatch(r"[\w./:=@%+,-]+", text) else '"' + re.sub(r'["\\`]|\$(?!UNKNOWN)', r"\\\g<0>", text) + '"'


def _is_fed(words):
    """A program that runs the text on its input, which this reader does not follow."""
    if not words:
        return False
    program = _base_name(words[0])
    args = words[1:]
    plain = [w for w in args if not w.startswith("-")]
    if program in ("ed", "ex", "red", "psql", "mysql", "gdb", "lldb", "bc", "m4"):
        return True
    if program == "sqlite3":
        return len(plain) < 2
    if program in ("make", "gmake"):
        for at, word in enumerate(args):
            if re.fullmatch(r"-[A-Za-z]*f-", word) or re.fullmatch(r"--(?:make)?file=-", word):
                return True
            if word in ("-f", "--file", "--makefile") and at + 1 < len(args) and args[at + 1] == "-":
                return True
        return False
    if program == "ssh":
        return bool(plain) and bool(re.fullmatch(r"(?:ba|z|da|k)?sh", _base_name(plain[-1])))
    if program in ("docker", "podman"):
        return any(re.fullmatch(r"-[a-z]*i[a-z]*|--interactive", w) for w in args)
    if re.fullmatch(r"(?:ba|z|da|k)?sh", program):
        return not any(re.fullmatch(r"-[A-Za-z]*c", w) for w in args) and any(re.fullmatch(r"-[A-Za-z]*[si][A-Za-z]*", w) for w in args)
    return bool(re.fullmatch(r"(?:python[\d.]*|node|nodejs|bun|deno)", program)) and any(w in ("-i", "--interactive", "-") for w in args)


def _git_parts(items):
    at = 1
    folder = None
    while at < len(items):
        word = items[at]["word"] if _is_word(items[at]) else None
        if word == "-C" and at + 1 < len(items) and not items[at + 1].get("spread"):
            folder = items[at + 1]
            at += 2
            continue
        if word == "-c" and at + 1 < len(items) and _is_word(items[at + 1]) and _OWN_SETTING.match(items[at + 1]["word"]):
            at += 2
            continue
        break
    verb = items[at]["word"] if at < len(items) and _is_word(items[at]) else None
    return {"folder": folder, "verb": verb, "rest": items[at:]}


# ---- JavaScript: a small tokenizer, then the same name scoping in spirit ---------------------------

_JS_STARTS = {"exec", "execSync", "execFile", "execFileSync", "spawn", "spawnSync", "fork"}
_JS_HIDES = re.compile(r"^(?:eval|Function|child_process|globalThis|global|mainModule|getBuiltinModule|execve|binding|dlopen|Reflect|Proxy|Bun|Deno|vm|Worker|createRequire|_load)$")
_JS_MODULE = re.compile(r"^(?:node:)?child_process$")
_HIDING_MODULE = re.compile(r"^(?:node:)?(?:child_process|vm|worker_threads|module|cluster|repl|inspector)$|^(?:execa|shelljs|cross-spawn|zx)(?:/|$)")
_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", "'": "'", '"': '"', "`": "`", "/": "/", "$": "$", "{": "{", "\n": ""}
_CODE_POINT = re.compile(r"\\(?:x([\da-f]{2})|u([\da-f]{4})|u\{([\da-f]{1,6})\}|U([\da-f]{8}))", re.I)
_REGEX_BEFORE = re.compile(r"^(?:return|typeof|case|in|of|do|else|void|delete|throw|new|await|yield)$")
_CLOSING = {"(": ")", "[": "]", "{": "}"}
_SAME_ANSWER = re.compile(r"^(?:join|resolve|String|str|Path|dirname|realpathSync|realpath|abspath|normalize|fileURLToPath|fspath|cwd|getcwd|tmpdir|gettempdir|mkdtempSync|mkdtemp|TemporaryDirectory)$")
_READS_LIST = re.compile(r"^(?:exec|execSync|execFile|execFileSync|spawn|spawnSync|fork|run|call|check_call|check_output|Popen|log|error|warn|info|print|len|String|str|repr|stringify|dumps|join|isArray|list|tuple|set|sorted|Set|equal|deepEqual|strictEqual|deepStrictEqual|write|includes|test)$")
_CHANGES = re.compile(r"^(?:push|unshift|splice|pop|shift|reverse|sort|fill|copyWithin|append|extend|insert|remove|clear)$")
_MAX_VALUE_DEPTH = 16


class _JsTokens:
    """The code as tokens: `name`, `text` (a string, $UNKNOWN where a part is not known) and `mark`."""

    def __init__(self, code):
        self.code = code
        self.tokens = []
        self.inner = []
        if not self._run():
            raise Unread()

    def _run(self):
        code = self.code
        tokens = self.tokens
        heads = []
        state = {"after_head": False, "at": 0, "line": 0, "line_start": 0}
        def push(kind, value, start):
            tokens.append({"type": kind, "value": value, "line": state["line"], "column": start - state["line_start"], "start": start, "end": state["at"]})
        def text(quote, fields, keep):
            start = state["at"]
            value = ""
            state["at"] += len(quote)
            while True:
                at = state["at"]
                if at >= len(code) or (len(quote) == 1 and quote != "`" and code[at] == "\n"):
                    return False
                if code.startswith(quote, at):
                    break
                ch = code[at]
                if ch == "\\":
                    match = _CODE_POINT.match(code[at:at + 12])
                    written = match.group(0) if match else code[at:at + 2]
                    hexpart = next((g for g in (match.groups() if match else ()) if g), "")
                    point = int(hexpart, 16) if hexpart else -1
                    value += chr(point) if 0 <= point <= 0x10FFFF else _ESCAPES.get(code[at + 1] if at + 1 < len(code) else "", UNKNOWN)
                    state["at"] += len(written)
                elif fields and code.startswith("${", at):
                    state["at"] += 2
                    if not nested():
                        return False
                    value += UNKNOWN
                else:
                    value += ch
                    state["at"] += 1
            state["at"] += len(quote)
            if keep:
                push("text", value, start)
                if UNKNOWN in value:
                    tokens[-1]["raw"] = code[start:state["at"]]
                row = code.find("\n", start)
                while keep and row >= 0 and row < state["at"]:
                    state["line"] += 1
                    state["line_start"] = row + 1
                    row = code.find("\n", row + 1)
            return True
        def nested():
            start = state["at"]
            depth = 1
            at = state["at"]
            while at < len(code):
                ch = code[at]
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        self.inner.append(code[start:at])
                        state["at"] = at + 1
                        return True
                elif ch in "'\"`":
                    saved = state["at"]
                    state["at"] = at
                    if not text(ch, ch == "`", False):
                        return False
                    at = state["at"] - 1
                at += 1
            return False
        at_ref = state
        while state["at"] < len(code):
            at = state["at"]
            ch = code[at]
            start = at
            if ch == "\n":
                state["at"] += 1
                state["line"] += 1
                state["line_start"] = state["at"]
            elif ch.isspace() or (ch == "\\" and code[at + 1:at + 2] == "\n"):
                state["at"] += 1
            elif code.startswith("//", at) or (at == 0 and code.startswith("#!", at)):
                end = code.find("\n", at)
                state["at"] = len(code) if end < 0 else end
            elif code.startswith("/*", at):
                end = code.find("*/", at)
                if end < 0:
                    return False
                row = code.find("\n", at)
                while row >= 0 and row < end:
                    state["line"] += 1
                    state["line_start"] = row + 1
                    row = code.find("\n", row + 1)
                state["at"] = end + 2
            elif re.match(r"[A-Za-z_$0-9]", ch):
                word = re.match(r"[\w$]+", code[at:at + 200]).group(0)
                state["at"] += len(word)
                push("name", word, start)
            elif ch in "'\"`":
                if not text(ch, ch == "`", True):
                    return False
            elif ch == "\\":
                return False
            elif ch == "/":
                last = tokens[-1] if tokens else None
                if last and last["type"] == "mark" and re.fullmatch(r"[-+]", last["value"]) and len(tokens) >= 2 and tokens[-2]["value"] == last["value"]:
                    return False
                divides = bool(last) and (last["type"] == "text" or (last["type"] == "name" and not _REGEX_BEFORE.match(last["value"])) or (re.fullmatch(r"[)\]}]", last["value"]) and not (last["value"] == ")" and state["after_head"])))
                regex = None if (divides and last["value"] != "}") else re.match(r"/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n[])+/[a-z]*", code[at:at + 2000])
                if divides and regex and re.search(r"[\"'`(]", regex.group(0)):
                    return False
                if not divides and not regex:
                    return False
                state["at"] += 1 if divides else len(regex.group(0))
                push("mark", "/" if divides else "/x/", start)
            elif ord(ch) > 0x7E and not ch.isprintable():
                return False
            else:
                if code.startswith("=>", at):
                    piece = "=>"
                elif code.startswith("...", at):
                    piece = "..."
                else:
                    match = re.match(r"(?:[=!]==?|[<>]=|\*\*|[-+*/|&?]=|\?\?|\?\.(?!\d)|&&|\|\|)", code[at:at + 3])
                    piece = match.group(0) if match else code[at]
                state["at"] += len(piece)
                if ch == "(":
                    heads.append(bool(tokens and tokens[-1]["type"] == "name" and re.fullmatch(r"(?:if|while|for|with)", tokens[-1]["value"])))
                elif ch == ")":
                    state["after_head"] = heads.pop() if heads else False
                push("mark", code[start:state["at"]], start)
        base_line = state["line"]
        for piece in self.inner:
            try:
                more = _JsTokens(piece)
            except Unread:
                return False
            tokens.append({"type": "mark", "value": ";", "line": base_line + 1, "column": 0})
            for token in more.tokens:
                shifted = dict(token)
                shifted["line"] = token["line"] + base_line + 1
                tokens.append(shifted)
            if tokens:
                base_line = tokens[-1]["line"]
        return True


class _JsScript:
    """Names, functions and values of one JavaScript script, scoped as the reference reader scopes them."""

    def __init__(self, code, file, cwd):
        self.tokens = _JsTokens(code).tokens
        self.file = file
        self.cwd = cwd
        self.partner = {}
        self._steps = 0
        self._build_partner()
        self.functions = []
        self._collect_functions()
        self.uses = {}
        self.parents = []
        self._collect_uses()
        self._known = {}
        self._cache = {}

    def _spend(self, count=1):
        self._steps += count
        if self._steps > 6_000_000:
            _fail()

    def is_(self, at, value):
        return 0 <= at < len(self.tokens) and self.tokens[at]["type"] == "mark" and self.tokens[at]["value"] == value

    def named(self, at, value=None):
        return 0 <= at < len(self.tokens) and self.tokens[at]["type"] == "name" and (value is None or self.tokens[at]["value"] == value)

    def tok(self, at):
        return self.tokens[at] if 0 <= at < len(self.tokens) else {"type": "", "value": "", "line": -1}

    def _build_partner(self):
        open_stack = []
        for at, token in enumerate(self.tokens):
            if token["type"] != "mark":
                continue
            value = token["value"]
            if value in _CLOSING:
                open_stack.append(at)
            elif value in (")", "]", "}"):
                if not open_stack:
                    _fail()
                opening = open_stack.pop()
                if _CLOSING[self.tokens[opening]["value"]] != value:
                    _fail()
                self.partner[opening] = at
                self.partner[at] = opening
        if open_stack:
            _fail()

    def pieces(self, start, end, separator=","):
        out = []
        begin = start
        at = start
        while at < end:
            self._spend()
            if self.partner.get(at, -1) > at:
                at = self.partner[at]
            elif self.is_(at, separator):
                out.append((begin, at))
                begin = at + 1
            at += 1
        if begin < end:
            out.append((begin, end))
        return out

    def _goes_on(self, at):
        return 0 <= at < len(self.tokens) and self.tokens[at]["type"] == "mark" and not re.fullmatch(r"[)\]}]|/x/", self.tokens[at]["value"])

    def end_of(self, start):
        at = start
        while at < len(self.tokens):
            self._spend()
            value = self.tokens[at]["value"] if self.tokens[at]["type"] == "mark" else ""
            if re.fullmatch(r"[;)\]}]", value) or self.is_(at, ","):
                break
            if at > start and self.tokens[at]["line"] != self.tokens[at - 1]["line"] and not self._goes_on(at - 1) and not (self._goes_on(at) and not re.fullmatch(r"[(\\[{]", self.tokens[at]["value"])):
                break
            at = (self.partner[at] if self.partner.get(at, -1) > at else at) + 1
        return at

    def _params_of(self, start, end):
        params = []
        for piece_start, piece_end in self.pieces(start, end):
            rest = self.is_(piece_start, "...") or self.is_(piece_start, "*")
            at = piece_start + 1 if rest else piece_start
            equals = self.pieces(piece_start, piece_end, "=")[0][1] if piece_end > piece_start else piece_end
            plain = self.named(at) and at + 1 == equals
            params.append({
                "name": self.tokens[at]["value"] if plain else None,
                "rest": rest,
                "whole": not self.is_(piece_start, "**"),
                "by_default": (equals + 1, piece_end) if equals < piece_end else None,
            })
        return params

    def _collect_functions(self):
        tokens = self.tokens
        for at in range(len(tokens)):
            declared = self.named(at, "function") and self.named(at + 1) and self.is_(at + 2, "(")
            assigned = at + 2 + (1 if self.named(at + 2, "async") else 0) if (self.named(at) and self.is_(at + 1, "=") and not self.is_(at - 1, ".")) else None
            if declared:
                plist = at + 2
            elif assigned is None:
                continue
            elif self.named(assigned, "function"):
                plist = assigned + (2 if self.named(assigned + 1) else 1)
            else:
                plist = assigned
            single = assigned is not None and self.named(plist) and self.is_(plist + 1, "=>")
            if not single and not self.is_(plist, "("):
                continue
            close = plist if single else self.partner.get(plist)
            if close is None:
                continue
            arrow = self.is_(close + 1, "=>")
            if not arrow and not self.is_(close + 1, "{"):
                continue
            if not arrow and not declared and not self.named(assigned, "function"):
                continue
            body_from = close + (2 if arrow else 1)
            lead = at - 2 if self.named(at - 1, "async") else at - 1
            statement = lead < 0 or bool(re.fullmatch(r"[;{})]|export|default", self.tok(lead)["value"])) or (self.tok(lead)["line"] != self.tok(at)["line"] and not self._goes_on(lead))
            self.functions.append({
                "name": tokens[at + 1]["value"] if declared else tokens[at]["value"],
                "name_at": at + 1 if declared else at,
                "params": [{"name": tokens[plist]["value"], "rest": False, "whole": True, "by_default": None}] if single else self._params_of(plist + 1, close),
                "from": body_from,
                "to": self.partner.get(body_from, -1) + 1 if self.is_(body_from, "{") else self.end_of(body_from),
                "outside": bool(declared and not statement),
            })

    def function_around(self, at):
        self._spend(len(self.functions))
        inside = [fn for fn in self.functions if fn["from"] <= at < fn["to"]]
        inside.sort(key=lambda fn: -fn["from"])
        return inside[0] if inside else None

    def _collect_uses(self):
        around = []
        for at, token in enumerate(self.tokens):
            if at in self.partner and self.partner[at] < at:
                around.pop()
            self.parents.append(around[-1] if around else -1)
            if self.partner.get(at, -1) > at:
                around.append(at)
            if token["type"] != "name" or self.is_(at - 1, ".") or self.is_(at - 1, "?."):
                continue
            self.uses.setdefault(token["value"], []).append(at)

    def enclosing(self, at):
        return self.parents[at] if 0 <= at < len(self.parents) else -1

    def _before(self, at, pattern):
        return at > 0 and self.tokens[at - 1]["type"] == "name" and bool(pattern.match(self.tokens[at - 1]["value"]))

    def _body_from(self, at):
        return (at, self.partner.get(at, -1) + 1 if self.is_(at, "{") else self.end_of(at))

    def region_of(self, at):
        if self.is_(at + 1, "=>"):
            return self._body_from(at + 2)
        place = at
        while place >= 0:
            if self._before(place, re.compile(r"^(?:const|let|var|function|class)$")):
                opening = -1 if self.named(place - 1, "var") else self.enclosing(place)
                if opening < 0:
                    return (0, len(self.tokens))
                return (opening, self._body_from(self.partner[opening] + 1)[1] if self.is_(opening, "(") else self.partner[opening] + 1)
            opening = self.enclosing(place)
            if self.is_(opening, "("):
                after = self.partner[opening] + 1
                if self.is_(after, "=>"):
                    return self._body_from(after + 1)
                return self._body_from(after) if self.is_(after, "{") and not self._before(opening, re.compile(r"^(?:if|while|for|switch|with)$")) else None
            if self.is_(opening, "{") and (self.is_(opening - 1, ")") or self.is_(opening - 1, "=>")):
                return None
            place = opening
        return None

    def _twice(self, at):
        return (self.is_(at, "+") and self.is_(at + 1, "+")) or (self.is_(at, "-") and self.is_(at + 1, "-"))

    def _changes(self, at):
        nxt = self.tok(at + 1)["value"]
        if at + 1 < len(self.tokens) and re.fullmatch(r"[-+*/|&?%^@<>]+=", nxt):
            return True
        if self.is_(at + 1, "["):
            return True
        if (self.is_(at + 1, ".") or self.is_(at + 1, "?.")) and _CHANGES.match(self.tok(at + 2)["value"]):
            return True
        if self.is_(at + 1, "=") or self._twice(at + 1) or self._twice(at - 2) or (self.is_(at - 1, "(") and self.named(at - 2, "for") and re.fullmatch(r"(?:of|in)", nxt)):
            return True
        opening = self.enclosing(at)
        while self.is_(opening, "{") or (self.is_(opening, "[") and self.tok(opening - 1)["type"] == "mark" and not re.fullmatch(r"[)\]]", self.tok(opening - 1)["value"])):
            if self.is_(self.partner.get(opening, -1) + 1, "="):
                return True
            opening = self.enclosing(opening)
        return False

    def about(self, name):
        if name not in self._known:
            places = self.uses.get(name, [])
            self._spend(len(places) * 20)
            regions = []
            for at in places:
                region = self.region_of(at)
                if region:
                    regions.append({"at": at, "from": region[0], "to": region[1]})
            self._known[name] = {"places": places, "regions": regions, "changed": [at for at in places if self._changes(at)]}
        return self._known[name]

    def binding_of(self, name, at):
        key = f"{name}:{at}"
        if key not in self._cache:
            info = self.about(name)
            self._spend(len(info["regions"]))
            inside = [r for r in info["regions"] if r["from"] <= at < r["to"]]
            start = max([-1, *[r["from"] for r in inside]])
            nearest = [r for r in inside if r["from"] == start]
            self._cache[key] = -2 if len(nearest) > 1 else (nearest[0]["at"] if nearest else -1)
        return self._cache[key]

    def owner_of(self, name, binding):
        if binding < 0:
            return None
        return next((fn for fn in self.functions if fn["name_at"] <= binding < fn["from"] and any(p["name"] == name for p in fn["params"])), None)

    def _changed_at(self, name, binding):
        key = f"{name}={binding}"
        if key not in self._cache:
            self._cache[key] = [at for at in self.about(name)["changed"] if at != binding and self.binding_of(name, at) == binding]
        return self._cache[key]

    def settled(self, name, binding):
        if binding == -2:
            return False
        key = f"{name}@{binding}"
        if key not in self._cache:
            given = binding >= 0 and not (self._before(binding, re.compile(r"^(?:let|var)$")) and not self.is_(binding + 1, "="))
            self._cache[key] = len(self._changed_at(name, binding)) + (1 if given else 0) <= 1
        return self._cache[key]

    def hands_over(self, at):
        if self.is_(at + 1, ".") or self.is_(at + 1, "?.") or self.is_(at - 1, "...") or self.is_(at - 1, "*"):
            return False
        if self.is_(at - 1, "=") or self.is_(at - 1, ":") or self.named(at - 1, "return"):
            return True
        opening = self.enclosing(at)
        if self.is_(opening, "[") or self.is_(opening, "{"):
            return self.is_(at - 1, "[") or self.is_(at - 1, "{") or self.is_(at - 1, ",")
        if not self.is_(opening, "(") or not (self.is_(at - 1, "(") or self.is_(at - 1, ",")):
            return False
        if self.tok(opening - 1)["type"] != "name" or _READS_LIST.match(self.tok(opening - 1)["value"]):
            return False
        fn = next((f for f in self.functions if f["name"] == self.tok(opening - 1)["value"]), None)
        return fn is None or any(p["name"] is not None and any(fn["from"] <= place < fn["to"] for place in self.about(p["name"])["changed"]) for p in fn["params"])

    def key_of(self, start, end, env):
        parts = []
        for at in range(start, end):
            self._spend()
            token = self.tokens[at]
            member = self.is_(at - 1, ".") or self.is_(at - 1, "?.")
            if self.is_(at, "[") or (token["type"] == "text" and UNKNOWN in token["value"]):
                return ""
            if token["type"] == "text":
                parts.append(repr(token["value"]))
            elif token["type"] == "mark":
                parts.append(token["value"])
            elif self.is_(at + 1, "(") and not _SAME_ANSWER.match(token["value"]):
                parts.append(token["value"])
            elif member:
                parts.append(token["value"])
            else:
                got = self._name_key(token["value"], at, env)
                if not got:
                    return ""
                parts.append(got)
        return " ".join(parts)

    def _name_key(self, name, at, env):
        binding = self.binding_of(name, at)
        if not self.settled(name, binding):
            return ""
        if name in env and self.owner_of(name, binding):
            return self.folder_key(env[name])
        return f"{name}@{binding}"

    def folder_key(self, value):
        if not value:
            return ""
        if "word" in value:
            word = value["word"]
            if word is None:
                return ""
            if UNKNOWN not in word:
                return word
            places = value.get("at") or []
            if len(places) == 1 and "raw" in self.tokens[places[0]]:
                raw = self.tokens[places[0]]["raw"]
                def substitute(found):
                    name = found.group(1)
                    if not re.fullmatch(r"[\w$]+", name):
                        raise Unread()
                    got = self._name_key(name, places[0], {})
                    if not got:
                        raise Unread()
                    return got
                try:
                    return re.sub(r"\$?\{([^}]*)\}", substitute, raw)
                except Unread:
                    return ""
            return word
        try:
            if "key" in value and value["key"] is not None:
                return value["key"]
            if "range" in value:
                return self.key_of(value["range"][0], value["range"][1], value["range"][2])
            return ""
        except Unread:
            return ""

    def _unknown_value(self, start, end, env=None):
        source = " ".join(self.tokens[at]["value"] for at in range(start, min(end, start + 40)))
        return {"unknown": True, "source": source, "range": (start, end, env or {})}

    def _same(self, at, words):
        return all(self.tok(at + step)["value"] == word for step, word in enumerate(words))

    def value_of(self, start, end, env, depth=0):
        if start >= end or depth > _MAX_VALUE_DEPTH:
            return self._unknown_value(start, end, env)
        if self.is_(start, "(") and self.partner.get(start) == end - 1 and len(self.pieces(start + 1, end - 1)) == 1:
            return self.value_of(start + 1, end - 1, env, depth + 1)
        at = start
        while at < end:
            if self.is_(at, "?") or self.is_(at, "||") or self.is_(at, "&&") or self.is_(at, "??"):
                return self._unknown_value(start, end, env)
            at = self.partner[at] + 1 if self.partner.get(at, -1) > at else at + 1
        sums = self.pieces(start, end, "+")
        if len(sums) > 1:
            parts = [self.value_of(s, e, env, depth + 1) for s, e in sums]
            if any("list" in part for part in parts):
                merged = []
                for part in parts:
                    if "list" in part:
                        merged.extend(part["list"])
                    else:
                        merged.append({**part, "word": None, "unknown": True, "spread": True})
                return {"list": merged}
            if any("word" in part for part in parts):
                words = []
                places = []
                for part in parts:
                    words.append(part["word"] if "word" in part else UNKNOWN)
                    places.extend(part.get("at", []))
                return {"word": "".join(words), "at": places}
            return self._unknown_value(start, end, env)
        if end == start + 1:
            first = self.tok(start)
            if first["type"] == "text":
                return {"word": first["value"], "at": [start]}
            if first["type"] != "name":
                return self._unknown_value(start, end, env)
            if first["value"] == "__dirname" and self.file:
                return _word(os.path.dirname(self.file))
            binding = self.binding_of(first["value"], start)
            changed = [start] if binding == -2 else self._changed_at(first["value"], binding)
            parameter = None if binding == -2 else self.owner_of(first["value"], binding)
            if parameter and first["value"] in env and not changed:
                return env[first["value"]]
            place = binding
            sure = binding != -2 and not changed and place >= 0 and self._before(place, re.compile(r"^(?:const|let|var)$"))
            if parameter or not sure or not self.is_(place + 1, "="):
                return self._unknown_value(start, end, env)
            home = self.function_around(place)
            read_env = env if home is not None and home is self.function_around(start) else {}
            value = self.value_of(place + 2, self.end_of(place + 2), read_env, depth + 1)
            if "list" in value and any(use != place and self.hands_over(use) and self.binding_of(first["value"], use) == binding for use in self.about(first["value"])["places"]):
                return self._unknown_value(start, end, env)
            return value
        if self.is_(start, "{") and end == start + 2:
            return {"unknown": True, "missing": True, "source": ""}
        if self.is_(start, "[") and self.partner.get(start) == end - 1 and not any(self.tok(start + 1 + step)["value"] == "for" and self.enclosing(start + 1 + step) == start for step in range(end - start - 2)):
            return {"list": self.items_of(start + 1, end - 1, env, depth)}
        if end == start + 3 and self._same(start, ["process", ".", "execPath"]):
            return _word("node")
        return self.path_of(start, end, env, depth) or self._unknown_value(start, end, env)

    def path_of(self, start, end, env, depth):
        def known(s, e):
            value = self.value_of(s, e, env, depth + 1)
            return value if "word" in value and UNKNOWN not in value["word"] else None
        def put(word, parts=()):
            places = []
            for part in parts:
                places.extend(part.get("at", []))
            return {"word": word, "at": places}
        spelled = "".join(self.tok(at)["value"] for at in range(start, end))
        if spelled == "import.meta.dirname" and self.file:
            return put(os.path.dirname(self.file))
        if re.fullmatch(r"import\.meta\.(?:url|filename)", spelled) and self.file:
            return put(self.file)
        if re.fullmatch(r"(?:(?:os\.)?homedir\(\)|process\.env\.HOME)", spelled):
            return put(str(Path.home()))
        if spelled == "process.cwd()" and self.cwd:
            return put(self.cwd)
        last = end - 1
        call_start = self.partner.get(last) if self.is_(last, ")") else start
        if call_start <= start or not self.named(call_start - 1):
            return None
        name = self.tok(call_start - 1)["value"]
        owner = "".join(self.tok(at)["value"] for at in range(start, call_start - 1))
        if not re.fullmatch(r"(?:new|(?:os\.)?path\.|fs\.)?", owner):
            return None
        args = [known(s, e) for s, e in self.pieces(call_start + 1, last)]
        if not args or any(arg is None for arg in args):
            return None
        words = [arg["word"] for arg in args]
        if name == "URL":
            return put(os.path.normpath(os.path.join(os.path.dirname(self.file), words[0])), args) if owner == "new" and len(words) > 1 and words[1] == self.file else None
        if name in ("join", "resolve"):
            if name == "join" or any(os.path.isabs(w) for w in words):
                return put(os.path.join(*words) if name == "join" else os.path.normpath(os.path.join(*words)), args)
            return put(os.path.normpath(os.path.join(self.cwd, *words)), args) if self.cwd else None
        if len(words) > 1:
            return None
        if name == "dirname":
            return put(os.path.dirname(words[0]), args)
        return args[0] if re.fullmatch(r"(?:fileURLToPath|realpathSync|String|normalize)", name) else None

    def items_of(self, start, end, env, depth=0):
        out = []
        for s, e in self.pieces(start, end):
            if not self.is_(s, "..."):
                value = self.value_of(s, e, env, depth + 1)
                if "list" in value:
                    out.append({"unknown": True, "source": ""})
                else:
                    out.append(value)
            else:
                spread = self.value_of(s + 1, e, env, depth + 1)
                if "list" in spread:
                    out.extend(spread["list"])
                else:
                    out.append({**spread, "word": None, "unknown": True, "spread": True})
        return out

    def arguments_of(self, open_at, env):
        places = self.pieces(open_at + 1, self.partner.get(open_at, open_at))
        def items():
            out = []
            for s, e in places:
                values = self.items_of(s, e, env)
                if len(values) == 1 and "list" not in values[0] and not self.is_(s, "..."):
                    out.append(self.value_of(s, e, env))
                else:
                    out.extend(values)
            return out
        return {"places": places, "items": items}

    def _callers_of(self, fn, depth):
        if depth > MAX_DEPTH:
            return None
        envs = []
        for at in self.uses.get(fn["name"], []):
            if at == fn["name_at"] or self.binding_of(fn["name"], at) != fn["name_at"]:
                continue
            if not self.is_(at + 1, "("):
                return None
            for env in self.envs_at(at, depth + 1) or [None]:
                if env is None:
                    return None
                args = self.arguments_of(at + 1, env)
                values = args["items"]()
                given = {}
                for index, param in enumerate(fn["params"]):
                    if param["name"] is None:
                        continue
                    if param.get("rest"):
                        unsure = any(v.get("spread") for v in values[:index + 1])
                        given[param["name"]] = {"list": [{"unknown": True, "spread": True}]} if unsure else {"list": values[index:]}
                    elif unsure := any(v.get("spread") for v in values[:index + 1]):
                        given[param["name"]] = _unknown(param["name"])
                    elif index < len(values):
                        given[param["name"]] = values[index]
                    elif param.get("by_default"):
                        given[param["name"]] = self.value_of(param["by_default"][0], param["by_default"][1], {}, depth + 1)
                    else:
                        given[param["name"]] = _missing()
                envs.append(given)
                if len(envs) > MAX_COMMANDS:
                    return None
        return envs

    def envs_at(self, at, depth=0):
        fn = self.function_around(at)
        if fn is None:
            return [{}]
        blind = {p["name"]: {**_unknown(p["name"]), "key": f"{p['name']}@{fn['name_at']}"} for p in fn["params"] if p["name"] is not None}
        envs = self._callers_of(fn, depth)
        return [blind] if not envs or fn.get("outside") else envs


_JS_OWN = [
    (re.compile(r"^(?:rm|rmdir|unlink)(?:Sync)?$"), "rm -rf"),
    (re.compile(r"^(?:readFile(?:Sync)?|createReadStream)$"), "cat"),
    (re.compile(r"^(?:(?:write|append)File(?:Sync)?|createWriteStream)$"), "tee"),
    (re.compile(r"^rename(?:Sync)?$"), "mv"),
    (re.compile(r"^(?:cp|copyFile)(?:Sync)?$"), "cp -r"),
]
_WRITES_JS = re.compile(r"write|append|copy|^cp|rename|^mv|move|link|dump|save|extract|unpack|createWriteStream|chmod", re.I)


def _js_commands(script, loads, secret, cwd):
    tokens = script.tokens
    starts = {}
    read = set()
    for at, token in enumerate(tokens):
        if token["type"] != "text" or not _HIDING_MODULE.search(token["value"]):
            continue
        if script.named(at - 1, "from"):
            close = at - 2
        elif script.named(at - 2, "require") and script.is_(at - 1, "(") and script.is_(at + 1, ")") and not script.is_(at + 2, ".") and script.is_(at - 3, "="):
            close = at - 4
        else:
            continue
        if not _JS_MODULE.match(token["value"]) or not script.is_(close, "}") or script.is_(script.partner.get(close, -1) - 1, ","):
            _fail()
        for s, e in script.pieces(script.partner.get(close, close) + 1, close):
            if e == s + 1:
                alias = s
            elif e == s + 3 and (script.named(s + 1, "as") or script.is_(s + 1, ":")):
                alias = s + 2
            else:
                _fail()
            if tokens[s]["value"] not in _JS_STARTS:
                _fail()
            starts[tokens[alias]["value"]] = tokens[s]["value"]
            read.add(s)
            read.add(alias)
    helpers = set()
    for at, token in enumerate(tokens):
        if token["type"] != "text" or not re.match(r"^[./]", token["value"]):
            continue
        if script.named(at - 1, "from"):
            end = at - 2
        elif script.named(at - 2, "require") and script.is_(at - 1, "(") and script.is_(at - 3, "="):
            end = at - 4
        else:
            continue
        start = script.partner.get(end, end) if script.is_(end, "}") else end
        for piece in tokens[start:end + 1]:
            if piece["type"] == "name" and piece["value"] not in ("import", "from", "as", "default", "const", "let", "var", "await", "require") and piece["value"] not in starts:
                helpers.add(piece["value"])
    calls = []
    for at, token in enumerate(tokens):
        if token["type"] != "name" or at in read:
            continue
        member = script.is_(at - 1, ".") or script.is_(at - 1, "?.")
        value = token["value"]
        if script.is_(at + 1, ":"):
            continue
        if value in ("spawn", "fork", "spawnSync", "execSync", "execFile", "execFileSync") and value not in starts:
            _fail()
        if value == "exec" and not member and script.is_(at + 1, "(") and value not in starts:
            _fail()
        if value == "require" and not member and not script.is_(at + 1, "(") and not script.is_(at + 1, ".") and not script.is_(at + 1, ":"):
            _fail()
        if not member and value in starts:
            calls.append({"at": at, "open": at + 1, "what": starts[value]})
            continue
        if not member and value == "globalThis" and script.is_(at + 1, "."):
            continue
        if not member and value in helpers and (script.is_(at + 1, "(") or (script.is_(at + 1, ".") and script.is_(at + 3, "("))):
            calls.append({"at": at, "open": at + 1 if script.is_(at + 1, "(") else at + 3, "what": "helper"})
            continue
        if _JS_HIDES.match(value):
            _fail()
        if value == "constructor" and member and (script.is_(at + 1, "(") or script.is_(at + 1, ".")) and not script.named(at + 2, "name"):
            _fail()
        if value in ("require", "import") and script.is_(at + 1, "("):
            single_text = at + 2 < len(tokens) and tokens[at + 2]["type"] == "text" and UNKNOWN not in tokens[at + 2]["value"] and script.is_(at + 3, ")")
            by_path = value == "import" and any((t["type"] == "text" and re.search(r"/|\.[cm]?js$", t["value"]) and not _HIDING_MODULE.search(t["value"]) and not re.match(r"^(?:node|data):", t["value"])) or t["value"] in ("pathToFileURL", "href") for t in tokens[at + 2:script.partner.get(at + 1, at + 1)])
            if not single_text and not by_path:
                _fail()
        if value == "process" and script.is_(at + 1, "["):
            _fail()
    if any(call["what"] != "helper" for call in calls):
        _js_refuse_loaders(script, loads)
    moved = any(t["type"] == "name" and re.fullmatch(r"f?chdir", t["value"]) for t in tokens)
    pending = []
    def handed_on(name, values):
        flat = []
        for value in values:
            flat.extend(_flatten(value))
        text = flat[0]["word"] if flat and _is_word(flat[0]) and " " in flat[0]["word"] else None
        in_name = next((part.lower() for part in re.split(r"_|(?=[A-Z])", name) if _NAMED_IN.match(part.lower())), None)
        if _HANDED_ON.match(name):
            pending.append({"list": [_word(name), *flat], "folder": None})
        elif in_name and flat and _is_word(flat[0]) and (flat[0]["word"].startswith("-") or re.fullmatch(r"[a-z][a-z-]*", flat[0]["word"])) and not _HANDED_ON.match(flat[0]["word"]):
            pending.append({"list": [_word(in_name), *flat], "folder": None})
        elif flat and _is_word(flat[0]) and _HANDED_ON.match(_base_name(flat[0]["word"].split(" ")[0])):
            pending.append({"text": text, "folder": None} if text else {"list": flat, "folder": None})
    def read_call(call, env):
        open_at = call["open"]
        if not script.is_(open_at, "("):
            _fail()
        args = script.arguments_of(open_at, env)
        places = args["places"]
        values = args["items"]()
        options = places[1:] if len(places) > 1 else []
        def has(name):
            return any(t["value"] == name for _, e in options for t in tokens[places[0][0]:e]) if False else any(tok["value"] == name for s, e in options for tok in tokens[s:e])
        folder = {"unknown": True, "source": ""} if moved else None
        if len(places) > 1:
            list_second = "list" in script.value_of(places[1][0], places[1][1], env) if len(places) > 1 else False
            if len(places) > (2 if list_second else 1):
                last_s, last_e = places[-1]
                if not script.is_(last_s, "{"):
                    folder = None if script.value_of(last_s, last_e, env).get("missing") else {"unknown": True, "source": ""}
                else:
                    for s, e in script.pieces(last_s + 1, script.partner.get(last_s, last_s)):
                        if tokens[s]["value"] == "cwd":
                            folder = script.value_of(s + 2, e, env) if script.is_(s + 1, ":") else script.value_of(s, e, env)
                        elif script.is_(s, "...") and not script.value_of(s + 1, e, env).get("missing"):
                            folder = {"unknown": True, "source": ""}
        what = call["what"]
        if re.fullmatch(r"exec(?:Sync)?", what) and has("shell"):
            _fail()
        if re.fullmatch(r"(?:exec|execSync)", what):
            parts = _flatten(values[0]) if values else []
            return {"text": " ".join(p["word"] if _is_word(p) else UNKNOWN for p in parts), "folder": folder, "at": [p.get("at", []) for p in parts]}
        first = values[0] if values else _fail()
        if what == "fork":
            rest = values[1]["list"] if len(values) > 1 and "list" in values[1] else ([{"unknown": True, "spread": True}] if len(places) > 1 else [])
            return {"list": [_word("node"), first, *rest], "folder": folder}
        second = None
        if len(places) > 1 and not script.is_(places[1][0], "{"):
            second = values[1] if len(values) > 1 else None
        items = [first]
        if second is not None and "list" in second:
            items.extend(second["list"])
        elif second is not None and not second.get("missing"):
            items.append({"unknown": True, "spread": True})
        return {"list": items, "folder": folder}
    for call in calls:
        if not script.is_(call["open"], "("):
            _fail()
        for env in script.envs_at(call["at"]):
            if call["what"] != "helper":
                pending.append(read_call(call, env))
            else:
                handed_on(tokens[call["open"] - 1]["value"], script.arguments_of(call["open"], env)["items"]())
        if len(pending) > MAX_COMMANDS * 4:
            _fail()
    pending.extend(_js_own_work(script))
    return _finish_pending(pending, script, secret, cwd)


def _finish_pending(pending, script, secret, cwd):
    roots = set()
    for item in pending:
        words = item.get("list")
        if not words or _base_name(words[0]["word"] if _is_word(words[0]) else None) != "git":
            continue
        git = _git_parts(words)
        target_item = next((w for w in reversed(git["rest"][1:]) if not (_is_word(w) and w["word"].startswith("-"))), None)
        made = target_item or git["folder"] or item.get("folder")
        made_word = made["word"] if _is_word(made) else None
        already = bool(made_word and UNKNOWN not in made_word and cwd and os.path.exists(os.path.join(made_word if os.path.isabs(made_word) else os.path.join(cwd, made_word), ".git")))
        if git["verb"] == "init" and not already:
            roots.add(script.folder_key(made) if script is not None else (made["word"] if _is_word(made) else ""))
    found = []
    runs = {}
    others = False
    for item in pending:
        words = item.get("list")
        folder = item.get("folder")
        command = item.get("text")
        if words and _base_name(words[0]["word"] if _is_word(words[0]) else None) == "git":
            git = _git_parts(words)
            if git["folder"] is not None:
                folder = git["folder"]
            key = script.folder_key(folder) if script is not None else (folder["word"] if _is_word(folder) else "")
            if git["verb"] == "init" or (git["verb"] in _OWN_REPO and key and key in roots):
                continue
            shown = [words[0], *git["rest"]] if git["folder"] is not None else words
            command = " ".join(w["word"] if _is_word(w) else UNKNOWN for w in shown)
        elif words:
            command = " ".join(w["word"] if _is_word(w) else UNKNOWN for w in words)
        if command is None:
            continue
        if "\0" in command or "\r" in command or _CODE_UNKNOWN.search(command):
            _fail()
        if words and any(w.get("spread") for w in words[:-1]):
            found.append(" ".join(w["word"] if _is_word(w) and not w.get("spread") else "" for w in words if not w.get("spread")).strip())
        line_words = words if words else [{"word": w} for w in command.split() if w]
        program = _base_name(line_words[0]["word"] if line_words and _is_word(line_words[0]) else None)
        operands = [w["word"] for w in line_words[1:] if _is_word(w) and not w["word"].startswith("-")]
        if _is_fed([w["word"] if _is_word(w) else UNKNOWN for w in line_words]):
            _fail()
        if _RUNS_ARGUMENTS.match(program) and UNKNOWN in command:
            _fail()
        if program in ("xargs", "parallel", "crontab", "at", "batch") or (program == "ssh" and len(operands) < 2):
            _fail()
        if _RUNNERS.match(program) and len(operands) == 0:
            _fail()
        if folder is not None and not _is_word(folder) and re.search(r"\brm\s(?:.*\s)?-(?:-recursive|\w*[rR])|\s-delete\b", command):
            _fail()
        if _RUNNERS.match(program) or _MANAGERS.match(program) or (line_words and _is_word(line_words[0]) and "/" in line_words[0]["word"]):
            named_operands = []
            if _RUNNERS.match(program) and operands:
                first_item = next(w for w in line_words[1:] if _is_word(w) and not w["word"].startswith("-"))
                named_operands.append((operands[0], list(first_item.get("at", []))))
            if _MANAGERS.match(program):
                named_operands.append(("Makefile" if program.endswith("make") else "package.json", list(line_words[0].get("at", [])) if line_words else []))
            if line_words and _is_word(line_words[0]) and "/" in line_words[0]["word"]:
                named_operands.append((line_words[0]["word"], list(line_words[0].get("at", []))))
            for word, places in named_operands:
                if word and UNKNOWN not in word and _base_name(word):
                    runs.setdefault(_base_name(word), []).extend(places)
        else:
            others = True
        prefix = ""
        if folder is not None and _is_word(folder):
            prefix = f"cd {_quoted(folder['word'])}\n"
        elif folder is not None and isinstance(folder, dict) and folder.get("unknown"):
            prefix = f"cd {UNKNOWN}\n"
        found.append(prefix + command)
        if len(found) > MAX_COMMANDS:
            _fail()
    tokens = script.tokens if script is not None else []
    literals = [t["value"] for t in tokens if t["type"] == "text"]
    writes = others or any(_WRITES_JS.search(t["value"]) for t in tokens if t["type"] == "name")
    if writes:
        write_places = set()
        for item in pending:
            if item.get("text", "").split()[0:1] and item["text"].split()[0] in ("tee", "cp", "mv"):
                write_places.update(item.get("places", []))
        for name, places in runs.items():
            for at, token in enumerate(tokens):
                if token["type"] != "text":
                    continue
                pieces = re.split(r"[\s/'\"=<>;&|()]+", token["value"])
                if name in pieces and (at not in places or at in write_places):
                    _fail()
    secrets = []
    for literal in literals:
        if len(literal) < 200 and secret(literal) and literal not in secrets:
            secrets.append(literal)
    extra = []
    for command in found:
        if _PRINTS.search(command) and UNKNOWN in command:
            for name in secrets[:4]:
                extra.append(re.sub(r"\"\$UNKNOWN\"|\$UNKNOWN(?!\w)", _quoted(name), command))
    found.extend(extra)
    return found


def _js_own_work(script):
    out = []
    tokens = script.tokens
    for at, token in enumerate(tokens):
        if token["type"] != "name" or not script.is_(at + 1, "("):
            continue
        name = token["value"]
        matched = next((cmd for pattern, cmd in _JS_OWN if pattern.match(name)), None)
        if matched is None:
            continue
        places = script.pieces(at + 2, script.partner.get(at + 1, at + 1))
        places = [(s, e) for s, e in places if not (s < e and script.is_(s + 1, "="))]
        files = places[:2] if matched in ("mv", "cp -r") else places[:1]
        for env in script.envs_at(at):
            values = [script.value_of(s, e, env) for s, e in files]
            words = [v.get("word") for v in values]
            if not words or any(w is None or UNKNOWN in w for w in words):
                continue
            places = []
            for v in values:
                places.extend(v.get("at", []))
            out.append({"text": f"{matched} " + " ".join(_quoted(w) for w in words), "folder": None, "places": places})
    return out


def _js_refuse_loaders(script, loads):
    tokens = script.tokens
    for at, token in enumerate(tokens):
        name = token["value"]
        if token["type"] == "mark":
            continue
        if re.fullmatch(r"env|environ", name or "", re.I):
            opening = at + 2 if (script.is_(at + 1, ":") or script.is_(at + 1, "=")) else None
            if script.is_(at + 1, "[") and script.is_(script.partner.get(at + 1, -1) + 1, "=") and tokens[at + 2]["type"] != "text":
                word = script.value_of(at + 2, script.partner.get(at + 1, at + 1), {}).get("word")
                if word is None or UNKNOWN in word or loads(word, UNKNOWN):
                    _fail()
            if opening is not None and script.is_(opening, "{"):
                for s, e in script.pieces(opening + 1, script.partner.get(opening, opening)):
                    if script.is_(s, "[") and script.is_(script.partner.get(s, -1) + 1, ":"):
                        word = script.value_of(s + 1, script.partner.get(s, s), {}).get("word")
                        if word is None or UNKNOWN in word or loads(word, UNKNOWN):
                            _fail()
        if not re.fullmatch(r"\w+", name or "") or not loads(name, UNKNOWN):
            continue
        quoted = token["type"] == "text"
        start = None
        if script.is_(at + 1, ":") or (script.is_(at + 1, "=") and (script.is_(at - 1, "."))):
            start = at + 2
        elif quoted and script.is_(at + 1, "]") and script.is_(at + 2, "="):
            start = at + 3
        elif quoted and (script.is_(at - 1, "(") or script.is_(at - 1, ",")) and script.is_(at + 1, ",") and not re.fullmatch(r"(?:get|getenv|pop|has)", script.tok(at - 2)["value"]):
            start = at + 2
        if start is None:
            continue
        row = start + 1
        while row < len(tokens) and tokens[row]["line"] == script.tok(start)["line"]:
            row += 1
        pieces = script.pieces(start, row)
        if not pieces:
            continue
        s, e = pieces[0]
        depth = 0
        end = s
        while end < e:
            if script.is_(end, "(") or script.is_(end, "[") or script.is_(end, "{"):
                depth += 1
            elif script.is_(end, ")") or script.is_(end, "]") or script.is_(end, "}"):
                if depth == 0:
                    break
                depth -= 1
            end += 1
        spelled = "".join(tokens[i]["value"] for i in range(s, end))
        kept = bool(re.match(r"(?:process\.env\.|os\.environ\[|os\.environ\.get\()(\w+)[\])]?", spelled)) and re.match(r"(?:process\.env\.|os\.environ\[|os\.environ\.get\()(\w+)[\])]?", spelled).group(1) == name or spelled in ("undefined", "None")
        value = script.value_of(s, end, {})
        word = value.get("word")
        if not kept and word not in ("", "/dev/null") and loads(name, word if word is not None else UNKNOWN):
            _fail()


def _py_commands(code, file, cwd, loads, secret):
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    try:
        reader = _PyReader(tree, file, cwd)
        return reader.commands(loads, secret)
    except Exception:
        return None


def _js_commands_top(code, file, cwd, loads, secret):
    try:
        script = _JsScript(code, file, cwd)
        return _js_commands(script, loads, secret, cwd)
    except Exception:
        return None


def started_commands(code, runner, file=None, cwd=None, loads=None, secret=None):
    """The shell commands `code` (run by `runner`) starts, or None when one cannot be read.

    `loads(name, value)` says whether an environment variable makes a program load something else;
    `secret(path)` whether a path names a secret file. Both default to refusing nothing extra."""
    loads = loads or (lambda name, value: False)
    secret = secret or (lambda path: False)
    if code is None or len(code) > MAX_CODE:
        return None
    runner = str(runner or "")
    if re.fullmatch(r"python[\d.]*", runner):
        return _py_commands(code, file, cwd, loads, secret)
    if re.fullmatch(r"(?:node|nodejs|bun|tsx|ts-node|deno)", runner):
        return _js_commands_top(code, file, cwd, loads, secret)
    return None
