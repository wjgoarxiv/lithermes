from __future__ import annotations

import re
from dataclasses import dataclass

try:
    from .core_contract import KOREAN_PROSE_NATURAL_PHRASES, UI_SURFACE_NOUNS
    from .core_runtime import LEAD_WORD_END, WORD_END, _clamp_task
    from .suggestions import RULES as _SUGGESTION_RULES, fired as _rule_fired
except (ImportError, ModuleNotFoundError):
    from core_contract import KOREAN_PROSE_NATURAL_PHRASES, UI_SURFACE_NOUNS
    from core_runtime import LEAD_WORD_END, WORD_END, _clamp_task
    from suggestions import RULES as _SUGGESTION_RULES, fired as _rule_fired

# Fire on a standalone `lit`/`litwork` token delimited by whitespace, string
# edge, or punctuation — but NOT inside a larger word ("split", "literally"),
# NOT as a hyphen/underscore compound ("lit-review", "lit_loop"), and NOT when
# the token is path/slash-command embedded (`/lit`, `/tmp/lit.sock`). Path-like
# slash tokens elsewhere in the prompt do not suppress a valid standalone token.
LIT_PATTERN = re.compile(rf"(?<![\w/-])(?:litwork|lit){WORD_END}", re.IGNORECASE)
DIRECT_LIT_PATTERN = re.compile(rf"^\s*(?:lit|litwork){LEAD_WORD_END}\s+(?P<task>.+?)\s*$", re.IGNORECASE | re.DOTALL)
# The product named in prose is not the activation word (backlog 9.174): a quoted "lit" ('"lit" vs. vanilla') or
# `lit` used as a modifier of the Korean word after it ("lit 바른게 좋네", "lit 켠게 더 빠르네").
_PRODUCT_MENTION = re.compile(
    r"(?<=[\"'“‘「『])(?:litwork|lit)(?=[\"'”’」』])"
    r"|(?<!\S)lit(?=\s+(?:바른|발린|켠|켜진|깐|깔린|입힌|붙인|적용한|적용된|설치한|설치된|넣은)\s?(?:게|거|것|건|쪽|버전)"
    r"(?:$|[\s.,!?ㅋㅎ]))",
    re.IGNORECASE,
)
_ONLY_QUOTED_LIT = re.compile(r"[\s\"'“”‘’「」『』]*(?:litwork|lit)[\s\"'“”‘’「」『』]*", re.IGNORECASE)


def _product_mentions(visible: str) -> frozenset[int]:
    """Start offsets of the `lit` tokens that name the product in prose rather than activate it."""
    if _ONLY_QUOTED_LIT.fullmatch(visible):
        return frozenset()
    return frozenset(match.start() for match in _PRODUCT_MENTION.finditer(visible))

@dataclass(frozen=True)
class NaturalLitRoute:
    mode: str
    objective: str = ""
    visible_message: str = ""
    blocked: bool = False
    block_message: str = ""
    deprecation_note: str = ""
    # True when no `lit` and no skill name chose the route: it was guessed from the prompt's wording.
    wording_only: bool = False


# One-release compatibility only; remove these aliases in the next minor.
SKILL_RENAME_ALIASES = {
    "hyperplan": "lit-crucible",
    "init-deep": "lit-init",
    "git-master": "lit-commit",
    "remove-ai-slops": "lit-burnoff",
    "ai-slop-remover": "lit-burnoff-file",
    "lit-korean": "lit-humanizer",
    "text-naturalization": "lit-humanizer",
    "text-neutralization": "lit-humanizer",
    "korean-ai-slop-remover": "lit-humanizer",
    "programming": "lit-code",
}
_RENAMED_ROUTE_ALIASES = {**SKILL_RENAME_ALIASES, "teammode": "lit-team"}
_RENAMED_ROUTE_WORDS = {
    **{name: name for name in _RENAMED_ROUTE_ALIASES.values()},
    **_RENAMED_ROUTE_ALIASES,
}


def skill_rename_note(old: str) -> str:
    new = _RENAMED_ROUTE_ALIASES[old]
    return f"Note: `{old}` was renamed to `{new}`; the old name is removed in the next minor."


def _renamed_skill_route(text: str, visible: str, source: str, offset: int = 0) -> NaturalLitRoute | None:
    for word, name in _RENAMED_ROUTE_WORDS.items():
        match = re.match(rf"^\s*{re.escape(word)}{LEAD_WORD_END}(?P<rest>.*)$", text, re.IGNORECASE | re.DOTALL)
        if match is not None:
            rest = match.group("rest").strip()
            if name == "lit-humanizer":
                # Only the trigger is parsed as instructions. Retain code spans
                # and fences in the original prose for the escaped content path.
                rest = source[offset + match.start("rest"):].strip()
            return NaturalLitRoute(
                mode=(
                    "korean-prose-cleanup" if name == "lit-humanizer" and word in SKILL_RENAME_ALIASES
                    else "kanban-team" if name == "lit-team"
                    else name
                ),
                objective=_clamp_task(rest),
                visible_message=visible,
                deprecation_note=skill_rename_note(word) if word in _RENAMED_ROUTE_ALIASES else "",
            )
    return None

# Intent-shaped skill routes.
#
# A skill whose description is a statement of intent ("refactor", "MUST USE
# whenever a task needs a commit") has no event that can fire it, so the only
# honest route is the user naming it. These match at message start only —
# `_after_mode_word` anchors on `^` — so "can you refactor this" does not
# activate and "refactoring" does not either (`(?![\w-])` rejects the suffix).
_BARE_SKILL_PREFIXES = (
    ("autoconference", "autoconference"),
    ("autoresearch", "autoresearch"),
    ("wikify", "wikify"),
    ("litresearch", "litresearch"),
    ("lit-comprehend", "lit-comprehend"),
    ("ultra-brainstorm", "ultra-brainstorm"),
    ("lit-brainstorm", "lit-brainstorm"),
    ("humanizer", "lit-humanizer"),
    ("lit-humanizer", "lit-humanizer"),
    ("comprehend", "lit-comprehend"),
    ("comment-checker", "comment-checker"),
    ("lsp-setup", "lsp-setup"),
    ("lsp", "lsp"),
    ("refactor", "refactor"),
    ("debugging", "debugging"),
    ("rules", "rules"),
    # Design work needs its guidance at the moment the user SAYS they are designing,
    # not after the first .css edit — the event route in core_contract.py covers the
    # after case and stays. Both ids are hyphenated compounds, so neither can be
    # reached by an ordinary English sentence; see the token-shape note below.
    ("frontend-ui-ux", "frontend-ui-ux"),
    ("lit-diagram-drawer", "lit-diagram-drawer"),
    ("lit-schematic", "lit-schematic"),
    ("lit-pptx", "lit-pptx"),
    ("lit-docx", "lit-docx"),
    ("lit-xlsx", "lit-xlsx"),
    ("lit-hijack", "lit-hijack"),
    ("lit-adhd", "lit-adhd"),
    ("lit-rewind", "lit-adhd"),
    ("lit-typographic-motion", "lit-typographic-motion"),
    ("readme-studio", "readme-studio"),
    ("visual-qa", "visual-qa"),
    ("structural-search", "structural-search"),
    # Name-only, deliberately. A message that merely mentions a browser, a URL, or
    # the web is not a request to drive one, and over-firing is a recorded defect
    # shape in this family. The hyphenated compound cannot open an ordinary sentence.
    ("browser-drive", "browser-drive"),
    # Name-only for the same reason as browser-drive: "observe", "review", and
    # "the skill fell short" are ordinary English about ordinary work.
)

# TOKEN SHAPE — why these two get a bare route and `design` / `ui` / `visual` do not.
#
# `_after_mode_word` anchors at message start and rejects a `[\w-]` continuation, so a
# bare token fires only when the message OPENS with it as a whole word. That makes a
# hyphenated compound id ("frontend-ui-ux", "visual-qa") safe: no ordinary sentence
# begins with one, and "frontend-ui-ux-team" / "visual-qa-runner" are rejected by the
# hyphen guard. Common words can open ordinary sentences, so `design`, `ui`, `ux`,
# and `visual` are NOT bare routes here; `design` is reachable only after an
# explicit `lit`, where intent is declared.

