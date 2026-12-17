"""The v1.1 diet rewrote paragraphs and tool descriptions; none of the meaning of the last release before the lean
diet may be lost on the way.

Every sentence of a baseline (the last release before the lean diet, commit 2af65e0) paragraph or litgoal tool description that the diet commits rewrote is
pinned in ``test/fixtures/diet-paragraph-baseline.json``. Each one must still be present verbatim (whitespace
aside), or the fixture maps it to the clauses that now carry its full meaning, with the reason. The sha256 below
pins the baseline sentences themselves, so editing the fixture to fit a weaker text fails here first.
"""

import hashlib
import json
import re
import sys
import unittest
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PACKAGE = _HERE.parent.parent
_REPO = _PACKAGE.parent.parent
_ASSET_DIR = str(_PACKAGE / "assets" / "lithermes-plugin")
if _ASSET_DIR not in sys.path:
    sys.path.insert(0, _ASSET_DIR)

from litgoal import tools  # noqa: E402

FIXTURE = _PACKAGE / "test" / "fixtures" / "diet-paragraph-baseline.json"
BASELINE_SHA256 = "7b318777552a979c4f6770491b0442272bad79be725a3cbd34496feb9c14aacc"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _load() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class DietParagraphPreservationTest(unittest.TestCase):
    def setUp(self):
        self.fixture = _load()

    def test_baseline_sentences_are_the_pinned_ones(self):
        pinned = {"texts": self.fixture["texts"], "tools": self.fixture["tools"]}
        canon = json.dumps(pinned, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(hashlib.sha256(canon.encode("utf-8")).hexdigest(), BASELINE_SHA256)
        self.assertEqual(self.fixture["baseline"]["version"], "the last release before the lean diet")
        self.assertEqual(self.fixture["baseline"]["commit"], "2af65e0")

    def test_every_baseline_sentence_is_verbatim_or_mapped_to_clauses_that_exist(self):
        mapped = {(m["file"], m["baseline"]): m for m in self.fixture["mapped"]}
        for file, sentences in self.fixture["texts"].items():
            now = _norm((_REPO / file).read_text(encoding="utf-8"))
            for sentence in sentences:
                with self.subTest(file=file, sentence=sentence[:80]):
                    if sentence in now:
                        continue
                    entry = mapped.get((file, sentence))
                    self.assertIsNotNone(entry, f"dropped from {file} with no mapping: {sentence}")
                    self.assertTrue(entry["reason"].strip())
                    self.assertTrue(entry["now"])
                    for clause in entry["now"]:
                        self.assertTrue(clause in now, f"{file}: mapped clause is gone: {clause}")

    def test_every_mapping_names_a_pinned_baseline_sentence(self):
        for entry in self.fixture["mapped"]:
            with self.subTest(sentence=entry["baseline"][:80]):
                self.assertIn(entry["baseline"], self.fixture["texts"].get(entry["file"], []))

    def test_litgoal_tool_descriptions_keep_every_baseline_sentence(self):
        suffix = self.fixture["tool_contract_suffix"]
        carriers = set(suffix["carried_by"])
        self.assertTrue(suffix["reason"].strip())
        self.assertEqual(tools.CONTRACT_DESCRIPTION_SUFFIX, suffix["text"], "the contract suffix text is whole")
        for name, baseline in self.fixture["tools"].items():
            self.assertTrue(baseline.endswith(suffix["text"]), name)
        now = {spec["name"]: spec["description"] for spec in tools.TOOL_SPECS}
        self.assertEqual(set(now), set(self.fixture["tools"]), "no litgoal tool was added or dropped")
        for name, baseline in self.fixture["tools"].items():
            with self.subTest(tool=name):
                if name in carriers:
                    self.assertEqual(now[name], baseline, "a carrier keeps its whole baseline description")
                else:
                    self.assertEqual(now[name] + suffix["text"], baseline, "only the moved suffix may differ")


if __name__ == "__main__":
    unittest.main()
