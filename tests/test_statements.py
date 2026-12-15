"""The server's statements and step 7 (the spec, §9.3 Server statements and
§9.4 Step 7), over the corpus's own `statements`,
`digest` and `verify` cases changed in memory."""

import copy
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import carrier, codec, corpus, digest, envelope, shape, statements  # noqa: E402
from dustverify.verify import verify  # noqa: E402
from dustverify.codec import FormatError  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)


def st(i):
    return copy.deepcopy(SPEC["statements"][i])


def code(fn):
    try:
        fn()
    except (FormatError, digest.DigestRefusal) as e:
        return e.code
    return "accepted"


def reader(c):
    return statements.read_countersign if c["op"].startswith("countersign") else statements.read_day


class Statements(unittest.TestCase):
    def test_each_statement_reads_and_writes_back(self):
        for i in range(0, 4):
            c = st(i)
            write = statements.write_countersign if c["op"] == "countersign" else statements.write_day
            with self.subTest(i):
                self.assertEqual(reader(c)(bytes.fromhex(c["hex"])), c["statement"])
                self.assertEqual(write(c["statement"]).hex(), c["hex"])

    def test_each_rejects_case(self):
        for i in range(4, 26):
            c = st(i)
            with self.subTest(i):
                self.assertEqual(code(lambda: reader(c)(bytes.fromhex(c["hex"]))), c["error"])

    def test_the_tag(self):
        self.assertEqual(st(15)["error"], "unsupportedVersion")  # dust.countersign.v1
        self.assertEqual(st(16)["error"], "invalidValue")  # dust.witness.v0
        self.assertEqual(code(lambda: statements.read_countersign(bytes.fromhex(st(16)["hex"]))), "invalidValue")
        self.assertEqual(code(lambda: statements.read_day(bytes.fromhex(st(0)["hex"]))), "invalidValue")

    def test_a_statement_reads_whole_before_any_rule(self):
        c = st(4)  # streams out of order
        self.assertEqual(code(lambda: statements.read_countersign(bytes.fromhex(c["hex"]))), "invalidValue")
        self.assertEqual(code(lambda: statements.read_countersign(bytes.fromhex(c["hex"])[:-1])), "truncated")
        c = st(9)  # bound after server
        self.assertEqual(code(lambda: statements.read_countersign(bytes.fromhex(c["hex"]))), "invalidValue")
        self.assertEqual(code(lambda: statements.read_countersign(bytes.fromhex(c["hex"] + "00"))), "trailingBytes")

    def test_a_flag_bit_decides_as_its_entry_is_read(self):
        c = st(22)  # a flag bit above live and attested
        data = bytes.fromhex(c["hex"])
        self.assertEqual(code(lambda: statements.read_day(data)), "invalidValue")
        self.assertEqual(code(lambda: statements.read_day(data + b"\x00")), "invalidValue")
        cut = len(data) - 1
        while code(lambda: statements.read_day(data[:cut])) == "invalidValue":
            cut -= 1
        # Cut short at or before the flags byte, the entry can't be read; past it, the flag decides.
        self.assertEqual(code(lambda: statements.read_day(data[:cut])), "truncated")
        self.assertLess(cut, len(data) - 32)

    def test_the_encodings_compare_whole(self):
        c = st(0)
        c["statement"]["serverTime"] += 1
        self.assertFalse(corpus.c_statements(c)[1])


class EntryLeaf(unittest.TestCase):
    def test_an_entrys_leaf_is_its_notes_leaf(self):
        c, note = st(26), SPEC["digest"][0]
        data, sig = bytes.fromhex(note["note"]), bytes.fromhex(note["signature"])
        self.assertEqual(c["noteDigest"], codec.H(data + sig).hex())
        self.assertEqual(c["checkpointHash"], codec.parse_note(data)["checkpointHash"].hex())
        self.assertEqual(statements.entry_leaf(bytes.fromhex(c["checkpointHash"]), bytes.fromhex(c["noteDigest"])),
                         digest.leaf(data, sig, note["day"]))
        self.assertEqual(c["expected"]["leaf"], note["expected"]["leaf"])
        self.assertTrue(corpus.c_statements(c)[1])

    def test_a_hash_that_isnt_32_bytes(self):
        self.assertTrue(corpus.c_statements(st(27))[1])
        c = st(26)
        c["checkpointHash"] = c["checkpointHash"][:-2]
        self.assertEqual(code(lambda: statements.entry_leaf(bytes.fromhex(c["checkpointHash"]),
                                                            bytes.fromhex(c["noteDigest"]))), "noteMalformed")


class EnvelopeLines(unittest.TestCase):
    def test_each_envelope_and_rejects_case(self):
        for i in range(28, 35):
            with self.subTest(i):
                self.assertTrue(corpus.c_statements(st(i))[1])

    def test_the_writer_refuses_a_shape_countersignature_with_a_time_of_day(self):
        for i in (57, 64):
            c = st(i)
            with self.subTest(i):
                self.assertEqual(envelope.read(c["text"].encode()), c["envelope"])
                line = next(x for x in c["envelope"]["lines"] if x["type"] == "countersign")
                s = statements.read_countersign(bytes.fromhex(line["statement"]))
                self.assertTrue(s["serverTime"] % 86400 or s["boundTime"] % 86400)
                try:
                    envelope.write(c["envelope"])
                    got = "accepted"
                except carrier.CarrierError as e:
                    got = e.code
                self.assertEqual(got, "invalidValue")

    def test_a_full_envelope_may_carry_a_countersignature_with_a_time_of_day(self):
        c = st(28)
        line = next(x for x in c["envelope"]["lines"] if x["type"] == "countersign")
        self.assertTrue(statements.read_countersign(bytes.fromhex(line["statement"]))["serverTime"] % 86400)
        self.assertEqual(envelope.write(c["envelope"]).decode(), c["text"])


