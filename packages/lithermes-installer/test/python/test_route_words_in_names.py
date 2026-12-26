"""A route word counts only as a word of its own (hotfix 9.200 / 9.202).

Inside a path, a file name, a URL or a hyphen/underscore/dot-joined name a route word never picks a route.
"""

from __future__ import annotations

import os
import tempfile
import unittest

from plugin_register_test_support import _load_plugin_package


class _Hook(unittest.TestCase):
    def setUp(self):
        self.pkg = _load_plugin_package()
        self.core = self.pkg.core
        self.core._PENDING_IGNITE.clear()
        self.core._PENDING_BLOCK.clear()

    def _hook(self, message: str, session: str = "rw"):
        with tempfile.TemporaryDirectory() as tmp:
            prev = os.getcwd()
            os.chdir(tmp)
            try:
                return self.pkg._pre_llm_call(user_message=message, session_id=session, platform="cli")
            finally:
                os.chdir(prev)

    def _route(self, message: str):
        return self.core.detect_lit_mode(message)


class RouteWordsInNames(_Hook):
    def test_lit_continue_with_a_path_keeps_the_path(self):
        path = "/x/2026-12-19-recap-readme/RESUME.md"
        out = self._hook(f"lit continue {path}")
        self.assertIn(f"task: continue {path}", out["context"])
        out = self._hook("lit continue HANDOFF.md")
        self.assertIn("task: continue HANDOFF.md", out["context"])

    def test_route_words_inside_names_stay_lit_loop(self):
        for message in (
            "lit fix docs/review-notes.md",
            "lit review.md is wrong, fix it",
            "lit review/notes.md needs a fix",
            "lit plan.md needs a fix",
            "lit plan/x.md rewrite",
            "lit research.md typo",
            "lit goal.json is broken",
            "lit adhd.md typo",
            "lit rewind.log is huge",
            "lit hijack.md typo",
            "lit team.md typo",
            "lit design.md typo",
            "lit workflow.md typo",
            "lit crucible.md typo",
        ):
            with self.subTest(message=message):
                route = self._route(message)
                self.assertIsNotNone(route)
                self.assertEqual(route.mode, "litwork")

    def test_leading_mode_word_inside_a_file_name_is_no_route(self):
        for message in ("review-work.md is stale", "lit-plan/x.md is stale", "lit-loop.md notes", "start-work.md is stale", "litgoal.json broke"):
            with self.subTest(message=message):
                route = self._route(message)
                self.assertTrue(route is None or route.mode == "litwork", route)

    def test_compounds_and_slash_alternatives_keep_the_route_they_had_at_head(self):
        """Each route below was read from the unchanged tree (the release commit) before this change."""
        for message, mode in (
            ("lit code-review this PR", "litwork"),
            ("lit self-review my diff", "litwork"),
            ("lit re-plan this", "litwork"),
            ("lit 코드-리뷰 해줘", "litwork"),
            ("lit plan/review this", "lit-plan"),
            ("lit review/plan this", "review-work"),
            ("lit plan/review/research this", "lit-plan"),
            ("lit review/수정", "review-work"),
            ("lit 리뷰/수정해줘", "litwork"),
            ("lit 계획/리뷰 해줘", "litwork"),
            ("lit docs/review this", "litwork"),
            ("lit fix docs/review", "litwork"),
            ("lit fix src/plan/index.ts", "litwork"),
            ("lit fix plan-b.md", "litwork"),
            ("lit fix my_review_notes", "litwork"),
            ("lit fix https://x.y/review", "litwork"),
            ("lit plan-b.md fix", "litwork"),
        ):
            with self.subTest(message=message):
                route = self._route(message)
                self.assertIsNotNone(route)
                self.assertEqual(route.mode, mode)
        self.assertIsNone(self._route("recap-oc2닫아줘"))

    def test_slash_token_right_after_lit_keeps_the_route_of_its_first_word(self):
        """One slash rule: the first part is a route word and the token has no extension, no `://`,
        no backslash and no empty part, so that word's route stands. Routes read from the release commit."""
        for message, mode in (
            ("lit review/fix this", "review-work"),
            ("lit review/tidy this", "review-work"),
            ("lit review/notes this", "review-work"),
            ("lit plan/design this", "lit-plan"),
            ("lit plan/x this", "lit-plan"),
            ("lit plan/src/index this", "lit-plan"),
            ("lit adhd/x this", "litwork"),
            ("lit research/foo this", "litresearch"),
            ("lit goal/x set it", "litgoal"),
        ):
            with self.subTest(message=message):
                route = self._route(message)
                self.assertIsNotNone(route)
                self.assertEqual(route.mode, mode)

    def test_slash_token_with_extension_scheme_backslash_or_empty_part_never_routes(self):
        for message in (
            "lit review/notes.md is wrong",
            "lit plan/x.md rewrite",
            "lit review/a.b this",
            "lit review//x this",
            "lit review/ this",
            "lit review/x/ this",
            "lit review\\x this",
            "lit review://x this",
            "lit plan/src/index.ts rewrite",
        ):
            with self.subTest(message=message):
                route = self._route(message)
                self.assertIsNotNone(route)
                self.assertEqual(route.mode, "litwork")

    def test_a_dot_joins_a_name_only_before_an_ascii_name_character(self):
        """Review 2: Korean text and more dots after a full stop end the word, as they did at the release commit."""
        for message, mode in (
            ("lit review.고쳐줘", "review-work"),
            ("lit review.고쳐줘 docs/a.md", "review-work"),
            ("lit plan.그리고 고쳐줘", "lit-plan"),
            ("lit review... this", "review-work"),
            ("lit adhd... this", "litwork"),
            ("lit... fix this", "litwork"),
            ("lit.. fix", "litwork"),
            ("lit.고쳐줘", "litwork"),
            ("lit... 고쳐줘", "litwork"),
            ("lit-loop... fix this", "litwork"),
        ):
            with self.subTest(message=message):
                route = self._route(message)
                self.assertIsNotNone(route)
                self.assertEqual(route.mode, mode)
        for message in ("lit.md fix", "lit.json", "lit.config.mjs is broken", "lit review.md", "lit review.test.ts x", "lit review._x"):
            with self.subTest(message=message):
                route = self._route(message)
                self.assertTrue(route is None or route.mode == "litwork", route)
        self.assertNotEqual(self._route("lit review.md").mode if self._route("lit review.md") else "", "review-work")

    def test_hyphen_compounds_and_attached_text_keep_their_route(self):
        """Read from the release commit: a hyphen compound is no route word, `(` and `:` end the word."""
        for message, mode in (
            ("lit review-and-fix", "litwork"),
            ("lit plan-only", "litwork"),
            ("lit plan-b", "litwork"),
            ("lit q3-plan", "litwork"),
            ("lit post-merge-review", "litwork"),
            ("lit review(src/a.ts)", "review-work"),
            ("lit review:src/a.ts", "review-work"),
            ("lit src/a.ts리뷰해줘", "litwork"),
            ("lit API/DB계획 세워줘", "litwork"),
            ("$lit review this", "review-work"),
            ("lit: review this", "review-work"),
            ("lit, review this", "review-work"),
            ("lit 리캡.md", "litwork"),
        ):
            with self.subTest(message=message):
                route = self._route(message)
                self.assertIsNotNone(route)
                self.assertEqual(route.mode, mode)
        for message in ("recap-oc2닫아줘", "리캡.md", "/lit review this"):
            with self.subTest(message=message):
                self.assertIsNone(self._route(message))

    def test_a_bare_lit_word_inside_a_name_is_no_activation(self):
        for message in ("fix lit.md please", "see lit.config.js", "lit.sock is stale"):
            with self.subTest(message=message):
                self.assertIsNone(self._route(message))

    def test_real_route_words_still_route(self):
        for message, mode in (
            ("lit review", "review-work"),
            ("lit review.", "review-work"),
            ("lit review: the diff", "review-work"),
            ("lit plan a router", "lit-plan"),
            ("lit plan.", "lit-plan"),
            ("lit research the market", "litresearch"),
            ("lit fix the bug.", "litwork"),
            ("review-work the diff", "review-work"),
        ):
            with self.subTest(message=message):
                route = self._route(message)
                self.assertIsNotNone(route)
                self.assertEqual(route.mode, mode)


if __name__ == "__main__":
    unittest.main()
