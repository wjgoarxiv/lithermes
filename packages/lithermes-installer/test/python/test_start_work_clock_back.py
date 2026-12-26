"""A clock that is set back during a start-work run.

The guard trusts a script that is older than the run. After the clock was set back, what the run writes looks older
than its start, so from then on none of it is trusted by its age, also when the clock has passed the start again.
`time.time` is patched; the clock of the machine is never touched.
"""

from __future__ import annotations

import subprocess
import time
import unittest
from unittest.mock import patch

from test_start_work_zero_touch import ZeroTouchCase, autopilot, zero_touch

PUSH = "import { spawnSync } from 'node:child_process';\nspawnSync('git', ['push']);\n"
_REAL = time.time


def clock(ahead: float):
    return patch("time.time", lambda: _REAL() + ahead)


class ClockSetBack(ZeroTouchCase):
    def begin(self, ahead: float) -> None:
        (self.ws / "old.mjs").write_text(PUSH, encoding="utf-8")
        for args in (["add", "old.mjs"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "old"]):
            subprocess.run(["git", *args], cwd=self.ws, check=True, capture_output=True)
        time.sleep(0.05)  # the start is later than the commit
        with clock(ahead):
            self.start()
        self.assertEqual(self.state()["autonomy"], "zero-touch")

    def write(self) -> None:
        (self.ws / "new.mjs").write_text(PUSH + "// new\n", encoding="utf-8")

    def test_a_script_written_while_the_clock_is_behind_is_read(self):
        self.begin(600)
        self.write()
        self.assertIsNotNone(self.term("node new.mjs"))
        self.assertIs(self.state()["clock_back"], True)

    def test_it_stays_read_after_the_clock_passed_the_start_again(self):
        for name, args in (("write_file", {"path": "new.mjs", "content": PUSH}), ("execute_code", {"code": "print(1)"})):
            with self.subTest(tool=name):
                self.begin(600)
                self.assertIsNone(self.tool(name, args))
                self.write()
                with clock(1200):
                    self.assertIsNotNone(self.term("node new.mjs"))
                self.assertIs(self.state()["clock_back"], True)
            self.tearDown()
            self.setUp()

    def test_git_objects_and_left_out_folders_do_not_count_as_older_either(self):
        self.begin(0)
        state = self.state()
        state["project_snapshot"]["left_out"] = ["data"]
        (self.ws / "data" / "made").mkdir(parents=True)
        command = "rm -rf data/made"
        self.assertIsNone(autopilot._left_out_delete_rule(state, self.ws, command, self.ws))
        self.assertIsNone(autopilot._hidden_rule(state, self.ws, "node old.mjs", self.ws))
        state["clock_back"] = True
        self.assertEqual(autopilot._left_out_delete_rule(state, self.ws, command, self.ws), zero_touch.RULE["uncovered"])
        self.assertIsNotNone(autopilot._hidden_rule(state, self.ws, "node old.mjs", self.ws))

    def test_a_state_that_cannot_be_saved_still_judges_this_call_strictly(self):
        self.begin(600)
        self.write()
        with patch.object(autopilot, "_save", side_effect=OSError("disk full")), patch.object(autopilot, "_skip", return_value={"action": "block"}):
            self.assertIsNone(self.tool("write_file", {"path": "a.txt", "content": "x"}))
            self.assertIsNotNone(self.term("node new.mjs"))

    def test_with_a_steady_clock_a_script_from_before_the_run_still_runs(self):
        self.begin(0)
        with patch.object(autopilot, "_save", side_effect=AssertionError("nothing to save")):
            self.assertIsNone(self.tool("write_file", {"path": "a.txt", "content": "x"}))
            self.assertIsNone(self.term("node old.mjs"))
        self.assertNotIn("clock_back", self.state())


if __name__ == "__main__":
    unittest.main()
