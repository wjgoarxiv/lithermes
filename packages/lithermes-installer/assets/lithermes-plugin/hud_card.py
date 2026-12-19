"""The LIT HUD card a slash command shows: goal, proof count, signed runs, gate, next step.

``/lit``, ``/lit-loop`` and ``/litgoal`` add it under their acknowledgement. The data is
the Desktop pane's own read-only snapshot (``dashboard/plugin_api.workspace_snapshot``),
so the three surfaces never disagree about the gate.

Colour follows the client the command came from, as ``ctx.session_surface()`` names it,
never ``isatty``: the TUI gateway's stdout is a JSON-RPC pipe, so a tty check would
always print plain there even though Ink draws ANSI system lines.

- ``cli``: ANSI (truecolor when COLORTERM says so, else 256 colours). On a dark truecolor
  terminal of a known width it is one framed card (``hud_frame``); else the bar rows.
- ``tui``: the same, painted per segment rather than per glyph, because Ink folds a
  system line longer than 400 characters (escape bytes included) behind a toggle.
  :func:`fit_tui` keeps the whole slash output under that.
- ``local`` (what Hermes 0.23 reports for a slash command from any local app, because
  the command runs in the gateway): the lean TUI painting, which the classic CLI, the
  TUI's slash pager and Desktop (which strips it) all take.
- ``desktop`` and messaging platforms: plain text (Desktop strips ANSI from slash output).
- ``NO_COLOR``, ``TERM=dumb`` or a non-UTF-8 locale: plain, and ASCII-safe glyphs where needed.

The card goes into slash-command output only. Replies stay plain: ``transform_llm_output``
text is stored in the session database and replayed, so it never carries escapes.
"""

from __future__ import annotations

import importlib.util
import os
import re
import sys
from pathlib import Path
from typing import Any, Mapping

try:
    from . import hud_frame, lit_mark, round_caps, screen_facts, sunset
    from .core_runtime import get_hermes_home
except ImportError:  # standalone import (tests load modules from the payload folder)
    import hud_frame  # type: ignore
    import lit_mark  # type: ignore
    import round_caps  # type: ignore
    import screen_facts  # type: ignore
    from core_runtime import get_hermes_home  # type: ignore
    import sunset  # type: ignore

TUI_LIMIT = 400
_LINE_WIDTH = 58
_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_NAMED_STALE = re.compile(r"\bevidence (\S+) is stale\b")
# LIT inks: orange for work, lime for proof, cream for text; the gate colours are
# the LitHermes skin severity pair (good / critical) and its warn amber.
_INK = {
    "work": (255, 99, 55),
    "proof": (215, 247, 91),
    "text": (242, 239, 223),
    "dim": (150, 150, 140),
    "ok": (95, 211, 141),
    "warn": (255, 194, 75),
    "bad": (255, 40, 90),
}


_DEPTHS = ("plain", "16", "256", "truecolor")


def _forced_depth(env: Mapping[str, str] | None) -> str:
    """The user's own word on the colour depth, or "" when they gave none.

    ``LITHERMES_HUD_COLOR_DEPTH`` wins over the older ``LITHERMES_HUD_COLOR``. Both take
    ``plain``, ``16``, ``256`` or ``truecolor``.
    """
    values = os.environ if env is None else env
    for key in ("LITHERMES_HUD_COLOR_DEPTH", "LITHERMES_HUD_COLOR"):
        if key not in values:
            continue
        word = values.get(key, "").strip().lower()
        if word in _DEPTHS:
            return word
    return ""


def color_mode(surface: str, env: Mapping[str, str] | None = None) -> str:
    """``none`` / ``256`` / ``truecolor`` for the client that will draw the text."""
    base = lit_mark.surface_color_mode(surface, env)
    forced = _forced_depth(env)
    if base == "none" or not forced:
        return base
    return "none" if forced == "plain" else forced


def card_depth(surface: str, env: Mapping[str, str] | None = None) -> tuple[str | None, str]:
    """(depth, why not): the depth the framed card is drawn at, or None with the reason it is not.

    The same rule as the TUI card's ``cardDepth`` in lit-card.mjs, and one test runs both through one table:
    truecolor where the terminal announces it (the released behaviour); 256 colours only where it announces
    256 (``TERM`` names ``256color``) or the user forces a depth with ``LITHERMES_HUD_COLOR``; a terminal that names
    no depth keeps the bar rows. A light background keeps the bar rows; an unknown one is treated as dark. Apple
    Terminal (256-only, a light default profile) keeps the bar rows unless a dark-background hint or the user's
    variable says otherwise.
    """
    values = os.environ if env is None else env
    mode = color_mode(surface, values)
    if mode == "none":
        return None, "no colour for this client, terminal or setting"
    if surface in ("tui", "local"):
        return None, "the lean TUI form keeps the bar rows"
    forced = _forced_depth(values)
    if mode == "256" and not forced and "256color" not in values.get("TERM", "").lower():
        return None, "the terminal names no colour depth"
    shade = sunset.background(values)
    if shade == "light":
        return None, "the background is light"
    if mode == "256" and not forced and values.get("TERM_PROGRAM", "") == "Apple_Terminal" and shade is None:
        return None, "Apple Terminal with no dark-background hint (LITHERMES_HUD_COLOR=256 or a dark COLORFGBG opts in)"
    return mode, ""


