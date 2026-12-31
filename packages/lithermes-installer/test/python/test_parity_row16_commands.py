"""Row-16 parity, part 1: one settings command (C15 with C07, C08), prune (C01), sessions (C04),
invite (C05), the project block (C06), public-read (C11), workflow-check and workflow-stage (C12)
and start-work-next (Y02), all on the plugin CLI ``hermes lithermes ...``.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_ASSET_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "assets", "lithermes-plugin"))
if _ASSET_DIR not in sys.path:
    sys.path.insert(0, _ASSET_DIR)

try:
    from .test_bounded_autopilot import _AutopilotCase as _PluginCase  # noqa: E402
except ImportError:
    from test_bounded_autopilot import _AutopilotCase as _PluginCase  # noqa: E402


def _hashes(*roots: Path) -> dict[str, str]:
    found = {}
    for root in roots:
        for path in sorted(root.rglob("*")):
            if path.is_symlink():
                found[str(path)] = "link:" + os.readlink(path)
            elif path.is_file():
                found[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
            else:
                found[str(path)] = "dir"
    return found


class _Cli(_PluginCase):
    def setUp(self):
        super().setUp()
        before = os.getcwd()
        os.chdir(self.ws)
        self.addCleanup(os.chdir, before)

    def run_cli(self, *argv):
        parser = argparse.ArgumentParser()
        self.pkg._setup_lithermes_cli(parser)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = self.pkg._handle_lithermes_cli(parser.parse_args(list(argv)))
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue()

    def config_file(self) -> Path:
        return self.hermes / "lithermes" / "config.json"

    def help_text(self) -> str:
        parser = argparse.ArgumentParser()
        self.pkg._setup_lithermes_cli(parser)
        return parser.format_help()


class C15OneSettingsCommand(_Cli):
    KEYS = ("autonomy", "receiptGate", "verifyNudge", "mark", "look", "cardWords", "notice", "autoHandoff",
            "club", "agentFile", "autoUpdate", "permissionMode", "bell", "attribution")

    def test_bare_config_lists_every_key_with_its_default_and_writes_nothing(self):
        before = _hashes(self.hermes, self.ws)
        code, text = self.run_cli("config")
        self.assertEqual(code, 0, text)
        rows = {line.split()[0]: line for line in text.splitlines() if line.strip() and not line.startswith(" ")}
        for key in self.KEYS:
            self.assertIn(key, rows, text)
        self.assertRegex(rows["autonomy"], r"autonomy\s+zero-touch\s+\(zero-touch, ask\)")
        self.assertRegex(rows["mark"], r"mark\s+on\s+\(on, meta, off\)")
        self.assertRegex(rows["look"], r"look\s+on\s+\(on, still, off\)")
        self.assertRegex(rows["notice"], r"notice\s+on\s+\(on, off\)")
        self.assertRegex(rows["autoHandoff"], r"autoHandoff\s+off\s+\(off, 1-99\)")
        self.assertIn("host-no", rows["attribution"])
        self.assertIn("hermes lithermes config <key> <value>", text)
        self.assertEqual(_hashes(self.hermes, self.ws), before)

    def test_setting_autonomy_to_ask_prints_one_line_and_the_next_run_asks(self):
        code, text = self.run_cli("config", "autonomy", "ask")
        self.assertEqual((code, text.strip().splitlines()[0]), (0, "AUTONOMY: ask"))
        self.assertEqual(self.pkg.zero_touch.autonomy_mode(user_invoked=True), "ask")

    def test_a_wrong_value_names_the_choices_exits_64_and_writes_nothing(self):
        self.run_cli("config", "autonomy", "ask")
        before = self.config_file().read_bytes()
        code, text = self.run_cli("config", "autonomy", "maybe")
        self.assertEqual(code, 64)
        self.assertIn("zero-touch, ask", text)
        self.assertEqual(self.config_file().read_bytes(), before)

    def test_an_unknown_key_names_every_key_including_autonomy(self):
        code, text = self.run_cli("config", "frobnicate", "on")
        self.assertEqual(code, 64)
        for key in self.KEYS:
            self.assertIn(key, text)
        self.assertFalse(self.config_file().exists())

    def test_notice_off_is_listed_and_switches_the_park_message_off(self):
        self.assertEqual(self.run_cli("config", "notice", "off")[1].strip(), "NOTICE: off")
        self.assertRegex(self.run_cli("config")[1], r"(?m)^notice\s+off\b")
        self.assertFalse(self.pkg.park_ping.enabled({})[0])

    def test_look_writes_the_card_setting_and_keeps_the_widget_record(self):
        card = self.hermes / "lithermes" / "tui-card.json"
        card.parent.mkdir(parents=True, exist_ok=True)
        card.write_text(json.dumps({"mode": "on", "sha256": "a" * 64}) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli("config", "look", "still")[1].splitlines()[0], "LOOK: still")
        saved = json.loads(card.read_text(encoding="utf-8"))
        self.assertEqual(saved, {"mode": "still", "sha256": "a" * 64})

    def test_card_words_switch_sits_beside_the_look_and_neither_loses_the_other(self):
        card = self.hermes / "lithermes" / "tui-card.json"
        card.parent.mkdir(parents=True, exist_ok=True)
        card.write_text(json.dumps({"mode": "still", "sha256": "a" * 64}) + "\n", encoding="utf-8")
        self.assertRegex(self.run_cli("config")[1], r"(?m)^cardWords\s+on\s+\(on, off\)")
        self.assertEqual(self.run_cli("config", "cardWords", "off")[1].splitlines()[0], "CARD_WORDS: off")
        self.assertRegex(self.run_cli("config")[1], r"(?m)^cardWords\s+off\b")
        self.run_cli("config", "look", "on")
        saved = json.loads(card.read_text(encoding="utf-8"))
        self.assertEqual(saved, {"mode": "on", "sha256": "a" * 64, "words": "off"})
        self.assertEqual(self.run_cli("config", "cardWords", "loud")[0], 64)

    def test_glyphs_is_not_a_key_because_auto_is_the_only_choice(self):
        code, text = self.run_cli("config", "glyphs", "round")
        self.assertNotEqual(code, 0, text)
        self.assertNotIn("glyphs", self.run_cli("config")[1])
        self.assertFalse((self.hermes / "lithermes" / "tui-card.json").exists())

    def test_mark_takes_on_meta_off_and_refuses_anything_else(self):
        self.assertEqual(self.run_cli("config", "mark", "meta")[1].strip(), "MARK: meta")
        self.assertEqual(self.pkg.settings_cmd.mark(), "meta")
        before = self.config_file().read_bytes()
        code, text = self.run_cli("config", "mark", "yes")
        self.assertEqual(code, 64)
        self.assertIn("on, meta, off", text)
        self.assertEqual(self.config_file().read_bytes(), before)
        with mock.patch.dict(os.environ, {"LITHERMES_MARK": "off"}):
            self.assertEqual(self.pkg.settings_cmd.mark(), "off")

    def test_auto_handoff_takes_a_percent_or_off(self):
        self.assertEqual(self.run_cli("config", "autoHandoff", "65")[1].splitlines()[0], "AUTO_HANDOFF: 65")
        setting = self.pkg.auto_handoff.resolve({})
        self.assertEqual((setting.on, setting.percent), (True, 65))
        self.assertEqual(self.run_cli("config", "autoHandoff", "off")[1].splitlines()[0], "AUTO_HANDOFF: off")
        self.assertFalse(self.pkg.auto_handoff.resolve({}).on)
        self.assertEqual(self.run_cli("config", "autoHandoff", "150")[0], 64)

    def test_host_no_keys_refuse_a_value_and_say_why(self):
        code, text = self.run_cli("config", "attribution", "off")
        self.assertEqual(code, 64)
        self.assertIn("host-no", text)
        self.assertFalse(self.config_file().exists())

    def test_one_key_prints_its_own_row(self):
        code, text = self.run_cli("config", "receiptGate")
        self.assertEqual(code, 0)
        self.assertRegex(text.strip(), r"^receiptGate\s+shadow\s+\(off, shadow, enforce\)")

    def test_club_off_is_kept(self):
        self.assertEqual(self.run_cli("config", "club", "off")[1].strip(), "CLUB: off")
        self.assertEqual(self.pkg.settings_cmd.value("club"), "off")

    def test_permission_mode_is_stored_and_names_the_host_flag(self):
        code, text = self.run_cli("config", "permissionMode", "yolo")
        self.assertEqual(code, 0, text)
        self.assertEqual(text.splitlines()[0], "PERMISSION_MODE: yolo")
        self.assertIn("hermes --yolo", text)
        self.assertEqual(json.loads(self.config_file().read_text(encoding="utf-8"))["permissionMode"], "yolo")
        self.assertEqual(self.run_cli("config", "permissionMode", "turbo")[0], 64)

    def test_auto_update_off_stops_the_session_start_update(self):
        import importlib.util
        path = Path(_ASSET_DIR).parent / "npm-channel" / "auto_update.py"
        spec = importlib.util.spec_from_file_location("_row16_auto_update", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        kwargs = {"is_first_turn": True, "interactive": True, "hermes_home": str(self.hermes)}
        self.assertTrue(module.should_auto_update(kwargs=kwargs, env={}))
        self.assertEqual(self.run_cli("config", "autoUpdate", "off")[1].strip(), "AUTO_UPDATE: off")
        self.assertFalse(module.should_auto_update(kwargs=kwargs, env={}))

    def test_the_key_list_is_the_shared_one(self):
        shared = json.loads((Path(_ASSET_DIR) / "settings-keys.json").read_text(encoding="utf-8"))
        self.assertEqual(tuple(shared), self.pkg.settings_cmd.ALL_KEYS)
        self.assertEqual(set(shared), set(self.KEYS))

    def test_help_names_every_new_command(self):
        text = self.help_text()
        for command in ("config", "prune", "sessions", "invite", "agent-file", "public-read", "workflow-check",
                        "workflow-stage", "start-work-next"):
            self.assertIn(command, text)


class C06AgentFile(_Cli):
    def test_a_repo_without_agents_md_gets_the_block_and_a_second_run_changes_nothing(self):
        code, text = self.run_cli("agent-file", "project")
        self.assertEqual(code, 0, text)
        body = (self.ws / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("<!-- lithermes:begin -->", body)
        self.assertIn("<!-- lithermes:end -->", body)
        first = (self.ws / "AGENTS.md").read_bytes()
        self.assertIn("unchanged", self.run_cli("agent-file", "project")[1])
        self.assertEqual((self.ws / "AGENTS.md").read_bytes(), first)

    def test_user_text_above_and_below_stays_byte_identical(self):
        target = self.ws / "AGENTS.md"
        target.write_text("# Mine\n\nabove\n", encoding="utf-8")
        self.run_cli("agent-file", "project")
        target.write_text(target.read_text(encoding="utf-8") + "\nbelow\n", encoding="utf-8")
        body = target.read_text(encoding="utf-8")
        self.run_cli("agent-file", "project")
        self.assertEqual(target.read_text(encoding="utf-8"), body)
        self.assertTrue(body.startswith("# Mine\n\nabove\n"))
        self.assertTrue(body.endswith("\nbelow\n"))

    def test_a_linked_agents_md_is_left_alone(self):
        real = self.base / "elsewhere.md"
        real.write_text("theirs\n", encoding="utf-8")
        (self.ws / "AGENTS.md").symlink_to(real)
        code, text = self.run_cli("agent-file", "project")
        self.assertNotEqual(code, 0)
        self.assertIn("left as it is", text)
        self.assertEqual(real.read_text(encoding="utf-8"), "theirs\n")

    def test_global_block_goes_into_an_existing_soul_md_and_comes_out_again(self):
        soul = self.hermes / "SOUL.md"
        soul.write_text("You are mine.\n", encoding="utf-8")
        code, text = self.run_cli("config", "agentFile", "on")
        self.assertEqual(code, 0, text)
        self.assertTrue(text.startswith("AGENT_FILE: on"))
        self.assertIn("<!-- lithermes:begin -->", soul.read_text(encoding="utf-8"))
        self.run_cli("config", "agentFile", "off")
        self.assertEqual(soul.read_text(encoding="utf-8"), "You are mine.\n")

    def test_global_block_never_creates_soul_md(self):
        code, text = self.run_cli("config", "agentFile", "on")
        self.assertNotEqual(code, 0)
        self.assertFalse((self.hermes / "SOUL.md").exists())
        self.assertIn("SOUL.md", text)

    def test_lit_init_names_the_block_writer(self):
        skill = Path(_ASSET_DIR) / "skills" / "lit-init" / "SKILL.md"
        self.assertIn("hermes lithermes agent-file project", skill.read_text(encoding="utf-8"))


class C01Prune(_Cli):
    def _project(self):
        lines = ["# Project rules", "", "- `src/app.py` holds the app", "- keep imports sorted and use 4 spaces",
                 "The file src/app.py is where requests start."]
        lines += [f"line {n} of prose about the domain" for n in range(195)]
        (self.ws / "AGENTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (self.ws / "src" / "app.py").write_text("print(1)\n", encoding="utf-8")
        (self.ws / ".cursorrules").write_text("be brief\n", encoding="utf-8")

    def test_report_lists_each_file_with_tokens_and_changes_no_file(self):
        self._project()
        before = _hashes(self.ws, self.hermes)
        code, text = self.run_cli("prune")
        self.assertEqual(code, 0, text)
        self.assertIn("AGENTS.md", text)
        self.assertIn(".cursorrules", text)
        self.assertRegex(text, r"AGENTS\.md\s+~\d+ tokens")
        self.assertEqual(_hashes(self.ws, self.hermes), before)

    def test_a_listed_path_is_flagged_and_the_same_path_in_prose_is_not(self):
        self._project()
        data = json.loads(self.run_cli("prune", "--json")[1])
        agents = next(entry for entry in data["files"] if entry["name"] == "AGENTS.md")
        restates = [flag["line"] for flag in agents["flags"] if flag["kind"] == "restates-repo"]
        self.assertEqual(restates, [3])
        lint = [flag["line"] for flag in agents["flags"] if flag["kind"] == "lint-or-test"]
        self.assertEqual(lint, [4])

    def test_json_has_one_entry_per_file(self):
        self._project()
        code, text = self.run_cli("prune", "--json")
        self.assertEqual(code, 0)
        names = [entry["name"] for entry in json.loads(text)["files"]]
        self.assertEqual(sorted(names), sorted(set(names)))

    def test_a_linked_memory_file_is_listed_as_unreadable(self):
        target = self.base / "outside.md"
        target.write_text("x\n", encoding="utf-8")
        (self.ws / "AGENTS.md").symlink_to(target)
        before = _hashes(self.ws, self.hermes)
        code, text = self.run_cli("prune")
        self.assertEqual(code, 0)
        self.assertRegex(text, r"AGENTS\.md\s+unreadable")
        self.assertEqual(_hashes(self.ws, self.hermes), before)

    def test_the_whole_prompt_lit_prune_gets_the_report_and_a_quoted_one_does_not(self):
        self._project()
        out = self.pkg._pre_llm_call(session_id="s-prune", user_message="lit prune", platform="cli", cwd=str(self.ws))
        self.assertIn("~", out["context"])
        self.assertIn("edit nothing", out["context"])
        other = self.pkg._pre_llm_call(session_id="s-prune2", user_message="please lit prune my notes", platform="cli")
        self.assertNotIn("edit nothing", str((other or {}).get("context", "")))


class C05Invite(_Cli):
    def record(self) -> Path:
        return self.hermes / "lithermes" / "invite.json"

    def test_an_id_is_recorded_and_a_second_is_kept_out(self):
        code, text = self.run_cli("invite", "@alice")
        self.assertEqual(code, 0, text)
        self.assertIn("recorded", text)
        self.assertIn("github.com/wjgoarxiv/litfamily/discussions", text)
        first = self.record().read_bytes()
        code, text = self.run_cli("invite", "@bob")
        self.assertIn("kept", text)
        self.assertEqual(self.record().read_bytes(), first)
        self.assertEqual(json.loads(first)["inviter"], "alice")
        self.assertEqual(self.run_cli("invite", "alice")[1].split()[0], "INVITE:")

    def test_a_bad_id_exits_2_and_writes_nothing(self):
        code, _ = self.run_cli("invite", "@not a valid id!")
        self.assertEqual(code, 2)
        self.assertFalse(self.record().exists())

    def test_bare_invite_prints_the_line_to_share(self):
        code, text = self.run_cli("invite")
        self.assertEqual(code, 0)
        self.assertIn("lit invite @", text)

    def test_a_quoted_mention_records_nothing(self):
        self.pkg._pre_llm_call(session_id="s-inv", user_message='my friend said "lit invite @carol"', platform="cli")
        self.assertFalse(self.record().exists())

    def test_the_whole_prompt_records(self):
        out = self.pkg._pre_llm_call(session_id="s-inv2", user_message="lit invite @carol", platform="cli")
        self.assertIn("recorded", out["context"])
        self.assertEqual(json.loads(self.record().read_text(encoding="utf-8"))["inviter"], "carol")

    def test_a_linked_record_file_fails_and_is_not_followed(self):
        self.record().parent.mkdir(parents=True, exist_ok=True)
        target = self.base / "elsewhere.json"
        self.record().symlink_to(target)
        code, text = self.run_cli("invite", "@alice")
        self.assertNotEqual(code, 0)
        self.assertIn("failed", text)
        self.assertFalse(target.exists())


class C04Sessions(_Cli):
    def _goal(self, session, objective, age_days=0.0):
        folder = self.pkg.litgoal_store.state_dir(self.ws, session)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "goals.json"
        path.write_text(json.dumps({"version": 1, "active_goal_id": "G1",
                                    "goals": [{"id": "G1", "objective": objective, "status": "active"}]}),
                        encoding="utf-8")
        if age_days:
            stamp = path.stat().st_mtime - age_days * 86400
            os.utime(path, (stamp, stamp))
            os.utime(folder, (stamp, stamp))

    def test_three_sessions_newest_first_and_nothing_written(self):
        self._goal("s-old", "old goal", 2)
        self._goal("s-mid", "mid goal", 1)
        self._goal("s-new", "new goal")
        self._start(session="s-mid")
        before = _hashes(self.ws, self.hermes)
        code, text = self.run_cli("sessions")
        self.assertEqual(code, 0, text)
        rows = [line for line in text.splitlines() if line.startswith("s-")]
        self.assertEqual([row.split()[0] for row in rows], ["s-mid", "s-new", "s-old"])
        mid = next(row for row in rows if row.startswith("s-mid"))
        self.assertIn("run", mid)
        self.assertIn("new goal", next(row for row in rows if row.startswith("s-new")))
        self.assertEqual(_hashes(self.ws, self.hermes), before)

    def test_a_session_unseen_for_more_than_7_days_is_left_out(self):
        self._goal("s-stale", "stale", 8)
        self._goal("s-live", "live")
        text = self.run_cli("sessions")[1]
        self.assertIn("s-live", text)
        self.assertNotIn("s-stale", text)


class Y02StartWorkNext(_Cli):
    def test_prints_the_continuation_line_for_the_newest_open_plan(self):
        (self.ws / "plans" / "ship-it.md").write_text("# Ship\n\n## Todos\n- [x] 1. first\n- [ ] 2. second\n",
                                                     encoding="utf-8")
        code, text = self.run_cli("start-work-next")
        self.assertEqual(code, 0, text)
        self.assertEqual(text.strip(), "/start-work ship-it")

    def test_no_open_plan_says_so(self):
        for path in (self.ws / "plans").glob("*.md"):
            path.unlink()
        code, text = self.run_cli("start-work-next")
        self.assertEqual(code, 0)
        self.assertIn("no open plan", text)


class C11PublicRead(_Cli):
    def _fake(self, status, body, ctype="text/html", url="https://example.org/a"):
        def opener(request_url):
            return {"status": status, "url": url, "headers": {"content-type": ctype}, "body": body.encode("utf-8")}
        return opener

    def read(self, target, opener, *extra):
        with mock.patch.object(self.pkg.public_read, "_OPENER", opener):
            return self.run_cli("public-read", target, *extra)

    def test_a_public_page_passes_with_title_and_text(self):
        code, text = self.read("https://example.org/a", self._fake(200, "<html><title>Hi</title><p>Body text here.</p></html>"))
        self.assertEqual(code, 0, text)
        self.assertTrue(text.startswith("PUBLIC_READ_PASS: https://example.org/a"))
        self.assertIn("# Hi", text)
        self.assertIn("Body text here.", text)

    def test_a_login_wall_stops_without_page_text(self):
        code, text = self.read("https://example.org/a", self._fake(401, "<p>secret body</p>"))
        self.assertEqual(code, 2)
        self.assertIn("PUBLIC_READ_STOP: auth-required", text)
        self.assertNotIn("secret body", text)
        code, text = self.read("https://example.org/a", self._fake(200, '<form><input type="password" name="pw"></form><p>Sign in</p>'))
        self.assertIn("PUBLIC_READ_STOP: auth-required", text)

    def test_not_found_and_challenge(self):
        self.assertIn("PUBLIC_READ_STOP: not-found", self.read("https://example.org/a", self._fake(404, "x"))[1])
        text = self.read("https://example.org/a", self._fake(403, "<title>Just a moment...</title> cf-chl"))[1]
        self.assertIn("PUBLIC_READ_STOP: blocked challenge-detected", text)
        self.assertIn("PUBLIC_READ_STOP: rate-limited", self.read("https://example.org/a", self._fake(429, "x"))[1])

    def test_empty_input_exits_64(self):
        code, text = self.run_cli("public-read", "")
        self.assertEqual(code, 64)
        self.assertIn("requires a URL", text)

    def test_private_hosts_and_other_schemes_stop(self):
        for target in ("http://127.0.0.1/", "http://localhost:8080/x", "file:///etc/hosts", "http://10.0.0.2/"):
            with self.subTest(target=target):
                code, text = self.run_cli("public-read", target)
                self.assertEqual(code, 2)
                self.assertIn("PUBLIC_READ_STOP:", text)

    def test_json_carries_the_verdict(self):
        code, text = self.read("https://example.org/a", self._fake(404, "x"), "--json")
        data = json.loads(text)
        self.assertEqual((data["verdict"], data["status"]), ("stop", "not-found"))

    def test_the_request_carries_no_cookie_or_credential(self):
        headers = self.pkg.public_read.request_headers()
        self.assertFalse({"cookie", "authorization"} & {key.lower() for key in headers})

    def test_the_model_tool_is_registered(self):
        self.assertIn("lithermes_public_read", [call["name"] for call in self.ctx.tools])


class C12Workflow(_Cli):
    def test_check_reports_each_gate_and_writes_nothing(self):
        gates = {"goal": (True, "/goal"), "delegation": (False, "delegate_task missing"), "pre_verify": (True, "")}
        before = _hashes(self.ws, self.hermes)
        with mock.patch.object(self.pkg.workflow_cmds, "probe_gates", lambda: gates):
            code, text = self.run_cli("workflow-check")
        self.assertEqual(code, 1)
        self.assertTrue(text.startswith("WORKFLOW_CHECK_FAIL"))
        self.assertIn("goal=pass", text)
        self.assertIn("delegation=fail", text)
        self.assertIn("missing=delegation", text)
        self.assertEqual(_hashes(self.ws, self.hermes), before)
        with mock.patch.object(self.pkg.workflow_cmds, "probe_gates", lambda: {"goal": (True, "")}):
            code, text = self.run_cli("workflow-check", "--json")
        self.assertEqual((code, json.loads(text)["pass"]), (0, True))

    def test_stage_moves_the_map_for_this_session(self):
        code, text = self.run_cli("workflow-stage", "loop", "work", "--n", "2", "--total", "5", "--session", "s-stage")
        self.assertEqual(code, 0, text)
        stages = self.pkg.workflow_map.workflow_stages(self.ws, "s-stage")
        self.assertTrue(any("WORK" in stage and "2/5" in stage for stage in stages), stages)
        self.assertTrue(any("plan ✓" in stage for stage in stages), stages)

    def test_an_unknown_stage_lists_the_valid_ones(self):
        code, text = self.run_cli("workflow-stage", "loop", "NOPE", "--session", "s-stage")
        self.assertNotEqual(code, 0)
        self.assertIn("plan, work, review, done", text)

    def test_the_stage_record_holds_no_path_or_prompt(self):
        self.run_cli("workflow-stage", "loop", "review", "--session", "s-stage", "--verdict", "tests=pass")
        records = list((self.ws / ".hermes" / "lithermes" / "workflow-stage").glob("*.json"))
        self.assertEqual(len(records), 1)
        data = json.loads(records[0].read_text(encoding="utf-8"))
        self.assertEqual(set(data), {"family", "stage", "n", "total", "unit", "verdicts", "at"})
        self.assertNotIn(str(self.ws), records[0].read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
