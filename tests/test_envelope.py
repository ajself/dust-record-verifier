"""The share envelope (the spec, §9.1 The share envelope and §9.2 Reading an
envelope): its reader and writer over the corpus's own `share` cases, changed in memory."""

import base64
import copy
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import carrier, corpus, envelope  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)


def s(i):
    return copy.deepcopy(SPEC["share"][i])


def code(fn):
    try:
        fn()
    except carrier.CarrierError as e:
        return e.code
    return "accepted"


def first_record(text):
    """The carrier text of an envelope text's first record line, read by hand."""
    line = next(x for x in text.split("\n") if x.startswith('{"type":"record"'))
    return base64.b64decode(json.loads(line)["carrier"]).decode("utf-8")


class Envelope(unittest.TestCase):
    def test_each_round_trip(self):
        for i in range(0, 4):
            c = s(i)
            with self.subTest(i):
                self.assertEqual(envelope.read(c["text"].encode()), c["envelope"])
                self.assertEqual(envelope.write(c["envelope"]).decode(), c["text"])
                self.assertTrue(corpus.c_share(c)[1])

    def test_each_rejects_case(self):
        for c in SPEC["share"]:
            if c["op"] == "rejects" and not corpus._unclaimed(c):
                with self.subTest(c["name"]):
                    self.assertEqual(code(lambda: envelope.read(c["text"].encode("utf-8"))), c["error"])

    def test_the_writer_refuses_what_its_reader_wont_take_back(self):
        c = s(1)
        view = next(x for x in c["envelope"]["lines"] if x["type"] == "view")
        view["timesOfDay"] = True
        self.assertEqual(code(lambda: envelope.write(c["envelope"])), "invalidValue")
        c = s(1)
        c["envelope"]["madeAt"] += 1
        self.assertEqual(code(lambda: envelope.write(c["envelope"])), "invalidValue")

    def test_claims_stay_unchecked(self):
        c = s(1)
        counts = next(x for x in c["envelope"]["lines"] if x["type"] == "counts")
        counts.update(typed=500, kept=1, words=9)
        text = envelope.write(c["envelope"])
        self.assertEqual(envelope.read(text), c["envelope"])

    def test_a_later_record_is_not_read(self):
        refused = first_record(s(30)["text"])
        self.assertNotEqual(code(lambda: carrier.read(refused.encode())), "accepted")
        c = s(0)
        later = [x for x in c["envelope"]["lines"] if x["type"] == "record"][1]
        later["carrier"] = refused
        text = envelope.write(c["envelope"])
        self.assertEqual(envelope.read(text), c["envelope"])

    def test_the_order_reads_the_first_record_and_the_known_lines(self):
        types = [x["type"] for x in s(2)["envelope"]["lines"]]
        self.assertEqual(types[:2], ["unknown", "record"])
        types = [x["type"] for x in s(3)["envelope"]["lines"]]
        self.assertEqual(types, ["record", "title", "record", "view"])
        for i in (2, 3):
            self.assertTrue(corpus.c_share(s(i))[1])

    def test_a_view_line_in_a_full_envelope_may_be_true(self):
        c = s(0)
        self.assertIn({"type": "view", "timesOfDay": True}, c["envelope"]["lines"])
        c["envelope"]["lines"][3]["timesOfDay"] = False
        self.assertEqual(envelope.read(envelope.write(c["envelope"])), c["envelope"])

    def test_round_trip_compares_whole(self):
        c = s(0)
        c["text"] = c["text"].replace('"madeAt":1795123456', '"madeAt":1795123457')
        self.assertFalse(corpus.c_share(c)[1])


if __name__ == "__main__":
    unittest.main()
