"""The orchestration ladder of a `lit` work prompt: at most one `Route:` line.

Each helper rung (explore, parallel, fan-out, review) is held to recall >= 0.85 and near-miss false
positives <= 0.10 on the dev half and on the sealed held-out half of the family prompt set
(test/fixtures/route-ladder-eval). Small prompts and explanation questions stay single, and a risky
word on a surface change (a button colour, a release note) never asks for a reviewer.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path

try:
    from .natural_routing_test_support import NaturalRoutingCase
except ImportError:
    from natural_routing_test_support import NaturalRoutingCase

import route_ladder

_FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "route-ladder-eval"
_HELPER_RUNGS = ("explore", "parallel", "fan-out", "review")
_REQUEST = "Typing `lit` is the user's request for this routing, subagents included."


def _load(name: str) -> list[dict]:
    return json.loads((_FIXTURES / f"{name}-prompts.json").read_text(encoding="utf-8"))


def _score(items: list[dict]) -> dict:
    out = {}
    for rung in _HELPER_RUNGS:
        should = [item for item in items if item["rung"] == rung]
        near = [item for item in items if item.get("near_miss_of") == rung]
        out[rung] = (
            sum(route_ladder.route_rung(item["prompt"]) == rung for item in should) / len(should),
            sum(route_ladder.route_rung(item["prompt"]) == rung for item in near) / len(near) if near else 0.0,
        )
    single = [item for item in items if item["rung"] == "single"]
    out["single"] = sum(route_ladder.route_rung(item["prompt"]) == "single" for item in single) / len(single)
    return out


class RouteLadderGate(unittest.TestCase):
    def test_held_out_half_is_still_sealed(self):
        sealed = (_FIXTURES / "heldout-prompts.sha256").read_text(encoding="utf-8").split()[0]
        digest = hashlib.sha256((_FIXTURES / "heldout-prompts.json").read_bytes()).hexdigest()
        self.assertEqual(digest, sealed)

    def test_each_helper_rung_meets_recall_and_near_miss_limits_on_both_halves(self):
        for half in ("dev", "heldout"):
            score = _score(_load(half))
            for rung in _HELPER_RUNGS:
                recall, near_fp = score[rung]
                with self.subTest(half=half, rung=rung):
                    self.assertGreaterEqual(recall, 0.85, f"{half} {rung} recall {recall}")
                    self.assertLessEqual(near_fp, 0.10, f"{half} {rung} near-miss FP {near_fp}")
            with self.subTest(half=half, rung="single"):
                self.assertGreaterEqual(score["single"], 0.9)


class RouteLadderProbes(unittest.TestCase):
    PROBES = (
        ("Find every place in this repository that reads an environment variable and list them with file and line in ENV.md.", "explore"),
        ("Map how a payment notification flows from pkgs/billing to pkgs/notify across the codebase and describe the path in FLOW.md.", "explore"),
        ("Audit the whole repository for functions without docstrings and list them in AUDIT.md.", "explore"),
        ("Add type hints to every package in pkgs/ (billing, users, search, notify), one package at a time, and keep each package's tests passing.", "parallel"),
        ("For each of the four packages in pkgs/, add a CHANGELOG.md and one new test for a branch that is not covered yet.", "parallel"),
        ("Create pkgs/common/log.py with a shared logger, then update each of the four packages in pkgs/ to log through it.", "parallel"),
        ("Write database migration 004 that splits users.name into first_name and last_name without losing any data, and make sure db/migrate.py still applies every migration in order.", "review"),
        ("Harden auth/session.py: the token comparison and the expiry check are insecure. Fix both.", "review"),
        ("What does rank in pkgs/search/search.py sort by? Write a two-line answer to ANSWER.md.", "single"),
        ("Rename the variable tmp to subtotal in pkgs/billing/billing.py.", "single"),
        ("Add a .gitignore that ignores __pycache__ folders.", "single"),
        ("Bump the version in pyproject.toml to 0.2.0.", "single"),
        ("Change the greeting in pkgs/notify/notify.py from 'Hi' to 'Hello' and update its test.", "single"),
        ("Add a one-line docstring to rank in pkgs/search/search.py.", "single"),
        ("Delete the unused function old_total from pkgs/billing/billing.py.", "single"),
        ("Make README.md say that the project needs Python 3.13.", "single"),
        ("Fix the typo 'recieve' in README.md.", "single"),
        ("Make normalize_email in pkgs/users also strip surrounding whitespace, and add a test for it.", "single"),
    )

    def test_bench_probe_set(self):
        for prompt, rung in self.PROBES:
            with self.subTest(prompt=prompt[:50]):
                self.assertEqual(route_ladder.route_rung(f"lit {prompt}"), rung)

    def test_module_names_alone_do_not_split_the_work(self):
        for prompt in (
            "lit fix the search, sort and filter boxes on the results page",
            "lit show users, roles, teams in one table",
        ):
            with self.subTest(prompt=prompt):
                self.assertEqual(route_ladder.route_rung(prompt), "single")

    def test_explanation_questions_stay_single(self):
        for prompt in (
            "lit explain how the auth middleware checks tokens",
            "lit what is a database migration",
            "lit describe how the release script deploys",
            "lit why does the session expire after an hour",
            "lit 인증 모듈이 뭐야",
            "lit 배포 과정 설명해줘",
        ):
            with self.subTest(prompt=prompt):
                self.assertEqual(route_ladder.route_rung(prompt), "single")


class ReviewOnRiskyChangesNotRiskyWords(unittest.TestCase):
    """Pre-mortem: a risky word alone must not turn a button colour or a release note into a review run."""

    COSMETIC = (
        "lit write the release notes for this version",
        "lit make the login button blue",
        "lit fix the typo on the password reset page",
        "lit update the deploy docs",
        "lit rename the auth folder to accounts",
        "lit 로그인 버튼 색 바꿔줘",
        "lit 배포 문서 오타 고쳐줘",
        "lit add a comment above the token check",
    )
    RISKY = (
        "lit migrate the orders table to the new schema without losing rows",
        "lit harden the session handling in auth/session.py",
        "lit fix the token expiry check so expired tokens are refused",
        "lit encrypt the stored api keys",
        "lit fix the password hashing to use a salt",
        "lit 인증 로직 보안 강화해줘",
        "lit 결제 금액 계산 버그 고쳐줘",
        "lit write the database migration that splits the users table",
    )

    def test_surface_changes_never_review(self):
        for prompt in self.COSMETIC:
            with self.subTest(prompt=prompt):
                self.assertNotEqual(route_ladder.route_rung(prompt), "review")

    def test_risky_changes_review(self):
        for prompt in self.RISKY:
            with self.subTest(prompt=prompt):
                self.assertEqual(route_ladder.route_rung(prompt), "review")


class ReviewF2Cases(unittest.TestCase):
    """Real prompts the reviewer found on the wrong rung: named unit lists, strong risk on a surface noun,
    `색` inside 검색/색인, `author`, `release the handle`, a year or a status code, and a bug's `when every …`."""

    CASES = (
        ("lit bump lodash in the api, web and cli packages", "parallel"),
        ("lit add a health endpoint to the orders, payments and inventory services", "parallel"),
        ("lit update the core, ui and server packages to node 22", "parallel"),
        ("lit fix the auth bypass in the comments api", "review"),
        ("lit migrate the notes table to the new schema without losing data", "review"),
        ("lit fix the security hole in the docs upload endpoint", "review"),
        ("lit 검색 api 인증 우회 고쳐줘", "review"),
        ("lit 색인 마이그레이션 해줘", "review"),
        ("lit fix the author field parsing bug", "single"),
        ("lit fix the leak where we never release the file handle", "single"),
        ("lit update the 2024 test fixtures", "single"),
        ("lit make the 404 pages link back home", "single"),
        ("lit fix the crash when every app starts", "single"),
        ("lit fix the bug where all imported modules reload twice", "single"),
    )

    def test_each_prompt_lands_on_its_rung(self):
        for prompt, rung in self.CASES:
            with self.subTest(prompt=prompt):
                self.assertEqual(route_ladder.route_rung(prompt), rung)


