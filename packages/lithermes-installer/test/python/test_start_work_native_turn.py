"""Backlog 9.146: `/start-work` must lead to a first work turn on a host that refuses plugin injection.

Hermes lets a plugin queue a turn only through ``PluginContext.inject_message``, and the TUI, the desktop and
the gateway accept it only with ``plugins.entries.<id>.allow_gateway_injection: true``, which LitHermes does
not turn on. When the host refuses, the run is armed but no model turn follows, so the card must end on the
word that does start it and that word must bind the armed run to the session.
"""

from __future__ import annotations

import inspect
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from .autonomy_test_support import pin_ask
    from .plugin_register_test_support import _FakeCtx, _load_plugin_package
except ImportError:
    from autonomy_test_support import pin_ask
    from plugin_register_test_support import _FakeCtx, _load_plugin_package

PLAN = "\n".join([
    "# Plan", "", "## Todos", "- [ ] 1. first row", "", "## Final verification wave", "- [x] F1. verify", "",
])


class _HostCtx(_FakeCtx):
    """A Hermes 0.21+ context: it has ``inject_message``; ``accept`` is what the host answers."""

    def __init__(self, accept):
        super().__init__()
        self.accept = accept
        self.injected = []
        self.hook_handlers = {}

    def register_hook(self, name, cb):
        super().register_hook(name, cb)
        self.hook_handlers[name] = cb

    def inject_message(self, content, role="user", *, session_key=None, origin=None):
        self.injected.append({"content": content, "session_key": session_key})
        return self.accept


