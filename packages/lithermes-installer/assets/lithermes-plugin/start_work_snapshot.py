"""The zero-touch start-work snapshot.

At run start the project's files are recorded in a private bare git store, ``.hermes/lithermes/snapshots.git``, as
the commit ``refs/runs/<run id>``, through a private index, so the project's own git (index, refs, hooks) is never
touched. ``add -A --force`` takes ignored files too (plans, handoffs, evidence). Left out: ``.git``, the state
folder, ``node_modules``, ``.env*``, ``*.pem``, ``*.key``, ``id_*`` and any file over 5 MB. In a project over
500 MB or 50,000 files the largest folders are left out until the rest fits; their names go into the commit
message and the run record, and the ref is ``refs/partial/<run id>``, so a LitHermes that does not know
left-out folders finds no snapshot instead of removing them. The newest five run refs (either kind) are kept.
A folder holding its own ``.git`` is not saved, not counted and never touched by a restore.

A restore deletes nothing: what it writes over, and with ``--exact`` what it takes away, is first moved to
``.hermes/lithermes/restored-over/<run id>-<time>/``, under the same names. ``hermes lithermes restore
<run id> [--exact]`` writes the files back where they differ; ``--exact`` also removes files made since.
"""

from __future__ import annotations

import ctypes
import json
import os
import re
import stat
import subprocess
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any

try:
    from .child_env import scrubbed_env
except (ImportError, ModuleNotFoundError):
    from child_env import scrubbed_env  # type: ignore

SNAPSHOT_STORE = Path(".hermes") / "lithermes" / "snapshots.git"
STATE_DIR = Path(".hermes") / "lithermes"
LIMITS: dict[str, Any] = {"file_bytes": 5 * 1024 * 1024, "total_bytes": 500 * 1024 * 1024, "files": 50_000, "keep": 5, "timeout": 20}
RESTORE_SECONDS = 10 * LIMITS["timeout"]
_SKIPPED_DIRS = frozenset({".git", "node_modules"})
_SECRET_NAME = re.compile(r"^\.env|\.pem$|\.key$|^id_")
_WORK_ID = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
_EXCLUDES = [
    ":(exclude,glob).hermes/lithermes/**", ":(exclude,glob)**/node_modules/**", ":(exclude,glob)**/.env*",
    ":(exclude,glob)**/*.pem", ":(exclude,glob)**/*.key", ":(exclude,glob)**/id_*",
]
_IDENTITY = ("-c", "user.name=LitHermes", "-c", "user.email=snapshot@lithermes.invalid")
MAX_LEFT_OUT = 1000
RAW_BYTES = "* -text -filter -ident -working-tree-encoding\n"


class SnapshotError(Exception):
    """A snapshot could not be taken or restored; the message is the reason."""


def _is_repository(path: Path) -> bool:
    """Whether git itself takes ``path`` for a repository; a ``.git`` that leads nowhere is an ordinary folder."""
    dot = path / ".git"
    try:
        mode = os.lstat(dot).st_mode
    except OSError:
        return False
    store = dot
    if stat.S_ISREG(mode):
        try:
            text = dot.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return False
        found = re.search(r"^gitdir:\s*(.+?)\s*$", text, re.MULTILINE)
        if not found:
            return False
        store = Path(found.group(1))
        if not store.is_absolute():
            store = path / store
    return (store / "HEAD").exists() and ((store / "objects").exists() or (store / "commondir").exists())


def _read_tree(root: Path, folder: Path, *, file_bytes: int, deadline: float = float("inf"),
               timeout: int = 60, skip: frozenset = frozenset(), repos: list | None = None) -> dict[str, Any]:
    """One folder: its own files, the large ones apart (never saved, not counted), its subfolders, count and bytes."""
    if time.monotonic() > deadline:
        raise SnapshotError(f"the snapshot took longer than {timeout} s")
    if repos is None:
        repos = []
    node: dict[str, Any] = {"rel": folder.relative_to(root).as_posix() if folder != root else "", "files": [], "large": [], "dirs": [], "count": 0, "bytes": 0}

    def rel_of(path: Path) -> str:
        return path.relative_to(root).as_posix()

    with os.scandir(folder) as entries:
        for entry in sorted(entries, key=lambda item: item.name):
            path = Path(entry.path)
            if entry.is_dir(follow_symlinks=False):
                state_folder = entry.name == "lithermes" and rel_of(folder) == ".hermes"
                if entry.name in _SKIPPED_DIRS or state_folder or rel_of(path) in skip:
                    continue
                if _is_repository(path):
                    repos.append(rel_of(path))
                else:
                    node["dirs"].append(_read_tree(root, path, file_bytes=file_bytes, deadline=deadline, timeout=timeout, skip=skip, repos=repos))
                continue
            if entry.name == ".git" or _SECRET_NAME.search(entry.name):
                continue
            size = entry.stat(follow_symlinks=False).st_size if entry.is_file(follow_symlinks=False) else 0
            (node["large"] if size > file_bytes else node["files"]).append({"rel": rel_of(path), "size": size})
    saved = list(node["files"]) + [{"count": d["count"], "size": d["bytes"]} for d in node["dirs"]]
    node["count"] = sum(item.get("count", 1) for item in saved)
    node["bytes"] = sum(item["size"] for item in saved)
    return node


