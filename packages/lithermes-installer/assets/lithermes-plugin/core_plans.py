from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

try:
    from .core_contract import _skill_body_block, contract_route_block
    from .core_runtime import _clamp_task, lithermes_dir, plan_dir, record_event, slugify, utc_now, workspace_from_option
except (ImportError, ModuleNotFoundError):
    from core_contract import _skill_body_block, contract_route_block
    from core_runtime import _clamp_task, lithermes_dir, plan_dir, record_event, slugify, utc_now, workspace_from_option

def build_goal_instruction(
    objective: str,
    *,
    plan: Path | None = None,
    workspace: Path | None = None,
) -> str:
    objective = _clamp_task(objective) or "Complete the requested LitHermes task with evidence."
    plan_line = f"Plan: {plan}" if plan else "Plan: none"
    workspace_line = f"Workspace: {workspace}" if workspace else "Workspace: current"
    return "\n".join(
        [
            "<lithermes-goal-instruction>",
            contract_route_block("goal-instruction", surface="goal-bootstrap"),
            "Hermes goal handoff.",
            workspace_line,
            plan_line,
            "",
            "Native /goal capability:",
            "- Native /goal is user-managed and its state is unobserved by LitHermes.",
            f"- The user may manage it directly if desired: /goal {objective}",
            "- LitHermes performs no automatic native-goal update, clear, or resume.",
            "",
            "Authoritative durable litgoal layer (criteria + evidence + gate) — drive via the lithermes goal tools:",
            "- goal_set to declare the objective and the success criteria that prove it (usually happy/edge/regression);",
            "- goal_add_criterion / goal_evidence(kind=red|green|scenario|cleanup) / goal_criterion_status as you work;",
            "- goal_steer to redirect, goal_checkpoint to snapshot; inspect via `hermes lithermes goal status`;",
            "- goal_complete is REFUSED until every criterion has green + scenario evidence and no blocker is open.",
            "",
            "Isolation: for risky/parallel edits use a git worktree or Hermes-native workspace isolation if available.",
            "",
            "Delegation model (you conduct, workers play):",
            "- Use delegate_task(tasks:[{goal, context}]) to fan out INDEPENDENT work in parallel;",
            "  top-level dispatch returns immediately; per-child re-entry receipts arrive as separate messages.",
            "  The parent tracks and merges them, decides batch completion after every lane is accounted for, and has no combined wait. Serialize only on a NAMED",
            "  dependency (a child consumes another's output or edits the same file).",
            "- Do NOT trust a child's self-report: re-read its diff, re-run its tests, and run LSP",
            "  diagnostics yourself before accepting 'done'. Forward learnings to the next worker.",
            "- Each child message is self-contained: goal + exact files in scope + constraints + the",
            "  verify commands + the ONE manual-QA channel + the exact evidence artifact path.",
            "- Read-only codebase-search child: 'where is X / which files do Y' — fan out parallel",
            "  rg/LSP/AST/glob and return absolute paths plus the answer to the actual need.",
            "- Read-only external-research child: an unfamiliar dependency/API — consult docs/gh/web",
            "  and cite SHA-pinned permalinks to primary sources; never mutate the worktree.",
            "</lithermes-goal-instruction>",
        ]
    )