def inputs(c):
    """(bundle, statements) as the verify op reads an envelope case."""
    read = envelope.read(c["text"].encode())
    lines = read["lines"]
    record = next(x for x in lines if x["type"] == "record")["carrier"].encode()
    bundle = (carrier.to_bundle(carrier.read(record)) if read["form"] == "full"
              else shape.to_bundle(shape.read(record)))

    def given(kind):
        line = next((x for x in lines if x["type"] == kind), None)
        return {"hex": line["statement"], "signature": line["signature"]} if line else None
    return bundle, {"envelopeId": read["id"], "form": read["form"], "countersign": given("countersign"),
                    "day": given("day")}


def run(c, bundle=None, given=None, with_statements=True):
    b, g = inputs(c)
    return verify(bundle or b, c.get("keys") or [], c.get("viewerUserId"), None,
                  (given or g) if with_statements else None)


class Step7(unittest.TestCase):
    def test_each_verify_case(self):
        for i in range(35, 78):
            with self.subTest(i):
                self.assertTrue(corpus.c_statements(st(i))[1])

    def test_no_statements_reads_the_defaults(self):
        c = copy.deepcopy(SPEC["verify"][0])
        out = verify(c["bundle"], c.get("keys") or [], c.get("viewerUserId"), c.get("ledger"))
        self.assertIsNone(out["statements"])
        self.assertTrue(all(f["noteId"] is None for f in out["findings"]))
        self.assertTrue(all(e["day"] is None and e["live"] is None for e in out["coverage"]))
        twin = copy.deepcopy(SPEC["share"][6])
        out = verify(shape.to_bundle(shape.read(twin["shape"].encode())))
        self.assertIsNone(out["statements"])
        self.assertTrue(all(e["day"] is None and e["live"] is None for e in out["coverage"]))
        self.assertTrue(corpus.c_share(twin)[1])

    def test_no_countersignature_has_no_extra(self):
        out = run(st(41))
        self.assertEqual((out["statements"]["countersign"], out["statements"]["extra"]), ("absent", []))

    def test_a_stream_named_under_another_hash(self):
        out = run(st(51))
        stream_b = "b47e3a91-5c2d-4f8b-9e16-0d3a7c5b2e18"
        self.assertEqual([e["verdict"] for e in out["statements"]["entries"]], ["witnessed", "witnessed", "unverified"])
        self.assertIn({"streamId": stream_b, "idx": 0, "kind": "altered", "noteId": None}, out["findings"])
        self.assertNotIn(stream_b, [e["streamId"] for e in out["coverage"]])

    def test_a_later_entrys_cover_never_reads_live(self):
        cov = run(st(48))["coverage"]
        self.assertEqual([(e["idx"], e["noteId"][-1], e["live"]) for e in cov[:2]], [(1, "2", False), (2, "2", True)])

    def test_an_earlier_day_covers_first(self):
        cov = run(st(49))["coverage"]
        self.assertEqual((cov[0]["idx"], cov[0]["noteId"][-1], cov[0]["day"]), (1, "2", 20776))
        self.assertTrue(any(e["noteId"].endswith("5") for e in run(st(49))["statements"]["entries"]))

    def test_a_missing_stream_reported_once_the_countersignatures_after(self):
        out = run(st(67))
        missing = [f["streamId"] for f in out["findings"] if f["idx"] is None and f["noteId"] is None]
        self.assertEqual(missing, ["b47e3a91-5c2d-4f8b-9e16-0d3a7c5b2e18", "c0c0c0c0-0000-4000-8000-00000000000c"])

    def test_other_before_unchecked(self):
        c = st(76)
        out = verify(c["bundle"], c["keys"], c["viewerUserId"], None, c["statements"])
        self.assertEqual(out["statements"]["account"], "other")
        c = st(75)  # the same untagged notes without the mismatch
        out = verify(c["bundle"], c["keys"], c["viewerUserId"], None, c["statements"])
        self.assertEqual(out["statements"]["account"], "unchecked")

    def test_the_argument_changes_nothing_else(self):
        c = st(35)
        with_it, without = run(c), run(c, with_statements=False)
        self.assertIsNone(without["statements"])
        for key in ("findings", "notes", "coverage", "dropped"):
            self.assertEqual(with_it[key], without[key])

    def test_a_genesis_already_altered_at_0_is_altered_once(self):
        c = st(50)  # the day summary doesn't name stream B
        bundle, given = inputs(c)
        stream_b = bundle["streams"][1]
        self.assertEqual(stream_b["streamId"], "b47e3a91-5c2d-4f8b-9e16-0d3a7c5b2e18")
        # A second row of stream B under stream A's real hash: steps 2-3 read B altered at 0.
        bundle["streams"].append(dict(stream_b, genesisHash=bundle["streams"][0]["genesisHash"]))
        out = verify(bundle, c["keys"], c["viewerUserId"], None, given)
        at0 = [f for f in out["findings"] if f["streamId"] == stream_b["streamId"] and f["idx"] == 0]
        self.assertEqual(at0, [{"streamId": stream_b["streamId"], "idx": 0, "kind": "altered", "noteId": None}])
        without = verify(bundle, c["keys"], c["viewerUserId"])
        self.assertIn(at0[0], without["findings"])
        self.assertNotIn(stream_b["streamId"], [e["streamId"] for e in out["coverage"]])


if __name__ == "__main__":
    unittest.main()
