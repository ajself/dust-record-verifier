"""Runs (the spec, §6.1 Replay) and timeline sittings (§6.5 Timeline), on the
rules the spec states outright."""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from dustverify import codec, corpus, runs, timeline  # noqa: E402
from dustverify.replay import Unavailable  # noqa: E402
from dustverify.runs import Text  # noqa: E402


def words(s):
    return Text.words(codec.utf16_units(s))


def receipt(insert, ins_len, kind="typed", pos=0, dl=0):
    return {"seq": 1, "t": 0, "kind": kind, "pos": pos, "del": dl, "insLen": ins_len, "_insert": insert}


class Runs(unittest.TestCase):
    def test_adjacent_words_and_same_kind_bars_join(self):
        t = Text().extend(words("ab")).extend(words("c")).extend(Text.bar(2, True)).extend(Text.bar(3, True))
        t.extend(Text.bar(1, False))
        self.assertEqual(t.runs(), [{"text": "abc"}, {"bar": 5, "redacted": True}, {"bar": 1, "redacted": False}])

    def test_a_splice_inside_a_bar_splits_it(self):
        t = Text.bar(6, True).splice(2, 1, words("x"))
        self.assertEqual(t.runs(), [{"bar": 2, "redacted": True}, {"text": "x"}, {"bar": 3, "redacted": True}])
        self.assertEqual(len(t), 6)

    def test_openings_as_runs(self):
        self.assertEqual(runs.inserted(receipt(("missing",), 4), runs.RUNS).runs(),
                         [{"bar": 4, "redacted": False}])
        self.assertEqual(runs.inserted(receipt(("redacted",), 4), runs.RUNS).runs(),
                         [{"bar": 4, "redacted": True}])
        partial = ("partial", [("text", codec.utf16_units("a")), ("bar", 2), ("text", codec.utf16_units("b"))])
        self.assertEqual(runs.inserted(receipt(partial, 4), runs.RUNS).runs(),
                         [{"text": "a"}, {"bar": 2, "redacted": True}, {"text": "b"}])

    def test_insLen_zero_inserts_nothing_whatever_its_opening_holds(self):
        label = receipt(("full", codec.utf16_units("draft")), 0, kind="label")
        self.assertEqual(len(runs.inserted(label, runs.RUNS)), 0)

    def test_a_bar_is_held_to_insLen_and_stops_as_soon_as_it_passes(self):
        def segments():
            yield ("bar", codec.MAX_INT - 1)
            raise AssertionError("read past the run that passed insLen")
        with self.assertRaises(Unavailable):
            runs.inserted(receipt(("partial", segments()), 6), runs.RUNS)
        with self.assertRaises(Unavailable):
            runs.inserted(receipt(("partial", [("bar", 5)]), 6), runs.RUNS)

    def test_a_length_that_reaches_2_53_fails(self):
        state = Text.bar(codec.MAX_INT - 2, False)
        self.assertEqual(len(runs.place(state, receipt(None, 1), Text.bar(1, False))), codec.MAX_INT - 1)
        with self.assertRaises(Unavailable):
            runs.place(state, receipt(None, 2), Text.bar(2, False))

    def test_a_range_outside_the_state_fails(self):
        with self.assertRaises(Unavailable):
            runs.place(words("ab"), receipt(None, 0, pos=1, dl=2), Text())


class OpeningsRows(unittest.TestCase):
    """A checkpoint held under several openings rows (the spec, §3.7 Merging
    openings), on the corpus's runs case whose every opening is held."""

    @classmethod
    def setUpClass(cls):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "spec", "record.json")
        with open(path, encoding="utf-8") as f:
            cases = json.load(f)["replay"]
        cls.case = next(c for c in cases if c["op"] == "runs" and "when every opening is held" in c["name"])

    def read(self, rows, mode=runs.RUNS):
        """The case's state with its first checkpoint's openings blob replaced by `rows(blob)`."""
        streams, checkpoints, openings = corpus._replay_rows(self.case)
        first = min(checkpoints, key=lambda r: r["idx"])
        held = next(o for o in openings if o["checkpointId"] == first["id"])
        openings.remove(held)
        openings += [dict(held, openings=blob) for blob in rows(held["openings"])]
        q = self.case["query"]
        return runs.Replay(runs.record_from_rows(streams, checkpoints, openings), mode).state(q["streamId"], q["seq"])

    def test_identical_forms_count_once(self):
        self.assertEqual(self.read(lambda held: [held, held]).runs(), self.case["expected"]["runs"])

    def test_forms_that_dont_merge_read_as_no_openings_row_a_bar_of_insLen(self):
        def other_words(held):
            forms = codec.parse_openings_blob(bytes.fromhex(held))
            forms[0] = ("full", forms[0][1], b"HELLO")
            return [held, b"".join(codec.encode_opening(o) for o in forms).hex()]
        no_row = self.read(lambda held: []).runs()
        self.assertEqual(no_row[0]["redacted"], False)
        for name, rows in (("another count", lambda held: [held, "00"]),
                           ("a form that won't read", lambda held: [held, "ff"]), ("other words", other_words)):
            with self.subTest(name):
                self.assertEqual(self.read(rows).runs(), no_row)

    def test_a_replay_that_needs_every_word_fails_on_forms_that_dont_merge(self):
        with self.assertRaises(Unavailable) as e:
            self.read(lambda held: [held, "00"], runs.STRICT)
        self.assertEqual(e.exception.reason, "wordsMissing")

    def test_a_lone_form_that_wont_read_still_fails(self):
        with self.assertRaises(Unavailable) as e:
            self.read(lambda held: ["ff"])
        self.assertEqual(e.exception.reason, "unreplayable")


class Sittings(unittest.TestCase):
    @staticmethod
    def split(ts):
        frames = [({"t": t, "sitting": None}, counted) for t, counted in ts]
        out = timeline._sittings(frames)
        return out, [f["sitting"] for f, _ in frames]

    def test_exactly_1800_s_stays_one_sitting_and_1801_splits(self):
        out, which = self.split([(0, True), (1800, True), (3601, True)])
        self.assertEqual(which, [0, 0, 1])
        self.assertEqual(out[0], {"first": 0, "last": 1800, "frames": [0, 2]})

    def test_a_clock_step_back_never_splits(self):
        out, which = self.split([(5000, True), (100, True), (1900, True)])
        self.assertEqual(which, [0, 0, 0])
        self.assertEqual((out[0]["first"], out[0]["last"]), (5000, 1900))

    def test_an_adoption_neither_starts_nor_extends_a_sitting(self):
        out, which = self.split([(0, True), (9000, False), (9010, True)])
        self.assertEqual(which, [0, 0, 1])
        self.assertEqual(out[0], {"first": 0, "last": 0, "frames": [0, 2]})


if __name__ == "__main__":
    unittest.main()