class StartWorkOnAHostThatRefusesInjection(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(os.path.realpath(self._tmp.name))
        self.ws = base / "ws"
        (self.ws / "plans").mkdir(parents=True)
        (self.ws / "plans" / "p.md").write_text(PLAN, encoding="utf-8")
        self._cwd = os.getcwd()
        os.chdir(self.ws)
        self._env = patch.dict(os.environ, {"HERMES_HOME": str(base / "hermes-home")})
        self._env.start()
        pin_ask(base / "hermes-home")
        self.pkg = _load_plugin_package()
        self.pkg.autopilot.forget_all()

    def tearDown(self):
        self.pkg.autopilot.forget_all()
        self._env.stop()
        os.chdir(self._cwd)
        self._tmp.cleanup()

    def start(self, accept, **host_kwargs):
        ctx = _HostCtx(accept)
        self.pkg.register(ctx)
        handler = ctx.command_handlers["start-work"]
        return ctx, handler, handler(f"p --worktree {self.ws}", **host_kwargs)

    def turn(self, sid, text):
        return self.pkg._pre_llm_call(session_id=sid, user_message=text, platform="tui")

    def test_the_card_ends_on_the_word_that_starts_the_first_turn(self):
        _, _, card = self.start(accept=False)
        last = [line for line in card.splitlines() if line.strip()][-1]
        self.assertEqual(last, "Type `lit continue` to start the first work turn.")
        self.assertIn("allow_gateway_injection", card)
        self.assertNotIn("agent_message", card)

    def test_the_continue_word_binds_the_armed_run_and_resumes_it(self):
        self.start(accept=False)
        self.assertIsNone(self.pkg.autopilot.run_for_session("s-1"))

        result = self.turn("s-1", "lit continue")

        self.assertIsNotNone(self.pkg.autopilot.run_for_session("s-1"), "the run was not bound to this session")
        context = result["context"]
        self.assertIn("<lithermes-start-work-autopilot>", context)
        self.assertIn("<lithermes-lit-resume>", context)
        self.assertIn("p.md", context)

    def test_a_bare_lit_does_the_same(self):
        self.start(accept=False)
        self.turn("s-2", "lit")
        self.assertIsNotNone(self.pkg.autopilot.run_for_session("s-2"))

    def test_other_words_do_not_bind_the_run(self):
        self.start(accept=False)
        self.turn("s-3", "hello there")
        self.turn("s-3", "lit fix the typo in hello.txt")
        self.assertIsNone(self.pkg.autopilot.run_for_session("s-3"))

    def test_a_session_in_another_folder_does_not_take_the_run(self):
        self.start(accept=False)
        other = self.ws.parent / "other"
        other.mkdir()
        os.chdir(other)
        self.turn("s-4", "lit continue")
        self.assertIsNone(self.pkg.autopilot.run_for_session("s-4"))

    def test_a_host_that_accepts_the_turn_gets_no_notice_and_nothing_is_held(self):
        ctx, _, card = self.start(accept=True)
        self.assertEqual(len(ctx.injected), 1)
        self.assertNotIn("lit continue", card)
        self.assertNotIn("allow_gateway_injection", card)
        self.turn("s-5", "lit continue")
        self.assertIsNone(self.pkg.autopilot.run_for_session("s-5"))

    def test_the_korean_resume_word_binds_like_lit_resume(self):
        self.start(accept=False)
        self.turn("s-6", "lit 재개")
        self.assertIsNotNone(self.pkg.autopilot.run_for_session("s-6"))

    def test_a_held_run_binds_once_and_a_second_session_gets_nothing(self):
        self.start(accept=False)
        self.turn("s-7", "lit continue")
        self.assertIsNotNone(self.pkg.autopilot.run_for_session("s-7"))
        self.turn("s-8", "lit continue")
        self.assertIsNone(self.pkg.autopilot.run_for_session("s-8"))
        self.assertEqual(self.pkg.autopilot._UNBOUND, {})

    def test_the_run_binds_only_to_the_session_the_host_named_when_it_ran_the_command(self):
        ctx = _HostCtx(accept=False)
        self.pkg.register(ctx)
        ctx.command_handlers["start-work"](f"p --worktree {self.ws}", session_id="s-A", session_key="key-A")
        self.turn("s-B", "lit continue")
        self.assertIsNone(self.pkg.autopilot.run_for_session("s-B"))
        self.turn("s-A", "lit continue")
        self.assertIsNotNone(self.pkg.autopilot.run_for_session("s-A"))

    def test_an_unknown_session_folder_binds_nothing_and_keeps_the_run_held(self):
        self.start(accept=False)
        self.assertIsNone(self.pkg.autopilot.adopt_unbound("s-9", "lit continue", None))
        self.assertIsNone(self.pkg.autopilot.run_for_session("s-9"))
        self.assertEqual(len(self.pkg.autopilot._UNBOUND), 1)

    def test_a_held_envelope_of_a_re_armed_run_is_stale_and_binds_nothing(self):
        ctx, handler, _ = self.start(accept=False)
        run_dir = next(iter(self.pkg.autopilot._UNBOUND))
        self.pkg.core.command_start_work(f"p --worktree {self.ws} --resume")
        self.assertIsNone(self.pkg.autopilot.adopt_unbound("s-10", "lit continue", self.ws))
        self.assertIsNone(self.pkg.autopilot.run_for_session("s-10"))
        self.assertNotIn(run_dir, self.pkg.autopilot._UNBOUND)

    def test_only_the_eight_newest_held_runs_are_kept(self):
        autopilot = self.pkg.autopilot
        for number in range(autopilot.MAX_UNBOUND + 1):
            self.assertTrue(autopilot.hold_unbound(autopilot.envelope(Path(f"/nowhere/run-{number}"), "token")))
        self.assertEqual(len(autopilot._UNBOUND), autopilot.MAX_UNBOUND)
        self.assertNotIn("/nowhere/run-0", autopilot._UNBOUND)
        self.assertIn(f"/nowhere/run-{autopilot.MAX_UNBOUND}", autopilot._UNBOUND)

    def test_the_session_key_the_host_passes_to_the_handler_reaches_the_injection(self):
        handler = self.start(accept=True)[1]
        self.assertIn("session_key", inspect.signature(handler).parameters)
        ctx = _HostCtx(accept=True)
        self.pkg.register(ctx)
        ctx.command_handlers["start-work"](f"p --worktree {self.ws}", session_key="tui-key-9")
        self.assertEqual(ctx.injected[0]["session_key"], "tui-key-9")


if __name__ == "__main__":
    unittest.main()
