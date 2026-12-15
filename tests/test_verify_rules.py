"""Rules of verification steps 2-7 (the spec, §5.4 The steps and §9.4 Step 7)
that no corpus case isolates, over small records built and signed here."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from dustverify import codec, ed25519, statements  # noqa: E402
from dustverify.verify import _covered, _opening_finding, _redact_targets, verify  # noqa: E402

SECRET = bytes(range(32))
PUBLIC = ed25519.public_key(SECRET)
KEYS = [PUBLIC.hex()]

RECORD = "0a000000-0000-4000-8000-000000000001"
OTHER_RECORD = "0a000000-0000-4000-8000-000000000002"
ENVELOPE = "0e000000-0000-4000-8000-000000000001"
OTHER_ENVELOPE = "0e000000-0000-4000-8000-000000000002"
A = "0a000000-0000-4000-8000-00000000000a"
B = "0a000000-0000-4000-8000-00000000000b"
RECORDER = "0c000000-0000-4000-8000-000000000001"
ACCOUNT, OTHER_ACCOUNT = "11" * 32, "22" * 32
BLIND = bytes(16)
NO_SUCH_HASH = "ab" * 32
DAY = 86400


def note_id(n):
    return "00000000-0000-4000-8000-%012x" % n


def genesis(stream, **ext):
    return codec.encode_genesis({"recordId": RECORD, "streamId": stream, "recorderId": RECORDER,
                                 "platform": "macos", "start": "new", "t": 0,
                                 "ext": dict({"device": "desk"}, **ext)})


def receipt(seq, kind="typed", del_=0, ins=0, ext=None):
    return codec.encode_receipt(seq, 0, kind, 0, del_, ins, codec.EMPTY_SEAL, codec.enc_ext_spec(ext))


def checkpoint(stream, idx, prev, first, bodies, len_after, full=True):
    """One checkpoint of wordless receipts, each opened as `0x00`."""
    hashes = [codec.receipt_hash(BLIND, b) for b in bodies]
    last = first + len(bodies) - 1
    commit = codec.minute_commit(0, BLIND)
    cp = {"idx": idx, "firstSeq": first, "lastSeq": last, "lenAfter": len_after, "prev": prev.hex(),
          "minuteCommit": commit.hex(), "receiptHashes": [h.hex() for h in hashes],
          "hash": codec.H(codec.checkpoint_hash_input(codec.uuid_bytes(stream), idx, prev, commit, first, last,
                                                      len_after, hashes)).hex()}
    if full:
        cp.update({"minute": 0, "minuteBlind": BLIND.hex(), "openings": "00" * len(bodies),
                   "receipts": [{"blind": BLIND.hex(), "hex": b.hex()} for b in bodies]})
    return cp


def stream(sid, steps, withheld=False, **ext):
    """A stream row. Each step is (receipts, lenAfter), a receipt its keyword
    arguments; seqs run on from 1 unless a receipt gives its own."""
    data = genesis(sid, **ext)
    prev, seq, cps = codec.H(data), 1, []
    for idx, (receipts, len_after) in enumerate(steps, 1):
        bodies = [receipt(**dict({"seq": seq + i}, **r)) for i, r in enumerate(receipts)]
        cps.append(checkpoint(sid, idx, prev, seq, bodies, len_after, full=not withheld))
        prev, seq = bytes.fromhex(cps[-1]["hash"]), seq + len(bodies)
    row = {"streamId": sid, "checkpoints": cps}
    row.update({"genesisHash": codec.H(data).hex()} if withheld else {"genesis": data.hex()})
    return row


def another_copy(cp, sid):
    """A second well-formed row of `cp`'s idx that differs from it."""
    return checkpoint(sid, cp["idx"], bytes.fromhex(cp["prev"]), cp["firstSeq"],
                      [receipt(cp["firstSeq"], del_=1)], cp["lenAfter"], full="receipts" in cp)


