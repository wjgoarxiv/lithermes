"""The zero-touch start-work snapshot.

At run start the project's files are recorded in a private bare git store, ``.hermes/lithermes/snapshots.git``, as
the commit ``refs/runs/<run id>``, through a private index, so the project's own git (index, refs, hooks) is never
touched. ``add -A --force`` takes ignored files too (plans, handoffs, evidence). Left out: ``.git``, the state
folder, ``node_modules``, ``.env*``, ``*.pem``, ``*.key``, ``id_*`` and any file over 5 MB. A project over 500 MB
or 50,000 files gets no snapshot. The newest five run refs are kept. A folder holding its own ``.git`` is recorded
by git as a link, not its files, so ``--exact`` never removes anything inside it.

``hermes lithermes restore <run id> [--exact]`` writes the files back, leaving newer files alone; ``--exact`` also
removes files the snapshot did not have.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

try:
    from .child_env import scrubbed_env
except (ImportError, ModuleNotFoundError):
    from child_env import scrubbed_env  # type: ignore

SNAPSHOT_STORE = Path(".hermes") / "lithermes" / "snapshots.git"
LIMITS: dict[str, Any] = {"file_bytes": 5 * 1024 * 1024, "total_bytes": 500 * 1024 * 1024, "files": 50_000, "keep": 5, "timeout": 20}
_SKIPPED_DIRS = frozenset({".git", "node_modules"})
_SECRET_NAME = re.compile(r"^\.env|\.pem$|\.key$|^id_")
_WORK_ID = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
_EXCLUDES = [
    ":(exclude,glob).hermes/lithermes/**", ":(exclude,glob)**/node_modules/**", ":(exclude,glob)**/.env*",
    ":(exclude,glob)**/*.pem", ":(exclude,glob)**/*.key", ":(exclude,glob)**/id_*",
]
_IDENTITY = ("-c", "user.name=LitHermes", "-c", "user.email=snapshot@lithermes.invalid")


class SnapshotError(Exception):
    """A snapshot could not be taken or restored; the message is the reason."""


def _project_files(root: Path, limits: dict[str, Any]) -> dict[str, Any] | None:
    """The files the snapshot policy covers, with sizes; None once a limit is passed. Links are not followed."""
    files: list[tuple[str, int]] = []
    total = 0

    def walk(folder: Path) -> bool:
        nonlocal total
        with os.scandir(folder) as entries:
            for entry in sorted(entries, key=lambda item: item.name):
                path = Path(entry.path)
                if entry.is_dir(follow_symlinks=False):
                    state_folder = entry.name == "lithermes" and folder.name == ".hermes"
                    if entry.name in _SKIPPED_DIRS or state_folder or (path / ".git").exists():
                        continue
                    if not walk(path):
                        return False
                    continue
                if _SECRET_NAME.search(entry.name):
                    continue
                size = entry.stat(follow_symlinks=False).st_size if entry.is_file(follow_symlinks=False) else 0
                files.append((path.relative_to(root).as_posix(), size))
                total += size
                if len(files) > limits["files"] or total > limits["total_bytes"]:
                    return False
        return True

    return {"files": files, "bytes": total} if walk(root) else None


def _runner(root: Path, store: Path, index: Path, deadline: float):
    env = scrubbed_env({"GIT_INDEX_FILE": str(index)})

    def run(*args: str, init: bool = False) -> str:
        left = deadline - time.monotonic()
        if left <= 0:
            raise SnapshotError("the snapshot took longer than 20 s")
        scope = [] if init else ["--git-dir", str(store), "--work-tree", str(root)]
        try:
            done = subprocess.run(
                ["git", *scope, "-c", "core.autocrlf=false", "-c", "core.fsmonitor=false", *_IDENTITY, *args],
                cwd=root, env=env, capture_output=True, text=True, timeout=left, check=True, errors="replace",
            )
        except subprocess.TimeoutExpired:
            raise SnapshotError("the snapshot took longer than 20 s") from None
        except FileNotFoundError:
            raise SnapshotError("git is not installed") from None
        except subprocess.CalledProcessError as exc:
            first = (exc.stderr or str(exc)).strip().splitlines()[:1]
            raise SnapshotError(f"git failed: {(first[0] if first else 'no output')[:160]}") from None
        return done.stdout.strip()

    return run


def _prune(git, keep: int) -> None:
    runs = []
    for line in git("for-each-ref", "--format=%(refname) %(contents:subject)", "refs/runs/").splitlines():
        ref, _, subject = line.partition(" ")
        found = re.search(r"at (\d+)", subject)
        runs.append((int(found.group(1)) if found else 0, ref))
    for _, ref in sorted(runs, reverse=True)[keep:]:
        git("update-ref", "-d", ref)


def take_snapshot(root: Path | str, work_id: str, limits: dict[str, Any] | None = None) -> dict[str, Any]:
    """Records ``root`` as ``refs/runs/<work_id>``. Returns ``{ok, ref, commit, files, bytes, taken_at}`` or ``{ok: False, reason}``; never raises."""
    limits = {**LIMITS, **(limits or {})}
    if not _WORK_ID.match(str(work_id)):
        return {"ok": False, "reason": "invalid run id"}
    root = Path(root)
    store = root / SNAPSHOT_STORE
    index = store / f"index-{work_id}"
    deadline = time.monotonic() + limits["timeout"]
    try:
        listed = _project_files(root, limits)
        if listed is None:
            return {"ok": False, "reason": f"the project is over {limits['total_bytes'] // 1024 // 1024} MB or {limits['files']} files"}
        parent = store.parent
        parent.mkdir(parents=True, exist_ok=True)
        if parent.is_symlink() or store.is_symlink() or (store.exists() and not store.is_dir()):
            return {"ok": False, "reason": "the state folder is a symlink or not a folder"}
        git = _runner(root, store, index, deadline)
        if not (store / "HEAD").exists():
            git("init", "--bare", "-q", str(store), init=True)
        large = [f":(exclude,literal){rel}" for rel, size in listed["files"] if size > limits["file_bytes"]]
        git("add", "-A", "--force", "--", ".", *_EXCLUDES, *large)
        tree = git("write-tree")
        taken = int(time.time() * 1000)
        commit = git("commit-tree", tree, "-m", f"lithermes snapshot {work_id} at {taken}")
        ref = f"refs/runs/{work_id}"
        git("update-ref", ref, commit)
        _prune(git, limits["keep"])
        kept = [size for _, size in listed["files"] if size <= limits["file_bytes"]]
        return {
            "ok": True, "ref": ref, "commit": commit, "files": len(kept), "bytes": sum(kept),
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


def restore_snapshot(root: Path | str, work_id: str, exact: bool = False) -> dict[str, Any]:
    """Writes the files of ``refs/runs/<work_id>`` back into ``root``; ``exact`` also removes files the snapshot did not have."""
    if not _WORK_ID.match(str(work_id)):
        raise SnapshotError("invalid run id")
    root = Path(root)
    store = root / SNAPSHOT_STORE
    if not (store / "HEAD").exists():
        raise SnapshotError(f"no snapshot store in {root}")
    index = store / f"index-restore-{work_id}"
    git = _runner(root, store, index, time.monotonic() + 10 * LIMITS["timeout"])
    ref = f"refs/runs/{work_id}"
    try:
        try:
            git("rev-parse", "--verify", "-q", f"{ref}^{{commit}}")
        except SnapshotError:
            raise SnapshotError(f"no snapshot for {work_id}; the last {LIMITS['keep']} runs are kept") from None
        git("read-tree", ref)
        git("checkout-index", "-a", "-f")
        kept = {name for name in git("ls-files", "-z").split("\0") if name}
        removed: list[str] = []
        if exact:
            unlimited = {**LIMITS, "files": float("inf"), "total_bytes": float("inf")}
            for rel, size in (_project_files(root, unlimited) or {"files": []})["files"]:
                if rel in kept or size > LIMITS["file_bytes"]:
                    continue
                try:
                    (root / rel).unlink()
                except OSError:
                    continue
                removed.append(rel)
            for rel in removed:
                parent = (root / rel).parent
                while parent != root:
                    try:
                        parent.rmdir()
                    except OSError:
                        break
                    parent = parent.parent
        return {"ok": True, "work_id": work_id, "restored": len(kept), "removed": removed}
    finally:
        try:
            index.unlink()
        except OSError:
            pass


def setup_cli(parser: Any) -> None:
    parser.add_argument("run_id", nargs="?", default="", help="the start-work run id (printed in the end report)")
    parser.add_argument("--exact", action="store_true", help="also remove files made since the snapshot")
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
    extra = f"; removed {len(done['removed'])} file(s) made since" if getattr(args, "exact", False) else ""
    print(f"restored {done['restored']} file(s) from the snapshot of {args.run_id}{extra}")
    return 0
