"""`lit now` and every other status word: where things stand and what the user has to do.

`lit adhd`, `lit rewind`, `lit 어디까지` and the rest are the same thing under another name. Every phrase runs through
the registered pre_llm_call hook, because the text the model receives is what counts. A session with work answers
about itself; a fresh one shows the card of recent sessions.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

try:
    from .plugin_register_test_support import _FakeCtx
    from .test_answer_words import HookCase
    from .test_loop_goal import _project
    from .test_plan_fill_guard import FILLED
except ImportError:
    from plugin_register_test_support import _FakeCtx
    from test_answer_words import HookCase
    from test_loop_goal import _project
    from test_plan_fill_guard import FILLED

_HERE = Path(__file__).resolve().parent
PHRASES = json.loads((_HERE / "now-phrases.json").read_text(encoding="utf-8"))
WORK = [{"role": "user", "content": "fix the login test"}, {"role": "assistant", "content": "Fixed."}]
SESSION_NOTE = "asks where this session stands"
CARD_NOTE = "this session has done nothing yet"
BOARD_NOTE = "asks for the full board"
CHOICE = "<ko if you answer this user in Korean, else en>"
PROBE = "LIT IGNITED · lit-now"


class LitNow(HookCase):
    def setUp(self):
        super().setUp()
        self.now = self.core._now_view
        (self.ws / "plans" / "p.md").unlink()

    def ask_now(self, message, history=WORK, session="s1", **extra):
        """One prompt as Hermes sends it: the history already ends with the prompt itself."""
        sent = [*history, {"role": "user", "content": message}]
        return self.hook(message, session, conversation_history=sent, **extra).get("context", "")

    def files(self):
        """The project and the Hermes home, without the event log and the terminal card every prompt refreshes."""
        found = {}
        for root in (self.ws, Path(os.environ["HERMES_HOME"])):
            for path in sorted(root.rglob("*")):
                if path.is_file() and path.suffix != ".jsonl" and "tui" not in path.parts:
                    found[str(path)] = path.read_bytes()
        return found

    # --- what fires ---

    def test_every_plain_question_gets_the_note_without_a_banner(self):
        for index, phrase in enumerate(PHRASES["plain_fires"]):
            with self.subTest(phrase=phrase):
                context = self.ask_now(phrase, session=f"p{index}")
                self.assertIn(SESSION_NOTE, context)
                self.assertNotIn("LIT IGNITED", context)
                self.assertNotIn("<lithermes-skill-suggestion", context)
                self.assertIsNone(self.core.transform_llm_output(session_id=f"p{index}", response_text="ok"))

    def test_other_prompts_stay_as_they_were(self):
        for index, phrase in enumerate(PHRASES["plain_stays_silent"]):
            with self.subTest(phrase=phrase):
                context = self.ask_now(phrase, session=f"q{index}")
                self.assertNotIn(SESSION_NOTE, context)
                self.assertNotIn(CARD_NOTE, context)
                self.assertNotIn(PROBE, context)

    def test_a_status_word_shows_one_banner_and_starts_nothing(self):
        for index, phrase in enumerate(PHRASES["route_fires"]):
            with self.subTest(phrase=phrase):
                before = self.files()
                context = self.ask_now(phrase, session=f"r{index}")
                self.assertEqual(context, self.ask_now("lit now", session=f"r{index}"), "one word, one answer")
                self.assertIn(SESSION_NOTE, context)
                self.assertEqual(context.count(PROBE), 1)
                self.assertNotIn("<lithermes-litwork>", context)
                self.assertNotIn("skill_view", context)
                self.assertNotIn("<lithermes-skill-plan>", context)
                reply = self.core.transform_llm_output(session_id=f"r{index}", response_text="ok")
                self.assertEqual(reply.count(PROBE), 1)
                self.assertEqual(self.files(), before)

    def test_every_status_word_gives_a_fresh_session_the_same_card(self):
        for phrase in PHRASES["route_fires"]:
            with self.subTest(phrase=phrase):
                context = self.ask_now(phrase, [])
                self.assertIn(CARD_NOTE, context)
                self.assertEqual(
                    re.sub(r"--lang (?:ko|en|<[^>]+>)", "", context), self.ask_now("lit now", []).replace(f"--lang {CHOICE}", "")
                )

    def test_a_detail_word_opens_the_board_from_any_session(self):
        for phrase in PHRASES["board_fires"]:
            for history in (WORK, []):
                with self.subTest(phrase=phrase, work=bool(history)):
                    context = self.ask_now(phrase, history)
                    self.assertIn(BOARD_NOTE, context)
                    self.assertIn("--json --detail --session s1", context)
                    self.assertIn("`board.text`, then `board.detailText`", context)
                    self.assertNotIn("--verdict", context)
                    self.assertNotIn(SESSION_NOTE, context)
                    self.assertEqual(context.count(PROBE), 1)
        # Without a status word the detail word is only about how long the answer is.
        self.assertIn(SESSION_NOTE, self.ask_now("현재 상황 자세히 알려줘"))
        self.assertIn(CARD_NOTE, self.ask_now("현재 상황 자세히 알려줘", []))

    def test_card_options_open_the_card_from_any_session(self):
        for phrase in PHRASES["card_fires"]:
            for history in (WORK, []):
                with self.subTest(phrase=phrase, work=bool(history)):
                    context = self.ask_now(phrase, history)
                    self.assertIn("--verdict", context)
                    self.assertNotIn(SESSION_NOTE, context)
        self.assertIn("--max 5 --here", self.ask_now("lit rewind --max 5 --here"))
        self.assertIn("--since 7d", self.ask_now("lit 어디까지 --since 7d"))
        self.assertIn("--json --detail --session s1 --here", self.ask_now("lit adhd 자세히 --here"))

    def test_a_status_word_with_a_task_is_an_ordinary_task(self):
        for index, phrase in enumerate(PHRASES["route_does_not_fire"]):
            with self.subTest(phrase=phrase):
                context = self.ask_now(phrase, session=f"n{index}")
                for note in (SESSION_NOTE, CARD_NOTE, BOARD_NOTE, "adhd.mjs", "lit-adhd recap"):
                    self.assertNotIn(note, context)
        for phrase in (
            "lit now fix the login bug", "lit adhd fix the login bug", "lit 어디까지 구현할지 정해줘",
            "lit recap", "lit adhd recap", "lit now recap", "lit 리캡",
        ):
            with self.subTest(task=phrase):
                self.assertIn("<lithermes-litwork>", self.ask_now(phrase, session=f"task{phrase}"))

    def test_text_that_is_not_the_users_own_prompt_stays_silent(self):
        for index, (message, extra) in enumerate((
            ("```\n현재 상황은?\n```", {}),
            ('"현재 상황은?"', {}),
            ("<task-notification>done</task-notification> 현재 상황은?", {}),
            ("[System: note] current status?", {}),
            ("현재 상황은?", {"platform": "cron"}),
            ("현재 상황은?", {"platform": "subagent"}),
            ("lit now", {"platform": "subagent"}),
        )):
            with self.subTest(message=message, **extra):
                sent = {"user_message": message, "session_id": f"t{index}", "platform": "cli",
                        "conversation_history": WORK, **extra}
                context = (self.pkg._pre_llm_call(**sent) or {}).get("context", "")
                self.assertNotIn(SESSION_NOTE, context)
        # An attached image makes the prompt a list of parts: that is more than the question.
        parts = [{"type": "text", "text": "현재 상황은?"}, {"type": "image_url", "image_url": {"url": "x"}}]
        self.assertNotIn(SESSION_NOTE, self.ask_now(parts, session="image"))

    # --- the range ---

    def test_a_fresh_session_gets_the_card_and_a_session_with_work_its_own_state(self):
        status = {"role": "assistant", "content": "the card"}
        fresh = (
            [],
            [{"role": "system", "content": "x"}],
            [{"role": "user", "content": "lit now"}, status],
            [{"role": "user", "content": "현재 상황은?"}, status],
            [{"role": "user", "content": "lit adhd"}, status],
            [{"role": "user", "content": "lit adhd 자세히"}, status],
            [{"role": "user", "content": "lit 어디까지 --here"}, status],
            [{"role": "user", "content": self.core.ignite(self.core.command_lit_now("--detail"), "lit-now")["agent_message"]}, status],
            # What /lit-adhd sent before it became the same command; a resumed session may hold it.
            [{"role": "user", "content": '<lithermes-skill-command mode="lit-adhd">\nx'}, status],
        )
        for index, history in enumerate(fresh):
            with self.subTest(fresh=index):
                context = self.ask_now("현재 상황은?", history, session=f"f{index}")
                self.assertIn(CARD_NOTE, context)
                self.assertIn("--verdict", context)
                self.assertIn(f"--session f{index}", context)
        summary = {"role": "user", "content": "summary", "_compressed_summary": True}
        for index, history in enumerate((
            WORK,
            [{"role": "user", "content": "lit now"}, status, *WORK],
            [summary],
            [{"role": "user", "content": [{"type": "text", "text": "look at this"}]}],
            [{"role": "user", "content": "lit adhd fix the login bug"}, status],
            [{"role": "user", "content": "lit recap"}, status],
        )):
            with self.subTest(work=index):
                self.assertIn(SESSION_NOTE, self.ask_now("현재 상황은?", history, session=f"w{index}"))

    def test_a_host_that_sends_no_history_gets_the_session_answer(self):
        self.assertIn(SESSION_NOTE, self.hook("현재 상황은?", "s1")["context"])

    def test_the_card_language(self):
        for index, (message, lang) in enumerate((
            ("lit now", CHOICE), ("lit now?", CHOICE), ("lit adhd", CHOICE), ("lit adhd --here", CHOICE),
            ("lit now detail", CHOICE), ("lit now eli5 please", CHOICE), ("lit adhd 자세히", "ko"), ("lit 어디까지", "ko"),
            ("lit adhd --en", "en"), ("lit adhd in English please", "en"), ("lit adhd 영어로", "en"),
            ("lit adhd 자세히 --en", "en"), ("lit adhd 요약해줘", "ko"), ("lit adhd what should I do next", "en"), ("lit 지금", "ko"), ("lit now in English", "en"),
            ("lit 지금 영어로", "en"), ("lit now ko-KR", "ko"), ("현재 상황은?", "ko"), ("What's next?", "en"),
            ("Current status? inform me ko-KR", "ko"),
        )):
            with self.subTest(message=message):
                self.assertIn(f"--lang {lang}", self.ask_now(message, [], session=f"l{index}"))

    def test_the_injected_text_is_short_and_its_file_exists(self):
        root = str(self.now.SKILL_ROOT)
        for kind, message, history in (
            ("question", "현재 상황은?", WORK), ("question", "현재 상황은?", []), ("question", "lit now 자세히", []),
        ):
            context = self.now.context(kind, message, "20261225_101010_abcdef", history)
            installed = context.replace(root, "/Users/someone/.hermes/plugins/lithermes/skills/lit-adhd")
            self.assertLess(len(installed.encode("utf-8")), 700)
        named = re.search(r"/\S+now\.md", self.now.context("question", "ETA?", "s", WORK)).group(0)
        body = Path(named).read_text(encoding="utf-8")
        self.assertLess(len(body.encode("utf-8")), 5000)
        for part in ("What you do now", "<<<", "지금 할 일", "Read-only"):
            self.assertIn(part, body)

    # --- what waits stays waiting ---

    def test_a_plan_question_stays_open_and_yes_still_starts_it(self):
        from test_answer_words import PLAN
        (self.ws / "plans" / "p.md").write_text(PLAN, encoding="utf-8")
        self.ask("s1")
        before = self.files()
        for message in ("내가 뭐하면 돼?", "lit now", "lit adhd", "lit 어디까지"):
            self.assertIn(SESSION_NOTE, self.ask_now(message))
            self.pkg._post_llm_call(session_id="s1", platform="cli", assistant_response="Answer `yes`.")
        self.assertEqual(self.files(), before)
        self.assertIn("Work started from plans/p.md", self.hook("yes", "s1")["context"])

    def test_a_loop_goal_question_survives_the_question_and_takes_the_yes(self):
        _project(self.ws)
        self.gp.offer_loop(self.ws, "s1", "fix the login redirect")
        self.gp.mark_shown(self.ws, "s1")
        for message in ("현재 상황은?", "lit now", "lit adhd", "lit adhd 자세히"):
            self.ask_now(message)
            self.assertTrue(self.consent_file().is_file(), message)
        self.assertIn("lithermes-goal-status", self.hook("yes", "s1")["context"])
        self.assertTrue((self.gp.goal_dir(self.ws) / "intent.json").is_file())

    def test_a_skill_plan_that_waits_for_an_answer_still_waits(self):
        plan = self.core.skill_plan_for("lit redesign the dashboard layout")
        self.assertIsNotNone(plan)
        self.core._skill_plan.remember("s1", plan)
        watch = self.core._skill_plan._WATCH["s1"]
        self.ask_now("현재 상황은?")
        self.pkg._post_llm_call(session_id="s1", platform="cli", assistant_response="Nothing runs.")
        self.assertIs(self.core._skill_plan._WATCH.get("s1"), watch)
        self.hook("yes, go on with it", "s1")
        self.pkg._post_llm_call(session_id="s1", platform="cli", assistant_response="Done.")
        self.assertNotIn("s1", self.core._skill_plan._WATCH, "the next ordinary turn is checked again")

    def test_an_owed_line_waits_for_the_next_ordinary_prompt(self):
        self.core._skill_plan._NOTICE["s1"] = "OWED"
        self.assertNotIn("OWED", self.ask_now("현재 상황은?"))
        self.assertIn("OWED", self.hook("carry on with the work", "s1")["context"])

    def test_a_lit_plan_interview_is_not_spent_by_the_question(self):
        self.hook("lit plan the release", "s1")
        plan = next((self.ws / "plans").glob("*.md"))
        self.pkg._post_llm_call(session_id="s1", platform="cli", assistant_response="Q1. Which region?")
        self.ask_now("내가 뭐하면 돼?")
        self.assertIsNone(self.pkg._pre_verify(session_id="s1", platform="cli", final_response="Answer Q1."))
        self.pkg._post_llm_call(session_id="s1", platform="cli", assistant_response="Answer Q1.")
        self.assertNotIn("stamped plan template", self.hook("eu-west", "s1").get("context", ""))
        held = self.pkg._pre_verify(session_id="s1", platform="cli", final_response="Proceed?")
        self.assertIn("stamped", held["message"])
        plan.write_text(FILLED, encoding="utf-8")

    def test_an_active_run_goes_on_and_its_words_still_answer(self):
        from test_answer_words import PLAN
        (self.ws / "plans" / "p.md").write_text(PLAN, encoding="utf-8")
        self.ask("s1")
        self.hook("yes", "s1")
        run = self.pilot.run_for_session("s1")
        before = self.pilot.load(run)
        for message in ("현재 상황은?", "기다려?", "lit now", "lit adhd"):
            self.assertIn(SESSION_NOTE, self.ask_now(message))
        after = self.pilot.load(run)
        moved = {"prompt_seq", "last_active", "pending_nudge"}  # every typed prompt moves these
        self.assertEqual({k: v for k, v in before.items() if k not in moved}, {k: v for k, v in after.items() if k not in moved})
        reading = self.pkg._pre_tool_call(tool_name="read_file", args={"path": str(self.now.ANSWER)}, session_id="s1")
        self.assertIsNone(reading, "the run's guard lets the answer file be read")
        self.hook("lit pause", "s1")
        self.assertTrue(self.pilot.load(run).get("paused"))
        self.assertIn(SESSION_NOTE, self.ask_now("lit now"))
        self.assertTrue(self.pilot.load(run).get("paused"), "the question does not resume a paused run")
        self.hook("lit cancel", "s1")
        self.assertIsNone(self.pilot.run_for_session("s1"))

    def test_the_active_route_and_the_lit_rules_are_left_alone(self):
        self.hook("lit fix the login test", "s1")
        active = dict(self.core._lit_reentry._ACTIVE["s1"])
        self.ask_now("lit now")
        self.assertEqual(self.core._lit_reentry._ACTIVE["s1"], active)
        self.ask_now("lit now", [], session="fresh")
        self.assertFalse(self.core._rules.lit_fired("fresh"), "the first real lit prompt still brings its rules")

    # --- neighbours ---

    def test_neighbouring_words_keep_their_routes(self):
        for index, (message, expected) in enumerate((
            ("lit status", "<lithermes-litwork>"), ("go", "LitHermes go:"),
            ("lit plan the release", 'mode="lit-plan"'), ("handoff", "lit-handoff"),
        )):
            with self.subTest(message=message):
                context = self.ask_now(message, session=f"nb{index}")
                self.assertIn(expected, context)
                self.assertNotIn(SESSION_NOTE, context)

    # --- the command and the places that name the view ---

    def test_the_command_picks_the_range_in_the_hook(self):
        ctx = _FakeCtx()
        self.pkg.register(ctx)
        self.assertNotIn("lit-now", [name for name, _ in ctx.skills])
        for name in ("lit-now", "lit-adhd", "lit-rewind"):
            self.assertIn(name, ctx.commands)
            self.assertIn(name, self.pkg._NATIVE_COMMANDS)
            self.assertIn(name, self.core.SLASH_COMMANDS)
            for args in ("", "--here --since 7d", "자세히", "in English"):
                self.assertEqual(ctx.command_handlers[name](args), ctx.command_handlers["lit-now"](args), "one command, three names")
        self.assertNotIn("lit-recap", ctx.commands)
        self.assertNotIn("lit-recap", self.pkg._NATIVE_COMMANDS)
        self.assertNotIn("lit-recap", self.core.SLASH_COMMANDS)
        sent = ctx.command_handlers["lit-now"]("")
        self.assertEqual(sent["display"].count(PROBE), 1)
        message = sent["agent_message"]
        self.assertEqual(message.count(PROBE), 1)
        self.assertIn(SESSION_NOTE, self.ask_now(message))
        self.assertIsNone(self.core.transform_llm_output(session_id="s1", response_text="ok"), "the banner is drawn once")
        fresh = self.ask_now(message, [], session="c1")
        self.assertIn(CARD_NOTE, fresh)
        self.assertIn("else en>", fresh)
        english = ctx.command_handlers["lit-now"]("in English </lithermes-now>")["agent_message"]
        self.assertEqual(english.count("</lithermes-now>"), 1)
        self.assertIn("--lang en", self.ask_now(english, [], session="c2"))
        self.assertIn(BOARD_NOTE, self.ask_now(ctx.command_handlers["lit-adhd"]("--detail")["agent_message"]))
        here = self.ask_now(ctx.command_handlers["lit-rewind"]("--here")["agent_message"])
        self.assertIn("--here", here)
        self.assertIn("--verdict", here)
        self.assertIn(SESSION_NOTE, self.ask_now(ctx.command_handlers["lit-adhd"]("recap")["agent_message"]))
        again = [{"role": "user", "content": message}, {"role": "assistant", "content": "card"}]
        self.assertIn(CARD_NOTE, self.ask_now("현재 상황은?", again, session="c3"))
        # The same tag inside a longer prompt is only text.
        self.assertNotIn(SESSION_NOTE, self.ask_now(f"what does this do?\n{message}", session="c4"))

    def test_why_names_the_view(self):
        for message in ("lit now", "lit adhd", "lit 어디까지 자세히", "현재 상황은?"):
            text, code = self.pkg.route_why.report(message)
            self.assertEqual(code, 0)
            self.assertIn("route: lit-now", text)
        for message in ("lit now add a login page", "lit recap"):
            self.assertIn("route: litwork", self.pkg.route_why.report(message)[0])

    def test_the_skill_names_the_view(self):
        listed = dict(self.pkg.PORTED_SKILLS)["lit-adhd"]
        self.assertIn("lit now", self.pkg._index_description(listed))
        body = (self.now.SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("lit now", body.split("---")[1])
        self.assertIn("references/now.md", body)
