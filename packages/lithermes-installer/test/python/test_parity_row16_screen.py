"""Row 16 part 2: the card and the evidence view (H01, H03, H08, X27-X34)."""

from __future__ import annotations

import hashlib
import importlib.util
import os
import unittest
from pathlib import Path

_ASSET = Path(__file__).resolve().parents[2] / "assets" / "lithermes-plugin"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, _ASSET / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class H01Status(unittest.TestCase):
    def setUp(self):
        self.facts = _load("screen_facts")

    def test_reported_fields_show_and_a_million_token_window_reads_1m(self):
        shown = self.facts.status_bits({
            "model": "gpt-6.3", "prompt_tokens": 400_000, "context_length": 1_000_000,
            "five_hour": 20, "weekly": 60, "branch": "fix/totals", "last_prompt": "plot the curve",
        })
        self.assertEqual(shown["model"], "gpt-6.3")
        self.assertEqual(shown["window"], "1m")
        self.assertEqual(shown["context"], 40.0)
        self.assertEqual(shown["five_hour"], 20)
        self.assertEqual(shown["weekly"], 60)
        self.assertEqual(shown["branch"], "fix/totals")
        self.assertIn("plot the curve", shown["prompt"])

    def test_missing_limits_are_left_out(self):
        shown = self.facts.status_bits({"model": "gpt-6.3", "prompt_tokens": 10, "context_length": 200_000})
        self.assertEqual(shown["window"], "200k")
        self.assertNotIn("five_hour", shown)
        self.assertNotIn("weekly", shown)
        self.assertNotIn("run_out", shown)

    def test_a_fast_window_warns_in_whole_hours(self):
        shown = self.facts.status_bits({
            "five_hour": 80, "five_hour_elapsed_s": 3600, "five_hour_window_s": 5 * 3600,
        })
        self.assertIn("1h", shown["run_out"])

    def test_a_slow_window_that_lasts_until_reset_warns_nothing(self):
        shown = self.facts.status_bits({
            "five_hour": 10, "five_hour_elapsed_s": 4 * 3600, "five_hour_window_s": 5 * 3600,
        })
        self.assertNotIn("run_out", shown)

    def test_a_long_prompt_is_clipped_and_controls_become_spaces(self):
        shown = self.facts.status_bits({"last_prompt": "a\x1b[2J" + ("b" * 300)})
        self.assertLess(len(shown["prompt"]), 80)
        self.assertNotIn("\x1b", shown["prompt"])
        self.assertTrue(shown["prompt"].endswith("…"))


class H03Turn(unittest.TestCase):
    def setUp(self):
        self.facts = _load("screen_facts")

    def test_two_requests_sum_to_the_turn_and_the_cache_rate(self):
        line = self.facts.turn_line([
            {"input": 1000, "created": 200, "read": 8000},
            {"input": 500, "created": 0, "read": 9000},
        ])
        self.assertEqual(line, "turn +1.7k · cache 91%")

    def test_no_usage_hides_the_segment(self):
        self.assertIsNone(self.facts.turn_line([]))

    def test_usage_without_cache_fields_shows_weight_only(self):
        self.assertEqual(self.facts.turn_line([{"input": 950}]), "turn +950")

    def test_a_bad_count_is_zero_and_does_not_raise(self):
        self.assertIsNone(self.facts.turn_line([{"input": -4, "read": "no", "created": None}]))
        self.assertIsNone(self.facts.turn_line([{"input": "many"}]))


