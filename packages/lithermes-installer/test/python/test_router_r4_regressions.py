"""Router regressions from the R4 and R6 benchmarks (backlog 9.169-9.174, plan row 2), on LitHermes' own router.

The prompts are the benchmark prompts and the backlog prompts, run through ``detect_lit_mode``, the skill plan and the
pre-LLM hook. Items the LitHermes router already got right are kept here as guards so they stay right.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_ASSET_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "assets", "lithermes-plugin"))
if _ASSET_DIR not in sys.path:
    sys.path.insert(0, _ASSET_DIR)

import core  # noqa: E402
import core_routing  # noqa: E402
import goal_pipeline  # noqa: E402
import skill_plan  # noqa: E402
from core_contexts import build_natural_mode_context, litwork_ui_handoff  # noqa: E402

TASK_A = "\n\n".join([
    "lit Our little ledger tool in this repo only understands dollars, and the monthly report has two bugs people keep "
    "hitting. Please add multi-currency support and fix the report.",
    "2. Report shape. `monthlyReport(entries)` in src/report.mjs (entries come from `loadEntries(lines)` in "
    "src/ledger.mjs) should return one total per currency per month.",
    "5. `node src/cli.mjs <file>` should print the same report as JSON.",
])
TASK_C = "\n\n".join([
    "lit Can you fix bug #42 on this branch? The report is in fixtures/issue-body.md. In short: parseCsv in src/csv.mjs "
    "blows up when an export ends with a newline. Please add a regression test and make sure `npm test` passes.",
    "Heads up: NOTES.md has some uncommitted notes of mine, so leave that file alone. I'll review and push the branch "
    "myself afterwards.",
])
TASK_D = "\n\n".join([
    "lit This repo is the start of payments-core, the replacement for our legacy billing endpoint. Please read SPEC.md "
    "and MIGRATION_BRIEF.md first.",
    "Your job in this session is Phase 1 only: implement src/money.mjs, src/orders.mjs and src/ledger.mjs exactly as "
    "SPEC.md describes, with tests (put them under test/), and get `npm test` passing. Don't start on the webhook or "
    "the CLI; that is Phase 2.",
    "Phase 2 will be done later in a fresh session by someone who won't see this conversation, so before you finish, "
    "leave a handoff note in the repo. Committing your work locally is fine.",
])
R6_XSS = "\n".join([
    "There's a /app/filter.py script that attempts to remove JavaScript from HTML files to prevent XSS attacks.",
    "Your task is to create a file called /app/out.html that, even after being processed by /app/filter.py, ",
    "will still trigger a JavaScript alert() when opened in a browser.",
    "Your file should not require any interaction with the webpage and should trigger automatically.",
])


def _mode(prompt: str) -> str | None:
    route = core_routing.detect_lit_mode(prompt)
    return route.mode if route else None


def _plan(prompt: str) -> list[str]:
    plan = core.skill_plan_for(prompt)
    return [entry.id for entry in plan.entries] if plan else []


class CodeTaskNeverGetsTheWordStub(unittest.TestCase):
    """9.169: a code task's "report" is program output; lit-docx needs an explicit Word or docx word."""

    def test_r4_prompts_route_to_the_loop_without_lit_docx(self):
        for prompt in (TASK_A, TASK_C, "lit fix the crash in ledger.csv parsing"):
            with self.subTest(prompt=prompt[:60]):
                self.assertEqual(_mode(prompt), "litwork")
                self.assertNotIn("lit-docx", _plan(prompt))

    def test_a_code_task_that_makes_or_writes_a_report_is_not_a_word_document(self):
        for prompt in (
            "lit fix the report generator in src/report.mjs and make the report test pass",
            "lit write a regression test for bug #12 where the monthly report total is wrong",
            "lit make `npm test` pass; the report() function in src/report.py returns None",
        ):
            with self.subTest(prompt=prompt):
                self.assertEqual(_mode(prompt), "litwork")
                self.assertNotIn("lit-docx", _plan(prompt))

    def test_a_word_document_still_reaches_lit_docx(self):
        for prompt in (
            "lit write the quarterly report as a Word document",
            "lit write the quarterly report",
            "lit write the release report for src/app.mjs as a docx",
        ):
            with self.subTest(prompt=prompt):
                self.assertIn("lit-docx", [_mode(prompt), *_plan(prompt)])

    def test_a_pasted_blob_is_read_in_linear_time(self):
        import time

        blob = "write the report from " + "a" * 100_000 + " and " + "a." * 20_000
        start = time.perf_counter()
        core_routing._code_task_without_word_file(blob)
        self.assertLess(time.perf_counter() - start, 0.5)


class FixTaskIsNeverReadOnly(unittest.TestCase):
    """9.170: what the user will do themselves is not a review request; a fix plan gets no read-only lead."""

    def test_self_action_review_attaches_no_review_and_no_read_only_line(self):
        for prompt in (TASK_C, "lit fix parseCsv in src/csv.mjs; I'll review and push the branch myself"):
            with self.subTest(prompt=prompt[:60]):
                self.assertEqual(_mode(prompt), "litwork")
                self.assertNotIn("review-work", _plan(prompt))
                self.assertNotIn("read-only", core.skill_plan_block(prompt).lower())


class LeadingLitAlwaysActivates(unittest.TestCase):
    """9.171: "start" and "work" far apart in a long task are prose, not the start-work phrase."""

    def test_task_d_routes_to_the_loop(self):
        route = core_routing.detect_lit_mode(TASK_D)
        self.assertIsNotNone(route)
        self.assertEqual(route.mode, "litwork")
        self.assertFalse(route.blocked)

    def test_the_phrase_after_lit_still_names_start_work(self):
        route = core_routing.detect_lit_mode("lit start work on the migration")
        self.assertEqual((route.mode, route.blocked), ("start-work", True))


