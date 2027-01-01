"""Plan row 10, pass 2: litgoal autoloop caps (X08), unknown register (X09) and native worker (X11)."""

from __future__ import annotations

import json
import os
import unittest
from datetime import datetime, timedelta, timezone

try:
    from . import test_litgoal_stale_and_testguard as _base
except ImportError:
    import test_litgoal_stale_and_testguard as _base

SESSION = _base.SESSION


class X08Autoloop(_base.Base):
    def setUp(self):
        super().setUp()
        self.goal()
        self.hook.forget_prompt(SESSION)

    def hold(self):
        return self.hook.hold_finish(final_response="All done.", session_id=SESSION, platform="cli")

    def counter(self):
        return self.store.state_dir(self.ws, SESSION) / "autoloop.json"

    def test_a_hold_names_the_next_open_criterion_and_counts(self):
        held = self.hold()
        self.assertEqual(held["action"], "continue")
        self.assertIn("C001", held["message"])
        self.assertIn("1/8", held["message"])
        self.assertEqual(json.loads(self.counter().read_text())["n"], 1)

    def test_the_ninth_stop_is_allowed(self):
        for _ in range(8):
            self.assertIsNotNone(self.hold())
        self.assertIsNone(self.hold())
        self.assertIn("8", self.hook.take_cap_note(SESSION))

    def test_thirty_minutes_after_the_first_hold_the_stop_is_allowed(self):
        self.assertIsNotNone(self.hold())
        data = json.loads(self.counter().read_text())
        data["first_at"] = (datetime.now(timezone.utc) - timedelta(minutes=31)).isoformat()
        self.counter().write_text(json.dumps(data))
        self.assertIsNone(self.hold())

    def test_an_unwritable_counter_allows_the_stop(self):
        self.counter().parent.mkdir(parents=True, exist_ok=True)
        self.counter().mkdir()
        self.assertIsNone(self.hold())

    def test_a_pause_word_lets_that_turn_end_and_the_next_holds_again(self):
        self.hook.note_prompt(SESSION, "멈춰")
        self.assertIsNone(self.hold())
        self.hook.note_prompt(SESSION, "go on")
        self.assertIsNotNone(self.hold())

    def test_a_new_goal_resets_the_counter(self):
        for _ in range(8):
            self.hold()
        data = json.loads(self.counter().read_text())
        data["goal"] = "an-earlier-goal"
        self.counter().write_text(json.dumps(data))
        held = self.hold()
        self.assertIsNotNone(held)
        self.assertIn("1/8", held["message"])


class _CliMixin:
    def cli(self, *argv):
        import argparse
        import contextlib
        import io

        parser = argparse.ArgumentParser()
        self.pkg._setup_lithermes_cli(parser)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = self.pkg._handle_lithermes_cli(parser.parse_args(list(argv)))
        return code, out.getvalue()


class X09UnknownRegister(_CliMixin, _base.Base):
    def setUp(self):
        super().setUp()
        self.goal()
        self.unknowns = __import__("lithermes_plugin_pkg.litgoal.unknowns", fromlist=["x"])

    def goal_cli(self, *argv):
        return self.cli("goal", "--session-id", SESSION, *argv)

    def test_a_probe_is_required_for_a_known_unknown(self):
        code, text = self.goal_cli("unknown", "add", "--kind", "KU", "--critical", "--question", "does the API paginate?")
        self.assertNotEqual(code, 0)
        self.assertIn("probe", text)
        self.assertEqual(self.unknowns.open_items(self.ws, SESSION), [])

    def test_an_open_critical_unknown_blocks_completion_and_is_named(self):
        code, text = self.goal_cli("unknown", "add", "--kind", "KU", "--critical", "--question", "does the API paginate?",
                                   "--probe", "curl -s localhost/api?page=2")
        self.assertEqual(code, 0, text)
        self.finish_criterion()
        reasons = "\n".join(self.gate()["reasons"])
        self.assertIn("U001", reasons)
        self.assertIn("does the API paginate?", reasons)
        self.assertFalse(self.runtime.complete_goal(self.ws, session_id=SESSION)["completed"])

    def test_closing_needs_evidence_and_list_shows_it(self):
        self.goal_cli("unknown", "add", "--kind", "UU", "--question", "anything else?", "--probe", "grep -r TODO src")
        code, text = self.goal_cli("unknown", "resolve", "U001")
        self.assertNotEqual(code, 0)
        self.assertIn("evidence", text)
        code, text = self.goal_cli("unknown", "resolve", "U001", "--evidence", "grep found none")
        self.assertEqual(code, 0, text)
        code, text = self.goal_cli("unknown", "list")
        self.assertIn("U001 UU closed", text)

    def test_only_user_answerable_critical_unknowns_move_the_goal_to_needs_user_decision(self):
        code, text = self.goal_cli("unknown", "add", "--kind", "KU", "--critical", "--ask-user",
                                   "--question", "which region should it deploy to?")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.runtime.get_active(self.ws, SESSION).status, "needs_user_decision")

    def test_a_bad_kind_is_refused(self):
        code, text = self.goal_cli("unknown", "add", "--kind", "XX", "--question", "q", "--probe", "p")
        self.assertNotEqual(code, 0)


class X11NativeWorker(_CliMixin, _base.Base):
    def goal_cli(self, *argv):
        return self.cli("goal", "native-worker", *argv)

    def test_it_prints_the_command_and_starts_nothing(self):
        from unittest import mock

        with mock.patch("subprocess.Popen") as start:
            code, text = self.goal_cli("--condition", "tests pass")
        self.assertEqual(code, 0, text)
        self.assertIn("command: hermes -z '/goal tests pass'", text)
        self.assertIn("nothing was started", text)
        start.assert_not_called()

    def test_there_is_no_way_to_start_it(self):
        for flag in (["--execute"], ["--mode", "bg"]):
            with self.subTest(flag=flag), self.assertRaises(SystemExit):
                self.goal_cli("--condition", "tests pass", *flag)

    def test_secret_like_and_slash_conditions_are_refused_with_64(self):
        for condition in ("api_key=abc123 do x", "/clear then go", "two\nlines", ""):
            with self.subTest(condition=condition):
                code, _ = self.goal_cli("--condition", condition)
                self.assertEqual(code, 64)


if __name__ == "__main__":
    unittest.main()
