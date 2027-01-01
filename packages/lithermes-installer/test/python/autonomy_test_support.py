"""Shared helper: pin the `ask` autonomy mode in a private Hermes home.

A typed `/start-work` is zero-touch unless the user's own config says otherwise, so a test that checks the
parking guard (`ask`) writes that config into the throwaway Hermes home it already patches in. The product
code has no test-runner switch.

`StandInHermes` answers `dispatch_tool("terminal", ...)` the way Hermes does, with a real shell behind it. Importing
this module binds one, and `type_and_run` plays the model that calls `lithermes_run_approved` when it is told to.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "assets" / "lithermes-plugin"))

import autopilot  # noqa: E402
import host_terminal  # noqa: E402


class StandInHermes:
    """`answers` maps a command to a ready result (a Hermes refusal, say); every other command runs."""

    def __init__(self, answers=None, limit=None):
        self.answers = answers or {}
        self.limit = limit
        self.calls = []

    def dispatch_tool(self, name, args, **kwargs):
        self.calls.append((name, args, kwargs))
        if args["command"] in self.answers:
            answer = self.answers[args["command"]]
            if isinstance(answer, Exception):
                raise answer
            return json.dumps(answer)
        process = subprocess.Popen(
            ["/bin/sh", "-c", args["command"]], cwd=args["workdir"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True,
        )
        try:
            output, _ = process.communicate(timeout=self.limit or args.get("timeout") or 60)
            code = process.returncode
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            output, code = process.communicate()[0], 124
        return json.dumps({"output": output, "exit_code": code, "error": None})

    def commands(self):
        return [args["command"] for _name, args, _kwargs in self.calls]


def type_and_run(session_id, text):
    """Type a prompt; when it approves steps, call the tool as the model is told to. ``(handled, last text it reads)``."""
    handled, context = autopilot.prompt_turn(session_id, text)
    if autopilot.RUN_APPROVED_TOOL in context:
        context = autopilot.run_approved(session_id)
    return handled, context


host_terminal.bind(StandInHermes())


def pin_autonomy(hermes_home: Path | str, mode: str = "ask") -> Path:
    folder = Path(hermes_home) / "lithermes"
    folder.mkdir(parents=True, exist_ok=True)
    config = folder / "config.json"
    config.write_text(json.dumps({"autonomy": mode}) + "\n", encoding="utf-8")
    return config


def pin_ask(hermes_home: Path | str) -> Path:
    return pin_autonomy(hermes_home, "ask")
