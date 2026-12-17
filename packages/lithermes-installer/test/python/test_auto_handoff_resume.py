"""Resume after compaction: a manual compaction during a start-work run or an active lit-loop goal asks Hermes
for exactly one "read the handoff and continue" turn, and every line the user sees is true.

Everything here runs against a scratch Hermes home and a scratch working directory. The plugin context is a
fake with the Hermes 0.21+ ``inject_message`` / ``session_surface`` / ``post_message`` shape. No network, no
real Hermes config, no model call.
"""

from __future__ import annotations

import types
from pathlib import Path
from unittest.mock import patch

try:
    from .test_auto_handoff import COMPACT_LINE
    from .test_auto_handoff_save import SaveCase
except ImportError:
    from test_auto_handoff import COMPACT_LINE
    from test_auto_handoff_save import SaveCase


class Ctx:
    def __init__(self, surface="cli", inject=True, accepts=True):
        self.surface = surface
        self.injected = []
        self.posted = []
        if inject:
            def inject_message(content, role="user", *, session_key=None, origin=None):
                self.injected.append({"content": content, "role": role, "session_key": session_key})
                return accepts
            self.inject_message = inject_message

    def session_surface(self):
        return self.surface

    def post_message(self, text):
        self.posted.append(text)
        return types.SimpleNamespace(ok=True, error="")


class ResumeCase(SaveCase):
    def setUp(self):
        super().setUp()
        self.ctx = Ctx()
        self.ah.bind(self.ctx)
        self.runs: set[str] = set()
        self.goals: set[str] = set()
        autopilot = self.ah._workflow()
        self._runs = patch.object(
            autopilot, "run_for_session", lambda sid: Path("/run") if sid in self.runs else None
        )
        self._runs.start()
        runtime = self.ah._siblings()[0]._litgoal()[1]
        self._goals = patch.object(
            runtime, "get_active",
            lambda workspace, sid="": types.SimpleNamespace(status="active") if sid in self.goals else None,
        )
        self._goals.start()

    def tearDown(self):
        self._goals.stop()
        self._runs.stop()
        super().tearDown()

    def use(self, ctx):
        self.ctx = ctx
        self.ah.bind(ctx)

    def compact(self, old=None, new=None, reason="manual"):
        self.ah.post_compaction(
            session_id=new or self.new_sid, old_session_id=old or self.sid, kind="summarize",
            reason=reason, before_tokens=100_000, after_tokens=20_000, messages_removed=30,
        )


class ResumeOncePerCrossing(ResumeCase):
    def test_a_manual_compaction_during_a_run_asks_for_one_resume_turn(self):
        self.runs.add(self.sid)
        self.finish_turn(100_000)
        self.compact()
        self.assertEqual(len(self.ctx.injected), 1)
        turn = self.ctx.injected[0]
        self.assertEqual(turn["role"], "user")
        self.assertEqual(
            turn["content"],
            f"LitHermes resume after compaction: Read .hermes/lithermes/handoff/auto-{self.sid}.md and continue "
            "the current row of the start-work run.",
        )
        self.assertEqual(self.ctx.posted, [])

    def test_a_second_compaction_without_a_new_crossing_resumes_nothing(self):
        self.runs.add(self.sid)
        self.finish_turn(100_000)
        self.compact()
        self.compact(old=self.new_sid, new=f"{self.new_sid}-2")
        self.compact()
        self.assertEqual(len(self.ctx.injected), 1)

    def test_a_new_crossing_resumes_once_more(self):
        self.runs.add(self.sid)
        self.finish_turn(100_000)
        self.compact()
        self.runs.add(self.new_sid)
        self.finish_turn(100_000, sid=self.new_sid)
        self.compact(old=self.new_sid, new=f"{self.new_sid}-2")
        self.assertEqual(len(self.ctx.injected), 2)

    def test_an_active_lit_loop_goal_resumes_too(self):
        self.goals.add(self.sid)
        self.finish_turn(100_000)
        self.compact()
        self.assertEqual(len(self.ctx.injected), 1)
        self.assertIn("the current row of the lit-loop goal.", self.ctx.injected[0]["content"])

    def test_the_resume_turn_carries_the_reload_digest(self):
        self.runs.add(self.sid)
        self.finish_turn(100_000)
        self.compact()
        self.assertIn("<lithermes-auto-save-reload", self.reload_block())


class NoResume(ResumeCase):
    def test_without_a_run_or_goal_nothing_resumes(self):
        self.finish_turn(100_000)
        self.compact()
        self.assertEqual(self.ctx.injected, [])
        self.assertEqual(self.ctx.posted, [])

    def test_an_automatic_compaction_inside_a_turn_is_never_interrupted(self):
        self.runs.add(self.sid)
        for reason in ("pre_api", "post_tool", "turn_start_threshold", "idle", "overflow", "unknown", ""):
            self.finish_turn(100_000)
            self.compact(reason=reason)
        self.assertEqual(self.ctx.injected, [])
        self.assertEqual(self.ctx.posted, [])

    def test_a_compaction_without_any_crossing_resumes_nothing(self):
        self.runs.add(self.sid)
        self.finish_turn(20_000)
        self.compact()
        self.assertEqual(self.ctx.injected, [])

    def test_the_save_switched_off_and_no_directive_means_no_crossing(self):
        self.runs.add(self.sid)
        self.ah.run_command("save off")
        self.finish_turn(100_000)
        self.compact()
        self.assertEqual(self.ctx.injected, [])


