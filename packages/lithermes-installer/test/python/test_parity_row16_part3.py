"""Row 16 part 3: N1, N2, X44 archive, X45 self-ignore, K01, K02, K03."""

from __future__ import annotations

import importlib
import importlib.util
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path

_ASSET = Path(__file__).resolve().parents[2] / "assets" / "lithermes-plugin"

try:
    from .plugin_register_test_support import _ASSET_DIR, _FakeCtx, _load_plugin_package
except ImportError:
    from plugin_register_test_support import _ASSET_DIR, _FakeCtx, _load_plugin_package


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, _ASSET / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _store():
    package = _load_plugin_package()
    return importlib.import_module(f"{package.__name__}.litgoal.store")


class N1DepthFallback(unittest.TestCase):
    def test_an_invalid_depth_word_falls_through_to_the_legacy_variable(self):
        hud = _load("hud_card")
        depth, why = hud.card_depth("cli", {
            "TERM": "xterm", "LANG": "en_US.UTF-8",
            "LITHERMES_HUD_COLOR_DEPTH": "trucolor", "LITHERMES_HUD_COLOR": "16",
        })
        self.assertEqual(depth, "16", why)

    def test_a_valid_depth_word_still_wins_over_the_legacy_variable(self):
        hud = _load("hud_card")
        depth, why = hud.card_depth("cli", {
            "TERM": "xterm", "LANG": "en_US.UTF-8",
            "LITHERMES_HUD_COLOR_DEPTH": "256", "LITHERMES_HUD_COLOR": "16",
        })
        self.assertEqual(depth, "256", why)

    def test_both_words_invalid_stays_unforced(self):
        hud = _load("hud_card")
        depth, why = hud.card_depth("cli", {
            "TERM": "xterm", "LANG": "en_US.UTF-8",
            "LITHERMES_HUD_COLOR_DEPTH": "deep", "LITHERMES_HUD_COLOR": "16ish",
        })
        self.assertIsNone(depth, why)


class N2WindowLabel(unittest.TestCase):
    def setUp(self):
        self.facts = _load("screen_facts")

    def test_a_non_multiple_million_window_reads_in_m(self):
        self.assertEqual(self.facts.window_label(1_500_000), "1.5m")
        self.assertEqual(self.facts.window_label(1_234_567), "1.2m")
        self.assertEqual(self.facts.window_label(12_345_678), "12.3m")

    def test_the_exact_cases_stay(self):
        self.assertEqual(self.facts.window_label(1_000_000), "1m")
        self.assertEqual(self.facts.window_label(200_000), "200k")
        self.assertEqual(self.facts.window_label(999), "999")


class X44Archive(unittest.TestCase):
    def setUp(self):
        self.store = _store()
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.root, ignore_errors=True))

    def _session(self, name: str, age_days: float) -> Path:
        folder = self.store.state_dir(self.root, name)
        folder.mkdir(parents=True)
        (folder / "goals.json").write_text("{}", encoding="utf-8")
        when = time.time() - age_days * 86400
        os.utime(folder / "goals.json", (when, when))
        os.utime(folder, (when, when))
        return folder

    def test_a_stale_session_moves_to_the_archive_with_content_intact(self):
        stale = self._session("old-one", 8)
        fresh = self._session("new-one", 1)
        moved = self.store.archive_stale_sessions(self.root, current_session_id="new-one")
        self.assertEqual(moved, ["old-one"])
        archived = self.root / ".hermes" / "lithermes" / "litgoal" / "archive" / "sessions" / "old-one"
        self.assertTrue((archived / "goals.json").is_file())
        self.assertFalse(stale.exists())
        self.assertTrue(fresh.exists())
        self.assertNotIn("old-one", self.store.list_sessions(self.root))

    def test_the_current_session_is_never_moved_however_old(self):
        current = self._session("mine", 30)
        moved = self.store.archive_stale_sessions(self.root, current_session_id="mine")
        self.assertEqual(moved, [])
        self.assertTrue(current.exists())

    def test_a_folder_beyond_the_scan_cap_is_left_in_place(self):
        folder = self._session("huge", 9)
        for index in range(520):
            (folder / f"f{index}.txt").write_text("x", encoding="utf-8")
        when = time.time() - 9 * 86400
        for path in folder.iterdir():
            os.utime(path, (when, when))
        os.utime(folder, (when, when))
        moved = self.store.archive_stale_sessions(self.root, current_session_id="")
        self.assertEqual(moved, [])
        self.assertTrue(folder.exists())

    def test_a_symlinked_archive_parent_is_never_written_through(self):
        stale = self._session("stale-one", 9)
        outside = self.root / "outside"
        outside.mkdir()
        litgoal = self.root / ".hermes" / "lithermes" / "litgoal"
        (litgoal / "archive").symlink_to(outside, target_is_directory=True)
        moved = self.store.archive_stale_sessions(self.root, current_session_id="")
        self.assertEqual(moved, [])
        self.assertTrue(stale.exists())
        self.assertFalse((outside / "sessions").exists())

    def test_an_existing_archive_folder_is_never_overwritten(self):
        self._session("clash", 9)
        taken = self.root / ".hermes" / "lithermes" / "litgoal" / "archive" / "sessions" / "clash"
        taken.mkdir(parents=True)
        (taken / "goals.json").write_text("taken", encoding="utf-8")
        moved = self.store.archive_stale_sessions(self.root, current_session_id="")
        self.assertEqual(moved, [])
        self.assertEqual((taken / "goals.json").read_text(encoding="utf-8"), "taken")


