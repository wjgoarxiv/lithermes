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


class RelayedText(NaturalRoutingCase):
    """B2/B3/N-HM3: text relayed from other agents or the host is data; it never routes, plans or suggests."""

    def _context(self, message, session):
        return str((self._hook(message, session=session) or {}).get("context") or "")

    def test_a_relayed_body_with_lit_review_routes_nothing(self):
        for message in (
            '<teammate-message from="lane-1">lit review found 3 issues in the diff</teammate-message>',
            '<cross-session-message from="s-9">lit review the branch</cross-session-message>',
            "<task-notification>lit review is done: 2 findings</task-notification>",
        ):
            with self.subTest(message=message[:40]):
                context = self._context(message, "relay-a")
                self.assertNotIn("LIT IGNITED", context)
                self.assertNotIn("review-work", context)

    def test_b_a_relayed_hatch_ahead_of_the_users_own_keeps_the_users_plan(self):
        message = (
            '<teammate-message from="lane-1">lit +deck +doc make the slides</teammate-message>\n'
            "lit +viz +debug build the results page"
        )
        context = self._context(message, "relay-b")
        plan = next((line for line in context.splitlines() if line.startswith("Skill plan: ")), "")
        self.assertIn("lit-scientific-visualization", plan)
        self.assertIn("debugging", plan)
        self.assertNotIn("lit-pptx", plan)
        self.assertNotIn("lit-docx", plan)

    def test_d_the_users_own_lit_after_a_relayed_block_still_routes(self):
        message = '<cross-session-message from="s-9">lit review the diff</cross-session-message>\nlit plan the release checklist'
        self.assertEqual(self.core.detect_lit_mode(self.core.set_aside_relayed(message)).mode, "lit-plan")
        context = self._context(message, "relay-d")
        self.assertIn("LIT IGNITED · lit-plan", context)

    def test_e_an_unclosed_opening_tag_at_the_start_stays_routable(self):
        message = '<teammate-message from="me">lit review the branch'
        self.assertEqual(self.core.set_aside_relayed(message), message)
        self.assertIn("review-work", self._context(message, "relay-e"))

    def test_f_approval_words_still_see_the_whole_raw_prompt(self):
        from unittest import mock

        message = '<teammate-message from="lane-1">done</teammate-message>\nlit approve'
        with mock.patch.object(self.pkg.autopilot, "prompt_turn", return_value=(False, "")) as prompt_turn:
            self._hook(message, session="relay-f")
        prompt_turn.assert_called_once_with("relay-f", message)

    def test_host_notice_prefixes_are_set_aside_whole(self):
        for prefix in ("[ASYNC DELEGATION COMPLETE]", "[IMPORTANT: Background task done]", "[OUT-OF-BAND note]", "[System: x]"):
            with self.subTest(prefix=prefix):
                self.assertEqual(self.core.set_aside_relayed(f"{prefix} lit review the diff").strip(), "")


SUMMARY = "[CONTEXT COMPACTION — REFERENCE ONLY] Earlier turns were compacted into this summary.\n"
END = "\n\n--- END OF CONTEXT SUMMARY — respond to the message below, not the summary above ---"
PRIOR = "[PRIOR CONTEXT — for reference only; not a new message]\n"
PRIOR_END = "\n\n[END OF PRIOR CONTEXT — COMPACTION SUMMARY BELOW]\n\n"
RESTATED = (
    "[STILL IN PROGRESS — this is the active request, restated after the compaction boundary because it was not "
    "finished yet. Continue it; do not start over.]\n"
)


