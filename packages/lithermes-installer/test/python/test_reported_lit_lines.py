"""Backlog 9.192 on Hermes: `lit` words in quoted or listed test-result lines are not a request.

A message that reported test results, one `lit <word> -> [Image]` line per test, routed to the first reported
word, though the user's own request was its last line. A reported line starts with `lit` after a quote mark, after
a list marker, or carries a result arrow; the first line of the message is always the user's own request unless it
is quoted, and `lit` mid-sentence or on a later plain line still routes.
"""

from __future__ import annotations

import unittest

try:
    from .natural_routing_test_support import NaturalRoutingCase
except ImportError:
    from natural_routing_test_support import NaturalRoutingCase

REPORT = (
    "# LITHERMES on Hermes \n\nlit plan a weekend trip -> [Image #6]\nlit brainstorm names for a cafe -> [Image #7]\n"
    "lit goal: finish my reading list -> [Image #8]\n\n---\n\nJudge whether the app is normally working now."
)
REPORTED = (
    REPORT,
    "Results:\n- lit plan a weekend trip: PASS\n- lit review this paragraph: FAIL\nWhy did the second one fail?",
    "Results:\n1. lit plan a weekend trip\n2. lit review this paragraph\nBoth looked fine.",
    "Results:\n1) lit plan a weekend trip\nBoth looked fine.",
    "> lit plan a weekend trip\nIs this reply any good?",
    "> > lit plan a weekend trip\nIs this reply any good?",
    "Results:\nlit plan a weekend trip → worked\nlit review this paragraph ⇒ failed\nWhat next?",
)


class ReportedLitLines(NaturalRoutingCase):
    def test_lit_words_in_quoted_or_listed_test_lines_do_not_route_the_message(self):
        for index, prompt in enumerate(REPORTED):
            with self.subTest(prompt=prompt):
                self.assertIsNone(self.core.detect_lit_mode(prompt))
                out = self._hook(prompt, session=f"reported-{index}")
                self.assertTrue(out is None or "LIT IGNITED" not in str(out.get("context", "")), out)

    def test_lit_at_the_start_of_the_request_mid_sentence_or_on_a_later_plain_line_still_routes(self):
        for prompt, mode in (
            ("lit plan a weekend trip -> [Image #6]", "lit-plan"),
            ("lit plan the move\n- pack the books\n- book the van", "lit-plan"),
            ("please lit plan x", "lit-plan"),
            ("Context: the app shipped.\n\nlit plan the next release", "lit-plan"),
            ("Results:\n- lit plan a weekend trip: PASS\n\nlit review plans/p.md", "review-work"),
        ):
            with self.subTest(prompt=prompt):
                route = self.core.detect_lit_mode(prompt)
                self.assertIsNotNone(route, prompt)
                self.assertEqual(route.mode, mode, prompt)

    def test_the_visible_text_keeps_its_offsets(self):
        text = "Results:\n- lit plan a trip: PASS\nthen lit plan the move"
        masked = self.core.strip_markdown_code(text, preserve_offsets=True)
        self.assertEqual(len(masked), len(text))
        self.assertEqual(masked.count("\n"), text.count("\n"))
        self.assertEqual(self.core.detect_lit_mode(text).objective, "the move")


if __name__ == "__main__":
    unittest.main()
