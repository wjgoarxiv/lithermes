"""`lit <prompt>` names a skill plan when more than one skill fits (S1).

A bare `lit` plan has litwork as its base, and every matched content skill joins it (up to 8
companions), plus lit-crucible for a risky design ask. Workflow routes keep their lead. `lit +x +y`
forces the plan. Read-only primaries gain no write-capable companion. Code spans and fences are inert.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

try:
    from .natural_routing_test_support import NaturalRoutingCase
except ImportError:
    from natural_routing_test_support import NaturalRoutingCase


def _plan_line(context: str) -> str:
    for line in context.splitlines():
        if line.startswith("Skill plan: "):
            return line
    return ""


class SkillPlan(NaturalRoutingCase):
    def _context(self, message: str) -> str:
        result = self._hook(message)
        self.assertIsInstance(result, dict, message)
        return str(result.get("context") or "")

    def test_two_content_skills_become_a_plan_in_cascade_order(self):
        context = self._context("lit make a 10-slide deck. Then draw a flowchart of the release steps.")
        self.assertIn("<lithermes-skill-plan>", context)
        # The route already fills most of the budget, so the hook sends the short form; the install line names both.
        self.assertEqual(_plan_line(context), "Skill plan: 1 litwork (primary) → 2 lit-pptx → 3 lit-diagram-drawer")
        self.assertEqual(
            _plan_line(self._full_block("lit make a 10-slide deck. Then draw a flowchart of the release steps.")),
            "Skill plan: 1 litwork (primary) → 2 lit-pptx (not installed) → 3 lit-diagram-drawer (not installed)",
        )

    def test_korean_prompt_names_deck_and_report(self):
        line = _plan_line(self._context("lit 발표자료 만들고 보고서도 작성해줘"))
        self.assertTrue(line.startswith("Skill plan: 1 litwork (primary) → 2 lit-pptx"), line)
        self.assertIn("3 lit-docx", line)

    def test_spreadsheet_prompt_and_alias_name_the_workbook_skill(self):
        line = _plan_line(self._context("lit 보고서 작성하고 엑셀 가계부도 만들어줘"))
        self.assertIn("lit-xlsx", line)
        self.assertIn("lit-xlsx", _plan_line(self._context("lit +xlsx fix the typo in README.md")))

    def test_plain_prompt_keeps_one_route_and_no_plan(self):
        for message in ("lit fix the typo in README.md", "lit README.md 오타를 고쳐줘", "lit adhd"):
            with self.subTest(message=message):
                self.assertNotIn("<lithermes-skill-plan>", self._context(message))

    def test_risky_design_adds_crucible_first(self):
        line = _plan_line(self._full_block("lit redesign the dashboard layout"))
        self.assertEqual(line, "Skill plan: 1 litwork (primary) → 2 lit-crucible → 3 frontend-ui-ux (not installed)")
        self.assertIn("lit-crucible", _plan_line(self._context("lit redesign the dashboard layout")))
        line = _plan_line(self._context("lit 결제 모듈 아키텍처 설계해줘"))
        self.assertIn("lit-crucible", line)

    def test_explain_ask_never_adds_crucible(self):
        self.assertNotIn("<lithermes-skill-plan>", self._context("lit explain the architecture of the parser"))

    def _full_block(self, message: str) -> str:
        """The unshed plan block, as a turn with room for it would carry it."""
        visible = self.core.strip_markdown_code(message, preserve_offsets=True)
        hatch = self.core._skill_plan.parse_skill_hatch(visible, message)
        return self.core.skill_plan_block(hatch.rest if hatch else message, hatch)

    def test_every_fitting_skill_joins_without_a_cap_of_three(self):
        context = self._full_block(
            "lit redesign the settings page. Make a slide deck about it. Write a report too. Draw a flowchart of it."
        )
        line = _plan_line(context).replace(" (not installed)", "")
        self.assertEqual(
            line,
            "Skill plan: 1 litwork (primary) → 2 frontend-ui-ux → 3 lit-pptx → 4 lit-docx → 5 lit-diagram-drawer",
        )
        self.assertNotIn("over the cap", context)

    def test_installed_extension_is_offered_without_install_line(self):
        home = Path(self.isolated_root.name) / "home"
        for skill in ("lit-pptx", "lit-diagram-drawer"):
            (home / "skills" / skill).mkdir(parents=True)
            (home / "skills" / skill / "SKILL.md").write_text(f"---\nname: {skill}\n---\n", encoding="utf-8")
        context = self._context("lit make a 10-slide deck. Then draw a flowchart of the release steps.")
        self.assertEqual(_plan_line(context), "Skill plan: 1 litwork (primary) → 2 lit-pptx → 3 lit-diagram-drawer")
        self.assertNotIn("Not installed on this profile", context)
        self.assertIn("lit-pptx", context)

    def test_missing_extension_gets_one_install_line(self):
        message = "lit make a 10-slide deck. Then draw a flowchart of the release steps."
        full = self._full_block(message)
        install = [line for line in full.splitlines() if line.startswith("Not installed on this profile")]
        self.assertEqual(len(install), 1)
        self.assertIn("lit-pptx, lit-diagram-drawer", install[0])
        self.assertIn("extensions install <id> --yes", install[0])
        # The agent asks once for all of them and installs only on an explicit yes; the user types nothing.
        self.assertIn("Ask one y/N for all (default No); on an explicit yes run", install[0])
        self.assertNotIn("open a new session", install[0])
        # A full turn sheds the plan to its line alone; the line still names the plan, and no install line is doubled.
        hooked = self._context(message)
        self.assertLessEqual(sum(line.startswith("Not installed on this profile") for line in hooked.splitlines()), 1)
        self.assertIn("lit-pptx → 3 lit-diagram-drawer", _plan_line(hooked))
        # A moved skill that is not installed never appears in the catalog.
        catalog = next(line for line in self._full_block(message).splitlines() if line.startswith("Catalog: "))
        self.assertNotIn("lit-docx", catalog)

    def test_escape_hatch_forces_the_plan_and_is_cut_from_the_task(self):
        hooked = self._context("lit +viz +review +nope build the results page")
        self.assertIn("lit-scientific-visualization", _plan_line(hooked))
        self.assertNotIn("+viz", hooked.replace("lit +…", ""))
        context = self._full_block("lit +viz +review +nope build the results page")
        line = _plan_line(context)
        self.assertIn("lit-scientific-visualization", line)
        self.assertIn("review-work", line)
        self.assertIn("keep it exactly", context)
        self.assertIn("Ignored unknown plan names: +nope.", context)
        self.assertNotIn("Catalog: ", context)
        self.assertNotIn("+viz", context.replace("lit +…", ""))

    def test_read_only_primary_gains_no_writer(self):
        self.assertNotIn("<lithermes-skill-plan>", self._context("lit review this branch and redesign the settings page"))
        context = self._context("lit +ui +crucible review this branch")
        line = _plan_line(context)
        self.assertIn("lit-crucible", line)
        self.assertNotIn("frontend-ui-ux", line)
        self.assertIn("Left out: frontend-ui-ux (review-work is read-only).", context)

    def test_code_spans_and_fences_are_inert(self):
        for message in (
            "please explain `lit +viz +ui make the page`",
            "explain this:\n```\nlit make a deck. Then draw a flowchart.\n```",
        ):
            with self.subTest(message=message):
                result = self._hook(message)
                context = str((result or {}).get("context") or "")
                self.assertNotIn("<lithermes-skill-plan>", context)

    def test_plan_block_echoes_no_prompt_text(self):
        context = self._context("lit make a 10-slide deck about SECRET-MARKER. Then draw a flowchart of SECRET-MARKER.")
        block = context[context.index("<lithermes-skill-plan>"):]
        self.assertNotIn("SECRET-MARKER", block)

    def test_delegate_child_turn_gets_no_plan(self):
        result = self.pkg._pre_llm_call(
            user_message="lit make a 10-slide deck. Then draw a flowchart.", session_id="child", platform="subagent"
        )
        self.assertNotIn("<lithermes-skill-plan>", str((result or {}).get("context") or ""))


class LitworkBase(NaturalRoutingCase):
    """A3: litwork is the base of a bare `lit` plan and every fitting skill joins it."""

    def _plan(self, message: str) -> str:
        return SkillPlan._full_block(self, message)

    def test_a_deck_plus_a_figure_plans_litwork_pptx_and_visualization(self):
        for message in (
            "어 나는 이 데이터를 예쁜 그래프와 피피티로 표현하고 싶어~ lit",
            "lit make a slide deck with a chart of the survey results",
        ):
            with self.subTest(message=message):
                line = _plan_line(self._plan(message)).replace(" (not installed)", "")
                self.assertEqual(
                    line, "Skill plan: 1 litwork (primary) → 2 lit-pptx → 3 lit-scientific-visualization"
                )

    def test_one_deliverable_joins_litwork_and_does_not_replace_it(self):
        line = _plan_line(self._plan("lit make a 10-slide deck about the launch")).replace(" (not installed)", "")
        self.assertEqual(line, "Skill plan: 1 litwork (primary) → 2 lit-pptx")

    def test_workflow_routes_keep_their_own_lead(self):
        for message, lead in (
            ("lit plan a slide deck for the launch", "lit-plan"),
            ("lit review this branch and make a deck about it", "review-work"),
        ):
            with self.subTest(message=message):
                self.assertEqual(self.core.detect_lit_mode(message).mode, lead)
                plan = self.core.skill_plan_for(message)
                # Routed, neither prompt gets a plan line today; when one does, the route stays its lead.
                self.assertTrue(plan is None or plan.entries[0].id == lead, plan)
                self.assertNotIn("litwork", _plan_line(self._plan(message)))
        sp = self.core._skill_plan
        self.assertEqual([entry.id for entry in sp.build_skill_plan("lit-plan", ["lit-pptx"]).entries], ["lit-plan", "lit-pptx"])
        self.assertIsNone(sp.build_skill_plan("review-work", ["lit-pptx"]), "a read-only lead drops the deck and keeps its own lead")

    def test_schematic_wins_over_the_diagram_drawer(self):
        context = self._plan("lit draw a P&ID of the reactor loop. Then draw a flowchart of the startup steps.")
        line = _plan_line(context)
        self.assertIn("lit-schematic", line)
        self.assertNotIn("lit-diagram-drawer", line)
        self.assertIn("Left out: lit-diagram-drawer (lit-schematic covers it).", context)

    def test_refused_made_asked_and_quoted_deliverables_are_left_out(self):
        for message, kept, gone in (
            ("lit PPT 말고 보고서로 정리해줘", "lit-docx", "lit-pptx"),
            ("lit write a report, not a slide deck", "lit-docx", "lit-pptx"),
            ("lit 이미 만든 발표자료를 바탕으로 보고서 작성해줘", "lit-docx", "lit-pptx"),
            ("lit 보고서 작성해줘. 피피티도 만들 수 있어?", "lit-docx", "lit-pptx"),
            ('lit write a report on why the team called it "make a slide deck" day', "lit-docx", "lit-pptx"),
            ("lit write a report and plot the dependency graph of the modules", "lit-docx", "lit-scientific-visualization"),
        ):
            with self.subTest(message=message):
                line = _plan_line(self._plan(message))
                self.assertIn(kept, line)
                self.assertNotIn(gone, line)

    def test_every_fitting_skill_joins_until_more_than_eight_companions(self):
        from skill_plan import build_skill_plan, skill_plan_context

        many = ["lit-pptx", "lit-docx", "frontend-ui-ux", "lit-scientific-visualization", "lit-schematic",
                "lit-typographic-motion", "readme-studio", "debugging", "refactor", "lit-humanizer"]
        plan = build_skill_plan("litwork", many, text="")
        ids = [entry.id for entry in plan.entries]
        # Three deliverables or more also bring lit-crucible in first, so it takes one of the 8 places.
        self.assertEqual(ids, ["litwork", "lit-crucible", *many[:7]])
        self.assertEqual(
            plan.dropped, tuple((skill, "more than 8 companions") for skill in ("debugging", "refactor", "lit-humanizer"))
        )
        context = skill_plan_context(plan)
        self.assertIn("Left out: refactor (more than 8 companions).", context)

    def test_a_block_over_3000_bytes_is_cut_and_each_cut_is_named(self):
        import skill_plan

        plan = skill_plan.build_skill_plan("litwork", ["lit-pptx", "lit-docx", "debugging"], text="")
        original = skill_plan.PLAN_BLOCK_BYTES
        skill_plan.PLAN_BLOCK_BYTES = len(skill_plan.skill_plan_context(plan).encode("utf-8")) - 1
        try:
            context = skill_plan.skill_plan_context(plan)
        finally:
            skill_plan.PLAN_BLOCK_BYTES = original
        self.assertIn("Left out: debugging (plan block over", context)
        self.assertNotIn("3 debugging", _plan_line(context))
        self.assertLessEqual(original, 3000)

    def test_r6_a_skill_cut_from_the_block_is_not_owed_at_turn_end(self):
        sp = self.core._skill_plan
        plan = sp.build_skill_plan("litwork", ["debugging", "refactor"], text="")
        self.assertEqual([entry.id for entry in plan.entries], ["litwork", "debugging", "refactor"])
        original = sp.PLAN_BLOCK_BYTES
        sp.PLAN_BLOCK_BYTES = 1
        try:
            with patch.object(self.core, "skill_plan_for", lambda message, hatch: plan):
                result = self._hook("lit fix the failing test", session="r6")
        finally:
            sp.PLAN_BLOCK_BYTES = original
        line = _plan_line(str(result["context"]))
        self.assertNotIn("refactor", line)
        shown = [skill for skill in ("debugging", "refactor") if skill in line]
        self.assertEqual(sp.missing("r6", "Done."), shown)

    def test_r6_the_block_and_the_plan_it_shows_come_back_together(self):
        sp = self.core._skill_plan
        plan = sp.build_skill_plan("litwork", ["debugging", "refactor"], text="")
        original = sp.PLAN_BLOCK_BYTES
        sp.PLAN_BLOCK_BYTES = len(sp.skill_plan_context(plan).encode("utf-8")) - 1
        try:
            block, shown = sp.skill_plan_block(plan)
        finally:
            sp.PLAN_BLOCK_BYTES = original
        self.assertEqual(block, sp._render(shown, 0))
        ids = [entry.id for entry in plan.entries]
        kept = [entry.id for entry in shown.entries]
        self.assertLess(len(kept), len(ids))
        self.assertEqual(kept, ids[: len(kept)])
        for cut in ids[len(kept):]:
            self.assertIn(f"Left out: {cut} (plan block over", block)

    def test_hatch_keeps_the_exact_plan(self):
        context = self._plan("lit +viz +qa +deck +doc build the results page")
        line = _plan_line(context).replace(" (not installed)", "")
        for skill in ("lit-scientific-visualization", "visual-qa", "lit-pptx", "lit-docx"):
            self.assertIn(skill, line)
        self.assertEqual(line.count(" → "), 4, line)
        self.assertNotIn("Left out:", context)
        self.assertIn("keep it exactly", context)

    def test_context_asks_for_load_or_skip(self):
        context = self._plan("lit make a 10-slide deck. Then draw a flowchart of the release steps.")
        self.assertIn("Load each planned skill without a core below when its part starts, or write `SKIP <skill>: <reason>`", context)
        self.assertNotIn("confirm or drop", context)


class LoadOrSkip(NaturalRoutingCase):
    """A3/B5 rules of the turn-end check, on the module itself."""

    def _plan(self, *ids, installed=frozenset()):
        from skill_plan import build_skill_plan

        return build_skill_plan("litwork", list(ids), text="", installed=frozenset(installed))

    def test_only_installed_companions_are_owed_and_the_primary_is_not(self):
        import skill_plan

        skill_plan.remember("lo-1", self._plan("lit-pptx", "debugging"))
        self.assertEqual(skill_plan.missing("lo-1", "Done."), ["debugging"])

    def test_a_moved_skill_counts_only_through_its_extension_id(self):
        import skill_plan

        skill_plan.remember("lo-2", self._plan("lit-pptx", installed={"lit-pptx"}))
        skill_plan.note_load("lo-2", "skill_view", {"name": "lithermes:lit-pptx"})
        self.assertEqual(skill_plan.missing("lo-2", "Done."), ["lit-pptx"])
        skill_plan.remember("lo-3", self._plan("lit-pptx", installed={"lit-pptx"}))
        skill_plan.note_load("lo-3", "skill_view", {"name": "lit-pptx"})
        self.assertEqual(skill_plan.missing("lo-3", "Done."), [])

    def test_a_skip_needs_a_reason(self):
        import skill_plan

        skill_plan.remember("lo-4", self._plan("debugging"))
        self.assertEqual(skill_plan.missing("lo-4", "SKIP debugging:"), ["debugging"])
        skill_plan.remember("lo-5", self._plan("debugging"))
        self.assertEqual(skill_plan.missing("lo-5", "1. `SKIP debugging: nothing failed`"), [])

    def test_a_question_returns_none_and_keeps_the_plan(self):
        import skill_plan

        skill_plan.remember("lo-6", self._plan("debugging"))
        self.assertIsNone(skill_plan.missing("lo-6", "Which log should I read first?"))
        self.assertIsNone(skill_plan.missing("lo-6", "Two logs exist.\n\n**Which log should I read first?**"))
        self.assertEqual(skill_plan.missing("lo-6", "Done."), ["debugging"])
        self.assertEqual(skill_plan.missing("lo-6", "Done."), [])


class SkillPlanBudget(NaturalRoutingCase):
    def _context(self, message: str) -> str:
        return str(self._hook(message)["context"])

    def test_plan_never_pushes_the_turn_past_the_host_cap(self):
        for message in (
            "Create a clear architecture or data-flow diagram for service operators.\n\nlit",
            "lit make a 10-slide deck. Then draw a flowchart of the release steps. Also write a report.",
        ):
            with self.subTest(message=message):
                context = self._context(message)
                self.assertLessEqual(len(context.encode("utf-8")), self.pkg.MAX_HOST_CONTEXT_BYTES)
        self.assertEqual(self.core._HOST_CONTEXT_CAP, self.pkg.MAX_HOST_CONTEXT_BYTES)

    def test_drawing_an_architecture_is_not_a_risky_design(self):
        from skill_plan import wants_crucible
        self.assertFalse(wants_crucible("draw the service architecture diagram", ["lit-diagram-drawer"]))
        self.assertTrue(wants_crucible("migrate the session store to postgres", ["litwork"]))


if __name__ == "__main__":
    import unittest

    unittest.main()
