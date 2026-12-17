"""Row-4 corrections: newest-first list, a check that cannot run, helpers, one ping default, the `yes` window,
no goal question on a read-only request.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

_HERE = os.path.dirname(os.path.abspath(__file__))
_ASSET_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "assets", "lithermes-plugin"))
_REPO = Path(_ASSET_DIR).parents[3]
if _ASSET_DIR not in sys.path:
    sys.path.insert(0, _ASSET_DIR)

import autopilot  # noqa: E402
import goal_pipeline as gp  # noqa: E402
import park_ping  # noqa: E402

try:
    from . import test_loop_goal as loop_base  # noqa: E402
    from . import test_start_work_autopilot as ask_base  # noqa: E402
    from . import test_start_work_zero_touch as zero_base  # noqa: E402
except ImportError:
    import test_loop_goal as loop_base  # noqa: E402
    import test_start_work_autopilot as ask_base  # noqa: E402
    import test_start_work_zero_touch as zero_base  # noqa: E402

WAITING = ["- [x] 1. first row", "- [ ] 2. second row", "  BLOCKED: needs the API key from the user"]
UNRUNNABLE = "node check.mjs; touch pwned"


class S05NewestFirst(ask_base.AutopilotCase):
    def test_the_list_shows_the_newest_steps_first_and_runs_them_oldest_first(self):
        self.write_plan(ask_base.plan_text(WAITING))
        self.start()
        for index in range(10):
            self.term(f"npm run job{index}")
        inbox = self.end()
        self.assertIn("newest first", inbox)
        self.assertIn("1. [X] `npm run job9`\n2. [X] `npm run job8`", inbox)
        self.assertNotIn("`npm run job0`", inbox)
        self.assertNotIn("`npm run job1`", inbox)
        self.assertIn("(2 older [X] steps are parked and not in this list", inbox)
        snapshot = [entry["command"] for entry in self.state()["snapshot"]["steps"]]
        self.assertEqual(snapshot, [f"npm run job{index}" for index in range(2, 10)], "an answer runs them in park order")


class S11AskModeUnrunnableCheck(ask_base.AutopilotCase):
    def test_a_check_it_cannot_run_is_handed_over_once_then_the_run_closes(self):
        self.write_plan(ask_base.plan_text(ask_base.ROWS_OPEN, check=UNRUNNABLE))
        self.start()
        self.write_plan(ask_base.plan_text(ask_base.ROWS_DONE, check=UNRUNNABLE))
        first = self.end()
        self.assertIn("run it yourself", first)
        self.assertEqual(self.state()["status"], "active")
        second = self.end()
        self.assertEqual(self.state()["status"], "completed")
        self.assertIn("was not run", second)
        self.assertNotIn("did not pass", second)
        self.assertFalse((self.ws / "pwned").exists())


class S11ZeroTouchUnrunnableCheck(zero_base.ZeroTouchCase):
    def test_a_check_it_cannot_run_closes_the_run_and_says_it_was_not_run(self):
        self.write_plan(zero_base.plan_text(zero_base.ROWS_OPEN, check=UNRUNNABLE))
        self.start()
        self.write_plan(zero_base.plan_text(zero_base.ROWS_DONE, check=UNRUNNABLE))
        self.assertIn("run it yourself", self.end())
        second = self.end()
        self.assertEqual(self.state()["status"], "completed")
        self.assertIn("was not run", second)
        self.assertNotIn("did not pass", second)


class S13Helpers(ask_base.AutopilotCase):
    def test_a_running_helper_keeps_a_finished_run_open_until_it_stops(self):
        self.start()
        autopilot.helper_started(self.sid, "child-1", "review the diff")
        self.write_plan(ask_base.plan_text(ask_base.ROWS_DONE))
        line = self.end()
        self.assertEqual(self.state()["status"], "active")
        self.assertIn("helper", line)
        autopilot.helper_stopped(self.sid, "child-1")
        self.end()
        self.assertEqual(self.state()["status"], "completed")

    def test_a_helper_of_another_session_is_not_tracked(self):
        self.start()
        autopilot.helper_started("someone-else", "child-2", "x")
        self.assertEqual(self.state().get("helpers") or {}, {})

    def test_a_helper_with_no_stop_for_thirty_minutes_is_finalized_and_the_run_closes(self):
        self.start()
        autopilot.helper_started(self.sid, "child-3", "lost lane")
        state = self.state()
        old = (autopilot.utc_now() - timedelta(minutes=31)).isoformat()
        state["helpers"]["child-3"]["since"] = old
        autopilot._save(self.run_dir(), state)
        self.write_plan(ask_base.plan_text(ask_base.ROWS_DONE))
        line = self.end()
        self.assertEqual(self.state()["status"], "completed")
        self.assertIn("child-3", line)

    def test_the_plugin_hooks_feed_the_run(self):
        self.start()
        try:
            from .plugin_register_test_support import _load_plugin_package
        except ImportError:
            from plugin_register_test_support import _load_plugin_package

        plugin = _load_plugin_package()
        plugin._subagent_start(parent_session_id=self.sid, child_session_id="child-4", child_goal="g")
        self.assertIn("child-4", self.state().get("helpers") or {})
        plugin._subagent_stop(parent_session_id=self.sid, child_session_id="child-4", child_status="completed")
        self.assertNotIn("child-4", self.state().get("helpers") or {})


class S16OneDefault(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._env = patch.dict(os.environ, {"HERMES_HOME": self._tmp.name})
        self._env.start()
        os.environ.pop(park_ping.FLAG, None)

    def tearDown(self):
        self._env.stop()
        self._tmp.cleanup()

    def test_both_readers_agree_on_every_value(self):
        for value in (None, "", "1", "0", "off", "no", "false", "on", "yes", "true"):
            env = {} if value is None else {park_ping.FLAG: value}
            with self.subTest(value=value), patch.dict(os.environ, env):
                self.assertEqual(park_ping.enabled()[0], autopilot.park_ping_enabled(), value)
        self.assertTrue(park_ping.enabled()[0], "on by default")

    def test_a_saved_off_turns_both_off(self):
        park_ping.run_command("ping off")
        self.assertFalse(park_ping.enabled()[0])
        self.assertFalse(autopilot.park_ping_enabled())


class R07YesWindow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="lithermes-r07-")
        self.addCleanup(self.tmp.cleanup)
        self.ws = Path(self.tmp.name) / "ws"
        (self.ws / "plans").mkdir(parents=True)
        (self.ws / "plans" / "p.md").write_text(
            "# Plan\n## Todos\n- [ ] 1. a\n## Done when\n- check: `npm test`\n", encoding="utf-8"
        )
        env = patch.dict(os.environ, {"HERMES_HOME": str(Path(self.tmp.name) / "home")})
        env.start()
        self.addCleanup(env.stop)

    def _ask(self, now):
        gp.propose(self.ws, "plans/p.md", run=lambda argv, **kw: type("R", (), {"returncode": 1})(), now=now)
        self.assertTrue(gp.bind_consent(self.ws, "s1", since=now))

    def test_yes_answers_only_within_two_hours(self):
        calls = []

        def start(workspace, plan):
            calls.append(plan)
            return True, "ctx"

        self._ask(1000.0)
        late = 1000.0 + gp.GO_WINDOW_SECONDS + 1
        for word in ("yes", "yes goal"):
            self.assertEqual(gp.answer_consent(self.ws, word, session_id="s1", now=late, start=start), {}, word)
        self.assertEqual(calls, [])
        answer = gp.answer_consent(self.ws, "yes", session_id="s1", now=1000.0 + gp.GO_WINDOW_SECONDS - 1, start=start)
        self.assertEqual(calls, ["plans/p.md"])
        self.assertIn("Work started", answer["line"])

    def test_the_guides_say_go_starts_the_run(self):
        for name in ("guide.md", "guide.ko.md"):
            text = (_REPO / "docs" / name).read_text(encoding="utf-8")
            self.assertNotIn("it never starts the run", text, name)
            self.assertNotIn("실행은 사용자가 그 명령으로 시작합니다", text, name)


class R08ReadOnlyRequests(loop_base.NaturalRoutingCase):
    def setUp(self):
        loop_base.NaturalRoutingCase.setUp(self)
        self.ws = loop_base._project(Path(self.isolated_root.name) / "proj")
        self.previous = os.getcwd()
        os.chdir(self.ws)
        self.addCleanup(os.chdir, self.previous)
        self.core._PENDING_GOAL_ROW.clear()

    _turn = loop_base.LoopGoalHook._turn
    _reply = loop_base.LoopGoalHook._reply

    def test_a_read_only_request_gets_no_goal_question(self):
        for prompt in (
            "lit explain the login redirect",
            "lit review the auth module",
            "lit research caching options",
            "lit 로그인 흐름 설명해줘",
        ):
            session = f"ro-{abs(hash(prompt))}"
            context = self._turn(prompt, session)
            self.assertNotIn("shows the user a goal question", context, prompt)
            self.assertNotIn("goal propose --loop", context, prompt)
            self.assertNotIn("Set goal for this lit-loop", self._reply(session), prompt)
            self.assertFalse((gp.goal_dir(self.ws) / "consent.json").exists(), prompt)

    def test_a_fix_request_still_gets_one(self):
        context = self._turn("lit fix the bug", "fix-1")
        self.assertIn("shows the user a goal question", context)


if __name__ == "__main__":
    unittest.main()
