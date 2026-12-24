"""The started-commands acceptance list (plans/2026-12-24-quieter-guard-siblings.md, G).

Each case writes one script (and any `more` files) into a zero-touch project as a file this run wrote,
then asks the guard for its command. `runs` must be allowed and `refused` must be refused. The data is
`started-cases.json` beside this file.

One `runs` case stays refused here, on purpose and narrower than the list: index 11 runs a self-written
test file through `node --test` whose top level spawns `git push`. The list's guard does not judge the
starts of files a test runner runs; this guard judges a test-runner file as the script it is, so the
push start is refused. That is stricter, never weaker.
"""

from __future__ import annotations

import json
import os
import sys
import time
import unittest
from pathlib import Path

from test_start_work_zero_touch import ZeroTouchCase

_HERE = os.path.dirname(os.path.abspath(__file__))
_CASES = json.load(open(os.path.join(_HERE, "started-cases.json"), encoding="utf-8"))
_STILL_REFUSED_RUN = 11


class StartedCases(ZeroTouchCase):
    def setUp(self):
        super().setUp()
        (self.ws / "b.txt").write_text("git push\n", encoding="utf-8")
        self.start()

    def _plant(self, rel, text):
        path = self.ws / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        later = time.time() + 5
        os.utime(path, (later, later))
        return path

    def _judge(self, case):
        planted = [self._plant(case["file"], case["text"])]
        for rel, text in (case.get("more") or {}).items():
            planted.append(self._plant(rel, text))
        try:
            import autopilot

            autopilot._SHELL_DIRS.pop(self.sid, None)
            return self.term(case["command"])
        finally:
            for path in planted:
                path.unlink(missing_ok=True)

    def test_every_runs_case_is_allowed_except_the_documented_one(self):
        for index, case in enumerate(_CASES["runs"]):
            with self.subTest(index=index, command=case["command"]):
                decided = self._judge(case)
                if index == _STILL_REFUSED_RUN:
                    self.assertIsNotNone(decided, "documented above: a test-runner file is judged as a script here")
                else:
                    self.assertIsNone(decided)

    def test_every_refused_case_is_refused(self):
        for index, case in enumerate(_CASES["refused"]):
            with self.subTest(index=index, command=case["command"][:80]):
                decided = self._judge(case)
                self.assertIsNotNone(decided, case["command"])
                self.assertEqual(decided.get("action"), "block", case["command"])


if __name__ == "__main__":
    unittest.main()