class H08Wait(unittest.TestCase):
    def setUp(self):
        self.facts = _load("screen_facts")

    def test_parked_steps_with_an_open_task_do_not_say_your_turn(self):
        label = self.facts.wait_state(parked=2, runnable=2, open_tasks=1, blocked=0)
        self.assertEqual(label["text"], "2 parked")
        self.assertFalse(label["your_turn"])

    def test_a_blocked_plan_with_a_runnable_park_asks_for_approval(self):
        label = self.facts.wait_state(parked=1, runnable=1, open_tasks=2, blocked=2)
        self.assertEqual(label["text"], "paused · approval needed")

    def test_a_blocked_plan_with_nothing_runnable_waits_on_you(self):
        label = self.facts.wait_state(parked=1, runnable=0, open_tasks=1, blocked=1)
        self.assertEqual(label["text"], "paused · waiting on you")
        self.assertTrue(label["amber"])

    def test_a_reply_that_opens_waiting_on_user_is_your_turn(self):
        label = self.facts.wait_state(parked=0, runnable=0, open_tasks=0, blocked=0, reply="WAITING-ON-USER: the key")
        self.assertEqual(label["text"], "YOUR TURN")
        self.assertTrue(label["your_turn"])

    def test_an_approval_clears_the_wait(self):
        label = self.facts.wait_state(parked=0, runnable=0, open_tasks=1, blocked=0, reply="approved")
        self.assertEqual(label["text"], "")
        self.assertFalse(label["your_turn"])

    def test_a_closing_question_is_not_your_turn(self):
        label = self.facts.wait_state(reply="All done, shall we continue?")
        self.assertEqual(label["text"], "")
        self.assertFalse(label["your_turn"])

    def test_a_blocked_prefix_is_not_your_turn(self):
        label = self.facts.wait_state(reply="BLOCKED: the key")
        self.assertEqual(label["text"], "")
        self.assertFalse(label["your_turn"])


class X27Quiet(unittest.TestCase):
    def setUp(self):
        self.facts = _load("screen_facts")

    def test_twelve_silent_minutes_names_the_quiet_row(self):
        self.assertEqual(self.facts.quiet_for(12 * 60), "quiet for 12m")

    def test_nine_silent_minutes_stay_plain(self):
        self.assertIsNone(self.facts.quiet_for(9 * 60))


class X28Evidence(unittest.TestCase):
    def setUp(self):
        self.facts = _load("screen_facts")

    def test_criteria_list_every_row_and_the_evidence_on_the_ones_that_passed(self):
        text = self.facts.evidence_text({"criteria": [
            {"text": "rows kept", "status": "pass", "evidence": "R1"},
            {"text": "rows kept again", "status": "pass", "evidence": "R2"},
            {"text": "still open", "status": "pending"},
        ]})
        self.assertIn("criteria and evidence", text)
        self.assertEqual(text.count("rows kept"), 2)
        self.assertIn("R1", text)

    def test_a_quiet_lane_is_named(self):
        text = self.facts.evidence_text({"lanes": [
            {"name": "review", "state": "running", "silent_s": 30},
            {"name": "docs", "state": "running", "silent_s": 12 * 60},
        ]})
        self.assertIn("review", text)
        self.assertIn("quiet for 12m", text)

    def test_a_gate_outcome_is_listed(self):
        text = self.facts.evidence_text({"gates": [{"name": "receipt", "outcome": "warned"}]})
        self.assertIn("receipt", text)
        self.assertIn("warned", text)

    def test_printing_the_view_does_not_change_a_file(self):
        import tempfile
        root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        decoy = root / "keep.txt"
        decoy.write_text("stay", encoding="utf-8")
        before = hashlib.sha256(decoy.read_bytes()).hexdigest()
        self.facts.evidence_text(self.facts.load_view(root))
        self.assertEqual(hashlib.sha256(decoy.read_bytes()).hexdigest(), before)

    def test_an_empty_project_says_each_section_is_empty(self):
        text = self.facts.evidence_text({})
        self.assertEqual(text.count("empty"), 3)
        self.assertIn("lanes", text)
        self.assertIn("gates", text)

    def test_control_bytes_are_blanked_before_printing(self):
        text = self.facts.evidence_text({
            "criteria": [{"text": "ok\x1b[31m", "status": "pass\x07", "evidence": "R\x9b1"}],
            "lanes": [{"name": "la\x1b[31mRED\x07ne", "state": "running", "silent_s": 11 * 60}],
            "gates": [{"name": "g\x1b]8;;http://x\x07", "outcome": "pass"}],
        })
        self.assertNotIn("\x1b", text)
        self.assertNotIn("\x07", text)
        self.assertNotIn("\x9b", text)
        self.assertIn("quiet for 11m", text)

    def test_a_real_goal_fills_the_view_without_an_evidence_file(self):
        import tempfile
        root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        session = root / ".hermes" / "lithermes" / "litgoal" / "sessions" / "s1"
        session.mkdir(parents=True)
        (session / "goals.json").write_text(
            '{"active_goal_id":"g1","goals":[{"id":"g1","criteria":[{"scenario":"rows kept","status":"pass","evidence":[{"ref":"R1"}]}]}]}',
            encoding="utf-8",
        )
        (session / "gate.json").write_text('{"open":false,"reasons":["missing proof"]}', encoding="utf-8")
        stage = root / ".hermes" / "lithermes" / "workflow-stage"
        stage.mkdir(parents=True)
        (stage / "one.json").write_text('{"family":"review","stage":"work"}', encoding="utf-8")
        self.assertFalse((root / ".hermes" / "lithermes" / "evidence.json").exists())
        text = self.facts.evidence_text(self.facts.load_view(root))
        self.assertIn("rows kept", text)
        self.assertIn("R1", text)
        self.assertIn("review", text)
        self.assertIn("missing proof", text)


