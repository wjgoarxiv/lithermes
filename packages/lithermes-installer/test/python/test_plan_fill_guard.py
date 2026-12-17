"""A lit-plan turn may not end on the stamped template (backlog 9.81).

Live, three times: the bare `lit plan` route stamped plans/<slug>.md, the model presented its plan in
chat and asked "proceed?", and the file stayed the unfilled template, so /start-work refused it.
Every case drives the registered pre_verify, post_llm_call and pre_llm_call hooks with a real session
id and a real project directory.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

try:
    from .natural_routing_test_support import NaturalRoutingCase
except ImportError:
    from natural_routing_test_support import NaturalRoutingCase

FILLED = (
    "# Release plan\n\n## Todos\n- [ ] 1. Cut the release branch.\n- [ ] 2. Tag it.\n\n"
    "## Final verification\n- [ ] F1. Verify the release plan.\n"
)


class PlanFillGuard(NaturalRoutingCase):
    def setUp(self):
        super().setUp()
        self.project = tempfile.TemporaryDirectory(prefix="lithermes-fill-project-")
        self.addCleanup(self.project.cleanup)
        self.root = Path(self.project.name)
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)

    def stamp(self, session: str, message: str = "lit plan the release") -> Path:
        out = self._hook(message, session=session, isolated=False)
        self.assertIn('<lithermes-natural-route mode="lit-plan">', out["context"])
        plans = sorted((self.root / "plans").glob("*.md"))
        self.assertEqual(len(plans), 1)
        return plans[0]

    def verify(self, session: str, **extra):
        return self.pkg._pre_verify(**{"session_id": session, "platform": "cli", "final_response": "Proceed?", **extra})

    def test_a_stamped_plan_holds_the_turn_once_and_names_the_file(self):
        plan = self.stamp("fill-1")
        held = self.verify("fill-1")
        self.assertIsInstance(held, dict)
        self.assertEqual(held["action"], "continue")
        self.assertIn(f"plans/{plan.name}", held["message"])
        self.assertIn("stamped", held["message"])
        self.assertIsNone(self.verify("fill-1"), "the hold is spent once so a real question can still go out")

    def test_q08_a_turn_ending_on_an_interview_question_is_not_held_and_stays_armed(self):
        plan = self.stamp("fill-q1")
        self.assertIsNone(self.verify("fill-q1", **{"final_response": "Two things first.\nQ1. Which database should it use?"}))
        self.pkg._post_llm_call(session_id="fill-q1", platform="cli", assistant_response="Q1. Which database should it use?")
        out = self._hook("postgres", session="fill-q1", isolated=False)
        self.assertNotIn("stamped plan template", str((out or {}).get("context")))
        held = self.verify("fill-q1")
        self.assertIsInstance(held, dict, "the answered interview turn still needs the plan on disk")
        self.assertIn(f"plans/{plan.name}", held["message"])

    def test_q08_an_approval_question_is_not_an_interview(self):
        self.stamp("fill-q2")
        held = self.verify("fill-q2", **{"final_response": "Plan below.\nQ1. Approve plan and start work?"})
        self.assertIsInstance(held, dict)

    def test_q08_at_most_two_holds_per_session(self):
        self.stamp("fill-q3")
        self.assertIsInstance(self.verify("fill-q3"), dict)
        self.pkg._post_llm_call(session_id="fill-q3", platform="cli", assistant_response="Q1. Which region?")
        self._hook("eu", session="fill-q3", isolated=False)
        self.assertIsInstance(self.verify("fill-q3"), dict)
        self.pkg._post_llm_call(session_id="fill-q3", platform="cli", assistant_response="Q2. Which tier?")
        self._hook("pro", session="fill-q3", isolated=False)
        self.assertIsNone(self.verify("fill-q3"))

    def test_a_filled_plan_is_not_held(self):
        plan = self.stamp("fill-2")
        plan.write_text(FILLED, encoding="utf-8")
        self.assertIsNone(self.verify("fill-2"))

    def test_a_session_without_a_lit_plan_route_is_not_held(self):
        self._hook("lit fix the parser bug", session="fill-3", isolated=False)
        self.assertIsNone(self.verify("fill-3"))

    def test_a_turn_that_ends_on_the_template_tells_the_next_prompt(self):
        plan = self.stamp("fill-4")
        self.pkg._post_llm_call(session_id="fill-4", platform="cli", assistant_response="Defaults if you just say proceed")
        out = self._hook("proceed", session="fill-4", isolated=False)
        self.assertIn(f"plans/{plan.name}", str((out or {}).get("context")))
        again = self._hook("proceed", session="fill-4", isolated=False)
        self.assertNotIn(f"plans/{plan.name}", str((again or {}).get("context")))

    def test_a_filled_plan_leaves_the_next_prompt_alone(self):
        plan = self.stamp("fill-5")
        plan.write_text(FILLED, encoding="utf-8")
        self.pkg._post_llm_call(session_id="fill-5", platform="cli", assistant_response="Plan saved.")
        out = self._hook("thanks", session="fill-5", isolated=False)
        self.assertNotIn(f"plans/{plan.name}", str((out or {}).get("context")))

    def test_an_abandoned_plan_does_not_nag_later_unrelated_turns(self):
        plan = self.stamp("fill-7")
        self.pkg._post_llm_call(session_id="fill-7", platform="cli", assistant_response="Defaults if you just say proceed")
        self._hook("what is the weather like", session="fill-7", isolated=False)
        for turn in range(3):
            self.pkg._post_llm_call(session_id="fill-7", platform="cli", assistant_response="Sunny.")
            out = self._hook("tell me more", session="fill-7", isolated=False)
            self.assertNotIn(f"plans/{plan.name}", str((out or {}).get("context")), turn)

    def test_a_later_code_edit_turn_is_not_held(self):
        self.stamp("fill-8")
        self.pkg._post_llm_call(session_id="fill-8", platform="cli", assistant_response="Defaults if you just say proceed")
        self.assertIsNone(self.verify("fill-8", changed_paths=["a.py"]))

    def test_cron_and_delegate_turns_are_skipped(self):
        self.stamp("fill-6")
        self.assertIsNone(self.pkg._pre_verify(session_id="fill-6", platform="cron", final_response="x"))
        self.assertIsNone(self.pkg._pre_verify(session_id="fill-6", platform="subagent", final_response="x"))


if __name__ == "__main__":
    unittest.main()
