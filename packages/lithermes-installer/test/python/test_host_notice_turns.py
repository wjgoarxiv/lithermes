"""Host-injected notices (async delegation results) are not user prompts: they never pick a route.

Live: an ultra-brainstorm run closed under `LIT IGNITED · frontend-ui-ux` because a batch result
that mentioned signs and windows arrived as a user-role message and was routed like a prompt.
"""

from __future__ import annotations

import unittest

try:
    from .natural_routing_test_support import NaturalRoutingCase
except ImportError:
    from natural_routing_test_support import NaturalRoutingCase

NOTICE = (
    "[ASYNC DELEGATION BATCH COMPLETE — deleg_5f687687] A background fan-out unit you dispatched earlier "
    "— 10 subagent(s) — has finished; its consolidated results are below.\n"
    '{"ideas": [{"title": "Still Warm", "how": "build a landing page and a dashboard UI with a hero design"}]}'
)


class HostNoticeTurns(NaturalRoutingCase):
    def test_a_delegation_result_never_routes_or_changes_the_mark(self):
        first = self._hook("ultra-brainstorm names for a bakery", session="notice-1")
        self.assertIn('mode="ultra-brainstorm"', first["context"])
        for notice in (NOTICE, NOTICE.replace("BATCH COMPLETE", "COMPLETE"), "[ASYNC DELEGATION TASK FAILED — d, task 1/3] x"):
            result = self._hook(notice, session="notice-1")
            self.assertFalse((result or {}).get("context"), notice[:40])
        self.assertNotEqual(self.core._PENDING_DISCIPLINE.get("notice-1"), "frontend-ui-ux")

    def test_a_user_prompt_that_quotes_the_prefix_mid_text_still_routes(self):
        result = self._hook("lit build a dashboard UI; the log said [ASYNC DELEGATION COMPLETE] earlier", session="notice-2")
        self.assertIn("frontend-ui-ux", result["context"])


class PlannedSkillTurnEnd(NaturalRoutingCase):
    """A3/B5: a planned skill is loaded or skipped with a reason before the turn ends.

    Hermes has no Stop hook that continues a turn: a code-editing turn is held once through
    pre_verify, and any other turn makes the next prompt carry one line naming the missing skills.
    """

    RISKY = "lit redesign the dashboard layout"  # litwork → lit-crucible (core) → frontend-ui-ux (moved)

    def _end(self, session, reply="Done, the layout is redesigned.", platform="cli"):
        self.pkg._post_llm_call(session_id=session, platform=platform, user_message="x", assistant_response=reply)

    def _load(self, session, name):
        self.pkg._post_tool_call(
            session_id=session, tool_name="skill_view", args={"name": name}, result="{}", status="ok"
        )

    def _next(self, session, message="thanks"):
        return str((self._hook(message, session=session) or {}).get("context") or "")

    def _install(self, skill):
        from pathlib import Path

        folder = Path(self.isolated_root.name) / "home" / "skills" / skill
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(f"---\nname: {skill}\n---\n", encoding="utf-8")

    def test_a_planned_skill_neither_loaded_nor_skipped_is_named_on_the_next_prompt(self):
        self._hook(self.RISKY, session="plan-1")
        self._end("plan-1")
        context = self._next("plan-1")
        self.assertIn("lit-crucible", context)
        self.assertIn("neither loaded nor skipped", context)
        self.assertIn("`SKIP <skill>: <reason>`", context)
        # A moved skill that is not installed is never owed.
        self.assertNotIn("frontend-ui-ux was planned", context)

    def test_the_check_runs_once_and_never_loops(self):
        self._hook(self.RISKY, session="plan-2")
        self._end("plan-2")
        self.assertIn("neither loaded nor skipped", self._next("plan-2"))
        self._end("plan-2")
        self.assertNotIn("neither loaded nor skipped", self._next("plan-2"))

    def test_a_load_through_skill_view_clears_it(self):
        self._hook(self.RISKY, session="plan-3")
        self._load("plan-3", "lithermes:lit-crucible")
        self._end("plan-3")
        self.assertNotIn("neither loaded nor skipped", self._next("plan-3"))

    def test_a_skip_line_with_a_reason_clears_it(self):
        self._hook(self.RISKY, session="plan-4")
        self._end("plan-4", "The layout is redone.\n- SKIP lit-crucible: the change is cosmetic, no design risk")
        self.assertNotIn("neither loaded nor skipped", self._next("plan-4"))

    def test_the_stub_does_not_count_as_the_moved_skill(self):
        self._install("lit-pptx")
        self._hook("lit make a 10-slide deck about the launch", session="plan-5")
        self._load("plan-5", "lithermes:lit-pptx")
        self._end("plan-5")
        context = self._next("plan-5")
        self.assertIn("lit-pptx", context)
        self.assertIn('skill_view("lit-pptx")', context)
        self._hook("lit make a 10-slide deck about the launch", session="plan-5b")
        self._load("plan-5b", "lit-pptx")
        self._end("plan-5b")
        self.assertNotIn("neither loaded nor skipped", self._next("plan-5b"))

    def test_a_reply_that_ends_on_a_question_passes_and_the_plan_carries_over(self):
        self._hook(self.RISKY, session="plan-6")
        self._end("plan-6", "Which screens should the new layout cover?")
        self.assertNotIn("neither loaded nor skipped", self._next("plan-6", "the settings and billing screens"))
        self._end("plan-6")
        self.assertIn("lit-crucible", self._next("plan-6"))

    def test_a_code_editing_turn_is_held_once_through_pre_verify(self):
        self._hook(self.RISKY, session="plan-7")
        held = self.pkg._pre_verify(session_id="plan-7", platform="cli", final_response="Done.", changed_paths=["a.py"])
        self.assertIsInstance(held, dict)
        self.assertEqual(held["action"], "continue")
        self.assertIn("lit-crucible", held["message"])
        self.assertIsNone(self.pkg._pre_verify(session_id="plan-7", platform="cli", final_response="Done.", changed_paths=["a.py"]))
        self._end("plan-7")
        self.assertNotIn("neither loaded nor skipped", self._next("plan-7"))

    def test_the_litgoal_hold_comes_first(self):
        from unittest import mock

        self._hook(self.RISKY, session="plan-8")
        goal_hold = {"action": "continue", "message": "litgoal gate is closed"}
        with mock.patch.object(self.pkg.litgoal_hook, "hold_finish", return_value=goal_hold):
            self.assertIs(self.pkg._pre_verify(session_id="plan-8", platform="cli", final_response="Done."), goal_hold)
        held = self.pkg._pre_verify(session_id="plan-8", platform="cli", final_response="Done.")
        self.assertIn("lit-crucible", held["message"])

    def test_delegate_children_cron_and_start_work_runs_are_skipped(self):
        from pathlib import Path
        from unittest import mock

        self._hook(self.RISKY, session="plan-9")
        self._end("plan-9", platform="subagent")
        self._end("plan-9", platform="cron")
        with mock.patch.object(self.pkg.autopilot, "run_for_session", return_value=Path(self.isolated_root.name) / "run"):
            self.assertIsNone(self.pkg._pre_verify(session_id="plan-9", platform="cli", final_response="Done."))
            self._end("plan-9")
        self.assertNotIn("neither loaded nor skipped", self._next("plan-9"))


if __name__ == "__main__":
    unittest.main()
