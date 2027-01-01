"""`lithermes_public_read` fetches through Hermes' own safe client, so a name cannot change its address in between."""

from __future__ import annotations

import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "assets" / "lithermes-plugin"))

import public_read  # noqa: E402

try:
    import httpx
except ImportError:
    httpx = None
PUBLIC = [(2, 1, 6, "", ("93.184.216.34", 0))]


class Blocked(ValueError):
    pass


@unittest.skipUnless(httpx, "Hermes' Python has httpx")
class PublicReadClient(unittest.TestCase):
    def read(self, handler, url="https://example.com/a"):
        made = []

        def safe_client(**options):
            made.append(options)
            return httpx.Client(transport=httpx.MockTransport(handler), **options)

        safety = types.ModuleType("tools.url_safety")
        safety.create_ssrf_safe_client, safety.SSRFConnectionBlocked = safe_client, Blocked
        with patch.dict(sys.modules, {"tools": types.ModuleType("tools"), "tools.url_safety": safety}), \
                patch.object(public_read.socket, "getaddrinfo", return_value=PUBLIC):
            record = public_read.read(url)
        self.assertEqual([options["follow_redirects"] for options in made], [False])
        return record

    def test_a_page_passes_and_each_hop_is_checked_without_cookies(self):
        seen = []

        def handler(request):
            seen.append((str(request.url), request.headers.get("cookie")))
            if request.url.path == "/a":
                return httpx.Response(302, headers={"location": "/b", "set-cookie": "id=1"})
            return httpx.Response(200, html="<title>T</title><p>hello</p>")

        record = self.read(handler)
        self.assertEqual((record["verdict"], record["url"], record["text"]), ("pass", "https://example.com/b", "T hello"))
        self.assertEqual(seen, [("https://example.com/a", None), ("https://example.com/b", None)])

    def test_an_address_that_turns_private_at_connect_time_is_a_stop(self):
        def handler(_request):
            raise Blocked("private")

        record = self.read(handler)
        self.assertEqual((record["verdict"], record["reason"]), ("stop", "private-address"))

    def test_a_redirect_to_a_private_address_is_a_stop(self):
        record = self.read(lambda _request: httpx.Response(302, headers={"location": "http://127.0.0.1/"}))
        self.assertEqual((record["verdict"], record["reason"]), ("stop", "private-address"))

    def test_a_page_is_cut_at_the_limit(self):
        with patch.object(public_read, "MAX_BYTES", 1000):
            record = self.read(lambda _request: httpx.Response(200, text="x" * 5000))
        self.assertEqual(len(record["text"]), 1000)

    def test_a_hermes_without_the_client_reads_nothing(self):
        with patch.dict(sys.modules, {"tools": types.ModuleType("tools"), "tools.url_safety": None}):
            record = public_read.read("https://example.com/")
        self.assertEqual((record["verdict"], record["reason"]), ("stop", "host"))


if __name__ == "__main__":
    unittest.main()
