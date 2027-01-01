"""``hermes lithermes public-read <url>`` and the ``lithermes_public_read`` tool: read a public page with a verdict.

A page passes only when it answers 200 with real text. A login wall, a password form, a bot challenge, a missing
page, a rate limit or an error body is a STOP verdict, never passed off as the source's content:

    PUBLIC_READ_PASS: <final url>        then an optional ``# <title>`` and the page text
    PUBLIC_READ_STOP: <status> <reason>  then one message line (statuses: auth-required, not-found,
                                         rate-limited, blocked, fetch-error, invalid-input)

Exit 0 pass, 64 bad input, 2 stop. The request sends no cookie and no credential, follows at most five http(s)
redirects, refuses loopback, private, link-local and reserved addresses at every hop, and reads at most 2 MB. The
connection goes through Hermes' own safe client, which dials the very address it checked.
litresearch uses this reader for public sources.
"""

from __future__ import annotations

import html
import ipaddress
import json
import re
import socket
import urllib.parse
from typing import Any, Callable

MAX_BYTES = 2 * 1024 * 1024
MAX_TEXT = 20000
MAX_REDIRECTS = 5
TIMEOUT = 15
TOOL_NAME = "lithermes_public_read"
_CHALLENGE = re.compile(r"cf-chl|just a moment\.\.\.|captcha|verify you are (?:a )?human|attention required", re.I)
_PASSWORD = re.compile(r"<input[^>]+type\s*=\s*['\"]?password", re.I)
_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
_DROP = re.compile(r"<(script|style|noscript|template)[^>]*>.*?</\1>", re.I | re.S)
_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"[ \t\r\f\v]+")
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


class Stop(Exception):
    def __init__(self, status: str, reason: str, message: str):
        super().__init__(message)
        self.status, self.reason, self.message = status, reason, message


def request_headers() -> dict[str, str]:
    return {"User-Agent": "lithermes-public-read", "Accept": "text/html, text/plain;q=0.9, */*;q=0.5"}


def _blocked_ip(text: str) -> bool:
    try:
        address = ipaddress.ip_address(text.split("%", 1)[0])
    except ValueError:
        return False
    return not address.is_global or address.is_multicast


def check_url(url: str) -> urllib.parse.SplitResult:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise Stop("invalid-input", "scheme", "Only public http(s) URLs are read.")
    if parts.username or parts.password:
        raise Stop("invalid-input", "credentials", "A URL with a user name or password is not read.")
    host = parts.hostname.lower().rstrip(".")
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal")) or _blocked_ip(host):
        raise Stop("blocked", "private-address", "Loopback, private and local addresses are not read.")
    return parts


def _resolve_check(host: str) -> None:
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError as exc:
        raise Stop("fetch-error", "dns", f"The host did not resolve ({type(exc).__name__}).") from exc
    if any(_blocked_ip(info[4][0]) for info in infos):
        raise Stop("blocked", "private-address", "The host resolves to a private or local address.")


def _fetch(url: str) -> dict[str, Any]:
    """One guarded GET with manual redirects; the response is a plain dict."""
    try:
        import httpx
        from tools.url_safety import SSRFConnectionBlocked, create_ssrf_safe_client
    except ImportError as exc:
        raise Stop("fetch-error", "host", "This Hermes has no safe web client, so nothing was read.") from exc
    with create_ssrf_safe_client(timeout=TIMEOUT, follow_redirects=False, headers=request_headers()) as client:
        for _ in range(MAX_REDIRECTS + 1):
            parts = check_url(url)
            _resolve_check(parts.hostname or "")
            try:
                with client.stream("GET", url) as response:
                    headers = {key.lower(): value for key, value in response.headers.items()}
                    if response.status_code in (301, 302, 303, 307, 308) and headers.get("location"):
                        url = urllib.parse.urljoin(url, headers["location"])
                        client.cookies.clear()
                        continue
                    body = b""
                    for chunk in response.iter_bytes():
                        body += chunk
                        if len(body) >= MAX_BYTES:
                            break
                    return {"status": response.status_code, "url": url, "headers": headers, "body": body[:MAX_BYTES]}
            except SSRFConnectionBlocked as exc:
                raise Stop("blocked", "private-address", "The host resolves to a private or local address.") from exc
            except (httpx.HTTPError, httpx.InvalidURL, OSError, ValueError) as exc:
                raise Stop("fetch-error", "network", f"The request failed ({type(exc).__name__}).") from exc
    raise Stop("fetch-error", "redirects", f"More than {MAX_REDIRECTS} redirects.")


