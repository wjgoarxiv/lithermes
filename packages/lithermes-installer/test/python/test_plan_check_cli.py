"""`hermes lithermes plan check <plan>`: the read-only plan helper reached through the plugin's CLI registration."""

from __future__ import annotations

import argparse
import contextlib
import io
import os
import unittest

try:
    from .test_bounded_autopilot import _AutopilotCase
except ImportError:
    from test_bounded_autopilot import _AutopilotCase

PLAN = "\n".join(
    [
        "# Plan",
        "",
        "## Todos",
        "- [ ] 1. first row",
        "- [x] 2. second row",
        "",
        "## Final verification wave",
        "- [ ] F1. verify",
        "",
        "## Done when",
        "",
        "check: `touch pwned`",
        "",
    ]
)


class PlanCheckCli(_AutopilotCase):
    def setUp(self):
        super().setUp()
        (self.ws / "plans").mkdir(exist_ok=True)
        (self.ws / "plans" / "p.md").write_text(PLAN, encoding="utf-8")
        before = os.getcwd()
        os.chdir(self.ws)
        self.addCleanup(os.chdir, before)

    def run_cli(self, *argv):
        parser = argparse.ArgumentParser()
        self.pkg._setup_lithermes_cli(parser)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = self.pkg._handle_lithermes_cli(parser.parse_args(list(argv)))
        return code, out.getvalue()

    def test_the_cli_is_registered_prints_the_report_and_runs_nothing(self):
        code, text = self.run_cli("plan", "check", "plans/p.md")
        self.assertEqual(code, 0, text)
        self.assertIn("todo rows: 1 open, 1 ticked", text)
        self.assertIn("Done when check: `touch pwned` (not run)", text)
        self.assertTrue(text.rstrip().endswith("PLAN CHECK: OK"), text)
        self.assertFalse((self.ws / "pwned").exists())
        self.assertFalse((self.ws / ".hermes").exists())

    def test_a_missing_plan_exits_two_and_a_bare_plan_word_prints_the_usage(self):
        code, text = self.run_cli("plan", "check", "plans/missing.md")
        self.assertEqual(code, 2, text)
        self.assertIn("PLAN CHECK: no plan", text)
        code, text = self.run_cli("plan")
        self.assertEqual(code, 2, text)
        self.assertIn("hermes lithermes plan check <plan>", text)

    def test_the_help_text_lists_the_helper(self):
        parser = argparse.ArgumentParser()
        self.pkg._setup_lithermes_cli(parser)
        self.assertIn("plan check", parser.epilog)


if __name__ == "__main__":
    unittest.main()
