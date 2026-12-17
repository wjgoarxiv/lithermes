"""Backlog 9.164: a bound start-work run answers `continue` as start-work, not as lit-plan.

The live order: a lit-plan turn, `/start-work` armed and held, the typed `lit continue` binds the run, a read
chain parks as [B], and the next typed `continue` was answered "Planning-only still holds" because lit-plan was
still recorded as the active mode. These cases drive the registered ``pre_llm_call`` hook in that order.
"""

from __future__ import annotations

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
    "# Plan", "", "## Todos", "- [ ] 1. publish the main branch", "- [ ] 2. check the remote", "",
    "## Final verification wave", "- [x] F1. verify", "",
])
SID = "owner-session"


class _HostCtx(_FakeCtx):
    def inject_message(self, content, role="user", *, session_key=None, origin=None):
        return False


class BoundRunAnswersContinue(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(os.path.realpath(self._tmp.name))
        self.ws = base / "ws"
        (self.ws / "plans").mkdir(parents=True)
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

    def turn(self, text, sid=SID):
        out = self.pkg._pre_llm_call(session_id=sid, user_message=text, platform="tui")
        return str((out or {}).get("context") or "")

    def plan_turn(self):
        context = self.turn("lit plan publish the main branch of this repo")
        record = self.pkg.core._lit_reentry._ACTIVE.get(SID)
        self.assertEqual(record and record["discipline"], "lit-plan", context[:200])
        draft = Path(record["plan"])
        draft.write_text(PLAN, encoding="utf-8")
        return draft.name

    def start_and_bind(self, plan_name):
        self.ctx.command_handlers["start-work"](f"{Path(plan_name).stem} --worktree {self.ws}", session_id=SID)
        bound = self.turn("lit continue")
        self.assertIsNotNone(self.autopilot.run_for_session(SID), "the typed continue word binds the held run")
        return bound

    def park_read_chain(self):
        denied = self.autopilot.guard("terminal", {"command": "git ls-remote origin"}, SID)
        self.assertIsNotNone(denied, "the read chain is parked")

    def test_continue_after_a_parked_turn_is_the_start_work_continuation_and_not_lit_plan(self):
        name = self.plan_turn()
        bound = self.start_and_bind(name)
        self.assertNotIn("Planning-only", bound)
        self.park_read_chain()
        for word in ("continue", "lit continue", "resume"):
            context = self.turn(word)
            self.assertNotIn("Planning-only", context, word)
            self.assertNotIn("lit-plan is already active", context, word)
            self.assertIn(f"The run for {name} is approved and active; go on with row 1.", context, word)

    def test_the_continuation_names_the_next_open_row_after_a_tick(self):
        name = self.plan_turn()
        self.start_and_bind(name)
        (self.ws / "plans" / name).write_text(PLAN.replace("- [ ] 1.", "- [x] 1."), encoding="utf-8")
        self.assertIn("go on with row 2.", self.turn("continue"))

    def test_binding_closes_lit_plan_for_that_plan_so_no_later_turn_speaks_for_it(self):
        name = self.plan_turn()
        self.start_and_bind(name)
        self.assertNotEqual(self.pkg.core._lit_reentry.active_discipline(SID), "lit-plan")
        self.assertNotIn("Planning-only", self.turn("lit continue"))

    def test_a_new_lit_plan_after_the_bind_starts_lit_plan_again(self):
        name = self.plan_turn()
        self.start_and_bind(name)
        context = self.turn("lit plan add a changelog entry")
        self.assertEqual(self.pkg.core._lit_reentry.active_discipline(SID), "lit-plan", context[:200])

    def test_control_without_a_run_continue_after_lit_plan_still_continues_lit_plan(self):
        self.plan_turn()
        context = self.turn("lit continue")
        self.assertIn("Planning-only still holds", context)
        self.assertNotIn("approved and active", context)

    def test_control_lit_plan_after_a_finished_run_starts_lit_plan(self):
        name = self.plan_turn()
        self.start_and_bind(name)
        (self.ws / "plans" / name).write_text(PLAN.replace("- [ ]", "- [x]"), encoding="utf-8")
        self.turn("continue")
        self.turn("lit plan write the release notes")
        self.assertEqual(self.pkg.core._lit_reentry.active_discipline(SID), "lit-plan")

    def test_control_a_paused_run_does_not_claim_it_is_driving(self):
        name = self.plan_turn()
        self.start_and_bind(name)
        self.turn("lit pause")
        self.assertNotIn("approved and active", self.turn("what is left?"))
        # The user's own `continue` or `resume` takes the pause off, so the answer is true when it is given.
        for word in ("continue", "resume"):
            self.turn("lit pause")
            context = self.turn(word)
            self.assertNotIn("Planning-only", context, word)
            run_dir = self.pkg.autopilot.run_for_session(SID)
            self.assertFalse(self.pkg.autopilot.load(run_dir).get("paused"), word)

    def test_control_another_session_gets_no_run_continuation(self):
        name = self.plan_turn()
        self.start_and_bind(name)
        self.assertNotIn("approved and active", self.turn("continue", sid="other-session"))


if __name__ == "__main__":
    unittest.main()
