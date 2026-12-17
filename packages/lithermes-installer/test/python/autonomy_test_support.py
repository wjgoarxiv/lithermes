"""Shared helper: pin the `ask` autonomy mode in a private Hermes home.

A typed `/start-work` is zero-touch unless the user's own config says otherwise, so a test that checks the
parking guard (`ask`) writes that config into the throwaway Hermes home it already patches in. The product
code has no test-runner switch.
"""

from __future__ import annotations

import json
from pathlib import Path


def pin_autonomy(hermes_home: Path | str, mode: str = "ask") -> Path:
    folder = Path(hermes_home) / "lithermes"
    folder.mkdir(parents=True, exist_ok=True)
    config = folder / "config.json"
    config.write_text(json.dumps({"autonomy": mode}) + "\n", encoding="utf-8")
    return config


def pin_ask(hermes_home: Path | str) -> Path:
    return pin_autonomy(hermes_home, "ask")