def create_plan(brief: str, workspace: Path | None = None) -> Path:
    brief = _clamp_task(brief)
    if not brief:
        raise ValueError('usage: /lit-plan "what to build"')

    root = (workspace or workspace_from_option(None)).resolve()
    out_dir = plan_dir(root)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{slugify(brief)}.md"
    if path.exists():
        path = out_dir / f"{slugify(brief)}-{utc_now().strftime('%H%M%S')}.md"

    now = utc_now().isoformat()
    content = "\n".join(
        [
            f"# {brief}",
            "",
            f"Created: {now}",
            "Source: lithermes",
            "",
            "## TL;DR",
            "> Summary:      <1-2 sentences>",
            "> Deliverables: <bullet list>",
            "> Effort:       <Quick | Short | Medium | Large | XL>",
            "> Risk:         <Low | Medium | High> - <one-line driver>",
            "",
            "## Success Criteria",
            "Declare only the falsifiable criteria needed to prove the bounded objective.",
            "Keep the runtime-parsed `C0NN | channel: | test: | scenario:` shape, but do not",
            "invent happy/edge/regression rows merely to reach a fixed count. Use `n/a` only",
            "with a written reason when an automated test or real-surface scenario cannot apply.",
            "",
            "- [ ] C001 | channel: <cli|tmux|http|browser|computer|n/a> | test: <command/assertion|n/a + reason> | scenario: <observable outcome|n/a + reason>",
            "",
            "## Scope",
            "### Must have",
            "- [ ] <deliverable>",
            "### Must NOT have (guardrails / anti-slop)",
            "- [ ] <explicit exclusion>",
            "",
            "## Verification strategy",
            "- Test decision: <TDD | tests-after> + framework",
            "- QA policy: every todo has exact verification; add a channel scenario only for a real user-facing surface or meaningful failure branch",
            "- Evidence: `.hermes/lithermes/runs/<run>/evidence/`",
            "",
            "## Execution strategy",
            "### Parallel execution waves (only when dependencies justify them)",
            "- Wave 1 (no deps): ...",
            "- Wave 2 (after Wave 1): ...",
            "",
            "### Dependency matrix",
            "| Row | Needs first | Same lane as | Runs with | Who must act besides the session |",
            "|-----|-------------|--------------|-----------|----------------------------------|",
            "| 1   | none        | -            | none      | none                             |",
            "",
            "Orchestration: single lane",
            "",
            "## Todos",
            "> Each retained todo carries Action + Output + Verification. Add References, QA, and Commit only when they materially support execution.",
            "",
            "- [ ] 1. <task title>",
            "  - Action: <concrete mutation or decision steps>",
            "  - Output: <exact artifact, state change, or verdict>",
            "  - Must NOT do: <exclusions>",
            "  - References: `<file:line>` - <pattern/contract to follow>",
            "  - Verification: [ ] <exact command or assertion and binary expected result>",
            "  - QA scenario (if applicable): tool=<tmux|curl|...> steps=<...> expected=<binary pass/fail> evidence=<path>",
            "  - Commit (if approved/in scope): `<type>(<scope>): <imperative>`",
            "",
            "## Final verification gates (retain only applicable gates)",
            "- [ ] F1. Objective and scope audit — bounded objective met; non-goals untouched",
            "- [ ] F2. Required automated checks and exact assertions pass",
            "- [ ] F3. Applicable real-surface scenarios pass with evidence and cleanup receipts",
            "- [ ] F4. Package/payload/release checks pass when those surfaces are in scope",
            "",
            "## Commit strategy",
            "- Atomic Conventional Commits; each builds + tests green on its own.",
            f"- Final footer: `Plan: plans/{path.name}`",
            "",
            "## Verification Evidence",
            "- [ ] Record commands, outputs, transcripts, screenshots, and cleanup receipts that justify trust.",
            "",
            "## Final DoneClaim",
            "<One falsifiable sentence naming the objective, required artifacts, commands, verdicts, and cleanup receipts>",
            "",
            "## Done when",
            "- Every row above is ticked.",
            "- check: `<one test command that exits 0 only when the work is done>`",
            "",
        ]
    )
    path.write_text(content, encoding="utf-8")
    record_event("plan_created", workspace=str(root), plan=str(path), brief=brief)
    return path


_CRITERION_PATTERN = re.compile(r"^- \[[ xX]\]\s*(C\d+)\s*\|(.*)$")


