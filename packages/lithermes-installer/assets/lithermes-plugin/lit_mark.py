"""Canonical LIT rows, terminal policy, and native Hermes ignition surfaces."""
from __future__ import annotations

import colorsys
import json
import os
import re
import sys
from pathlib import Path

_ROWS = json.loads(Path(__file__).with_name("lit_mark_rows.json").read_text(encoding="utf-8"))
standard = [row["text"] for row in _ROWS["standard"]]
banner = [row["text"] for row in _ROWS["banner"]]
micro = [row["text"] for row in _ROWS["micro"]]
_GLYPHS = frozenset("█▓▀▄▌▐▖▗▘▝▙▛▜▟▚▞")
_INDEXED = {"#FF6337": 203, "#D7F75B": 191, "#F2EFDF": 230}
_ACTIVATION_STOPS = ((255, 99, 55), (255, 45, 149), (0, 229, 255))
_XTERM_LEVELS = (0, 95, 135, 175, 215, 255)
_XTERM_256 = (
    [(16 + 36 * r + 6 * g + b, (red, green, blue))
     for r, red in enumerate(_XTERM_LEVELS)
     for g, green in enumerate(_XTERM_LEVELS)
     for b, blue in enumerate(_XTERM_LEVELS)]
    + [(232 + i, (value, value, value)) for i, value in enumerate(range(8, 239, 10))]
)


