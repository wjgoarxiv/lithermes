from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlsplit


_KEY_VALUE_RE = re.compile(
    r"(?i)(?<![A-Z0-9_.-])("
    r"[\"']?[A-Z0-9_.-]*(?:api[_-]?key|access[_-]?token|secret[_-]?access[_-]?key|private[_-]?key|database[_-]?url|authorization|password|token|secret)[A-Z0-9_.-]*[\"']?"
    r"\s*[=:]\s*(?:(?:basic|bearer|token)\s+)?[\"']?)([^\s,;\"'}]+)([\"']?)"
)
_SENSITIVE_KEY_FRAGMENTS = (
    "apikey",
    "accesskey",
    "accesstoken",
    "secretaccesskey",
    "privatekey",
    "databaseurl",
    "authorization",
    "password",
    "token",
    "secret",
)

_URI_PATTERN = re.compile(r"(?i)(?<![A-Z0-9])((?:[A-Z][A-Z0-9+.-]*:)?//[^\s<>\"']+)")

_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"(?im)(?<![A-Z0-9_.-])((?:proxy-)?authorization)\s*:[ \t]*([^\r\n]*\S[^\r\n]*)"
        ),
        r"\1: [REDACTED_SECRET]",
    ),
    (
        re.compile(r"(?i)\b(?:basic|bearer)\s+[A-Za-z0-9+/=_-]{8,}\b"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(
            r"-----BEGIN(?: [A-Z0-9]+)* PRIVATE KEY(?: BLOCK)?-----"
            r"[\s\S]*?"
            r"(?:-----END(?: [A-Z0-9]+)* PRIVATE KEY(?: BLOCK)?-----|$)",
            re.IGNORECASE,
        ),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"\b(sk-[A-Za-z0-9_-]{8,})\b"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"\b((?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{8,})\b"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"(?i)\bgithub_pat_[A-Za-z0-9_]{16,}\b"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"\b(?:AKIA|ASIA|AIDA)[0-9A-Z]{12,}\b"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"\b(?:xox[baprs]|xapp)-[A-Za-z0-9-]{8,}\b"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"\bnpm_[A-Za-z0-9_-]{8,}\b"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"(?i)\bwhsec_[A-Za-z0-9]{16,}\b"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"(?i)\b[A-Za-z][A-Za-z0-9+.-]*://[^/\s:@]+:[^@\s]+@[^ \t\r\n]+"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"\bhf_[A-Za-z0-9_-]{20,}\b"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}\b"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"\bglpat-[A-Za-z0-9_-]{8,}\b"),
        "[REDACTED_SECRET]",
    ),
    (
        re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b"),
        "[REDACTED_SECRET]",
    ),
)


def _redact_key_value(match: re.Match[str]) -> str:
    key = match.group(1)
    normalized = re.sub(r"[^a-z0-9]", "", key.lower())
    if any(fragment in normalized for fragment in _SENSITIVE_KEY_FRAGMENTS):
        return f"{key}[REDACTED_SECRET]{match.group(3)}"
    return match.group(0)


def _redact_uri_userinfo(match: re.Match[str]) -> str:
    candidate = match.group(1)
    try:
        parsed = urlsplit(candidate)
    except ValueError:
        if "@" in candidate:
            return "[REDACTED_SECRET]"
        return candidate
    if "@" in parsed.netloc:
        return "[REDACTED_SECRET]"
    return candidate


def redact_text(value: str) -> str:
    """Best-effort redaction before user text is persisted or re-injected.

    This is intentionally conservative and local: it catches common bearer-token,
    key/value, OpenAI-style, GitHub-style, and AWS-style secrets without trying to
    classify every high-entropy string as a secret.
    """
    text = str(value or "")
    for pattern, replacement in _SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    text = _KEY_VALUE_RE.sub(_redact_key_value, text)
    text = _URI_PATTERN.sub(_redact_uri_userinfo, text)
    return text


# Command lines carry secrets as separate words, which the key=value rules above miss.
_COMMAND_FLAG_VALUE = re.compile(
    r"(?i)(?<!\S)(-u|--user|--pass(?:word|wd)?|--token|--secret|--api[-_]?key|--auth(?:-token)?|--access[-_]token|--client[-_]secret)"
    r"(\s+|=)(['\"]?)[^\s'\"]+\3"
)
_COMMAND_ATTACHED_PASSWORD = re.compile(r"(?<!\S)-p(?=\S)[^\s'\"]+")
_PASSWORD_P_TOOLS = re.compile(r"(?i)(?<![\w.-])(?:mysql\w*|mariadb\w*)(?![\w.-])")
_HEADER_WITH_SPACE = re.compile(
    r"(?i)\b((?:proxy-)?authorization|x-api-key|api-key|private-token|x-auth-token)\b[\s:=]+(?:(?:basic|bearer|token)\s+)?[^\s'\"]+"
)
_SECRET_QUERY = re.compile(
    r"(?i)([?&;][a-z0-9_.-]*(?:token|key|secret|pass(?:word|wd)?|pwd|auth|sig(?:nature)?|credential|session)[a-z0-9_.-]*=)[^&#\s'\"]+"
)


def redact_command(value: str) -> str:
    """``redact_text`` plus the shapes a shell command uses: `-u user:pass`, `--password x`,
    `mysql -pX`, a header given with a space, and secret-named query parameters."""
    text = redact_text(value)
    text = _COMMAND_FLAG_VALUE.sub(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED_SECRET]", text)
    if _PASSWORD_P_TOOLS.search(text):
        text = _COMMAND_ATTACHED_PASSWORD.sub("-p[REDACTED_SECRET]", text)
    text = _HEADER_WITH_SPACE.sub(lambda m: f"{m.group(1)} [REDACTED_SECRET]", text)
    return _SECRET_QUERY.sub(lambda m: f"{m.group(1)}[REDACTED_SECRET]", text)


def redact_obj(value: Any) -> Any:
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, list):
        return [redact_obj(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_obj(item) for item in value)
    if isinstance(value, dict):
        return {key: redact_obj(item) for key, item in value.items()}
    return value