def extract_success_criteria(markdown: str) -> list[dict[str, str]]:
    """Parse the plan's Success Criteria block.

    Lines look like:
      - [ ] C001 | channel: tmux | test: path::id | scenario: Happy path — ...
    """
    out: list[dict[str, str]] = []
    for line in markdown.splitlines():
        m = _CRITERION_PATTERN.match(line.strip())
        if not m:
            continue
        crit: dict[str, str] = {"id": m.group(1), "qa_channel": "", "test_ref": "", "scenario": ""}
        for field in m.group(2).split("|"):
            if ":" not in field:
                continue
            key, _, value = field.partition(":")
            key = key.strip().lower()
            value = _clamp_task(value)
            if key == "channel":
                crit["qa_channel"] = value
            elif key == "test":
                crit["test_ref"] = value
            elif key == "scenario":
                crit["scenario"] = value
        out.append(crit)
    return out


# ---------------------------------------------------------------------------
# Three mechanics the pinned source has and the reference implementation dropped.
# Each is a DELIBERATE IMPROVEMENT BEYOND THE REFERENCE, not a copy of it:
#   1. the mandatory draft scaffolder (the pinned source plan skill, "RUN THE SCRIPT")
#   2. the column-zero plan-row grammar + pre-handoff structural self-check
#   3. the high-accuracy review gate, restored from optional back to REQUIRED
# ---------------------------------------------------------------------------

def draft_dir(workspace: Path) -> Path:
    """Drafts live in the product state dir; `plans/` holds the reviewed artifact."""
    return lithermes_dir(workspace) / "drafts"


def draft_path(workspace: Path, slug: str) -> Path:
    return draft_dir(workspace) / "{0}.md".format(slug)


# A review modifier is a GATE TRIGGER, not a style cue. It counts in ANY turn —
# appended to a follow-up question, or arriving after the plan already exists.
_REVIEW_MODIFIERS = (
    re.compile(r"\b(?:ultra[\s-]*)?high[\s-]*accuracy\b", re.IGNORECASE),
    re.compile(r"\bdeep\s+review\b", re.IGNORECASE),
    re.compile(r"\bhigh[\s-]*precision\b", re.IGNORECASE),
    re.compile(r"\brigorous(?:ly)?\s+review\b", re.IGNORECASE),
    re.compile(r"고정밀"),
    re.compile(r"정밀\s*검토"),
    re.compile(r"엄밀\s*검토"),
)


def detect_review_modifier(text: str) -> bool:
    """True when the turn requests high-accuracy review.

    Answering the current question more carefully does NOT satisfy this. It sets
    `review_required: true`, and dual review becomes required before handoff.
    """
    value = str(text or "")
    return any(pattern.search(value) for pattern in _REVIEW_MODIFIERS)