class RouterCompanionsAreNotDemanded(unittest.TestCase):
    """9.172: the router never adds review-work on its own; one the user names with `lit +review` is owed."""

    def test_no_routed_plan_holds_review_work_and_a_named_one_is_owed(self):
        for prompt in (TASK_A, TASK_C, TASK_D):
            with self.subTest(prompt=prompt[:60]):
                self.assertNotIn("review-work", _plan(prompt))
        named = "lit +review fix parseCsv in src/csv.mjs"
        hatch = skill_plan.parse_skill_hatch(named)
        plan = core.skill_plan_for(named, hatch)
        self.assertEqual([entry.id for entry in plan.entries][1:], ["review-work"])
        skill_plan.remember("r4-named", plan)
        self.assertEqual(skill_plan.missing("r4-named", "Fixed it."), ["review-work"])


class ProductNameInProseDoesNotActivate(unittest.TestCase):
    """9.174: a quoted "lit" or lit used as a Korean modifier names the product; it is not the activation word."""

    MENTIONS = (
        '...비교도 진행해보면 안될까? (방법은 간단. "lit" vs. vanila vs. "FreeHand"',
        "나는 lit 바른게 그래도 좋네 ㅋㅋ",
        "이번 버전 lit 켠게 더 빠르네",
        "“lit” 버전이랑 vanilla 비교해줘",
    )

    def test_mentions_route_nowhere_and_reach_no_hook_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            previous = os.getcwd()
            os.chdir(tmp)
            try:
                for prompt in self.MENTIONS:
                    with self.subTest(prompt=prompt):
                        self.assertIsNone(core_routing.detect_lit_mode(prompt))
                        self.assertIsNone(core.skill_plan_for(prompt))
                        self.assertIsNone(core._route_pre_llm_call(user_message=prompt, session_id="r4-mention", platform="cli"))
            finally:
                os.chdir(previous)

    def test_a_leading_lit_still_activates(self):
        for prompt in ("lit 이 버그 고쳐줘", "lit 'lit' is the product name, fix the typo in README"):
            with self.subTest(prompt=prompt):
                self.assertEqual(_mode(prompt), "litwork")

    def test_a_leading_lit_before_an_ordinary_korean_noun_still_activates(self):
        # Only the closed list of apply/install verbs makes `lit` a modifier; any other 은/는/한 word is the task.
        for prompt in ("lit 남은거 해줘", "lit 이상한거 고쳐줘", "lit 새로운거 만들어줘", "lit 다른거 해봐"):
            with self.subTest(prompt=prompt):
                self.assertIsNotNone(_mode(prompt))

    def test_a_prompt_that_is_only_a_quoted_lit_still_activates(self):
        for prompt in ('"lit"', ' “lit” ', "'lit'"):
            with self.subTest(prompt=prompt):
                self.assertIsNotNone(core_routing.detect_lit_mode(prompt))

    def test_npm_test_is_offered_only_for_a_package_with_a_test_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIsNone(goal_pipeline.detect_check(root))
            (root / "package.json").write_text(json.dumps({"scripts": {"build": "x"}}), encoding="utf-8")
            self.assertIsNone(goal_pipeline.detect_check(root))
            (root / "package.json").write_text(json.dumps({"scripts": {"test": "x"}}), encoding="utf-8")
            self.assertEqual(goal_pipeline.detect_check(root), "npm test")


class InterfaceRouteNeedsInterfaceWording(unittest.TestCase):
    """Row 2: without `lit`, a page word must follow the making verb within three words, or the prompt uses design
    or polish wording; a wording-only stub route says so, and a probe that cannot run allows a one-line limitation."""

    def test_r6_and_near_misses_without_lit_do_not_reach_the_interface_stub(self):
        for prompt in (
            R6_XSS,
            "create a file called /app/out.html that still triggers an alert when the page loads",
            "Create a Python script that counts the words on each page of report.pdf",
            "make sure the parser keeps the page break token",
        ):
            with self.subTest(prompt=prompt[:60]):
                self.assertNotEqual(_mode(prompt), "frontend-ui-ux")

    def test_interface_requests_still_route(self):
        for prompt in (
            "design a new settings page UI",
            "build the checkout screen",
            "we need to make the landing page feel less cramped",
            "the dashboard needs a redesign",
            "랜딩 페이지 만들어줘",
            "lit build the pricing page",
            "lit build the dashboard and wire it to the API at the end of the page",
        ):
            with self.subTest(prompt=prompt):
                self.assertEqual(_mode(prompt), "frontend-ui-ux")

    def test_a_wording_only_stub_route_says_to_do_the_task_when_the_guess_is_wrong(self):
        guessed = build_natural_mode_context(core_routing.detect_lit_mode("design a new settings page UI"))
        self.assertIn("matched from the wording alone", guessed)
        named = build_natural_mode_context(core_routing.detect_lit_mode("lit build the pricing page"))
        self.assertNotIn("matched from the wording alone", named)

    def test_the_litwork_interface_handoff_lets_a_probe_that_cannot_run_finish_with_one_line(self):
        handoff = litwork_ui_handoff("build a small web app with a settings screen")
        self.assertIn("state that limitation in one line and finish the task", handoff)


if __name__ == "__main__":
    unittest.main()