# The same skills after an explicit `lit` token, plus the natural single words a
# user reaches for there ("lit debug the parser"). Order is irrelevant to
# correctness — `_after_mode_word` requires a full-token match — but the
# hyphenated ids stay first so the intent reads in the same order as above.
_LIT_SKILL_SUFFIXES = (
    ("autoconference", "autoconference"),
    ("autoresearch", "autoresearch"),
    ("wikify", "wikify"),
    ("lit-comprehend", "lit-comprehend"),
    ("comprehend", "lit-comprehend"),
    # `lit crucible` on a plan that exists is a premortem or a mid-run check; with no plan it is the packet.
    ("crucible", "lit-crucible"),
    # Open-ask words. Safe HERE: the user already typed `lit`. They are not bare
    # routes, because "idea" and "brainstorming" open ordinary sentences.
    ("ultra-brainstorm", "ultra-brainstorm"),
    ("lit-brainstorm", "lit-brainstorm"),
    ("brainstorm", "lit-brainstorm"),
    ("brainstorming", "lit-brainstorm"),
    ("ideation", "lit-brainstorm"),
    ("ideate", "lit-brainstorm"),
    ("idea", "lit-brainstorm"),
    ("ideas", "lit-brainstorm"),
    ("comment-checker", "comment-checker"),
    ("lsp-setup", "lsp-setup"),
    ("lsp", "lsp"),
    ("refactor", "refactor"),
    ("debugging", "debugging"),
    ("debug", "debugging"),
    ("git", "lit-commit"),
    ("comments", "comment-checker"),
    ("slop", "lit-burnoff"),
    ("rules", "rules"),
    ("frontend-ui-ux", "frontend-ui-ux"),
    ("lit-diagram-drawer", "lit-diagram-drawer"),
    ("lit-schematic", "lit-schematic"),
    ("lit-pptx", "lit-pptx"),
    ("lit-docx", "lit-docx"),
    ("lit-xlsx", "lit-xlsx"),
    ("lit-hijack", "lit-hijack"),
    ("hijack", "lit-hijack"),
    ("hijacking", "lit-hijack"),
    ("lit-adhd", "lit-adhd"),
    ("lit-rewind", "lit-adhd"),
    ("adhd", "lit-adhd"),
    ("rewind", "lit-adhd"),
    # Korean hijack words are safe here: the user already typed `lit`, and neither
    # opens an ordinary sentence without it.
    ("하이재킹", "lit-hijack"),
    ("하이잭", "lit-hijack"),
    ("lit-typographic-motion", "lit-typographic-motion"),
    ("readme-studio", "readme-studio"),
    ("visual-qa", "visual-qa"),
    # `design` is safe HERE and only here: the user already typed `lit`, so intent is
    # declared. It is deliberately not a bare route.
    ("design", "frontend-ui-ux"),
    ("structural-search", "structural-search"),
    ("structural", "structural-search"),
    # No bare `browser` alias here: unlike `design`, it names a Hermes toolset that
    # already exists, so the short form would steal work from the host's own surface.
    ("browser-drive", "browser-drive"),
    # Name-only for the same reason as browser-drive: "observe", "review", and
    # "the skill fell short" are ordinary English about ordinary work.
)
_SEMANTIC_FAMILY_MODES = frozenset({"autoresearch", "autoconference", "wikify"})

# INTENT-SHAPED route for frontend-ui-ux.
#
# frontend-ui-ux is the one skill whose own name nobody types. Left name-only it is
# reachable only after editing has started, which is backwards for a skill that
# shapes what gets built. But no single word is a safe token: "design", "build" and
# "page" each fire on far too much.
#
# The conjunction is what makes it safe — a MAKING VERB and a USER-INTERFACE NOUN
# must BOTH appear. "build" alone would match everything; "build" plus a UI noun
# does not match "build the API client". Ported from the sibling product's routing
# module, which reached the same diagnosis independently.
# NOTE the mandatory whitespace in the two-word verbs. Written `lay ?out`, the
# verb also matches the NOUN "layout" — one word would then satisfy both halves
# by itself and the conjunction would collapse to a single common term. A negative
# test caught exactly that ("what does the layout algorithm do" fired).
UI_INTENT_VERBS = (
    "design", "redesign", "restyle", "revamp", "polish", r"lay\s+out", r"mock\s+up",
    "build", "create", "make", "implement", "style",
)
# The shared core comes from core_contract.UI_SURFACE_NOUNS so the chat route and
# the event-side regex cannot drift. These are the prose-only additions: they read
# as UI surfaces in a sentence but are not path/diff signals.
UI_INTENT_PROSE_NOUNS = (
    "user interface", "screen", "page", "layout", "modal", "navbar", "sidebar",
    "stylesheet", "css", "design system", "landing page", "theme", "styling", "web app",
)
UI_INTENT_NOUNS = tuple(UI_SURFACE_NOUNS) + UI_INTENT_PROSE_NOUNS

# ---- Korean ---------------------------------------------------------------
#
# The user writes Korean, so the capability has to be reachable in Korean. Same
# conjunction, same discrimination bar; only the matching rules differ, because
# the English sets lean on two properties Hangul does not have.
#
# 1. BOUNDARY. `\b` sits between a word char and a non-word char, and Hangul IS a
#    word char, so `\bUI\b` does not match "UI를" and `\b페이지\b` does not match
#    "페이지를" — a particle attaches directly to the stem. The boundary used here
#    is instead "not adjacent to a LATIN letter, digit, or underscore":
#        (?<![A-Za-z0-9_]) TERM (?![A-Za-z0-9_])
#    For an ASCII term this keeps real protection — "UI" matches "UI를" and "the UI
#    is fine" but NOT "guide", "GUIDE" or "UIKit". For a Hangul term the guard is
#    a no-op and the match is effectively a SUBSTRING.
#
#    ACCEPTED RISK, stated rather than left implicit: a Hangul noun can match
#    inside a longer compound — 페이지 matches inside 홈페이지, 화면 inside 화면비.
#    Every such compound seen so far is still a UI surface, so the failure mode is
#    a slightly wider true positive rather than a false one. It is a real risk and
#    the discrimination corpus below is what holds it down.
#
# 2. AGGLUTINATION. 디자인해줘 / 디자인하고 / 디자인할 / 디자인했다 are one verb. The
#    verb entries therefore match a STEM plus a conjugation marker rather than
#    enumerating inflections.
#
# 3. THE COLLISION, same shape as `lay ?out` vs the noun `layout`. 디자인 is both a
#    verb stem and the head of the noun phrase 디자인 시스템. A bare 디자인 verb would
#    let that noun phrase satisfy BOTH halves by itself and collapse the
#    conjunction — "디자인 시스템 문서를 봐줘" would fire. So the colliding stem
#    REQUIRES its 하다 marker: 디자인[하해할했함].
UI_INTENT_VERBS_KO = (
    r"디자인[하해할했함]",   # collides with the noun 디자인 시스템 — marker required
    r"리디자인", r"재디자인",
    r"설계[하해할했함]",
    r"만들", r"만드",        # 만들다: 만들어줘 / 만드는
    r"제작[하해할했함]",
    r"구현[하해할했함]",
    r"개선[하해할했함]",
    r"다듬",
    r"꾸미",
    r"리뉴얼",
)
# Hangul UI surfaces, plus the two ASCII terms that must survive an attached
# particle ("UI를"). These live here and NOT in UI_INTENT_NOUNS so no term is
# maintained in two places; test_no_term_is_maintained_in_two_places pins that.
UI_INTENT_NOUNS_KO = (
    # NOTE: UI / UX deliberately absent — they live in UI_INTENT_NOUNS and the
    # shared boundary below already matches them next to a Korean particle.
    # Duplicating them here is the drift hazard this module already fought once.
    "화면", "페이지", "레이아웃", "대시보드", "사이드바", "모달", "컴포넌트", "웹앱", r"웹\s+앱",
    "프론트엔드", "스타일시트", "내비게이션", "네비게이션",
    # 버튼 is the only component-level noun here and the only one with a MEASURED
    # containment leak: "버튼식 잠금장치 만들어줘" (a physical push-button lock) fired.
    # It still earns its place — "로그인 버튼 다시 디자인해줘" and "제출 버튼 색을
    # 바꿔줘" carry no other UI noun — so the one measured compound is excluded
    # rather than the term dropped. See ACCEPTED_KOREAN_CONTAINMENT_RISKS below for
    # what remains unguarded and why.
    r"버튼(?!식)",
    r"디자인\s*시스템",
)