def scaffold_plan(
    slug: str,
    workspace: Path | None = None,
    *,
    intent: str = "unclear",
    review_required: bool = False,
    draft_only: bool = True,
    reset: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    """Create the compaction-safe draft resume point. Resume-safe by construction.

    Mirrors the source contract: run this as soon as slug and intent are known,
    BEFORE recording draft state, and never hand-build the artifact. Re-running is
    a no-op for an artifact that already exists, so a resumed session cannot clobber
    its own draft; `reset=True` is the explicit structural reset.
    """
    # Validate the RAW argument: slugify() substitutes a fallback for empty input,
    # so slugifying first would silently scaffold a draft named "lithermes-plan"
    # for a caller that never supplied a slug.
    if not str(slug or "").strip():
        raise ValueError("scaffold_plan requires a non-empty slug")
    slug = slugify(str(slug))
    if intent not in ("clear", "unclear"):
        raise ValueError("intent must be 'clear' or 'unclear'")

    root = (workspace or workspace_from_option(None)).resolve()
    target = draft_path(root, slug)
    created = False
    if target.exists() and not reset:
        result = {"draft": str(target), "created": False, "slug": slug}
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        lock = target.with_name(target.name + ".lock")
        try:
            os.close(os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
        except FileExistsError:
            raise ValueError(f"{target.name} is busy: another session is writing it; try again once it is done") from None
        try:
            if target.exists() and not force and _hand_edited(target):
                raise ValueError(
                    f"{target.name} was edited by hand after it was generated; `--reset` keeps it. "
                    "Add `--force` to discard those edits."
                )
            content = _draft_template(slug, intent, review_required)
            target.write_text(content, encoding="utf-8")
            target.with_name(target.name + ".sha256").write_text(_sha(content), encoding="utf-8")
        finally:
            lock.unlink(missing_ok=True)
        created = True
        result = {"draft": str(target), "created": True, "slug": slug}
    result["intent"] = intent
    result["review_required"] = bool(review_required)

    if not draft_only:
        plan = create_plan(slug.replace("-", " "), root)
        result["plan"] = str(plan)
    record_event(
        "plan_scaffolded",
        workspace=str(root),
        slug=slug,
        intent=intent,
        review_required=bool(review_required),
        draft_only=bool(draft_only),
        created=created,
    )
    return result


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _hand_edited(target: Path) -> bool:
    """True unless the file still equals what the scaffold last wrote (a draft with no record counts as edited)."""
    try:
        recorded = target.with_name(target.name + ".sha256").read_text(encoding="utf-8").strip()
        return _sha(target.read_text(encoding="utf-8")) != recorded
    except (OSError, UnicodeDecodeError):
        return True


def _draft_template(slug: str, intent: str, review_required: bool) -> str:
    return "\n".join(
        [
            "# Draft: {0}".format(slug),
            "",
            "Created: {0}".format(utc_now().isoformat()),
            "Source: lithermes scaffold_plan",
            "",
            "intent: {0}".format(intent),
            "review_required: {0}".format("true" if review_required else "false"),
            "",
            "> This draft is the resume point. On a later turn READ these fields and",
            "> resume from them instead of re-routing from memory. Do not hand-build",
            "> this file; re-running the scaffolder is a safe no-op.",
            "",
            "## Decisions",
            "- <decision> - <why> - <what it forecloses>",
            "",
            "## Approval gate",
            "- [ ] Plan presented to the user",
            "- [ ] Explicit approval recorded",
            "",
            "## Review ledger",
            (
                "- REQUIRED: dual high-accuracy review before handoff (a review modifier was given)."
                if review_required
                else "- Not required unless a review modifier appears in any later turn."
            ),
            "",
        ]
    ) + "\n"


# Column-zero plan-row grammar. Prose headings, numbered paragraphs, and ordinary
# bullets are NOT task substitutes and must never be counted as tasks.
PLAN_CHECK_HELPER_LINE = (
    "To check a plan's structure yourself, run `hermes lithermes plan check <plan>`: "
    "it only reads and never runs the Done-when command."
)
IMPLEMENTATION_ROW = re.compile(r"^- \[[ xX]\] (\d+)\. (\s*\S.*)$")
FINAL_VERIFIER_ROW = re.compile(r"^- \[[ xX]\] F(\d+)\. (\s*\S.*)$")
_TODOS_HEADING = "## Todos"
_FINAL_HEADING_PREFIX = "## Final verification"
# A row that looks like a task but breaks the grammar — indented, missing the dot,
# missing the title, or a lowercase f prefix.
_NEAR_MISS_ROW = re.compile(r"^\s*[-*]\s*\[[ xX]\]\s*[Ff]?\d")
_FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def _outside_fence_lines(markdown: str):
    fence_char = ""
    fence_length = 0
    for number, raw in enumerate(str(markdown or "").splitlines(), 1):
        if fence_char:
            if re.match(
                r"^ {0,3}" + re.escape(fence_char) + "{" + str(fence_length) + r",}\s*$",
                raw,
            ):
                fence_char = ""
                fence_length = 0
            continue
        opening = _FENCE_OPEN.match(raw)
        if opening:
            marker = opening.group(1)
            fence_char = marker[0]
            fence_length = len(marker)
            continue
        yield number, raw


def unchecked_items(markdown: str) -> list[str]:
    """Return unchecked column-zero implementation rows from the Todos section."""
    items: list[str] = []
    section = ""
    for _, raw in _outside_fence_lines(markdown):
        if raw.startswith("## "):
            section = raw.strip()
            continue
        if section != _TODOS_HEADING or not raw.startswith("- [ ] "):
            continue
        match = IMPLEMENTATION_ROW.match(raw)
        if match:
            items.append(_clamp_task("{0}. {1}".format(match.group(1), match.group(2))))
    return items


_STAMPED_PLACEHOLDERS = ("<task title>", "<deliverable>", "<1-2 sentences>")


def plan_placeholder_issues(markdown: str) -> list[str]:
    """Lines where the /lit-plan stamp is still unfilled, so the plan was never written or approved."""
    return [
        "line {0}: still holds the stamped placeholder {1}".format(number, marker)
        for number, raw in _outside_fence_lines(markdown)
        for marker in _STAMPED_PLACEHOLDERS
        if marker in raw
    ]


def plan_structure_issues(markdown: str) -> list[str]:
    """Pre-handoff structural self-check. Empty list means the plan is well-formed.

    Checks that every implementation and final-verifier row is column-zero, matches
    its required grammar, and sits in its intended section.
    """
    issues: list[str] = []
    section = ""
    seen_impl: list[str] = []
    seen_final: list[str] = []
    for number, raw in _outside_fence_lines(markdown):
        if raw.startswith("## "):
            section = raw.strip()
            continue
        impl = IMPLEMENTATION_ROW.match(raw)
        final = FINAL_VERIFIER_ROW.match(raw)
        if impl:
            seen_impl.append(impl.group(1))
            if section != _TODOS_HEADING:
                issues.append(
                    "line {0}: implementation row is outside the required "
                    "'## Todos' section".format(number)
                )
            continue
        if final:
            seen_final.append(final.group(1))
            if not section.startswith(_FINAL_HEADING_PREFIX):
                issues.append(
                    "line {0}: final-verifier row is outside its required section; expected a "
                    "'## Final verification ...' section".format(number)
                )
            continue
        if _NEAR_MISS_ROW.match(raw) and not _CRITERION_PATTERN.match(raw.strip()):
            issues.append(
                "line {0}: task row is malformed (possible indentation, no dot, lowercase "
                "verifier prefix, or missing title); expected '- [ ] N. <title>' or "
                "'- [ ] F<number>. <title>' at column zero".format(number)
            )
    if not seen_impl:
        issues.append("no implementation rows found (expected '- [ ] N. <title>' under '## Todos')")
    if not seen_final:
        issues.append(
            "no final-verifier rows found (expected '- [ ] F<number>. <title>' under "
            "'## Final verification ...')"
        )
    for label, seen in (("implementation", seen_impl), ("final-verifier", seen_final)):
        duplicates = sorted({value for value in seen if seen.count(value) > 1})
        if duplicates:
            issues.append("duplicate {0} row numbers found".format(label))
    return issues


# `Scope roots: <path> (<actions>)` names a folder outside the project that the work
# reaches. Hermes bounded work grants only inside its worktree, so the line is advisory:
# it tells the reviewer and the user, before execution, what the todos will touch.
SCOPE_ROOT_LINE = re.compile(r"^Scope roots?:[ \t]*(\S+)[ \t]*\(([a-z, -]+)\)[ \t]*$")
_ABSOLUTE_PATH = re.compile(r"(?<![\w.~/-])/[\w.@+%,=~-]+(?:/[\w.@+%,=~-]+)+/?")
_CODE_SPAN = re.compile(r"`([^`]*)`")


def _path_mentions(line: str) -> list[str]:
    # A code span holding whitespace is a quoted command, not a folder; a span that
    # is one bare path still counts.
    def unquote(match: re.Match[str]) -> str:
        span = match.group(1).strip()
        return " " if re.search(r"\s", span) else f" {span} "

    return _ABSOLUTE_PATH.findall(_CODE_SPAN.sub(unquote, line))


def _nearest_directory(path: Path) -> Path:
    for candidate in (path, *path.parents):
        if candidate.is_dir():
            return candidate.resolve()
    return Path(path.anchor or "/")


def _too_broad(directory: Path) -> bool:
    return len(directory.parents) <= 1 or directory == Path.home().resolve()


def _covers(root: Path, path: Path) -> bool:
    return path == root or root in path.parents


def scope_root_issues(markdown: str, workspace: Path | str) -> list[str]:
    """Advisory: absolute paths under '## Todos' outside the project and every Scope roots line.

    Fenced lines, command spans and other sections do not count. A root that is the
    filesystem root, a top-level folder or the bare home folder never covers anything.
    One message per folder, naming the line to add or asking for a narrower folder.
    """
    project = Path(workspace).resolve()
    lines = list(_outside_fence_lines(markdown))
    roots = []
    for _, raw in lines:
        match = SCOPE_ROOT_LINE.match(raw)
        if match:
            root = Path(match.group(1)).expanduser()
            root = (root if root.is_absolute() else project / root).resolve()
            if not _too_broad(root):
                roots.append(root)
    issues: list[str] = []
    seen: set[Path] = set()
    section = ""
    for _, raw in lines:
        if raw.startswith("## "):
            section = raw.strip()
            continue
        if section != _TODOS_HEADING:
            continue
        for mention in _path_mentions(raw):
            path = mention.rstrip(".,:;)")
            directory = _nearest_directory(Path(path))
            resolved = Path(path).resolve()
            if any(_covers(root, candidate) for root in (project, *roots) for candidate in (resolved, directory)):
                continue
            if directory in seen:
                continue
            seen.add(directory)
            if _too_broad(directory):
                issues.append(
                    f"{path} is outside the project; name a narrower existing folder on a Scope roots line"
                )
            else:
                issues.append(
                    f"{path} is outside the project and no Scope roots line covers it; "
                    f"add: Scope roots: {directory} (read)"
                )
    return issues


# Who runs each row. Only a delegate_task child, lit-team and a cron job (report-only follow-ups)
# take a row away from the session; the user or the maintainer answering a row is not delegation.
_DELEGATE_EXECUTOR = re.compile(r"delegate_task|\blit-team\b|\bcron(?:job)?\b", re.IGNORECASE)
_HERMES_EXECUTOR = re.compile(
    r"\bmain session\b|delegate_task|\blit-team\b|\bcron(?:job)?\b|\buser\b|\bmaintainer\b", re.IGNORECASE
)
_EXECUTOR_LINE = re.compile(r"^\s*(?:[-*]\s+)?(?:Parallelization|Executor)\s*:(.*)$", re.IGNORECASE)
_SINGLE_LANE_LINE = re.compile(r"^Orchestration:\s*single lane\.?\s*$", re.IGNORECASE)
_MATRIX_HEADING = re.compile(r"^#{2,4}\s+Dependency matrix\b", re.IGNORECASE)
_ORCHESTRATION_HEADING = re.compile(r"^##\s+Orchestration\s*$", re.IGNORECASE)
ORCHESTRATION_PARTS = ("Executors", "Isolation", "Concurrency", "Hand-back", "Watchdog", "Courier rows", "Guard notes")
_MATRIX_COLUMNS = ("Row", "Needs first", "Same lane as", "Runs with", "Who must act")
_EXECUTOR_COLUMNS = ("Row", "Executor", "Why", "Fallback")
_COURIER_COLUMNS = ("Question", "Answer file", "Fallback")
_EMPTY_CELL = re.compile(r"^(?:|-|n/a|none\b.*)$", re.IGNORECASE)


def _part_key(name: str) -> str:
    return re.sub(r"[\s-]+", "", name).lower()


def _table(lines: list[str]) -> tuple[list[str], list[list[str]]] | None:
    """The first Markdown table in `lines`: (header cells, data rows), or None."""
    block = []
    for raw in lines:
        if raw.lstrip().startswith("|"):
            block.append(raw.strip())
        elif block:
            break
    if len(block) < 2:
        return None
    cells = lambda row: [cell.strip() for cell in row.strip("|").split("|")]  # noqa: E731
    rows = [cells(row) for row in block[1:] if not re.fullmatch(r"\|?[\s:|-]+\|?", row)]
    return cells(block[0]), rows


def _columns(header: list[str], wanted: tuple[str, ...]) -> dict[str, int]:
    found = {}
    for name in wanted:
        for index, cell in enumerate(header):
            if cell.lower().startswith(name.lower()):
                found[name] = index
                break
    return found


def _label(cell: str) -> str:
    return " ".join(cell.split())[:24] or "?"


def _plan_sections(markdown: str) -> dict[str, list[str]]:
    """Lines outside fences, grouped: the Todos rows, the matrix block, the Orchestration section."""
    groups: dict[str, list[str]] = {"todos": [], "matrix": [], "orchestration": [], "single_lane": []}
    section = ""
    in_matrix = False
    for _, raw in _outside_fence_lines(markdown):
        if _SINGLE_LANE_LINE.match(raw):
            groups["single_lane"].append(raw)
        if raw.startswith("#"):
            in_matrix = bool(_MATRIX_HEADING.match(raw))
            if raw.startswith("## "):
                section = "orchestration" if _ORCHESTRATION_HEADING.match(raw) else raw.strip()
                if section == "orchestration":
                    continue
            if in_matrix:
                continue
        if in_matrix:
            groups["matrix"].append(raw)
        if section == _TODOS_HEADING:
            groups["todos"].append(raw)
        elif section == "orchestration":
            groups["orchestration"].append(raw)
    return groups


def _orchestration_parts(lines: list[str]) -> dict[str, list[str]]:
    parts: dict[str, list[str]] = {}
    current = None
    for raw in lines:
        heading = re.match(r"^###\s+(.+?)\s*$", raw)
        if heading:
            current = _part_key(heading.group(1))
            parts.setdefault(current, [])
        elif current is not None:
            parts[current].append(raw)
    return parts


def _matrix_issues(lines: list[str], delegates: bool) -> list[str]:
    table = _table(lines)
    if table is None:
        return ["the plan delegates rows but has no Dependency matrix table"] if delegates else []
    header, rows = table
    columns = _columns(header, _MATRIX_COLUMNS)
    missing = [name for name in _MATRIX_COLUMNS if name not in columns]
    if missing:
        if not delegates:
            return []
        return ["the Dependency matrix table lacks the columns: " + ", ".join(missing)]
    ids = [_label(row[columns["Row"]]) for row in rows if len(row) > columns["Row"]]
    lanes: dict[str, tuple[str, set[str]]] = {}
    runs_with: dict[str, set[str]] = {}
    for row in rows:
        if len(row) <= max(columns.values()):
            continue
        ident = _label(row[columns["Row"]])
        lane_cell = row[columns["Same lane as"]]
        refs = {token for token in re.findall(r"\bF?\d+\b", lane_cell) if token in ids and token != ident}
        key = "" if refs else re.sub(r"\([^)]*\)", "", lane_cell).strip().lower()
        lanes[ident] = ("" if _EMPTY_CELL.match(key) else key, refs)
        runs_with[ident] = {token for token in re.findall(r"\bF?\d+\b", row[columns["Runs with"]]) if token in ids and token != ident}
    issues, seen = [], set()
    for ident, partners in runs_with.items():
        for other in sorted(partners):
            pair = tuple(sorted((ident, other), key=lambda value: (len(value), value)))
            if pair in seen or other not in lanes:
                continue
            (key_a, refs_a), (key_b, refs_b) = lanes[ident], lanes[other]
            if other in refs_a or ident in refs_b or (key_a and key_a == key_b):
                seen.add(pair)
                issues.append(
                    "Dependency matrix: rows {0} and {1} share a lane (one checkout or host) but are marked "
                    "to run together".format(*pair)
                )
    return issues


def _executor_issues(lines: list[str]) -> list[str]:
    table = _table(lines)
    columns = _columns(table[0], _EXECUTOR_COLUMNS) if table else {}
    if len(columns) < len(_EXECUTOR_COLUMNS):
        return ["Orchestration: Executors needs a table with Row, Executor, Why and Fallback columns"]
    issues = []
    for row in table[1]:
        if len(row) <= max(columns.values()):
            continue
        label, executor = _label(row[columns["Row"]]), row[columns["Executor"]]
        if not _HERMES_EXECUTOR.search(executor):
            issues.append(
                f"Orchestration: row {label} names an executor Hermes does not have; use the main session, "
                "a delegate_task child, lit-team, a cron job (report-only follow-ups) or the user"
            )
        elif _DELEGATE_EXECUTOR.search(executor) and _EMPTY_CELL.match(row[columns["Fallback"]].strip()):
            issues.append(f"Orchestration: row {label} is delegated but names no fallback executor")
    return issues


def _courier_issues(lines: list[str]) -> list[str]:
    body = [raw.strip() for raw in lines if raw.strip()]
    if body and re.match(r"^none\b", body[0], re.IGNORECASE):
        return []
    table = _table(lines)
    columns = _columns(table[0], _COURIER_COLUMNS) if table else {}
    if len(columns) < len(_COURIER_COLUMNS):
        return ["Orchestration: Courier rows is `none` or a table with Question, Answer file and Fallback columns"]
    issues = []
    for number, row in enumerate(table[1], 1):
        empty = [name for name, index in columns.items() if index >= len(row) or _EMPTY_CELL.match(row[index])]
        if empty:
            issues.append(f"Orchestration: Courier rows entry {number} has no " + ", ".join(empty))
    return issues


def plan_orchestration_issues(markdown: str) -> list[str]:
    """Who runs each row, checked before handoff. Empty list means nothing is missing.

    A plan that hands a row to a delegate_task child, lit-team or a cron job needs a Dependency
    matrix and an `## Orchestration` section with its seven parts. A plan that keeps every row in
    the session needs neither; it may say so with the line `Orchestration: single lane`. A plan
    written before this check, with no delegation, passes unchanged. `/start-work` does not run
    this check, so such a plan still starts.
    """
    groups = _plan_sections(markdown)
    parts = _orchestration_parts(groups["orchestration"])
    executor_cells = []
    executors = parts.get(_part_key("Executors"))
    table = _table(executors) if executors else None
    if table:
        index = _columns(table[0], ("Executor",)).get("Executor")
        if index is not None:
            executor_cells = [row[index] for row in table[1] if len(row) > index]
    delegates = any(
        (match := _EXECUTOR_LINE.match(raw)) and _DELEGATE_EXECUTOR.search(match.group(1)) for raw in groups["todos"]
    ) or any(_DELEGATE_EXECUTOR.search(cell) for cell in executor_cells)
    has_section = bool(groups["orchestration"]) or any(_ORCHESTRATION_HEADING.match(raw) for _, raw in _outside_fence_lines(markdown))
    issues = _matrix_issues(groups["matrix"], delegates)
    if delegates and groups["single_lane"]:
        issues.append("the plan says `Orchestration: single lane` but delegates rows; write the ## Orchestration section instead")
    if not has_section:
        if delegates:
            issues.append(
                "the plan delegates rows but has no ## Orchestration section; write it, or keep every row "
                "in the session and write `Orchestration: single lane`"
            )
        return issues
    for name in ORCHESTRATION_PARTS:
        if _part_key(name) not in parts:
            issues.append(f"Orchestration: the {name} part is missing")
    if executors is not None:
        issues += _executor_issues(executors)
    courier = parts.get(_part_key("Courier rows"))
    if courier is not None:
        issues += _courier_issues(courier)
    return issues


def assert_plan_structure(markdown: str) -> None:
    """Raise unless the plan satisfies the row grammar and says who runs each row. Use before handoff."""
    issues = plan_structure_issues(markdown) + plan_orchestration_issues(markdown)
    if issues:
        raise ValueError(
            "plan structure self-check failed; repair the plan before handoff:\n- "
            + "\n- ".join(issues)
        )