def lockup(productName: str, rows=None) -> list[str]:
    if not isinstance(productName, str) or not re.fullmatch(r"[a-zA-Z0-9 .·_-]+", productName):
        raise ValueError("product name must be a plain single line")
    rows = standard if rows is None else rows
    column = max(map(len, rows)) + 8
    return [row.ljust(column) + productName if i == len(rows) // 2 else row for i, row in enumerate(rows)]


def _cells_for(rows):
    return next((cells for cells in _ROWS.values() if len(cells) == len(rows)
                 and all(row.startswith(cell["text"]) for row, cell in zip(rows, cells))), None)


def colorize(rows, options=None, *, mode=None, shadow=None) -> list[str]:
    options = options or {}
    mode = mode or options.get("mode", "none")
    if mode not in {"none", "256", "truecolor"}:
        raise ValueError("invalid color mode")
    if mode == "none":
        return list(rows)
    # Keep the old shadow keyword callable; the flat approved mark has no shadow.
    cells = _cells_for(rows)
    output = []
    for i, row in enumerate(rows):
        painted = []
        for column, ch in enumerate(row):
            hex_color = (cells[i]["colors"][column] if column < len(cells[i]["colors"]) else None) if cells else "#F2EFDF"
            if ch not in _GLYPHS or not hex_color:
                painted.append(ch)
                continue
            ink = f"38;5;{_INDEXED[hex_color]}" if mode == "256" else "38;2;" + ";".join(
                str(int(hex_color[offset:offset + 2], 16)) for offset in (1, 3, 5))
            painted.append(f"\x1b[{ink}m{ch}\x1b[0m")
        output.append("".join(painted))
    return output


def utf8_terminal(env=None) -> bool:
    env = os.environ if env is None else env
    locale = env.get("LC_ALL") or env.get("LC_CTYPE") or env.get("LANG", "")
    return env.get("TERM") != "dumb" and (not locale or bool(re.search(r"utf-?8", locale, re.I)))


def color_mode(*, stream=None, env=None, json=False) -> str:
    env = os.environ if env is None else env
    stream = sys.stdout if stream is None else stream
    if json or "NO_COLOR" in env or "CI" in env or not stream.isatty() or not utf8_terminal(env):
        return "none"
    return "truecolor" if re.search(r"truecolor|24bit", env.get("COLORTERM", ""), re.I) or "direct" in env.get("TERM", "").lower() else "256"


_COLOURED_SURFACES = frozenset({"cli", "tui", "local"})


def surface_color_mode(surface: str, env=None) -> str:
    """Colour for the client a slash command came from (``ctx.session_surface()``), not for a tty.

    The classic CLI and the Ink TUI draw ANSI in slash output; Desktop strips it and a
    messaging platform shows it as text, so those get none. Hermes 0.23 runs plugin slash
    commands in the gateway and names every local app session ``local`` there (classic
    CLI, TUI and Desktop alike), so ``local`` is painted too: the terminals draw it and
    Desktop strips it. NO_COLOR always wins.
    """
    env = os.environ if env is None else env
    if surface not in _COLOURED_SURFACES or "NO_COLOR" in env or not utf8_terminal(env):
        return "none"
    return "truecolor" if re.search(r"truecolor|24bit", env.get("COLORTERM", ""), re.I) or "direct" in env.get("TERM", "").lower() else "256"


def render(rows, *, env=None, stream=None, json=False, mode=None) -> list[str]:
    if not utf8_terminal(env):
        return ["LIT"]
    detected = color_mode(env=env, stream=stream, json=json)
    return colorize(rows, mode="none" if detected == "none" else mode or detected)


def discipline(route: str) -> str:
    canonical = {"lit": "litwork", "litwork-loop": "lit-loop", "litwork-plan": "lit-plan",
                 "durable-workflow": "lit-loop", "kanban-team": "lit-team",
                 "korean-prose-cleanup": "lit-humanizer"}.get(route, route)
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", canonical):
        raise ValueError("invalid route discipline")
    return canonical


def probe_line(route: str) -> str:
    return f"🔥 **LIT IGNITED · {discipline(route)}** 🔥"


# Skill looks for the Hermes text surface (BRIEF-mod-looks). A skill or state maps
# to a look = corner label + marker style, mirroring LitClaude lib/mod/motion.mjs
# lookOf keyed on discipline. Hermes shows no colour or animation, so every look
# is label/marker text only; NO_COLOR and reduced motion hold by construction.
# Blocks are plain text with inline-code markers, so the natural router (which
# only matches whole words at message start, outside code spans) stays inert.
_LOOK_DISCIPLINES = {"lit-adhd": "rewind", "lit-rewind": "rewind", "review-work": "lanes"}

_LOOK_BLOCKS = {
    "rewind": (
        "Look: REWIND <<. The board opens with `REWIND <<` on its own line "
        "(the collector draws its icons and bars). A wait opens with `YOUR TURN` "
        "(plain text); done closes once with `✦ done`."
    ),
    "lanes": (
        "Look: review-work lanes. One strip: `[lane[goal] ✓]` `✓` only for a lane whose report is PASS, "
        "`[lane[goal] ·]` for a lane whose report is FAIL, BLOCKED, dead or unreported; "
        "keys goal, qa, code-quality, security, context. "
        "Never fill a lane without its report. A wait opens with `YOUR TURN`; "
        "done closes once with `✦ done`."
    ),
    "waiting": (
        "Look: YOUR TURN. While the session waits on the user — a question, an approval, "
        "a typed start-work boundary, a BLOCKED report — open the reply with the label "
        "`YOUR TURN` on its own line. Plain text on this host: no amber, no breathing, "
        "no flashing. Emit only while the wait holds; the user's next message ends it."
    ),
    "done": (
        "Look: done burst. When a plan or goal reaches done, or a release is published, "
        "close with one `✦ done` line, once. Never on routine turns, never repeated, "
        "never looped."
    ),
}

_WORK_LANE_KEYS = ("goal", "qa", "code-quality", "security", "context")


def lookOf(discipline: str) -> str | None:
    """Return the look name for a skill discipline, or None when it keeps no look."""
    return _LOOK_DISCIPLINES.get(discipline)


def look_block(name: str) -> str:
    """Return the text-only look block for a look or state name, or '' when unknown."""
    body = _LOOK_BLOCKS.get(name)
    if not body:
        return ""
    return f'<lithermes-look name="{name}">\n{body}\n</lithermes-look>'


def route_look_block(route: str) -> str:
    """Return the discipline look block for a route, or '' when it keeps no look.

    Never raises: an unparsable route simply selects no look.
    """
    try:
        name = lookOf(discipline(route))
    except ValueError:
        return ""
    return look_block(name) if name else ""


def lanes_strip(reported: dict) -> str:
    """Format the five review-work lanes from real report flags.

    reported maps lane key -> True when that lane reported its verdict. Lanes
    without a report render dim (`·`); a lane is never filled without its report.
    Unknown keys are ignored so a caller typo cannot invent a lane.
    """
    parts = []
    for key in _WORK_LANE_KEYS:
        mark = "✓" if reported.get(key) is True else "·"
        parts.append(f"[lane[{key}] {mark}]")
    return " ".join(parts)


def harness_banner(route: str) -> str:
    return f"🔥 LIT IGNITED · {discipline(route)} 🔥"


def _gradient_color(progress: float) -> tuple[int, int, int]:
    segment = min(len(_ACTIVATION_STOPS) - 2, int(progress * (len(_ACTIVATION_STOPS) - 1)))
    fraction = progress * (len(_ACTIVATION_STOPS) - 1) - segment
    start, end = _ACTIVATION_STOPS[segment:segment + 2]
    return tuple(int(a + (b - a) * fraction + 0.5) for a, b in zip(start, end))


def _nearest_256(rgb: tuple[int, int, int]) -> int:
    return min(_XTERM_256, key=lambda item: sum((a - b) ** 2 for a, b in zip(rgb, item[1])))[0]


def _paint_activation(text: str, mode: str) -> str:
    if mode == "none":
        return text
    chars = list(text)
    last = len(chars) - 1
    painted = []
    for index, char in enumerate(chars):
        if char == " ":
            painted.append(char)
            continue
        rgb = _gradient_color(index / last if last else 0)
        color = ("38;2;" + ";".join(map(str, rgb)) if mode == "truecolor"
                 else f"38;5;{_nearest_256(rgb)}")
        painted.append(f"\x1b[1m\x1b[{color}m{char}\x1b[0m")
    return "".join(painted)


# The LIT brand pill: Tokyo Night stops from cyan through blue and magenta to red, each letter
# tone-on-tone (its cell's own hue, deep enough to read at 4.5:1 or better). Truecolor only;
# every other depth keeps its old text.
PILL_STOPS = ((0x7D, 0xCF, 0xFF), (0x7A, 0xA2, 0xF7), (0xBB, 0x9A, 0xF7), (0xF7, 0x76, 0x8E))
PILL_LABEL = " 🔥 LIT "


_VERSION_NUMBER = re.compile(r"\d+(?:\.\d+)+(?:[-+][0-9A-Za-z.-]+)?")


def clean_version(version) -> str:
    """The version as a plugin manifest spells it, or "" for anything else (``unknown``, ``0``, a stray word)."""
    text = version.strip() if isinstance(version, str) else ""
    return text if len(text) <= 40 and _VERSION_NUMBER.fullmatch(text) else ""


def pill_label(version=None) -> str:
    """The pill's text: `` 🔥 LIT v<version> `` when the version reads as one, else the bare `` 🔥 LIT ``."""
    clean = clean_version(version)
    return f" 🔥 LIT v{clean} " if clean else PILL_LABEL


def pill_stop(t: float) -> tuple[int, int, int]:
    """The pill's colour at ``t`` (0..1) along ``PILL_STOPS``."""
    at = max(0.0, min(1.0, t)) * (len(PILL_STOPS) - 1)
    i = min(len(PILL_STOPS) - 2, int(at))
    return tuple(round(a + (b - a) * (at - i)) for a, b in zip(PILL_STOPS[i], PILL_STOPS[i + 1]))


def _luminance(rgb) -> float:
    def channel(value: int) -> float:
        c = value / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b) -> float:
    """WCAG 2 contrast ratio between two RGB colours."""
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def tone_ink(bg, char: str = "") -> tuple[int, int, int]:
    """A letter's ink on ``bg``: the same hue at saturation 0.95, its lightness stepped down from 0.40
    (0.48 for a dot) until it reads at 4.5:1 or better; black when no lightness does."""
    hue = colorsys.rgb_to_hls(*(v / 255 for v in bg))[0]
    start = 0.48 if char == "." else 0.40
    for step in range(41):
        ink = tuple(round(v * 255) for v in colorsys.hls_to_rgb(hue, max(0.0, start - step * 0.01), 0.95))
        if contrast(ink, bg) >= 4.5:
            return ink
    return (0, 0, 0)


