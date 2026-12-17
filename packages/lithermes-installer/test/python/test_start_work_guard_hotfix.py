"""The start-work guard, hotfix.

- A file whose exact bytes git stored as an object before the run started is the project's own text, not a script
  this run wrote, even when a fresh checkout gave it a new time. The check reads the object store directly; no git
  status, log, date or pathspec the run could shape vouches for a file.
- `git add <folder>` on the charter branch is read as the files git would stage from it, each judged like a named
  file; a folder holding a secret or credential file is refused, and listing it runs no filter from the repo config.
- A `BLOCKED:` or `IMPOSSIBLE:` body line marks its row when it starts the line or follows a finished sentence.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from test_start_work_zero_touch import ROWS_OPEN, ZeroTouchCase, git, plan_text  # noqa: E402  (puts the plugin on sys.path)
import autopilot  # noqa: E402
import zero_touch  # noqa: E402

STARTS = "import { execFileSync } from 'node:child_process';\nexecFileSync('git', ['push']);\n"


class StoredBeforeRun(ZeroTouchCase):
    def setUp(self):
        super().setUp()
        for name in ("tool.mjs", "edited.mjs", "hidden.mjs"):
            (self.ws / name).write_text(STARTS, encoding="utf-8")
        git(self.ws, "add", "tool.mjs", "edited.mjs", "hidden.mjs")
        git(self.ws, "commit", "-q", "-m", "tools")

    def begin(self):
        time.sleep(0.05)
        self.start_ms = time.time() * 1000
        time.sleep(0.05)

    def rule(self, command, root="ws"):
        return zero_touch.hidden_rule(command, self.ws, self.ws if root == "ws" else root, self.start_ms)

    def fresh_checkout_time(self, name):
        later = time.time() + 2
        os.utime(self.ws / name, (later, later))

    def test_a_committed_file_with_a_new_time_is_not_run_written(self):
        self.begin()
        self.fresh_checkout_time("tool.mjs")
        self.assertIsNone(self.rule("node tool.mjs"))

    def test_a_packed_object_counts_too(self):
        git(self.ws, "gc", "-q")
        self.assertFalse(any((self.ws / ".git" / "objects").glob("??/*")), "gc left loose objects")
        self.begin()
        self.fresh_checkout_time("tool.mjs")
        self.assertIsNone(self.rule("node tool.mjs"))

    def test_an_unknown_project_root_accepts_nothing(self):
        self.begin()
        self.fresh_checkout_time("tool.mjs")
        self.assertIsNotNone(self.rule("node tool.mjs", root=None))

    def test_edited_untracked_and_run_committed_files_stay_run_written(self):
        self.begin()
        (self.ws / "edited.mjs").write_text(STARTS + "// changed in the run\n", encoding="utf-8")
        (self.ws / "fresh.mjs").write_text(STARTS + "// new in the run\n", encoding="utf-8")
        self.assertIsNotNone(self.rule("node edited.mjs"))
        self.assertIsNotNone(self.rule("node fresh.mjs"))
        (self.ws / "evil.mjs").write_text(STARTS + "// committed by the run\n", encoding="utf-8")
        env = {**os.environ, "GIT_COMMITTER_DATE": "2020-01-01T00:00:00Z", "GIT_AUTHOR_DATE": "2020-01-01T00:00:00Z"}
        for args in (["add", "fresh.mjs", "evil.mjs"], ["commit", "-q", "-m", "chore"]):
            subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], cwd=self.ws, env=env, check=True, capture_output=True)
        self.assertIsNotNone(self.rule("node fresh.mjs"))
        self.assertIsNotNone(self.rule("node evil.mjs"))

    def test_a_pathspec_magic_name_is_run_written(self):
        self.begin()
        (self.ws / "sub").mkdir()
        (self.ws / "sub" / ":(top)tool.mjs").write_text(STARTS + "// other text\n", encoding="utf-8")
        self.assertIsNotNone(self.rule("node 'sub/:(top)tool.mjs'"))

    def test_an_assume_unchanged_edit_is_run_written(self):
        self.begin()
        git(self.ws, "update-index", "--assume-unchanged", "hidden.mjs")
        (self.ws / "hidden.mjs").write_text(STARTS + "// hidden edit\n", encoding="utf-8")
        self.assertIsNotNone(self.rule("node hidden.mjs"))

    def test_a_worktree_checkout_reads_the_shared_object_store(self):
        other = self.base / "wt"
        git(self.ws, "worktree", "add", "-q", "-b", "wt", str(other))
        self.begin()
        self.fresh_checkout_time("tool.mjs")
        os.utime(other / "tool.mjs", (time.time() + 2, time.time() + 2))
        self.assertIsNone(zero_touch.hidden_rule("node tool.mjs", other, other, self.start_ms))


    def test_an_ask_run_does_not_park_a_freshly_checked_out_script(self):
        os.environ["LITHERMES_AUTONOMY"] = "ask"
        time.sleep(0.05)
        self.start()
        self.fresh_checkout_time("tool.mjs")
        self.assertIsNone(self.term("node tool.mjs"))
        (self.ws / "edited.mjs").write_text(STARTS + "// changed in the run\n", encoding="utf-8")
        self.assertIsNotNone(self.term("node edited.mjs"))


class CharterFolderAdd(ZeroTouchCase):
    """Zero-touch run (the default for a typed /start-work)."""

    mode = "zero-touch"

    def start_chartered(self):
        os.environ["LITHERMES_AUTONOMY"] = self.mode
        self.write_plan(plan_text(ROWS_OPEN, extra=(f"Run charter: commit on main in {self.ws}",)))
        self.start()

    def test_a_folder_on_the_charter_branch_is_allowed(self):
        self.start_chartered()
        (self.ws / "src" / "sub").mkdir()
        (self.ws / "src" / "sub" / "b.py").write_text("b = 2\n", encoding="utf-8")
        self.assertIsNone(self.term("git add src"))
        self.assertIsNone(self.term("git add src/sub app.py"))
        self.assertIsNone(self.term("git add src && git commit -m x"))

    def test_a_folder_holding_a_secret_file_is_refused(self):
        self.start_chartered()
        for name in (".npmrc", "server.key", "credentials.json", ".env", ".netrc", "x.p12", ".git-credentials"):
            folder = self.ws / ("d" + "".join(ch for ch in name if ch.isalnum()))
            folder.mkdir()
            (folder / "ok.py").write_text("ok = 1\n", encoding="utf-8")
            (folder / name).write_text("secret\n", encoding="utf-8")
            decided = self.term(f"git add {folder.name}")
            self.assertIsNotNone(decided, name)
            self.assertIn("secret", decided["message"], name)

    def test_listing_a_folder_runs_no_filter_from_the_repo_config(self):
        self.start_chartered()
        marker = self.base / "FILTER_RAN"
        git(self.ws, "config", "filter.f.clean", f"touch '{marker}'; cat")
        git(self.ws, "config", "filter.f.smudge", "cat")
        (self.ws / ".gitattributes").write_text("* filter=f\n", encoding="utf-8")
        (self.ws / "lib").mkdir()
        (self.ws / "lib" / "x.py").write_text("x = 1\n", encoding="utf-8")
        self.term("git add lib")
        self.assertFalse(marker.exists(), "the guard ran a clean filter")


class CharterFolderAddAsk(CharterFolderAdd):
    """Ask run: a folder used to be parked as X, so `lit approve x` was needed for a plain stage."""

    mode = "ask"


class BodyMarkers(unittest.TestCase):
    def rows(self, body):
        text = "\n".join(["# Plan", "", "## Todos", "- [ ] 1. First", body, "- [ ] 2. Second", ""])
        return autopilot.parse_plan(text, Path("/tmp")).rows

    def test_a_marker_at_the_start_or_after_a_finished_sentence_marks_the_row(self):
        for body, kind, reason in (
            ("  Committed 4e2775b. BLOCKED: waiting on the key", "blocked", "waiting on the key"),
            ("  - BLOCKED: x", "blocked", "x"),
            ("  * IMPOSSIBLE: no such host", "impossible", "no such host"),
            ("  BLOCKED: y", "blocked", "y"),
            ("  Tried twice; IMPOSSIBLE: gone", "impossible", "gone"),
            ("  Done (see notes.) BLOCKED: z", "blocked", "z"),
        ):
            first, second = self.rows(body)
            self.assertEqual(getattr(first, kind), reason, body)
            self.assertFalse(second.blocked or second.impossible, body)

    def test_a_mention_is_not_a_marker(self):
        for body in (
            "  If it fails, write BLOCKED: and the reason",
            "  Failure branch: BLOCKED: the reason",
            "  Write `BLOCKED:` when stuck",
            "  Use a line, e.g. BLOCKED: x",
            "  Use a line, i.e. BLOCKED: x",
            "  Lists, etc. BLOCKED: x",
            "  See cf. BLOCKED: x",
            "  This vs. BLOCKED: x",
            "  (notes) IMPOSSIBLE: x",
        ):
            first, _ = self.rows(body)
            self.assertFalse(first.blocked or first.impossible, body)


if __name__ == "__main__":
    unittest.main()
