"""The answer words the user types to a waiting question or a start-work run: `go`, `lit approve`, `lit deny`, `lit cancel`.

Each word must do what it says. The hook-path cases drive the loaded plugin package the way Hermes does
(``_pre_llm_call`` for the typed prompt, ``_post_llm_call`` for the end of the asking turn); the parked-list cases
drive the autopilot module the way ``test_start_work_autopilot`` does.
"""

from __future__ import annotations

import fcntl
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

try:
    from .autonomy_test_support import pin_ask
    from .natural_routing_test_support import NaturalRoutingCase
    from .test_start_work_autopilot import KEEP_B, AutopilotCase, plan_text
except ImportError:
    from autonomy_test_support import pin_ask
    from natural_routing_test_support import NaturalRoutingCase
    from test_start_work_autopilot import KEEP_B, AutopilotCase, plan_text

import autopilot  # noqa: E402

PLAN = """# Plan

## Todos
- [x] 1. Write the parser
- [ ] 2. Wire the route

## Final verification
- [ ] F1. Plan compliance

## Done when
- Every row above is ticked.
- check: `npm test`
"""
GO_NOTHING = "LitHermes go: no plan is waiting for approval in this session; type `/start-work plans/p.md` to start it."


def _failing_check(argv, **kwargs):
    return SimpleNamespace(returncode=1)


class HookCase(NaturalRoutingCase):
    """A project folder with plans/p.md, driven through the plugin's own prompt and turn-end hooks."""

    def setUp(self):
        super().setUp()
        pin_ask(os.environ["HERMES_HOME"])
        self.ws = Path(os.path.realpath(tempfile.mkdtemp(prefix="answers-ws-")))
        (self.ws / "plans").mkdir()
        (self.ws / "plans" / "p.md").write_text(PLAN, encoding="utf-8")
        self._cwd = os.getcwd()
        os.chdir(self.ws)
        self.addCleanup(os.chdir, self._cwd)
        self.gp = self.core._goal_pipeline
        self.pilot = self.pkg.autopilot
        self.pilot.forget_all()
        self.addCleanup(self.pilot.forget_all)
        self.addCleanup(self.pkg.bounded_work._PENDING_TOKEN_REPLY.clear)

    def hook(self, message, session="s1", folder=None, **extra):
        if folder is not None:
            os.chdir(folder)
        try:
            return self.pkg._pre_llm_call(user_message=message, session_id=session, platform="cli", **extra) or {}
        finally:
            os.chdir(self.ws)

    def ask(self, session="s1", folder=None):
        """The asking turn: the turn starts, lit-plan records the question, the turn ends and binds it."""
        folder = folder or self.ws
        self.hook("plan the thing", session, folder=folder)
        out = self.gp.propose(folder, "plans/p.md", run=_failing_check)
        os.chdir(folder)
        try:
            self.pkg._post_llm_call(session_id=session, platform="cli", user_message="plan the thing", assistant_response="")
        finally:
            os.chdir(self.ws)
        self.assertTrue(out.get("consent"), out)
        return out

    def consent_file(self, folder=None):
        return self.gp.goal_dir(folder or self.ws) / "consent.json"

    def runs(self, folder=None):
        root = (folder or self.ws) / ".hermes" / "lithermes" / "runs"
        return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(root.glob("*/state.json"))]

    def pilot_state(self, folder=None):
        root = (folder or self.ws) / ".hermes" / "lithermes" / "runs"
        found = [self.pilot.load(f.parent) for f in root.glob("*/autopilot.json")]
        self.assertEqual(len(found), 1, found)
        return found[0]


