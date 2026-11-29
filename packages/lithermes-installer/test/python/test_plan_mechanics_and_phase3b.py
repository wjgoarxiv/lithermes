"""Phase 4 plan mechanics and the Phase 3b claim-graph gate.

Phase 4 restores three mechanics the pinned source has and the reference
implementation dropped. Each is a deliberate improvement BEYOND the reference:
the mandatory draft scaffolder, the column-zero row grammar with a pre-handoff
structural self-check, and the high-accuracy review gate restored from optional
back to required.

Phase 3b is a LICENCE CONDITION, not a preference. The claim-graph gate is adapted
from insane-research (fivetaku, MIT). The gate and its ATTRIBUTION notice move
together or neither moves — `test_phase3b_and_its_attribution_are_inseparable`
fails in BOTH directions so neither can land or leave without the other.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

try:
    from .plugin_register_test_support import _ASSET_DIR, _load_plugin_package
except ImportError:
    from plugin_register_test_support import _ASSET_DIR, _load_plugin_package

_LITRESEARCH = Path(_ASSET_DIR) / "skills" / "litresearch"


class PlanMechanicsTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pkg = _load_plugin_package()
        cls.core = cls.pkg.core

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmp.name).resolve()

    def tearDown(self):
        self._tmp.cleanup()


class MandatoryScaffolder(PlanMechanicsTestCase):
    def test_the_draft_lands_in_product_state_not_in_plans(self):
        """`plans/` holds the human-reviewed artifact; drafts are product state."""
        result = self.core.scaffold_plan("rate-limit-login", self.ws)
        draft = Path(result["draft"])
        self.assertTrue(draft.is_file())
        self.assertEqual(
            draft.relative_to(self.ws).parts[:3], (".hermes", "lithermes", "drafts")
        )
        self.assertFalse((self.ws / "plans").exists(), "draft-only must not create a plan")

    def test_rerunning_is_a_resume_safe_no_op(self):
        first = self.core.scaffold_plan("slug-a", self.ws, review_required=True)
        body = Path(first["draft"]).read_text(encoding="utf-8")
        self.assertTrue(first["created"])
        second = self.core.scaffold_plan("slug-a", self.ws, review_required=True)
        self.assertFalse(second["created"], "a re-run must not clobber an existing draft")
        self.assertEqual(Path(second["draft"]).read_text(encoding="utf-8"), body)

    def test_reset_is_the_explicit_structural_reset(self):
        self.core.scaffold_plan("slug-b", self.ws)
        self.assertTrue(self.core.scaffold_plan("slug-b", self.ws, reset=True)["created"])

    def test_the_draft_records_intent_and_review_required(self):
        result = self.core.scaffold_plan("slug-c", self.ws, intent="clear", review_required=True)
        body = Path(result["draft"]).read_text(encoding="utf-8")
        self.assertIn("intent: clear", body)
        self.assertIn("review_required: true", body)
        self.assertIn("REQUIRED: dual high-accuracy review", body)
        plain = self.core.scaffold_plan("slug-d", self.ws, intent="unclear")
        self.assertIn("review_required: false", Path(plain["draft"]).read_text(encoding="utf-8"))

    def test_a_bad_slug_or_intent_is_refused(self):
        with self.assertRaises(ValueError):
            self.core.scaffold_plan("", self.ws)
        with self.assertRaises(ValueError):
            self.core.scaffold_plan("ok", self.ws, intent="maybe")

    def test_draft_only_false_also_produces_the_plan_artifact(self):
        result = self.core.scaffold_plan("slug-e", self.ws, draft_only=False)
        self.assertTrue(Path(result["draft"]).is_file())
        self.assertTrue(Path(result["plan"]).is_file())
        self.assertEqual(Path(result["plan"]).parent.name, "plans")


class RowGrammar(PlanMechanicsTestCase):
    def test_the_shipped_template_satisfies_its_own_grammar(self):
        plan = self.core.create_plan("ship the parser", self.ws)
        self.assertEqual(
            self.core.plan_structure_issues(plan.read_text(encoding="utf-8")), []
        )

    def test_an_indented_row_is_not_a_task(self):
        issues = self.core.plan_structure_issues(
            "## Todos\n  - [ ] 1. indented\n\n## Final verification\n- [ ] F1. ok\n"
        )
        self.assertTrue(any("column zero" in issue for issue in issues))

    def test_a_row_missing_its_dot_is_rejected(self):
        issues = self.core.plan_structure_issues(
            "## Todos\n- [ ] 2 no dot\n- [ ] 1. fine\n\n## Final verification\n- [ ] F1. ok\n"
        )
        self.assertTrue(any("no dot" in issue for issue in issues))

    def test_an_implementation_row_requires_a_non_whitespace_title(self):
        issues = self.core.plan_structure_issues(
            "## Todos\n- [ ] 1.    \n\n## Final verification\n- [ ] F1. ok\n"
        )
        self.assertTrue(any("no implementation rows" in issue for issue in issues))

    def test_a_final_verifier_requires_a_non_whitespace_title(self):
        issues = self.core.plan_structure_issues(
            "## Todos\n- [ ] 1. fine\n\n## Final verification\n- [ ] F1.    \n"
        )
        self.assertTrue(any("no final-verifier rows" in issue for issue in issues))

    def test_a_final_verifier_in_the_wrong_section_is_rejected(self):
        issues = self.core.plan_structure_issues(
            "## Todos\n- [ ] 1. fine\n- [ ] F9. misplaced\n\n## Final verification\n- [ ] F1. ok\n"
        )
        self.assertTrue(any("expected a '## Final verification" in issue for issue in issues))

    def test_a_plan_with_no_rows_at_all_is_rejected(self):
        issues = self.core.plan_structure_issues("## Todos\n\nSome prose.\n\n### 1. A heading\n")
        self.assertTrue(any("no implementation rows" in issue for issue in issues))
        self.assertTrue(any("no final-verifier rows" in issue for issue in issues))

    def test_prose_headings_and_bullets_are_never_counted_as_tasks(self):
        issues = self.core.plan_structure_issues(
            "## Todos\n### 1. Not a task\n- an ordinary bullet\n- [ ] 1. real task\n"
            "\n## Final verification\n- [ ] F1. real verifier\n"
        )
        self.assertEqual(issues, [], "prose must be ignored, not miscounted")

    def test_duplicate_row_numbers_are_reported(self):
        issues = self.core.plan_structure_issues(
            "## Todos\n- [ ] 1. a\n- [ ] 1. b\n\n## Final verification\n- [ ] F1. ok\n"
        )
        self.assertTrue(any("duplicate implementation row numbers" in issue for issue in issues))

    def test_diagnostics_do_not_echo_task_content_or_arbitrary_headings(self):
        secret_tail = "horse battery staple 7391"
        secret_heading = "Production credentials for oracle 8842"
        malformed = (
            f'## Todos\n- [ ] 1 password="correct {secret_tail}"\n\n'
            f"## {secret_heading}\n- [ ] 2. Deploy the service\n\n"
            "## Final verification\n- [ ] F1. ok\n"
        )
        diagnostics = "\n".join(self.core.plan_structure_issues(malformed))
        self.assertNotIn(secret_tail, diagnostics)
        self.assertNotIn(secret_heading, diagnostics)
        with self.assertRaises(ValueError) as caught:
            self.core.assert_plan_structure(malformed)
        self.assertNotIn(secret_tail, str(caught.exception))
        self.assertNotIn(secret_heading, str(caught.exception))

    def test_assert_plan_structure_raises_on_a_malformed_plan(self):
        with self.assertRaises(ValueError) as ctx:
            self.core.assert_plan_structure("## Todos\n  - [ ] 1. indented\n")
        self.assertIn("repair the plan before handoff", str(ctx.exception))
        # and stays silent on a good one
        plan = self.core.create_plan("fine plan", self.ws)
        self.core.assert_plan_structure(plan.read_text(encoding="utf-8"))


class ScopeRoots(PlanMechanicsTestCase):
    """Advisory: a todo that names a folder outside the project wants a Scope roots line."""

    def setUp(self):
        super().setUp()
        self.outside = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(lambda: __import__("shutil").rmtree(self.outside, ignore_errors=True))
        (self.outside / "data").mkdir()

    def _plan(self, todo_lines, header=""):
        return (
            f"# Plan\n\n{header}\n## Todos\n\n- [ ] 1. Do it\n{todo_lines}\n\n"
            "## Final verification\n- [ ] F1. Check it\n"
        )

    def test_an_uncovered_outside_path_is_named_with_the_line_to_add(self):
        issues = self.core.scope_root_issues(
            self._plan(f"  Read `{self.outside}/data/rows.csv` before step 2.\n"), self.ws
        )
        self.assertEqual(len(issues), 1)
        self.assertIn(f"{self.outside}/data/rows.csv", issues[0])
        self.assertIn(f"Scope roots: {self.outside}/data (read)", issues[0])

    def test_a_scope_roots_line_or_the_project_covers_the_path(self):
        todo = f"  Read `{self.outside}/data/rows.csv`; write `{self.ws}/out/table.md`.\n"
        covered = self._plan(todo, header=f"Scope roots: {self.outside} (read)\n")
        self.assertEqual(self.core.scope_root_issues(covered, self.ws), [])
        self.assertEqual(len(self.core.scope_root_issues(self._plan(todo), self.ws)), 1)

    def test_fenced_lines_command_spans_and_other_sections_do_not_count(self):
        markdown = (
            f"# Plan\n\nContext lives in {self.outside}/data.\n\n## Todos\n\n- [ ] 1. Do it\n"
            f"  Run `cat {self.outside}/data/rows.csv` to compare.\n"
            f"```\nls {self.outside}/data\n```\n\n"
            f"## Final verification\n- [ ] F1. Diff against {self.outside}/data\n"
        )
        self.assertEqual(self.core.scope_root_issues(markdown, self.ws), [])

    def test_the_filesystem_root_and_a_bare_home_never_cover(self):
        under_home = Path(tempfile.mkdtemp(dir=Path.home())).resolve()
        self.addCleanup(lambda: __import__("shutil").rmtree(under_home, ignore_errors=True))
        todo = f"  Read {under_home}/rows.csv.\n"
        for header in ("Scope roots: / (read)\n", f"Scope roots: {Path.home()} (read)\n"):
            with self.subTest(header=header):
                issues = self.core.scope_root_issues(self._plan(todo, header=header), self.ws)
                self.assertEqual(len(issues), 1)
        broad = self.core.scope_root_issues(self._plan("  Read /lithermes-absent-top/rows.csv.\n"), self.ws)
        self.assertEqual(len(broad), 1)
        self.assertIn("narrower", broad[0])
        self.assertNotIn("Scope roots: / (read)", broad[0])

    def test_start_work_reports_the_advisory_without_blocking(self):
        plans = self.ws / "plans"
        plans.mkdir()
        (plans / "outside.md").write_text(
            self._plan(f"  Read `{self.outside}/data/rows.csv`.\n"), encoding="utf-8"
        )
        preview = self.core.command_start_work(f'outside --worktree "{self.ws}" --dry-run')
        self.assertIn("Scope roots advisory", preview)
        self.assertIn(f"Scope roots: {self.outside}/data (read)", preview)
        self.assertNotIn("BLOCKED", preview)

    def test_the_lit_plan_skill_asks_for_the_line(self):
        body = (Path(_ASSET_DIR) / "skills" / "lit-plan" / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue("Scope roots: <path> (<actions>)" in body, "lit-plan must name the Scope roots line")
        self.assertTrue("advisory" in body, "lit-plan must say the check is advisory on Hermes")


_DELEGATING_ROWS = (
    "# Plan\n\n## Todos\n\n"
    "- [ ] 1. Write the parser\n  Parallelization: main session | Blocked by: none\n"
    "- [ ] 2. Survey the callers\n  Parallelization: a delegate_task child | Blocked by: 1\n"
    "- [ ] 3. Pick the banner size\n  Parallelization: the user | Blocked by: 2\n"
    "- [ ] 4. Port the two adapters\n  Parallelization: lit-team | Blocked by: 1\n\n"
    "## Final verification\n- [ ] F1. Check it\n"
)
_ONE_LANE_ROWS = (
    "# Plan\n\n## Todos\n\n"
    "- [ ] 1. Write the parser\n  Parallelization: main session | Blocked by: none\n"
    "- [ ] 2. Pick the banner size\n  Parallelization: the user | Blocked by: 1\n\n"
    "## Final verification\n- [ ] F1. Check it\n"
)
_MATRIX = (
    "\n## Dependency matrix\n"
    "| Row | Needs first | Same lane as | Runs with | Who must act besides the session |\n"
    "|---|---|---|---|---|\n"
    "| 1 | none | checkout (parser.py) | none | none |\n"
    "| 2 | 1 | none (read-only) | 4 | none |\n"
    "| 3 | 2 | none | none | the user picks S or M |\n"
    "| 4 | 1 | own worktree | 2 | none |\n"
)
_PARTS = {
    "Executors": (
        "| Row | Executor | Why | Fallback |\n|---|---|---|---|\n"
        "| 1 | main session | one checkout | none |\n"
        "| 2 | a delegate_task child | a read-only survey | main session |\n"
        "| 3 | the user | only the user can pick | none: the plan waits |\n"
        "| 4 | lit-team | two independent slices | main session |\n"
    ),
    "Isolation": "Row 2 writes nothing; row 4 works in its own worktree.\n",
    "Concurrency": "One writer in the checkout; rows 2 and 4 may run together.\n",
    "Hand-back": "Each lane writes evidence/<row>/report.md; a chat reply alone does not count.\n",
    "Watchdog": "Ten silent minutes, one nudge, then the main session takes the row over.\n",
    "Courier rows": "none\n",
    "Guard notes": "Lanes never commit; the main session commits after review.\n",
}


def _orchestration(parts=_PARTS, skip=()):
    body = "".join(f"### {name}\n{text}" for name, text in parts.items() if name not in skip)
    return f"\n## Orchestration\n{body}"


class PlanOrchestration(PlanMechanicsTestCase):
    """A plan that hands rows to someone else says who, in what order, and what happens on silence."""

    def _issues(self, markdown):
        return self.core.plan_orchestration_issues(markdown)

    def test_a_delegating_plan_without_the_matrix_or_the_section_names_what_is_missing(self):
        both = "\n".join(self._issues(_DELEGATING_ROWS))
        self.assertIn("Dependency matrix", both)
        self.assertIn("## Orchestration", both)
        no_section = "\n".join(self._issues(_DELEGATING_ROWS + _MATRIX))
        self.assertNotIn("Dependency matrix", no_section)
        self.assertIn("## Orchestration", no_section)
        no_matrix = "\n".join(self._issues(_DELEGATING_ROWS + _orchestration()))
        self.assertIn("Dependency matrix", no_matrix)
        self.assertNotIn("## Orchestration section", no_matrix)

    def test_a_delegating_plan_with_both_passes(self):
        self.assertEqual(self._issues(_DELEGATING_ROWS + _MATRIX + _orchestration()), [])
        self.core.assert_plan_structure(_DELEGATING_ROWS + _MATRIX + _orchestration())

    def test_the_single_lane_line_is_enough_for_a_plan_that_does_not_delegate(self):
        self.assertEqual(self._issues(_ONE_LANE_ROWS + "\nOrchestration: single lane\n"), [])
        self.assertEqual(self._issues(_ONE_LANE_ROWS), [], "a person answering a row is not delegation")
        claimed = "\n".join(self._issues(_DELEGATING_ROWS + _MATRIX + "\nOrchestration: single lane\n"))
        self.assertIn("single lane", claimed)

    def test_each_of_the_seven_parts_is_required_and_named(self):
        for name in _PARTS:
            with self.subTest(part=name):
                issues = "\n".join(self._issues(_DELEGATING_ROWS + _MATRIX + _orchestration(skip=(name,))))
                self.assertIn(name, issues)

    def test_two_rows_in_one_lane_cannot_run_together(self):
        same_key = _MATRIX.replace("| 4 | 1 | own worktree | 2 | none |", "| 4 | 1 | checkout (adapters) | 1 | none |")
        issues = "\n".join(self._issues(_DELEGATING_ROWS + same_key + _orchestration()))
        self.assertRegex(issues, r"rows 1 and 4 share a lane")
        by_reference = _MATRIX.replace("| 4 | 1 | own worktree | 2 | none |", "| 4 | 1 | 2 | 2 | none |")
        issues = "\n".join(self._issues(_DELEGATING_ROWS + by_reference + _orchestration()))
        self.assertRegex(issues, r"rows 2 and 4 share a lane")

    def test_a_delegated_row_needs_a_fallback(self):
        for empty in ("none", "-", " ", "none: it waits"):
            with self.subTest(fallback=empty):
                parts = dict(_PARTS)
                parts["Executors"] = _PARTS["Executors"].replace(
                    "| 2 | a delegate_task child | a read-only survey | main session |",
                    f"| 2 | a delegate_task child | a read-only survey | {empty} |",
                )
                issues = "\n".join(self._issues(_DELEGATING_ROWS + _MATRIX + _orchestration(parts)))
                self.assertRegex(issues, r"row 2 .*fallback")

    def test_a_courier_row_needs_its_question_answer_file_and_fallback(self):
        good = (
            "| Row | Question | Ask where | Answer file | Continues meanwhile | Fallback |\n"
            "|---|---|---|---|---|---|\n"
            "| 3 | S or M? | the maintainer's chat | evidence/3/answer.md | 4 | keep S |\n"
        )
        parts = dict(_PARTS, **{"Courier rows": good})
        self.assertEqual(self._issues(_DELEGATING_ROWS + _MATRIX + _orchestration(parts)), [])
        for broken in (
            good.replace("| Answer file ", "| Where "),
            good.replace("| keep S |", "|  |"),
            good.replace("| S or M? |", "| none |"),
            "Ask the maintainer about the banner.\n",
        ):
            with self.subTest(courier=broken):
                parts = dict(_PARTS, **{"Courier rows": broken})
                issues = "\n".join(self._issues(_DELEGATING_ROWS + _MATRIX + _orchestration(parts)))
                self.assertIn("Courier rows", issues)

    def test_an_executor_hermes_lacks_is_refused(self):
        for executor in ("a herdr pane", "Workflow fan-out", "a subagent on a cheaper model"):
            with self.subTest(executor=executor):
                parts = dict(_PARTS)
                parts["Executors"] = _PARTS["Executors"].replace("| 4 | lit-team |", f"| 4 | {executor} |")
                issues = "\n".join(self._issues(_DELEGATING_ROWS + _MATRIX + _orchestration(parts)))
                self.assertRegex(issues, r"row 4 .*executor Hermes does not have")
                self.assertNotIn(executor, issues, "diagnostics name the row, not the cell")
        for executor in ("the maintainer", "a cron job (report-only follow-up)", "main session"):
            with self.subTest(executor=executor):
                parts = dict(_PARTS)
                parts["Executors"] = _PARTS["Executors"].replace("| 4 | lit-team |", f"| 4 | {executor} |")
                self.assertEqual(self._issues(_DELEGATING_ROWS + _MATRIX + _orchestration(parts)), [])

    def test_a_delegating_plan_without_the_section_still_starts(self):
        self.assertEqual(self.core.plan_structure_issues(_DELEGATING_ROWS), [])
        plans = self.ws / "plans"
        plans.mkdir()
        (plans / "delegating.md").write_text(_DELEGATING_ROWS, encoding="utf-8")
        preview = self.core.command_start_work(f'delegating --worktree "{self.ws}" --dry-run')
        self.assertNotIn("BLOCKED", preview)

    def test_the_handoff_self_check_runs_the_orchestration_check(self):
        with self.assertRaises(ValueError) as caught:
            self.core.assert_plan_structure(_DELEGATING_ROWS)
        self.assertIn("## Orchestration", str(caught.exception))

    def test_the_scaffold_writes_the_new_matrix_and_the_single_lane_line(self):
        body = self.core.create_plan("ship the parser", self.ws).read_text(encoding="utf-8")
        self.assertIn("| Row | Needs first | Same lane as | Runs with | Who must act besides the session |", body)
        self.assertNotIn("| Task | Depends on | Blocks | Parallel with |", body)
        matrix_at = body.index("| Row | Needs first |")
        self.assertGreater(body.index("\nOrchestration: single lane\n"), matrix_at)
        self.assertEqual(self._issues(body), [])
        self.core.assert_plan_structure(body)


class HighAccuracyReviewGate(PlanMechanicsTestCase):
    def test_review_modifiers_are_detected_in_any_phrasing(self):
        for text in [
            "please use high accuracy",
            "ultra high accuracy please",
            "ultra-high accuracy",
            "do a deep review afterwards",
            "고정밀로 검토해줘",
            "정밀 검토 부탁합니다",
            "엄밀 검토해주세요",
            "high-precision pass please",
            "and rigorously review it",
        ]:
            with self.subTest(text=text):
                self.assertTrue(self.core.detect_review_modifier(text))

    def test_ordinary_requests_do_not_trip_the_gate(self):
        for text in [
            "just build it",
            "review the diff",
            "add accuracy metrics to the dashboard",
            "",
            "run the tests",
        ]:
            with self.subTest(text=text):
                self.assertFalse(self.core.detect_review_modifier(text))

    def test_a_modifier_in_the_brief_sets_review_required_end_to_end(self):
        prev = os.getcwd()
        os.chdir(self.ws)
        try:
            hot = self.core.command_lit_plan("add a rate limit to /login with high accuracy")
            cold = self.core.command_lit_plan("add a rate limit to /login")
        finally:
            os.chdir(prev)
        self.assertEqual(hot["review_required"], "true")
        self.assertEqual(cold["review_required"], "false")
        self.assertIn("HIGH-ACCURACY REVIEW IS REQUIRED", hot["agent_message"])
        self.assertNotIn("HIGH-ACCURACY REVIEW IS REQUIRED", cold["agent_message"])
        # the cold path still tells the model the gate can fire in a later turn
        self.assertIn("in ANY later turn", cold["agent_message"])

    def test_lit_plan_scaffolds_the_draft_before_the_plan(self):
        prev = os.getcwd()
        os.chdir(self.ws)
        try:
            result = self.core.command_lit_plan("build the thing")
        finally:
            os.chdir(prev)
        self.assertTrue(Path(result["draft"]).is_file())
        self.assertTrue(Path(result["plan"]).is_file())
        self.assertIn("drafts", Path(result["draft"]).parts)


class Phase3bAndAttribution(unittest.TestCase):
    """The licence condition. Both directions must fail."""

    def setUp(self):
        self.skill = (_LITRESEARCH / "SKILL.md").read_text(encoding="utf-8")
        self.attribution_path = _LITRESEARCH / "ATTRIBUTION.md"

    def test_phase3b_and_its_attribution_are_inseparable(self):
        gate_present = "## Phase 3b" in self.skill or "fivetaku" in self.skill
        notice_present = self.attribution_path.is_file()
        self.assertEqual(
            gate_present, notice_present,
            "Phase 3b and ATTRIBUTION.md must move together. Shipping the adapted "
            "claim-graph gate without the MIT notice is a licence violation; keeping "
            "the notice with no gate is a dangling claim.",
        )

    def test_the_notice_credits_the_author_and_embeds_the_licence(self):
        notice = self.attribution_path.read_text(encoding="utf-8")
        self.assertIn("fivetaku", notice)
        self.assertIn("insane-research", notice)
        self.assertIn("MIT License", notice)
        self.assertIn("Permission is hereby granted, free of charge", notice)
        self.assertIn("THE SOFTWARE IS PROVIDED \"AS IS\"", notice)
        self.assertIn("https://github.com/fivetaku/insane-research", notice)
        self.assertIn("no upstream code", notice.lower().replace("no insane-research code", "no upstream code"))

    def test_the_gate_section_points_at_the_notice(self):
        self.assertIn("## Phase 3b", self.skill)
        section = self.skill.split("## Phase 3b", 1)[1].split("\n## ", 1)[0]
        self.assertIn("fivetaku", section)
        self.assertIn("ATTRIBUTION.md", section)
        self.assertIn("MIT", section)

    def test_the_gate_states_every_clearing_condition(self):
        section = self.skill.split("## Phase 3b", 1)[1].split("\n## ", 1)[0]
        for needle in [
            "2 independent source domains",
            "independent observation groups",
            "counter-search",
            "primary source",
            "observed_at",
            "Unresolved",
            "Refuted",
            "verified-claims",
        ]:
            self.assertIn(needle, section, "Phase 3b is missing: {0}".format(needle))

    def test_the_deliberate_non_port_contract_no_longer_omits_phase3b(self):
        """The old contract declared only TLS/CAPTCHA/proxy/credential non-ports."""
        boundary = self.skill.split("### deliberate non-port boundary", 1)[1][:600]
        self.assertIn("Phase 3b", boundary)
        self.assertIn("ATTRIBUTION.md", boundary)

    def test_the_notice_ships_in_the_payload_manifest(self):
        import json
        manifest = json.loads(
            (Path(_ASSET_DIR) / "payload-version.json").read_text(encoding="utf-8")
        )
        paths = {entry["path"] for entry in manifest["files"]}
        self.assertIn(
            "skills/litresearch/ATTRIBUTION.md", paths,
            "the licence notice must be pinned in the payload, or it will not ship",
        )


if __name__ == "__main__":
    unittest.main()
