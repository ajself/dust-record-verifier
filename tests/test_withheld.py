"""A withheld genesis in a `verify` bundle (the spec, §7.4 Verifying a
withheld genesis): the corpus's `withheld` cases through run()."""

import copy
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import corpus  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)

CASES = [c for c in SPEC["verify"] if "withheld" in c.get("requires", [])]


def run_only_these():
    spec = {"corpusVersion": SPEC["corpusVersion"], "verify": copy.deepcopy(CASES)}
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "record.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(spec, f)
        return corpus.run(path)


class Withheld(unittest.TestCase):
    def test_the_five_cases_each_hold_a_genesis_hash(self):
        self.assertEqual(len(CASES), 5)
        for c in CASES:
            streams = c["bundle"]["streams"]
            self.assertTrue(any("genesisHash" in s and "genesis" not in s for s in streams), c["name"])

    def test_each_passes(self):
        rows = run_only_these()
        self.assertEqual(len(rows), 5)
        for r in rows:
            with self.subTest(r[0]):
                self.assertEqual(r[4], "PASS")

    def test_each_skips_when_the_tag_is_unclaimed(self):
        with mock.patch.object(corpus, "CLAIMED_TAGS", corpus.CLAIMED_TAGS - {"withheld"}):
            rows = run_only_these()
        self.assertEqual([r[4] for r in rows], ["SKIPPED: requires withheld"] * 5)


if __name__ == "__main__":
    unittest.main()
