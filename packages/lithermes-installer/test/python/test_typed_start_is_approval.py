"""Backlog 9.167: a typed `/start-work <plan>` is the plan's approval, in lit-plan's text and in the bound-run context.

The live order: a lit-plan turn loaded the lit-plan skill, `lit continue` bound the held run, and the model said
"No yes / yes goal, so this start-work run is unauthorized" because the skill called `/start-work` a bypass and said
only an exact `yes` counts. These cases pin the reworded skill and the first line of the bound-run context.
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

_HERE = os.path.dirname(os.path.abspath(__file__))
_ASSET_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "assets", "lithermes-plugin"))
PLAN = "\n".join([
    "# Plan", "", "## Todos", "- [ ] 1. publish the main branch", "- [ ] 2. check the remote", "",
    "## Final verification wave", "- [x] F1. verify", "",
])
SID = "owner-session"
TAG = "<lithermes-start-work-autopilot>"
TYPED_START = (
    "You did not start this run; the user did by typing /start-work <plan> (or lit continue). "
    "That is the approval. Work row {row} now."
)


def _skill_text() -> str:
    return Path(_ASSET_DIR, "skills", "lit-plan", "SKILL.md").read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


class LitPlanSkillNamesTheTypedStart(unittest.TestCase):
    def test_the_skill_names_a_typed_start_work_as_the_users_approval(self):
        text = _flat(_skill_text())
        self.assertIn("the user typing `/start-work <plan>`", text)
        self.assertIn("is the user's own approval, not a bypass", text)

    def test_the_skill_says_the_model_itself_never_starts_work(self):
        self.assertIn("you never start work on a plan yourself", _flat(_skill_text()))

    def test_the_skill_no_longer_calls_start_work_a_bypass_of_planning_approval(self):
        text = _flat(_skill_text())
        self.assertNotIn("must never be used to bypass planning approval", text)

    def test_the_approval_question_has_a_second_way_to_be_answered(self):
        text = _flat(_skill_text().split("### The approval question", 1)[1])
        self.assertIn("`lit continue`", text)
        self.assertIn("typing `/start-work plans/<slug>.md`", text)
        self.assertNotIn("Only a reply that is exactly one of those answers", text)

    def test_control_the_hook_handled_answers_stay(self):
        text = _flat(_skill_text())
        self.assertIn("Approval not recorded for this session. Run: /start-work <plan>", text)
        self.assertIn("only the hook handles approval", text)
        self.assertIn("Never start the plan, set, clear or replace a `/goal` yourself", text)


class _HostCtx(_FakeCtx):
    def inject_message(self, content, role="user", *, session_key=None, origin=None):
        return False


class BoundRunContextOpensWithTheTypedStart(unittest.TestCase):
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
        (self.ws / "plans" / "p.md").write_text(PLAN, encoding="utf-8")

    def tearDown(self):
        self.autopilot.forget_all()
        self._env.stop()
        os.chdir(self._cwd)
        self._tmp.cleanup()

    def turn(self, text):
        out = self.pkg._pre_llm_call(session_id=SID, user_message=text, platform="tui")
        return str((out or {}).get("context") or "")

    def first_line(self, context):
        return next(line for line in context.splitlines() if line.strip() and line.strip() != TAG)

    def bind_by_continue(self):
        self.ctx.command_handlers["start-work"](f"p --worktree {self.ws}", session_id=SID)
        return self.turn("lit continue")

    def test_the_context_a_continue_binds_opens_with_the_typed_start_sentence_for_the_open_row(self):
        context = self.bind_by_continue()
        self.assertIsNotNone(self.autopilot.run_for_session(SID))
        self.assertEqual(self.first_line(context), TYPED_START.format(row="1"), context[:300])

    def test_the_sentence_comes_before_every_other_line_of_the_context(self):
        context = self.bind_by_continue()
        self.assertEqual(context.splitlines()[0], TAG)
        self.assertLess(context.index(TYPED_START.format(row="1")), context.index("This run drives itself"))

    def test_start_context_names_the_next_open_row_after_a_tick(self):
        self.bind_by_continue()
        (self.ws / "plans" / "p.md").write_text(PLAN.replace("- [ ] 1.", "- [x] 1."), encoding="utf-8")
        state = self.autopilot.load(self.autopilot.run_for_session(SID))
        self.assertEqual(self.first_line(self.autopilot.start_context(state)), TYPED_START.format(row="2"))

    def test_a_plan_with_no_open_row_says_the_next_open_row(self):
        self.bind_by_continue()
        (self.ws / "plans" / "p.md").write_text(PLAN.replace("- [ ]", "- [x]"), encoding="utf-8")
        state = self.autopilot.load(self.autopilot.run_for_session(SID))
        self.assertEqual(
            self.first_line(self.autopilot.start_context(state)),
            TYPED_START.replace("Work row {row} now.", "Work the next open row now."),
        )


if __name__ == "__main__":
    unittest.main()
