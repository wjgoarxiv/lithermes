"""lit-crucible's three jobs on Hermes: the packet before a plan, a premortem of a plan, a check of a run under way.

The route reads the plan files, this session's start-work run and the plan waiting for a `yes`; it never
guesses. A premortem or a mid-run check is no lit-plan turn: nothing is remembered for the session, no plan
file is asked for, and the running start-work run stays bound. The start-work autopilot offers the check once
per row, with the second nudge for a row that did not move.
"""

from __future__ import annotations

import os
import re
import unittest
from pathlib import Path

try:
    from .test_start_work_autopilot import AutopilotCase, plan_text
except ImportError:
    from test_start_work_autopilot import AutopilotCase, plan_text

import autopilot  # noqa: E402
import core  # noqa: E402
import crucible_mode  # noqa: E402
import goal_pipeline  # noqa: E402
import lit_reentry  # noqa: E402

_ASSET_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "lithermes-plugin"))
PREMORTEM = re.compile(r"Crucible mode: plan premortem \(plans/p\.md, 0 ticked and 2 open task row\(s\)\)\.")
OFFER = re.compile(r'skill_view\("lithermes:lit-crucible"\)[^\n]*mid-run check|mid-run check[^\n]*skill_view\("lithermes:lit-crucible"\)')


def skill(name: str, *parts: str) -> str:
    return Path(_ASSET_DIR, "skills", name, *parts).read_text(encoding="utf-8")


