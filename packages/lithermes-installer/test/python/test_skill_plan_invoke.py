"""A `lit` skill plan carries the working core of each cored companion and asks for one decision line.

The plan block inlines a short core per cored companion (each <= 900 bytes, all <= 2400) and asks for
`Skills: <id> use | <id> skip: <reason>` before the first file change. The turn-end check counts that
line as settled. Hermes' pre_tool_call can only allow or block, so the first-write reminder rides on
transform_tool_result of the first file-changing call: the call runs, the model reads the reminder in
its result, once per turn. Reads, searches and read-only shell calls never count; `sed -i` does.
"""

from __future__ import annotations

import re
import unittest

try:
    from .natural_routing_test_support import NaturalRoutingCase
except ImportError:
    from natural_routing_test_support import NaturalRoutingCase

import skill_plan


def _plan(*ids: str, forced: bool = False):
    hatch = skill_plan.SkillHatch(tuple(ids), (), "") if forced else None
    return skill_plan.build_skill_plan("litwork", list(ids), text="", forced=hatch)


class SkillCores(unittest.TestCase):
    def test_each_core_and_the_whole_set_stay_within_budget(self):
        for skill, core in skill_plan.SKILL_CORES.items():
            with self.subTest(skill=skill):
                self.assertLessEqual(len(core.encode("utf-8")), skill_plan.CORE_MAX_BYTES)
        cores = skill_plan.cores_for(list(skill_plan.SKILL_CORES))
        self.assertGreaterEqual(len(cores), 2)
        self.assertLessEqual(len("\n".join(cores).encode("utf-8")), skill_plan.CORES_MAX_BYTES)
        self.assertEqual(skill_plan.CORE_MAX_BYTES, 900)
        self.assertEqual(skill_plan.CORES_MAX_BYTES, 2400)

    def test_cores_cover_the_cored_family_skills_that_ship_here(self):
        self.assertEqual(
            set(skill_plan.SKILL_CORES),
            {"debugging", "refactor", "review-work", "litresearch", "structural-search", "lit-humanizer", "lit-crucible"},
        )

    def test_cores_are_factual_without_imperative_framing(self):
        for core in skill_plan.SKILL_CORES.values():
            self.assertNotRegex(core, r"\b(?:MUST|ALWAYS|NEVER|IMPORTANT|SYSTEM)\b")


class PlanBlockCarriesCores(unittest.TestCase):
    def test_crucible_plan_inlines_its_core_and_the_decision_line(self):
        plan = skill_plan.build_skill_plan("litwork", [], text="migrate the session store to postgres")
        block = skill_plan.skill_plan_context(plan)
        self.assertIn("Core of lit-crucible:\n1. ", block)
        self.assertIn("`Skills: lit-crucible use`", block)
        self.assertIn("Before the first file change", block)
        self.assertIn("Reading and checks may come first.", block)

    def test_named_plan_inlines_each_cored_companion(self):
        block = skill_plan.skill_plan_context(_plan("debugging", "refactor", forced=True))
        self.assertIn("Core of debugging:", block)
        self.assertIn("Core of refactor:", block)
        self.assertIn("`Skills: debugging use | refactor use`", block)

    def test_review_work_core_rides_along_without_a_decision_entry(self):
        block = skill_plan.skill_plan_context(_plan("review-work", forced=True))
        self.assertIn("Core of review-work:", block)
        self.assertNotIn("Skills: review-work use", block)

    def test_a_plan_without_cored_companions_is_unchanged(self):
        block = skill_plan.skill_plan_context(_plan("lit-pptx"))
        self.assertNotIn("Core of ", block)
        self.assertNotIn("Skills: ", block)

    def test_the_fully_compacted_block_is_the_plan_line_alone(self):
        block = skill_plan.skill_plan_context(_plan("debugging", forced=True), compact=5)
        self.assertNotIn("Core of ", block)


class DecisionLineSettlesTheTurn(unittest.TestCase):
    def test_use_and_skip_entries_count_with_or_without_the_prefix(self):
        skill_plan.remember("dl-1", _plan("debugging", "refactor", forced=True))
        reply = "Done.\nSkills: debugging use | lithermes:refactor skip: nothing to restructure"
        self.assertEqual(skill_plan.missing("dl-1", reply), [])

    def test_a_line_naming_only_one_leaves_the_other_owed(self):
        skill_plan.remember("dl-2", _plan("debugging", "refactor", forced=True))
        self.assertEqual(skill_plan.missing("dl-2", "**Skills:** `debugging` use\nDone."), ["refactor"])

    def test_pre_verify_hold_is_quiet_after_a_use_line(self):
        skill_plan.remember("dl-3", _plan("debugging", forced=True))
        self.assertIsNone(skill_plan.hold("dl-3", "Skills: debugging use\nFixed and tested."))