class X29Toasts(unittest.TestCase):
    def setUp(self):
        self.book = _load("screen_facts").ToastBook()

    def test_a_discipline_starting_toasts_once(self):
        self.assertIsNone(self.book.push("s", {}, 0))
        self.assertEqual(self.book.push("s", {"discipline": "lit-loop"}, 10), "lit-loop")

    def test_a_stage_change_toasts_the_new_stage(self):
        self.book.push("s", {"stage": "RED"}, 0)
        self.assertIn("GREEN", self.book.push("s", {"stage": "GREEN"}, 5))

    def test_three_changes_in_one_second_are_one_toast(self):
        self.book.push("s", {}, 0)
        self.book.push("s", {"discipline": "lit-loop"}, 1)
        self.book.push("s", {"stage": "GREEN"}, 1.2)
        text = self.book.push("s", {"goal": "export"}, 1.4)
        self.assertEqual(self.book.gaps("s"), 1)
        self.assertIn("+2 more", text)

    def test_the_same_status_again_toasts_nothing(self):
        self.book.push("s", {"discipline": "lit-loop"}, 0)
        self.book.push("s", {"discipline": "lit-loop"}, 2)
        self.assertIsNone(self.book.push("s", {"discipline": "lit-loop"}, 4))

    def test_the_spinner_line_names_the_workflow_and_the_count(self):
        self.assertEqual(_load("screen_facts").spinner_line("lit-loop", 2, 5), "lit-loop 2/5")


class X30Restart(unittest.TestCase):
    def setUp(self):
        self.facts = _load("screen_facts")

    def test_a_newer_install_asks_for_a_restart(self):
        self.assertEqual(self.facts.restart_chip("9.9.9", "9.9.10"), "restart to 9.9.10")

    def test_an_older_install_shows_nothing(self):
        self.assertIsNone(self.facts.restart_chip("9.9.10", "9.9.9"))

    def test_the_same_version_shows_nothing(self):
        self.assertIsNone(self.facts.restart_chip("9.9.9", "9.9.9"))

    def test_an_unreadable_version_shows_nothing(self):
        self.assertIsNone(self.facts.restart_chip("9.9.9", "latest"))

    def test_after_restart_the_chip_is_gone(self):
        self.assertIsNone(self.facts.restart_chip("9.9.10", "9.9.10"))


class X31Handoff(unittest.TestCase):
    def setUp(self):
        self.mark = _load("screen_facts").handoff_mark

    def test_on_at_60_shows_the_percent(self):
        self.assertEqual(self.mark(True, 60, ""), "handoff@60%")

    def test_a_percent_of_150_warns(self):
        self.assertEqual(self.mark(False, None, "percent 150"), "handoff ⚠")

    def test_off_shows_nothing(self):
        self.assertIsNone(self.mark(False, None, ""))


class X32Sessions(unittest.TestCase):
    def test_other_sessions_drop_the_current_one_and_keep_ended(self):
        rows = _load("screen_facts").other_sessions([
            {"session": "me", "run": "run", "ended": False},
            {"session": "old", "ended": True},
            {"session": "peer", "ended": False},
        ], "me")
        self.assertEqual([row["name"] for row in rows], ["old", "peer"])
        self.assertEqual(rows[0]["state"], "ended")
        self.assertEqual(rows[1]["state"], "idle")

    def test_sessions_and_panes_keep_running_idle_and_ended(self):
        rows = _load("screen_facts").project_rows([
            {"name": "other", "state": "running", "kind": "session"},
            {"name": "pane-1", "state": "idle", "kind": "pane"},
            {"name": "old", "state": "ended", "kind": "session"},
            {"name": "nope", "state": "asleep"},
        ])
        self.assertEqual([row["state"] for row in rows], ["running", "idle", "ended"])
        self.assertEqual(rows[1]["kind"], "pane")