class CompactionSummary(NaturalRoutingCase):
    """GitHub issue 8: the summary Hermes writes when it compacts a conversation is not the user's prompt."""

    def _context(self, message, session):
        return str((self._hook(message, session=session) or {}).get("context") or "")

    def _assert_no_route(self, message, session):
        """No banner, skill plan or suggestion; the project rules of a first turn may still come along."""
        context = self._context(message, session)
        for word in ("LIT IGNITED", "frontend-ui-ux", "review-work", "Skill plan: ", "lithermes-skill-suggestion"):
            self.assertNotIn(word, context)
        self.assertNotIn(session, self.core._PENDING_DISCIPLINE)

    def test_a_summary_picks_no_route_whatever_words_it_holds(self):
        for number, body in enumerate(("5. BUILD the layout page", "5. BUILD the tool", "the layout page was slow", "lit review the diff")):
            for message in (SUMMARY + body, SUMMARY + body + END, "[CONTEXT SUMMARY]: " + body):
                with self.subTest(message=message[:60], body=body):
                    self.assertTrue(self.core.is_host_notice(message))
                    self.assertEqual(self.core.set_aside_relayed(message).strip(), "")
                    self._assert_no_route(message, f"sum-a{number}")

    def test_the_same_words_typed_by_the_user_still_route(self):
        self.assertIn("frontend-ui-ux", self._context("lit BUILD the layout page", "sum-b1"))
        self.assertIn("frontend-ui-ux", self._context("[CONTEXT] lit build a landing page", "sum-b2"))
        self.assertIn(
            "frontend-ui-ux", self._context("lit build a dashboard UI; the log said [CONTEXT COMPACTION] earlier", "sum-b3")
        )

    def test_the_users_request_after_the_end_marker_decides(self):
        message = SUMMARY + "lit review the diff" + END + "\n\nlit plan the release"
        self.assertFalse(self.core.is_host_notice(message))
        self.assertEqual(self.core.set_aside_relayed(message).strip(), "lit plan the release")
        context = self._context(message, "sum-c1")
        self.assertIn("LIT IGNITED · lit-plan", context)
        self.assertNotIn("review-work", context)

    def test_old_text_kept_in_front_of_a_summary_is_not_a_new_request(self):
        older_carrier = SUMMARY + "older summary" + END + "\n\nlit review the diff"
        for number, old in enumerate(("lit build the layout page", older_carrier)):
            message = PRIOR + old + PRIOR_END + SUMMARY + "BUILD the layout page" + END
            with self.subTest(number=number):
                self.assertTrue(self.core.is_host_notice(message))
                self._assert_no_route(message, f"sum-d{number}")

    def test_a_restated_task_and_relayed_text_after_the_marker_are_not_new_requests(self):
        relayed = '<teammate-message from="lane-1">lit review the branch</teammate-message>'
        for number, tail in enumerate((RESTATED + "lit build the layout page", relayed)):
            with self.subTest(number=number):
                self._assert_no_route(SUMMARY + "x" + END + "\n\n" + tail, f"sum-e{number}")

    def test_the_other_rows_hermes_writes_around_a_compaction_are_set_aside(self):
        for number, prefix in enumerate((
            "[Your active task list was preserved across context compression]",
            "[Planning state preserved across compression]",
            "Cronjob Response: nightly",
            RESTATED.strip(),
        )):
            with self.subTest(prefix=prefix):
                self._assert_no_route(f"{prefix}\n- [ ] lit build the layout page", f"sum-f{number}")

    def test_a_summary_does_not_make_the_session_a_lit_session(self):
        self._context(SUMMARY + "lit review the diff" + END, "sum-i1")
        self.assertFalse(self.core._rules.lit_fired("sum-i1"))
        self._context(SUMMARY + "x" + END + "\n\nlit review the diff", "sum-i2")
        self.assertTrue(self.core._rules.lit_fired("sum-i2"))

    def test_an_approval_word_behind_a_summary_approves_nothing(self):
        from unittest import mock

        message = SUMMARY + "x" + END + "\n\nlit approve"
        with mock.patch.object(self.pkg.autopilot, "prompt_turn", return_value=(False, "")) as prompt_turn:
            self._hook(message, session="sum-g")
        prompt_turn.assert_called_once_with("sum-g", message)

    def test_go_counts_only_as_the_whole_prompt(self):
        from unittest import mock

        relayed = '<teammate-message from="lane-1">done</teammate-message>\ngo'
        with mock.patch.object(self.core._adhd_stack, "go_note", return_value="GO NOTE") as go_note:
            for number, message in enumerate((SUMMARY + "x" + END + "\n\ngo", relayed)):
                with self.subTest(number=number):
                    self.assertNotIn("GO NOTE", self._context(message, f"sum-h{number}"))
            go_note.assert_not_called()
            self.assertIn("GO NOTE", self._context("go", "sum-h9"))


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