class _Painter:
    """SGR spans for one card. ``lean`` (the TUI) skips the dim and text inks, so the
    escape bytes Ink counts toward its 400-character fold go to state, not labels."""

    def __init__(self, mode: str, lean: bool) -> None:
        self.mode, self.lean = mode, lean

    def __call__(self, text: str, ink: str, bold: bool = False) -> str:
        if self.mode == "none" or not text or (self.lean and ink in ("dim", "text")):
            return text
        rgb = _INK[ink]
        if self.mode == "truecolor":
            colour = "38;2;" + ";".join(map(str, rgb))
        elif self.mode == "16":
            colour = f"38;5;{hud_frame._nearest_16(rgb)}"
        else:
            colour = f"38;5;{lit_mark._nearest_256(rgb)}"
        return f"\x1b[{'1;' if bold else ''}{colour}m{text}\x1b[0m"


def _clip(text: Any, width: int) -> str:
    plain = " ".join(str(text or "").split())
    return plain if len(plain) <= width else plain[: max(0, width - 1)] + "…"


def run_marks(receipts: list[dict[str, Any]], reasons: list[str]) -> list[tuple[str, str]]:
    """The last three runs, oldest first, as (text, ink). Only a run the gate names as stale evidence warns; another stale run is superseded."""
    named = {m.group(1) for reason in reasons for m in [_NAMED_STALE.search(str(reason))] if m}
    marks = []
    for run in list(reversed(receipts[:3])):
        run_id = str(run.get("id") or "?")
        if run.get("stale") and run_id in named:
            marks.append((f"{run_id} ⚠ stale", "warn"))
        elif run.get("stale"):
            marks.append((f"{run_id} superseded", "dim"))
        elif run.get("exit") == 0:
            marks.append((f"{run_id} ✓", "ok"))
        elif run.get("exit") is None:
            marks.append((f"{run_id} ?", "dim"))
        else:
            marks.append((f"{run_id} ✗ exit {run.get('exit')}", "bad"))
    return marks


def next_step(snapshot: Mapping[str, Any]) -> str:
    gate = snapshot.get("gate") or {}
    if gate.get("open"):
        return "every criterion has proof; the agent may say done"
    reasons = gate.get("reasons") or []
    if reasons:
        return str(reasons[0])
    return "add red→green and scenario evidence per criterion"


def _clamp(row: str, columns: int) -> str:
    """The row cut to ``columns`` display cells with an ellipsis, escape codes kept whole and closed."""
    if sunset.cells(_ANSI.sub("", row)) <= columns:
        return row
    out, used = [], 0
    for token in re.split(r"(\x1b\[[0-9;]*m)", row):
        if _ANSI.fullmatch(token):
            out.append(token)
            continue
        for ch in token:
            cells = sunset.cells(ch)
            if used + cells > columns - 1:
                return "".join(out) + "…\x1b[0m"
            out.append(ch)
            used += cells
    return "".join(out)


# The version this process loaded, read once at import like ``tui_card._LOADED_VERSION``, so an update that lands
# mid-session never makes the slash card and the widget name different versions.
_LOADED_VERSION = lit_mark.clean_version(
    screen_facts.read_version(Path(__file__).resolve().parent / "plugin.yaml").strip("\"'")
)


def _plugin_version() -> str:
    """The plugin version this process loaded, or "" when ``plugin.yaml`` did not read as one."""
    return _LOADED_VERSION


