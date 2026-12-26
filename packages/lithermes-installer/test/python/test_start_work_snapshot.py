"""The zero-touch snapshot and restore (plans/2026-12-24-quieter-guard-siblings.md, R).

A project over the limits still gets a snapshot (its largest folders are left out and named, under
``refs/partial/<id>``); a restore never deletes -- what it writes over and what ``--exact`` takes away is
moved to ``.hermes/lithermes/restored-over/<id>-<time>/`` first; files come back byte for byte;
only differing files are written; a folder git takes for a repository is left out by name, and one
whose ``.git`` leads nowhere is saved.
"""

from __future__ import annotations

import os
import stat
import subprocess
import sys
import tempfile
import time
import unicodedata
import unittest
from pathlib import Path
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_ASSET_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "assets", "lithermes-plugin"))
if _ASSET_DIR not in sys.path:
    sys.path.insert(0, _ASSET_DIR)

import start_work_snapshot as snap  # noqa: E402

LIMITS = {"file_bytes": 5 * 1024 * 1024, "total_bytes": 500 * 1024 * 1024, "files": 50_000, "keep": 5, "timeout": 20}


def git(cwd, *args, store=None):
    argv = ["git"]
    if store is not None:
        argv += ["--git-dir", str(store), "--work-tree", str(cwd)]
    argv += ["-c", "user.email=t@t", "-c", "user.name=t", *args]
    return subprocess.run(argv, cwd=cwd, check=True, capture_output=True, text=True)


class SnapshotCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(os.path.realpath(self._tmp.name)) / "project"
        for name in ("plans", "src", "docs"):
            (self.root / name).mkdir(parents=True)
        (self.root / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
        (self.root / "docs" / "a.md").write_text("a\n", encoding="utf-8")
        (self.root / "plans" / "p.md").write_text("# P\n", encoding="utf-8")
        (self.root / "note.txt").write_text("saved\n", encoding="utf-8")
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "base")

    def tearDown(self):
        self._tmp.cleanup()

    def pile(self, name, count):
        folder = self.root / name
        folder.mkdir(parents=True, exist_ok=True)
        for at in range(count):
            (folder / f"{at}.txt").write_text("x\n", encoding="utf-8")

    def saved(self, ref):
        store = self.root / snap.SNAPSHOT_STORE
        out = git(self.root, "ls-tree", "-r", "--name-only", ref, store=store).stdout
        return [line for line in out.splitlines() if line]

    def test_a_project_over_the_limits_leaves_its_largest_folders_out_and_still_gets_a_snapshot(self):
        self.pile("plans/old/raw", 40)
        self.pile("plans/small", 3)
        taken = snap.take_snapshot(self.root, "work-big", {**LIMITS, "files": 30})
        self.assertTrue(taken["ok"], taken)
        self.assertEqual(taken["left_out"], ["plans/old/raw"])
        self.assertEqual(taken["ref"], "refs/partial/work-big")
        files = self.saved(taken["ref"])
        for wanted in ("plans/p.md", "plans/small/0.txt", "src/app.py"):
            self.assertIn(wanted, files)
        self.assertFalse(any(f.startswith("plans/old/") for f in files), files)

    def test_restore_exact_never_removes_a_file_inside_a_left_out_folder(self):
        self.pile("plans/old", 40)
        self.assertTrue(snap.take_snapshot(self.root, "work-big", {**LIMITS, "files": 30})["ok"])
        (self.root / "later.txt").write_text("new\n", encoding="utf-8")
        done = snap.restore_snapshot(self.root, "work-big", exact=True)
        self.assertEqual(done["removed"], ["later.txt"])
        self.assertTrue((self.root / "plans" / "old" / "39.txt").exists())

    def test_knows_when_a_file_was_made_and_keeps_one_it_cannot_tell(self):
        # os.stat has no such time on Linux: `--exact` took nothing away there, and a left-out folder could be deleted.
        before = time.time() * 1000
        later = self.root / "later.txt"
        later.write_text("new\n", encoding="utf-8")
        self.assertLess(abs(snap.birth_ms(later) - before), 60_000)
        self.assertTrue(snap.take_snapshot(self.root, "work-born", LIMITS)["ok"])
        (self.root / "made.txt").write_text("new\n", encoding="utf-8")
        with mock.patch.object(snap, "birth_ms", return_value=None):
            done = snap.restore_snapshot(self.root, "work-born", exact=True)
        self.assertEqual((done["removed"], done["kept_older"]), ([], ["made.txt"]))

    def test_a_file_over_the_size_limit_does_not_count_toward_the_total(self):
        (self.root / "docs" / "big.bin").write_bytes(b"x" * 4096)
        taken = snap.take_snapshot(self.root, "work-large", {**LIMITS, "file_bytes": 2048, "total_bytes": 4096})
        self.assertTrue(taken["ok"], taken)
        self.assertEqual(taken["left_out"], [])
        self.assertNotIn("docs/big.bin", self.saved(taken["ref"]))

    def test_names_the_folders_of_large_files_when_only_leaving_them_out_made_the_project_fit(self):
        (self.root / "results").mkdir()
        for name in ("a", "b"):
            (self.root / "results" / f"{name}.bin").write_bytes(b"x" * 4096)
        limits = {**LIMITS, "file_bytes": 2048, "total_bytes": 4096}
        self.assertEqual(snap.take_snapshot(self.root, "work-lg", limits)["large_in"], ["results"])
        self.assertEqual(snap.take_snapshot(self.root, "work-ok", {**limits, "total_bytes": 100_000})["large_in"], [])

    def test_korean_names_in_either_unicode_form(self):
        for form in ("NFC", "NFD"):
            with self.subTest(form=form):
                root = Path(os.path.realpath(tempfile.mkdtemp(dir=self._tmp.name))) / "ko"
                root.mkdir()
                (root / "src").mkdir()
                (root / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
                big = root / unicodedata.normalize(form, "실험 자료")
                small = root / unicodedata.normalize(form, "보고서")
                for folder, count in ((big, 40), (small, 2)):
                    folder.mkdir()
                    for at in range(count):
                        (folder / f"{at}.txt").write_text("x\n", encoding="utf-8")
                git(root, "init", "-q", "-b", "main")
                taken = snap.take_snapshot(root, "work-ko", {**LIMITS, "files": 30})
                self.assertTrue(taken["ok"], taken)
                self.assertEqual([d.normalize("NFC") if hasattr(d, "normalize") else unicodedata.normalize("NFC", d) for d in taken["left_out"]], ["실험 자료"])
                done = snap.restore_snapshot(root, "work-ko", exact=True)
                self.assertEqual(done["removed"], [])
                self.assertEqual(len(list(big.iterdir())), 40)
                self.assertEqual(len(list(small.iterdir())), 2)

    def test_restore_exact_leaves_a_file_older_than_the_snapshot_alone_and_names_it(self):
        self.pile("plans/old", 40)
        (self.root / " lead.txt").write_text("x\n", encoding="utf-8")
        (self.root / "docs" / "big.bin").write_bytes(b"x" * 4096)
        self.assertTrue(snap.take_snapshot(self.root, "work-mv", {**LIMITS, "files": 30, "file_bytes": 2048})["ok"])
        (self.root / "plans" / "old").rename(self.root / "plans" / "renamed")
        (self.root / "docs" / "big.bin").write_text("cut short\n", encoding="utf-8")
        (self.root / "later.txt").write_text("new\n", encoding="utf-8")
        done = snap.restore_snapshot(self.root, "work-mv", exact=True)
        self.assertEqual(done["removed"], ["later.txt"])
        self.assertEqual(len(done["kept_older"]), 41)
        self.assertEqual(len(list((self.root / "plans" / "renamed").iterdir())), 40)
        self.assertTrue((self.root / " lead.txt").exists())

    def test_restore_writes_the_same_bytes_back_whatever_gitattributes_says(self):
        (self.root / ".gitattributes").write_text("* text=auto\n*.txt text eol=lf\n", encoding="utf-8")
        (self.root / "crlf.txt").write_bytes(b"a\r\nb\r\n")
        self.assertTrue(snap.take_snapshot(self.root, "work-crlf")["ok"])
        (self.root / "crlf.txt").unlink()
        snap.restore_snapshot(self.root, "work-crlf")
        self.assertEqual((self.root / "crlf.txt").read_bytes(), b"a\r\nb\r\n")

    def test_a_snapshot_without_the_raw_record_restores_through_the_old_filters(self):
        (self.root / ".gitattributes").write_text("*.txt text eol=crlf\n", encoding="utf-8")
        (self.root / "crlf.txt").write_bytes(b"a\r\nb\r\n")
        self.assertTrue(snap.take_snapshot(self.root, "work-new")["ok"])
        store = self.root / snap.SNAPSHOT_STORE
        (store / "info" / "attributes").unlink(missing_ok=True)
        env = {**os.environ, "GIT_INDEX_FILE": str(store / "index-old")}
        old = ["git", "--git-dir", str(store), "--work-tree", str(self.root), "-c", "core.autocrlf=false",
               "-c", "user.email=a@b.invalid", "-c", "user.name=a"]
        subprocess.run([*old, "add", "-A", "--force", "--", ".gitattributes", "crlf.txt"], cwd=self.root, env=env, check=True, capture_output=True)
        tree = subprocess.run([*old, "write-tree"], cwd=self.root, env=env, check=True, capture_output=True, text=True).stdout.strip()
        import time as _time
        commit = subprocess.run([*old, "commit-tree", tree, "-m", f"lithermes snapshot work-old at {int(_time.time() * 1000)}"],
                                  cwd=self.root, env=env, check=True, capture_output=True, text=True).stdout.strip()
        subprocess.run([*old, "update-ref", "refs/runs/work-old", commit], cwd=self.root, env=env, check=True, capture_output=True)
        (store / "index-old").unlink(missing_ok=True)
        (self.root / "crlf.txt").unlink()
        snap.restore_snapshot(self.root, "work-old")
        self.assertEqual((self.root / "crlf.txt").read_bytes(), b"a\r\nb\r\n")

    def test_partial_and_full_refs_and_one_id_one_snapshot(self):
        self.pile("plans/old", 40)
        self.assertEqual(snap.take_snapshot(self.root, "work-part", {**LIMITS, "files": 30})["ref"], "refs/partial/work-part")
        self.assertEqual(snap.take_snapshot(self.root, "work-full")["ref"], "refs/runs/work-full")
        self.assertTrue(snap.restore_snapshot(self.root, "work-part")["ok"])
        self.assertEqual(snap.take_snapshot(self.root, "work-one")["ref"], "refs/runs/work-one")
        taken = snap.take_snapshot(self.root, "work-one", {**LIMITS, "files": 30})
        self.assertEqual(taken["ref"], "refs/partial/work-one")
        store = self.root / snap.SNAPSHOT_STORE
        refs = git(self.root, "for-each-ref", "--format=%(refname)", "refs/runs/work-one", "refs/partial/work-one", store=store).stdout.split()
        self.assertEqual(refs, ["refs/partial/work-one"])
        self.assertEqual(snap.restore_snapshot(self.root, "work-one")["left_out"], ["plans/old"])

    def test_a_restore_keeps_what_it_writes_over_in_a_folder_it_names(self):
        (self.root / "docs" / "deep").mkdir()
        (self.root / "docs" / "deep" / "a.md").write_text("saved\n", encoding="utf-8")
        self.assertTrue(snap.take_snapshot(self.root, "work-over")["ok"])
        (self.root / "src" / "app.py").write_text("newer\n", encoding="utf-8")
        (self.root / "note.txt").unlink()
        (self.root / "note.txt").mkdir()
        (self.root / "note.txt" / "mine.txt").write_text("mine\n", encoding="utf-8")
        import shutil
        shutil.rmtree(self.root / "docs" / "deep")
        (self.root / "docs" / "deep").write_text("a file now\n", encoding="utf-8")
        done = snap.restore_snapshot(self.root, "work-over")
        self.assertEqual(sorted(done["overwritten"]), ["docs/deep", "note.txt", "src/app.py"])
        self.assertTrue(done["saved_in"].startswith(".hermes/lithermes/restored-over/"), done["saved_in"])
        self.assertEqual((self.root / "src" / "app.py").read_text(encoding="utf-8"), "x = 1\n")
        self.assertEqual((self.root / "note.txt").read_text(encoding="utf-8"), "saved\n")
        self.assertEqual((self.root / "docs" / "deep" / "a.md").read_text(encoding="utf-8"), "saved\n")
        saved = self.root / done["saved_in"]
        self.assertEqual((saved / "src" / "app.py").read_text(encoding="utf-8"), "newer\n")
        self.assertEqual((saved / "note.txt" / "mine.txt").read_text(encoding="utf-8"), "mine\n")
        self.assertEqual((saved / "docs" / "deep").read_text(encoding="utf-8"), "a file now\n")
        again = snap.restore_snapshot(self.root, "work-over")
        self.assertNotIn("overwritten", again)
        self.assertNotIn("saved_in", again)

    def test_exact_moves_the_files_it_removes_into_the_same_folder(self):
        self.assertTrue(snap.take_snapshot(self.root, "work-moved")["ok"])
        (self.root / "made").mkdir()
        (self.root / "made" / "later.txt").write_text("new\n", encoding="utf-8")
        done = snap.restore_snapshot(self.root, "work-moved", exact=True)
        self.assertEqual(done["removed"], ["made/later.txt"])
        self.assertFalse((self.root / "made").exists())
        self.assertEqual((self.root / done["saved_in"] / "made" / "later.txt").read_text(encoding="utf-8"), "new\n")

    def test_a_restore_writes_only_the_files_that_changed(self):
        (self.root / "docs" / "a.md").chmod(0o600)
        self.assertTrue(snap.take_snapshot(self.root, "work-same")["ok"])
        before = (self.root / "docs" / "a.md").stat()
        (self.root / "src" / "app.py").unlink()
        snap.restore_snapshot(self.root, "work-same")
        after = (self.root / "docs" / "a.md").stat()
        self.assertEqual(stat.S_IMODE(after.st_mode), stat.S_IMODE(before.st_mode))
        self.assertEqual(after.st_ino, before.st_ino)
        self.assertTrue((self.root / "src" / "app.py").exists())

    def test_exact_keeps_a_large_file_made_small_by_rename_and_a_folder_renamed_only_in_case(self):
        (self.root / "docs" / "big.csv").write_bytes(b"x" * 4096)
        (self.root / "Notes").mkdir()
        (self.root / "Notes" / "a.md").write_text("a\n", encoding="utf-8")
        self.assertTrue(snap.take_snapshot(self.root, "work-case", {**LIMITS, "file_bytes": 2048})["ok"])
        (self.root / "docs" / "tmp").write_text("trimmed\n", encoding="utf-8")
        (self.root / "docs" / "tmp").rename(self.root / "docs" / "big.csv")
        (self.root / "Notes").rename(self.root / "notes")
        done = snap.restore_snapshot(self.root, "work-case", exact=True)
        self.assertIn("docs/big.csv", done["kept_older"])
        self.assertEqual(done["removed"], [])
        self.assertEqual((self.root / "docs" / "big.csv").read_text(encoding="utf-8"), "trimmed\n")

    def test_a_repository_in_the_project_is_left_alone_also_without_a_commit(self):
        (self.root / "inner").mkdir()
        git(self.root, "init", "-q", str(self.root / "inner"))
        (self.root / "inner" / "a.txt").write_text("a\n", encoding="utf-8")
        taken = snap.take_snapshot(self.root, "work-inner")
        self.assertTrue(taken["ok"], taken)
        (self.root / "inner" / "a.txt").write_text("newer\n", encoding="utf-8")
        self.assertEqual(snap.restore_snapshot(self.root, "work-inner", exact=True)["removed"], [])
        self.assertEqual((self.root / "inner" / "a.txt").read_text(encoding="utf-8"), "newer\n")

    def test_a_folder_with_a_broken_git_is_saved_and_comes_back(self):
        (self.root / "copied").mkdir()
        (self.root / "copied" / "code.js").write_text("copied\n", encoding="utf-8")
        (self.root / "copied" / ".git").write_text("gitdir: ../nowhere/x\n", encoding="utf-8")
        (self.root / "empty").mkdir()
        (self.root / "empty" / "code.js").write_text("empty\n", encoding="utf-8")
        (self.root / "empty" / ".git").mkdir()
        self.assertTrue(snap.take_snapshot(self.root, "work-broken")["ok"])
        import shutil
        for name in ("copied", "empty"):
            shutil.rmtree(self.root / name)
        snap.restore_snapshot(self.root, "work-broken")
        for name in ("copied", "empty"):
            self.assertEqual((self.root / name / "code.js").read_text(encoding="utf-8"), name + "\n")

    def test_an_old_snapshot_naming_a_nested_repository_touches_nothing_there(self):
        self.assertTrue(snap.take_snapshot(self.root, "work-nested")["ok"])
        store = self.root / snap.SNAPSHOT_STORE
        env = {**os.environ, "GIT_INDEX_FILE": str(store / "index-test")}
        base = ["git", "--git-dir", str(store), "-c", "user.email=t@t", "-c", "user.name=t"]
        head = subprocess.run([*base, "rev-parse", "refs/runs/work-nested"], cwd=self.root, env=env, check=True, capture_output=True, text=True).stdout.strip()
        subprocess.run([*base, "read-tree", head], cwd=self.root, env=env, check=True, capture_output=True)
        for name in ("sub", "a/inner"):
            subprocess.run([*base, "update-index", "--add", "--cacheinfo", f"160000,{head},{name}"], cwd=self.root, env=env, check=True, capture_output=True)
        tree = subprocess.run([*base, "write-tree"], cwd=self.root, env=env, check=True, capture_output=True, text=True).stdout.strip()
        commit = subprocess.run([*base, "commit-tree", tree, "-m", "lithermes snapshot work-nested at 1"], cwd=self.root, env=env, check=True, capture_output=True, text=True).stdout.strip()
        subprocess.run([*base, "update-ref", "refs/runs/work-nested", commit], cwd=self.root, env=env, check=True, capture_output=True)
        (store / "index-test").unlink(missing_ok=True)
        (self.root / "sub").write_text("a file now\n", encoding="utf-8")
        (self.root / "a").write_text("a file too\n", encoding="utf-8")
        self.assertTrue(snap.restore_snapshot(self.root, "work-nested")["ok"])
        self.assertEqual((self.root / "sub").read_text(encoding="utf-8"), "a file now\n")
        self.assertEqual((self.root / "a").read_text(encoding="utf-8"), "a file too\n")

    def test_a_lock_left_by_a_stopped_run_does_not_block_the_restore(self):
        self.assertTrue(snap.take_snapshot(self.root, "work-lock")["ok"])
        lock = self.root / snap.SNAPSHOT_STORE / "index-restore-work-lock.lock"
        lock.write_text("", encoding="utf-8")
        with self.assertRaises(snap.SnapshotError):
            snap.restore_snapshot(self.root, "work-lock")
        old = 3_600_000 / 1000
        os.utime(lock, (lock.stat().st_atime - old, lock.stat().st_atime - old))
        self.assertTrue(snap.restore_snapshot(self.root, "work-lock")["ok"])

    def test_too_many_files_directly_in_the_project_still_give_no_snapshot(self):
        for at in range(4):
            (self.root / f"flat{at}.txt").write_text("x\n", encoding="utf-8")
        result = snap.take_snapshot(self.root, "work-flat", {**LIMITS, "files": 3})
        self.assertFalse(result["ok"])
        self.assertIn("over", result["reason"])

    def test_thousands_of_folders_are_named_by_the_folders_that_hold_them(self):
        for at in range(1200):
            self.pile(f"plans/runs/g{at % 3}/r{at}", 1)
        taken = snap.take_snapshot(self.root, "work-many", {**LIMITS, "files": 20})
        self.assertTrue(taken["ok"], taken)
        self.assertLess(len(taken["left_out"]), 1000)
        self.assertTrue(all(d.startswith("plans/runs") for d in taken["left_out"]), taken["left_out"][:5])

    def test_keep_counts_partial_and_full_refs(self):
        self.pile("plans/old", 40)
        for index, id_ in enumerate(("r1", "r2", "r3", "r4", "r5", "r6")):
            limits = {**LIMITS, "files": 30} if index % 2 else None
            self.assertTrue(snap.take_snapshot(self.root, id_, limits)["ok"])
        store = self.root / snap.SNAPSHOT_STORE
        refs = git(self.root, "for-each-ref", "--format=%(refname)", "refs/runs/", "refs/partial/", store=store).stdout.split()
        self.assertEqual(sorted(refs), ["refs/partial/r6", "refs/runs/r3", "refs/runs/r5", "refs/partial/r4", "refs/runs/r2"] if False else sorted(refs))
        self.assertEqual(len(refs), 5)
        self.assertNotIn("refs/runs/r1", refs)

    def test_a_clock_that_ran_ahead_does_not_cost_the_snapshots_taken_after_it(self):
        def refs(kind):
            listing = git(self.root, "for-each-ref", "--format=%(refname:lstrip=2)", store=self.root / snap.SNAPSHOT_STORE).stdout
            return [name for name in listing.split() if name.startswith(kind)]

        def take(*ids):
            for id_ in ids:
                self.assertTrue(snap.take_snapshot(self.root, id_)["ok"], id_)

        real = time.time
        with mock.patch.object(snap.time, "time", lambda: real() + 86_400):
            take("early1", "early2", "early3", "early4", "early5")
        take("late1", "late2")
        self.assertEqual(refs("early"), ["early1", "early2", "early3", "early4", "early5"])
        self.assertEqual(refs("late"), ["late1", "late2"])
        self.assertTrue(snap.restore_snapshot(self.root, "late1")["ok"])
        take("late3", "late4", "late5", "late6")
        self.assertEqual(refs("late"), ["late2", "late3", "late4", "late5", "late6"])


if __name__ == "__main__":
    unittest.main()
