"""The skill plan of a `lit <prompt>` turn.

The routing cascade in core_routing still picks ONE route. When that route is a content route
(a deck, a report, a figure, a diagram, an interface) or plain litwork, the plan's base is
litwork and every content skill the prompt asks for joins it, in the cascade's order, without
duplicates; workflow routes (lit-plan, review-work, start-work and the like) keep their own lead.
lit-crucible joins first when the ask is a large or risky design, and lit-schematic wins over
lit-diagram-drawer. Only a plan of more than 8 companions or a block over 3000 bytes is cut, and
each cut is named with its reason. The model loads each planned skill with skill_view when its
part starts, or writes `SKIP <skill>: <reason>`. `lit +viz +ui <task>` names the plan outright
and nothing is added or dropped.

A moved extension skill (MOVED_SKILL_FAMILIES) is offered only when the Hermes profile holds it
under skills/<id>/SKILL.md; otherwise the plan names it once with its install command. Read-only
primaries (lit-adhd, review-work, litresearch, the brainstorms) never gain a companion that can
write. Pure apart from `installed_extensions`, which looks at the profile's skills folder, and the
in-memory turn-end check at the bottom (`remember`, `note_load`, `hold`, `turn_end`, `write_reminder`).
A plan whose companions ship a core (SKILL_CORES) inlines it and asks for one `Skills: <id> use` line.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

try:
    from .core_contract import MOVED_SKILL_FAMILIES, extension_command_line
except (ImportError, ModuleNotFoundError):
    from core_contract import MOVED_SKILL_FAMILIES, extension_command_line

MAX_COMPANIONS = 8
PLAN_BLOCK_BYTES = 3000

# `lit +<alias>`: short words a user can type without looking anything up.
SKILL_ALIASES = {
    "viz": "lit-scientific-visualization",
    "plot": "lit-scientific-visualization",
    "ui": "frontend-ui-ux",
    "design": "frontend-ui-ux",
    "qa": "visual-qa",
    "crucible": "lit-crucible",
    "plan": "lit-plan",
    "research": "litresearch",
    "review": "review-work",
    "debug": "debugging",
    "deck": "lit-pptx",
    "slides": "lit-pptx",
    "pptx": "lit-pptx",
    "doc": "lit-docx",
    "docx": "lit-docx",
    "xlsx": "lit-xlsx",
    "excel": "lit-xlsx",
    "diagram": "lit-diagram-drawer",
    "schematic": "lit-schematic",
    "motion": "lit-typographic-motion",
    "video": "lit-typographic-motion",
    "readme": "readme-studio",
    "ast": "structural-search",
    "refactor": "refactor",
    "brainstorm": "lit-brainstorm",
    "ultra": "ultra-brainstorm",
    "humanize": "lit-humanizer",
    "commit": "lit-commit",
    "browser": "browser-drive",
}

# One short "use when" phrase per skill the catalog may offer; a moved skill appears only when installed.
CATALOG = {
    "lit-plan": "plan before code",
    "lit-crucible": "attack a risky design",
    "lit-brainstorm": "scored options",
    "ultra-brainstorm": "hundreds of idea children, judged",
    "litresearch": "sourced research",
    "review-work": "review a diff",
    "debugging": "fix a failure",
    "refactor": "restructure safely",
    "structural-search": "AST search or codemod",
    "lit-humanizer": "de-template prose",
    "lit-commit": "git history",
    "browser-drive": "drive a browser",
    "lit-pptx": ".pptx deck",
    "lit-docx": ".docx document",
    "lit-xlsx": ".xlsx workbook",
    "lit-diagram-drawer": "concept diagram",
    "lit-schematic": "P&ID or apparatus drawing",
    "lit-scientific-visualization": "data figure",
    "frontend-ui-ux": "build an interface",
    "visual-qa": "check a built interface",
    "lit-typographic-motion": "kinetic-type film",
    "readme-studio": "README with cover",
}

# Skills that only read. A plan led by one of these keeps only companions from this set.
READ_ONLY_SKILLS = frozenset({"lit-adhd", "review-work", "litresearch", "lit-brainstorm", "ultra-brainstorm", "lit-crucible"})
_READ_ONLY_PRIMARIES = frozenset({"lit-adhd", "review-work", "litresearch", "lit-brainstorm", "ultra-brainstorm"})

# Route modes whose skill id differs from the mode name.
_MODE_SKILL = {"korean-prose-cleanup": "lit-humanizer", "kanban-team": "lit-team", "durable-workflow": "litwork"}

_HATCH = re.compile(r"(?:^|\s)lit(?:work)?((?:\s+\+[a-z][a-z-]{0,30})+)(?=\s|$)", re.IGNORECASE)
_HATCH_STRIP = re.compile(r"((?:^|\s)lit(?:work)?)(?:\s+\+[A-Za-z][A-Za-z-]{0,30})+(?=\s|$)", re.IGNORECASE)

_RISKY_DESIGN = re.compile(
    r"\b(?:redesign(?:ing)?|re-?architect(?:ure|ing)?|architecture(?!\s+diagram)|migrat(?:e|ion|ing)|overhaul(?:ing)?)\b"
    r"|설계|아키텍처|마이그레이션|전면\s?개편",
    re.IGNORECASE,
)
_EXPLAIN = re.compile(r"\b(?:explain|describe|summari[sz]e|what\s+is)\b|설명|요약", re.IGNORECASE)
# Drawing a design is not changing one: an architecture diagram asks for no crucible.
_DRAWING = re.compile(r"\b(?:diagram|flowchart|schematic|chart|figure)s?\b|다이어그램|도식|흐름도|그림", re.IGNORECASE)
_DELIVERABLES = frozenset({
    "lit-pptx", "lit-docx", "lit-xlsx", "frontend-ui-ux", "lit-scientific-visualization", "lit-diagram-drawer",
    "lit-schematic", "lit-typographic-motion", "readme-studio",
})


# The working core of each skill a `lit` plan can name as a companion: the few steps that decide the
# outcome, inlined into the plan block so the model has them without a skill_view step (a skill that is
# only named is easily skipped). The full skill stays the source for
# depth. Factual wording on purpose: out-of-band text that shouts reads like prompt injection.
CORE_MAX_BYTES = 900
CORES_MAX_BYTES = 2400

SKILL_CORES = {
    "debugging": "\n".join((
        "1. Reproduce the failure with the smallest terminal command that shows it, and keep that command.",
        "2. List at least three causes that would explain it, each with the observation that tells them apart.",
        "3. Observe runtime values (print, debugger, test output) rather than reasoning from the code alone.",
        "4. A cause is confirmed when changing it turns the failure on and off.",
        "5. A test that fails before the fix, then the smallest fix; rerun the reproduction and nearby tests.",
        "6. Prints and temporary files added while debugging come out before the end.",
    )),
    "refactor": "\n".join((
        "1. Run the tests that cover the code before moving it; add a characterization test when output is not pinned.",
        "2. Public names, signatures and outputs stay the same; callers outside the change do not notice it.",
        "3. Small steps (extract, rename, inline), the same tests after each one.",
        "4. Done when the tests that passed before still pass and the diff changes structure only.",
    )),
    "review-work": "\n".join((
        "1. Read the whole diff and the code around it before judging.",
        "2. Five lanes: scope, tests and evidence, packaging, security, whether the real surface works.",
        "3. Findings first, most severe first, each with file:line, what goes wrong and when.",
        "4. A finding is real only when the failing input or state can be named; otherwise it is a question.",
        "5. Fixes come after the findings and only when asked.",
    )),
    "litresearch": "\n".join((
        "1. Split the question into sub-questions and note which source answers each (code, docs, papers, web).",
        "2. Primary sources first: official docs, source at a pinned version, the paper itself.",
        "3. Follow each strong lead one step to its origin; a claim seen only in a summary stays unverified.",
        "4. Claims the sources disagree on are checked before use.",
        "5. The answer leads with the recommendation, then the evidence, a link or file:line per material claim.",
    )),
    "structural-search": "\n".join((
        "1. Search by syntax (ast-grep patterns, language-server references) when text search would hit comments, strings or look-alikes.",
        "2. One exact pattern first, a few hits checked by hand, then widen.",
        "3. A rewrite is previewed before it is applied, then the tests run.",
    )),
    "lit-humanizer": "\n".join((
        "1. The writer's meaning, facts, numbers, names and stated uncertainty stay exactly as they are.",
        "2. Template scaffolding goes: status labels, stacked disclaimers, chatbot closers, filler transitions.",
        "3. What something is comes before its caveat, and each caveat appears once.",
        "4. The writer's register and language stay; the result is read for rhythm.",
    )),
    "lit-crucible": "\n".join((
        "1. Before planning, restate the goal, scope, non-goals and the evidence that would prove it done.",
        "2. Look for the risks a first plan misses: data loss, hidden coupling, compatibility, rollback, security.",
        "3. Name, for each risk, the check that would catch it (a test, a dry run, a backup).",
        "4. Keep only constraints backed by a file, a command or the user's words, and carry them into the plan.",
    )),
}

# review-work is a step at the end, not a way of working: its core rides along, but it is not asked for
# in the decision line nor held at the first file change.
_NOT_DECIDED_UP_FRONT = frozenset({"review-work"})


def cores_for(ids) -> list[str]:
    """The inlined cores for these skills, in order, within CORES_MAX_BYTES in all."""
    out: list[str] = []
    used = 0
    for skill in ids:
        core = SKILL_CORES.get(skill)
        if not core:
            continue
        block = f"Core of {skill}:\n{core}"
        size = len(block.encode("utf-8")) + (1 if out else 0)
        if used + size > CORES_MAX_BYTES:
            break
        out.append(block)
        used += size
    return out


@dataclass(frozen=True)
class SkillHatch:
    skills: tuple[str, ...]
    unknown: tuple[str, ...]
    rest: str


@dataclass(frozen=True)
class PlanEntry:
    id: str
    installed: bool = True

    @property
    def moved(self) -> bool:
        return self.id in MOVED_SKILL_FAMILIES


@dataclass(frozen=True)
class SkillPlan:
    entries: tuple[PlanEntry, ...]
    dropped: tuple[tuple[str, str], ...] = ()
    forced: bool = False
    unknown: tuple[str, ...] = ()
    read_only: bool = False
    installed: frozenset[str] = field(default_factory=frozenset)


def skill_for_mode(mode: str) -> str:
    return _MODE_SKILL.get(mode, mode)


def parse_skill_hatch(visible: str, message: str | None = None) -> SkillHatch | None:
    """`lit +viz +ui <task>`: the forced skills in the user's order, unknown names, and the prompt without them.

    ``visible`` is the prompt with code spans and fences blanked (so a hatch inside code is inert);
    ``message`` is the original text the stripped prompt is cut from, offsets unchanged.
    """
    match = _HATCH.search(visible or "")
    if match is None:
        return None
    skills: list[str] = []
    unknown: list[str] = []
    for token in match.group(1).split():
        name = token[1:].lower()
        skill = SKILL_ALIASES.get(name) or (name if name in CATALOG else None)
        if skill is None:
            unknown.append(name)
        elif skill not in skills:
            skills.append(skill)
    source = message if message is not None else visible
    rest = source[: match.start(1)] + source[match.end(1):]
    return SkillHatch(tuple(skills), tuple(unknown), rest)


def wants_crucible(text: str, ids: list[str]) -> bool:
    if _EXPLAIN.search(text or "") or _DRAWING.search(text or ""):
        return False
    return bool(_RISKY_DESIGN.search(text or "")) or sum(1 for skill in ids if skill in _DELIVERABLES) >= 3


def hermes_home(env: dict[str, str] | None = None) -> Path:
    env = os.environ if env is None else env
    return Path(env.get("HERMES_HOME") or Path(env.get("HOME") or Path.home()) / ".hermes")


def installed_extensions(home: Path | None = None) -> frozenset[str]:
    """The moved skills this Hermes profile holds (skills/<id>/SKILL.md). An unreadable folder reads as none."""
    root = (home or hermes_home()) / "skills"
    found = set()
    for skill in MOVED_SKILL_FAMILIES:
        try:
            if (root / skill / "SKILL.md").is_file():
                found.add(skill)
        except OSError:
            continue
    return frozenset(found)


def build_skill_plan(
    primary_mode: str,
    companions: list[str] | tuple[str, ...] = (),
    *,
    text: str = "",
    forced: SkillHatch | None = None,
    installed: frozenset[str] = frozenset(),
) -> SkillPlan | None:
    """The ordered plan, or None when it is the primary alone (an ordinary prompt's context stays as it was)."""
    primary = skill_for_mode(primary_mode or "")
    if not primary:
        return None
    read_only = primary in _READ_ONLY_PRIMARIES
    dropped: list[tuple[str, str]] = []
    if forced is not None:
        picked = [skill for skill in forced.skills if skill != primary]
    else:
        if primary in _DELIVERABLES or primary == "litwork":
            # A content route joins litwork instead of replacing it.
            picked = [skill_for_mode(mode) for mode in (primary, *companions)]
            primary = "litwork"
        else:
            picked = [skill_for_mode(mode) for mode in companions]
        picked = [skill for skill in dict.fromkeys(picked) if skill != primary]
        if "lit-schematic" in picked and "lit-diagram-drawer" in picked:
            picked.remove("lit-diagram-drawer")
            dropped.append(("lit-diagram-drawer", "lit-schematic covers it"))
        if (
            not read_only
            and primary != "lit-crucible"
            and "lit-crucible" not in picked
            and wants_crucible(text, [primary, *picked])
        ):
            picked.insert(0, "lit-crucible")
    kept: list[str] = []
    for skill in dict.fromkeys(picked):
        if read_only and skill not in READ_ONLY_SKILLS:
            dropped.append((skill, f"{primary} is read-only"))
        else:
            kept.append(skill)
    dropped.extend((skill, f"more than {MAX_COMPANIONS} companions") for skill in kept[MAX_COMPANIONS:])
    kept = kept[:MAX_COMPANIONS]
    if not kept and forced is None:
        return None
    entries = tuple(
        PlanEntry(skill, installed=(skill not in MOVED_SKILL_FAMILIES or skill in installed))
        for skill in (primary, *kept)
    )
    return SkillPlan(
        entries=entries,
        dropped=tuple(dropped),
        forced=forced is not None,
        unknown=forced.unknown if forced is not None else (),
        read_only=read_only,
        installed=installed,
    )


def plan_line(plan: SkillPlan, *, marks: bool = True) -> str:
    """`Skill plan: 1 litwork (primary) → 2 lit-pptx (not installed)`; ``marks=False`` drops the install marks."""
    labels = []
    for index, entry in enumerate(plan.entries):
        label = f"{index + 1} {entry.id}{' (primary)' if index == 0 else ''}"
        if marks and entry.moved and not entry.installed:
            label += " (not installed)"
        labels.append(label)
    return "Skill plan: " + " → ".join(labels)


def install_line(plan: SkillPlan, *, short: bool = False) -> str:
    """One line naming every missing extension once, and the one y/N question that installs them."""
    missing = [entry.id for entry in plan.entries if entry.moved and not entry.installed]
    if not missing:
        return ""
    if short:
        return f"Not installed: {', '.join(missing)}. Ask one y/N (default No); on yes run `extensions install <id> --yes`."
    command = extension_command_line(missing[0]).replace(missing[0], "<id>")
    return (
        f"Not installed on this profile: {', '.join(missing)}. Ask one y/N for all (default No); on an explicit yes run `{command}`, then read "
        "its skills/<id>/SKILL.md; on no, ask no more this session."
    )


def plan_ids(plan: SkillPlan | None) -> list[str]:
    return [entry.id for entry in plan.entries] if plan else []


def _catalog(plan: SkillPlan) -> list[str]:
    in_plan = {entry.id for entry in plan.entries}
    lines = []
    for skill, use in CATALOG.items():
        if skill in in_plan or (plan.read_only and skill not in READ_ONLY_SKILLS):
            continue
        if skill in MOVED_SKILL_FAMILIES and skill not in plan.installed:
            continue
        lines.append(f"{skill} ({use})")
    return lines


def skill_plan_context(plan: SkillPlan, *, compact: int = 0) -> str:
    """The model-facing block: fixed text around the plan; nothing from the prompt is echoed.

    ``compact`` (0-5) sheds parts, least important first, for a turn whose route already fills
    most of the host's context budget: 1 drops the catalog, 2 the confirm and load guidance,
    3 shortens the install and `lit +…` lines, 4 drops the left-out notes, 5 keeps the plan alone.
    A block over PLAN_BLOCK_BYTES loses skills from the end of the plan, each named as left out.
    """
    return skill_plan_block(plan, compact=compact)[0]


def skill_plan_block(plan: SkillPlan, *, compact: int = 0) -> tuple[str, SkillPlan]:
    """The block of ``skill_plan_context`` and the plan it shows, after any cut; remember that plan."""
    block = _render(plan, compact)
    while compact < 5 and len(block.encode("utf-8")) > PLAN_BLOCK_BYTES and len(plan.entries) > 1:
        last = plan.entries[-1].id
        plan = replace(
            plan, entries=plan.entries[:-1], dropped=(*plan.dropped, (last, f"plan block over {PLAN_BLOCK_BYTES} bytes"))
        )
        block = _render(plan, compact)
    return block, plan


def _cored(plan: SkillPlan) -> list[str]:
    """Companions of a litwork plan that ship a core here, in plan order."""
    if not plan.entries or plan.entries[0].id != "litwork":
        return []
    return [entry.id for entry in plan.entries[1:] if not entry.moved and entry.id in SKILL_CORES]


def _decision_text(ids: list[str]) -> str:
    uses = " | ".join(f"{skill} use" for skill in ids)
    return (
        f"Before the first file change, write one line `Skills: {uses}` (or `<id> skip: <reason>` for one that "
        "does not fit). `use` means following its core below. Reading and checks may come first. "
        "Repeat the line in the final reply: LitHermes reads only that reply."
    )


def _render(plan: SkillPlan, compact: int) -> str:
    if compact >= 5:
        return "<lithermes-skill-plan>\n" + plan_line(plan, marks=False) + "\n</lithermes-skill-plan>"
    short = compact >= 3
    lines = [plan_line(plan, marks=not short)]
    if plan.forced:
        lines.append(
            "Named with `lit +…`: keep it exactly."
            if short
            else "The user named this plan with `lit +…`: keep it exactly, add nothing and drop nothing."
        )
        if plan.unknown:
            lines.append("Ignored unknown plan names: " + " ".join(f"+{name}" for name in plan.unknown) + ".")
    elif compact < 2:
        lines.append(
            "Load each planned skill without a core below when its part starts, or write `SKIP <skill>: <reason>` for one "
            "that does not fit; add at most one skill from the catalog below when the work clearly needs it."
        )
    elif compact < 5:
        lines.append("Load each planned skill without a core below when its part starts, or write `SKIP <skill>: <reason>`.")
    # The cores stay through every compact level but the last: they are the part of the plan the work uses.
    cored = _cored(plan)
    decided = [skill for skill in cored if skill not in _NOT_DECIDED_UP_FRONT]
    if decided:
        lines.append(_decision_text(decided))
    lines.extend(cores_for(cored))
    if compact < 4:
        lines.extend(f"Left out: {skill} ({why})." for skill, why in plan.dropped)
    if compact < 2:
        lines.append(
            "Say the final plan right after the probe line in the same `Skill plan:` form. Never load all up front: "
            'skill_view("lithermes:<id>"), or skill_view("<id>") for an extension. '
            "A skill not installed is not loaded unless the user says yes to the install question below."
        )
    missing = install_line(plan, short=short)
    if missing:
        lines.append(missing)
    catalog = [] if plan.forced or compact >= 1 else _catalog(plan)
    if catalog:
        lines.append("Catalog: " + "; ".join(catalog) + ".")
    return "<lithermes-skill-plan>\n" + "\n".join(lines) + "\n</lithermes-skill-plan>"


# --- The turn-end check: each planned skill is loaded or skipped with a reason. ---------------
#
# The plan a turn really received is kept per session, with the skill_view names this session
# loaded since. The primary is not owed (its route block is already in the turn), and neither is
# a moved skill this profile does not hold (it gets the install line instead). A moved skill counts
# only through skill_view("<id>"), the extension; skill_view("lithermes:<id>") is its pointer stub.
# A reply that ends on a question keeps the plan for the answer; any other end checks it once.

_SKIP_LINE = re.compile(
    r"(?m)^[ \t]*(?:[-*+][ \t]+|\d+[.)][ \t]+)?`?SKIP[ \t]+`?(?:lithermes:)?([a-z][a-z0-9-]*)`?[ \t]*:[ \t]*[^\s`]"
)


# The decision line: `Skills: debugging use | refactor skip: <reason>`, one entry per planned companion.
_DECISION_LINE = re.compile(r"(?m)^[ \t]*[`*_]{0,3}Skills:[`*_]{0,3}[ \t]*([^\n]+)")
_DECISION_ENTRY = re.compile(r"^[`*_]{0,3}(?:lithermes:)?([a-z][a-z0-9-]{0,63})[`*_]{0,3}[ \t]+(use|skip)\b")


def _decided(text: str, cored: frozenset[str]) -> set[str]:
    """Ids the decision line settles: any `skip`, but a `use` only for a skill whose core the plan block carried."""
    found = set()
    for line in _DECISION_LINE.findall(text):
        for entry in line.split("|"):
            match = _DECISION_ENTRY.match(entry.strip())
            if match and (match.group(2) == "skip" or match.group(1) in cored):
                found.add(match.group(1))
    return found


@dataclass
class _Watch:
    required: tuple[str, ...]
    moved: frozenset[str]
    # The companions `Skills: <id> use` can settle: cored, shipped here, and decided up front (not review-work).
    cored: frozenset[str] = frozenset()
    loaded: set[str] = field(default_factory=set)
    write_reminded: bool = False


_WATCH: dict[str, _Watch] = {}
_NOTICE: dict[str, str] = {}


def remember(session_id: object, plan: SkillPlan | None) -> None:
    """Keep the plan this session's turn received; a new plan replaces the old one."""
    sid = str(session_id or "")
    if not sid or plan is None:
        return
    required = tuple(entry.id for entry in plan.entries[1:] if entry.installed)
    if not required:
        _WATCH.pop(sid, None)
        return
    _WATCH[sid] = _Watch(
        required,
        frozenset(entry.id for entry in plan.entries if entry.moved),
        frozenset(_cored(plan)) - _NOT_DECIDED_UP_FRONT,
    )


def forget(session_id: object) -> None:
    _WATCH.pop(str(session_id or ""), None)


def note_load(session_id: object, tool_name: object, args: object) -> None:
    watch = _WATCH.get(str(session_id or ""))
    if watch is None or tool_name != "skill_view" or not isinstance(args, dict):
        return
    name = str(args.get("name") or "").strip()
    if name:
        watch.loaded.add(name)


def _loaded(watch: _Watch, skill: str) -> bool:
    if skill in watch.moved:
        return skill in watch.loaded
    return skill in watch.loaded or f"lithermes:{skill}" in watch.loaded


def missing(session_id: object, reply: object) -> list[str] | None:
    """The planned skills neither loaded nor skipped; None when the reply asks a question (the plan waits)."""
    sid = str(session_id or "")
    watch = _WATCH.get(sid)
    if watch is None:
        return []
    text = str(reply or "").rstrip()
    if text.rstrip("*_ \t\r\n").endswith(("?", "？")):
        return None
    del _WATCH[sid]
    settled = set(_SKIP_LINE.findall(text)) | _decided(text, watch.cored)
    if watch.write_reminded:
        # The plan block carried these cores and the first-write reminder named them: loading the whole skill after
        # the work is done only costs a turn.
        settled |= watch.cored
    return [skill for skill in watch.required if not _loaded(watch, skill) and skill not in settled]


# The first-write reminder. The turn-end check above fires only after the work is done, so a skill it names
# arrives too late to shape the work. Hermes' pre_tool_call can only allow or block, and a block read as a
# stall to the user, so the first file-changing call of a planned turn runs and its result (through
# transform_tool_result) carries one reminder naming the companions not yet loaded. Hooks see no assistant
# text mid-turn, so a `Skills:` line written before that call cannot be seen; the reminder comes once.
_WRITE_TOOLS = frozenset({"write_file", "patch"})
_EDITING_SHELL = re.compile(
    r"(?:^|[\s;&|])(?:sed\s+-i|perl\s+-[a-z]*i|tee\b|mv\b|cp\b|rm\b|patch\b|git\s+(?:apply|checkout\s+--|restore)\b)"
    r"|>{1,2}\s*[^\s&>]"
)
_DISCARDED_OUTPUT = re.compile(r"[12]?>\s*/dev/null|2>&1")
# Quoted text is data: `grep "=>"` or `--format="%h -> %s"` writes nothing.
_QUOTED = re.compile(r"""'[^']*'|"(?:\\.|[^"\\])*\"""")


def changes_files(tool_name: object, args: object) -> bool:
    name = str(tool_name or "")
    if name in _WRITE_TOOLS:
        return True
    command = args.get("command") if isinstance(args, dict) else None
    if name != "terminal" or not isinstance(command, str):
        return False
    return bool(_EDITING_SHELL.search(_DISCARDED_OUTPUT.sub("", _QUOTED.sub("''", command))))


def write_reminder(session_id: object, tool_name: object, args: object) -> str:
    """The one-time reminder for this turn's first file change, or ""; the call itself always runs."""
    watch = _WATCH.get(str(session_id or ""))
    if watch is None or watch.write_reminded or not changes_files(tool_name, args):
        return ""
    # Only a cored skill can be settled by the one line the reminder asks for.
    open_ids = [skill for skill in watch.required if skill in watch.cored and not _loaded(watch, skill)]
    if not open_ids:
        return ""
    watch.write_reminded = True
    uses = " | ".join(f"{skill} use" for skill in open_ids)
    verb = "is" if len(open_ids) == 1 else "are"
    return (
        f"LitHermes skill plan: this first file change went through, but {', '.join(open_ids)} {verb} not decided "
        f"yet. Before the next change, write one line `Skills: {uses}` (or `<id> skip: <reason>`) and follow the "
        "core in the plan block; load the full skill with skill_view when its part needs more. If the line is "
        "already written, carry on."
    )


def _owed_line(names: list[str]) -> str:
    calls = ", ".join(
        f'skill_view("{name}")' if name in MOVED_SKILL_FAMILIES else f'skill_view("lithermes:{name}")' for name in names
    )
    verb = "was" if len(names) == 1 else "were"
    return (
        f"LitHermes skill plan: {', '.join(names)} {verb} planned for this request but neither loaded nor skipped. "
        f"Load with {calls} and finish its part, or write one line `SKIP <skill>: <reason>` for a skill that does "
        "not fit. This reminder comes once."
    )


def hold(session_id: object, reply: object) -> dict[str, str] | None:
    """The pre_verify answer for a code-editing turn: keep it going once, naming what is owed."""
    names = missing(session_id, reply)
    return {"action": "continue", "message": _owed_line(names)} if names else None


def turn_end(session_id: object, reply: object) -> None:
    """Any other turn: the next prompt carries one line naming what is owed."""
    names = missing(session_id, reply)
    if names:
        _NOTICE[str(session_id or "")] = _owed_line(names)


def take_notice(session_id: object) -> str:
    return _NOTICE.pop(str(session_id or ""), "")
