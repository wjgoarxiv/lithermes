"""Backlog 9.191 (c) on Hermes: a `WAITING-ON-USER:` reply ends the continuation while a row is blocked or a step parked.

The rows were BLOCKED, or a step was parked, and the reply said `WAITING-ON-USER:`, but an open row nobody marks
kept the turn-end note naming that row, turn after turn. A reply that starts with `WAITING-ON-USER:` while
something waits on the user is the answer the continuation asks for, so the run wraps up instead (the inbox in an
`ask` run, the answer-free report in a zero-touch run). With nothing blocked or parked, the next row still comes.
"""

from __future__ import annotations

import os
import sys
import unittest
from unittest.mock import patch

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import test_start_work_autopilot as ask_cases  # noqa: E402
import test_start_work_zero_touch as zero_cases  # noqa: E402

try:
    from .plugin_register_test_support import _load_plugin_package  # noqa: E402
except ImportError:
    from plugin_register_test_support import _load_plugin_package  # noqa: E402

autopilot = ask_cases.autopilot
BLOCKED = ["- [x] 1. First", "- [ ] 2. Second", "  BLOCKED: the guard holds the test run.", "- [ ] 3. Third"]
WAITING = "WAITING-ON-USER: row 2 waits on the test run."


class AskRun(ask_cases.AutopilotCase):
    def end(self, reply=""):
        return autopilot.turn_end(self.sid, reply) or ""

    def test_a_waiting_reply_with_a_blocked_row_wraps_up_instead_of_naming_the_next_row(self):
        self.write_plan(ask_cases.plan_text(BLOCKED))
        self.start()
        out = self.end(WAITING)
        self.assertIn("needs you once", out)
        self.assertIn("row 2: Second (BLOCKED: the guard holds the test run.)", out)
        self.assertNotIn("still open", out)
        self.assertEqual(self.end(WAITING), "", "the wrap-up is said once")

    def test_any_other_reply_still_gets_the_next_row(self):
        self.write_plan(ask_cases.plan_text(BLOCKED))
        self.start()
        self.assertIn("row 3 is still open", self.end("Row 2 is blocked."))
        self.assertIn("row 3 is still open", self.end("waiting-on-user: lower case is not the word"))

    def test_leading_whitespace_is_allowed_and_a_mention_later_in_the_reply_is_not(self):
        self.write_plan(ask_cases.plan_text(BLOCKED))
        self.start()
        self.assertIn("still open", self.end("Row 2 is blocked. WAITING-ON-USER: later in the text"))
        self.assertIn("needs you once", self.end("\n  " + WAITING))

    def test_the_inbox_is_shown_once_whether_the_budget_or_the_reply_ended_the_continuation(self):
        self.write_plan(ask_cases.plan_text(BLOCKED))
        self.start()
        outputs = [self.end("Row 2 is blocked.") for _ in range(3)]
        self.assertEqual([o for o in outputs if "needs you once" in o].__len__(), 1)
        self.assertEqual(self.end(WAITING), "", "the budget already showed the list")

    def test_with_nothing_blocked_or_parked_the_next_row_still_comes(self):
        self.start()
        self.assertIn("row 1 is still open", self.end(WAITING))

    def test_a_parked_step_counts_as_something_waiting(self):
        self.start()
        self.term("npm run x")
        out = self.end(WAITING)
        self.assertIn("needs you once", out)
        self.assertIn("`npm run x`", out)
        self.assertNotIn("still open", out)

    def test_the_pre_verify_hold_reads_the_reply_the_same_way(self):
        self.write_plan(ask_cases.plan_text(BLOCKED))
        self.start()
        self.assertIsNone(autopilot.verify_hold(self.sid, WAITING))
        self.assertIn("needs you once", self.end())
        self.assertEqual(autopilot.verify_hold(self.sid, "Row 2 is blocked.")["action"], "continue")

    def test_the_hooks_hand_the_reply_to_the_run(self):
        pkg = _load_plugin_package()
        with patch.object(pkg.autopilot, "turn_end", return_value=None) as turn_end:
            pkg._autopilot_turn_end({"session_id": "s", "response_text": WAITING})
        turn_end.assert_called_once_with("s", WAITING)
        with patch.object(pkg.autopilot, "verify_hold", return_value=None) as hold, patch.object(
            pkg.autopilot, "run_for_session", return_value="run"
        ), patch.object(pkg.litgoal_hook, "hold_finish", return_value=None), patch.object(
            pkg.quality_gates, "receipt_hold", return_value=None
        ), patch.object(pkg.quality_gates, "interface_hold", return_value=None):
            pkg._pre_verify(session_id="s", final_response=WAITING, platform="cli")
        hold.assert_called_once_with("s", WAITING)


class ZeroTouchRun(zero_cases.ZeroTouchCase):
    rows = BLOCKED

    def end(self, reply=""):
        return autopilot.turn_end(self.sid, reply) or ""

    def test_a_waiting_reply_ends_the_run_with_its_report_and_lists_the_open_row(self):
        self.start()
        run_dir = self.run_dir()
        report = self.end(WAITING)
        self.assertIn("ended by itself", report)
        self.assertRegex(report, r"Blocked: 2\. Second")
        self.assertIn("Not done", report)
        self.assertIn("3. Third", report)
        self.assertEqual(autopilot.load(run_dir)["status"], "ended")

    def test_any_other_reply_goes_on(self):
        self.start()
        self.assertIn("row 3 is still open", self.end("Row 2 is blocked."))
        self.assertEqual(self.state()["status"], "active")


if __name__ == "__main__":
    unittest.main()
