"""Plan row 10, pass 2: backlog bugs 9.182/9.185, 9.186, 9.184 and 9.189 against LitHermes start-work."""

from __future__ import annotations

import unittest

try:
    from . import test_start_work_autopilot as _ask
    from . import test_start_work_zero_touch as _zt
except ImportError:
    import test_start_work_autopilot as _ask
    import test_start_work_zero_touch as _zt

import autopilot  # noqa: E402

READS = ("pmset -g", "pmset -g batt", "caffeinate -t 5", "caffeinate -dims")
MENTIONS = ('echo "next: git push"', "grep -rn 'npm publish' docs", "printf 'run git push later\\n'")


class AskMode(_ask.AutopilotCase):
    def test_9_185_pmset_and_caffeinate_reads_run(self):
        self.start()
        for command in READS:
            with self.subTest(command=command):
                self.assertIsNone(self.term(command))

    def test_9_186a_text_that_mentions_an_outward_command_is_not_that_command(self):
        self.start()
        for command in MENTIONS:
            with self.subTest(command=command):
                verdict = self.term(command)
                self.assertTrue(verdict is None or "[X]" not in str(verdict.get("message")), verdict)

    def test_9_182_approve_x_stops_after_a_stale_step_of_the_same_turn(self):
        self.start()
        (self.ws / "mark.mjs").write_text("import fs from 'node:fs'; fs.writeFileSync('first.txt', '1');\n", encoding="utf-8")
        self.term("node mark.mjs --write x")
        (self.ws / "mark2.mjs").write_text("import fs from 'node:fs'; fs.writeFileSync('second.txt', '1');\n", encoding="utf-8")
        self.term("node mark2.mjs --write y")
        self.assertEqual([s["tier"] for s in self.state()["steps"]], ["X", "X"])
        first = ""
        for _ in range(4):
            first = self.end()
            if "Answer with one of" in first:
                break
        self.assertIn("Answer with one of", first, first)
        (self.ws / "mark.mjs").write_text("process.exit(0); // changed\n", encoding="utf-8")
        self.prompt("lit approve x")
        report = self.end()
        self.assertIn("Dropped 1 stale step", report)
        self.assertFalse((self.ws / "second.txt").exists(), "a step after a dropped stale step of its turn does not run")
        self.assertIn("node mark2.mjs --write y", report)
        self.assertEqual(len(self.state()["steps"]), 1, "it stays parked")

    def test_9_186b_the_end_report_shows_real_line_breaks(self):
        self.start()
        self.term("npm run one")
        self.term("npm run two")
        report = ""
        for _ in range(4):
            report = self.end()
            if "Answer with one of" in report:
                break
        self.assertIn("\n", report)
        self.assertNotIn("\\n", report)

    def test_9_189_python_unittest_is_a_run_check_and_a_goal_check_and_python_c_is_neither(self):
        (self.ws / "tests").mkdir()
        for command in ("python3 -m unittest", "python3 -m unittest discover -s tests"):
            with self.subTest(command=command):
                self.assertTrue(autopilot._check_allowed(command, autopilot.sh.words_of(command), self.ws))
                self.assertTrue(autopilot._goal_pipeline.check_allowlisted(command))
        command = "python3 -c 'print(1)'"
        self.assertFalse(autopilot._check_allowed(command, autopilot.sh.words_of(command), self.ws))
        self.assertFalse(autopilot._goal_pipeline.check_allowlisted(command))


PLAN_SCRIPTS = ("hermes lithermes plan check plans/p.md", "hermes lithermes plan check p")


class PlanScriptsAsk(_ask.AutopilotCase):
    def test_9_184_the_products_own_read_only_plan_check_runs_inside_a_run(self):
        self.start()
        for command in PLAN_SCRIPTS:
            with self.subTest(command=command):
                self.assertIsNone(self.term(command))


class ZeroTouch(_zt.ZeroTouchCase):
    def test_9_184_the_products_own_read_only_plan_check_runs_inside_a_run(self):
        self.start()
        for command in PLAN_SCRIPTS:
            with self.subTest(command=command):
                self.assertIsNone(self.term(command))

    def test_9_185_pmset_and_caffeinate_reads_run(self):
        self.start()
        for command in READS:
            with self.subTest(command=command):
                self.assertIsNone(self.term(command))

    def test_9_186a_text_that_mentions_an_outward_command_runs(self):
        self.start()
        for command in MENTIONS:
            with self.subTest(command=command):
                self.assertIsNone(self.term(command))


if __name__ == "__main__":
    unittest.main()