class GoAnswersThePlanQuestion(HookCase):
    def test_go_answers_the_waiting_question_exactly_as_yes_does(self):
        for index, word in enumerate(("yes", "go", "GO", "lit go", "ㄱㄱ", "진행")):
            with self.subTest(word=word):
                session = f"s-{index}"
                plans = self.ws / f"w{index}"
                (plans / "plans").mkdir(parents=True)
                (plans / "plans" / "p.md").write_text(PLAN, encoding="utf-8")
                self.ask(session, folder=plans)
                context = self.hook(word, session, folder=plans).get("context", "")
                self.assertIn("Work started from plans/p.md. No goal set.", context)
                self.assertFalse(self.consent_file(plans).exists(), "the question is used up")
                self.assertEqual([Path(r["plan"]).name for r in self.runs(plans)], ["p.md"])
                self.assertFalse((self.gp.goal_dir(plans) / "intent.json").exists(), "only `yes goal` takes the offered goal")
                self.assertIsNotNone(self.pilot.run_for_session(session), "the started run belongs to the session that answered")
                self.assertNotIn("<lithermes-autopilot schema", context, "the start token never reaches the model")

    def test_go_finds_the_question_from_a_nested_session_folder(self):
        self.ask("s1")
        nested = self.ws / "nested"
        nested.mkdir()
        context = self.hook("go", "s1", folder=nested).get("context", "")
        self.assertIn("Work started from plans/p.md. No goal set.", context)
        self.assertEqual(len(self.runs()), 1, "the run starts in the project that asked")
        self.assertFalse(self.consent_file().exists())

    def test_go_after_compaction_answers_the_question_of_the_session_it_continues(self):
        self.ask("before-compaction")
        context = self.hook("go", "after-compaction", parent_session_id="before-compaction").get("context", "")
        self.assertIn("Work started from plans/p.md.", context)
        self.assertIsNotNone(self.pilot.run_for_session("after-compaction"))

    def test_a_refused_start_keeps_the_question_for_the_same_word(self):
        for word in ("go", "yes"):
            with self.subTest(word=word):
                self.pilot.forget_all()
                self.ask("s1")
                (self.ws / "plans" / "p.md").write_text(PLAN.replace("Wire the route", "Wire <deliverable>"), encoding="utf-8")
                refused = self.hook(word, "s1").get("context", "")
                self.assertIn("Plan not started", refused)
                self.assertTrue(self.consent_file().exists(), f"{word}: a refused start keeps the question")
                (self.ws / "plans" / "p.md").write_text(PLAN, encoding="utf-8")
                self.assertIn("Work started from plans/p.md.", self.hook(word, "s1").get("context", ""))
                self.hook("lit cancel", "s1")

    def test_go_with_nothing_waiting_starts_nothing_and_names_the_plan_to_type(self):
        context = self.hook("go", "s1").get("context", "")
        self.assertIn(GO_NOTHING, context)
        self.assertIn("If `go` answers a question you asked in your last reply, carry on with that", context)
        self.assertEqual(self.runs(), [])

    def test_go_never_answers_another_sessions_question(self):
        self.ask("s1")
        context = self.hook("go", "s2").get("context", "")
        self.assertIn("Approval not recorded for this session. Run: /start-work plans/p.md", context)
        self.assertEqual(self.runs(), [])
        self.assertTrue(self.consent_file().exists())

    def test_go_never_answers_an_expired_question(self):
        self.ask("s1")
        data = json.loads(self.consent_file().read_text(encoding="utf-8"))
        data["askedAt"] = time.time() - 121 * 60
        self.consent_file().write_text(json.dumps(data), encoding="utf-8")
        context = self.hook("go", "s1").get("context", "")
        self.assertIn(GO_NOTHING, context)
        self.assertEqual(self.runs(), [])
        self.assertTrue(self.consent_file().exists(), "the question waits for an explicit yes")

    def test_go_still_answers_a_question_asked_ninety_minutes_ago(self):
        self.ask("s1")
        data = json.loads(self.consent_file().read_text(encoding="utf-8"))
        data["askedAt"] = time.time() - 90 * 60
        self.consent_file().write_text(json.dumps(data), encoding="utf-8")
        context = self.hook("go", "s1").get("context", "")
        self.assertIn("Work started from plans/p.md. No goal set.", context)
        self.assertEqual(len(self.runs()), 1)

    def test_go_during_this_sessions_own_run_gets_no_hint(self):
        self.ask("s1")
        self.hook("go", "s1")
        self.assertNotIn("LitHermes go:", self.hook("go", "s1").get("context", ""))


class NoRunOpen(HookCase):
    def test_approve_approve_x_and_deny_with_no_run_start_nothing_and_say_so(self):
        lines = {
            "lit approve": "LitHermes: no run of this session is open, so `lit approve` ran nothing; no step is parked.",
            "lit approve x": "LitHermes: no run of this session is open, so `lit approve x` ran nothing; no step is parked.",
            "lit deny": "LitHermes: no run of this session is open, so `lit deny` cleared 0 parked steps.",
        }
        for word, line in lines.items():
            with self.subTest(word=word):
                result = self.hook(word, "s1")
                self.assertEqual(result.get("action"), "block", result)
                self.assertEqual(result.get("message"), line)
                self.assertEqual(self.runs(), [], f"{word} opens no run")


