"""Row-10 parity: plan grants from `Scope roots:` lines (S14), watch and takeover (S15), and the
security list of the reference review (credential printers, code in program arguments, expanded verbs).
"""

from __future__ import annotations

import os
import sys
import unittest
from datetime import timedelta
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_ASSET_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "assets", "lithermes-plugin"))
if _ASSET_DIR not in sys.path:
    sys.path.insert(0, _ASSET_DIR)

import autopilot  # noqa: E402
import core  # noqa: E402

try:
    from . import test_start_work_autopilot as ask_base  # noqa: E402
    from . import test_start_work_zero_touch as zero_base  # noqa: E402
except ImportError:
    import test_start_work_autopilot as ask_base  # noqa: E402
    import test_start_work_zero_touch as zero_base  # noqa: E402


def _write(session, path):
    return autopilot.guard("write_file", {"path": str(path), "content": "x"}, session)


class S14ScopeRootsAsk(ask_base.AutopilotCase):
    def _plan(self, line, *, fenced=False):
        extra = ("```", line, "```") if fenced else (line,)
        self.write_plan(ask_base.plan_text(ask_base.ROWS_OPEN, extra=extra))

    def test_an_approved_scope_root_grants_writes_there(self):
        (self.outside / "shared").mkdir()
        self._plan(f"Scope roots: {self.outside / 'shared'} (write)")
        self.start()
        self.assertIsNone(_write(self.sid, self.outside / "shared" / "a.txt"))
        self.assertEqual(self.state()["boundaries"], [])

    def test_a_scope_line_changed_after_approval_grants_nothing(self):
        for name in ("shared", "other"):
            (self.outside / name).mkdir()
        self._plan(f"Scope roots: {self.outside / 'shared'} (write)")
        self.start()
        self._plan(f"Scope roots: {self.outside / 'other'} (write)")
        for name in ("shared", "other"):
            blocked = _write(self.sid, self.outside / name / "a.txt")
            self.assertIsNotNone(blocked, name)
            self.assertIn("refused", blocked["message"], name)
            self.assertIn("Scope roots", blocked["message"], name)
        self.assertEqual(self.state()["boundaries"], [])

    def test_a_fenced_scope_line_grants_nothing(self):
        (self.outside / "shared").mkdir()
        self._plan(f"Scope roots: {self.outside / 'shared'} (write)", fenced=True)
        self.start()
        self.assertIsNotNone(_write(self.sid, self.outside / "shared" / "a.txt"))

    def test_a_read_only_scope_root_grants_no_write(self):
        (self.outside / "shared").mkdir()
        self._plan(f"Scope roots: {self.outside / 'shared'} (read)")
        self.start()
        self.assertIsNotNone(_write(self.sid, self.outside / "shared" / "a.txt"))


class S14ScopeRootsZeroTouch(zero_base.ZeroTouchCase):
    def test_an_approved_scope_root_is_writable_and_a_changed_one_is_not(self):
        shared = self.base / "shared"
        shared.mkdir()
        self.write_plan(zero_base.plan_text(self.rows, extra=(f"Scope roots: {shared} (write)",)))
        self.start()
        self.assertIsNone(self.tool("write_file", {"path": str(shared / "a.txt"), "content": "x"}))
        self.write_plan(zero_base.plan_text(self.rows, extra=(f"Scope roots: {self.base / 'elsewhere'} (write)",)))
        self.assertIsNotNone(self.tool("write_file", {"path": str(shared / "b.txt"), "content": "x"}))