# Substring matching on Hangul has no word boundary to lean on, so a noun can match
# inside a longer compound. These are the cases measured and DELIBERATELY ACCEPTED.
# Each is a wider TRUE positive or a harmless one, never a wrong-domain match; the
# one wrong-domain case found (버튼식) is excluded above.
#
# Verb containment is a much smaller risk than noun containment and is not listed:
# a verb match alone never routes, so a verb inside an unrelated word is inert
# unless a UI noun is also present.
ACCEPTED_KOREAN_CONTAINMENT_RISKS = (
    ("페이지 ⊂ 홈페이지", "홈페이지 IS a UI surface — a true positive, not a leak."),
    ("페이지 ⊂ 페이지네이션",
     "'페이지네이션 로직 만들어줘' routes. Pagination is a UI pattern, so design "
     "guidance is not wrong here, only broader than asked."),
    ("컴포넌트 in a test request",
     "'컴포넌트 테스트 만들어줘' routes. English behaves identically for 'build the "
     "component tests', so this is a property of the noun set, not of Korean."),
    ("unmeasured Hangul compounds",
     "The corpus below is finite. A compound nobody thought of can still contain a "
     "noun stem. The conjunction is what bounds the damage: a containment only "
     "matters when a making verb is also present."),
)

# ONE boundary for every term in both languages: "not adjacent to a Latin letter,
# digit, or underscore".
#
# For pure-ASCII text this is IDENTICAL to `\b` — "pages" still fails on `page`,
# "UIKit" still fails on `UI`. It differs only next to a NON-Latin character, and
# that difference is the whole point: `\b` treats Hangul as a word character, so
# `\bdashboard\b` does not match "dashboard를" and `\bUI\b` does not match "UI를".
# A Korean prompt carrying an English noun is the normal case, not an edge case.
_TERM_BOUNDARY = r"(?<![A-Za-z0-9_]){0}(?![A-Za-z0-9_])"


def _term_alternation(terms):
    return "|".join(
        _TERM_BOUNDARY.format(term.replace(" ", r"\s+")) for term in terms
    )


_UI_INTENT_VERB_RE = re.compile(_term_alternation(UI_INTENT_VERBS), re.IGNORECASE)
_UI_INTENT_NOUN_RE = re.compile(_term_alternation(UI_INTENT_NOUNS), re.IGNORECASE)
_UI_INTENT_VERB_KO_RE = re.compile(_term_alternation(UI_INTENT_VERBS_KO))
_UI_INTENT_NOUN_KO_RE = re.compile(_term_alternation(UI_INTENT_NOUNS_KO), re.IGNORECASE)


# ---------------------------------------------------------------------------
# Structural-search intent. Same shape as the UI conjunction above and for the
# same reason: `structural-search` is a name nobody types, so a name-only route
# is a route nobody reaches.
#
# THE DISCRIMINATOR IS THE OBJECT, NOT THE VERB. "find" is ordinary English; what
# separates a structural request from an ordinary one is whether the thing being
# found is a SYNTAX CONSTRUCT or a string. "find every call site" is structural.
# "find the login handler" is not, because a handler is not a syntax shape.
#
# ADAPTATIONS made to the shape list rather than copying it verbatim:
#   - `grep` is deliberately NOT a verb. It names a textual tool, and a request
#     phrased with it is asking for text search on purpose.
#   - `refactor` is deliberately NOT a verb. It is already a bare skill token
#     routing to lithermes:refactor; adding it here would put two routes in
#     contention for the same word.
#   - The nouns that are ordinary English on their own are kept as PHRASES:
#     `usages of`, `references to`. A bare "reference" or "usage" fires on
#     ordinary prose ("find the reference documentation").
#   - `ast` stays a bare term because _TERM_BOUNDARY protects it: "fast", "last"
#     and "past" cannot match.
STRUCTURAL_INTENT_VERBS = (
    "find", "locate", "search", "rewrite", "replace", "migrate", "codemod",
)
STRUCTURAL_INTENT_SHAPES = (
    r"call\s+sites?",
    r"declarations?", r"imports?", r"import\s+statements?",
    r"function\s+signatures?",
    r"syntax\s+tree", r"syntax\s+shape", "ast",
)
# WHO-TERMS DELIBERATELY ABSENT: callers, call graph, invocations, usages of,
# every/all usages, references to.
#
# Ask the language server WHO and WHAT; ask a structural engine WHAT SHAPE. A
# call SITE is a syntax node — it can be matched without knowing what it resolves
# to. A CALLER is the enclosing function, and identifying it requires resolving
# the call target and the scope containing it. Same for "usages of X" and
# "references to X": both need X bound before the question even means anything.
#
# These were briefly present and are REMOVED rather than tuned, because keeping
# them would contradict the boundary this skill's own body now states in five
# places. A router must not outrun its skill's declared scope.
#
# THE HALVES ARE NOT SYMMETRIC. The shape half can be widened fairly freely
# because the verb half does the rejecting. The verb half cannot: adding `check`
# and `update` to the verbs turned 7 of 7 adversarial prompts in this repo's set
# into false positives ("check the imports", "update the function signature
# docs"). Widen shapes when a real miss is reported; leave the verbs alone.
# REMOVED: `references? to`. "find references to this symbol" is a SEMANTIC
# question — it needs a resolver that knows what the symbol binds to, which is
# lithermes:lsp, not a syntax matcher. "search for references to the old API in
# the docs" is worse still: prose, not source. Nothing real is lost, because
# "migrate the call sites to the new signature" still routes through `call
# sites`. The skill body now states this boundary explicitly; a router that
# silently outruns its own skill's declared scope is the defect this closes.

# What a vocabulary conjunction STRUCTURALLY cannot catch. Recorded because the
# fix for any single instance is trivial and the class is not — the next reader
# should extend the list knowing what extending it will never buy.
VOCABULARY_PREDICATE_LIMITS = (
    ("near-synonym split",
     "A finite noun list separates requests by WORD CHOICE, not by intent. "
     "'find all the callers' vs 'find every call site' was one instance, now "
     "closed; 'consumers', 'dependents', 'who calls this' are the same miss "
     "with different words. Every addition closes one instance and none of the "
     "class."),
    ("paraphrase carrying no shape term",
     "'where is this function used from?' is unambiguously structural and names "
     "no term in any list. No vocabulary predicate reaches it, because there is "
     "no noun to match. This is the largest silent gap and it is not fixable by "
     "adding terms."),
    ("domain collision on a shared word",
     "The same token is a syntax shape in one domain and an ordinary noun in "
     "another. `caller` was the English case — 'find the caller\'s phone number' "
     "routed — and it is now moot because who-terms were removed for a stronger "
     "reason. Korean hit this harder and still stands: see "
     "ACCEPTED_KOREAN_STRUCTURAL_RISKS, where 사용처 had to be dropped outright "
     "because it ordinarily means card-merchant locations."),
    ("accepted misses, with the trade named",
     "'show me the call graph' and 'list all callers' stay silent because `show` "
     "and `list` are not search verbs, and because who-terms are out of scope "
     "entirely. Accepted deliberately: A MISSED STRUCTURAL REQUEST COSTS THE USER "
     "ONE REPHRASE; A FALSE POSITIVE INJECTS A SKILL INTO UNRELATED WORK. The "
     "asymmetry of those two costs is why the verb half stays narrow."),
    ("discussing a construct vs wanting to match one",
     "Interface nouns name an ARTIFACT the request is about (page, button, "
     "dashboard). Compiler vocabulary names a CONCEPT the user may merely be "
     "discussing. 'rewrite the declaration in this file' routes although it is a "
     "single-file edit rather than a structural query. The verb half narrows "
     "this but cannot resolve it, because the difference is in intent, not "
     "words."),
)

# Korean. The conjunction survives translation, but the term set had to be
# rebuilt rather than translated — see ACCEPTED_KOREAN_STRUCTURAL_RISKS.
STRUCTURAL_INTENT_VERBS_KO = (
    r"찾",
    r"검색",
    # 바꾸다 contracts to 바꿔 (바꾸 + 어), so the dictionary stem alone never
    # matches the form people actually type. Both are required.
    r"바꾸", r"바꿔",
    r"다시\s*[써쓰]", r"재작성", r"치환", r"마이그레이션",
)
STRUCTURAL_INTENT_SHAPES_KO = (
    r"호출부(?!서)",          # 호출부서 = "calling department" — wrong domain
    r"임포트",
    r"선언부",
    r"함수\s*시그니처",       # bare 시그니처 is common marketing Korean
    r"구문\s*트리",
)