def _is_under(rel: str, dirs: set) -> bool:
    at = rel.rfind("/")
    while at > 0:
        if rel[:at] in dirs:
            return True
        at = rel.rfind("/", 0, at)
    return False


def _gathered(dirs: list) -> list:
    """More left-out folders than git can take as arguments are named by the folders that hold them."""
    listing = list(dirs)
    while len(listing) > MAX_LEFT_OUT:
        up = sorted({(d.rsplit("/", 1)[0] if "/" in d else d) for d in listing})
        if len(up) == len(listing) and all("/" not in d for d in up):
            raise SnapshotError(f"more than {MAX_LEFT_OUT} folders would have to be left out")
        named = set(up)
        listing = [d for d in up if not _is_under(d, named)]
    return sorted(listing)


def _files_in(node: dict[str, Any], kind: str = "files") -> list:
    return [*node[kind], *[item for d in node["dirs"] for item in _files_in(d, kind)]]


def _folders_left_out(node: dict[str, Any], left: dict[str, int], limits: dict[str, Any]) -> list:
    """The folders to leave out so the rest fits: a folder's own files first, then subfolders from the smallest up."""
    def fits(item) -> bool:
        return item["count"] <= left["files"] and item["bytes"] <= left["bytes"]

    def take(item) -> None:
        left["files"] -= item["count"]
        left["bytes"] -= item["bytes"]

    if fits(node):
        take(node)
        return []
    own = {"count": len(node["files"]), "bytes": sum(f["size"] for f in node["files"])}
    if not fits(own):
        return [node["rel"]]
    take(own)

    def weight(item) -> float:
        return max(item["count"] / limits["files"], item["bytes"] / limits["total_bytes"])

    opened = False
    out: list = []
    for sub in sorted(node["dirs"], key=weight):
        if opened and not fits(sub):
            out.append(sub["rel"])
            continue
        opened = opened or not fits(sub)
        out += _folders_left_out(sub, left, limits)
    return out


def _runner(root: Path, store: Path, index: Path, deadline: float, timeout: int = 60):
    env = scrubbed_env({"GIT_INDEX_FILE": str(index)})

    def run(*args: str, init: bool = False, input: str | None = None) -> str:
        left = deadline - time.monotonic()
        if left <= 0:
            raise SnapshotError(f"the snapshot took longer than {timeout} s")
        scope = [] if init else ["--git-dir", str(store), "--work-tree", str(root)]
        try:
            done = subprocess.run(
                ["git", *scope, "-c", "core.autocrlf=false", "-c", "core.fsmonitor=false",
                 "-c", f"core.hooksPath={os.devnull}", *_IDENTITY, *args],
                cwd=root, env=env, input=input, capture_output=True, text=True, timeout=left, check=True, errors="replace",
            )
        except subprocess.TimeoutExpired:
            raise SnapshotError(f"the snapshot took longer than {timeout} s") from None
        except FileNotFoundError:
            raise SnapshotError("git is not installed") from None
        except subprocess.CalledProcessError as exc:
            first = (exc.stderr or str(exc)).strip().splitlines()[:1]
            err = SnapshotError(f"git failed: {(first[0] if first else 'no output')[:160]}")
            err.returncode = exc.returncode  # type: ignore[attr-defined]
            raise err from None
        return done.stdout.rstrip("\n")

    return run


def _stores_raw_bytes(store: Path, raw: bool = True) -> None:
    """Files are saved and written back byte for byte: this file wins over the project's own ``.gitattributes``."""
    info = store / "info"
    target = info / "attributes"
    if not raw:
        try:
            target.unlink()
        except OSError:
            pass
        return
    info.mkdir(parents=True, exist_ok=True)
    target.write_text(RAW_BYTES, encoding="utf-8")