def render(snapshot: Mapping[str, Any] | None, route: str, surface: str, env: Mapping[str, str] | None = None) -> str:
    """The card as text for ``surface``; a missing or empty snapshot gives the first-run card."""
    mode = color_mode(surface, env)
    lean = surface in ("tui", "local") and mode != "none"
    # 256-colour codes are the shorter spelling of the same inks under the TUI fold.
    paint = _Painter("256" if lean else mode, lean)
    bar = paint("▌", "work")
    label = lit_mark.discipline(route) if re.fullmatch(r"[a-z0-9-]+", str(route or "")) else "lit"
    columns = sunset.columns()
    # Every row stays inside the terminal when its width is known; a gateway reports none and keeps the fixed width.
    line_width = max(24, min(_LINE_WIDTH, columns - 2)) if columns else _LINE_WIDTH
    # The classic CLI draws the framed card on a truecolor or a 256-colour terminal (the same card, the nearest
    # 256-colour inks); lean (TUI) cards keep the bar rows, so their bytes under the Ink fold do not grow.
    version = _plugin_version()
    depth, _ = card_depth(surface, env)
    if depth:
        values = os.environ if env is None else env
        width = hud_frame.width_for(columns)
        if width:
            gate = (snapshot or {}).get("gate") or {}
            return "\n".join(hud_frame.render(
                snapshot, label, width=width, caps=round_caps.round_caps(values, round_caps.saved_choice(get_hermes_home())),
                runs=run_marks((snapshot or {}).get("receipts") or [], gate.get("reasons") or []), next_step=next_step(snapshot or {}),
                depth=depth, version=version,
            ))

    def head_for(shown: str) -> str:
        pill = None if lean else lit_mark.lit_pill(mode, lit_mark.pill_label(shown))
        return f"{pill or bar + paint('LIT', 'proof', bold=True)} {paint('· ' + label, 'text')}"

    def head_over(tail: str) -> str:
        # The version is the first thing to go: when the row would not fit, the badge alone stays.
        head = head_for(version)
        if columns and sunset.cells(_ANSI.sub("", f"{head} {tail}")) > columns:
            return head_for("")
        return head

    goal = (snapshot or {}).get("goal")
    if not goal:
        tail = paint('── no goal yet', 'dim')
        rows = [
            f"{head_over(tail)} {tail}",
            f"{bar} {paint('next', 'dim')}  the agent writes criteria before it works",
            f"{bar} {paint('gate', 'dim')}  \"done\" waits until each criterion has proof",
            f"{bar} {paint('see ', 'dim')}  /litgoal any time · Desktop: lit goal pane",
        ]
        return "\n".join(_clamp(row, columns) if columns else row for row in rows)
    gate = snapshot.get("gate") or {}
    criteria = snapshot.get("criteria") or []
    passed = sum(1 for item in criteria if item.get("status") == "pass")
    state = paint("gate OPEN ✓", "ok", bold=True) if gate.get("open") else paint("gate CLOSED ⛔", "bad", bold=True)
    runs = [paint(*mark) for mark in run_marks(snapshot.get("receipts") or [], gate.get("reasons") or [])]
    proof = paint(f"{passed}/{len(criteria)} criteria", "proof" if criteria and passed == len(criteria) else "text")
    tail = f"{paint('──', 'dim')} {state}"
    rows = [
        f"{head_over(tail)} {tail}",
        f"{bar} {paint('goal', 'dim')}  {_clip(goal.get('title'), line_width - 8)}",
        f"{bar} {paint('proof', 'dim')} {proof}" + (f" · {' '.join(runs)}" if runs else " · no signed runs yet"),
        f"{bar} {paint('next', 'dim')}  {_clip(next_step(snapshot), line_width - 8)}",
    ]
    return "\n".join(_clamp(row, columns) if columns else row for row in rows)


def fit_tui(card: str, display: str) -> str:
    """Card first, then as much of the command's own display as fits under the TUI fold."""
    room = TUI_LIMIT - len(card) - 1
    if room <= 0:
        plain = _ANSI.sub("", card)
        return plain[:TUI_LIMIT]
    rest = _ANSI.sub("", str(display or "")).strip()
    if not rest:
        return card
    first = rest.splitlines()[0]
    return f"{card}\n{_clip(first, room)}" if room > 8 else card


def snapshot_for(workspace: Any, session_id: str | None = None) -> dict[str, Any] | None:
    """The pane's snapshot for ``workspace`` (or for one session's goal in it), or None; never raises into a slash command."""
    if workspace is None:
        return None
    try:
        return _plugin_api().workspace_snapshot(Path(workspace), session_id)
    except Exception:  # noqa: BLE001 - the card is decoration; a broken read shows the first-run card
        return None


_API_MODULE = "_lithermes_hud_plugin_api"


def _plugin_api():
    """The dashboard route module, loaded by path exactly as the gateway mounts it."""
    if _API_MODULE not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            _API_MODULE, Path(__file__).resolve().parent / "dashboard" / "plugin_api.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)  # type: ignore[union-attr]
        sys.modules[_API_MODULE] = module
    return sys.modules[_API_MODULE]