ACCEPTED_KOREAN_STRUCTURAL_RISKS = (
    ("호출부 ⊂ 호출부서", "Excluded with a negative lookahead. 호출부서 is an ordinary "
     "org-chart word ('calling department') and shares no meaning with a call site."),
    ("시그니처 requires the 함수 qualifier", "Bare 시그니처 is common consumer Korean — "
     "시그니처 메뉴 is a restaurant's signature dish. Requiring 함수 loses bare "
     "'시그니처를 찾아줘' in a code context and is the right trade: the false "
     "positive is everyday speech, the loss is a phrasing with an easy alternative."),
    ("사용처 dropped entirely", "It looks like the exact counterpart of 'usages of', but "
     "in ordinary Korean 사용처 means 'place where something is used' — 카드 사용처 is "
     "the list of shops that take your card. No lookahead rescues it, so the term is "
     "absent and Korean coverage relies on 호출부 instead."),
    ("임포트 ⊂ 임포트하기", "Accepted. The containment stays inside the same domain, so "
     "'임포트하기' routing is a true positive rather than a leak."),
)

_STRUCTURAL_VERB_RE = re.compile(_term_alternation(STRUCTURAL_INTENT_VERBS), re.IGNORECASE)
_STRUCTURAL_SHAPE_RE = re.compile(_term_alternation(STRUCTURAL_INTENT_SHAPES), re.IGNORECASE)
_STRUCTURAL_VERB_KO_RE = re.compile("|".join(STRUCTURAL_INTENT_VERBS_KO))
_STRUCTURAL_SHAPE_KO_RE = re.compile("|".join(STRUCTURAL_INTENT_SHAPES_KO))


def detect_structural_intent(text: str) -> bool:
    """True only when a search/rewrite verb AND a syntax-shape noun both appear.

    ONE conjunction, both halves load-bearing, either half satisfiable in either
    language — Korean prompts routinely carry ASCII technical nouns.
    """
    value = str(text or "")
    has_verb = bool(_STRUCTURAL_VERB_RE.search(value)) or bool(_STRUCTURAL_VERB_KO_RE.search(value))
    has_shape = bool(_STRUCTURAL_SHAPE_RE.search(value)) or bool(_STRUCTURAL_SHAPE_KO_RE.search(value))
    return has_verb and has_shape


def detect_ui_intent(text: str) -> bool:
    """True only when a making verb AND a user-interface noun both appear.

    ONE conjunction, not two mechanisms. Either half may be satisfied in either
    language, because Korean prompts routinely mix in ASCII terms — "UI를
    디자인해줘" is an English noun with a Korean verb and must route.
    """
    value = str(text or "")
    has_verb = bool(_UI_INTENT_VERB_RE.search(value)) or bool(_UI_INTENT_VERB_KO_RE.search(value))
    has_noun = bool(_UI_INTENT_NOUN_RE.search(value)) or bool(_UI_INTENT_NOUN_KO_RE.search(value))
    return has_verb and has_noun


def detect_ui_mode(text: str) -> str | None:
    """Classify a UI request by its requested action; None means another domain."""
    value = str(text or "")
    has_ui = bool(_UI_INTENT_NOUN_RE.search(value)) or bool(_UI_INTENT_NOUN_KO_RE.search(value))
    if not has_ui:
        return None
    if re.search(r"(?:^|\W)(?:slides?|deck|pptx?|presentation|video)(?:\W|$)|발표|슬라이드|영상", value, re.IGNORECASE):
        return None
    if re.search(r"\b(?:audit|review(?: this page)? read.only|just check|don't fix)\b|점검|검토만|수정.{0,8}하지", value, re.IGNORECASE):
        if not re.search(r"(?<!don't )\bfix\b|고쳐|수정해", value, re.IGNORECASE):
            return "audit"
    harden = r"\b(?:harden|stress.test|hold up under|robust to)\b|튼튼하게|견고하게"
    negated = r"\b(?:don'?t|do not|no need to|without|never)\s+(?:\w+\s+){0,2}?(?:harden|stress.test)\b|튼튼하게\s*(?:말고|하지)"
    if re.search(harden, value, re.IGNORECASE) and not re.search(negated, value, re.IGNORECASE):
        return "harden"
    if re.search(r"\b(?:polish|clean up the styling|tighten up)\b|다듬", value, re.IGNORECASE):
        if not re.search(
            r"\b(?:redesign|brand.new|add a|create|build|implement|rebuild|restructure|new layout|re-?layout)\b|새로|추가해|다시 짜|레이아웃.{0,4}바꿔",
            value, re.IGNORECASE,
        ):
            return "polish"
        return "build"
    return "build" if detect_ui_intent(value) else None


# Without a typed `lit` the interface route is a guess from wording alone, so the plain conjunction is too wide:
# "create a file /app/out.html that fires when the page loads" (R6) has a making verb and a page word, far apart.
# There a page word must sit within three words of a plain making verb (after it in English, before it in Korean),
# or the prompt uses design or polish wording; audit, harden and polish requests keep their own wording.
_UI_DESIGN_WORDING = re.compile(
    _term_alternation(("design", "redesign", "restyle", "revamp", "polish", r"lay\s+out", r"mock\s+up", "style"))
    + r"|디자인[하해할했함]|리디자인|재디자인|설계[하해할했함]|개선[하해할했함]|다듬|꾸미|리뉴얼",
    re.IGNORECASE,
)
_UI_BUILD_VERB_EN = re.compile(_term_alternation(("build", "create", "make", "implement")), re.IGNORECASE)
_UI_BUILD_VERB_KO = re.compile(r"만들|만드|제작[하해할했함]|구현[하해할했함]")


def _ui_noun(text: str) -> bool:
    return bool(_UI_INTENT_NOUN_RE.search(text)) or bool(_UI_INTENT_NOUN_KO_RE.search(text))


def detect_ui_wording(text: str) -> str | None:
    """`detect_ui_mode` for a prompt with no `lit`: the same modes, but a build needs the page word near its verb."""
    value = str(text or "")
    mode = detect_ui_mode(value)
    if mode != "build" or _UI_DESIGN_WORDING.search(value):
        return mode
    for verb in _UI_BUILD_VERB_EN.finditer(value):
        if _ui_noun(" ".join(value[verb.end():].split()[:3])):
            return mode
    for verb in _UI_BUILD_VERB_KO.finditer(value):
        if _ui_noun(" ".join(value[:verb.start()].split()[-3:])):
            return mode
    return None