def _drop_stale_lock(index: Path) -> None:
    """A git stopped mid-call leaves its lock; past the restore's time limit nobody holds it."""
    lock = Path(f"{index}.lock")
    try:
        age = time.time() - lock.stat().st_mtime
    except OSError:
        return
    if age > RESTORE_SECONDS:
        try:
            lock.unlink()
        except OSError:
            pass


def _check_state_folder(root: Path) -> None:
    for rel in (STATE_DIR, STATE_DIR / "restored-over"):
        here = root / rel
        if here.is_symlink():
            raise SnapshotError("the state folder is a symlink or not a folder")


def _prune(git, keep: int, taken: int) -> None:
    """Drops all but the newest ``keep``. Those dated after ``taken``, the snapshot just made, are from a clock that ran
    ahead: they are counted on their own, or the new snapshot would be dropped at once."""
    runs = []
    listing = git("for-each-ref", "--format=%(refname) %(contents:subject)", "refs/runs/", "refs/partial/")
    for line in listing.splitlines():
        if not line:
            continue
        ref, _, subject = line.partition(" ")
        found = re.search(r"at (\d+)", subject)
        runs.append((int(found.group(1)) if found else 0, ref))
    runs.sort(reverse=True)
    ahead = [run for run in runs if run[0] > taken]
    for _, ref in ahead[keep:] + runs[len(ahead) + keep:]:
        git("update-ref", "-d", ref)


def _ascii_json(value: Any) -> str:
    """ASCII only: git gives a message back in another Unicode form than the names on disk."""
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"))


def _recorded(git, ref: str) -> dict[str, Any]:
    body = git("show", "-s", "--format=%b", ref)
    parsed = json.loads(body) if body else {}
    if not isinstance(parsed, dict):
        parsed = {}
    return {"left_out": [], "large": [], "raw": False, **parsed}


def take_snapshot(root: Path | str, work_id: str, limits: dict[str, Any] | None = None) -> dict[str, Any]:
    """Records ``root`` as ``refs/runs/<work_id>`` (or ``refs/partial/`` when folders were left out).
    Returns ``{ok, ref, commit, files, bytes, left_out, large_in, taken_at}`` or ``{ok: False, reason}``; never raises."""
    limits = {**LIMITS, **(limits or {})}
    timeout = int(limits["timeout"])
    if not _WORK_ID.match(str(work_id)):
        return {"ok": False, "reason": "invalid run id"}
    root = Path(root)
    store = root / SNAPSHOT_STORE
    index = store / f"index-{work_id}"
    deadline = time.monotonic() + timeout
    try:
        repos: list = []
        project = _read_tree(root, root, file_bytes=limits["file_bytes"], deadline=deadline, timeout=timeout, repos=repos)
        left_out = _gathered(_folders_left_out(project, {"files": limits["files"], "bytes": limits["total_bytes"]}, limits))
        if "" in left_out:
            return {"ok": False, "reason": f"the files directly in the project folder are over {limits['total_bytes'] // 1024 // 1024} MB or {limits['files']} files"}
        left_set = set(left_out)

        def outside(rel: str) -> bool:
            return not _is_under(rel, left_set)

        parent = store.parent
        parent.mkdir(parents=True, exist_ok=True)
        if parent.is_symlink() or store.is_symlink() or (store.exists() and not store.is_dir()):
            return {"ok": False, "reason": "the state folder is a symlink or not a folder"}
        _check_state_folder(root)
        git = _runner(root, store, index, deadline, timeout)
        if not (store / "HEAD").exists():
            git("init", "--bare", "-q", str(store), init=True)
        _stores_raw_bytes(store)
        _drop_stale_lock(index)
        large = [item for item in _files_in(project, "large") if outside(item["rel"])]
        excluded = [f":(exclude,literal){rel}" for rel in [*left_out, *repos, *[item["rel"] for item in large]]]
        git("add", "-A", "--force", "--pathspec-from-file=-", "--pathspec-file-nul",
            input="\0".join([".", *_EXCLUDES, *excluded]))
        tree = git("write-tree")
        taken = int(time.time() * 1000)
        about = _ascii_json({"left_out": left_out, "large": [item["rel"] for item in large], "raw": True})
        commit = git("commit-tree", tree, "-F", "-", input=f"lithermes snapshot {work_id} at {taken}\n\n{about}\n")
        kind, other = ("partial", "runs") if left_out else ("runs", "partial")
        ref = f"refs/{kind}/{work_id}"
        git("update-ref", ref, commit)
        git("update-ref", "-d", f"refs/{other}/{work_id}")
        _prune(git, limits["keep"], taken)
        kept = [item for item in _files_in(project) if outside(item["rel"])]
        nbytes = sum(item["size"] for item in kept)
        large_in: list = []
        if nbytes + sum(item["size"] for item in large) > limits["total_bytes"]:
            large_in = sorted({(item["rel"].rsplit("/", 1)[0] if "/" in item["rel"] else "") for item in large})[:MAX_LEFT_OUT]
        return {
            "ok": True, "ref": ref, "commit": commit, "files": len(kept), "bytes": nbytes,
            "left_out": left_out, "large_in": large_in,
            "taken_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(taken / 1000)),
        }
    except SnapshotError as exc:
        return {"ok": False, "reason": str(exc)}
    except OSError as exc:
        return {"ok": False, "reason": f"{exc.__class__.__name__}: {str(exc)[:160]}"}
    finally:
        try:
            index.unlink()
        except OSError:
            pass