def lit_pill(mode: str, label: str = PILL_LABEL) -> str | None:
    """The badge as ANSI for a truecolor client, or None for any other colour mode."""
    if mode != "truecolor":
        return None
    chars = list(label)
    last = len(chars) - 1
    out = ["\x1b[0m\x1b[1m"]
    for index, char in enumerate(chars):
        bg = pill_stop(index / last if last else 0)
        out.append("\x1b[38;2;" + ";".join(map(str, tone_ink(bg, char))) + "m\x1b[48;2;" + ";".join(map(str, bg)) + "m" + char)
    return "".join(out) + "\x1b[0m"


def probe_contract(route: str) -> str:
    return (f"Begin your reply with exactly this one model-emitted line: `{probe_line(route)}`\n"
            "Emit it once, exactly as shown, on its own first line. This route's discipline overrides any generic skill probe. "
            "The harness renders the mark separately; do not draw or repeat it.")


def acknowledgement(route: str, *, color=False, mode=None, surface=None, **options) -> str:
    # Slash display accepts ANSI; natural reply transforms enter Markdown and
    # transcripts, where the mark remains plain. Never color the model probe.
    # A known client surface decides colour; without one (older hosts) a tty does.
    label = f"LIT IGNITED · {discipline(route)}"
    if not utf8_terminal(options.get("env")):
        return f"LIT\n🔥 {label} 🔥"
    detected = surface_color_mode(surface, options.get("env")) if surface else color_mode(**options)
    paint_mode = "none" if not color or detected == "none" else mode or detected
    if paint_mode not in {"none", "256", "truecolor"}:
        raise ValueError("invalid color mode")
    rows = [row.rstrip() for row in micro]
    width = max(map(len, rows))
    rows = [row.ljust(width) for row in rows]
    middle = len(rows) // 2
    rows = [_paint_activation(row, paint_mode) for row in rows]
    rows[middle] += "  🔥 " + _paint_activation(label, paint_mode) + " 🔥"
    return "\n".join(rows)