class RouteLineText(unittest.TestCase):
    def test_single_has_no_line_and_each_helper_line_names_the_hermes_helper(self):
        self.assertIsNone(route_ladder.route_line("single"))
        for rung in _HELPER_RUNGS:
            with self.subTest(rung=rung):
                line = route_ladder.route_line(rung)
                self.assertTrue(line.startswith(f"Route: {rung}."), line)
                self.assertTrue(line.endswith(_REQUEST), line)
                self.assertIn("delegate_task", line)
        self.assertIn("file:line", route_ladder.route_line("explore"))
        self.assertIn("worktree", route_ladder.route_line("parallel"))
        self.assertIn("yes?", route_ladder.route_line("fan-out"))
        self.assertIn("reviewer", route_ladder.route_line("review"))
        self.assertRegex(route_ladder.route_line("review"), r"about five minutes[^.]*no exhaustive sweeps")

    def test_only_work_modes_take_the_ladder(self):
        self.assertEqual(route_ladder.LADDER_MODES, frozenset({"litwork", "debugging", "refactor", "structural-search"}))


class RouteLadderHook(NaturalRoutingCase):
    """The real pre_llm_call hook: the Route line reaches a lit work prompt and nothing else."""

    def _context(self, message: str, session: str) -> str:
        result = self._hook(message, session=session)
        return str((result or {}).get("context") or "")

    def test_audit_prompt_gets_explore_and_small_or_plain_prompts_get_none(self):
        audit = self._context("lit audit the whole repository for functions without docstrings", "ladder-1")
        self.assertRegex(audit, r"(?m)^Route: explore\.")
        self.assertLessEqual(len(audit.encode("utf-8")), self.pkg.MAX_HOST_CONTEXT_BYTES)
        self.assertNotRegex(self._context("lit fix the typo in README", "ladder-2"), r"(?m)^Route: ")
        self.assertNotRegex(
            self._context("audit the whole repository for functions without docstrings", "ladder-3"), r"(?m)^Route: "
        )

    def test_risky_lit_work_prompt_gets_review(self):
        context = self._context("lit fix the token expiry check so expired tokens are refused", "ladder-4")
        self.assertRegex(context, r"(?m)^Route: review\.")

    def test_non_work_routes_get_no_route_line(self):
        for session, message in (
            ("ladder-5", "lit review the auth migration on this branch"),
            ("ladder-6", "lit plan the database migration for every service"),
            ("ladder-7", "litresearch how other repos audit the whole codebase"),
        ):
            with self.subTest(message=message):
                self.assertNotRegex(self._context(message, session), r"(?m)^Route: ")

    def test_delegate_child_gets_no_route_line(self):
        result = self.pkg._pre_llm_call(
            user_message="lit audit the whole repository for functions without docstrings",
            session_id="ladder-child",
            platform="subagent",
        )
        self.assertNotIn("Route: ", str((result or {}).get("context") or ""))


if __name__ == "__main__":
    unittest.main()