def signed(data):
    return {"hex": data.hex(), "signature": ed25519.sign(SECRET, data).hex()}


def note(n, sid, idx, checkpoint_hash, account=ACCOUNT):
    return signed(codec.encode_note({
        "keyId": codec.key_id(PUBLIC).hex(), "noteId": note_id(n), "acctTag": account, "recordId": RECORD,
        "streamId": sid, "idx": idx, "checkpointHash": checkpoint_hash, "serverTime": 5}))


def countersign(named, envelope=ENVELOPE, record=RECORD, server_time=2 * DAY):
    """`named`: {streamId: [note numbers]}."""
    return signed(statements.write_countersign({
        "keyId": codec.key_id(PUBLIC).hex(), "envelopeId": envelope, "recordId": record, "acctTag": ACCOUNT,
        "serverTime": server_time, "boundTime": DAY, "chainTags": [],
        "streams": [{"streamId": sid, "noteIds": [note_id(n) for n in sorted(named[sid])]}
                    for sid in sorted(named)]}))


def day_summary(rows, entries=()):
    """`entries`: (note number, streamId, idx, checkpointHash), each on day 7."""
    return signed(statements.write_day({
        "keyId": codec.key_id(PUBLIC).hex(), "envelopeId": ENVELOPE, "recordId": RECORD,
        "streams": [{"streamId": r["streamId"], "genesisHash": r["genesisHash"], "platform": "macos",
                     "device": "desk"} for r in sorted(rows, key=lambda r: r["streamId"])],
        "entries": [{"noteId": note_id(n), "streamId": sid, "idx": idx, "checkpointHash": h, "day": 7,
                     "live": False, "attested": False, "noteDigest": "00" * 32}
                    for n, sid, idx, h in sorted(entries)]}))


def run(rows, notes=(), keys=KEYS, form=None, **given):
    bundle = {"recordId": RECORD, "streams": list(rows), "notes": list(notes)}
    if form is None:
        return verify(bundle, keys)
    return verify(bundle, keys, None, None, dict({"envelopeId": ENVELOPE, "form": form}, **given))


def findings(out):
    return [(f["streamId"], f["idx"], f["kind"], f.get("seq"), f["noteId"]) for f in out["findings"]]


def altered(sid, idx):
    return (sid, idx, "altered", None, None)


class Walk(unittest.TestCase):
    def test_a_receipt_body_under_another_seq_is_altered(self):
        """Each body matches its seq, firstSeq up (the spec, §5.4.2 Step 2)."""
        row = stream(A, [([{}, {"seq": 3}], 0)])
        self.assertEqual(findings(run([row])), [altered(A, 1)])
        self.assertEqual(findings(run([stream(A, [([{}, {}], 0)])])), [])


class _Walked:
    def __init__(self, receipts):
        self.walked = [(1, None, receipts)]


def targets_of(*bodies):
    return _redact_targets([_Walked([codec.parse_receipt(b) for b in bodies])])


def naming(seq, token_from, token_to):
    return {"redact": {"targets": [{"streamId": A, "seq": seq, "tokenFrom": token_from, "tokenTo": token_to}],
                       "utf16Length": 1, "words": 1}}