# SCHEMATIC route: drawings of real equipment (P&ID, PFD, apparatus figure,
# isometric cutaway). It is reachable by name, and after an explicit `lit` by
# intent. A STRONG noun names a drawing by itself (P&ID, 계장도, 모식도, 장치도,
# 피앤아이디, 컷어웨이); a WEAK noun (schematic, isometric, apparatus, 도면)
# also names documents and pictures of other things, so it needs a drawing or
# making verb and no web container. Hangul terms are bare substrings for the
# reason given at the UI route. Owners keep what is theirs: a report or deck
# ABOUT a drawing goes to the office skills, a page that SHOWS one goes to
# frontend-ui-ux, a chart or graph goes to the data-figure skill.
SCHEMATIC_MODE = "lit-schematic"
_SCHEMATIC_STRONG = re.compile(
    r"\bp\s?&\s?i\s?ds?\b|\bpfds?\b|\bbfds?\b|piping\s+(?:and|&)\s+instrumentation|"
    r"process\s+flow\s+(?:diagram|sheet)s?|block\s+flow\s+diagrams?|\bplot\s+plans?\b|equipment\s+layouts?|"
    r"experimental\s+(?:set\s?up|apparatus)|\bcut\s?aways?\b|컷어웨이|배관\s?계장도|계장도|공정\s?흐름도|공정도|"
    r"모식도|장치도|실험\s?장치|피앤아이디|배치도|계통도|단면도",
    re.IGNORECASE,
)
# 도면 alone also names a document topic ("도면 번호 체계 정리"), so it needs a verb.
_SCHEMATIC_WEAK = re.compile(r"\bschematics?\b|\bisometric\b|\bapparatus\b|사시도|개략도|아이소메트릭|도면", re.IGNORECASE)
_SCHEMATIC_CHART = re.compile(r"차트|그래프|\b(?:charts?|graphs?|plots?(?!\s+plans?\b))\b", re.IGNORECASE)
_SCHEMATIC_DRAW_VERB = re.compile(
    r"\b(?:draw|drawing|drew|sketch|sketching|illustrate|illustrating|render|rendering|redraw)\b|그려|그리|그림|도식|작도",
    re.IGNORECASE,
)
_SCHEMATIC_MAKE_VERB = re.compile(r"\b(?:make|making|create|creating|design|designing|build|lay\s?out)\b|만들|만드", re.IGNORECASE)
# Whole interfaces a schematic can sit inside. 레이아웃/layout stay out: an
# equipment layout is a drawing.
_SCHEMATIC_INTERFACE = re.compile(
    r"\b(?:dashboards?|landing\s?pages?|web\s?pages?|websites?|homepages?|web\s?apps?|apps?|screens?|"
    r"admin\s?(?:panel|console)|user\s?interface|ui)\b|대시보드|웹사이트|랜딩|페이지|화면|앱",
    re.IGNORECASE,
)
_SCHEMATIC_WEB_CONTAINER = re.compile(
    r"페이지|웹사이트|랜딩|화면|컴포넌트|버튼|\b(?:page|pages|website|landing|screen|component|button)\b", re.IGNORECASE
)
_SCHEMATIC_AUTHORING = re.compile(
    r"만들|작성|써\s*줘|써줘|제작|생성|정리|(?:^|[^A-Za-z])(?:make|create|write|draft|prepare|build|produce|generate)(?![A-Za-z])",
    re.IGNORECASE,
)
_SCHEMATIC_OFFICE = re.compile(
    r"발표자료|발표|슬라이드|피피티|보고서|리포트|기획서|제안서|문서|워드|"
    r"(?:^|[^A-Za-z])(?:slides?|deck|presentation|pptx?|report|docx?|word)(?![A-Za-z])",
    re.IGNORECASE,
)
# Code, tooling and software contexts a schematic never owns: a parser, a
# regression, an app or widget is built or fixed elsewhere, so a request that
# names one without a drawing verb keeps its owner's route.
_SCHEMATIC_CODE = re.compile(
    r"\b(?:fix|fixed|fixing|parser|regression|bug|error|refactor|tests?|editor|apps?|widgets?|tools?|apis?|components?|plugins?)\b|파서|회귀|버그|에러|테스트|편집기",
    re.IGNORECASE,
)


def detect_schematic_intent(text: str) -> bool:
    """True when a request after `lit` asks for a drawing of real equipment."""
    value = str(text or "")
    strong = _SCHEMATIC_STRONG.search(value)
    # A cutaway or P&ID asked for as a film stays here: this skill draws the
    # equipment and renders its own loop; a film about anything else is the motion skill's.
    if strong and detect_motion_video_intent(value):
        return True
    if not strong and not (
        _SCHEMATIC_WEAK.search(value)
        and (_SCHEMATIC_DRAW_VERB.search(value) or _SCHEMATIC_MAKE_VERB.search(value))
        and not _SCHEMATIC_WEB_CONTAINER.search(value)
    ):
        return False
    if _SCHEMATIC_CHART.search(value):
        return False
    draws = bool(_SCHEMATIC_DRAW_VERB.search(value))
    if not draws and _SCHEMATIC_CODE.search(value):
        return False
    if detect_ui_mode(value) is not None and _SCHEMATIC_INTERFACE.search(value) and not draws:
        return False
    office = bool(_SCHEMATIC_AUTHORING.search(value) and _SCHEMATIC_OFFICE.search(value))
    return draws or not office


# MO-C-18..20: the motion trigger is a creation verb plus a compound
# motion-video noun, or plus a bare video noun, with none of five exclusions.
# The verb half reuses this product's office/UI creation verbs and adds a small
# motion-specific set they lack (제작, 뽑-, 렌더, render, produce, animate).
# Bare 모션/motion and 인트로/intro are never nouns here; they count only
# inside a compound or next to a video noun. Exclusions route to the skill
# that owns the request instead of silently falling to litwork.
MOTION_MODE = "lit-typographic-motion"
_MOTION_VERB = re.compile(
    r"만들|작성|제작|생성|디자인|뽑|렌더|"
    r"(?<![A-Za-z])(?:make|create|design|build|generate|render|produce|animate)(?![A-Za-z])",
    re.IGNORECASE,
)
_MOTION_COMPOUND = re.compile(
    r"모션\s*그래픽|타이포\s*모션|키네틱\s*타이포(?:그래피)?|타이포그래피\s*영상|가사\s*영상|리릭\s*(?:비디오|영상)|"
    r"뮤직\s*비디오|오프닝\s*타이틀|타이틀\s*시퀀스|"
    r"(?<![A-Za-z])(?:motion\s+graphics?|kinetic\s+type(?:graphy)?|typographic\s+motion|lyric\s+videos?|"
    r"music\s+videos?|title\s+sequences?|opening\s+titles?)(?![A-Za-z])",
    re.IGNORECASE,
)
_MOTION_VIDEO = re.compile(r"영상|비디오|(?<![A-Za-z])(?:videos?|clips?)(?![A-Za-z])", re.IGNORECASE)
_MOTION_BARE = re.compile(r"모션|(?<![A-Za-z])motion(?![A-Za-z])", re.IGNORECASE)
# (i) editing or captioning existing footage
_MOTION_EDIT = re.compile(
    r"편집|자막|색\s*보정|트리밍|잘라|자르|촬영본|기존\s*(?:영상|비디오|클립)|"
    r"(?<![A-Za-z])(?:edit|editing|captions?|subtitles?|trim|crop|colou?r[-\s]?grad(?:e|ing)|footage|existing)(?![A-Za-z])",
    re.IGNORECASE,
)
# (ii) a UI or web container with an embed/insert verb or a background video
_MOTION_UI_CONTAINER = re.compile(
    r"페이지|웹\s*사이트|랜딩|화면|컴포넌트|버튼|"
    r"(?<![A-Za-z])(?:pages?|websites?|landing|screens?|components?|buttons?)(?![A-Za-z])",
    re.IGNORECASE,
)
_MOTION_EMBED = re.compile(r"넣|삽입|(?<![A-Za-z])(?:embed\w*|insert\w*)(?![A-Za-z])", re.IGNORECASE)
_MOTION_BACKGROUND = re.compile(r"배경\s*영상|(?<![A-Za-z])background\s+videos?(?![A-Za-z])", re.IGNORECASE)
# (iii) an office deliverable other than a bare 발표, with an embed/insert verb
_MOTION_SLIDES = re.compile(r"발표\s*자료|슬라이드|피피티|덱|(?<![A-Za-z])(?:pptx?|slides?|decks?)(?![A-Za-z])", re.IGNORECASE)
# A slide count next to a slide noun ("덱 10장", "10-slide deck").
_SLIDE_COUNT = re.compile(
    r"\d+\s*장\s*(?:덱|슬라이드|피피티|발표)|(?:덱|슬라이드|피피티|발표\s*자료|발표)\s*\d+\s*장|"
    r"(?<![A-Za-z])\d+\s*-\s*slide\s+decks?(?![A-Za-z])|(?<![A-Za-z])\d+\s+slides?(?![A-Za-z])",
    re.IGNORECASE,
)
_MOTION_DOCS = re.compile(r"보고서|문서|(?<![A-Za-z])(?:reports?|documents?)(?![A-Za-z])", re.IGNORECASE)
# (iv) a text or image artifact about a video
_MOTION_ABOUT = re.compile(
    r"스크립트|대본|썸네일|요약|기획안|스토리보드|"
    r"(?<![A-Za-z])(?:scripts?|transcripts?|thumbnails?|summary|summari[sz]e|storyboards?)(?![A-Za-z])",
    re.IGNORECASE,
)


def motion_route(text: str) -> str | None:
    """Return the motion mode, the owner an exclusion names, or None."""
    value = str(text or "")
    videoish = _MOTION_COMPOUND.search(value) or _MOTION_VIDEO.search(value)
    if videoish:
        if _MOTION_EMBED.search(value) and (_MOTION_SLIDES.search(value) or _MOTION_DOCS.search(value)):
            return "lit-pptx" if _MOTION_SLIDES.search(value) else "lit-docx"
        if _MOTION_UI_CONTAINER.search(value) and (_MOTION_EMBED.search(value) or _MOTION_BACKGROUND.search(value)):
            return "frontend-ui-ux"
        if _MOTION_EDIT.search(value) or _MOTION_ABOUT.search(value):
            return None
        return MOTION_MODE if _MOTION_VERB.search(value) else None
    ui_surface = _MOTION_UI_CONTAINER.search(value) or _UI_INTENT_NOUN_RE.search(value) or _UI_INTENT_NOUN_KO_RE.search(value)
    if _MOTION_BARE.search(value) and ui_surface:
        return "frontend-ui-ux"
    return None