class S15WatchAndTakeover(ask_base.AutopilotCase):
    other = "second-session"

    def _age(self, minutes):
        state = self.state()
        when = (autopilot.utc_now() - timedelta(minutes=minutes)).isoformat()
        state["last_active"] = when
        state["events"] = [dict(event, at=when) for event in state.get("events", [])]
        autopilot._save(self.run_dir(), state)

    def test_another_session_may_read_but_not_write_while_the_owner_is_live(self):
        self.start()
        blocked = _write(self.other, self.ws / "src" / "a.mjs")
        self.assertIsNotNone(blocked)
        self.assertIn("belongs to another session", blocked["message"])
        self.assertIn("2 hours", blocked["message"])
        self.assertIn("belongs to another session", self.term("npm run build", session=self.other)["message"])
        self.assertIsNone(self.term("cat src/a.mjs", session=self.other))
        self.assertIsNone(autopilot.guard("read_file", {"path": str(self.ws / "src" / "a.mjs")}, self.other))
        self.assertEqual(self.state()["steps"], [], "nothing parked for the other session")

    def test_a_registered_helper_of_the_owner_is_guarded_as_before(self):
        self.start()
        autopilot.helper_started(self.sid, "child-x")
        self.assertIn("parked", self.term("npm publish", session="child-x")["message"])

    def test_a_live_run_is_never_taken_over(self):
        self.start()
        self._age(30)
        result = core.command_start_work(f"p --worktree {self.ws} --resume")
        handled, context = autopilot.prompt_turn(self.other, result["agent_message"])
        self.assertIn("not taken over", context)
        self.assertEqual(self.state()["session_id"], self.sid)

    def test_an_ended_or_idle_run_limits_nobody_and_can_be_taken_over(self):
        self.start()
        self._age(125)
        self.assertIsNone(_write(self.other, self.ws / "src" / "a.mjs"))
        result = core.command_start_work(f"p --worktree {self.ws} --resume")
        handled, context = autopilot.prompt_turn(self.other, result["agent_message"])
        self.assertNotIn("not taken over", context)
        self.assertIsNone(autopilot.run_for_session(self.sid), "the old owner no longer drives the run")
        state = autopilot.load(autopilot.run_for_session(self.other))
        self.assertEqual(state["session_id"], self.other)
        self.assertIn("taken_over", [event["event"] for event in state["events"]])

    def test_a_finalized_owner_session_frees_the_run(self):
        self.start()
        autopilot.session_finalize(self.sid)
        self.assertIsNone(_write(self.other, self.ws / "src" / "a.mjs"))


class SecurityListAsk(ask_base.AutopilotCase):
    REFUSED_OR_PARKED = (
        # 1. credential printers
        "git config --get-regexp url",
        "/usr/bin/env",
        '"printenv"',
        'p""rintenv',
        "env -u X printenv",
        "python3 -c 'import os;print(os.environ)'",
        "node -e 'console.log(process.env)'",
        # 2. code in program arguments with a forbidden command inside
        "awk 'BEGIN{system(\"git push\")}'",
        "perl -e 'system(\"git push\")'",
        "ruby -e 'system(\"git push\")'",
        "php -r 'system(\"git push\");'",
        "sed -n '1e git push' f.txt",
        "git -c alias.x='!git push' x",
        "git -c core.sshCommand='sh -c x' fetch",
        "busybox sh -c 'git push'",
        "xargs -n1 sh -c 'git push'",
        "watch git push",
        "tmux new 'git push'",
        "ssh host 'git push'",
        "env 'git' push",
        # 3. verbs built from expansion
        "x=push; git $x",
        "g=git; $g push",
        "${G:-git} push",
        "c='git push'; $c",
    )

    def test_each_string_is_refused_or_parked_never_run(self):
        self.start()
        for command in self.REFUSED_OR_PARKED:
            with self.subTest(command=command):
                self.assertIsNotNone(self.term(command), command)

    def test_credential_dumps_are_refused_not_parked(self):
        self.start()
        for command in self.REFUSED_OR_PARKED[:7]:
            with self.subTest(command=command):
                self.assertIn("refused this call", (self.term(command) or {"message": "ran"})["message"], command)
        self.assertEqual(self.state()["steps"], [])

    def test_plain_forms_are_not_refused(self):
        # Ask mode parks whatever is not a known read (as before this row); the new rules refuse none of these.
        (self.ws / "f.txt").write_text("a b\n", encoding="utf-8")
        self.start()
        for command in ("awk '{print $1}' f.txt", "sed -n 1p f.txt", "echo $HOME", 'cat "$FILE"', "git config --get user.name"):
            with self.subTest(command=command):
                self.assertNotIn("refused this call", (self.term(command) or {"message": ""})["message"], command)


