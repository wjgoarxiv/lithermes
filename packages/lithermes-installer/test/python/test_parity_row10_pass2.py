"""Plan row 10, pass 2: quality gates (Q01 Q02 Q03 Q05 Q08 Q09), X cells and backlog bugs, through the plugin's hooks."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import unittest

try:
    from .test_bounded_autopilot import _AutopilotCase
except ImportError:
    from test_bounded_autopilot import _AutopilotCase


class _HookCase(_AutopilotCase):
    sid = "gate-session"

    def setUp(self):
        super().setUp()
        before = os.getcwd()
        os.chdir(self.ws)
        self.addCleanup(os.chdir, before)
        (self.ws / "package.json").write_text(json.dumps({"scripts": {"test": "node --test"}}), encoding="utf-8")
        self.pkg.quality_gates.forget(self.sid)
        self.addCleanup(self.pkg.quality_gates.forget, self.sid)

    def run_cli(self, *argv):
        parser = argparse.ArgumentParser()
        self.pkg._setup_lithermes_cli(parser)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = self.pkg._handle_lithermes_cli(parser.parse_args(list(argv)))
        return code, out.getvalue()

    def route(self, discipline):
        self.pkg.core._lit_reentry.remember(self.sid, discipline)
        self.addCleanup(self.pkg.core._lit_reentry.forget, self.sid)

    def prompt(self):
        self.pkg.quality_gates.new_prompt(self.sid)

    def edit(self, path, content="x = 1\n"):
        args = {"path": str(self.ws / path), "content": content}
        self.pkg._pre_tool_call(session_id=self.sid, tool_name="write_file", args=args)
        (self.ws / path).parent.mkdir(parents=True, exist_ok=True)
        (self.ws / path).write_text(content, encoding="utf-8")
        self.pkg._post_tool_call(session_id=self.sid, tool_name="write_file", args=args, result="{}", status="ok")

    def run_command(self, command, exit_code=0, output=""):
        self.pkg._post_tool_call(
            session_id=self.sid, tool_name="terminal", args={"command": command},
            result=json.dumps({"output": output, "exit_code": exit_code}), status="ok",
        )

    def verify(self, reply="Done: the change is in."):
        return self.pkg._pre_verify(session_id=self.sid, final_response=reply, platform="cli")

    def rows(self):
        return self.pkg.quality_gates.take_rows(self.sid)


class Q01ReceiptGate(_HookCase):
    def test_shadow_is_the_default_and_warns_with_the_check_named(self):
        self.route("lit-loop")
        self.prompt()
        self.edit("src/a.ts")
        self.assertIsNone(self.verify())
        self.assertIn("`npm test`", self.rows())

    def test_enforce_holds_then_a_passing_check_lets_the_turn_end(self):
        self.run_cli("config", "receiptGate", "enforce")
        self.route("lit-loop")
        self.prompt()
        self.edit("src/a.ts")
        held = self.verify()
        self.assertEqual(held["action"], "continue")
        self.assertIn("npm test", held["message"])
        self.run_command("npm test")
        self.assertIsNone(self.verify())

    def test_enforce_never_holds_a_third_time_for_one_prompt(self):
        self.run_cli("config", "receiptGate", "enforce")
        self.route("lit-loop")
        self.prompt()
        self.edit("src/a.ts")
        self.run_command("npm test", exit_code=1)
        self.assertIsNotNone(self.verify())
        self.assertIsNotNone(self.verify())
        self.assertIsNone(self.verify())
        self.assertIn("after 2 holds", self.rows())

    def test_a_docs_only_change_and_off_stay_silent(self):
        self.run_cli("config", "receiptGate", "enforce")
        self.route("lit-loop")
        self.prompt()
        self.edit("README.md", "# hi\n")
        self.assertIsNone(self.verify())
        self.run_cli("config", "receiptGate", "off")
        self.edit("src/a.ts")
        self.assertIsNone(self.verify())
        self.assertEqual(self.rows(), "")

    def test_a_session_outside_a_work_route_is_not_gated(self):
        self.run_cli("config", "receiptGate", "enforce")
        self.prompt()
        self.edit("src/a.ts")
        self.assertIsNone(self.verify())

    def test_config_prints_both_keys_with_their_defaults(self):
        code, text = self.run_cli("config")
        self.assertEqual(code, 0)
        self.assertRegex(text, r"(?m)^receiptGate\s+shadow\s+\(off, shadow, enforce\)")
        self.assertRegex(text, r"(?m)^verifyNudge\s+off\s+\(on, off\)")
        code, text = self.run_cli("config", "receiptGate", "loud")
        self.assertEqual(code, 64)


class Q02VerifyNudge(_HookCase):
    def test_off_by_default(self):
        self.prompt()
        self.edit("src/a.py")
        self.assertIsNone(self.verify())

    def test_on_holds_once_per_edit_and_a_failing_check_counts(self):
        self.run_cli("config", "verifyNudge", "on")
        self.prompt()
        self.edit("src/a.py")
        self.assertEqual(self.verify()["action"], "continue")
        self.assertIsNone(self.verify(), "the same edit is never nudged twice")
        self.edit("src/b.py")
        self.run_command("pytest", exit_code=1)
        self.assertIsNone(self.verify(), "a failing check is still a check that ran")
        self.edit("src/c.py")
        self.assertIsNotNone(self.verify(), "a later edit earns one more")


class Q03InterfaceProbe(_HookCase):
    def test_an_interface_edit_without_a_probe_is_held(self):
        self.route("lit-loop")
        self.prompt()
        self.edit("web/index.html", "<p>hi</p>\n")
        held = self.verify()
        self.assertEqual(held["action"], "continue")
        self.assertIn("Interface limitation:", held["message"])

    def test_a_clean_probe_after_the_edit_lets_it_end(self):
        self.route("lit-loop")
        self.prompt()
        self.edit("web/index.html", "<p>hi</p>\n")
        self.run_command("node probe.mjs --static web/index.html --out out", 0, "0 findings; Approve\n")
        self.assertIsNone(self.verify())

    def test_a_backend_file_under_app_is_never_held(self):
        self.route("lit-loop")
        self.prompt()
        self.edit("app/server/api.ts")
        self.assertIsNone(self.pkg.quality_gates.interface_hold(self.sid, "", armed=True))

    def test_the_limitation_line_lets_it_end_with_a_warning(self):
        self.route("lit-loop")
        self.prompt()
        self.edit("web/index.html", "<p>hi</p>\n")
        self.assertIsNone(self.pkg.quality_gates.interface_hold(
            self.sid, "Done.\nInterface limitation: no browser in this sandbox", armed=True))
        self.assertIn("Interface limitation", self.rows())

    def test_at_most_two_holds_per_turn(self):
        gates = self.pkg.quality_gates
        self.route("lit-loop")
        self.prompt()
        self.edit("web/index.html", "<p>hi</p>\n")
        self.run_command("node probe.mjs --static web/index.html --out out", 1, "3 findings; Block\n")
        self.assertIsNotNone(gates.interface_hold(self.sid, "", armed=True))
        self.assertIsNotNone(gates.interface_hold(self.sid, "", armed=True))
        self.assertIsNone(gates.interface_hold(self.sid, "", armed=True))
        self.assertIn("still failing", self.rows())

    def test_a_start_work_turn_is_left_out(self):
        self.prompt()
        self.edit("web/index.html", "<p>hi</p>\n")
        self.assertIsNone(self.verify())


class Q05AddedComments(_HookCase):
    def context(self):
        return self.pkg.core.consume_post_edit_context(self.sid)

    def test_a_new_whole_line_comment_is_handed_over(self):
        self.edit("src/a.js", "const x = 1;\n")
        self.context()
        self.edit("src/a.js", "// sets x\nconst x = 1;\n")
        block = self.context()
        self.assertIn('"// sets x"', block)
        self.assertIn("comment-checker", block)

    def test_a_trailing_comment_is_not_handed_over_and_the_limit_is_stated(self):
        self.edit("src/a.js", "const x = 1; // sets x\n// lead\n")
        block = self.context()
        self.assertNotIn("sets x", block)
        self.assertIn("a comment after code on the same line is not listed", block)

    def test_a_kept_comment_is_not_new(self):
        self.edit("src/a.py", "# note\nx = 1\n")
        self.context()
        self.edit("src/a.py", "# note\nx = 1\ny = 2\n")
        self.assertNotIn("lithermes-added-comments", self.context())

    def test_python_hash_comment_and_no_verdict_words(self):
        self.edit("src/b.py", "# note\nx = 1\n")
        # The temporary workspace's random name can hold any word, so its path is not judged.
        block = self.context().replace(str(self.ws), "")
        self.assertIn('"# note"', block)
        for word in ("good", "bad", "redundant", "remove"):
            self.assertNotIn(word, block.split("</lithermes-added-comments>")[0].split("Judge")[0].lower().replace("lithermes", ""))

    def test_a_patch_replace_hands_over_the_added_line(self):
        args = {"path": str(self.ws / "src/c.ts"), "old_string": "let a = 1;", "new_string": "// why a\nlet a = 1;"}
        self.pkg._post_tool_call(session_id=self.sid, tool_name="patch", args=args, result="{}", status="ok")
        self.assertIn('"// why a"', self.context())


_DELEGATING = (
    "# Plan\n\n## Todos\n- [ ] 1. Build the parser.\n  Executor: delegate_task child\n- [ ] 2. Wire it.\n\n"
    "## Final verification wave\n- [ ] F1. Verify.\n"
)


class Q09PlanCheckRunsTheOrchestrationCheck(_HookCase):
    def test_a_delegating_plan_without_its_section_fails_plan_check(self):
        (self.ws / "plans").mkdir(exist_ok=True)
        (self.ws / "plans" / "d.md").write_text(_DELEGATING, encoding="utf-8")
        code, text = self.run_cli("plan", "check", "plans/d.md")
        self.assertEqual(code, 1, text)
        self.assertIn("## Orchestration", text)


class X25ScaffoldNeverOverwritesHandEdits(_HookCase):
    def test_a_plain_rerun_is_a_no_op_and_reset_needs_force_for_a_hand_edit(self):
        core = self.pkg.core
        first = core.scaffold_plan("slug-x", self.ws)
        draft = first["draft"]
        self.assertTrue(core.scaffold_plan("slug-x", self.ws, reset=True)["created"], "an untouched draft resets")
        with open(draft, "a", encoding="utf-8") as handle:
            handle.write("\nmy own notes\n")
        with self.assertRaises(ValueError) as caught:
            core.scaffold_plan("slug-x", self.ws, reset=True)
        self.assertIn("--force", str(caught.exception))
        self.assertIn("my own notes", open(draft, encoding="utf-8").read())
        self.assertTrue(core.scaffold_plan("slug-x", self.ws, reset=True, force=True)["created"])
        self.assertNotIn("my own notes", open(draft, encoding="utf-8").read())

    def test_a_second_writer_on_one_slug_reports_busy(self):
        core = self.pkg.core
        first = core.scaffold_plan("slug-y", self.ws)
        lock = first["draft"] + ".lock"
        open(lock, "w").close()
        with self.assertRaises(ValueError) as caught:
            core.scaffold_plan("slug-y", self.ws, reset=True)
        self.assertIn("busy", str(caught.exception))
        os.remove(lock)

    def test_the_cli_scaffold_route_refuses_without_force(self):
        code, text = self.run_cli("plan", "scaffold", "slug-z")
        self.assertEqual(code, 0, text)
        draft = json.loads(text)["draft"]
        with open(draft, "a", encoding="utf-8") as handle:
            handle.write("\nedit\n")
        code, text = self.run_cli("plan", "scaffold", "slug-z", "--reset")
        self.assertEqual(code, 1, text)
        self.assertIn("--force", text)


_OPEN = "# {0}\n\n## Todos\n- [ ] 1. Do {0}.\n\n## Final verification wave\n- [ ] F1. Verify {0}.\n"
_DONE = "# {0}\n\n## Todos\n- [x] 1. Do {0}.\n\n## Final verification wave\n- [x] F1. Verify {0}.\n"


class X04StartWorkWithoutAPlanName(_HookCase):
    def write(self, name, text):
        (self.ws / "plans").mkdir(exist_ok=True)
        (self.ws / "plans" / f"{name}.md").write_text(text.format(name), encoding="utf-8")

    def dry(self, args=""):
        return str(self.pkg.core.command_start_work(f"{args} --dry-run --worktree {self.ws}".strip()))

    def test_the_only_open_plan_starts_even_beside_a_finished_newer_one(self):
        self.write("a", _OPEN)
        self.write("b", _DONE)
        out = self.dry()
        self.assertNotIn("BLOCKED", out)
        self.assertIn("a.md", out)

    def test_two_open_plans_list_both_and_start_nothing(self):
        self.write("a", _OPEN)
        self.write("b", _OPEN)
        out = self.dry()
        self.assertIn("plans/a.md", out)
        self.assertIn("plans/b.md", out)
        self.assertIn("nothing was started", out)
        with self.assertRaises(ValueError):
            self.pkg.core.command_start_work(f"--worktree {self.ws}")
        self.assertFalse((self.ws / ".hermes").exists() and any((self.ws / ".hermes").rglob("autopilot.json")))

    def test_no_plans_folder_says_there_is_no_open_plan(self):
        self.assertIn("no open plan", self.dry())

    def test_a_named_plan_starts_with_two_open(self):
        self.write("a", _OPEN)
        self.write("b", _OPEN)
        out = self.dry("b")
        self.assertNotIn("BLOCKED", out)
        self.assertIn("b.md", out)


class X16InterfaceModeReachesTheModel(_HookCase):
    def context(self, prompt):
        out = self.pkg._pre_llm_call(session_id="ui-" + str(abs(hash(prompt))), user_message=prompt, platform="cli")
        return str((out or {}).get("context") or "")

    def test_audit_is_read_only_and_reaches_the_model(self):
        text = self.context("lit audit the settings page")
        self.assertIn("Interface mode: audit", text)
        self.assertIn("read-only", text)

    def test_audit_with_a_fix_is_an_editing_mode(self):
        self.assertNotIn("Interface mode: audit", self.context("lit audit and fix the settings page"))

    def test_polish_with_a_new_layout_is_build(self):
        self.assertIn("Interface mode: build", self.context("lit polish the header with a new layout"))

    def test_a_paragraph_is_not_an_interface(self):
        self.assertNotIn("Interface mode:", self.context("lit 이 문단 다듬어줘"))

    def test_harden_and_its_negation(self):
        self.assertIn("Interface mode: harden", self.context("lit harden the signup page"))
        self.assertNotIn("Interface mode: harden", self.context("lit don't harden it, just style the signup page"))


class X23SessionStartPlanNotice(_HookCase):
    def write(self, name, text, age=0):
        (self.ws / "plans").mkdir(exist_ok=True)
        path = self.ws / "plans" / f"{name}.md"
        path.write_text(text.format(name), encoding="utf-8")
        stamp = 1_700_000_000 + age
        os.utime(path, (stamp, stamp))
        return path

    def first(self, session, folder=None):
        os.chdir(folder or self.ws)
        out = self.pkg._pre_llm_call(session_id=session, user_message="hello", platform="cli")
        return str((out or {}).get("context") or "")

    def test_the_newest_valid_plan_is_named_once_also_from_a_nested_folder(self):
        self.write("a", _OPEN, age=0)
        self.write("b", _OPEN, age=100)
        deep = self.ws / "src" / "deep"
        deep.mkdir(parents=True)
        (self.ws / ".git").mkdir()
        text = self.first("x23-a", deep)
        self.assertIn("plans/b.md", text)
        self.assertIn("1 open row", text)
        self.assertNotIn("plans/b.md", self.first("x23-a", deep), "only the first turn carries it")

    def test_a_symlink_and_a_malformed_plan_are_ignored(self):
        self.write("a", _OPEN, age=0)
        self.write("bad", "# bad\n\n## Todos\n- [ ] do it without a number\n", age=200)
        (self.ws / "plans" / "link.md").symlink_to(self.ws / "plans" / "a.md")
        text = self.first("x23-b")
        self.assertIn("plans/a.md", text)
        self.assertNotIn("bad.md", text)
        self.assertNotIn("link.md", text)

    def test_a_session_running_plan_a_is_not_pointed_at_newer_b(self):
        a = self.write("a", _OPEN, age=0)
        self.write("b", _OPEN, age=100)
        self.assertEqual(self.pkg.core.newest_plan_notice("x23-d", self.ws, str(a)), "")

    def test_no_plan_no_notice(self):
        self.assertNotIn("Newest plan", self.first("x23-c"))


class X18WorkflowOptIn(_HookCase):
    def context(self, prompt, session):
        out = self.pkg._pre_llm_call(session_id=session, user_message=prompt, platform="cli")
        return str((out or {}).get("context") or "")

    def test_workflow_and_ultracode_propose_and_ask_first(self):
        for prompt in ("lit workflow refactor the parser", "lit ultracode refactor the parser"):
            with self.subTest(prompt=prompt):
                text = self.context(prompt, "x18-" + prompt.split()[1])
                self.assertIn('mode="durable-workflow"', text)
                self.assertIn("Start it as a Kanban workflow? (yes / no)", text)
                self.assertIn("card id", text)
                self.assertIn("fall back", text)

    def test_a_casual_mention_is_an_ordinary_fix(self):
        text = self.context("the CI workflow is broken, lit fix it", "x18-casual")
        self.assertNotIn('mode="durable-workflow"', text)


class X03NotACrash(_HookCase):
    def test_a_refusal_opens_with_the_not_a_crash_line(self):
        self._start()
        denial = self.pkg._pre_tool_call(
            session_id="session-a", tool_name="write_file", args={"path": str(self.ws / "docs" / "x.md"), "content": "x"}
        )
        self.assertEqual(denial["action"], "block")
        self.assertTrue(denial["message"].startswith("Not a crash: LitHermes stopped this call on purpose."), denial)
        self.assertEqual(denial["message"].count("Not a crash"), 1)

    def test_an_allowed_call_is_untouched(self):
        self.assertIsNone(self.pkg._pre_tool_call(session_id="free", tool_name="read_file", args={"path": "a"}))


if __name__ == "__main__":
    unittest.main()
