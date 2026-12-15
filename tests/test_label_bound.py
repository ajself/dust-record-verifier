"""Step 3's bound on a `label`'s redacted runs (the spec, §5.4.3 Step 3),
on the rules the spec states outright."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from dustverify import codec  # noqa: E402
from dustverify.verify import _opening_finding, _redact_targets  # noqa: E402

S = "1f2e3d4c-5b6a-4978-8a9b-0c1d2e3f4a5b"
SALT = bytes(range(16))
LABEL = codec.utf8("ab cd")  # tokens "ab", " ", "cd"


class _State:
    def __init__(self, receipts):
        self.walked = [(1, None, receipts)]


def redact(seq, targets, utf16_len):
    ext = codec.enc_ext_spec({"redact": {"targets": [{"streamId": S, "seq": s, "tokenFrom": a, "tokenTo": b}
                                                     for s, a, b in targets],
                                         "utf16Length": utf16_len, "words": 1}})
    return codec.parse_receipt(codec.encode_receipt(seq, 0, "redact", 0, 0, 0, codec.EMPTY_SEAL, ext))


def label_with_run(run_length):
    """The label's receipt and a partial opening redacting "ab" as one run."""
    seal = codec.seal_words(SALT, LABEL)
    rc = codec.parse_receipt(codec.encode_receipt(2, 0, "label", 0, 0, 0, seal, codec.ext_encode([])))
    o = codec.make_partial(SALT, LABEL, [(0, 1)])
    o = ("partial", [("run", g[1], run_length, g[3]) if g[0] == "run" else g for g in o[1]])
    return rc, o


class LabelBound(unittest.TestCase):
    def finding(self, receipts, run_length):
        targets, bounds = _redact_targets([_State(receipts)])
        rc, o = label_with_run(run_length)
        return _opening_finding(S, rc, o, targets, bounds)

    def test_a_receipt_naming_the_label_twice_counts_its_length_once(self):
        r = redact(9, [(2, 0, 1), (2, 2, 3)], 3)
        self.assertIsNone(self.finding([r], 3))
        self.assertEqual(self.finding([r], 4), "altered")

    def test_two_receipts_naming_the_label_add_their_lengths(self):
        self.assertIsNone(self.finding([redact(9, [(2, 0, 1)], 2), redact(10, [(2, 0, 1)], 2)], 4))

    def test_a_receipt_naming_another_receipt_adds_nothing(self):
        self.assertEqual(self.finding([redact(9, [(2, 0, 1)], 2), redact(10, [(3, 0, 1)], 50)], 3), "altered")

    def test_the_floor_is_one_unit_per_token(self):
        self.assertIsNone(self.finding([redact(9, [(2, 0, 1)], 5)], 1))
        self.assertEqual(self.finding([redact(9, [(2, 0, 1)], 5)], 0), "altered")

    def test_with_no_receipt_naming_it_the_targets_check_decides(self):
        self.assertEqual(self.finding([], 99), "wordsUnavailable")
        self.assertEqual(self.finding([], 0), "altered")


if __name__ == "__main__":
    unittest.main()
