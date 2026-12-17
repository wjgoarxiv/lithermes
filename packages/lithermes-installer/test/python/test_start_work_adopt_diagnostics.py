"""Backlog 9.148 diagnostics: a held `/start-work` run and a refused `lit continue` leave an event saying why.

On the real Hermes TUI the typed continue word bound nothing and nothing said why. The run's own
``autopilot.json`` now gets a ``held`` event when the envelope is kept (with the owner it stored, the handler's
session id and session key, and the process id) and an ``adopt_refused`` event for each reason the continue word
did not bind it, so one live run names the cause. A refusal with no run in sight goes to the plugin's event log.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from .autonomy_test_support import pin_ask
    from .plugin_register_test_support import _FakeCtx, _load_plugin_package
except ImportError:
    from autonomy_test_support import pin_ask
    from plugin_register_test_support import _FakeCtx, _load_plugin_package

PLAN = "\n".join([
    "# Plan", "", "## Todos", "- [ ] 1. first row", "", "## Final verification wave", "- [x] F1. verify", "",
])


class _HostCtx(_FakeCtx):
    def __init__(self):
        super().__init__()

    def inject_message(self, content, role="user", *, session_key=None, origin=None):
        return False


class AdoptDiagnostics(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(os.path.realpath(self._tmp.name))
        self.base = base
        self.ws = base / "ws"
        (self.ws / "plans").mkdir(parents=True)
        (self.ws / "plans" / "p.md").write_text(PLAN, encoding="utf-8")
        self._cwd = os.getcwd()
        os.chdir(self.ws)
        self._env = patch.dict(os.environ, {"HERMES_HOME": str(base / "hermes-home")})
        self._env.start()
        pin_ask(base / "hermes-home")
        self.pkg = _load_plugin_package()
        self.autopilot = self.pkg.autopilot
        self.autopilot.forget_all()
        self.ctx = _HostCtx()
        self.pkg.register(self.ctx)

    def tearDown(self):
        self.autopilot.forget_all()
        self._env.stop()
        os.chdir(self._cwd)
        self._tmp.cleanup()

    def start(self, **host_kwargs):
        self.ctx.command_handlers["start-work"](f"p --worktree {self.ws}", **host_kwargs)
        return next(iter(self.autopilot._UNBOUND))

    def turn(self, sid, text="lit continue"):
        return self.pkg._pre_llm_call(session_id=sid, user_message=text, platform="tui")

    def events(self, run_dir, name):
        state = self.autopilot.load(Path(run_dir))
        return [event for event in state["events"] if event["event"] == name]

    def refusals(self, run_dir):
        return self.events(run_dir, "adopt_refused")

    def log_events(self, name):
        path = Path(self.autopilot.get_hermes_home()) / "lithermes" / "events.jsonl"
        try:
            lines = Path(path).read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        return [row for row in map(json.loads, lines) if row.get("event") == name]

    def test_holding_records_the_owner_the_handler_ids_and_the_process(self):
        run = self.start(session_id="s-A", session_key="key-A")
        (held,) = self.events(run, "held")
        self.assertEqual(held["owner"], "s-A")
        self.assertEqual(held["session_id"], "s-A")
        self.assertEqual(held["session_key"], "key-A")
        self.assertEqual(held["pid"], os.getpid())

    def test_holding_with_only_the_session_key_stores_that_key_as_the_owner(self):
        run = self.start(session_key="key-only")
        (held,) = self.events(run, "held")
        self.assertEqual(held["owner"], "key-only")
        self.assertEqual(held["session_id"], "")
        self.assertEqual(held["session_key"], "key-only")

    def test_another_session_is_refused_as_owner_mismatch_with_both_ids(self):
        run = self.start(session_id="s-A", session_key="key-A")
        self.turn("s-B")
        (refused,) = self.refusals(run)
        self.assertEqual(refused["reason"], "owner_mismatch")
        self.assertEqual(refused["owner"], "s-A")
        self.assertEqual(refused["session_id"], "s-B")
        self.assertEqual(refused["pid"], os.getpid())

    def test_a_session_in_another_folder_is_refused_as_outside_folder_with_both_paths(self):
        run = self.start()
        other = self.ws.parent / "other"
        other.mkdir()
        os.chdir(other)
        self.turn("s-4")
        (refused,) = self.refusals(run)
        self.assertEqual(refused["reason"], "outside_folder")
        self.assertEqual(refused["workspace"], str(other.resolve()))
        self.assertEqual(refused["run_folder"], str(self.ws.resolve()))

    def test_an_unknown_session_folder_is_refused_as_no_workspace(self):
        run = self.start()
        self.assertIsNone(self.autopilot.adopt_unbound("s-9", "lit continue", None))
        (refused,) = self.refusals(run)
        self.assertEqual(refused["reason"], "no_workspace")
        self.assertEqual(refused["session_id"], "s-9")

    def test_an_empty_session_id_is_refused_as_no_session(self):
        run = self.start()
        self.assertIsNone(self.autopilot.adopt_unbound("", "lit continue", self.ws))
        (refused,) = self.refusals(run)
        self.assertEqual(refused["reason"], "no_session")

    def test_a_session_that_already_has_a_run_is_refused_as_already_bound(self):
        self.start()
        self.turn("s-1")
        self.assertIsNotNone(self.autopilot.run_for_session("s-1"))
        (self.ws / "plans" / "q.md").write_text(PLAN, encoding="utf-8")
        self.ctx.command_handlers["start-work"](f"q --worktree {self.ws}")
        second = next(reversed(list(self.autopilot._UNBOUND)))
        self.turn("s-1")
        (refused,) = self.refusals(second)
        self.assertEqual(refused["reason"], "already_bound")
        self.assertEqual(refused["session_id"], "s-1")

    def test_a_held_envelope_the_run_no_longer_accepts_is_refused_as_bind_failed(self):
        run = self.start()
        state = self.autopilot.load(Path(run))
        state["token_hash"] = "0" * 64
        self.autopilot._save(Path(run), state)
        self.turn("s-2")
        self.assertIsNone(self.autopilot.run_for_session("s-2"))
        reasons = [event["reason"] for event in self.refusals(run)]
        self.assertIn("bind_failed", reasons)

    def test_a_process_that_never_held_a_run_logs_no_refusal_for_a_plain_lit(self):
        self.assertIsNone(self.autopilot.adopt_unbound("s-12", "lit", self.ws))
        self.turn("s-12", "lit resume")
        self.assertEqual(self.log_events("adopt_refused"), [])

    def test_a_failing_event_log_never_breaks_the_continue_word(self):
        self.start(session_id="s-A")
        with patch.object(self.autopilot, "record_event", side_effect=RuntimeError("isolation")):
            self.assertIsNone(self.autopilot.adopt_unbound("s-B", "lit continue", self.ws))
        self.assertIsNotNone(self.autopilot.adopt_unbound("s-A", "lit continue", self.ws))

    def test_nothing_held_goes_to_the_event_log_with_the_checking_process(self):
        self.start()
        self.turn("s-10")
        self.assertIsNotNone(self.autopilot.run_for_session("s-10"))
        self.assertIsNone(self.autopilot.adopt_unbound("s-11", "lit continue", self.ws))
        (row,) = self.log_events("adopt_refused")
        self.assertEqual(row["reason"], "no_held")
        self.assertEqual(row["session_id"], "s-11")
        self.assertEqual(row["pid"], os.getpid())

    def test_a_refusal_with_a_held_run_also_reaches_the_event_log(self):
        self.start(session_id="s-A")
        self.turn("s-B")
        (row,) = self.log_events("adopt_refused")
        self.assertEqual(row["reason"], "owner_mismatch")

    def test_a_successful_bind_and_other_words_leave_no_refusal(self):
        run = self.start()
        self.turn("s-3", "hello there")
        self.assertEqual(self.refusals(run), [])
        self.turn("s-3")
        self.assertIsNotNone(self.autopilot.run_for_session("s-3"))
        self.assertEqual(self.refusals(run), [])
        self.assertEqual(self.log_events("adopt_refused"), [])


if __name__ == "__main__":
    unittest.main()
