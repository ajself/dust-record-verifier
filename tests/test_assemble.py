"""The assembler (the spec, §3.7 Merging openings), on the
rules the spec states outright."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from dustverify import codec  # noqa: E402
from dustverify.assemble import assemble  # noqa: E402

SALT = bytes(range(16))
WORDS = codec.utf8("ab cd")  # tokens "ab", " ", "cd"
FULL = ("full", SALT, WORDS)


def blob(*openings):
    return b"".join(codec.encode_opening(o) for o in openings).hex()


def partial(ranges):
    return codec.make_partial(SALT, WORDS, ranges)


class Assemble(unittest.TestCase):
    def test_a_lone_form_passes_through_undecoded(self):
        self.assertEqual(assemble(["ff00"]), ["ff00"])

    def test_byte_identical_forms_count_once(self):
        self.assertEqual(assemble(["ff00", "ff00"]), ["ff00"])

    def test_two_forms_merge_receipt_by_receipt_into_one_blob(self):
        a = blob(("none",), partial([(0, 1)]))
        b = blob(("none",), partial([(2, 3)]))
        want = blob(("none",), codec.merge_openings([partial([(0, 1)]), partial([(2, 3)])]))
        self.assertEqual(assemble([a, b]), [want])
        self.assertEqual(assemble([b, a]), [want])

    def test_one_refusing_receipt_gives_every_distinct_form_in_byte_order(self):
        good = blob(FULL, partial([(0, 1)]))
        other_words = blob(FULL, codec.make_partial(SALT, codec.utf8("ab ce"), [(0, 1)]))
        out = assemble([other_words, good, good])
        self.assertEqual(out, sorted({good, other_words}, key=bytes.fromhex))

    def test_a_prefix_sorts_first(self):
        short = blob(FULL)
        long = blob(FULL, FULL)  # counts differ, so these don't merge
        self.assertEqual(assemble([long, short]), [short, long])

    def test_a_form_that_wont_decode_stops_the_merge(self):
        good = blob(FULL)
        self.assertEqual(assemble([good, "02"]), sorted([good, "02"], key=bytes.fromhex))

    def test_none_and_a_form_holding_tokens_disagree_on_the_token_count(self):
        self.assertEqual(len(assemble([blob(("none",)), blob(FULL)])), 2)


if __name__ == "__main__":
    unittest.main()