def detect_motion_video_intent(text: str) -> bool:
    return motion_route(text) == MOTION_MODE


_RUN_CONTEXT_TASK_PATTERN = re.compile(r"^task:\s*(?P<task>.+?)\s*$", re.MULTILINE)

_FENCED_CODE_RE = re.compile(r"(^|\n)(`{3,}|~{3,})[^\n]*\n.*?(?:\n\2(?=\n|$)|$)", re.DOTALL)
_INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
_INDENTED_CODE_LINE_RE = re.compile(r"(?m)^(?: {4,}|\t).*$")
_MODE_LEAD_RE = re.compile(r"^[\s:;,\-—–]+")


# A line that reports a `lit` prompt instead of typing one is not a request (backlog 9.192: test results such as
# `lit brainstorm names for a cafe -> [Image #7]` routed the whole message). Such a line starts with `lit` after a
# quote mark, after a list marker, or carries a result arrow. The first line of the message is the user's own
# request unless it is quoted; `lit` mid-sentence, or on a later plain line, still routes.
_QUOTED_LIT_LINE = re.compile(r"^[ \t]*(?:>[ \t]*)+lit(?:work)?\b", re.IGNORECASE)
_REPORTED_LIT_LINE = re.compile(
    r"^[ \t]*(?:[-*+]|\d{1,3}[.)])[ \t]+lit(?:work)?\b|^[ \t]*lit(?:work)?[ \t].*?(?:->|→|=>|⇒)", re.IGNORECASE
)
_LINE_BREAK = re.compile(r"(\r\n|\n|\r)")


def _without_reported_lit_lines(text: str, *, keep_offsets: bool) -> str:
    """The text with each reported `lit` line blanked: to spaces when offsets must hold, else emptied."""
    parts = _LINE_BREAK.split(text)
    lines = parts[0::2]
    first = next((index for index, line in enumerate(lines) if line.strip()), 0)
    for index, line in enumerate(lines):
        if _QUOTED_LIT_LINE.match(line) or (index > first and _REPORTED_LIT_LINE.match(line)):
            lines[index] = " " * len(line) if keep_offsets else ""
    parts[0::2] = lines
    return "".join(parts)


def strip_markdown_code(text: str, *, preserve_offsets: bool = False) -> str:
    """Remove markdown code spans/fences and reported `lit` lines before natural trigger parsing."""
    if preserve_offsets:
        masked = str(text or "")
        for pattern in (_FENCED_CODE_RE, _INDENTED_CODE_LINE_RE, _INLINE_CODE_RE):
            masked = pattern.sub(lambda match: re.sub(r"[^\n]", " ", match.group()), masked)
        return _without_reported_lit_lines(masked, keep_offsets=True)
    without_fences = _FENCED_CODE_RE.sub("\n", str(text or ""))
    without_indented = _INDENTED_CODE_LINE_RE.sub("", without_fences)
    return _without_reported_lit_lines(_INLINE_CODE_RE.sub(" ", without_indented), keep_offsets=False)


_PLAN_REVIEW_LEAD = re.compile(
    rf"^\s*(?:plan[ \t]+review|review-plan){LEAD_WORD_END}(?P<rest>.*)$|^\s*계획서?[을를]?[ \t]*리뷰\S*(?P<ko>.*)$",
    re.IGNORECASE | re.DOTALL,
)


def _after_mode_word(text: str, word: str) -> str | None:
    m = re.match(rf"^\s*{re.escape(word)}{LEAD_WORD_END}(?P<rest>.*)$", text, re.IGNORECASE | re.DOTALL)
    if not m:
        return None
    return m.group("rest").strip()


def _after_semantic_family_word(text: str, word: str) -> str | None:
    """Match family ids only at end-of-input or before real whitespace.

    Slash, backslash, dot, colon, and filename-style suffixes are data, not family
    invocations. The stricter rule is scoped to the three imported families so it
    does not change established punctuation handling for other LitHermes modes.
    """
    m = re.match(rf"^\s*{re.escape(word)}(?=$|\s)(?P<rest>.*)$", text, re.IGNORECASE | re.DOTALL)
    if not m:
        return None
    return m.group("rest").strip()


def _after_start_work(text: str) -> str | None:
    m = re.match(rf"^\s*start\s+work{LEAD_WORD_END}(?P<rest>.*)$", text, re.IGNORECASE | re.DOTALL)
    if not m:
        return None
    return m.group("rest").strip()


def _normalized_exact_phrase(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip()).lower()


def _first_sentence(text: str) -> str:
    # A stop ends a sentence only before whitespace or the end, so notes.md, v1.2 and example.com stay whole.
    return re.split(r"\n|[.!?](?=\s|$)", text, maxsplit=1)[0]


def _sentences(prose: str, limit: int = 8) -> list[str]:
    parts = [part.strip() for part in re.split(r"\n|[.!?](?=\s|$)", prose)]
    return [part for part in parts if part][:limit]


def bare_lit_modes(objective: str) -> list[str]:
    """Every content route a `lit <prompt>` matches, in the cascade's own priority order.

    The cascade below keeps first-match-wins for the one primary route; this list is what the
    skill plan offers as companions. Each sentence is read on its own, so "make a deck. Then draw
    the architecture diagram" names both, and the first sentence's match still comes first.
    """
    prose = re.sub(r"(?m)^\s*#{1,6}\s+.*$", "", objective).strip()
    found: list[str] = []
    for sentence in _sentences(prose):
        for mode in _content_modes(sentence):
            if mode not in found:
                found.append(mode)
    # The code-task check reads the whole prompt: the sentence that names the report rarely names the source file.
    if _code_task_without_word_file(prose):
        found = [mode for mode in found if mode != "lit-docx"]
    return found


_SLIDE_NOUN = r"발표자료|발표|슬라이드|피피티|(?:^|[^A-Za-z])(?:slides?|deck|presentation|pptx?)(?![A-Za-z])"
_DOCUMENT_NOUN = r"보고서|리포트|기획서|제안서|문서|워드|(?:^|[^A-Za-z])(?:report|docx?|word)(?![A-Za-z])"
# A bare "xlsx" stays out: it names input files ("results.xlsx") as often as a deliverable.
_SHEET_NOUN = r"엑셀|스프레드\s*시트|가계부|예산표|재무\s*모델|(?:^|[^A-Za-z])(?:spreadsheets?|workbooks?|excel(?:\s+(?:file|sheet|workbook))?)(?![A-Za-z])"
# "~하고 싶어", "~면 좋겠어" and "피피티로 표현" ask for a deliverable without a making verb.
_REQUEST_CUE = r"싶어|싶다|싶습니다|좋겠|표현|(?:^|[^A-Za-z])(?:want|need|would\s+like|i'd\s+like)(?![A-Za-z])"
_QUOTED = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”|「[^」\n]*」|『[^』\n]*』")
# A deliverable the user asks about ("만들 수 있어?") is a question, not a request.
_ASKED = re.compile(
    r"(?:수\s*있(?:어|어요|나|나요|을까|을까요|습니까|니)?|가능(?:해|할까|한가|하나요)?)\s*$"
    r"|\b(?:is\s+it\s+possible|are\s+you\s+able|do\s+you\s+support)\b",
    re.IGNORECASE,
)
# Refused ("not a deck", "PPT 말고") or already made ("이미 만든 발표자료"): the noun is context, not the ask.
_LEFT_BEFORE = re.compile(
    r"(?:이미\s*(?:만든|만들어\s*둔|작성한|있는)|만들어\s*둔|기존|"
    r"(?:^|[^A-Za-z])(?:no|not|without|instead\s+of|rather\s+than|already\s+(?:made|built|have|has|written)|existing))"
    r"(?:\s+(?:a|an|the|any|my|our))?(?:\s+[A-Za-z]+)?\s*$",
    re.IGNORECASE,
)
_LEFT_AFTER = re.compile(r"^\s*(?:은|는|이|가|을|를|도)?\s*(?:말고|빼고|없이|필요\s*없|제외)")
# A code task names source files, calls, a test command or a bug number. There "the report" is program output
# ("fix the report generator in src/report.mjs", "bug #12 where the monthly report total is wrong"), so a Word
# document needs its own format word before lit-docx may join (backlog 9.169).
_CODE_TASK = re.compile(
    # The file-name branch starts only at a token start and spans at most 200 characters: linear on a pasted blob.
    r"(?<![\w./-])[\w./-]{1,200}\.(?:m?[jt]sx?|cjs|py|go|rs|java|rb|php|c|cc|cpp|h|hpp|cs|kt|swift|sh|sql)\b|\b[a-z_]\w*\([^()\n]{0,40}\)"
    r"|\bnpm\s+(?:test|run)\b|\bpytest\b|\b(?:regression|unit)\s+tests?\b|\bbug\s*#\d+",
    re.IGNORECASE,
)
_EXPLICIT_WORD_FILE = re.compile(r"\bword\s+(?:document|file|doc)\b|워드\s?(?:파일|문서|로)|\bdocx\b", re.IGNORECASE)