class HonestWhenHermesRefuses(ResumeCase):
    def test_outside_the_cli_without_the_opt_in_no_turn_is_asked_and_a_notice_says_why(self):
        self.use(Ctx(surface="tui"))
        self.runs.add(self.sid)
        self.finish_turn(100_000)
        self.compact()
        self.assertEqual(self.ctx.injected, [])
        self.assertEqual(len(self.ctx.posted), 1)
        notice = self.ctx.posted[0]
        self.assertIn("could not start the next turn", notice)
        self.assertIn("allow_gateway_injection: true", notice)
        self.assertIn("type continue to resume the start-work run", notice)

    def test_the_operators_opt_in_lets_the_tui_take_the_turn(self):
        (self.home / "config.yaml").write_text(
            "plugins:\n  entries:\n    lithermes:\n      allow_gateway_injection: true\n", encoding="utf-8"
        )
        self.use(Ctx(surface="tui"))
        self.runs.add(self.sid)
        self.finish_turn(100_000)
        self.compact()
        self.assertEqual(len(self.ctx.injected), 1)

    def test_a_host_without_inject_message_says_so_once(self):
        self.use(Ctx(inject=False))
        self.runs.add(self.sid)
        self.finish_turn(100_000)
        self.compact()
        self.compact()
        self.assertEqual(len(self.ctx.posted), 1)
        self.assertIn(self.ah.NO_INJECT_REASON, self.ctx.posted[0])

    def test_a_refused_injection_is_reported_not_hidden(self):
        self.use(Ctx(accepts=False))
        self.runs.add(self.sid)
        self.finish_turn(100_000)
        self.compact()
        self.assertEqual(len(self.ctx.injected), 1)
        self.assertEqual(len(self.ctx.posted), 1)
        self.assertIn("Hermes did not accept the turn", self.ctx.posted[0])

    def test_a_raising_host_never_breaks_compaction(self):
        ctx = Ctx()
        ctx.inject_message = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
        self.use(ctx)
        self.runs.add(self.sid)
        self.finish_turn(100_000)
        self.compact()
        self.assertEqual(len(self.ctx.posted), 1)


class Directive(ResumeCase):
    def directive(self):
        self.turn_on(60)
        self.observe(130_000)
        return self.ask()

    def test_without_a_run_the_wording_stays(self):
        block = self.directive()
        self.assertIn(COMPACT_LINE, block)
        self.assertIn("After that, carry on with the user's request.", block)

    def test_with_a_run_it_continues_and_never_stops_work(self):
        self.runs.add(self.sid)
        block = self.directive()
        self.assertNotIn("Do not start any other work", block)
        self.assertNotIn(COMPACT_LINE, block)
        self.assertIn("Then go straight on with the current row of the start-work run.", block)
        self.assertIn("Do not end the turn to wait for compaction", block)
        self.assertIn(
            "Handoff saved. LitHermes cannot start compaction; Hermes compacts on its own threshold, and after a "
            "/compact the start-work run resumes by itself.",
            block,
        )

    def test_with_a_goal_and_no_way_to_resume_the_line_says_type_continue(self):
        self.use(Ctx(surface="tui"))
        self.goals.add(self.sid)
        block = self.directive()
        self.assertIn("After a /compact, type continue to resume the lit-loop goal:", block)
        self.assertIn("allow_gateway_injection: true", block)
        self.assertNotIn("resumes by itself", block)

    def test_the_written_handoff_is_what_the_resume_turn_names(self):
        self.ah.run_command("save off")
        self.runs.add(self.sid)
        block = self.directive()
        self.write_handoff(self.nonce_of(block))
        self.compact()
        self.assertEqual(len(self.ctx.injected), 1)
        self.assertIn("Read HANDOFF.md and continue the current row of the start-work run.", self.ctx.injected[0]["content"])
        self.compact()
        self.assertEqual(len(self.ctx.injected), 1)


class StatusAndDoctor(ResumeCase):
    def test_a_host_without_the_api_is_named_in_status_and_doctor(self):
        self.ah._CTX[0] = None
        diagnostics = __import__(self.pkg.__name__ + ".diagnostics", fromlist=["x"])
        status = diagnostics.status_report("0.21.3")
        self.assertIn(f"Resume after compaction: unavailable ({self.ah.NO_INJECT_REASON})", status)
        self.assertIn("LitHermes cannot start compaction", status)
        lines, _ = diagnostics.doctor_report("0.21.3")
        line = next(line for line in lines if "Resume after compaction" in line)
        self.assertTrue(line.startswith("[NOTE] Resume after compaction: unavailable"), line)
        self.assertIn(self.ah.NO_COMPACT_REASON, line)

    def test_a_native_host_names_where_the_turn_works(self):
        line = self.ah.resume_status_line()
        self.assertIn("classic CLI only", line)
        self.assertIn("allow_gateway_injection: true", line)
        self.assertIn("LitHermes cannot start compaction", line)
        self.assertIn("Resume after compaction", self.ah.run_command("status"))


class HostWiring(ResumeCase):
    def test_the_registered_post_compaction_hook_asks_for_the_turn(self):
        class Registered(Ctx):
            def __init__(self):
                super().__init__()
                self.callbacks = {}

            def register_hook(self, name, cb):
                self.callbacks[name] = cb

            def __getattr__(self, name):
                if name.startswith("register_"):
                    return lambda *a, **k: None
                raise AttributeError(name)

        ctx = Registered()
        self.pkg.register(ctx)
        self.ctx = ctx
        self.runs.add(self.sid)
        self.finish_turn(100_000)
        ctx.callbacks["post_compaction"](
            session_id=self.new_sid, old_session_id=self.sid, kind="summarize", reason="manual",
            before_tokens=1, after_tokens=1, messages_removed=1,
        )
        self.assertEqual(len(ctx.injected), 1)
