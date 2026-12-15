"""A refused first `record` that a newer recorder wrote (the spec, §9.2
rule 7): the corpus's `newerRecord` cases
through the envelope reader, and one changed in memory."""

import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import carrier, envelope  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)

CASES = [c for c in SPEC["share"] if "newerRecord" in c.get("requires", [])]


def refusal(data):
    try:
        envelope.read(data)
    except carrier.CarrierError as e:
        return e
    return None


class NewerRecord(unittest.TestCase):
    def test_each_case(self):
        self.assertEqual(len(CASES), 7)
        for c in CASES:
            with self.subTest(c["name"]):
                e = refusal(c["text"].encode("utf-8"))
                self.assertEqual((e.code, e.record), (c["error"], c["record"]))
                if "line" in c:
                    self.assertEqual(e.line, c["line"])

    def test_a_later_lines_form_is_judged_before_the_record(self):
        c = SPEC["share"][77]
        x = c["text"].encode("utf-8").split(b"\n")
        self.assertEqual(x[3], b'{"type":"view","timesOfDay":true}')
        x[3] = b'{"type":"view","timesOfDay":1}'
        e = refusal(b"\n".join(x))
        self.assertEqual((e.code, e.line, e.record), ("malformedLine", 4, None))

    def test_no_other_refusal_names_a_record(self):
        for c in SPEC["share"]:
            if c["op"] == "rejects" and "newerRecord" not in c.get("requires", []):
                e = refusal(c["text"].encode("utf-8"))
                if e is not None:
                    with self.subTest(c["name"]):
                        self.assertIsNone(e.record)


if __name__ == "__main__":
    unittest.main()
