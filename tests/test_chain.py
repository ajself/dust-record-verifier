"""The copy chain (the spec, §5.2 The copy chain), on the rules
the spec states outright."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from dustverify import codec, runs  # noqa: E402
from dustverify.chain import copy_chain, genesis_link, resolves  # noqa: E402

A = "aaaaaaaa-0000-4000-8000-000000000001"
B = "bbbbbbbb-0000-4000-8000-000000000002"
C = "cccccccc-0000-4000-8000-000000000003"
D = "dddddddd-0000-4000-8000-000000000004"
S1 = "11111111-1111-4111-8111-111111111111"
S2 = "22222222-2222-4222-8222-222222222222"
R = "a1a1a1a1-0000-4000-8000-000000000001"


def genesis(record, stream, start="new", ext=None, t=0):
    return codec.encode_genesis({"recordId": record, "streamId": stream, "recorderId": R,
                                 "platform": "macos", "start": start, "t": t, "ext": ext})


def parsed(record, stream, start="new", ext=None):
    return codec.parse_genesis(genesis(record, stream, start, ext))


class Chain(unittest.TestCase):
    def test_a_copy_of_a_copy_reaches_back_through_each_whatever_the_order(self):
        self.assertEqual(copy_chain(A, [(B, C), (A, B)]), {A, B, C})

    def test_a_link_from_a_record_never_reached_adds_nothing(self):
        self.assertEqual(copy_chain(A, [(D, C), (A, None)]), {A})

    def test_a_cycle_ends(self):
        self.assertEqual(copy_chain(A, [(A, B), (B, A)]), {A, B})

    def test_a_record_copied_from_two_reaches_both(self):
        self.assertEqual(copy_chain(A, [(A, B), (A, C), (C, D)]), {A, B, C, D})

    def test_copy_of_counts_only_on_a_copy_genesis_and_only_when_it_reads(self):
        self.assertEqual(genesis_link(parsed(A, S1, "copy", {"copyOf": B, "device": "Mac"})), (A, B))
        self.assertEqual(genesis_link(parsed(A, S1, "new", {"copyOf": B, "device": "Mac"})), (A, None))
        g = codec.parse_genesis(codec.encode_genesis({"recordId": A, "streamId": S1, "recorderId": R,
                                                      "platform": "macos", "start": "copy", "t": 0})[:-1]
                                + codec.ext_encode([(codec.EXT_COPYOF, b"\x01\x02\x03")]))
        self.assertEqual(genesis_link(g), (A, None))

    def test_a_record_without_a_chain_reaches_itself_alone(self):
        self.assertTrue(resolves({"recordId": A}, A))
        self.assertFalse(resolves({"recordId": A}, B))


class RowsChain(unittest.TestCase):
    """runs.record_from_rows builds the chain from the rows it holds."""

    def rows(self, *streams):
        return [{"streamId": s, "recordId": A, "genesis": g.hex()} for s, g in streams]

    def test_a_sound_copy_genesis_extends_the_chain(self):
        rec = runs.record_from_rows(self.rows((S1, genesis(A, S1, "copy", {"copyOf": B, "device": "Mac"}))), [], [])
        self.assertEqual(rec["chain"], {A, B})

    def test_a_copy_genesis_without_a_device_extends_nothing(self):
        rec = runs.record_from_rows(self.rows((S1, genesis(A, S1, "copy", {"copyOf": B}))), [], [])
        self.assertEqual(rec["chain"], {A})

    def test_a_copy_genesis_naming_another_stream_extends_nothing(self):
        rec = runs.record_from_rows(self.rows((S1, genesis(A, S2, "copy", {"copyOf": B, "device": "Mac"}))), [], [])
        self.assertEqual(rec["chain"], {A})

    def test_a_copy_genesis_in_rows_that_differ_extends_nothing(self):
        ext = {"copyOf": B, "device": "Mac"}
        rec = runs.record_from_rows(self.rows((S1, genesis(A, S1, "copy", ext)),
                                              (S1, genesis(A, S1, "copy", ext, t=1))), [], [])
        self.assertEqual(rec["chain"], {A})


if __name__ == "__main__":
    unittest.main()