class CancelFindsTheRun(HookCase):
    def start(self, session="s1"):
        self.ask(session)
        self.assertIn("Work started", self.hook("go", session).get("context", ""))

    def test_cancel_from_another_session_closes_the_project_run_and_lifts_the_guard(self):
        self.start("s1")
        result = self.hook("lit cancel", "s2")
        self.assertEqual(result.get("action"), "block", result)
        self.assertEqual(
            result.get("message"),
            "LitHermes start-work cancelled the run of `p.md` (another session's run): its guard is off and 0 parked steps were cleared, none ran.",
        )
        self.assertEqual(self.pilot_state()["status"], "cancelled")
        self.assertIsNone(self.pilot.guard("terminal", {"command": "npm run build"}, "s1"))

    def test_cancel_from_a_nested_folder_finds_the_run_above_it(self):
        self.start("s1")
        nested = self.ws / "nested"
        nested.mkdir()
        result = self.hook("lit cancel", "s-nested", folder=nested)
        self.assertIn("LitHermes start-work cancelled the run of `p.md` (another session's run)", result.get("message", ""))
        self.assertEqual(self.pilot_state()["status"], "cancelled")

    def test_cancel_closes_the_goal_the_run_accepted(self):
        self.ask("s1")
        self.hook("yes goal", "s1")
        intent = self.gp.goal_dir(self.ws) / "intent.json"
        self.assertTrue(intent.exists())
        goal_id = json.loads(intent.read_text(encoding="utf-8"))["id"]
        self.hook("lit cancel", "s1")
        shown = self.pilot.turn_end("s1") or ""
        self.assertIn("LitHermes start-work cancelled the run of `p.md`", shown)
        self.assertIn(f"Its accepted goal [lit:{goal_id}] is closed too; if you pasted its /goal lines, type /goal clear.", shown)
        self.assertFalse(intent.exists())

    def test_cancel_with_no_run_says_where_it_looked(self):
        result = self.hook("lit cancel", "s1")
        self.assertEqual(result.get("action"), "block", result)
        self.assertEqual(
            result.get("message"),
            f"LitHermes: no run is open in this project (looked in {self.ws} and the folders above it), so nothing was closed.",
        )