def _code_task_without_word_file(text: str) -> bool:
    return bool(_CODE_TASK.search(text)) and not _EXPLICIT_WORD_FILE.search(text)


def _wanted(pattern: str, text: str) -> re.Match[str] | None:
    """The first match of a deliverable noun that is not refused or already made."""
    for match in re.finditer(pattern, text, re.IGNORECASE):
        before = text[max(0, match.start() - 32):match.start() + (1 if match.group(0)[:1].isspace() else 0)]
        if _LEFT_BEFORE.search(before) or _LEFT_AFTER.match(text[match.end():match.end() + 12]):
            continue
        return match
    return None


def _deliverable_nouns(text: str) -> tuple[str, re.Match[str] | None, re.Match[str] | None]:
    """The sentence without quoted spans, and its wanted slide and document nouns (none for a question)."""
    plain = _QUOTED.sub(" ", text)
    if _ASKED.search(plain):
        return plain, None, None
    return plain, _wanted(_SLIDE_NOUN, plain), _wanted(_DOCUMENT_NOUN, plain)


def _content_modes(first: str) -> list[str]:
    found: list[str] = []
    first, slide, document = _deliverable_nouns(first)
    authoring = re.search(
        r"만들|작성|써\s*줘|써줘|제작|생성|정리|(?:^|[^A-Za-z])(?:make|create|write|draft|prepare|build|produce|generate)(?![A-Za-z])|"
        + _REQUEST_CUE,
        first, re.IGNORECASE,
    )
    if detect_schematic_intent(first):
        found.append(SCHEMATIC_MODE)
    motion = motion_route(first)
    if motion is not None:
        found.append(motion)
    if _SLIDE_COUNT.search(first) or (authoring and slide):
        found.append("lit-pptx")
    if authoring and document:
        found.append("lit-docx")
    if authoring and not _ASKED.search(first) and _wanted(_SHEET_NOUN, first):
        found.append("lit-xlsx")
    english = re.match(
        r"^(?:(?:please|can you|could you|then|and|also)\s+)?(?:draw|create|make|design|render|generate)\s+"
        r"(?P<lead>.{0,120}?)\b(?:diagram|flowchart|flow chart)\b(?P<tail>.*)",
        first, re.IGNORECASE,
    )
    if english and not re.search(
        r"\b(?:app|page|dashboard|widget|editor|parser|component|tool|api|test)s?\b",
        english.group("lead") + " " + english.group("tail"), re.IGNORECASE,
    ):
        found.append("lit-diagram-drawer")
    elif re.search(r"(?:다이어그램|흐름도|구성도).{0,60}(?:그려|그리|만들|생성|작성)", first) and not re.search(
        r"편집기|파서|위젯|대시보드|테스트", first
    ):
        found.append("lit-diagram-drawer")
    if detect_ui_mode(first) is not None:
        found.append("frontend-ui-ux")
    if _rule_fired(first, _SUGGESTION_RULES[:1]):
        found.append("lit-scientific-visualization")
    return list(dict.fromkeys(found))


def _bare_lit_mode(objective: str) -> str:
    prose = re.sub(r"(?m)^\s*#{1,6}\s+.*$", "", objective).strip()
    first, slide, document = _deliverable_nouns(_first_sentence(prose))
    authoring = re.search(r"만들|작성|써\s*줘|써줘|제작|생성|정리|(?:^|[^A-Za-z])(?:make|create|write|draft|prepare|build|produce|generate)(?![A-Za-z])", first, re.IGNORECASE)
    # A drawing of real equipment is decided before motion and office, with the
    # owner exclusions inside detect_schematic_intent, so "P&ID 그려줘" is a
    # drawing while "P&ID 설명 보고서 작성" stays a document.
    if detect_schematic_intent(first):
        return SCHEMATIC_MODE
    # The motion check runs before the office and UI checks (MO-C-18), so a
    # video noun beside a bare 발표 or 타이포그래피 still reaches motion.
    motion = motion_route(first)
    if motion is not None:
        return motion
    # A slide count beside a slide noun is deck intent even without a making
    # verb ("신규 서비스 투자 피칭 덱 10장, 네오 브루탈리즘 스타일로"). A bare
    # photo count ("사진 10장 보정") names no slide noun and stays out.
    if _SLIDE_COUNT.search(first):
        return "lit-pptx"
    if authoring and slide:
        return "lit-pptx"
    if authoring and document and not _code_task_without_word_file(prose):
        return "lit-docx"
    if authoring and not _ASKED.search(first) and _wanted(_SHEET_NOUN, first):
        return "lit-xlsx"
    english = re.match(
        r"^(?:(?:please|can you|could you)\s+)?(?:draw|create|make|design|render|generate)\s+"
        r"(?P<lead>.{0,120}?)\b(?:diagram|flowchart|flow chart)\b(?P<tail>.*)",
        first, re.IGNORECASE,
    )
    if english and not re.search(
        r"\b(?:app|page|dashboard|widget|editor|parser|component|tool|api|test)s?\b",
        english.group("lead") + " " + english.group("tail"), re.IGNORECASE,
    ):
        return "lit-diagram-drawer"
    if re.search(r"(?:다이어그램|흐름도|구성도).{0,60}(?:그려|그리|만들|생성|작성)", first):
        if not re.search(r"편집기|파서|위젯|대시보드|테스트", first):
            return "lit-diagram-drawer"
    if detect_ui_mode(first) is not None:
        return "frontend-ui-ux"
    return "litwork"


