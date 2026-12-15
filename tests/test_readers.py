"""The readers on records built by hand: long chains of `from`s (the spec, §6
Reading a record and §11 Security considerations) and a restored copy's
timeline (§5.2 The copy chain, §6.5 Timeline)."""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from dustverify import codec, counts, replay, runs, timeline  # noqa: E402

R = "00000000-0000-4000-8000-000000000001"
A = "aaaaaaaa-1111-4111-8111-111111111111"
B = "bbbbbbbb-1111-4111-8111-111111111111"
T = 1761400020


def stream(stream_id, receipts, recorder, device, frm=None, link=None):
    length, checkpoints = frm["len"] if frm else 0, []
    for r in receipts:
        length += r["insLen"] - r["del"]
        checkpoints.append({"lenAfter": length, "receipts": [r]})
    out = {"streamId": stream_id, "recorderId": recorder, "from": frm, "device": device,
           "checkpoints": checkpoints, "pending": []}
    if link is not None:
        out["link"] = link
    return out


def typed(seq, pos, text, t=T):
    return {"seq": seq, "t": t, "kind": "typed", "pos": pos, "del": 0, "insLen": len(text), "text": text}


def adopted(seq, own_len, frm, t=T):
    return {"seq": seq, "t": t, "kind": "arrived", "pos": 0, "del": own_len, "insLen": frm["len"],
            "wordless": True, "from": frm}


def handoffs(turns):
    """Two devices taking turns: each adopts the other's last state by
    reference in place of its own, then types a word. Returns (record, head)."""
    receipts = {A: [typed(1, 0, "one ")], B: []}
    length = {A: 4, B: 0}
    cur, other = B, A
    for turn in range(turns):
        t = T + 60 * (turn + 1)
        frm = {"recordId": R, "streamId": other, "seq": len(receipts[other]), "len": length[other]}
        receipts[cur].append(adopted(len(receipts[cur]) + 1, length[cur], frm, t))
        receipts[cur].append(typed(len(receipts[cur]) + 1, frm["len"], "two ", t + 1))
        length[cur] = frm["len"] + 4
        cur, other = other, cur
    case = {"recordId": R, "streams": [stream(A, receipts[A], "recorder-a", "Mac"),
                                       stream(B, receipts[B], "recorder-b", "iPad")]}
    return replay.record_from_case(case), other


def joins(count):
    """`count` streams, each joined from the one before and typing one word.
    Returns (record, head)."""
    ids = ["%08d-1111-4111-8111-111111111111" % i for i in range(count)]
    streams = []
    for i, sid in enumerate(ids):
        frm = {"recordId": R, "streamId": ids[i - 1], "seq": 1, "len": 2 * i} if i else None
        streams.append(stream(sid, [typed(1, 2 * i, "w ", T + i)], "recorder-%d" % i, "Mac", frm))
    return replay.record_from_case({"recordId": R, "streams": streams}), ids[-1]


def started(cls, method):
    """Patches `cls.method`, a replay of one key, to list the keys it starts."""
    keys = []
    inner = getattr(cls, method)

    def wrapper(self, key, *rest):
        keys.append(key)
        return inner(self, key, *rest)
    return mock.patch.object(cls, method, wrapper), keys


class Handoffs(unittest.TestCase):
    def test_a_short_chain_of_handoffs_reads_as_its_words(self):
        record, head = handoffs(3)
        text = "one two two two "
        self.assertEqual(codec.from_utf16([u.cu for u in replay.Replayer(record, words=True).replay(head).units]),
                         text)
        self.assertEqual(runs.Replay(record, runs.STRICT).state(head).text(), text)
        out, units = counts.tally(record, head)
        self.assertEqual((out["typed"], out["kept"], out["words"]), (4, 4, 4))
        self.assertEqual(codec.from_utf16(units), text)
        played = timeline.timeline(record, head)
        self.assertEqual(played["length"], len(text))
        self.assertEqual([(f["streamId"], f["seq"], f["kind"]) for f in played["frames"]],
                         [(A, 1, "typed"), (B, 1, "arrived"), (B, 2, "typed"), (A, 2, "arrived"), (A, 3, "typed"),
                          (B, 3, "arrived"), (B, 4, "typed")])

    def test_a_state_a_from_names_is_replayed_once_however_often_it_is_named(self):
        record, head = handoffs(40)
        for cls, method, read in ((replay.Replayer, "_replay", lambda: counts.tally(record, head)[0]["typed"]),
                                  (runs.Replay, "_state", lambda: len(runs.Replay(record, runs.RUNS).state(head)))):
            with self.subTest(cls.__name__):
                patch, keys = started(cls, method)
                with patch:
                    self.assertEqual(read(), 41 if cls is replay.Replayer else 164)
                self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len(timeline.timeline(record, head)["frames"]), 81)


