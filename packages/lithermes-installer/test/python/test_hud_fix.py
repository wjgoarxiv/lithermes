"""HUD fixes of the slash card: the same card on 256 colours, rows never wider than the terminal, one badge, closed frames."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    from .plugin_register_test_support import _load_plugin_package
except ImportError:
    from plugin_register_test_support import _load_plugin_package

_ANSI = re.compile(r"\x1b\[[0-9;]*m")
BASE = {"LANG": "en_US.UTF-8", "TERM": "xterm-256color"}
TRUECOLOR = {**BASE, "COLORTERM": "truecolor", "LITHERMES_HUD_GLYPHS": "round"}
INDEXED = {**BASE, "LITHERMES_HUD_GLYPHS": "round"}
BASIC = {**TRUECOLOR, "LITHERMES_HUD_GLYPHS": "basic"}


def _snapshot():
    return {
        "goal": {"id": "G001", "title": "Fix the quarterly export so totals match", "objective": "x", "status": "active"},
        "criteria": [
            {"id": "C001", "text": "rows kept", "status": "pass"},
            {"id": "C002", "text": "totals match", "status": "pass"},
            {"id": "C003", "text": "pdf renders", "status": "pending"},
        ],
        "evidence": [],
        "gate": {"open": False, "reasons": ["C002 evidence R007 is stale: report/export.py changed after the run (re-run the tests)"], "source": "session"},
        "stages": [{"key": "plan", "state": "done"}, {"key": "runs", "state": "done"}, {"key": "review", "state": "active"},
                   {"key": "gate", "state": "todo"}, {"key": "handoff", "state": "todo"}],
        "receipts": [
            {"id": "R007", "exit": 0, "command": "pytest -q", "at": "2026-11-10T05:00:00+00:00", "stale": True, "cited_by": ["C002"], "stale_reason": "x"},
            {"id": "R006", "exit": 1, "command": "pytest -q", "at": "2026-11-10T04:58:00+00:00", "stale": False, "cited_by": []},
        ],
    }


class HudCardFix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pkg = _load_plugin_package()
        cls.card = cls.pkg.hud_card
        cls.sunset = cls.card.sunset

    def draw(self, columns, env, surface="cli", snapshot=None):
        with tempfile.TemporaryDirectory() as home:
            with mock.patch.object(self.sunset, "columns", return_value=columns), mock.patch.object(self.card, "get_hermes_home", return_value=Path(home)):
                return self.card.render(_snapshot() if snapshot is None else snapshot, "litwork", surface, env)

    def width(self, text):
        return self.sunset.cells(_ANSI.sub("", text))

    def test_a_256_colour_terminal_gets_the_same_framed_card_with_the_nearest_inks(self):
        card = self.draw(120, INDEXED)
        plain = _ANSI.sub("", card)
        self.assertIn("38;5;", card)
        self.assertNotIn("38;2;", card)
        self.assertNotIn("48;2;", card)
        for corner in "╭╮╰╯":
            self.assertIn(corner, plain)
        self.assertIn("▆", plain, "the sun stands in the card")
        self.assertIn("REVIEW", plain, "the stage map stands in the card")
        self.assertEqual(len(card.splitlines()), len(_ANSI.sub("", self.draw(120, TRUECOLOR)).splitlines()), "same rows as the truecolor card")

    def test_truecolor_keeps_its_exact_inks(self):
        card = self.draw(120, TRUECOLOR)
        self.assertIn("38;2;", card)
        self.assertNotIn("38;5;", card)

    def test_every_row_has_the_frame_width_and_the_corners_share_one_column(self):
        for env in (TRUECOLOR, INDEXED, BASIC):
            for columns in (120, 100, 80, 62):
                lines = self.draw(columns, env).splitlines()
                widths = {self.width(line) for line in lines}
                self.assertEqual(len(widths), 1, (columns, widths))
                self.assertLessEqual(widths.pop(), columns, columns)

    def test_below_the_frame_limit_no_row_is_wider_than_the_terminal(self):
        for env in (TRUECOLOR, INDEXED):
            for columns in (61, 56, 40, 30):
                text = self.draw(columns, env)
                rows = text.splitlines()
                self.assertTrue(rows and all(row.strip() for row in rows), "never nothing")
                for row in rows:
                    self.assertLessEqual(self.width(row), columns, (columns, _ANSI.sub("", row)))
                self.assertIn("LIT", _ANSI.sub("", rows[0]))
        clipped = _ANSI.sub("", self.draw(40, INDEXED))
        self.assertIn("…", clipped, "a clipped row ends in an ellipsis, never mid-word")

    def test_the_lit_badge_appears_once_in_every_mode(self):
        for env in (TRUECOLOR, INDEXED, BASIC):
            for columns in (120, 56):
                plain = _ANSI.sub("", self.draw(columns, env))
                self.assertEqual(plain.count("LIT"), 1, (columns, plain))

    def test_the_lean_tui_form_stays_256_colour_and_inside_the_terminal(self):
        text = self.draw(56, TRUECOLOR, surface="tui")
        self.assertNotIn("38;2;", text)
        for row in text.splitlines():
            self.assertLessEqual(self.width(row), 56)

    def test_card_depth_answers_the_shared_table_for_every_terminal(self):
        table = json.loads((Path(__file__).resolve().parent.parent / "fixtures" / "hud-card-depth.json").read_text(encoding="utf-8"))
        for case in table["cases"]:
            depth, why = self.card.card_depth("cli", case["env"])
            self.assertEqual(depth, case.get("depth"), case["name"])
            self.assertEqual(bool(why), not case["card"], case["name"])
            drawn = "╭" in self.draw(120, case["env"])
            self.assertEqual(drawn, case["card"], case["name"])

    def test_apple_terminal_keeps_the_bar_rows_unless_the_user_opts_in(self):
        apple = {**BASE, "TERM_PROGRAM": "Apple_Terminal", "LITHERMES_HUD_GLYPHS": "round"}
        bars = self.draw(120, apple)
        self.assertNotIn("╭", bars)
        self.assertIn("▌", bars)
        self.assertIn("╭", self.draw(120, {**apple, "COLORFGBG": "15;0"}))
        self.assertIn("╭", self.draw(120, {**apple, "LITHERMES_HUD_COLOR": "256"}))
        self.assertNotIn("╭", self.draw(120, {**apple, "COLORFGBG": "0;15"}))
        self.assertEqual(self.card.card_depth("cli", apple)[0], None)
        self.assertIn("Apple Terminal", self.card.card_depth("cli", apple)[1])

    def test_a_terminal_that_names_no_depth_keeps_the_bar_rows(self):
        for term in ({}, {"TERM": "xterm"}, {"TERM": "linux"}):
            env = {"LANG": "en_US.UTF-8", **term}
            text = self.draw(120, env)
            self.assertNotIn("╭", text, term)
            self.assertIn("▌", text, term)

    def test_a_gateway_that_reports_no_width_keeps_the_fixed_rows(self):
        text = self.draw(0, TRUECOLOR, surface="local")
        self.assertTrue(text.splitlines())
        for row in text.splitlines():
            self.assertLessEqual(self.width(row), 58 + 8)


if __name__ == "__main__":
    unittest.main()
