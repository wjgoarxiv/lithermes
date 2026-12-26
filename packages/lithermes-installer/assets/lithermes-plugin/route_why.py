"""`hermes lithermes why "<prompt>"`: which route a prompt takes and why.

It calls the same routing functions the prompt hook uses (``detect_lit_mode``, ``bare_lit_modes``,
``build_skill_plan`` and the no-`lit` suggestion rules). It makes no model call, writes no state, records
no route, and shows at most 80 characters of the prompt with control characters blanked. The skill plan
is the one a bare `lit` would build before checking what is installed on this profile.
"""

from __future__ import annotations

import re

try:
    from . import skill_plan as _skill_plan
    from . import suggestions
    from .core_contract import MOVED_SKILL_FAMILIES
    from .core_routing import bare_lit_modes, detect_lit_mode
    from .now_view import ask_kind
except (ImportError, ModuleNotFoundError):
    import skill_plan as _skill_plan  # type: ignore
    import suggestions  # type: ignore
    from core_contract import MOVED_SKILL_FAMILIES  # type: ignore
    from core_routing import bare_lit_modes, detect_lit_mode  # type: ignore
    from now_view import ask_kind  # type: ignore

SHOWN = 80
USAGE = 'Usage: hermes lithermes why "<prompt>"'
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def shown_prompt(prompt: str) -> str:
    return " ".join(_CONTROL.sub(" ", str(prompt or "")).split())[:SHOWN]


def report(prompt: str) -> tuple[str, int]:
    """The report text and the exit code (2 for an empty prompt)."""
    if not str(prompt or "").strip():
        return USAGE, 2
    lines = [f"prompt: {shown_prompt(prompt)}"]
    now_ask = ask_kind(prompt)
    if now_ask:
        lines += [
            "route: lit-now (skill lit-adhd, read-only)",
            "rule: " + ("the whole prompt asks where things stand or what to do now" if now_ask == "question"
                        else "a status word (`lit now`, `lit adhd`) with nothing but such a question, a detail word, an option or words about "
                        "language or form after it"),
            "runner-up: none",
            "skill plan: none",
        ]
        return "\n".join(lines), 0
    route = detect_lit_mode(prompt)
    if route is None:
        fired = suggestions.fired(prompt) if suggestions.eligible(prompt) else []
        lines += [
            "route: none (no `lit` activation and no skill name)",
            "rule: " + (f"suggestion rules offer {', '.join(fired)} beside \"none\"; the model decides" if fired
                        else "no suggestion rule fires; the prompt goes to the model as written"),
            f"runner-up: {fired[1] if len(fired) > 1 else 'none'}",
            "skill plan: none",
        ]
        return "\n".join(lines), 0
    if route.blocked:
        rule = "blocked: " + shown_prompt(route.block_message)
    elif route.wording_only:
        rule = "chosen from the prompt's wording (no `lit`, no skill name)"
    else:
        rule = "a standalone `lit` or skill word, then the route cascade's first match"
    candidates = [mode for mode in bare_lit_modes(route.objective) if mode != route.mode]
    plan = None if route.blocked else _skill_plan.build_skill_plan(
        route.mode, bare_lit_modes(route.objective), text=route.objective, installed=frozenset(MOVED_SKILL_FAMILIES)
    )
    lines += [
        f"route: {route.mode}",
        f"rule: {rule}",
        f"runner-up: {candidates[0] if candidates else 'none'}",
        "skill plan: " + (_skill_plan.plan_line(plan, marks=False).removeprefix("Skill plan: ") if plan else f"{route.mode} alone"),
    ]
    return "\n".join(lines), 0