def acknowledge_reply(route: str, response: str, *, workflow: str | None = None) -> str:
    # The host keeps only the suffix when a transformed response starts with
    # the streamed body. Indented plain lines preserve MICRO rows in Markdown
    # without replaying the model response or adding a fence. The optional
    # workflow map row joins the same block; it is emoji, so a terminal that
    # cannot draw the mark does not get it either.
    rows = acknowledgement(route).splitlines()
    if workflow and utf8_terminal():
        rows.append(workflow)
    suffix = "\n".join(f"    {row}" for row in rows)
    return f"{response}\n\n{suffix}" if response else suffix


def clean_title(title: str) -> str:
    """A goal title reduced to one short plain line, so stored text cannot shape a mark or a tag."""
    plain = re.sub(r"[^\w .,:;!?()/'+&-]", " ", str(title), flags=re.UNICODE)
    return " ".join(plain.split())[:80]


def goal_resume_row(title: str, open_count: int, *, resumed: bool = False) -> str:
    """The one visible line for a cross-session goal: an offer, or the resumed notice."""
    clean = clean_title(title)
    prefix = "↻ " if utf8_terminal() else ""
    counted = f"({open_count} criteria open)"
    if resumed:
        return f'{prefix}LIT: resumed goal "{clean}" {counted}'
    return f'{prefix}LIT: unfinished goal "{clean}" {counted} — type lit to resume'


def append_row(response: str, row: str) -> str:
    """Add a mark row after the reply, never rewriting the reply text."""
    return f"{response}\n\n{row}" if response else row


def skin_logo(*, env=None, stream=None, json=False) -> str:
    if not utf8_terminal(env):
        return "LIT"
    mode = color_mode(env=env, stream=stream, json=json)
    if mode == "none":
        return "\n".join(standard)
    output = []
    for row in _ROWS["standard"]:
        painted = []
        for ch, hex_color in zip(row["text"], row["colors"]):
            if hex_color:
                ink = hex_color if mode == "truecolor" else f"color({_INDEXED[hex_color]})"
                painted.append(f"[{ink}]{ch}[/]")
            else:
                painted.append(ch)
        output.append("".join(painted))
    return "\n".join(output)


def configure_welcome_skin() -> None:
    """Leave the active skin as the host loaded it. The managed skin file carries its own logo."""
    return None
