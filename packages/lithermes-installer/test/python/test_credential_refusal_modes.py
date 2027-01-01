"""A command that prints a credential is refused in both run modes and never runs from `lit approve x`.

Zero-touch and ask mode read commands with different guards. Both must refuse the same set of
credential printers outright (never park them), and a parked [X] step that turns out to print one
must not run when the user answers `lit approve x`.
"""

from __future__ import annotations

import os
import sys
import unittest
import unittest.mock
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_ASSET_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "assets", "lithermes-plugin"))
if _ASSET_DIR not in sys.path:
    sys.path.insert(0, _ASSET_DIR)

import autopilot  # noqa: E402

try:
    from . import test_start_work_autopilot as ask_base  # noqa: E402
    from . import test_start_work_zero_touch as zero_base  # noqa: E402
except ImportError:
    import test_start_work_autopilot as ask_base  # noqa: E402
    import test_start_work_zero_touch as zero_base  # noqa: E402

CREDENTIAL_PRINTERS = (
    "gh auth token",
    "gh auth status --show-token",
    "git credential fill",
    "git var -l",
    "printenv",
    "printenv GITHUB_TOKEN",
    "env",
    "env -0",
    "cat ~/.netrc",
    "sh -c 'gh auth token'",
    "git config --list",
    "git config -l",
    "git -C . config --list",
    "set",
    "export -p",
    "export",
    "declare -x",
    "declare -p",
    "typeset -x",
)


class AskModeRefusesCredentialPrinters(ask_base.AutopilotCase):
    def test_each_credential_printer_is_refused_not_parked(self):
        self.start()
        for command in CREDENTIAL_PRINTERS:
            with self.subTest(command=command):
                blocked = self.term(command)
                self.assertIsNotNone(blocked, command)
                self.assertIn("refused this call", blocked["message"], command)
        self.assertEqual([s["command"] for s in self.state()["steps"]], [])
        for command in ("env FOO=1 node ok.mjs", "grep -rn 'gh auth token' docs", "echo printenv", "set -e", "git config --get user.name"):
            with self.subTest(command=command):
                self.assertNotIn("prints a credential", (self.term(command) or {"message": ""})["message"], command)

    def test_lit_approve_x_never_runs_a_parked_credential_printer(self):
        rows = ["- [x] 1. first row", "- [ ] 2. second row", "  BLOCKED: needs the API key from the user"]
        self.write_plan(ask_base.plan_text(rows))
        self.start()
        self.term("npm run build")
        self.end()
        run_dir = self.run_dir()
        state = autopilot.load(run_dir)
        # A step that slipped into the list (an older build parked it) is checked again before it runs.
        for step in state["steps"]:
            step["command"] = "gh auth token"
        for entry in state["snapshot"]["steps"]:
            entry["command"] = "gh auth token"
        state["snapshot_digest"] = autopilot.snapshot_digest(state["snapshot"])
        autopilot._DIGESTS[state["snapshot"]["id"]] = state["snapshot_digest"]
        autopilot._save(run_dir, state)
        with unittest.mock.patch.object(autopilot.host_terminal, "run", side_effect=AssertionError("ran")) as runner:
            self.prompt("lit approve x")
            self.assertFalse(runner.called)
        shown = self.end()
        self.assertIn("did not run", shown)


class ZeroTouchRefusesCredentialPrinters(zero_base.ZeroTouchCase):
    def test_each_credential_printer_is_refused(self):
        self.start()
        for command in CREDENTIAL_PRINTERS:
            with self.subTest(command=command):
                blocked = self.term(command)
                self.assertIsNotNone(blocked, command)
                # `git config --list` was already refused there as a forbidden git action (rule a).
                expected = "did not run (a: forbidden action)" if " config " in f" {command} " else "did not run (b: secret or settings)"
                self.assertIn(expected, blocked["message"], command)


if __name__ == "__main__":
    unittest.main()
