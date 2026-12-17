"""The orchestration ladder of a `lit` work prompt: at most one `Route:` line.

Helpers pay off in a few shapes only: reading across many files (one read-only delegate_task child keeps
the main context small), separate units of work (one child each, a git worktree per writer), many
similar items (batched children, asked first because they cost several times the tokens) and risky
changes (one fresh reviewer child before the end). Everything else stays single: coupled edits and
small tasks lose time and money when split. The rung is read from the prompt alone; each rule is held to
recall >= 0.85 and near-miss false positives <= 0.10 on test/fixtures/route-ladder-eval (dev and the
sealed held-out half). Pure: no state, no I/O. ASCII word boundaries, so a Hangul word beside an English
one reads as it does in the family's other ports.
"""

from __future__ import annotations

import re

RUNGS = ("single", "explore", "parallel", "fan-out", "review")

# The ladder applies to work routes only: a review, research, plan or deliverable route has its own shape.
LADDER_MODES = frozenset({"litwork", "debugging", "refactor", "structural-search"})

_FLAGS = re.IGNORECASE | re.ASCII

_KNOWLEDGE_ASK = re.compile(
    r"^\s*lit\s+(?:what\s+(?:is|are|does)|explain|describe|why\b)|\bwhat\s+is\s+an?\b|설명해|뭐야|뭔지", _FLAGS
)
# Strong risk (security holes, migrations, data loss) gets a reviewer whatever else the prompt touches; weak
# risk words (auth, password, token checks, login, release, deploy) only when the change is not a surface one.
_STRONG_RISK = re.compile(
    r"\bmigrat\w*|\bsecurity\b|\bsecure\b|\binsecure\b|\bbypass\w*|\bvulnerab\w*|\binjection\b|\bcredential"
    r"|\bencrypt\w*|\bwithout\s+losing\b|\bkeep\s+all\s+rows\b|\bdata\s+loss\b|마이그레이션|보안|우회|취약|암호화|데이터\s?손실",
    _FLAGS,
)
_WEAK_RISK = re.compile(
    r"\bauth(?:n|z|entication|enticat\w*|ori[sz]ation|ori[sz]e[sd]?)?\b|\bpassword|\bexpir\w*\s+tokens?\b"
    r"|\btoken\s+(?:check|comparison|expiry)|\breleases?\b(?!\s+(?:the|a|an|its|their|our|my|this|that|it|them)\b)"
    r"|\bdeploy\w*|\blogin\b|\bsession\s+handling\b|인증|결제|배포",
    _FLAGS,
)
# A year or an HTTP status before pages or errors is not a count of items.
_COUNT = r"(?!(?:19|20)\d\d\b)(?![45]\d\d\s+(?:pages?|errors?|responses?|status\w*|handlers?)\b)[1-9]\d{1,3}"
_MANY_ITEMS = re.compile(
    rf"\b(?:all\s+)?(?:{_COUNT}|dozens\s+of|hundreds\s+of)\s+(?:\w+\s+){{0,2}}"
    r"(?:files|pages|records|items|endpoints|tests|fixtures|modules|components)\b"
    r"|\bdozens\s+of\b|\bhundreds\s+of\b|수십\s?개|수백\s?개",
    _FLAGS,
)
_UNITS = r"(?:packages?|services?|modules?|apps?|repos(?:itories)?|crates?|components|workspaces?)"
# "when every app starts" or "where all imported modules reload" describe a bug, not units of work. Python's
# lookbehind is fixed-width, so the condition word is an optional group and a match that carries it does not count.
_EACH_UNIT = re.compile(
    r"(?:\b(?P<condition>when|whenever|where|if|while|after|before|once)\s+(?:\w+\s+){0,2})?"
    rf"\b(?:each|every|all)\s+(?:of\s+the\s+)?(?:\w+\s+){{0,2}}{_UNITS}\b",
    _FLAGS,
)
_SEPARATE_UNITS = re.compile(
    r"\bin\s+parallel\b"
    r"|\b(?:one|a)\s+(?:package|service|module)\s+at\s+a\s+time\b"
    rf"|\b[\w-]+,\s*[\w-]+,?\s+(?:and|&)\s+[\w-]+\s+{_UNITS}\b"
    r"|(?:각|모든)\s?(?:패키지|서비스|모듈)|병렬",
    _FLAGS,
)
_ACROSS_REPO = re.compile(
    r"\bfind\s+(?:all|every)\b|\blist\s+every\b|\bmap\s+(?:out\s+)?(?:how|which|where)\b"
    r"|\btrace\s+how\b[^.?!]*\b(?:across|through)\b|\baudit\s+(?:the\s+)?(?:whole\s+)?(?:repo|repository|codebase|project)\b"
    r"|\bacross\s+the\s+(?:repo|repository|codebase)\b|\bwhole\s+(?:repo|repository|codebase)\b|(?:코드베이스|저장소|레포)\s?전체",
    _FLAGS,
)
# A risky word on a surface or text change (a release note, a login button, a typo on the password page)
# is not a risky change: no reviewer for it.
_SURFACE_CHANGE = re.compile(
    r"\b(?:notes?|docs?|documentation|readme|changelog|typos?|comments?|colou?rs?|buttons?|styles?|css|labels?"
    r"|wording|icons?|rename)\b|오타|문서|주석|(?<![가-힣])색(?!인)|버튼|문구",
    _FLAGS,
)
_CHANGE_VERB = re.compile(
    r"\b(?:fix|harden|migrate|encrypt|change|update|upgrade|split|rename|add|remove|delete|replace|rewrite|refactor"
    r"|convert|implement)\b|고쳐|바꿔|수정|추가|삭제",
    _FLAGS,
)
_CODE_SPAN = re.compile(r"`[^`]*`")