class CrucibleModes(AutopilotCase):
    def setUp(self):
        super().setUp()
        lit_reentry.forget("crucible-s")

    def say(self, prompt: str, session: str = "crucible-s", where=None) -> str:
        previous = os.getcwd()
        os.chdir(where or self.ws)
        try:
            out = core.pre_llm_call(session_id=session, user_message=prompt, workspace=str(where or self.ws))
        finally:
            os.chdir(previous)
        return (out or {}).get("context", "")

    def plan_files(self):
        return sorted(path.name for path in (self.ws / "plans").glob("*.md"))

    def test_lit_crucible_is_a_route_word_after_lit(self):
        for prompt in ("lit crucible", "lit crucible plans/p.md", "lit-crucible", "lit lit-crucible"):
            self.assertEqual(core.detect_lit_mode(prompt).mode, "lit-crucible", prompt)

    def test_a_file_or_folder_called_crucible_is_no_route_word(self):
        for prompt in ("lit crucible.test.ts is failing", "lit crucible/ folder cleanup", "lit crucibles"):
            self.assertNotEqual(core.detect_lit_mode(prompt).mode, "lit-crucible", prompt)
        self.assertEqual(core.detect_lit_mode("lit crucible. Then plan").mode, "lit-crucible")

    def test_no_plan_keeps_the_pre_planning_packet(self):
        (self.ws / "plans" / "p.md").unlink()
        context = self.say("lit crucible")
        self.assertIn("planning-only", context.lower())
        self.assertIn("READY FOR /lit-plan", context)
        self.assertNotIn("Crucible mode:", context)

    def test_a_brief_of_its_own_gets_the_packet_even_beside_an_open_plan(self):
        for prompt in (
            "lit crucible a new billing export for the admin page",
            "lit-crucible this release",
            "lit crucible plan a wedding",
            "lit crucible 결제 내보내기 기능 새로 만들기",
        ):
            context = self.say(prompt, session=f"packet-{abs(hash(prompt))}")
            self.assertNotIn("Crucible mode:", context, prompt)
            self.assertIn("READY FOR /lit-plan", context, prompt)

    def test_a_plan_with_no_ticked_row_gets_a_premortem_and_asks_for_no_plan_file(self):
        for prompt in ("lit crucible", "lit-crucible", "lit crucible the plan", "lit crucible 이 계획 점검해줘", "lit crucible premortem", "lit crucible mid-run check"):
            context = self.say(prompt)
            self.assertRegex(context, PREMORTEM, prompt)
            self.assertIn("references/premortem.md", context, prompt)
            self.assertNotIn("READY FOR /lit-plan", context, prompt)
            self.assertNotIn("Durable plan:", context, prompt)
            self.assertEqual(self.plan_files(), ["p.md"], prompt)
            self.assertEqual(lit_reentry.active_discipline("crucible-s"), "", "nothing is remembered for the session")
            self.assertIsNone(lit_reentry.fill_hold("crucible-s"), "no gate asks for a plan file")

    def test_ticked_rows_make_it_a_mid_run_check(self):
        self.write_plan(plan_text(["- [x] 1. first row", "- [ ] 2. second row"]))
        context = self.say("lit crucible")
        self.assertIn("Crucible mode: mid-run check (plans/p.md, 1 ticked and 1 open task row(s)).", context)
        self.assertIn("references/premortem.md", context)

    def test_a_short_checklist_counts_as_a_plan_the_way_start_work_reads_it(self):
        (self.ws / "plans" / "p.md").unlink()
        (self.ws / "plans" / "short.md").write_text("# Short\n\n## Todos\n- [ ] 1. First\n- [ ] 2. Second\n", encoding="utf-8")
        self.assertIn("plan premortem (plans/short.md, 0 ticked and 2 open", self.say("lit crucible"))

    def test_several_open_plans_ask_one_question_and_a_path_in_the_prompt_wins(self):
        (self.ws / "plans" / "q.md").write_text(plan_text(["- [x] 1. one", "- [ ] 2. two"]), encoding="utf-8")
        asked = self.say("lit crucible")
        self.assertRegex(asked, r"Crucible mode: undecided\. Several plans are open \((?=.*plans/p\.md)(?=.*plans/q\.md)[^)]*\); ask which one in one question and stop\.")
        self.assertRegex(self.say("lit crucible plans/p.md"), PREMORTEM)
        self.assertIn("mid-run check (plans/q.md, 1 ticked and 1 open", self.say("lit crucible plans/q.md before we go on"))
        self.assertEqual(lit_reentry.active_discipline("crucible-s"), "")
        for index, prompt in enumerate(("lit crucible plans/gone.md", "lit crucible ../outside/plans/p.md")):
            context = self.say(prompt, session=f"gone-{index}")
            self.assertIn("Crucible mode: not found.", context, prompt)
            self.assertNotIn("READY FOR /lit-plan", context, prompt)
            self.assertNotIn("Durable plan:", context, prompt)
            self.assertNotIn("plan premortem (plans/p.md", context, prompt)
        self.assertEqual(self.plan_files(), ["p.md", "q.md"])

    def test_a_plan_path_counts_however_people_write_it(self):
        (self.ws / "plans" / "q.md").write_text(plan_text(["- [x] 1. one", "- [ ] 2. two"]), encoding="utf-8")
        (self.ws / "src" / "deep").mkdir(exist_ok=True)
        absolute = str(self.ws / "plans" / "p.md")
        forms = (
            "lit crucible `plans/p.md`", "lit crucible @plans/p.md", "lit crucible [plans/p.md]", "lit crucible **plans/p.md**",
            f"lit crucible {absolute}", "lit crucible plans/p.md를 점검해줘", "lit crucible (plans/p.md).", "lit crucible ./plans/p.md",
        )
        for index, prompt in enumerate(forms):
            self.assertRegex(self.say(prompt, session=f"form-{index}"), PREMORTEM, prompt)
        for index, prompt in enumerate(("lit crucible ../plans/p.md", f"lit crucible {absolute}")):
            context = self.say(prompt, session=f"sub-{index}", where=self.ws / "src")
            self.assertIn("plan premortem (../plans/p.md, 0 ticked and 2 open", context, prompt)
        self.assertIn("mid-run check (plans/q.md,", self.say("lit crucible plans/q.md를 봐줘", session="ko-q"))

    def test_a_named_plan_that_cannot_be_read_is_not_found_not_swapped_for_another(self):
        (self.ws / "plans" / "empty.md").write_text("# nothing here\n", encoding="utf-8")
        outside = self.outside / "plans"
        outside.mkdir()
        (outside / "p.md").write_text(plan_text(["- [ ] 1. a"]), encoding="utf-8")
        for index, prompt in enumerate(("lit crucible plans/empty.md", "lit crucible plans/missing.md", f"lit crucible {outside / 'p.md'}")):
            context = self.say(prompt, session=f"nf-{index}")
            self.assertIn("Crucible mode: not found.", context, prompt)
            self.assertNotIn("Crucible mode: plan premortem", context, prompt)
            self.assertNotIn("Durable plan:", context, prompt)

    def test_a_brief_that_names_a_plan_file_not_written_yet_is_still_a_brief(self):
        for index, prompt in enumerate((
            "lit crucible a billing export, to be planned in plans/billing.md", "lit crucible 결제 내보내기 기능을 `plans/billing.md`에 계획하기",
        )):
            context = self.say(prompt, session=f"new-{index}")
            self.assertNotIn("Crucible mode:", context, prompt)
            self.assertIn("READY FOR /lit-plan", context, prompt)
        for index, prompt in enumerate((
            "lit crucible plans/gone.md를 점검해줘", "lit crucible **plans/gone.md**", "lit crucible @plans/gone.md now", "lit crucible `plans/gone.md`",
            "lit crucible [plans/gone.md].",
        )):
            self.assertIn("Crucible mode: not found.", self.say(prompt, session=f"gone-form-{index}"), prompt)

    def test_a_plan_typed_with_a_label_in_front_is_found(self):
        self.assertRegex(self.say("lit crucible plan:plans/p.md"), PREMORTEM)

    def test_not_found_holds_in_every_spelling_when_only_pointing_words_surround_the_path(self):
        for index, prompt in enumerate((
            "lit crucible `plans/no.md`", 'lit crucible "plans/no.md"', "lit crucible 'plans/no.md'", "lit crucible <plans/no.md>",
            "lit crucible [plans/no.md]", "lit crucible **plans/no.md**", "lit crucible @plans/no.md",
            "lit crucible premortem of plans/no.md", "lit crucible check plans/no.md for risks", "lit crucible `plans/no.md`를 점검해줘",
        )):
            context = self.say(prompt, session=f"spell-{index}")
            self.assertIn("Crucible mode: not found.", context, prompt)
            self.assertNotIn("READY FOR /lit-plan", context, prompt)

    def test_a_check_word_inside_a_brief_of_its_own_is_still_a_brief(self):
        for index, prompt in enumerate((
            "lit crucible a daily check-in feature for the mobile app", "lit crucible premortem for a new billing export",
            "lit crucible mid-run retries for the importer",
        )):
            context = self.say(prompt, session=f"brief-{index}")
            self.assertNotIn("Crucible mode:", context, prompt)
            self.assertIn("READY FOR /lit-plan", context, prompt)

    def test_a_judging_turn_leaves_nothing_for_a_later_plan_or_continue_to_trip_over(self):
        self.say("lit crucible")
        self.say("lit crucible plans/p.md")
        self.assertEqual(lit_reentry.active_discipline("crucible-s"), "")
        self.assertEqual(core._adhd_stack.active_skill(self.ws, "crucible-s"), "")
        self.assertNotIn("lithermes-lit-continue", self.say("lit continue"))
        self.assertIn("Durable plan:", self.say("lit plan a search page"))

    def test_an_older_lit_plan_template_hold_never_blocks_a_judging_turn(self):
        self.say("lit plan a search page")
        lit_reentry.note_unfilled_plan("crucible-s", "Q1. Which database?")
        (self.ws / "plans" / "zz-copy.md").write_text(plan_text(["- [ ] 1. a"]), encoding="utf-8")
        for prompt in ("lit crucible plans/p.md", "lit crucible", "lit crucible plans/zz.md"):
            self.say(prompt)
            self.assertIsNone(lit_reentry.fill_hold("crucible-s", "Here is my verdict."), prompt)
            self.assertEqual(lit_reentry.take_fill_notice("crucible-s"), "", prompt)
            lit_reentry.note_unfilled_plan("crucible-s", "Here is my verdict.")
            # A plain answer ("which plan?", "apply") still belongs to the judging.
            self.say("plans/p.md")
            self.assertIsNone(lit_reentry.fill_hold("crucible-s", "Here is my verdict."), prompt)
        # The next `lit` prompt that judges nothing lifts the pause; the older gate is still armed for its plan.
        self.say("lit continue")
        self.assertIsNotNone(lit_reentry.fill_hold("crucible-s", "ok"))

    def test_the_plan_waiting_for_a_yes_is_chosen_before_the_other_open_plans(self):
        (self.ws / "plans" / "q.md").write_text(plan_text(["- [ ] 1. one", "- [ ] 2. two"]), encoding="utf-8")
        goal_pipeline.propose(self.ws, "plans/q.md")
        goal_pipeline.bind_consent(self.ws, "crucible-s", since=0.0)
        self.assertIn("plan premortem (plans/q.md,", self.say("lit crucible"))
        self.assertIn("Crucible mode: undecided.", self.say("lit crucible", session="another-session"))

    def test_a_repeat_names_the_plan_again_and_a_later_lit_plan_keeps_its_full_contract(self):
        self.assertRegex(self.say("lit crucible"), PREMORTEM)
        self.assertRegex(self.say("lit crucible"), PREMORTEM)
        planned = self.say("lit plan a search page")
        self.assertIn("Durable plan:", planned)
        self.assertNotIn("Crucible mode:", planned)

    def test_the_active_run_is_judged_and_stays_bound_with_its_record_untouched(self):
        self.start()
        lit_reentry.remember(self.sid, "litwork")
        context = self.say("lit crucible", session=self.sid)
        self.assertIn("mid-run check (plans/p.md, 0 ticked and 2 open task row(s), run active in this session).", context)
        self.assertEqual(lit_reentry.active_discipline(self.sid), "litwork", "the running frame stays on top")
        self.assertIsNotNone(autopilot.run_for_session(self.sid))
        self.assertEqual(self.state()["status"], "active")
        self.assertEqual(self.plan_files(), ["p.md"])

    def test_the_context_carries_no_packet_lines_and_the_mode_contract_forbids_writes(self):
        context = self.say("lit crucible")
        self.assertIn("Until the verdict is given, change no product file, write no new plan, start no work", context)
        self.assertIn("followed by the work, in the same turn", context)
        for packet_only in ("Surviving insights for /lit-plan", "Rejected approaches", "Cross-review"):
            self.assertNotIn(packet_only, context)