_OPENER: Callable[[str], dict[str, Any]] = _fetch


def _text(markup: str) -> tuple[str, str]:
    title_match = _TITLE.search(markup)
    title = html.unescape(_TAG.sub("", title_match.group(1))).strip() if title_match else ""
    body = _DROP.sub(" ", markup)
    body = re.sub(r"<(?:br|/p|/div|/li|/h[1-6]|/tr)[^>]*>", "\n", body, flags=re.I)
    body = html.unescape(_TAG.sub(" ", body))
    lines = [_SPACE.sub(" ", _CONTROL.sub(" ", line)).strip() for line in body.splitlines()]
    text = "\n".join(line for line in lines if line)
    return _CONTROL.sub(" ", title)[:200], text


def read(target: str) -> dict[str, Any]:
    """The verdict record. Raises ValueError for empty or non-URL input (exit 64)."""
    target = str(target or "").strip()
    if not target:
        raise ValueError("public-read requires a URL or query")
    if not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target):
        raise ValueError("public-read takes a public URL; for a search query use the host's web search first")
    try:
        check_url(target)
        response = _OPENER(target)
        status = int(response.get("status") or 0)
        final = str(response.get("url") or target)
        check_url(final)
        ctype = str((response.get("headers") or {}).get("content-type") or "").lower()
        raw = response.get("body") or b""
        markup = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else str(raw)
        if _CHALLENGE.search(markup[:20000]) and status in (200, 403, 429, 503):
            raise Stop("blocked", "challenge-detected", "The page is a bot challenge, not the source.")
        if status in (401, 407):
            raise Stop("auth-required", f"http-{status}", "The page needs a sign-in.")
        if status in (404, 410):
            raise Stop("not-found", f"http-{status}", "The page does not exist.")
        if status == 429:
            raise Stop("rate-limited", "http-429", "The site asks to slow down; try later.")
        if status == 403:
            raise Stop("blocked", "http-403", "The site refused the request.")
        if status != 200:
            raise Stop("fetch-error", f"http-{status}", "The site answered with an error.")
        if "problem+json" in ctype:
            raise Stop("fetch-error", "problem-json", "The site answered with an error record.")
        if _PASSWORD.search(markup):
            raise Stop("auth-required", "login-form", "The page is a sign-in form.")
        title, text = _text(markup) if "html" in ctype or "<html" in markup[:500].lower() else ("", markup.strip())
        if not text:
            raise Stop("fetch-error", "empty", "The page has no text.")
        return {"verdict": "pass", "status": "strong", "url": final, "title": title, "text": text[:MAX_TEXT],
                "truncated": len(text) > MAX_TEXT}
    except Stop as stop:
        return {"verdict": "stop", "status": stop.status, "reason": stop.reason, "message": stop.message,
                "url": target}


def render(record: dict[str, Any]) -> str:
    if record["verdict"] != "pass":
        return f"PUBLIC_READ_STOP: {record['status']} {record['reason']}\n{record['message']}"
    head = [f"PUBLIC_READ_PASS: {record['url']}"] + ([f"# {record['title']}"] if record["title"] else [])
    return "\n".join(head + [record["text"]])


def handle_cli(args: Any) -> int:
    try:
        record = read(getattr(args, "target", ""))
    except ValueError as exc:
        print(str(exc))
        return 64
    print(json.dumps(record, ensure_ascii=False) if getattr(args, "json", False) else render(record))
    return 0 if record["verdict"] == "pass" else 2


def tool_read(args: dict | None = None, **_kwargs: Any) -> str:
    payload = args if isinstance(args, dict) else {}
    try:
        record = read(str(payload.get("url") or ""))
    except ValueError as exc:
        record = {"verdict": "stop", "status": "invalid-input", "reason": "input", "message": str(exc)}
    return json.dumps(record, ensure_ascii=False)


def register_tools(ctx: Any) -> list[str]:
    ctx.register_tool(
        name=TOOL_NAME,
        toolset="lithermes-research",
        schema={"type": "object", "properties": {"url": {"type": "string", "maxLength": 2048}},
                "required": ["url"], "additionalProperties": False},
        handler=tool_read,
        description=("Read one public http(s) page without cookies or credentials. Returns a pass with the page "
                     "text, or a stop verdict (auth-required, not-found, rate-limited, blocked, fetch-error); "
                     "never treat a stop as the source's content."),
    )
    return [TOOL_NAME]