class FirstWriteReminder(NaturalRoutingCase):
    """Drives the loaded plugin package, whose skill_plan module is the one its hooks read."""

    def _arm(self, session: str, *ids: str) -> None:
        sp = self.core._skill_plan
        ids = ids or ("debugging",)
        sp.remember(session, sp.build_skill_plan("litwork", list(ids), text="", forced=sp.SkillHatch(ids, (), "")))

    def _call(self, session: str, tool: str, args: dict, result: str = '{"ok": true}'):
        denial = self.pkg._pre_tool_call(tool_name=tool, args=args, session_id=session, task_id=session)
        out = self.pkg._transform_tool_result(tool_name=tool, args=args, result=result, session_id=session, task_id=session)
        return denial, out

    def test_first_write_runs_and_its_result_carries_the_reminder_once(self):
        self._arm("fw-1")
        denial, first = self._call("fw-1", "write_file", {"path": "x.py", "content": "x = 1\n"})
        self.assertIsNone(denial)
        self.assertIsInstance(first, str)
        self.assertTrue(first.startswith('{"ok": true}'), first)
        self.assertIn("went through", first)
        self.assertIn("`Skills: debugging use`", first)
        _, second = self._call("fw-1", "patch", {"path": "x.py", "old_string": "1", "new_string": "2"})
        self.assertIsNone(second)

    def test_after_the_reminder_the_turn_end_asks_only_for_a_skill_that_must_be_loaded(self):
        self._arm("fw-12")
        self.assertIn("went through", self._call("fw-12", "write_file", {"path": "x.py", "content": "x"})[1])
        self.assertEqual(self.core._skill_plan.missing("fw-12", "Fixed."), [])
        self._arm("fw-13", "debugging", "lit-commit")
        self._call("fw-13", "write_file", {"path": "x.py", "content": "x"})
        self.assertEqual(self.core._skill_plan.missing("fw-13", "Fixed."), ["lit-commit"])

    def test_reads_searches_and_read_only_shell_never_count(self):
        self._arm("fw-2")
        for tool, args in (
            ("read_file", {"path": "x.py"}),
            ("search_files", {"pattern": "x"}),
            ("terminal", {"command": "pytest -q"}),
            ("terminal", {"command": "git status 2>&1"}),
            ("terminal", {"command": "grep -rn token src/ > /dev/null"}),
        ):
            with self.subTest(tool=tool, args=args):
                denial, out = self._call("fw-2", tool, args)
                self.assertIsNone(denial)
                self.assertIsNone(out)
        _, out = self._call("fw-2", "write_file", {"path": "x.py", "content": "x"})
        self.assertIn("not decided yet", out)

    def test_an_editing_shell_call_counts(self):
        for session, command in (("fw-3", "sed -i 's/a/b/' x.py"), ("fw-4", "echo hi > notes.txt"), ("fw-5", "mv a.py b.py")):
            with self.subTest(command=command):
                self._arm(session)
                denial, out = self._call(session, "terminal", {"command": command})
                self.assertIsNone(denial)
                self.assertIn("Skills: debugging use", out)

    def test_a_loaded_skill_settles_it_and_a_session_without_a_plan_is_quiet(self):
        self._arm("fw-6")
        self.core._skill_plan.note_load("fw-6", "skill_view", {"name": "lithermes:debugging"})
        self.assertIsNone(self._call("fw-6", "write_file", {"path": "x.py", "content": "x"})[1])
        self.assertIsNone(self._call("fw-none", "write_file", {"path": "x.py", "content": "x"})[1])

    def test_only_undecided_skills_are_named(self):
        self._arm("fw-7", "debugging", "refactor")
        self.core._skill_plan.note_load("fw-7", "skill_view", {"name": "lithermes:refactor"})
        out = self._call("fw-7", "write_file", {"path": "x.py", "content": "x"})[1]
        self.assertIn("`Skills: debugging use`", out)
        self.assertNotIn("refactor use", out)

    def test_review_work_is_not_held_at_the_first_write(self):
        self._arm("fw-8", "review-work")
        self.assertIsNone(self._call("fw-8", "write_file", {"path": "x.py", "content": "x"})[1])

    def test_quoted_redirect_in_a_read_only_command_is_not_a_write(self):
        self._arm("fw-9")
        for command in ('grep -rn "=>" src', 'git log --format="%h -> %s"', "grep -n '>' notes.md"):
            with self.subTest(command=command):
                self.assertIsNone(self._call("fw-9", "terminal", {"command": command})[1])
        _, out = self._call("fw-9", "terminal", {"command": 'echo "x" > out.txt'})
        self.assertIn("Skills: debugging use", out)

    def test_a_coreless_companion_gets_no_reminder_and_a_use_line_does_not_settle_it(self):
        self._arm("fw-10", "lit-commit")
        self.assertIsNone(self._call("fw-10", "write_file", {"path": "x.py", "content": "x"})[1])
        self.assertEqual(self.core._skill_plan.missing("fw-10", "Skills: lit-commit use\nDone."), ["lit-commit"])
        self._arm("fw-11", "debugging", "lit-commit")
        out = self._call("fw-11", "write_file", {"path": "x.py", "content": "x"})[1]
        self.assertIn("`Skills: debugging use`", out)
        self.assertNotIn("lit-commit", out)
        self.assertEqual(
            self.core._skill_plan.missing("fw-11", "Skills: debugging use | lit-commit skip: no commit asked\nDone."), []
        )


class RealHookPlan(NaturalRoutingCase):
    def _context(self, message: str, session: str) -> str:
        return str((self._hook(message, session=session) or {}).get("context") or "")

    def test_named_debug_plan_gets_the_core_and_plain_prompts_gain_nothing(self):
        lit = self._context("lit +debug the invoice total is wrong, fix it", "rh-1")
        self.assertIn("Core of debugging:", lit)
        self.assertRegex(lit, r"`Skills: debugging use`")
        self.assertLessEqual(len(lit.encode("utf-8")), self.pkg.MAX_HOST_CONTEXT_BYTES)
        plain = self._context("the invoice total is wrong, debug it", "rh-2")
        self.assertNotIn("Core of ", plain)
        self.assertNotIn("Skills: ", plain)

    def test_risky_design_turn_gets_the_crucible_core(self):
        context = self._context("lit migrate the session store to postgres", "rh-3")
        self.assertIn("Core of lit-crucible:", context)
        self.assertTrue(re.search(r"(?m)^Route: review\.", context), context[-600:])
        self.assertLessEqual(len(context.encode("utf-8")), self.pkg.MAX_HOST_CONTEXT_BYTES)


if __name__ == "__main__":
    unittest.main()