class PointingOrBrief(unittest.TestCase):
    def test_questions_and_review_words_about_the_plan_or_run_still_point(self):
        for words in (
            "check the plan for risks", "is this plan any good?", "how is the run going?", "review the plan", "is it ok to continue?",
            "문제없어?", "진행 상황이 어때요?", "이 계획 괜찮을까요?", "위험 없는지 확인해주세요", "이 계획 괜찮아?", "진행 상황 점검해줘", "현재 계획 검토해줘", "이 계획 문제점 있는지 봐줘", "이대로 시작해도 돼?",
        ):
            self.assertTrue(crucible_mode.points_at_plan(words), words)

    def test_a_long_prompt_without_spaces_is_judged_in_linear_time(self):
        import time
        blob = "lit crucible " + "QUJD" * 50000
        started = time.perf_counter()
        crucible_mode.judge(blob[13:], Path("/nonexistent-workspace"), "s", blob)
        self.assertLess(time.perf_counter() - started, 0.1)
        started = time.perf_counter()
        self.assertEqual(crucible_mode._PLAN_PATH.search(blob[:crucible_mode.MAX_SCAN]), None)
        self.assertLess(time.perf_counter() - started, 0.1)

    def test_a_pointer_is_told_from_a_brief(self):
        for words in ("", "the plan", "this run", "the approved plan please", "premortem", "mid-run check", "premortem of the plan", "지금 작업 점검", "이 계획 점검해줘", "중간 점검"):
            self.assertTrue(crucible_mode.points_at_plan(words), words)
        for words in ("상태관리 위험 점검", "문제은행 리스크 검토해줘", "리뷰기능 문제점 찾아줘", "시작페이지 리스크 검토해줘", "리뷰사이트 문제점 찾아줘", "도서 리뷰 문제점 찾아줘", "맞춤 추천 리스크 검토", "a theme", "plan a wedding", "run the tests nightly on a new server", "작업 관리 앱 만들기", "a new billing export for the admin page", "premortem for a new billing export", "plan a wedding", "this release",
            "should we split billing", "mid-run retries for the importer", "결제 내보내기 기능 새로 만들기", "hotel check-in flow redesign",
            "review workflow for new hires", "a risk dashboard", "a daily check-in feature for the mobile app", "check-in"):
            self.assertFalse(crucible_mode.points_at_plan(words), words)


