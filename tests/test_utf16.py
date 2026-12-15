"""The UTF-16 length of stored bytes (the spec, Appendix E.2 Text and units):
WHATWG's UTF-8 decode without BOM handling, one U+FFFD per maximal ill-formed
subpart."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from dustverify import codec  # noqa: E402

# The spec's own examples, then a few that follow from the same rule.
CASES = [
    ("e69b", 1),          # cut short: one subpart
    ("f09f98", 1),        # cut short: one subpart
    ("eda080", 3),        # a surrogate's bytes: ED A0 is ill-formed, so three
    ("c080", 2),          # an overlong lead: two
    ("efbbbf41", 2),      # a leading U+FEFF is kept as one unit
    ("41e69b42", 3),      # a cut-short sequence between ASCII
    ("f09f9880", 2),      # a whole astral scalar is a surrogate pair
    ("80", 1),            # a stray continuation byte
    ("f8", 1),            # a byte that never leads
    ("", 0),
]


class Utf16Length(unittest.TestCase):
    def test_cases(self):
        for hexbytes, units in CASES:
            with self.subTest(hexbytes):
                self.assertEqual(codec.utf16_len_of_utf8(bytes.fromhex(hexbytes)), units)


if __name__ == "__main__":
    unittest.main()