def detect_lit_mode(message: str) -> NaturalLitRoute | None:
    """Route a natural-language LitHermes activation to a native mode.

    The parser intentionally ignores code spans/fences and only treats standalone
    `lit`/`litwork` tokens as activations. A token embedded in `/lit`,
    `/tmp/lit.sock`, `split`, `lit-review`, or `lit_loop` is ignored; path-like
    slash tokens elsewhere remain ordinary task text.
    """
    visible = strip_markdown_code(message, preserve_offsets=True)
    renamed = _renamed_skill_route(visible, visible, message)
    if renamed is not None:
        return renamed
    for word, mode in (
        ("lit-plan", "lit-plan"),
        ("review-plan", "review-work"),
        ("review-work", "review-work"),
        ("litgoal", "litgoal"),
        ("lit-loop", "litwork"),
    ):
        rest = _after_mode_word(visible, word)
        if rest is not None:
            if word == "review-plan":
                rest = f"plan {rest}"
            return NaturalLitRoute(mode=mode, objective=_clamp_task(rest), visible_message=visible)
    start_rest = _after_mode_word(visible, "start-work")
    if start_rest is not None:
        block = (
            "BLOCKED: bare `start-work` cannot switch Hermes into the native execution "
            "command from the pre-LLM hook. Invoke `/start-work <approved-plan>` explicitly "
            "after `/lit-plan` has produced an approved plan. No run state was created."
        )
        return NaturalLitRoute(
            mode="start-work",
            objective=_clamp_task(start_rest),
            visible_message=visible,
            blocked=True,
            block_message=block,
        )
    trailing_lit = re.fullmatch(
        r"(?s)(?P<objective>.+?)\r?\n[ \t]*\r?\n[ \t]*lit[ \t]*(?:\r?\n)?[ \t]*",
        visible,
        re.IGNORECASE,
    )
    if trailing_lit is not None:
        return NaturalLitRoute(
            mode=_bare_lit_mode(trailing_lit.group("objective")),
            objective=_clamp_task(trailing_lit.group("objective")),
            visible_message=visible,
        )
    for word, mode in _BARE_SKILL_PREFIXES:
        matcher = _after_semantic_family_word if mode in _SEMANTIC_FAMILY_MODES else _after_mode_word
        rest = matcher(visible, word)
        if rest is not None:
            return NaturalLitRoute(mode=mode, objective=_clamp_task(rest), visible_message=visible)

    mentions = _product_mentions(visible)
    for match in LIT_PATTERN.finditer(visible):
        if match.start() in mentions:
            continue
        token = match.group(0).lower()
        lead = _MODE_LEAD_RE.match(visible[match.end():])
        after_offset = match.end() + (lead.end() if lead else 0)
        after = visible[after_offset:].strip()
        nonleading_family_example = visible[:match.start()].strip() and any(
            re.match(rf"^\s*{re.escape(family)}(?![\w-])", after, re.IGNORECASE)
            for family in _SEMANTIC_FAMILY_MODES
        )
        if nonleading_family_example:
            continue
        before = visible[:match.start()].strip()
        # A run word at the end ("fix the redirect litwork", "... lit loop") names the words before it.
        if token == "litwork":
            return NaturalLitRoute(mode="litwork", objective=_clamp_task(after or before), visible_message=visible)
        if before and re.fullmatch(r"loop", after, re.IGNORECASE):
            return NaturalLitRoute(mode="litwork", objective=_clamp_task(before), visible_message=visible)

        renamed = _renamed_skill_route(after, visible, message, after_offset)
        if renamed is not None:
            return renamed

        if _normalized_exact_phrase(after) in KOREAN_PROSE_NATURAL_PHRASES:
            return NaturalLitRoute(mode="korean-prose-cleanup", visible_message=visible)

        for word, mode in (
            ("litresearch", "litresearch"),
        ):
            matcher = _after_semantic_family_word if mode in _SEMANTIC_FAMILY_MODES else _after_mode_word
            rest = matcher(after, word)
            if rest is not None:
                return NaturalLitRoute(mode=mode, objective=_clamp_task(rest), visible_message=visible)

        for word in ("workflow", "ultracode", "kanban"):
            rest = _after_mode_word(after, word)
            if rest is not None:
                return NaturalLitRoute(mode="durable-workflow", objective=_clamp_task(rest), visible_message=visible)

        team_rest = _after_mode_word(after, "team")
        if team_rest is not None:
            mode_rest = _after_mode_word(team_rest, "mode")
            objective = mode_rest if mode_rest is not None else team_rest
            return NaturalLitRoute(mode="kanban-team", objective=_clamp_task(objective), visible_message=visible)

        start_rest = _after_start_work(after)
        if start_rest is not None:
            block = (
                "BLOCKED: natural-language `lit start work` cannot switch Hermes into the "
                "native execution command. Invoke `/start-work <approved-plan>` explicitly "
                "after `/lit-plan` has produced an approved plan. No run state was created."
            )
            return NaturalLitRoute(
                mode="start-work",
                objective=_clamp_task(start_rest),
                visible_message=visible,
                blocked=True,
                block_message=block,
            )

        # Hijack words sit ahead of plan/review/research: "lit hijack this plan"
        # ports a plan, it does not plan.
        for word in ("lit-hijack", "hijack", "hijacking", "하이재킹", "하이잭"):
            rest = _after_mode_word(after, word)
            if rest is not None:
                return NaturalLitRoute(mode="lit-hijack", objective=_clamp_task(rest), visible_message=visible)
        # ADHD words sit ahead of plan/review/research the same way: "lit adhd
        # this plan" is a brief over the plan, it does not plan.
        for word in ("lit-adhd", "lit-rewind", "adhd", "rewind"):
            rest = _after_mode_word(after, word)
            if rest is not None:
                return NaturalLitRoute(mode="lit-adhd", objective=_clamp_task(rest), visible_message=visible)
        # "lit plan review <plan>" reviews the plan; without `review` right after it, `plan` plans.
        plan_review = _PLAN_REVIEW_LEAD.match(after)
        if plan_review is not None:
            rest = (plan_review.group("rest") or plan_review.group("ko") or "").strip()
            return NaturalLitRoute(mode="review-work", objective=_clamp_task(f"plan {rest}"), visible_message=visible)
        for word, mode in (
            ("plan", "lit-plan"),
            ("review", "review-work"),
            ("research", "litresearch"),
            ("goal", "litgoal"),
            *(item for item in _LIT_SKILL_SUFFIXES if item[0] != "design"),
        ):
            # `crucible.test.ts` and `crucible/` are a file and a folder, not the route.
            if word == "crucible" and re.match(r"\s*crucible(?:\.\w|[/\\])", after, re.IGNORECASE):
                continue
            matcher = _after_semantic_family_word if mode in _SEMANTIC_FAMILY_MODES else _after_mode_word
            rest = matcher(after, word)
            if rest is not None:
                return NaturalLitRoute(mode=mode, objective=_clamp_task(rest), visible_message=visible)

        # After the named routes and before the motion and `design` checks: a
        # cutaway or P&ID asked for as a film or a design stays a drawing.
        if detect_schematic_intent(_first_sentence(after)):
            return NaturalLitRoute(mode=SCHEMATIC_MODE, objective=_clamp_task(after), visible_message=visible)
        # After the named routes and before `design` (which names the UI skill):
        # "lit design a lyric video" is a film request (MO-C-18).
        if detect_motion_video_intent(_first_sentence(after)):
            return NaturalLitRoute(mode=MOTION_MODE, objective=_clamp_task(after), visible_message=visible)
        rest = _after_mode_word(after, "design")
        if rest is not None:
            return NaturalLitRoute(mode="frontend-ui-ux", objective=_clamp_task(rest), visible_message=visible)
        objective = after or before
        return NaturalLitRoute(mode=_bare_lit_mode(objective), objective=_clamp_task(objective), visible_message=visible)

    # A request that ends with `lit-loop` is a run of the words before it, the same as a leading one.
    # Only reached when no `lit`/`litwork` token routed above; a question about lit-loop ends elsewhere.
    trailing_loop = re.fullmatch(r"(?s)(?P<objective>.*?\S)[ \t]+lit-loop[ \t]*(?:\r?\n)?\s*", visible, re.IGNORECASE)
    if trailing_loop is not None:
        return NaturalLitRoute(
            mode="litwork", objective=_clamp_task(trailing_loop.group("objective")), visible_message=visible
        )

    # Lowest precedence, deliberately: an explicit `lit` token or a named skill
    # always wins. Only when nothing else matched does the UI intent conjunction
    # get a say.
    if detect_ui_wording(visible) is not None:
        return NaturalLitRoute(
            mode="frontend-ui-ux", objective=_clamp_task(visible), visible_message=visible, wording_only=True
        )
    # Placed AFTER the UI conjunction deliberately. The two term sets are
    # disjoint in practice, but on a sentence that satisfied both, the shipped
    # and tested UI route should keep precedence rather than change behaviour.
    if detect_structural_intent(visible):
        return NaturalLitRoute(
            mode="structural-search", objective=_clamp_task(visible), visible_message=visible
        )
    return None

def _extract_run_context_task(message: str) -> str:
    m = _RUN_CONTEXT_TASK_PATTERN.search(message)
    return _clamp_task(m.group("task")) if m else ""


# Slash-command handlers embed this legacy marker in their agent message so
# pre_llm_call can recognize the self-contained objective envelope and avoid
# duplicate routing. It is never converted into native /goal mutation: native
# state is user-managed and unobserved, while durable goal_* state is authoritative.
_BIND_GOAL_PATTERN = re.compile(
    r"<lithermes-bind-goal>(?P<obj>.+?)</lithermes-bind-goal>", re.DOTALL
)


def _extract_bind_goal(message: str) -> str:
    m = _BIND_GOAL_PATTERN.search(message)
    return _clamp_task(m.group("obj")) if m else ""


def bind_goal_marker(objective: str) -> str:
    """Render the legacy objective marker recognized without native mutation."""
    objective = _clamp_task(objective)
    return f"<lithermes-bind-goal>{objective}</lithermes-bind-goal>" if objective else ""
