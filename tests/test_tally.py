"""The tally's redacted openings, words typed and redaction totals
(the spec, §6.4 Counts), on the rules the spec states outright."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from dustverify import codec, counts, replay, runs  # noqa: E402

S = "11111111-1111-4111-8111-111111111111"
T = 1761400020


def redact(seq, targets, words, utf16_len=1):
    return {"seq": seq, "t": T, "kind": "redact", "pos": 0, "del": 0, "insLen": 0, "wordless": True,
            "redact": {"targets": [{"streamId": S, "seq": s, "tokenFrom": a, "tokenTo": b} for s, a, b in targets],
                       "utf16Length": utf16_len, "words": words}}


def tally(receipts, pending=()):
    case = {"recordId": "f625299e-f4ff-5bb9-ace2-4d2a1c30e4a0",
            "streams": [{"streamId": S, "from": None, "device": "Mac",
                         "checkpoints": [{"lenAfter": 0, "receipts": receipts}] if receipts else [],
                         "pending": list(pending)}]}
    # Checkpoint lengths aren't what these tests are about: drop the check.
    record = replay.record_from_case(case)
    for r in record["streams"][0]["receipts"]:
        r.pop("_lenAfter", None)
    return counts.tally(record, S)[0]


class Holds(unittest.TestCase):
    def test_words_typed_and_redaction_totals_hold_at_2_53(self):
        big = codec.MAX_INT - 1
        out = tally([redact(1, [], big), redact(2, [], big)])
        self.assertEqual(out["typed"], codec.MAX_INT)
        self.assertEqual(out["redacted"], {"passages": 2, "words": codec.MAX_INT})

    def test_below_the_hold_the_sum_is_exact(self):
        out = tally([redact(1, [], codec.MAX_INT - 3), redact(2, [], 2)])
        self.assertEqual(out["typed"], codec.MAX_INT - 1)


class RedactedOpenings(unittest.TestCase):
    def test_a_full_redaction_needs_a_target_and_a_pending_one_covers_it(self):
        typed = {"seq": 1, "t": T, "kind": "typed", "pos": 0, "del": 0, "insLen": 3, "opening": "redacted"}
        cut = {"seq": 2, "t": T, "kind": "typed", "pos": 0, "del": 3, "insLen": 0}
        self.assertEqual(tally([typed, cut]), {"unavailable": "wordsRedacted"})
        out = tally([typed, cut], [redact(3, [(1, 0, 1)], 1)])
        self.assertEqual((out["typed"], out["words"]), (1, 0))

    def test_a_partial_opening_of_the_wrong_length_is_a_mismatch_even_uncovered(self):
        r = {"seq": 1, "t": T, "kind": "typed", "pos": 0, "del": 0, "insLen": 3,
             "segments": [{"kept": "a"}, {"withheld": 1, "tokens": 1}]}
        self.assertEqual(tally([r]), {"unavailable": "lengthMismatch"})

    def test_a_redo_putting_back_a_withheld_unit_keeps_it_withheld_whatever_its_opening(self):
        typed = {"seq": 1, "t": T, "kind": "typed", "pos": 0, "del": 0, "insLen": 2,
                 "segments": [{"withheld": 2, "tokens": 1}]}
        cut = {"seq": 2, "t": T, "kind": "typed", "pos": 0, "del": 2, "insLen": 0}
        redo = {"seq": 3, "t": T, "kind": "redo", "pos": 0, "del": 0, "insLen": 2, "text": "hi"}
        self.assertEqual(tally([typed, cut, redo, redact(4, [(1, 0, 1)], 1)]), {"unavailable": "wordsRedacted"})


class OpeningLengths(unittest.TestCase):
    """Words whose UTF-16 length isn't insLen are a length mismatch, at insLen 0 too."""

    def test_a_receipt_inserting_nothing_whose_opening_holds_words_is_a_mismatch(self):
        typed = {"seq": 1, "t": T, "kind": "typed", "pos": 0, "del": 0, "insLen": 2, "text": "hi"}
        cut = {"seq": 2, "t": T, "kind": "typed", "pos": 0, "del": 2, "insLen": 0, "text": "x"}
        self.assertEqual(tally([typed, cut]), {"unavailable": "lengthMismatch"})
        record = replay.record_from_case({"recordId": "r", "streams": [
            {"streamId": S, "from": None, "device": None, "checkpoints": [], "pending": [typed, cut]}]})
        with self.assertRaises(replay.Unavailable) as e:
            runs.Replay(record, runs.STRICT).state(S)
        self.assertEqual(e.exception.reason, "lengthMismatch")

    def test_a_label_seals_its_label_and_inserts_nothing(self):
        typed = {"seq": 1, "t": T, "kind": "typed", "pos": 0, "del": 0, "insLen": 2, "text": "hi"}
        label = {"seq": 2, "t": T, "kind": "label", "pos": 0, "del": 0, "insLen": 0, "text": "draft"}
        self.assertEqual(tally([typed, label])["words"], 1)

    def test_a_deletion_with_no_words_needs_no_opening(self):
        typed = {"seq": 1, "t": T, "kind": "typed", "pos": 0, "del": 0, "insLen": 2, "text": "hi"}
        cut = {"seq": 2, "t": T, "kind": "typed", "pos": 0, "del": 2, "insLen": 0, "opening": "missing"}
        self.assertEqual(tally([typed, cut])["words"], 0)


if __name__ == "__main__":
    unittest.main()