class SecurityListZeroTouch(zero_base.ZeroTouchCase):
    def test_each_string_is_refused(self):
        self.start()
        for command in SecurityListAsk.REFUSED_OR_PARKED:
            with self.subTest(command=command):
                blocked = self.term(command)
                self.assertIsNotNone(blocked, command)
                self.assertIn("did not run (", blocked["message"], command)

    def test_plain_forms_still_run(self):
        self.start()
        for command in ("awk '{print $1}' file.txt", "sed -n 1p file.txt", "echo $HOME", "set -e", "export FOO=1",
                        "git config --get user.name", "python3 -c 'import os;print(os.environ.get(\"HOME\"))'"):
            with self.subTest(command=command):
                self.assertIsNone(self.term(command), command)


try:
    from .test_bounded_autopilot import _AutopilotCase as _PluginCase  # noqa: E402
except ImportError:
    from test_bounded_autopilot import _AutopilotCase as _PluginCase  # noqa: E402


class R12Why(_PluginCase):
    def setUp(self):
        super().setUp()
        before = os.getcwd()
        os.chdir(self.ws)
        self.addCleanup(os.chdir, before)

    def run_cli(self, *argv):
        import argparse
        import contextlib
        import io

        parser = argparse.ArgumentParser()
        self.pkg._setup_lithermes_cli(parser)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = self.pkg._handle_lithermes_cli(parser.parse_args(list(argv)))
        return code, out.getvalue()

    def _tree(self):
        return sorted((str(p), p.stat().st_mtime_ns) for p in self.ws.rglob("*"))

    def test_a_lit_prompt_names_its_route_rule_runner_up_and_plan(self):
        code, text = self.run_cli("why", "lit fix the flaky test")
        self.assertEqual(code, 0, text)
        self.assertIn("prompt: lit fix the flaky test", text)
        self.assertIn("route: litwork", text)
        self.assertIn("rule: ", text)
        self.assertIn("runner-up: ", text)
        self.assertIn("skill plan: ", text)

    def test_only_80_characters_are_shown_and_control_characters_are_blanked(self):
        prompt = "lit " + "x" * 300 + "\x1b[31m"
        code, text = self.run_cli("why", prompt)
        line = next(row for row in text.splitlines() if row.startswith("prompt: "))
        self.assertLessEqual(len(line) - len("prompt: "), 80)
        self.assertNotIn("\x1b", text)

    def test_why_writes_no_state(self):
        before = self._tree()
        self.run_cli("why", "lit make a deck about sales")
        self.assertEqual(self._tree(), before)

    def test_an_empty_prompt_is_a_usage_error(self):
        code, text = self.run_cli("why", "")
        self.assertNotEqual(code, 0)
        self.assertIn("Usage", text)

    def test_a_prompt_without_lit_names_the_suggestion_rules(self):
        code, text = self.run_cli("why", "PPT 말고 보고서로 정리해줘")
        self.assertEqual(code, 0, text)
        self.assertIn("route: none", text)
        self.assertNotIn("route: lit-pptx", text)


class M03CompactForm(unittest.TestCase):
    def setUp(self):
        import tempfile
        from unittest.mock import patch

        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        env = patch.dict(os.environ, {"HERMES_HOME": self._tmp.name})
        env.start()
        self.addCleanup(env.stop)
        import auto_handoff

        self.ah = auto_handoff

    def test_on_with_a_percent_and_compact_turns_it_on_and_says_hermes_cannot_compact(self):
        line = self.ah.run_command("on 60 compact", env={})
        self.assertIn("Automatic handoff is ON at 60%", line)
        self.assertIn("`compact` cannot compact for you", line)
        self.assertIn(self.ah.NO_COMPACT_REASON, line)

    def test_compact_without_a_percent_changes_nothing(self):
        line = self.ah.run_command("on compact", env={})
        self.assertIn("Which percent", line)
        self.assertIn("automatic handoff: off", self.ah.run_command("status", env={}).lower())


if __name__ == "__main__":
    unittest.main()