class StuckRowOffer(AutopilotCase):
    def nudge(self) -> str:
        self.end()
        return self.state()["pending_nudge"]

    def test_the_second_nudge_for_an_unchanged_row_offers_the_check_once(self):
        self.start()
        first = self.nudge()
        self.assertNotIn("lit-crucible", first, "not at a new run's first nudge")
        second = self.nudge()
        self.assertRegex(second, OFFER)
        self.assertIn("No row changed since the last stop", second)
        self.assertEqual(self.state()["crucible_offered"], ["1"])
        self.assertNotRegex(self.end(), r"lit-crucible", "the third stop wraps up and offers nothing")

    def test_a_row_is_offered_once_even_when_the_state_around_it_changes(self):
        self.start()
        self.nudge()
        self.assertRegex(self.nudge(), OFFER)
        self.term("npm run x")
        self.assertNotRegex(self.nudge(), OFFER, "first nudge of a new state")
        self.assertNotRegex(self.nudge(), OFFER, "never twice for row 1")

    def test_a_reworded_row_or_an_earlier_offered_row_is_not_offered_again(self):
        self.start()
        self.nudge()
        self.assertRegex(self.nudge(), OFFER)
        self.write_plan(plan_text(["- [ ] 1. first row, now reworded after a FIX", "- [ ] 2. second row"]))
        self.term("npm run y")
        self.assertNotRegex(self.nudge(), OFFER)
        self.assertNotRegex(self.nudge(), OFFER, "same row number, new title")
        self.write_plan(plan_text(["- [x] 1. first row", "- [ ] 2. second row"]))
        self.nudge()
        self.assertRegex(self.nudge(), OFFER)
        self.assertEqual(self.state()["crucible_offered"], ["1", "2"])
        self.write_plan(plan_text(["- [ ] 1. first row", "- [x] 2. second row"]))
        self.nudge()
        self.assertNotRegex(self.nudge(), OFFER, "row 1 was offered before, though row 2 was offered after it")

    def test_a_new_row_gets_its_own_offer_and_ticking_rows_stays_silent(self):
        rows = ["- [ ] 1. first row", "- [ ] 2. second row", "- [ ] 3. third row"]
        self.write_plan(plan_text(rows))
        self.start()
        for done in (0, 1, 2):
            self.write_plan(plan_text([f"- [{'x' if i < done else ' '}] {i + 1}. row" for i in range(3)]))
            self.assertNotRegex(self.nudge(), OFFER, f"a row was ticked: {done} done")
        self.write_plan(plan_text(["- [x] 1. row", "- [x] 2. row", "- [ ] 3. third row"]))
        self.assertRegex(self.nudge(), OFFER)
        self.assertEqual(self.state()["crucible_offered"], ["3"])

    def test_the_hold_that_keeps_an_editing_turn_going_offers_it_the_same_way(self):
        self.start()
        self.assertNotRegex(autopilot.verify_hold(self.sid)["message"], OFFER)
        self.assertRegex(autopilot.verify_hold(self.sid)["message"], OFFER)

    def test_the_offer_names_the_skill_to_load_not_a_command_to_type(self):
        self.start()
        self.nudge()
        second = self.nudge()
        self.assertIn('skill_view("lithermes:lit-crucible")', second)
        self.assertNotIn("`lit crucible`", second)

    def test_the_continuation_without_a_stuck_row_has_no_offer(self):
        self.assertNotIn("lit-crucible", autopilot._continuation({"plan": "p.md"}, None, True))