def route_rung(prompt: object) -> str:
    """The rung for one prompt; "single" unless a signal fires. Precedence: review, fan-out, parallel, explore."""
    if not isinstance(prompt, str):
        return "single"
    text = _CODE_SPAN.sub(" ", prompt)
    if _KNOWLEDGE_ASK.search(text):
        return "single"
    # Reading across the repo with no change asked ("trace how the auth token travels") is exploring, even
    # when the subject is a risky one.
    if _ACROSS_REPO.search(text) and not _CHANGE_VERB.search(text):
        return "explore"
    if _STRONG_RISK.search(text) or (_WEAK_RISK.search(text) and not _SURFACE_CHANGE.search(text)):
        return "review"
    if _MANY_ITEMS.search(text):
        return "fan-out"
    if _SEPARATE_UNITS.search(text) or any(not unit.group("condition") for unit in _EACH_UNIT.finditer(text)):
        return "parallel"
    if _ACROSS_REPO.search(text):
        return "explore"
    return "single"


_REQUEST = "Typing `lit` is the user's request for this routing, subagents included."
_LINES = {
    "explore": (
        "Route: explore. The task reads across many files. One read-only delegate_task child does the reading and "
        "returns a short list with file:line; the edits and the answer stay with you. "
    ),
    "parallel": (
        "Route: parallel. The task names separate units. Shared pieces (a module the units all need) come first, "
        "done by you; then one delegate_task child per independent unit, all in one call with a `tasks` array, each "
        "writer in its own git worktree; then you merge and run every unit's tests yourself. Units that edit the "
        "same files stay with you. "
    ),
    "fan-out": (
        "Route: fan-out. Many similar items. Ask the user once, in one line: `Route: fan-out, ~<n> delegate_task "
        "children, about <k>x the tokens of doing it alone. yes?`, and start the batches only on yes; until then, "
        "and on no, work through the items yourself. "
    ),
    "review": (
        "Route: review. The change is risky. Before finishing, one fresh delegate_task reviewer child gets the task, "
        "the diff, the checks and a limit (about five minutes, likeliest failures first, no exhaustive sweeps), and "
        "reports only concrete failures with the input that shows them. Fix those, rerun the checks, then finish. "
    ),
}


def route_line(rung: str) -> str | None:
    """The Route line for a rung, or None for single."""
    head = _LINES.get(rung)
    return f"{head}{_REQUEST}" if head else None