def _statx_birth_ms(path: Path | str) -> float | None:
    """Linux keeps the time a file was made, but ``os.stat`` does not give it: this asks ``statx`` in the C library."""
    try:
        statx = ctypes.CDLL(None, use_errno=True).statx
        found = ctypes.create_string_buffer(256)
        at_fdcwd, no_follow, want_birth = -100, 0x100, 0x800
        if statx(at_fdcwd, os.fsencode(path), no_follow, want_birth, found) != 0:
            return None
    except (AttributeError, OSError, TypeError, ValueError):
        return None
    if not int.from_bytes(found.raw[0:4], sys.byteorder) & want_birth:
        return None
    seconds = int.from_bytes(found.raw[80:88], sys.byteorder, signed=True)
    nanos = int.from_bytes(found.raw[88:92], sys.byteorder)
    return seconds * 1000 + nanos / 1e6


def birth_ms(path: Path | str) -> float | None:
    """When the file or folder at ``path`` was made, in ms; None when this system does not say."""
    st = os.lstat(path)
    born = getattr(st, "st_birthtime", None)
    if born is not None:
        return born * 1000
    if os.name == "nt":
        return st.st_ctime * 1000  # on Windows, before Python 3.12, this is the time it was made
    return _statx_birth_ms(path) if sys.platform.startswith("linux") else None


