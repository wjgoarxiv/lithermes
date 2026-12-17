"""Start-work guard friction (2026-12-13): wait loops, `;` read chains, project npm scripts and `lit clear`.

A long run kept parking calls that only look (`until grep -q done log; do sleep 30; done`,
`date -u +%H:%M; cd sub && ls -d foo-*`) and the project's own declared npm scripts, and the only way
to empty a full list was `lit deny`, which also refuses every dropped step for the rest of the run.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_HERE = os.path.dirname(os.path.abspath(__file__))
_ASSET_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "assets", "lithermes-plugin"))
if _ASSET_DIR not in sys.path:
    sys.path.insert(0, _ASSET_DIR)

try:
    from .test_answer_words import HookCase
    from .test_start_work_autopilot import KEEP_B, AutopilotCase, plan_text
except ImportError:
    from test_answer_words import HookCase
    from test_start_work_autopilot import KEEP_B, AutopilotCase, plan_text

import autopilot  # noqa: E402
import autopilot_shell as sh  # noqa: E402

SCRIPTS = {
    "test": "node --test",
    "test:foo": "node t.mjs",
    "foo": "node foo.mjs",
    "build": "tsc && git push origin main",
    "chain": "npm run mid",
    "mid": "npm run foo",
    "deep1": "npm run deep2",
    "deep2": "npm run deep3",
    "deep3": "npm run deep4",
    "deep4": "npm run foo",
    "missing": "npm run nope",
    "prehooked": "npm version patch",
    "hooked": "node foo.mjs",
    "release": "node r.mjs",
    "ship": "npm publish",
    "tagger": "git tag v1",
    "pusher": "node x.mjs && git push",
    "ghrel": "gh release create v1",
    "cs": "changeset publish",
    "dist": "npm dist-tag add x@1 latest",
    "prefixed": "npm --prefix ../x run foo",
    "ver": "npm --version",
    "verv": "npm -v && node ok.mjs",
    "pver": "pnpm --version",
    "check:version": "node tools/check-version-lockstep.mjs",
    "version:check": "node tools/check-version-lockstep.mjs",
    "callsver": "npm run check:version && npm run version:check",
    "all": "npm-run-all foo mid",
    "yarnpub": "yarn npm publish",
    "pnpmpub": "pnpm -r publish",
    "silentpub": "npm --silent publish",
    "regpub": "npm --registry https://r.example publish",
    "foopub": "npm --foo bar publish",
    "bump": "npm version patch",
    "commit": "git commit -am x",
    "gclean": "git clean -fd",
    "gconfig": "git config user.name x",
    "allbad": "run-s foo ship",
    "globbed": "run-p 'lint:*'",
}


class ShellCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(os.path.realpath(self._tmp.name))
        self.ws = base / "ws"
        self.outside = base / "outside"
        (self.ws / "logs").mkdir(parents=True)
        (self.ws / "logs" / "file.log").write_text("working\n", encoding="utf-8")
        (self.ws / "sub" / "foo-1").mkdir(parents=True)
        (self.ws / "src").mkdir()
        (self.ws / "src" / "a.mjs").write_text("export const a = 1;\n", encoding="utf-8")
        (self.ws / "package.json").write_text(json.dumps({"scripts": SCRIPTS}), encoding="utf-8")
        (self.ws / "packages" / "x").mkdir(parents=True)
        (self.ws / "packages" / "x" / "package.json").write_text(
            json.dumps({"scripts": {"foo": "node x.mjs", "test": "node --test"}}), encoding="utf-8"
        )
        self.outside.mkdir()
        (self.outside / "package.json").write_text(json.dumps({"scripts": {"test": "node --test"}}), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def kind(self, command):
        return sh.classify(command, self.ws, self.ws).kind

    def passes(self, command):
        self.assertEqual(self.kind(command), "allow", command)

    def stays_out(self, command):
        kind = self.kind(command)
        self.assertNotIn(kind, {"allow", "unasked"}, f"{command} -> {kind}")


class WaitLoopsAndReadChains(ShellCase):
    def test_flat_wait_loops_of_reads_run(self):
        for command in (
            "until grep -q done logs/file.log; do sleep 30; done",
            f'until grep -qE "done x|# exit" {self.ws}/logs/file.log; do sleep 30; done',
            "until test -f logs/file.log; do sleep 5; done",
            "while test -f logs/missing.log; do sleep 5; done",
            "until grep -q done logs/file.log; do sleep 30; date -u; tail -n 2 logs/file.log; done",
        ):
            with self.subTest(command=command):
                self.passes(command)

    def test_a_read_chain_before_a_cd_runs(self):
        for command in (
            f"date -u +%H:%M; cd {self.ws}/sub && ls -d foo-* 2>/dev/null",
            f"cd {self.ws}/sub && ls -d foo-* 2>/dev/null",
            "find . -type f -mmin -5 | head; echo ---; ls",
        ):
            with self.subTest(command=command):
                self.passes(command)

    def test_plain_date_forms_are_reads(self):
        for command in ("date", "date -u", "date -R", "date +%Y-%m-%d", "date -u +%H:%M"):
            with self.subTest(command=command):
                self.passes(command)

    def test_loops_that_write_run_programs_or_nest_stay_out(self):
        for command in (
            "until rm -rf x; do sleep 1; done",
            "until test -f a; do rm -rf logs; done",
            "until test -f a; do rm logs/*.log; done",
            "until grep -q x $(cat f); do sleep 1; done",
            "until test -f `cat f`; do sleep 1; done",
            "until test -f a; do echo hi > out.txt; done",
            "until test -f a; do echo hi >> logs/file.log; done",
            "until test -f a; do touch new.txt; done",
            "until test -f a; do git switch -c x; done",
            "until test -f a; do node src/a.mjs; done",
            "until test -f a; do npm test; done",
            "until test -f a; do for f in a b; do cat $f; done; done",
            "until test -f a; do until true; do sleep 1; done; done",
            "for f in a b; do until test -f $f; do sleep 1; done; done",
            "until test -f a; do sleep 1; done & ls",
            "until test -f a; do sleep 1; done; rm -rf logs",
        ):
            with self.subTest(command=command):
                self.stays_out(command)

    def test_a_cd_is_still_followed_only_through_and(self):
        for command in ("cd sub; ls", "date; cd sub || ls", "ls | cd sub && ls", "cd sub && ls; rm -rf foo-1"):
            with self.subTest(command=command):
                self.stays_out(command)


class ProjectNpmScripts(ShellCase):
    def test_declared_scripts_and_test_args_run(self):
        for command in (
            "npm test -- --watch=false",
            "npm test -- src/a.mjs",
            "npm run test:foo -- --grep x",
            "npm run foo",
            "npm run-script foo",
            "npm run chain",
            "npm --prefix packages/x run foo",
            "npm --prefix packages/x test -- --watch=false",
        ):
            with self.subTest(command=command):
                self.passes(command)

    def test_other_npm_forms_still_park(self):
        for command in (
            "npm run",
            "npm run nope",
            "npm run foo --silent",
            "npm run release",
            "npm install",
            "npm ci",
            "npm exec x",
            "npm link",
            "npm publish",
            "npm version patch",
            f"npm --prefix {self.outside} test",
            "npm --prefix ../outside test",
            "npm test -- ../outside/x",
            "npm run foo; rm -rf x",
        ):
            with self.subTest(command=command):
                self.stays_out(command)

    def test_a_script_body_that_releases_parks(self):
        for name in (
            "build", "ship", "deep1", "missing", "hooked", "tagger", "pusher", "ghrel", "cs", "dist", "prefixed",
            "yarnpub", "pnpmpub", "silentpub", "regpub", "foopub", "commit", "gclean", "gconfig", "allbad", "globbed",
        ):
            with self.subTest(script=name):
                self.stays_out(f"npm run {name}")
        # `bump` is declared but its body is `npm version patch`: the body check parks it, not only its name.
        self.assertFalse(sh._npm_declared_run(["run", "bump"], self.ws, self.ws))

    def test_version_checks_that_only_read_still_run(self):
        for name in ("ver", "verv", "pver", "check:version", "version:check", "callsver", "all"):
            with self.subTest(script=name):
                self.assertFalse(sh._npm_reaches_release(SCRIPTS, name), name)
        for name in ("ver", "verv", "pver", "callsver", "all"):
            with self.subTest(script=name):
                self.passes(f"npm run {name}")


class ClearCase(AutopilotCase):
    def setUp(self):
        super().setUp()
        (self.ws / "package.json").write_text(json.dumps({"scripts": {"test": "node --test", "foo": "node foo.mjs"}}), encoding="utf-8")
        (self.ws / "logs").mkdir()
        (self.ws / "logs" / "file.log").write_text("", encoding="utf-8")

    def park_some(self):
        self.assertIn("parked this call", self.term(f"{KEEP_B}touch one.txt")["message"])
        self.assertIn("parked this call", self.term("git push origin feat/x")["message"])
        self.assertIn("parked this call", self.term("cat $V0/a")["message"])
        self.assertIsNotNone(autopilot.guard("write_file", {"path": str(self.outside / "x.txt"), "content": "1"}, self.sid))


class LitClear(ClearCase):
    def test_lit_clear_drops_every_parked_step_without_refusing_any(self):
        self.start()
        self.park_some()
        self.end()
        handled, context = self.prompt("lit clear")
        self.assertTrue(handled)
        self.assertIn("lit clear", context)
        self.assertIn("4 parked steps", context)
        state = self.state()
        self.assertEqual(state["steps"], [])
        self.assertEqual(state["boundaries"], [])
        self.assertEqual(state.get("denied", []), [])
        self.assertFalse(state.get("snapshot"))
        self.assertIn("parked this call", self.term(f"{KEEP_B}touch one.txt")["message"])

    def test_lit_clear_resets_the_full_list_counters(self):
        self.start()
        with patch.object(autopilot, "MAX_B", 1):
            self.term(f"{KEEP_B}touch one.txt")
            self.assertIn("lit clear", self.term(f"{KEEP_B}touch two.txt")["message"])
            self.assertEqual(self.state()["overflow"]["B"], 1)
            self.prompt("lit clear")
            self.assertFalse(any(self.state().get("overflow", {}).values()))
            self.assertIn("parked this call", self.term(f"{KEEP_B}touch two.txt")["message"])

    def test_the_korean_word_and_only_the_whole_prompt_count(self):
        self.start()
        self.term(f"{KEEP_B}touch one.txt")
        for text in ("please lit clear", "lit clear now", "`lit clear`", "lit  clear x"):
            with self.subTest(text=text):
                handled, _ = self.prompt(text)
                self.assertFalse(handled)
                self.assertEqual(len(self.state()["steps"]), 1)
        handled, _ = self.prompt("lit 비우기")
        self.assertTrue(handled)
        self.assertEqual(self.state()["steps"], [])

    def test_lit_deny_still_refuses_what_it_dropped(self):
        self.start()
        self.term(f"{KEEP_B}touch one.txt")
        self.prompt("lit deny")
        self.assertIn("denied", self.term(f"{KEEP_B}touch one.txt")["message"])

    def test_the_list_names_lit_clear_after_lit_deny(self):
        self.write_plan(plan_text(["- [x] 1. first row", "- [ ] 2. second row", "  BLOCKED: needs the API key from the user"]))
        self.start()
        self.term(f"{KEEP_B}touch one.txt")
        answers = self.end().split("Answer with one of:\n", 1)[1].splitlines()
        deny = next(i for i, line in enumerate(answers) if line.startswith("  `lit deny`"))
        self.assertTrue(answers[deny + 1].startswith("  `lit clear`"), answers)


class FullListsStillRunCoveredCalls(ClearCase):
    def test_reads_tests_scripts_loops_and_chains_run_with_every_list_full(self):
        self.start()
        with patch.object(autopilot, "MAX_B", 1), patch.object(autopilot, "MAX_X", 1), patch.object(autopilot, "MAX_HELD", 1):
            self.park_some()
            self.assertIn("safety stop", self.term(f"{KEEP_B}touch two.txt")["message"])
            self.assertIn("safety stop", self.term("git push origin feat/y")["message"])
            self.assertIn("safety stop", self.term("cat $V0/b")["message"])
            for command in (
                "cat src/a.mjs",
                "ls",
                "git status",
                "node src/a.mjs",
                "npm test",
                "npm run foo",
                "until test -f logs/file.log; do sleep 1; done",
                "date -u; ls src",
            ):
                with self.subTest(command=command):
                    self.assertIsNone(self.term(command))


class LitClearWithNoRun(HookCase):
    def test_lit_clear_with_no_run_says_nothing_was_parked(self):
        result = self.hook("lit clear", "s1")
        self.assertEqual(result.get("action"), "block", result)
        self.assertEqual(
            result.get("message"), "LitHermes: no start-work run of this session is open, so `lit clear` cleared 0 parked steps."
        )
        self.assertEqual(self.runs(), [])


if __name__ == "__main__":
    unittest.main()