class ParkedList(AutopilotCase):
    def setUp(self):
        super().setUp()
        self.write_plan(plan_text(["- [x] 1. first row", "- [ ] 2. second row", "  BLOCKED: needs the API key from the user"]))
        (self.ws / "ok.txt").write_text("", encoding="utf-8")

    def test_the_list_runs_in_the_order_the_steps_were_parked(self):
        self.start()
        self.term("touch ok.txt && mkdir -p out/dir")
        self.term("touch ok.txt && touch out/dir/x.txt")
        shown = self.end()
        # Shown newest first, while the answer runs the steps in the order they were parked (bottom up).
        self.assertIn("newest first (an answer runs them in the order they were parked, bottom up)", shown)
        self.assertIn("1. [B] `touch ok.txt && touch out/dir/x.txt`\n2. [B] `touch ok.txt && mkdir -p out/dir`", shown)
        self.assertEqual(
            [entry["command"] for entry in self.state()["snapshot"]["steps"]],
            ["touch ok.txt && mkdir -p out/dir", "touch ok.txt && touch out/dir/x.txt"],
        )
        self.prompt("lit approve")
        self.assertTrue((self.ws / "out" / "dir" / "x.txt").is_file(), "mkdir ran before touch")
        self.assertEqual(self.state()["steps"], [])

    def test_approve_runs_nothing_when_a_step_was_parked_after_the_list(self):
        self.start()
        self.term("touch ok.txt shown.txt")
        self.end()
        self.term("touch ok.txt later.txt")
        handled, _ = self.prompt("lit approve")
        self.assertTrue(handled)
        self.assertFalse((self.ws / "shown.txt").exists(), "the shown step did not run either")
        self.assertFalse((self.ws / "later.txt").exists())
        self.assertEqual(len(self.state()["steps"]), 2)
        shown = self.end()
        self.assertIn(
            "LitHermes start-work ran nothing: 1 [B] step was parked after the list you answered (`touch ok.txt later.txt`). "
            "This is the list as it is now; answer it to run its steps.",
            shown,
        )
        self.assertIn("`touch ok.txt later.txt`", shown.split("ran nothing", 1)[1].split("\n", 1)[1])
        self.prompt("lit approve")
        self.assertTrue((self.ws / "shown.txt").exists())
        self.assertTrue((self.ws / "later.txt").exists())

    def test_approve_drops_a_step_whose_named_file_changed_and_names_it(self):
        self.start()
        self.term("touch ok.txt kept.txt")
        self.term("touch src/a.mjs stale.txt")
        self.end()
        (self.ws / "src" / "a.mjs").write_text("export const a = 2; // changed after parking\n", encoding="utf-8")
        self.prompt("lit approve")
        self.assertTrue((self.ws / "kept.txt").exists())
        self.assertFalse((self.ws / "stale.txt").exists(), "a stale step never runs")
        self.assertEqual(self.state()["steps"], [], "a stale step is dropped, not kept")
        self.assertIn(
            "Dropped 1 stale step, not run, because a file it names changed after it was parked: "
            "`touch src/a.mjs stale.txt` (`src/a.mjs`).",
            self.end(),
        )

    def test_approve_drops_a_step_whose_copy_destination_appeared(self):
        self.start()
        self.term("touch ok.txt && cp ok.txt copy.txt")
        self.end()
        (self.ws / "copy.txt").write_text("someone else's file\n", encoding="utf-8")
        self.prompt("lit approve")
        self.assertEqual((self.ws / "copy.txt").read_text(encoding="utf-8"), "someone else's file\n")
        self.assertIn("Dropped 1 stale step", self.end())

    def test_a_redirect_destination_is_recorded_as_absent(self):
        targets = autopilot._parked_targets("node build.mjs > out/new.txt", self.ws)
        self.assertIn({"path": str(self.ws / "out" / "new.txt"), "absent": True}, targets)

    def test_approve_x_drops_a_stale_x_step_too(self):
        self.start()
        (self.ws / "mark.mjs").write_text("import fs from 'node:fs'; fs.writeFileSync('x-ran.txt', '1');\n", encoding="utf-8")
        self.term("node mark.mjs --write x")
        self.end()
        (self.ws / "mark.mjs").write_text("process.exit(0); // changed\n", encoding="utf-8")
        self.prompt("lit approve x")
        self.assertFalse((self.ws / "x-ran.txt").exists())
        self.assertIn("Dropped 1 stale step", self.end())

    def test_deny_says_how_many_steps_it_cleared(self):
        self.start()
        self.term("npm run one")
        self.term("npm run two")
        self.prompt("lit deny")
        self.assertIn("Cleared 2 parked steps with `lit deny`; none ran.", self.end())
        self.term("npm run three")
        self.prompt("lit deny")
        self.assertIn("Cleared 1 parked step with `lit deny`; none ran.", self.end())
        self.prompt("lit deny")
        self.assertIn("Cleared 0 parked steps with `lit deny`; none ran.", self.end())


class CancelBoundRun(AutopilotCase):
    def test_cancel_says_in_one_line_what_it_closed(self):
        self.start()
        self.term("npm run build")
        handled, context = self.prompt("lit cancel")
        self.assertTrue(handled)
        self.assertIn("Do not continue its plan", context)
        self.assertIn(
            "LitHermes start-work cancelled the run of `p.md`: its guard is off and 1 parked step was cleared, none ran.",
            self.end(),
        )
        self.assertIsNone(self.term("npm run build"))

    def test_a_live_holder_gets_busy_and_a_dead_holders_lock_never_blocks(self):
        self.start()
        lock_file = self.run_dir() / ".autopilot.lock"
        taken, release = threading.Event(), threading.Event()

        def hold():
            with lock_file.open("a+", encoding="utf-8") as handle:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
                taken.set()
                release.wait(10)

        holder = threading.Thread(target=hold)
        holder.start()
        taken.wait(5)
        try:
            began = time.monotonic()
            handled, context = self.prompt("lit cancel")
            self.assertLess(time.monotonic() - began, 3.0)
            self.assertTrue(handled)
            self.assertIn("busy", context)
            self.assertEqual(self.state()["status"], "active")
        finally:
            release.set()
            holder.join()
        script = "import fcntl, sys; f = open(sys.argv[1], 'a+'); fcntl.flock(f.fileno(), fcntl.LOCK_EX)"
        subprocess.run([sys.executable, "-c", script, str(lock_file)], check=True)
        began = time.monotonic()
        handled, _ = self.prompt("lit cancel")
        self.assertLess(time.monotonic() - began, 1.0, "a lock its dead holder left is free at once")
        self.assertTrue(handled)
        self.assertIsNone(autopilot.run_for_session(self.sid))
