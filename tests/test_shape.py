"""The `shape` carrier and a withheld genesis (the spec, §7.3 The shape
carrier and §7.4 Verifying a withheld genesis), over the
corpus's own `share` and `verify` cases changed in memory."""

import copy
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import carrier, codec, corpus, shape  # noqa: E402
from dustverify.verify import verify  # noqa: E402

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


def run_cases(group, cases):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "record.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"corpusVersion": 1, group: cases}, f)
        return corpus.run(path)


class ShapeCarrier(unittest.TestCase):
    def test_each_twin_shape_reads_and_writes_back(self):
        for i in range(6, 10):
            text = s(i)["shape"].encode("utf-8")
            with self.subTest(i):
                self.assertEqual(shape.write(shape.read(text)), text)
        lines = [next(iter(x.values())) for x in shape.read(s(8)["shape"].encode())["lines"]]
        self.assertIn("malformed", [x.get("unreadable") for x in lines])

    def test_each_shape_rejects_case(self):
        for c in SPEC["share"]:
            if c["op"] == "shapeRejects":
                with self.subTest(c["name"]):
                    self.assertEqual(code(lambda: shape.read(c["text"].encode("utf-8"))), c["error"])

    def test_each_reader_refuses_the_other_form(self):
        c = s(6)
        self.assertEqual(code(lambda: carrier.read(c["shape"].encode())), "unsupportedForm")
        self.assertEqual(code(lambda: shape.read(c["full"].encode())), "unsupportedForm")

    def test_the_writer_refuses_what_its_reader_wont_take_back(self):
        read = shape.read(s(6)["shape"].encode())
        cp = next(x["checkpoint"] for x in read["lines"] if "checkpoint" in x)
        cp["prev"] = cp["prev"][:-2]
        self.assertEqual(code(lambda: shape.write(read)), "invalidValue")

    def test_unknown_lines_are_kept(self):
        text = s(1)["envelope"]["lines"][0]["carrier"].encode("utf-8")
        read = shape.read(text)
        self.assertIn({"unknown": '{"type":"day-proof","leaf":"AA=="}'}, read["lines"])
        self.assertEqual(shape.write(read), text)


def withheld(bundle):
    """The bundle with each stream row's genesis replaced by its own hash."""
    b = copy.deepcopy(bundle)
    for row in b["streams"]:
        row["genesisHash"] = codec.H(bytes.fromhex(row.pop("genesis"))).hex()
    return b


def shape_bundle(i):
    return shape.to_bundle(shape.read(s(i)["shape"].encode("utf-8")))


def run(bundle, c):
    return verify(bundle, c.get("keys") or [], c.get("viewerUserId"), c.get("ledger"))


class Twin(unittest.TestCase):
    def test_each_twin_case(self):
        for i in range(6, 10):
            with self.subTest(i):
                self.assertTrue(corpus.c_share(s(i))[1])

    def test_each_full_writes_its_shape(self):
        for i in range(6, 10):
            c = s(i)
            with self.subTest(i):
                written = shape.write(shape.from_full(carrier.read(c["full"].encode())))
                self.assertEqual(written.decode(), c["shape"])

    def test_the_shape_text_compares_whole(self):
        c = s(6)
        c["shape"] = c["shape"].replace('"lenAfter":11', '"lenAfter":12')
        self.assertFalse(corpus.c_share(c)[1])

    def test_a_short_genesis_hash_is_altered(self):
        b = shape_bundle(6)
        b["streams"][0]["genesisHash"] = b["streams"][0]["genesisHash"][:-2]
        self.assertIn({"streamId": b["streams"][0]["streamId"], "idx": 0, "kind": "altered", "noteId": None},
                      verify(b)["findings"])

    def test_rows_that_differ_at_the_genesis(self):
        b = shape_bundle(6)
        first, other = b["streams"][0], b["streams"][1]
        altered = {"streamId": first["streamId"], "idx": 0, "kind": "altered", "noteId": None}
        two = copy.deepcopy(b)
        two["streams"].append(dict(first, genesisHash=other["genesisHash"]))
        self.assertIn(altered, verify(two)["findings"])
        carried = copy.deepcopy(b)
        full = carrier.to_bundle(carrier.read(s(6)["full"].encode()))
        carried["streams"].append(dict(full["streams"][0]))
        self.assertEqual(codec.H(bytes.fromhex(full["streams"][0]["genesis"])).hex(), first["genesisHash"])
        self.assertIn(altered, verify(carried)["findings"])
        self.assertEqual(verify(b)["findings"], [])

    def test_a_withheld_genesis_adds_no_record_to_the_copy_chain(self):
        c = copy.deepcopy(SPEC["verify"][114])
        self.assertEqual([n["verdict"] for n in run(c["bundle"], c)["notes"]], ["witnessed", "witnessed"])
        self.assertEqual([n["verdict"] for n in run(withheld(c["bundle"]), c)["notes"]],
                         ["otherRecord", "otherRecord"])

    def test_a_withheld_genesis_names_no_missing_stream(self):
        c = copy.deepcopy(SPEC["verify"][55])
        self.assertEqual([f["kind"] for f in run(c["bundle"], c)["findings"]], ["incomplete"])
        self.assertEqual(run(withheld(c["bundle"]), c)["findings"], [])

    def test_a_withheld_genesis_marks_no_dropped_stretch(self):
        c = copy.deepcopy(SPEC["verify"][124])
        self.assertTrue(c["expected"]["dropped"])
        self.assertEqual(run(withheld(c["bundle"]), c)["dropped"], [])

    def test_a_withheld_genesis_attests_nothing(self):
        c = copy.deepcopy(SPEC["verify"][141])
        self.assertIn(True, [e["attest"] for e in run(c["bundle"], c)["coverage"]])
        self.assertEqual({e["attest"] for e in run(withheld(c["bundle"]), c)["coverage"]}, {False})


class Runner(unittest.TestCase):
    def test_write_is_out_of_scope(self):
        rows = run_cases("share", [s(4), s(5)])
        self.assertEqual([r[4][:13] for r in rows], ["OUT OF SCOPE:"] * 2)

    def test_an_unclaimed_tag_is_skipped_first(self):
        c = s(6)
        c["requires"] = ["shape", "sealed"]
        w = s(4)
        w["requires"] = ["envelope", "sealed"]
        rows = run_cases("share", [c, w])
        self.assertEqual([r[4] for r in rows], ["SKIPPED: requires sealed"] * 2)


if __name__ == "__main__":
    unittest.main()
