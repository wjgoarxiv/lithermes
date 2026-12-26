"""Is the whole prompt a question about where this session stands, or what the user has to do?

"현재 상황은?", "내가 뭐하면 돼?", "What's next?". The prompt is cut into sentences, and each one must be made of the
parts below and nothing else, with at least one question among them. One word left over ("현재 상황 표를 README에
넣어줘") makes it a task. The raw prompt is read on purpose: a quote mark, a backtick or a host tag is left over too.

The status words after `lit` (`now`, `adhd`, `rewind`, `어디까지` and the rest) are read here as well, all by one matcher.
"""

from __future__ import annotations

import re
import unicodedata
from typing import NamedTuple

MAX_LENGTH = 160

_NOW = r"(?:지금|현재|이제)(?:은|는)?"
_LEAD = rf"(?:(?:{_NOW}|(?:그\s*)?다음(?:에는|은|에|엔)?|내가|나는|난|제가|저는|전|그러면|그럼)\s*)*"
_STATE = r"(?:(?:진행\s*중인\s*)?(?:(?:진행|작업|진척)\s*)?(?:상황|현황|상태)|진행\s*(?:률|율|도)|진척도)"
# Longer endings first: an alternation takes the first branch that fits.
_MUST = r"(?:하면\s*(?:돼|되|될|됩|됨)|해야\s*(?:돼|되|될|됩|됨|해|하|할|함|합))"
_ASKING = r"(?:는\s*(?:건가요?|거야|거니|지)|는가|니까|까요?|나요?|려나|요|니|냐|닝|지|죠)?"
_IS_THERE = r"(?:\s*(?:뭔가요|무엇인가요|뭐예요|뭐야|뭐지|뭐니|있나요?|있어|있지|없나요?|없어|없지))?"

# These words alone ask.
_QUESTIONS = (
    rf"(?:{_NOW}\s*|현\s*)?(?:전체(?:적인)?\s*)?{_STATE}(?:은|는|이|을|를)?"
    r"(?:\s*(?:어때|어떤가요?|어떻게\s*(?:돼|되나요?|됐어)|뭐야))?",
    rf"(?:{_NOW}\s*)?(?:어떤|무슨)\s*(?:상황|상태)(?:이야|이지|이에요|인가요?|이니)?",
    rf"{_LEAD}(?:뭐를?|머|뭘|무엇을|무얼)\s*{_MUST}{_ASKING}(?:\s*{_LEAD})?",
    r"(?:(?:how|what)(?:'s| is) |(?:show|give|tell|check) (?:me )?)?(?:the |our )?(?:(?:current|overall|latest) )?"
    r"(?:progress status|status|progress)(?: (?:update|now|so far))?",
    r"how(?:'s| is) it (?:going|now|looking)(?: now)?",
    r"where (?:are we|do we stand)(?: now)?",
    r"eta",
    r"what (?:should|can|must) i do(?: (?:now|next))?",
    r"what do i (?:need|have) to do(?: (?:now|next))?",
    r"what(?:'s| is) (?:next|left|remaining)(?: (?:now|to do))?",
)
# These are also a statement or a command ("기다려", "지금은"), so they need a question mark or a "tell me".
_MAYBE = (
    r"(?:지금은|현재는)",
    rf"(?:{_NOW}\s*)?어디까지\s*(?:진행\s*)?(?:됐|되었|왔)(?:어요?|나요?|니|지|습니까)",
    r"아직(?:도)?\s*(?:작업|진행|실행)\s*중(?:이야|인가요?|이에요|이니)?",
    r"(?:앞으로\s*)?얼마나\s*(?:더\s*)?(?:남았|걸려|걸릴까|걸리)(?:어요?|나요?|니|지|요|죠)?",
    r"언제\s*(?:쯤\s*)?(?:다\s*)?끝(?:나|날까)(?:요|나요|니)?",
    rf"{_LEAD}(?:해야\s*(?:할|하는|될|되는)|할)\s*(?:것|거|게|일)(?:은|이|는)?{_IS_THERE}",
    rf"{_LEAD}(?:그냥\s*)?(?:기다리면\s*(?:돼|되|될|됩){_ASKING}|기다릴까요?|기다려(?:야\s*(?:해|돼|하나|되나)요?)?)",
    rf"{_LEAD}남은\s*(?:할\s*일|작업|일|것|거|건|게|단계)(?:은|이|는)?{_IS_THERE}",
    r"how (?:much|long) (?:more|longer|(?:more )?time (?:is )?left|is left)",
    r"when (?:will|does) (?:it|this) (?:be (?:done|finished)|finish|end)",
    r"(?:should|do) i (?:just )?(?:(?:need|have) to )?wait",
)
_TELL = r"(?:좀\s*)?(?:알려|보여|말해|설명해|요약해|정리해)\s*(?:줘요?|주세요|줄래요?|봐)|(?:inform|tell|show) me"
_TO = r"(?:\s*(?:으로|로))?"
# How to answer: language, form and politeness.
_FORMS = (
    _TELL,
    r"(?:(?:아주|더|좀)\s*)?(?:(?:알기|이해하기|보기)\s*쉽게|쉽게|간단히|간단하게|간략히|간략하게|짧게|자세히|자세하게|한눈에)",
    r"(?:한국말|한국어|한글|영어|우리말)(?:로)?",
    rf"(?:in )?(?:ko-kr|en-us|korean|english){_TO}",
    rf"eli5{_TO}",
    rf"(?:in )?(?:an? )?ascii(?:\s*(?:형태|형식|그림|도표|format|art|chart))?{_TO}",
    r"(?:표|그림|도표)로",
    r"(?:with )?(?:progress|gauge) ?bar(?:\s*(?:으로|로|expression))?",
    r"please|plz|briefly|simply|좀|그럼|혹시|다시",
)

