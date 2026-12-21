"""Round ends by default: auto is the only choice, no brackets, and a session start that brings the icon font along."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest import mock

try:
    from .plugin_register_test_support import _load_plugin_package
    from .test_hud_fix import TRUECOLOR, _snapshot
except ImportError:
    from plugin_register_test_support import _load_plugin_package
    from test_hud_fix import TRUECOLOR, _snapshot

_ANSI = re.compile(r"\x1b\[[0-9;]*m")
CAPS = ("\ue0b6", "\ue0b4")
DAY = 24 * 60 * 60


class CardEnds(unittest.TestCase):
    """The classic CLI card, with and without an icon font on this machine."""

    @classmethod
    def setUpClass(cls):
        cls.pkg = _load_plugin_package()
        cls.card = cls.pkg.hud_card
        cls.rule = cls.card.round_caps

    def setUp(self):
        self.rule._FOUND.clear()
        self.addCleanup(self.rule._FOUND.clear)

    def draw(self, env, *, font):
        with mock.patch.object(self.card.sunset, "columns", return_value=120), \
                mock.patch.object(self.rule, "has_icon_font", return_value=font):
            return self.card.render(_snapshot(), "litwork", "cli", env)

    # The terminal says nothing about drawing the ends itself, so only a font can make them round.
    PLAIN = {k: v for k, v in TRUECOLOR.items() if k != "TERM_PROGRAM"}

    def test_auto_with_no_font_draws_no_cap_glyph_and_no_bracket(self):
        text = self.draw(self.PLAIN, font=False)
        plain = _ANSI.sub("", text)
        for cap in CAPS:
            self.assertNotIn(cap, text)
        self.assertNotIn("[", plain)
        self.assertNotIn("]", plain)
        self.assertIn("proof", plain)

    def test_auto_with_a_font_draws_round_ends(self):
        text = self.draw(self.PLAIN, font=True)
        for cap in CAPS:
            self.assertIn(cap, text)
        self.assertNotIn("[", _ANSI.sub("", text))

    def test_the_escape_variable_draws_the_plain_form_even_with_a_font(self):
        text = self.draw({**self.PLAIN, "LITHERMES_HUD_GLYPHS": "square"}, font=True)
        for cap in CAPS:
            self.assertNotIn(cap, text)

    def test_a_choice_saved_by_an_older_release_is_read_as_auto(self):
        with tempfile.TemporaryDirectory() as home:
            Path(home, "lithermes").mkdir()
            for saved in ("square", "round"):
                Path(home, "lithermes", "tui-card.json").write_text(json.dumps({"mode": "on", "glyphs": saved}), encoding="utf-8")
                with self.subTest(saved), mock.patch.dict("os.environ", {"HERMES_HOME": home}):
                    self.assertTrue(all(cap in self.draw(TRUECOLOR, font=False) for cap in CAPS), "this terminal draws the ends itself")
                    self.assertFalse(any(cap in self.draw(self.PLAIN, font=False) for cap in CAPS), "and nothing saved adds ends without a font")

    def test_round_nerd_and_basic_are_no_words_in_the_environment(self):
        for word, font, expected in (("round", False, False), ("nerd", False, False), ("basic", True, True)):
            with self.subTest(word):
                self.assertIs(self.rule.round_caps({**self.PLAIN, "LITHERMES_HUD_GLYPHS": word}, lambda: font), expected)

    def test_the_saved_choice_reader_is_gone(self):
        self.assertFalse(hasattr(self.rule, "saved_choice"))


class SessionFont(unittest.TestCase):
    """Session start: one detached font install a day, and never a wait."""

    @classmethod
    def setUpClass(cls):
        cls.pkg = _load_plugin_package()
        cls.rule = cls.pkg.hud_card.round_caps

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.calls = []
        self.command = ["npx", "--yes", "--package", "@litfamily/lithermes@1.2.3", "--", "lithermes", "__icon-font"]

    def popen(self, argv, **kwargs):
        self.calls.append((argv, kwargs))
        return types.SimpleNamespace(pid=1)

    def start(self, *, now=1_000_000.0, env=None, font=False, platform="darwin", command="default"):
        return self.rule.start_font_install(
            {"HOME": str(self.home)} if env is None else env, self.home,
            self.command if command == "default" else command,
            platform=platform, now=now, popen=self.popen, icon_font=lambda: font,
        )

    def test_no_font_spawns_one_detached_install_with_a_60_second_clock(self):
        self.assertTrue(self.start())
        (argv, kwargs), = self.calls
        self.assertEqual(argv[0], sys.executable)
        self.assertEqual(argv[-len(self.command):], self.command)
        self.assertEqual(float(argv[argv.index("-c") + 2]), 60.0)
        self.assertIs(kwargs["start_new_session"], True)
        for stream in ("stdin", "stdout", "stderr"):
            self.assertIs(kwargs[stream], subprocess.DEVNULL, stream)

    def test_at_most_once_a_day_through_a_throttle_file_in_the_state_folder(self):
        self.assertTrue(self.start(now=1_000_000.0))
        self.assertFalse(self.start(now=1_000_000.0 + 60), "a second session start the same minute")
        self.assertFalse(self.start(now=1_000_000.0 + DAY - 1))
        self.assertEqual(len(self.calls), 1)
        saved = json.loads(Path(self.home, "lithermes", "icon-font-attempt.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, {"at": 1_000_000.0})
        self.assertTrue(self.start(now=1_000_000.0 + DAY), "a day later it may try again")
        self.assertEqual(len(self.calls), 2)

    def test_a_damaged_throttle_file_does_not_stop_the_attempt(self):
        Path(self.home, "lithermes").mkdir()
        Path(self.home, "lithermes", "icon-font-attempt.json").write_text("{", encoding="utf-8")
        self.assertTrue(self.start())

    def test_nothing_is_spawned_where_a_font_does_not_matter_or_is_not_wanted(self):
        self.assertFalse(self.start(font=True), "a font is here")
        self.assertFalse(self.start(platform="win32"), "Windows Terminal and VS Code draw the ends themselves")
        self.assertFalse(self.start(env={"HOME": "/h", "SSH_CONNECTION": "a 1 b 2"}), "the screen is somewhere else")
        self.assertFalse(self.start(env={"HOME": "/h", "LITHERMES_HUD_GLYPHS": "square"}), "plain ends were asked for")
        for name in ("CI", "NO_UPDATE_NOTIFIER", "LITHERMES_NO_UPDATE_CHECK", "LITHERMES_NO_AUTO_UPDATE", "LITHERMES_AUTO_UPDATE_RUNNING"):
            self.assertFalse(self.start(env={"HOME": "/h", name: "1"}), name)
        self.assertFalse(self.start(command=None), "no way to run the installer")
        self.assertEqual(self.calls, [])
        self.assertFalse(Path(self.home, "lithermes").exists(), "a refusal leaves no state behind")

    def test_a_failed_spawn_never_breaks_the_session(self):
        def broken(*_args, **_kwargs):
            raise OSError("no such program")

        self.assertFalse(self.rule.start_font_install({"HOME": "/h"}, self.home, self.command, platform="linux", popen=broken, icon_font=lambda: False))

    def test_the_session_start_waits_for_nothing(self):
        began = time.perf_counter()
        spawned = self.rule.start_font_install(
            {"HOME": str(self.home)}, self.home, [sys.executable, "-c", "pass"], platform="linux", icon_font=lambda: False,
        )
        self.assertTrue(spawned)
        self.assertLess(time.perf_counter() - began, 0.2)

    def test_the_runner_stops_its_child_at_the_clock(self):
        began = time.monotonic()
        done = subprocess.run(
            [sys.executable, "-c", self.rule._RUNNER, "0.5", sys.executable, "-c", "import time; time.sleep(30)"],
            timeout=10, check=False,
        )
        self.assertEqual(done.returncode, 0)
        self.assertLess(time.monotonic() - began, 8)


class SessionStartHook(unittest.TestCase):
    """core.on_session_start hands the npm channel's own installer line to the font step, and only that channel."""

    def setUp(self):
        self.pkg = _load_plugin_package()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        (self.home / "plugins" / "lithermes").mkdir(parents=True)

    def test_a_copy_without_the_npm_channel_starts_nothing(self):
        with mock.patch.object(self.pkg.core, "_npm_channel_module", return_value=None), \
                mock.patch.object(self.pkg.core._round_caps, "start_font_install") as start:
            self.pkg.core.on_session_start(session_id="s1", platform="cli")
        start.assert_not_called()

    def test_the_npm_channel_names_the_installer_at_the_installed_version(self):
        channel = types.SimpleNamespace(
            installed_version=lambda home=None: "1.2.3",
            resolve_command=lambda name, env=None: name,
            sanitized_environment=lambda home=None, source=None: {"HERMES_HOME": str(self.home), "LITHERMES_AUTO_UPDATE_RUNNING": "1"},
        )
        with mock.patch.object(self.pkg.core, "_npm_channel_module", return_value=channel), \
                mock.patch.object(self.pkg.core, "get_hermes_home", return_value=str(self.home)), \
                mock.patch.object(self.pkg.core._round_caps, "start_font_install") as start:
            self.pkg.core.on_session_start(session_id="s1", platform="cli")
            self.pkg.core.on_session_start(session_id="s2", platform="subagent")
        start.assert_called_once()
        command = start.call_args.args[2]
        self.assertEqual(command[:4], ["npx", "--yes", "--package", "@litfamily/lithermes@1.2.3"])
        self.assertEqual(command[4:], ["--", "lithermes", "__icon-font", "--hermes-home", str(self.home)])

    def test_a_failure_in_the_font_step_never_breaks_the_session(self):
        with mock.patch.object(self.pkg.core, "_npm_channel_module", side_effect=RuntimeError("boom")):
            self.assertIsNone(self.pkg.core.on_session_start(session_id="s1", platform="cli"))


if __name__ == "__main__":
    unittest.main()
