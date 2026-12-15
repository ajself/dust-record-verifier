"""Merging openings (the spec, §3.7 Merging openings), on the
rules the spec states outright and, set apart, one case it leaves unstated."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from dustverify import codec  # noqa: E402

SALT = bytes(range(16))
WORDS = codec.utf8("ab cd")  # tokens "ab", " ", "cd"


def partial(ranges, run_lengths=None):
    o = codec.make_partial(SALT, WORDS, ranges)
    if run_lengths is None:
        return o
    lengths = iter(run_lengths)
    return ("partial", [("run", s[1], next(lengths), s[3]) if s[0] == "run" else s for s in o[1]])


class MergeBound(unittest.TestCase):
    def test_a_merged_run_just_below_2_53_merges(self):
        # One form redacts "ab" as 2^53 - 2 units and keeps " ", the other
        # redacts both as 2^53 - 1: each computes 2^53 - 1 for the merged run.
        a = partial([(0, 1)], [codec.MAX_INT - 2])
        b = partial([(0, 2)], [codec.MAX_INT - 1])
        merged = codec.merge_openings([a, b])
        self.assertIsNotNone(merged)
        self.assertEqual(merged[1][0][2], codec.MAX_INT - 1)

    def test_a_merged_run_reaching_2_53_refuses(self):
        a = partial([(0, 1)], [codec.MAX_INT - 1])
        b = partial([(0, 2)], [codec.MAX_INT])
        self.assertIsNone(codec.merge_openings([a, b]))

    def test_the_refusal_holds_whichever_form_comes_first(self):
        a = partial([(0, 1)], [codec.MAX_INT - 1])
        b = partial([(0, 2)], [codec.MAX_INT])
        self.assertIsNone(codec.merge_openings([b, a]))


class Unstated(unittest.TestCase):
    """Where the spec gives no rule, what this checker does."""

    def test_no_words_and_a_full_opening_of_no_words_dont_merge(self):
        wordless = ("full", SALT, b"")
        self.assertIsNone(codec.merge_openings([("none",), wordless]))
        self.assertIsNone(codec.merge_openings([wordless, ("none",)]))
        self.assertEqual(codec.merge_openings([("none",), ("none",)]), ("none",))


if __name__ == "__main__":
    unittest.main()