class DeepChains(unittest.TestCase):
    def test_two_thousand_joined_streams_read_without_running_out_of_stack(self):
        record, head = joins(2000)
        self.assertEqual(len(replay.Replayer(record).replay(head).units), 4000)
        self.assertEqual(runs.Replay(record, runs.STRICT).state(head).text(), "w " * 2000)
        played = timeline.timeline(record, head)
        self.assertEqual((played["length"], len(played["frames"])), (4000, 2000))

    def test_a_tally_reads_through_more_joins_than_the_stack_is_deep(self):
        record, head = joins(sys.getrecursionlimit() + 100)
        self.assertEqual(counts.tally(record, head)[0]["typed"], sys.getrecursionlimit() + 100)

    def test_handoffs_past_the_stack_depth_play_as_a_timeline(self):
        turns = sys.getrecursionlimit() + 100
        record, head = handoffs(turns)
        self.assertEqual(len(timeline.timeline(record, head)["frames"]), 2 * turns + 1)

    def test_a_from_that_comes_back_to_itself_is_unreplayable(self):
        record, head = joins(3)
        first = record["streams"][0]
        first["from"] = {"recordId": R, "streamId": head, "seq": 1, "len": 6}
        with self.assertRaises(replay.Unavailable) as e:
            replay.Replayer(record).replay(head)
        self.assertEqual(e.exception.reason, "unreplayable")
        with self.assertRaises(replay.Unavailable):
            runs.Replay(record, runs.RUNS).state(head)
        self.assertEqual(timeline.timeline(record, head), {"unavailable": "unreplayable"})
        self.assertEqual(counts.tally(record, head)[0], {"unavailable": "unreplayable"})


class RestoredCopy(unittest.TestCase):
    """A restored copy holds its original's streams, whose `from`s still name
    the original record."""

    COPY = "00000000-0000-4000-8000-000000000002"
    OWN = "cccccccc-1111-4111-8111-111111111111"

    def played(self, arrived):
        original = {"recordId": R, "copyOf": None}
        case = {"recordId": self.COPY, "streams": [
            stream(A, [typed(1, 0, "Hello")], "recorder-a", "Mac", link=original),
            stream(B, [arrived, typed(2, 5, "!", T + 70)], "recorder-b", "iPad", link=original),
            stream(self.OWN, [], "recorder-c", "Mac", frm={"recordId": R, "streamId": B, "seq": 2, "len": 6},
                   link={"recordId": self.COPY, "copyOf": R})]}
        out = timeline.timeline(replay.record_from_case(case), self.OWN)
        return {(f["streamId"], f["seq"]): f["entry"] for f in out["frames"]}

    def test_an_adoption_within_the_copy_chain_names_the_device_it_replaced(self):
        frm = {"recordId": R, "streamId": A, "seq": 1, "len": 5}
        self.assertEqual(self.played(adopted(1, 0, frm, T + 60))[(B, 1)], {"kind": "replaced", "device": "Mac"})

    def test_an_embedded_arrived_within_the_copy_chain_names_its_device_too(self):
        embedded = dict(typed(1, 0, "Hello", T + 60), kind="arrived",
                        **{"from": {"recordId": R, "streamId": A, "seq": 1, "len": 5}})
        self.assertEqual(self.played(embedded)[(B, 1)], {"kind": "replaced", "device": "Mac"})

    def by_arrival(self, record_named):
        embedded = dict(typed(1, 0, "Hello", T + 60), kind="arrived",
                        **{"from": {"recordId": record_named, "streamId": A, "seq": 1, "len": 5}})
        original = {"recordId": R, "copyOf": None}
        case = {"recordId": self.COPY, "streams": [
            stream(A, [typed(1, 0, "Hello")], "recorder-a", "Mac", link=original),
            stream(B, [embedded], "recorder-b", "iPad", link={"recordId": self.COPY, "copyOf": R})]}
        return counts.tally(replay.record_from_case(case), B)[0]["byArrival"]

    def test_a_tally_names_the_device_of_an_arrival_from_within_the_copy_chain(self):
        """This checker's reading for an embedded `arrived` (docs/readers.md, "A `from` and the copy chain")."""
        self.assertEqual(self.by_arrival(R), [{"kind": "arrived", "words": 1, "device": "Mac"}])
        self.assertEqual(self.by_arrival("00000000-0000-4000-8000-000000000003"), [{"kind": "arrived", "words": 1}])

    def test_a_from_naming_a_record_outside_the_chain_still_names_no_device(self):
        embedded = dict(typed(1, 0, "Hello", T + 60), kind="arrived",
                        **{"from": {"recordId": "00000000-0000-4000-8000-000000000003", "streamId": A, "seq": 1,
                                    "len": 5}})
        self.assertEqual(self.played(embedded)[(B, 1)], {"kind": "replaced", "device": None})


if __name__ == "__main__":
    unittest.main()
