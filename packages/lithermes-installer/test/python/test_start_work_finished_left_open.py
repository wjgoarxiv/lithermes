"""Backlog 9.203: a start-work run whose plan is fully ticked, left open by a killed host, gives way to the next plan.

A run with any open row or a parked step awaiting the user stays as it was.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_HERE = os.path.dirname(os.path.abspath(__file__))
_ASSET_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "assets", "lithermes-plugin"))
if _ASSET_DIR not in sys.path:
    sys.path.insert(0, _ASSET_DIR)

import autopilot  # noqa: E402
import core  # noqa: E402

try:
    from .autonomy_test_support import pin_ask  # noqa: E402
except ImportError:
    from autonomy_test_support import pin_ask  # noqa: E402

OPEN = "# Plan\n\n## Todos\n- [ ] 1. first row\n- [ ] 2. second row\n\n## Final verification wave\n- [x] F1. verify\n"
DONE = "# Plan\n\n## Todos\n- [x] 1. first row\n- [x] 2. second row\n\n## Final verification wave\n- [x] F1. verify\n"
OWNER = "owner-session"
OTHER = "next-session"


class FinishedRunGivesWay(unittest.TestCase):
    def setUp(self):
        autopilot.forget_all()
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(os.path.realpath(self._tmp.name))
        self.ws = base / "ws"
        (self.ws / "plans").mkdir(parents=True)
        self.write("a.md", OPEN)
        self.write("b.md", OPEN)
        self._cwd = os.getcwd()
        os.chdir(self.ws)
        self._env = patch.dict(os.environ, {"HERMES_HOME": str(base / "hermes-home")})
        self._env.start()
        pin_ask(base / "hermes-home")

    def tearDown(self):
        os.chdir(self._cwd)
        self._env.stop()
        autopilot.forget_all()
        self._tmp.cleanup()

    def write(self, name, text):
        (self.ws / "plans" / name).write_text(text, encoding="utf-8")

    def start(self, plan, session):
        result = core.command_start_work(f"{plan} --worktree {self.ws}")
        handled, context = autopilot.prompt_turn(session, result["agent_message"])
        self.assertFalse(handled)
        self.assertIn("lithermes-start-work-autopilot", context)
        run_dir = autopilot.run_for_session(session)
        self.assertIsNotNone(run_dir)
        return run_dir

    def index(self):
        path = autopilot.session_index_path()
        return json.loads(path.read_text(encoding="utf-8"))["sessions"] if path.exists() else {}

    def test_a_finished_run_left_open_is_recorded_finished_when_the_next_plan_starts(self):
        first = self.start("a", OWNER)
        self.write("a.md", DONE)  # the host was killed before the closing Stop
        self.assertEqual(autopilot.load(first)["status"], "active")
        second = self.start("b", OTHER)
        self.assertNotEqual(first, second)
        state = autopilot.load(first)
        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["events"][-1]["event"], "completed")
        self.assertNotIn(str(first), autopilot._ACTIVE)
        self.assertNotIn(str(first), self.index().values())
        self.assertEqual(autopilot.load(second)["status"], "active")
        self.assertEqual(autopilot.run_for_session(OTHER), second)

    def test_the_same_session_starting_the_next_plan_closes_its_finished_run(self):
        first = self.start("a", OWNER)
        self.write("a.md", DONE)
        second = self.start("b", OWNER)
        self.assertEqual(autopilot.load(first)["status"], "completed")
        self.assertEqual(autopilot.run_for_session(OWNER), second)
        self.assertEqual(self.index()[OWNER], str(second))

    def test_the_start_says_which_finished_run_it_closed(self):
        self.start("a", OWNER)
        self.write("a.md", DONE)
        result = core.command_start_work(f"b --worktree {self.ws}")
        self.assertIn("a.md", result["display"])
        self.assertIn("finished", result["display"])

    def test_a_run_with_an_open_row_still_holds_its_place(self):
        first = self.start("a", OWNER)
        self.write("a.md", OPEN.replace("- [ ] 1.", "- [x] 1."))
        self.start("b", OTHER)
        self.assertEqual(autopilot.load(first)["status"], "active")
        self.assertIn(str(first), autopilot._ACTIVE)

    def test_a_parked_step_awaiting_the_user_still_holds_its_place(self):
        first = self.start("a", OWNER)
        state = autopilot.load(first)
        state["steps"] = [{"id": "S1", "command": "touch x", "outward": False, "tier": "B"}]
        autopilot._save(first, state)
        self.write("a.md", DONE)
        self.start("b", OTHER)
        self.assertEqual(autopilot.load(first)["status"], "active")

    def test_a_boundary_awaiting_the_user_still_holds_its_place(self):
        first = self.start("a", OWNER)
        state = autopilot.load(first)
        state["boundaries"] = [{"id": "W1", "root": "/elsewhere", "action": "write"}]
        autopilot._save(first, state)
        self.write("a.md", DONE)
        self.start("b", OTHER)
        self.assertEqual(autopilot.load(first)["status"], "active")


class StartThroughThePromptHook(unittest.TestCase):
    """The start the way a user types it: the command, then its message through the real prompt hook.

    Runs on the plugin package the host loads, not on flat module imports, from the same session and from a new one.
    """

    def setUp(self):
        from plugin_register_test_support import _load_plugin_package

        self.pkg = _load_plugin_package()
        self.ap = self.pkg.autopilot
        self.ap.forget_all()
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(os.path.realpath(self._tmp.name))
        self.ws = base / "ws"
        (self.ws / "plans").mkdir(parents=True)
        self.write("a.md", OPEN)
        self.write("b.md", OPEN)
        self._cwd = os.getcwd()
        os.chdir(self.ws)
        self._env = patch.dict(os.environ, {"HERMES_HOME": str(base / "hermes-home")})
        self._env.start()
        pin_ask(base / "hermes-home")

    def tearDown(self):
        os.chdir(self._cwd)
        self._env.stop()
        self.ap.forget_all()
        self._tmp.cleanup()

    def write(self, name, text, *, raw=None):
        path = self.ws / "plans" / name
        if raw is not None:
            path.write_bytes(raw)
        else:
            path.write_text(text, encoding="utf-8")

    def start(self, plan, session):
        """Type `/start-work <plan>`: the command, then its message as the next prompt. Returns (run_dir, display)."""
        result = self.pkg.core.command_start_work(f"{plan} --worktree {self.ws}")
        out = self.pkg._pre_llm_call(user_message=result["agent_message"], session_id=session, platform="cli")
        self.assertIn("lithermes-start-work-autopilot", str((out or {}).get("context") or ""))
        run_dir = self.ap.run_for_session(session)
        self.assertIsNotNone(run_dir)
        return run_dir, result["display"]

    def mark(self, run_dir, **fields):
        state = self.ap.load(run_dir)
        state.update(fields)
        self.ap._save(run_dir, state)

    def test_a_finished_run_gives_way_from_the_same_session_and_from_a_new_one(self):
        for second_session in (OWNER, OTHER):
            with self.subTest(second_session=second_session):
                self.ap.forget_all()
                self.write("a.md", OPEN)
                first, _ = self.start("a", OWNER)
                self.write("a.md", DONE)  # the host was killed before the closing Stop
                second, display = self.start("b", second_session)
                self.assertNotEqual(first, second)
                self.assertEqual(self.ap.load(first)["status"], "completed")
                self.assertEqual(self.ap.load(second)["status"], "active")
                self.assertIn("recorded as finished", display)
                self.assertIn("Done when", display)
                self.assertIn("not run", display)

    def test_a_run_whose_own_check_failed_is_still_live(self):
        for status in ("fail", "timeout"):
            for second_session in (OWNER, OTHER):
                with self.subTest(status=status, second_session=second_session):
                    self.ap.forget_all()
                    self.write("a.md", OPEN)
                    first, _ = self.start("a", OWNER)
                    self.write("a.md", DONE)
                    self.mark(first, check_cache={"key": "k:true", "prompt_seq": 1, "result": {"status": status, "code": 1}})
                    _, display = self.start("b", second_session)
                    self.assertEqual(self.ap.load(first)["status"], "active")
                    self.assertNotIn("recorded as finished", display)

    def test_a_run_with_a_helper_at_work_is_still_live(self):
        first, _ = self.start("a", OWNER)
        self.write("a.md", DONE)
        self.mark(first, helpers={"child-1": {"since": self.ap._now()}})
        _, display = self.start("b", OTHER)
        self.assertEqual(self.ap.load(first)["status"], "active")
        self.assertNotIn("recorded as finished", display)

    def test_a_start_naming_no_plan_closes_nothing(self):
        first, _ = self.start("a", OWNER)
        self.write("a.md", DONE)
        with self.assertRaises(ValueError):
            self.pkg.core.command_start_work(f"nosuch --worktree {self.ws}")
        self.assertEqual(self.ap.load(first)["status"], "active")

    def test_an_old_plan_that_is_not_utf8_blocks_no_new_start(self):
        first, _ = self.start("a", OWNER)
        self.write("a.md", "", raw=b"# Plan\n\n## Todos\n- [x] 1. caf\xe9\n")
        second, display = self.start("b", OTHER)
        self.assertEqual(self.ap.load(second)["status"], "active")
        self.assertEqual(self.ap.load(first)["status"], "active")
        self.assertNotIn("recorded as finished", display)


if __name__ == "__main__":
    unittest.main()