def restore_snapshot(root: Path | str, work_id: str, exact: bool = False) -> dict[str, Any]:
    """Writes the files of ``refs/runs/<work_id>`` (or ``refs/partial/``) back into ``root`` where they differ.
    Deletes nothing: what is written over, and with ``exact`` what is taken away, is first moved to
    ``saved_in``. Returns ``{ok, work_id, restored, removed, overwritten?, saved_in?, kept_older?, left_out?}``."""
    if not _WORK_ID.match(str(work_id)):
        raise SnapshotError("invalid run id")
    root = Path(root)
    store = root / SNAPSHOT_STORE
    if not (store / "HEAD").exists():
        raise SnapshotError(f"no snapshot store in {root}")
    index = store / f"index-restore-{work_id}"
    timeout = int(LIMITS["timeout"])
    git = _runner(root, store, index, time.monotonic() + RESTORE_SECONDS, timeout)
    saved_rel = (STATE_DIR / "restored-over" / f"{work_id}-{int(time.time() * 1000)}").as_posix()
    moved = 0

    def holds(name: str) -> bool:
        try:
            return bool(git("rev-parse", "--verify", "-q", f"{name}^{{commit}}"))
        except SnapshotError:
            return False

    def at(rel: str) -> Path:
        return root.joinpath(*rel.split("/"))

    def set_aside(rel: str) -> None:
        nonlocal moved
        _check_state_folder(root)
        target = at(saved_rel).joinpath(*rel.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        os.rename(at(rel), target)
        moved += 1

    def in_the_way(rel: str) -> str | None:
        parts = rel.split("/")
        for depth in range(1, len(parts) + 1):
            here = "/".join(parts[:depth])
            try:
                mode = os.lstat(at(here)).st_mode
            except OSError:
                return None
            if depth == len(parts) or not stat.S_ISDIR(mode):
                return here
        return None

    def stat_of(rel: str) -> os.stat_result | None:
        try:
            return os.lstat(at(rel))
        except OSError:
            return None

    try:
        ref = next((name for name in (f"refs/runs/{work_id}", f"refs/partial/{work_id}") if holds(name)), None)
        if not ref:
            raise SnapshotError(f"no snapshot for {work_id}; the last {LIMITS['keep']} runs are kept")
        about = _recorded(git, ref)
        _stores_raw_bytes(store, bool(about.get("raw")))
        _drop_stale_lock(index)
        git("read-tree", ref)
        entries = []
        for line in git("ls-files", "-s", "-z").split("\0"):
            if not line:
                continue
            entries.append({"nested": line.startswith("160000 "), "name": line[line.index("\t") + 1:]})
        nested = [e for e in entries if e["nested"]]
        if nested:
            git("update-index", "-z", "--index-info",
                input="".join(f"0 {'0' * 40}\t{e['name']}\0" for e in nested))
        try:
            git("update-index", "-q", "--refresh")
        except SnapshotError as exc:
            if getattr(exc, "returncode", None) != 1:
                raise
        names = [e["name"] for e in entries if not e["nested"]]
        saved = set(names)
        overwritten: list = []
        for rel in git("diff-files", "--name-only", "-z").split("\0"):
            if not rel:
                continue
            there = in_the_way(rel) if rel in saved else None
            if not there:
                continue
            set_aside(there)
            overwritten.append(there)
        git("checkout-index", "-a")
        removed: list = []
        older: list = []
        if exact:
            kept = {unicodedata.normalize("NFC", name) for name in names}

            def id_of(rel: str) -> str | None:
                st = stat_of(rel)
                return f"{st.st_dev}:{st.st_ino}" if st else None

            kept_ids = {value for value in (id_of(name) for name in names) if value}
            large = set(about.get("large") or [])
            subject = git("show", "-s", "--format=%s", ref)
            found = re.search(r" at (\d+)$", subject)
            taken_at = int(found.group(1)) if found else 0
            tree = _read_tree(root, root, file_bytes=LIMITS["file_bytes"], skip=frozenset(about.get("left_out") or []))
            for item in _files_in(tree):
                rel = item["rel"]
                if unicodedata.normalize("NFC", rel) in kept or id_of(rel) in kept_ids:
                    continue
                born = birth_ms(at(rel)) if stat_of(rel) else taken_at
                if rel in large or born is None or born < taken_at:  # not known when: it stays
                    older.append(rel)
                    continue
                set_aside(rel)
                removed.append(rel)
            for rel in removed:
                parts = rel.split("/")
                for depth in range(len(parts) - 1, 0, -1):
                    try:
                        at("/".join(parts[:depth])).rmdir()
                    except OSError:
                        break
        result: dict[str, Any] = {"ok": True, "work_id": work_id, "restored": len(names), "removed": removed}
        if overwritten:
            result["overwritten"] = overwritten
        if moved:
            result["saved_in"] = saved_rel
        if older:
            result["kept_older"] = older
        if about.get("left_out"):
            result["left_out"] = about["left_out"]
        return result
    except SnapshotError as exc:
        raise SnapshotError(f"{exc}; the files moved so far are in {saved_rel}" if moved else str(exc)) from None
    except OSError as exc:
        reason = f"{exc.__class__.__name__}: {str(exc)[:160]}"
        raise SnapshotError(f"{reason}; the files moved so far are in {saved_rel}" if moved else reason) from None
    finally:
        try:
            index.unlink()
        except OSError:
            pass


def setup_cli(parser: Any) -> None:
    parser.add_argument("run_id", nargs="?", default="", help="the start-work run id (printed in the end report)")
    parser.add_argument("--exact", action="store_true", help="also remove files made since the snapshot (moved aside first)")
    parser.add_argument("--worktree", default=".", help="the project folder (default: here)")


def handle_cli(args: Any) -> int:
    if not getattr(args, "run_id", ""):
        print("usage: hermes lithermes restore <run-id> [--exact] [--worktree <folder>]")
        return 2
    try:
        done = restore_snapshot(Path(args.worktree).resolve(), args.run_id, exact=bool(getattr(args, "exact", False)))
    except SnapshotError as exc:
        print(f"restore failed: {exc}")
        return 1
    parts = [f"restored {done['restored']} file(s) from the snapshot of {args.run_id}"]
    if getattr(args, "exact", False):
        parts.append(f"removed {len(done['removed'])} file(s) made since")
    if done.get("overwritten"):
        parts.append(f"kept {len(done['overwritten'])} overwritten file(s)")
    if done.get("kept_older"):
        parts.append(f"left {len(done['kept_older'])} older or large file(s) alone")
    if done.get("left_out"):
        parts.append("left out: " + ", ".join(done["left_out"]))
    print("; ".join(parts))
    if done.get("saved_in"):
        print(f"whatever was written over or removed is in {done['saved_in']}")
    return 0