class Openings(unittest.TestCase):
    def finding(self, body, opening, targets=({}, {})):
        return _opening_finding(A, codec.parse_receipt(body), opening, *targets)

    def test_only_an_arrived_with_a_from_may_open_empty_over_an_insert(self):
        """The empty-seal rule (the spec, §3.6 Openings)."""
        ext = {"from": {"recordId": RECORD, "streamId": B, "seq": 1, "len": 3}}
        self.assertIsNone(self.finding(receipt(2, "arrived", ins=3, ext=ext), ("none",)))
        self.assertEqual(self.finding(receipt(2, "typed", ins=3, ext=ext), ("none",)), "altered")
        self.assertEqual(self.finding(receipt(2, "arrived", ins=3), ("none",)), "altered")

    def test_a_full_redaction_needs_any_target_naming_its_receipt(self):
        """Even one that spans no token (the spec, §5.4.3 Step 3, "Redaction targets")."""
        body = receipt(2, ins=3)
        self.assertIsNone(self.finding(body, ("redacted",), targets_of(receipt(9, "redact", ext=naming(2, 0, 0)))))
        self.assertEqual(self.finding(body, ("redacted",), targets_of(receipt(9, "redact", ext=naming(3, 0, 1)))),
                         "wordsUnavailable")

    def test_targets_come_from_redact_receipts_only(self):
        """The spec, §5.4.3 Step 3, "Redaction targets"."""
        body = receipt(2, ins=3)
        self.assertEqual(self.finding(body, ("redacted",), targets_of(receipt(9, "typed", ext=naming(2, 0, 1)))),
                         "wordsUnavailable")
        self.assertIsNone(self.finding(body, ("redacted",), targets_of(receipt(9, "redact", ext=naming(2, 0, 1)))))

    def test_every_redacted_token_needs_a_target_range_over_it(self):
        """Ranges count together however they overlap or meet (the spec, §5.4.3 Step 3, "Redaction targets")."""
        for runs, ranges, covered in (([(0, 3)], [(0, 3)], True), ([(0, 3)], [(0, 2), (2, 3)], True),
                                      ([(0, 3)], [(2, 5), (0, 2)], True), ([(0, 3)], [(0, 1), (2, 3)], False),
                                      ([(0, 3)], [(0, 2)], False), ([(1, 2)], [(2, 9)], False),
                                      ([(1, 2), (4, 6)], [(0, 3), (4, 6)], True),
                                      ([(1, 2), (4, 6)], [(0, 3), (4, 5)], False),
                                      ([(0, 1)], [(0, 0), (1, 1)], False), ([(0, 1)], [], False), ([], [], True)):
            with self.subTest(runs=runs, ranges=ranges):
                self.assertEqual(_covered(runs, ranges), covered)


class Forks(unittest.TestCase):
    def test_a_fork_at_a_conflicting_idx_adds_no_second_finding(self):
        """None where step 2 already reads the idx altered (the spec, §5.4.4 Step 4, "Forks")."""
        row = stream(A, [([{}], 0)])
        row["checkpoints"].append(another_copy(row["checkpoints"][0], A))
        out = run([row], [note(1, A, 1, NO_SUCH_HASH)])
        self.assertEqual([n["verdict"] for n in out["notes"]], ["altered"])
        self.assertEqual(findings(out), [altered(A, 1)])


class Lengths(unittest.TestCase):
    """The spec, §5.4.6 Step 6."""

    def test_a_running_length_reaching_minus_2_53_is_altered(self):
        back = {"kind": "arrived", "ext": {"from": {"recordId": RECORD, "streamId": B, "seq": 1, "len": 0}}}
        top = codec.MAX_INT - 1
        row = stream(A, [([{"del_": top}, {"del_": 1}, dict(back, ins=top), dict(back, ins=1)], 0)])
        self.assertEqual(findings(run([row])), [altered(A, 1)])
        row = stream(A, [([{"del_": top}, dict(back, ins=top)], 0)])
        self.assertEqual(findings(run([row])), [])

    def test_a_genesis_from_that_wont_read_ends_the_replay_with_no_finding(self):
        unreadable = {"unknown": [{"tag": codec.EXT_FROM, "hex": "00"}]}
        self.assertEqual(findings(run([stream(A, [([{}], 5)], **unreadable)])), [])
        self.assertEqual(findings(run([stream(A, [([{}], 5)])])), [altered(A, 1)])

    def test_a_checkpoint_without_receipt_bodies_ends_the_replay(self):
        row = stream(A, [([{"ins": 5}], 5), ([{}], 5)])
        bare = stream(A, [([{"ins": 5}], 5)], withheld=True)["checkpoints"][0]
        self.assertEqual(bare["hash"], row["checkpoints"][0]["hash"])
        row["checkpoints"][0] = bare
        self.assertEqual(findings(run([row])), [])

    def test_a_fork_already_at_the_idx_leaves_it_altered_once(self):
        row = stream(A, [([{}], 5)])
        self.assertEqual(findings(run([row], [note(1, A, 1, NO_SUCH_HASH)])), [altered(A, 1)])

    def test_the_lengths_stop_at_their_first_finding(self):
        row = stream(A, [([{}], 5), ([{}], 9)])
        self.assertEqual(findings(run([row])), [altered(A, 1)])


