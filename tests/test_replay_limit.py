"""The replay bound, UNIT_LIMIT: the 2^25 UTF-16 units the spec recommends
(§11 Security considerations, the replay bound), failing as `overLimit` (§6
Reading a record). A receipt of a few bytes can claim any insLen, so each test
of one here would ask for gigabytes if the bound were checked after the units
were built."""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from dustverify import counts, replay, runs, timeline  # noqa: E402

S = "11111111-1111-4111-8111-111111111111"
S2 = "22222222-2222-4222-8222-222222222222"
BILLION = 10 ** 9


def receipt(seq, ins, dl=0, **more):
    return dict({"seq": seq, "t": 0, "kind": "typed", "pos": 0, "del": dl, "insLen": ins}, **more)


def record(*receipts):
    return {"recordId": "r", "chain": None,
            "streams": [{"streamId": S, "from": None, "device": None, "receipts": list(receipts)}]}


def reason(rec):
    with unittest.TestCase().assertRaises(replay.Unavailable) as e:
        replay.Replayer(rec).replay(S)
    return e.exception.reason


class Limit(unittest.TestCase):
    def test_one_receipt_past_the_limit_is_refused(self):
        self.assertEqual(reason(record(receipt(1, BILLION))), "overLimit")

    def test_a_tally_of_withheld_words_past_the_limit_is_refused(self):
        rec = record(receipt(1, BILLION, opening="redacted"))
        self.assertEqual(counts.tally(rec, S)[0], {"unavailable": "overLimit"})

    def test_a_partial_openings_segments_are_held_to_insLen(self):
        for segment, why in (({"withheld": BILLION, "tokens": 1}, "lengthMismatch"),
                             ({"withheld": 1, "tokens": BILLION}, "wordsRedacted")):
            with self.subTest(segment):
                rec = record(receipt(1, 1, segments=[segment]))
                self.assertEqual(counts.tally(rec, S)[0], {"unavailable": why})

    def test_token_ranges_are_covered_as_each_token_was(self):
        targets = {(S, 1): [(4, 9), (0, 5)]}
        self.assertTrue(replay.covered(targets, S, 1, [(0, 9)]))
        self.assertFalse(replay.covered(targets, S, 1, [(0, 10)]))
        self.assertFalse(replay.covered({(S, 1): [(0, 4), (5, 9)]}, S, 1, [(0, 9)]))
        self.assertTrue(replay.covered(targets, S, 1, []))

    def test_a_span_of_a_long_run_list_needs_no_limit(self):
        run_list = [{"len": BILLION, "kind": "typed", "day": 0}, {"len": 2, "kind": "typed", "day": 0},
                    {"len": BILLION, "kind": "pasted", "day": 1}]
        self.assertEqual(replay.inherit_span(run_list, BILLION - 1, 4),
                         [{"len": 3, "kind": "typed", "day": 0}, {"len": 1, "kind": "pasted", "day": 1}])
        self.assertIsNone(replay.inherit_span(run_list, 2 * BILLION, 3))

    def test_the_limit_is_on_the_state_not_on_one_receipt(self):
        with mock.patch.object(replay, "UNIT_LIMIT", 8):
            at = replay.Replayer(record(receipt(1, 5), receipt(2, 3))).replay(S)
            self.assertEqual(len(at.units), 8)
            self.assertEqual(reason(record(receipt(1, 5), receipt(2, 4))), "overLimit")
            # What a receipt deletes counts for it.
            swapped = replay.Replayer(record(receipt(1, 8), receipt(2, 8, dl=8))).replay(S)
            self.assertEqual(len(swapped.units), 8)

    def test_a_range_outside_the_state_decides_before_the_limit(self):
        with mock.patch.object(replay, "UNIT_LIMIT", 8):
            self.assertEqual(reason(record(receipt(1, 5), receipt(2, 8, dl=1, pos=5))), "unreplayable")


def case_record(*receipts, more=()):
    """A record with openings, as runs and the timeline read one."""
    streams = [{"streamId": S, "from": None, "device": None, "checkpoints": [], "pending": list(receipts)}]
    return replay.record_from_case({"recordId": "r", "streams": streams + list(more)})


def runs_reason(rec):
    with unittest.TestCase().assertRaises(replay.Unavailable) as e:
        runs.Replay(rec, runs.RUNS).state(S)
    return e.exception.reason


class RunsLimit(unittest.TestCase):
    def test_a_states_words_are_held_to_the_limit(self):
        with mock.patch.object(replay, "UNIT_LIMIT", 8):
            at = case_record(receipt(1, 5, text="abcde"), receipt(2, 3, text="fgh"))
            self.assertEqual(len(runs.Replay(at, runs.RUNS).state(S)), 8)
            past = case_record(receipt(1, 5, text="abcde"), receipt(2, 4, text="fghi"))
            self.assertEqual(runs_reason(past), "overLimit")
            self.assertEqual(timeline.timeline(past, S), {"unavailable": "overLimit"})

    def test_a_bar_is_a_length_and_never_counts_toward_the_limit(self):
        with mock.patch.object(replay, "UNIT_LIMIT", 8):
            rec = case_record(receipt(1, 8, text="abcdefgh"), receipt(2, BILLION, opening="missing"),
                              receipt(3, BILLION, opening="redacted"))
            self.assertEqual(len(runs.Replay(rec, runs.RUNS).state(S)), 8 + 2 * BILLION)
            self.assertEqual(timeline.timeline(rec, S)["length"], 8 + 2 * BILLION)

    def test_adoptions_that_double_the_words_stop_at_the_limit(self):
        named = {"streamId": S2, "from": None, "device": None, "checkpoints": [],
                 "pending": [receipt(1, 5, text="abcde")]}
        adopt = {"kind": "arrived", "wordless": True, "from": {"recordId": "r", "streamId": S2, "seq": 1, "len": 5}}
        rec = case_record(receipt(1, 5, **adopt), receipt(2, 5, **adopt), more=[named])
        self.assertEqual(len(runs.Replay(rec, runs.RUNS).state(S)), 10)
        with mock.patch.object(replay, "UNIT_LIMIT", 8):
            self.assertEqual(runs_reason(rec), "overLimit")
            # The main line passes into the adopted state and keeps the stream's own words beside it.
            self.assertEqual(timeline.timeline(rec, S), {"unavailable": "overLimit"})

    def test_a_range_outside_the_state_and_a_length_at_2_53_decide_before_the_limit(self):
        with mock.patch.object(replay, "UNIT_LIMIT", 8):
            outside = case_record(receipt(1, 5, text="abcde"), receipt(2, 4, text="fghi", pos=6))
            self.assertEqual(runs_reason(outside), "unreplayable")
            self.assertEqual(timeline.timeline(outside, S), {"unavailable": "unreplayable"})
            big = (1 << 53) - 9
            long = case_record(receipt(1, big, opening="missing"), receipt(2, 9, text="abcdefghi"))
            self.assertEqual(runs_reason(long), "unreplayable")


if __name__ == "__main__":
    unittest.main()
