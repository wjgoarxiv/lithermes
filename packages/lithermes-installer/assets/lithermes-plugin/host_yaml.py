"""Read Hermes' YAML with the parser the host ships: PyYAML, or ruamel.yaml in the Hermes versions without PyYAML."""

from __future__ import annotations

from typing import Any


def load(text: str) -> Any:
    """Plain data from ``text``; ValueError when it is malformed, ImportError when the host has neither parser."""
    try:
        import yaml
    except ImportError:
        from ruamel.yaml import YAML
        from ruamel.yaml.error import YAMLError

        parser = YAML(typ="safe", pure=True)
        parser.version = (1, 1)  # as PyYAML and Hermes read it: yes, no, on and off are booleans
        read = parser.load
    else:
        read, YAMLError = yaml.safe_load, yaml.YAMLError
    try:
        return read(text)
    except YAMLError as exc:
        raise ValueError("malformed YAML") from exc