class Reading(unittest.TestCase):
    """The first reading that holds decides, in the order the spec lists them
    (§9.4 Step 7, "Reading a statement")."""

    def reading(self, kind, given, form="full", keys=KEYS):
        return run([stream(A, [([{}], 0)])], keys=keys, form=form, **{kind: given})["statements"][kind]

    def test_another_envelope_before_another_record(self):
        both = countersign({A: [1]}, envelope=OTHER_ENVELOPE, record=OTHER_RECORD)
        self.assertEqual(self.reading("countersign", both), "otherEnvelope")
        self.assertEqual(self.reading("countersign", countersign({A: [1]}, record=OTHER_RECORD)), "otherRecord")

    def test_the_key_and_the_signature_before_another_envelope(self):
        other = countersign({A: [1]}, envelope=OTHER_ENVELOPE)
        self.assertEqual(self.reading("countersign", other), "otherEnvelope")
        self.assertEqual(self.reading("countersign", other, keys=[]), "unknownKey")
        self.assertEqual(self.reading("countersign", dict(other, signature="00" * 64)), "badSignature")

    def test_a_shape_countersignature_with_a_time_of_day_is_malformed_before_its_key_is_looked_up(self):
        timed = countersign({A: [1]}, server_time=2 * DAY + 1)
        self.assertEqual(self.reading("countersign", timed, form="shape", keys=[]), "malformed")
        self.assertEqual(self.reading("countersign", dict(timed, signature="00" * 64), form="shape"), "malformed")
        self.assertEqual(self.reading("countersign", timed, keys=[]), "unknownKey")

    def test_a_day_summary_in_a_full_envelope_is_malformed_before_its_key_is_looked_up(self):
        summary = day_summary([])
        self.assertEqual(self.reading("day", summary, keys=[]), "malformed")
        self.assertEqual(self.reading("day", dict(summary, signature="00" * 64)), "malformed")
        self.assertEqual(self.reading("day", summary, form="shape", keys=[]), "unknownKey")


class WithheldShare(unittest.TestCase):
    """A shape share's day summary against a withheld-genesis bundle (the spec, §9.4 Step 7)."""

    def test_an_entry_fork_at_an_idx_already_altered_adds_no_second_finding(self):
        row = stream(A, [([{}], 0)], withheld=True)
        row["checkpoints"].append(another_copy(row["checkpoints"][0], A))
        out = run([row], form="shape", day=day_summary([row], [(1, A, 1, NO_SUCH_HASH)]))
        self.assertEqual(out["statements"]["entries"], [{"noteId": note_id(1), "verdict": "altered"}])
        self.assertEqual(findings(out), [altered(A, 1)])

    def test_a_genesis_hash_that_isnt_32_bytes_is_altered_at_0_once(self):
        row = dict(stream(A, [([{}], 0)], withheld=True), genesisHash="ab")
        self.assertEqual(findings(run([row])), [altered(A, 0)])
        self.assertEqual(findings(run([row], form="shape")), [altered(A, 0)])

    def test_entries_tied_on_day_and_idx_cover_by_the_lower_note_id(self):
        row = stream(A, [([{}], 0)], withheld=True)
        at_1 = row["checkpoints"][0]["hash"]
        out = run([row], form="shape", day=day_summary([row], [(2, A, 1, at_1), (3, A, 1, at_1)]))
        self.assertEqual([e["verdict"] for e in out["statements"]["entries"]], ["witnessed", "witnessed"])
        self.assertEqual([e["noteId"] for e in out["coverage"]], [note_id(2)])

    def test_a_streams_forks_come_before_its_missing_notes(self):
        row = stream(A, [([{}], 0)], withheld=True)
        out = run([row], form="shape", day=day_summary([row], [(1, A, 1, NO_SUCH_HASH)]),
                  countersign=countersign({A: [9]}))
        self.assertEqual((out["statements"]["countersign"], out["statements"]["day"]), ("valid", "valid"))
        self.assertEqual(findings(out), [altered(A, 1), (A, None, "incomplete", None, note_id(9))])


