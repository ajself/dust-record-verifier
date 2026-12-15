"""Carrier writer refusals the corpus doesn't reach (the spec, §7 Carriers)."""

import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import carrier  # noqa: E402


def _case(name_start):
    with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
        cases = json.load(f)["carrier"]
    return next(c for c in cases if c["op"] == "carrier" and c["name"].startswith(name_start))


class Writer(unittest.TestCase):
    def setUp(self):
        self.base = _case("a witnessed record round-trips")

    def test_round_trip(self):
        self.assertEqual(carrier.write(self.base["carrier"]), self.base["text"].encode("utf-8"))

    def test_lone_surrogate_written_as_replacement(self):
        c = json.loads(json.dumps(self.base["carrier"]))
        c["lines"][0]["stream"]["role"] = "a\ud800b"
        back = carrier.read(carrier.write(c))
        self.assertEqual(back["lines"][0]["stream"]["role"], "a�b")

    def test_refuses_integer_past_range(self):
        c = json.loads(json.dumps(self.base["carrier"]))
        c["exportedAt"] = 2**53
        with self.assertRaises(carrier.CarrierError) as e:
            carrier.write(c)
        self.assertEqual(e.exception.code, "invalidValue")

    def test_refuses_witness_note_line_off_its_bytes(self):
        c = json.loads(json.dumps(self.base["carrier"]))
        note = next(ln["note"] for ln in c["lines"] if "note" in ln)
        note["idx"] += 1
        with self.assertRaises(carrier.CarrierError) as e:
            carrier.write(c)
        self.assertEqual(e.exception.code, "invalidValue")

    def test_refuses_checkpoint_before_any_stream(self):
        c = json.loads(json.dumps(self.base["carrier"]))
        c["lines"] = [ln for ln in c["lines"] if "stream" not in ln]
        with self.assertRaises(carrier.CarrierError) as e:
            carrier.write(c)
        self.assertEqual(e.exception.code, "invalidValue")


class Reader(unittest.TestCase):
    def test_a_digit_run_too_long_for_a_number_is_refused(self):
        # Long enough that int() itself would raise where Python limits a conversion's digits.
        text = _case("a witnessed record round-trips")["text"]
        seq, length = text.split("\n", 1)[0].split('"head":"')[1].split('"')[0].split(":")[2:]
        long = "9" * 5000
        for old, new in (('"exportedAt":1800000000', '"exportedAt":' + long),
                         (":%s:%s\"" % (seq, length), ":%s:%s\"" % (long, length)),
                         (":%s:%s\"" % (seq, length), ":%s:%s\"" % (seq, long))):
            self.assertEqual(text.count(old), 1)
            with self.subTest(new[:24]), self.assertRaises(carrier.CarrierError) as e:
                carrier.read(text.replace(old, new).encode("utf-8"))
            self.assertEqual((e.exception.code, e.exception.line), ("malformedLine", 1))


if __name__ == "__main__":
    unittest.main()
