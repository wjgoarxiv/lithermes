"""Hermes' config is read with the YAML parser the host ships: PyYAML, or ruamel.yaml in the Hermes versions without it."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "assets" / "lithermes-plugin"))

import host_yaml  # noqa: E402

CONFIG = "model:\n  default: a\nplugins:\n  entries:\n    lithermes:\n      allow_gateway_injection: yes\ncompression:\n  threshold: 0.5\n"
READ = {"model": {"default": "a"}, "plugins": {"entries": {"lithermes": {"allow_gateway_injection": True}}}, "compression": {"threshold": 0.5}}


def has(name: str) -> bool:
    try:
        __import__(name)
    except ImportError:
        return False
    return True


class HostYaml(unittest.TestCase):
    def check(self):
        self.assertEqual(host_yaml.load(CONFIG), READ)
        with self.assertRaises(ValueError):
            host_yaml.load("a: [1\nb: }")

    @unittest.skipUnless(has("yaml"), "no PyYAML here")
    def test_pyyaml(self):
        self.check()

    @unittest.skipUnless(has("ruamel.yaml"), "no ruamel.yaml here")
    def test_ruamel_when_pyyaml_is_gone(self):
        with patch.dict(sys.modules, {"yaml": None}):
            self.check()

    def test_neither(self):
        with patch.dict(sys.modules, {"yaml": None, "ruamel": None, "ruamel.yaml": None}), self.assertRaises(ImportError):
            host_yaml.load(CONFIG)


if __name__ == "__main__":
    unittest.main()