class FullShare(unittest.TestCase):
    """A full share's countersignature (the spec, §9.4 Step 7, "The account" and "Completeness")."""

    def stopped_at_2(self):
        """Stream A with a conflict at idx 2, a witnessed note at 1 and, from
        another account, an unverified one at 2."""
        row = stream(A, [([{}], 0), ([{}], 0)])
        first, second = row["checkpoints"]
        row["checkpoints"].append(another_copy(second, A))
        return row, [note(1, A, 1, first["hash"]), note(2, A, 2, second["hash"], account=OTHER_ACCOUNT)]

    def test_only_witnessed_notes_are_compared_for_the_account(self):
        row, notes = self.stopped_at_2()
        out = run([row], notes, form="full", countersign=countersign({A: [1, 2]}))
        self.assertEqual([n["verdict"] for n in out["notes"]], ["witnessed", "unverified"])
        self.assertEqual(out["statements"]["account"], "this")

    def test_an_unverified_note_is_held(self):
        row, notes = self.stopped_at_2()
        out = run([row], notes, form="full", countersign=countersign({A: [1, 2]}))
        self.assertEqual(findings(out), [altered(A, 2)])
        out = run([row], notes, form="full", countersign=countersign({A: [1]}))
        self.assertEqual(out["statements"]["extra"], [note_id(2)])

    def test_a_note_held_on_another_stream_is_missing_from_the_stream_named(self):
        rows = [stream(A, [([{}], 0)]), stream(B, [([{}], 0)])]
        on_b = note(1, B, 1, rows[1]["checkpoints"][0]["hash"])
        out = run(rows, [on_b], form="full", countersign=countersign({A: [1]}))
        self.assertEqual([n["verdict"] for n in out["notes"]], ["witnessed"])
        self.assertEqual(findings(out), [(A, None, "incomplete", None, note_id(1))])
        self.assertEqual(out["statements"]["extra"], [note_id(1)])

    def test_rows_are_told_apart_exactly_as_equality_tells_them(self):
        """Whatever a caller puts in a row: a second row is a conflict when it
        differs, and the same row again when it is equal."""
        row = stream(A, [([{}], 0)])
        cp = row["checkpoints"][0]
        for one, other, differ in (([1], (1,), True), (b"a", bytearray(b"a"), False), ({1}, {1.0}, False),
                                   (1, 1.0, False), (1, True, False), ([1], [2], True), ({"k": [1]}, {"k": (1,)}, True)):
            rows = [dict(row, checkpoints=[dict(cp, extra=one)]), dict(row, checkpoints=[dict(cp, extra=other)])]
            with self.subTest(one=one, other=other):
                self.assertEqual([f["kind"] for f in run(rows)["findings"]], ["altered"] if differ else [])


class Notes(unittest.TestCase):
    def test_a_note_of_the_wrong_type_reads_malformed(self):
        """Verification never throws on a bundle (the spec, §5 Verification)."""
        for note in ({"signature": ""}, {"hex": None, "signature": ""}, {"hex": 5, "signature": ""}):
            with self.subTest(note):
                out = verify({"recordId": RECORD, "streams": [], "notes": [note]}, KEYS)
                self.assertEqual([n["verdict"] for n in out["notes"]], ["malformed"])


if __name__ == "__main__":
    unittest.main()