class X45SelfIgnore(unittest.TestCase):
    def setUp(self):
        self.store = _store()
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.root, ignore_errors=True))

    def test_first_state_run_drops_a_self_ignore_and_leaves_the_users_alone(self):
        user_ignore = self.root / ".gitignore"
        user_ignore.write_text("mine\n", encoding="utf-8")
        self.assertTrue(self.store.ensure_state_ignore(self.root))
        state_ignore = self.root / ".hermes" / "lithermes" / ".gitignore"
        self.assertEqual(state_ignore.read_text(encoding="utf-8"), "*\n")
        self.assertEqual(user_ignore.read_text(encoding="utf-8"), "mine\n")

    def test_an_existing_state_ignore_is_left_as_it_is(self):
        folder = self.root / ".hermes" / "lithermes"
        folder.mkdir(parents=True)
        (folder / ".gitignore").write_text("custom\n", encoding="utf-8")
        self.assertTrue(self.store.ensure_state_ignore(self.root))
        self.assertEqual((folder / ".gitignore").read_text(encoding="utf-8"), "custom\n")

    def test_a_symlinked_state_folder_is_never_written_through(self):
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        link_parent = self.root / ".hermes"
        link_parent.mkdir()
        (link_parent / "lithermes").symlink_to(elsewhere, target_is_directory=True)
        self.assertFalse(self.store.ensure_state_ignore(self.root))
        self.assertFalse((elsewhere / ".gitignore").exists())


class K01SkillFolders(unittest.TestCase):
    # The 43 LitClaude skill ids, named here so a missing folder fails this test.
    LITCLAUDE_IDS = {
        "autoconference", "autoresearch", "browser-drive", "comment-checker", "debugging",
        "deep-interview", "frontend-ui-ux", "lit-adhd", "lit-brainstorm", "lit-burnoff",
        "lit-burnoff-file", "lit-code", "lit-commit", "lit-comprehend", "lit-crucible",
        "lit-diagram-drawer", "lit-docx", "lit-handoff", "lit-hijack", "lit-humanizer",
        "lit-init", "lit-loop", "lit-plan", "lit-pptx", "lit-schematic",
        "lit-scientific-visualization", "lit-team", "lit-typographic-motion", "lit-xlsx",
        "litgoal", "litresearch", "litwork", "lsp", "lsp-setup", "readme-studio",
        "refactor", "review-work", "rules", "start-work", "structural-search",
        "ultra-brainstorm", "visual-qa", "wikify",
    }

    def test_every_skill_id_is_present_except_the_documented_lit_loop_weaker_form(self):
        present = {p.name for p in (_ASSET / "skills").iterdir() if p.is_dir()}
        self.assertEqual(self.LITCLAUDE_IDS - present, {"lit-loop"})

    def test_the_lit_xlsx_stub_carries_its_install_line(self):
        stub = (_ASSET / "skills" / "lit-xlsx" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("extensions install lit-xlsx", stub)
        self.assertIn("stub: true", stub)


class K02ProseLaneBriefs(unittest.TestCase):
    def test_the_five_korean_prose_lanes_have_briefs_in_the_humanizer_skill(self):
        briefs = _ASSET / "skills" / "lit-humanizer" / "references" / "prose-lane-briefs.md"
        text = briefs.read_text(encoding="utf-8")
        for lane in ("korean-style-analyzer", "korean-prose-editor",
                     "meaning-preservation-auditor", "native-flow-reviewer", "polish-orchestrator"):
            self.assertIn(lane, text)
        skill = (_ASSET / "skills" / "lit-humanizer" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("prose-lane-briefs.md", skill)


class K03SlashCommands(unittest.TestCase):
    def test_the_eight_missing_slash_commands_are_registered(self):
        package = _load_plugin_package()
        ctx = _FakeCtx()
        package.register(ctx)
        for name in ("autoconference", "autoresearch", "init-deep", "lit-brainstorm",
                     "lit-comprehend", "lit-init", "litresearch", "wikify"):
            self.assertIn(name, ctx.commands, name)

    def test_a_registered_command_loads_its_skill_with_the_brief_as_data(self):
        package = _load_plugin_package()
        ctx = _FakeCtx()
        package.register(ctx)
        handler = ctx.command_handlers["lit-brainstorm"]
        result = handler("options for <b>undo</b> & `code`")
        message = result["agent_message"] if isinstance(result, dict) else str(result)
        self.assertIn("lit-brainstorm", message)
        self.assertIn("options for", message)
        self.assertNotIn("<b>undo</b>", message)
        self.assertIn("&lt;b&gt;undo&lt;/b&gt;", message)
        self.assertIn("&#96;code&#96;", message)


if __name__ == "__main__":
    unittest.main()
