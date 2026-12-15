"""The word rule (the spec, §6.3 Words): every spec/word-count.json case, the
rule's own edges, and dustverify/wordtables.py's General_Category classes
against Python's unicodedata where that is Unicode 16.0 too."""

import json
import os
import sys
import unicodedata
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import words  # noqa: E402
from dustverify.wordtables import ENDS, EXTENDS, LETTER, PREPEND, SPACE  # noqa: E402


class WordCount(unittest.TestCase):
    def test_every_case(self):
        with open(os.path.join(ROOT, "spec", "word-count.json"), encoding="utf-8") as f:
            cases = json.load(f)["cases"]
        self.assertEqual(len(cases), 65)
        for i, c in enumerate(cases):
            with self.subTest(i=i, covers=c["covers"]):
                self.assertEqual(words.count(c["text"]), c["words"])


class Rule(unittest.TestCase):
    def test_starts_are_utf16_offsets(self):
        self.assertEqual(words.words([0xD83D, 0xDE00, 0x20, 0x61, 0x20, 0xD835, 0xDC00, 0x62]), [3, 5])

    def test_a_prepend_joins_what_follows(self):
        # U+0600 is Cf but a prepend, so what follows joins its cluster, and the starter, no
        # letter, decides it.
        self.assertEqual(words.count("\u0600a"), 0)
        # A space after a prepend joins it, so it ends no word: the prepend's word runs on to b.
        self.assertEqual(words.words([0x61, 0x20, 0x600, 0x20, 0x62]), [0, 2])

    def test_nothing_joins_an_ends_starter_and_an_ends_joins_nothing(self):
        # U+093E is Mc and Alphabetic: after a control it starts a cluster of its own, a letter.
        self.assertEqual(words.count("\u0007\u093e"), 1)
        # A line feed doesn't join the prepend before it, so it ends that word.
        self.assertEqual(words.count("b\u0600\na"), 2)

    def test_the_spacing_marks_that_dont_extend(self):
        # U+102B is Mc and Alphabetic but on the spec's list: after a space it starts a word.
        self.assertEqual(words.count(" \u102b"), 1)
        self.assertEqual(words.count(" \u102d"), 0)  # U+102D is Grapheme_Extend: it rides on the space

    def test_the_three_listed_extenders(self):
        for cp in (0x200D, 0x0E33, 0x0EB3):
            with self.subTest(hex(cp)):
                self.assertTrue(words.classes(cp) & EXTENDS)
        self.assertEqual(words.count(" \u0e33"), 0)  # a letter, but it rides on the space

    def test_information_separators_arent_whitespace(self):
        # U+001C..U+001F are Python whitespace but not White_Space: they're ends, so they part
        # clusters, but they don't end a word.
        self.assertEqual(words.count("a\u001cb"), 1)
        self.assertFalse(words.classes(0x1C) & SPACE)

    def test_an_unpaired_surrogate_is_a_code_point_of_its_own(self):
        self.assertEqual(words.words([0x61, 0xD800, 0x62]), [0])
        self.assertEqual(words.words([0xDC00, 0x20, 0x61]), [2])
        self.assertEqual(words.classes(0xD800), 0)


@unittest.skipUnless(unicodedata.unidata_version == "16.0.0", "needs Python's tables at Unicode 16.0")
class Tables(unittest.TestCase):
    def test_the_general_categories_agree_with_unicodedata(self):
        # The spec's Mc code points that don't extend, as §6.3 lists them.
        not_extends = {0x102B, 0x102C, 0x1038, 0x1062, 0x1063, 0x1064, 0x1083, 0x108F, 0x1A61, 0x1A63,
                       0x1A64, 0xAA7B, 0xAA7D, 0x11720, 0x11721}
        not_extends |= set(range(0x1067, 0x106E)) | set(range(0x1087, 0x108D)) | set(range(0x109A, 0x109D))
        for cp in range(0x110000):
            c, cat = words.classes(cp), unicodedata.category(chr(cp))
            if cat[0] == "N" and not c & LETTER:
                self.fail("U+%04X is %s but no letter or number" % (cp, cat))
            if cat == "Mc" and bool(c & EXTENDS) == (cp in not_extends):
                self.fail("U+%04X is Mc and extends as the spec's list doesn't say" % cp)
            if cat in ("Cc", "Cf", "Zl", "Zp") and not c & (EXTENDS | PREPEND | ENDS):
                self.fail("U+%04X is %s but neither extends, prepend nor ends" % (cp, cat))
            if c & ENDS and cat not in ("Cc", "Cf", "Zl", "Zp"):
                self.fail("U+%04X is an ends but %s" % (cp, cat))
            if bin(c & (EXTENDS | PREPEND | ENDS)).count("1") > 1:
                self.fail("U+%04X is in two classes" % cp)


if __name__ == "__main__":
    unittest.main()