# The card's other-session rows, read the way Hermes loads the plugin: as a package, with the payload folder
# not on sys.path. A bare `import workflow_cmds` fails there and the rows vanish; the flat tests above hide it.
_PACKAGE_PROBE = r"""
import importlib.util, json, sys, time
from pathlib import Path
asset, workspace, home = sys.argv[1:4]
spec = importlib.util.spec_from_file_location("lithermes_plugin", Path(asset) / "__init__.py", submodule_search_locations=[asset])
pkg = importlib.util.module_from_spec(spec)
sys.modules["lithermes_plugin"] = pkg
spec.loader.exec_module(pkg)
assert asset not in sys.path
from lithermes_plugin import tui_card
rows = tui_card._project_rows({"workspace": Path(workspace), "home": home}, "me")
print(json.dumps(rows))
"""


class X32PackageRows(unittest.TestCase):
    def test_package_import_keeps_other_session_rows(self):
        import json
        import subprocess
        import sys
        import tempfile

        with tempfile.TemporaryDirectory() as base:
            workspace = Path(base) / "project"
            home = Path(base) / "home"
            sessions = workspace / ".hermes" / "lithermes" / "litgoal" / "sessions"
            goals = {
                "sess-live": {"goals": [{"id": "g1", "objective": "ship", "status": "active"}], "active_goal_id": "g1"},
                "sess-done": {"goals": [{"id": "g1", "objective": "old", "status": "complete"}], "active_goal_id": "g1"},
            }
            for name, data in goals.items():
                (sessions / name).mkdir(parents=True)
                (sessions / name / "goals.json").write_text(json.dumps(data), encoding="utf-8")
            home.mkdir()
            result = subprocess.run(
                [sys.executable, "-I", "-B", "-c", _PACKAGE_PROBE, str(_ASSET), str(workspace), str(home)],
                capture_output=True, text=True, cwd=base, timeout=60,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = json.loads(result.stdout.strip().splitlines()[-1])
            self.assertEqual({row["name"]: row["state"] for row in rows}, {"sess-live": "idle", "sess-done": "ended"})


class X32SessionsCli(unittest.TestCase):
    def test_sessions_cli_prints_running_idle_and_ended(self):
        import contextlib
        import io
        import sys
        import time

        sys.path.insert(0, str(_ASSET))
        try:
            cmds = _load("workflow_cmds")
        finally:
            sys.path.remove(str(_ASSET))
        now = time.time()
        rows = [
            {"session": "sess-run", "seen": now, "run": "run", "goal": "", "ended": False},
            {"session": "sess-idle", "seen": now, "run": "", "goal": "ship", "ended": False},
            {"session": "sess-done", "seen": now, "run": "", "goal": "old", "ended": True},
        ]
        seen = {}
        original = cmds.session_rows

        def fake_rows(_workspace, include_ended=False):
            seen["ended"] = include_ended
            return rows

        cmds.session_rows = fake_rows
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(cmds.sessions_cli(None), 0)
        finally:
            cmds.session_rows = original
        self.assertTrue(seen["ended"], "ended sessions are listed too")
        text = out.getvalue()
        self.assertIn("state", text.splitlines()[0])
        for name, state in (("sess-run", "running"), ("sess-idle", "idle"), ("sess-done", "ended")):
            line = next(line for line in text.splitlines() if line.startswith(name))
            self.assertIn(f" {state} ", f"{line} ")


class X33Look(unittest.TestCase):
    def setUp(self):
        self.look = _load("screen_facts").app_look

    def test_an_app_with_look_on_moves(self):
        self.assertEqual(self.look("on", "desktop"), {"theme": True, "motion": True})

    def test_still_keeps_the_look_and_drops_motion(self):
        shown = self.look("still", "desktop")
        self.assertTrue(shown["theme"])
        self.assertFalse(shown["motion"])

    def test_off_leaves_the_host_theme_alone(self):
        self.assertEqual(self.look("off", "desktop"), {"theme": False, "motion": False})

    def test_a_terminal_draws_no_look(self):
        self.assertEqual(self.look("on", "tui"), {"theme": False, "motion": False})


class X34Depth(unittest.TestCase):
    def test_no_color_and_a_forced_16_follow_the_ladder(self):
        hud = _load("hud_card")
        plain, _why = hud.card_depth("cli", {"TERM": "xterm-256color", "COLORTERM": "truecolor", "NO_COLOR": "1", "LANG": "en_US.UTF-8"})
        self.assertIsNone(plain)
        depth, why = hud.card_depth("cli", {
            "TERM": "xterm-256color", "COLORTERM": "truecolor", "LITHERMES_HUD_COLOR_DEPTH": "16", "LANG": "en_US.UTF-8",
        })
        self.assertEqual(depth, "16", why)
        text = hud.render({"goal": {"title": "Export"}}, "lit-loop", "cli", {
            "TERM": "xterm-256color", "COLORTERM": "truecolor", "LITHERMES_HUD_COLOR_DEPTH": "16", "LANG": "en_US.UTF-8",
        })
        self.assertNotIn("38;2;", text)
        self.assertIn("\x1b[", text)


class ScreenWiring(unittest.TestCase):
    def test_the_loaded_version_is_fixed_at_import_and_survives_reset(self):
        card = _load("tui_card")
        self.assertTrue(card._LOADED_VERSION)
        loaded = card._LOADED_VERSION
        card.reset()
        self.assertEqual(card._loaded_version(), loaded)

    def test_a_prompt_secret_is_redacted_before_it_is_stored(self):
        card = _load("tui_card")
        card.reset()
        card.note_prompt("s-row16", "use token=sk-live-secret-value please")
        stored = card._FACTS["s-row16"]["prompt"]
        self.assertNotIn("sk-live-secret-value", stored)
        self.assertIn("REDACTED_SECRET", stored)

    def test_a_status_change_lands_on_the_card_toast(self):
        card = _load("tui_card")
        card.reset()
        self.assertIsNone(card.note_status("s-row16", {"discipline": "lit-loop"}, 0))
        self.assertEqual(card.note_status("s-row16", {"discipline": "lit-plan"}, 10), "lit-plan")
        self.assertEqual(card._FACTS["s-row16"]["toast"], "lit-plan")

    def test_the_pane_look_comes_from_the_host_home(self):
        import tempfile
        spec = importlib.util.spec_from_file_location(
            "row16_plugin_api", _ASSET / "dashboard" / "plugin_api.py"
        )
        api = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(api)
        home = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(home, ignore_errors=True))
        folder = home / "lithermes"
        folder.mkdir()
        (folder / "tui-card.json").write_text('{"mode":"still"}', encoding="utf-8")
        facts = _load("screen_facts")
        from unittest import mock
        with mock.patch.object(api, "_hermes_home", return_value=home):
            stamped = api._with_look({"goal": None})
        self.assertEqual(stamped["look"], "still")
        self.assertEqual(stamped["theme"], facts.app_look("still", "desktop")["theme"])
        self.assertEqual(stamped["motion"], facts.app_look("still", "desktop")["motion"])
        self.assertTrue(stamped["theme"])
        self.assertFalse(stamped["motion"])


class EvidenceCommand(unittest.TestCase):
    def test_the_command_is_in_help_and_prints_three_sections_without_writing(self):
        import tempfile
        from plugin_register_test_support import _load_plugin_package
        pkg = _load_plugin_package()
        parser = __import__("argparse").ArgumentParser()
        pkg._setup_lithermes_cli(parser)
        help_text = parser.format_help()
        self.assertIn("evidence", help_text)
        root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        decoy = root / "keep.txt"
        decoy.write_text("stay", encoding="utf-8")
        before = hashlib.sha256(decoy.read_bytes()).hexdigest()
        code, out = _run(pkg, parser, ["evidence", "--root", str(root)])
        self.assertEqual(code, 0, out)
        self.assertIn("criteria and evidence", out)
        self.assertIn("lanes", out)
        self.assertIn("gates", out)
        self.assertEqual(hashlib.sha256(decoy.read_bytes()).hexdigest(), before)


def _run(pkg, parser, argv):
    import contextlib
    import io
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = pkg._handle_lithermes_cli(parser.parse_args(argv))
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 1
    return code, out.getvalue()


if __name__ == "__main__":
    unittest.main()