_PARTS = [
    (re.compile(pattern), kind)
    for kind, patterns in (("asks", _QUESTIONS), ("maybe", _MAYBE), ("form", _FORMS))
    for pattern in patterns
]
_TELLS = re.compile(_TELL)
_SENTENCE = re.compile(r"([^?？!.,…~\n\r]+)([?？!.,…~\n\r ]*)")
_LATIN = re.compile(r"[a-z0-9]{2}")
# Every status word. They are names of one thing, so nothing after this line knows which one was typed.
_STATUS_WORD = re.compile(
    r"\s*(?:\$?lit\s+(?:(?:lit-)?(?:now|adhd|rewind)|(?:지금|현황)(?:은|는)?"
    r"|어디까지(?:야|\s*(?:진행\s*)?(?:했|됐|되었|왔)(?:어요?|나요?|니|지|더라|습니까)?)?)"
    r"|\$?lit-(?:now|adhd|rewind))(?=[\s?？!.,…~]|$)(?!\.[a-z0-9_])(.*)",
    re.IGNORECASE | re.DOTALL,
)
_END = r"(?=[\s?？!.,…~]|$)"
_CARD_OPTION = re.compile(rf"(?:^|(?<=\s))--(?:here|since\s+[1-9]\d{{0,3}}[dhm]|max\s+\d{{1,2}}){_END}", re.IGNORECASE)
_DETAIL = re.compile(
    rf"(?:^|(?<=\s))(?:--detail|(?:in |with )?details?|per[ -]session|자세히|자세하게|상세(?:히|하게)?|세션별(?:로)?){_END}",
    re.IGNORECASE,
)
_LANGUAGE_OPTION = re.compile(rf"(?:^|(?<=\s))--(?:lang\s+)?(?:en|ko){_END}", re.IGNORECASE)
_ENGLISH = re.compile(r"--(?:lang\s+)?en\b|\benglish\b|\ben-us\b|영어", re.IGNORECASE)
_KOREAN = re.compile(r"--(?:lang\s+)?ko\b|\bkorean\b|\bko-kr\b|[ㄱ-ㅎ가-힣]", re.IGNORECASE)


def _kinds(words: str) -> list[str] | None:
    """The kind of each part of one sentence, the longest fit at each place; None when a word is left over."""
    kinds: list[str] = []
    at = 0
    while at < len(words):
        if words[at] == " ":
            at += 1
            continue
        end, kind = at, ""
        for pattern, name in _PARTS:
            found = pattern.match(words, at)
            stop = at + len(found.group().rstrip()) if found else at
            # "eta" is no part of "etaoin".
            if stop > end and not _LATIN.fullmatch(words[stop - 1:stop + 1]):
                end, kind = stop, name
        if not kind:
            return None
        kinds.append(kind)
        at = end
    return kinds


def _read(text: str) -> list[tuple[list[str], bool]] | None:
    """(kinds, asked) per sentence, or None when any sentence holds something else."""
    plain = re.sub(r"[ \t]+", " ", unicodedata.normalize("NFC", text).lower().replace("’", "'"))
    sentences = []
    for words, end in _SENTENCE.findall(plain):
        words = words.strip()
        if not words:
            continue
        kinds = _kinds(words)
        if kinds is None:
            return None
        sentences.append((kinds, "?" in end or "？" in end or bool(_TELLS.search(words))))
    return sentences


def is_status_question(prompt: object) -> bool:
    """The whole prompt, typed without ``lit``, asks where things stand or what the user has to do."""
    if not isinstance(prompt, str) or len(prompt) > MAX_LENGTH:
        return False
    sentences = _read(prompt)
    if not sentences or any("maybe" in kinds and not asked for kinds, asked in sentences):
        return False
    return any(set(kinds) != {"form"} for kinds, _ in sentences)


class StatusView(NamedTuple):
    """What the words after a status word ask for."""

    detail: bool = False
    options: tuple[str, ...] = ()  # the card's own options, checked, ready for the collector


def read_view(words: str) -> StatusView | None:
    """The view these words ask for; None when anything is left besides options, detail, language, form or the question."""
    options = tuple(" ".join(found.split()).lower() for found in _CARD_OPTION.findall(words))
    rest, details = _DETAIL.subn(" ", _LANGUAGE_OPTION.sub(" ", _CARD_OPTION.sub(" ", words)))
    return None if _read(rest) is None else StatusView(bool(details), options)


def status_view(prompt: object) -> StatusView | None:
    """The view of a whole prompt that is a status word and nothing but such words after it; None for any other prompt."""
    if not isinstance(prompt, str) or len(prompt) > MAX_LENGTH:
        return None
    word = _STATUS_WORD.fullmatch(prompt)
    return read_view(word.group(1)) if word else None


def language(words: str) -> str:
    """``en`` or ``ko`` when these words show the language to answer in, else "" (a bare `lit now`, an option)."""
    if _ENGLISH.search(words):
        return "en"
    if _KOREAN.search(words):
        return "ko"
    word = _STATUS_WORD.fullmatch(words)
    rest = _DETAIL.sub(" ", _CARD_OPTION.sub(" ", word.group(1) if word else words))
    asked = any(set(kinds) != {"form"} for kinds, _ in _read(rest) or ())
    return "en" if asked else ""