class CrucibleText(unittest.TestCase):
    def test_the_skill_names_three_modes_and_points_at_its_reference(self):
        body = skill("lit-crucible", "SKILL.md")
        for text in (
            r"Nothing to judge, or the prompt carries a brief of its own",
            r"A plan with no ticked row",
            r"A run under way, or a plan with ticked rows",
            r"references/premortem\.md",
            r"first line of the reply",
        ):
            self.assertRegex(body, text)
        self.assertIn('description: "lit-crucible: Adversarial Hermes-native planning before implementation', body)

    def test_the_reference_holds_the_outputs_and_the_rules_that_keep_the_judge_fair(self):
        text = skill("lit-crucible", "references", "premortem.md")
        for pattern in (
            r"at most 25 lines",
            r"Nothing serious found",
            r"Keep a cause only if it points at a plan row, a file or a command",
            r"`delegate_task` child",
            r"reads files and lists folders and nothing else",
            r"Do not hand it your summary",
            r"`CONTINUE`",
            r"`FIX`",
            r"`STOP`",
            r"`BLOCKED: <the decision>`",
            r"ask the user first",
            r"the session judged\s+itself",
            r"never\s+ticks a row",
        ):
            self.assertRegex(text, pattern)

    def test_lit_plan_and_start_work_offer_it(self):
        self.assertRegex(
            skill("lit-plan", "SKILL.md"),
            r"eight or more rows, or a push, publish, migration or delete row[\s\S]{0,120}`lit crucible plans/<slug>\.md`",
        )
        self.assertRegex(
            skill("start-work", "SKILL.md"),
            r'skill_view\("lithermes:lit-crucible"\)[\s\S]{0,200}hard to undo[\s\S]{0,80}fact the plan relied on proves wrong',
        )
        self.assertNotIn("`lit crucible`", skill("start-work", "SKILL.md"))

    def test_the_reference_tells_a_driving_run_what_stop_and_continue_mean(self):
        text = skill("lit-crucible", "references", "premortem.md")
        for pattern in (
            r"may close by itself when no other row is open",
            r"final report",
            r"indented `BLOCKED: <the decision>` line under the row instead of ending the turn to ask",
            r"`yes` starts the plan as it is now",
            r"`apply 1 and 2`",
            r"only while this session's run is active",
            r"indented `BLOCKED: <the decision>` line",
            r"indented `Changed mid-run: <why>` line",
            r"column zero",
            r"report and start nothing",
        ):
            self.assertRegex(text, pattern)


if __name__ == "__main__":
    unittest.main()
