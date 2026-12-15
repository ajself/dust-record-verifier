"""The envelope's stamp lines (the spec, §9.5 Stamp
lines): their form and order in the reader, the stamp check beside
verification, and the writer's helper, over the corpus's own cases changed in
memory."""

import copy
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import carrier, codec, corpus, envelope, stamps, statements  # noqa: E402
from dustverify.verify import verify  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)

ROUND_TRIP = SPEC["share"][59]  # two stamp lines, the second with leafCount 0 and a one-byte leaf


def refusal(data):
    try:
        envelope.read(data)
    except carrier.CarrierError as e:
        return (e.code, e.line)
    return ("accepted", None)


def lines_of(text):
    return text.encode("utf-8").split(b"\n")[:-1]


def joined(lines):
    return b"\n".join(lines) + b"\n"


def verified(text, c):
    read = envelope.read(text)
    bundle, given = stamps.bundle_of(read)
    return verify(bundle, c.get("keys") or [], c.get("viewerUserId"), None, given)


class Reader(unittest.TestCase):
    def setUp(self):
        self.x = lines_of(ROUND_TRIP["text"])
        self.assertTrue(self.x[6].startswith(b'{"type":"stamp","day":20775,'))
        self.assertTrue(self.x[7].startswith(b'{"type":"stamp","day":20776,"leafCount":0,'))
        self.assertEqual(refusal(joined(self.x)), ("accepted", None))

    def refused_at(self, x, n):
        self.assertEqual(refusal(joined(x)), ("malformedLine", n))

    def test_a_space_in_paths(self):
        self.x[6] = self.x[6].replace(b'"paths":[{', b'"paths":[ {')
        self.refused_at(self.x, 7)

    def test_keys_out_of_order(self):
        self.x[6] = self.x[6].replace(b'"day":20775,"leafCount":3,', b'"leafCount":3,"day":20775,')
        self.refused_at(self.x, 7)

    def test_an_empty_paths(self):
        self.x[7] = self.x[7].replace(b'"paths":[{"leaf":"AQ==","path":""}]', b'"paths":[]')
        self.refused_at(self.x, 8)

    def test_a_non_canonical_b(self):
        self.x[7] = self.x[7].replace(b'"header":"AP8="', b'"header":"AP9="')
        self.refused_at(self.x, 8)

    def test_days_not_ascending(self):
        self.x[7] = self.x[7].replace(b'"day":20776', b'"day":20775')
        self.refused_at(self.x, 8)

    def test_a_leaf_twice(self):
        start = self.x[6].index(b'"paths":[') + len(b'"paths":[')
        end = self.x[6].index(b"},", start) + 2
        self.x[6] = self.x[6][:start] + self.x[6][start:end] + self.x[6][start:]
        self.refused_at(self.x, 7)

    def test_a_stamp_before_the_first_record(self):
        self.x.insert(1, self.x.pop(6))
        self.refused_at(self.x, 2)

    def test_no_byte_of_a_stamp_is_judged(self):
        read = envelope.read(joined(self.x))
        last = [v for v in read["lines"] if v["type"] == "stamp"][-1]
        self.assertEqual((last["leafCount"], last["proof"], last["paths"]), (0, "", [{"leaf": "01", "path": ""}]))
        self.assertEqual(envelope.write(read), joined(self.x))


class Check(unittest.TestCase):
    def test_stamp_lines_change_nothing_verification_reads(self):
        cases = [c for c in SPEC["statements"] if c["op"] == "verify" and "stamps" in c["requires"]]
        self.assertEqual(len(cases), 5)
        for c in cases:
            x = lines_of(c["text"])
            bare = [ln for ln in x if not ln.startswith(b'{"type":"stamp"')]
            with self.subTest(c["name"]):
                self.assertEqual(verified(joined(x), c), verified(joined(bare), c))

    def test_each_stamps_case_through_the_check(self):
        cases = [c for c in SPEC["statements"] if c["op"] == "stamps"]
        self.assertEqual(len(cases), 18)
        for c in cases:
            with self.subTest(c["name"]):
                read = envelope.read(c["text"].encode("utf-8"))
                bundle, given = stamps.bundle_of(read)
                result = verify(bundle, c.get("keys") or [], c.get("viewerUserId"), None, given)
                self.assertEqual({"stamps": stamps.check(read, bundle, given, result)}, c["expected"])

    def test_an_entry_under_another_days_digest_is_off_day(self):
        # The corpus tests the off-day check on a full share's notes only (its guide's known
        # gaps). An entry's leaf holds no day, so the check reads the entry's own `day` (§9.3).
        c = copy.deepcopy(next(c for c in SPEC["statements"] if c["name"].startswith(
            "shape: a day summary that doesn't verify still ties its entries")))
        self.assertEqual([s["reading"] for s in c["expected"]["stamps"]], ["stamped"])
        read = envelope.read(c["text"].encode("utf-8"))
        line = next(v for v in read["lines"] if v["type"] == "day")
        summary = statements.read_day(bytes.fromhex(line["statement"]))
        for e in summary["entries"]:
            e["day"] += 1
        line["statement"] = statements.write_day(summary).hex()
        read = envelope.read(envelope.write(read))
        bundle, given = stamps.bundle_of(read)
        result = verify(bundle, c.get("keys") or [], c.get("viewerUserId"), None, given)
        got = stamps.check(read, bundle, given, result)
        self.assertEqual([(s["day"], s["reading"]) for s in got], [(c["expected"]["stamps"][0]["day"], "offDay")])

    def checked(self, name, change):
        """The stamp check over the case whose name opens with `name`, after
        `change(read, bundle, given, result)` has altered what it is handed."""
        c = next(c for c in SPEC["statements"] if c["op"] == "stamps" and c["name"].startswith(name))
        read = envelope.read(c["text"].encode("utf-8"))
        bundle, given = stamps.bundle_of(read)
        result = verify(bundle, c.get("keys") or [], c.get("viewerUserId"), None, given)
        before = stamps.check(read, bundle, given, result)
        change(read, bundle, given, result)
        return before, stamps.check(read, bundle, given, result)

    def alone_on_its_day(self, bundle):
        """(index, streamId, noteId) of the one note no other shares a day with."""
        notes = [codec.parse_note(bytes.fromhex(n["hex"])) for n in bundle["notes"]]
        days = [n["serverTime"] // stamps.DAY for n in notes]
        i, = [i for i, day in enumerate(days) if days.count(day) == 1]
        return i, codec.uuid_text(notes[i]["streamId"]), codec.uuid_text(notes[i]["noteId"])

    def test_only_a_witnessed_or_unverified_note_ties(self):
        # §9.5: a note ties when it reads `witnessed` or `unverified`.
        for verdict in ("badSignature", "unknownKey", "otherRecord", "altered", "unmatched"):
            def change(read, bundle, given, result):
                result["notes"][1]["verdict"] = verdict
            with self.subTest(verdict):
                before, after = self.checked("Full: the real proof stamps the three notes", change)
                self.assertEqual([s["reading"] for s in before], ["stamped"])
                self.assertEqual([s["reading"] for s in after], ["unmatched"])

    def test_a_note_whose_signature_isnt_64_bytes_ties_to_nothing(self):
        def change(read, bundle, given, result):
            bundle["notes"][self.alone_on_its_day(bundle)[0]]["signature"] += "00"
        before, after = self.checked("Full: each day the countersigned notes fall on, with no stamp line", change)
        self.assertEqual(len(after), len(before) - 1)
        self.assertEqual({s["reading"] for s in before}, {"pending"})

    def test_a_day_owes_only_what_the_countersignature_lists(self):
        def change(read, bundle, given, result):
            _, stream_id, note_id = self.alone_on_its_day(bundle)
            cs = statements.read_countersign(bytes.fromhex(given["countersign"]["hex"]))
            for s in cs["streams"]:
                if s["streamId"] == stream_id:
                    s["noteIds"].remove(note_id)
            cs["streams"] = [s for s in cs["streams"] if s["noteIds"]]
            given["countersign"]["hex"] = statements.write_countersign(cs).hex()
        before, after = self.checked("Full: each day the countersigned notes fall on, with no stamp line", change)
        self.assertEqual({s["reading"] for s in before}, {"pending"})
        self.assertEqual(len(after), len(before) - 1)

    def test_every_distinct_root_is_proved(self):
        # §9.5 check 5. The corpus's own case changes the first path, which a check of the first root alone passes.
        def change(read, bundle, given, result):
            line = next(v for v in read["lines"] if v["type"] == "stamp")
            p = next(p for p in line["paths"][1:] if p["path"])
            p["path"] = p["path"][:-1] + ("0" if p["path"][-1] != "0" else "1")
        before, after = self.checked("Full: the real proof stamps the three notes", change)
        self.assertEqual([s["reading"] for s in before], ["stamped"])
        self.assertEqual([s["reading"] for s in after], ["proofMismatch"])

    def test_a_summary_that_doesnt_verify_ties_its_entries_unverified(self):
        # §9.5: such a summary vouches for no withheld genesis. Read at the ties, since no shape case
        # in the corpus has both a stamp line and a summary that would otherwise vouch.
        c = next(c for c in SPEC["statements"] if c["op"] == "stamps" and c["name"].startswith(
            "shape: each day the day summary dates an entry, with no stamp line"))
        read = envelope.read(c["text"].encode("utf-8"))
        bundle, given = stamps.bundle_of(read)
        result = verify(bundle, c.get("keys") or [], c.get("viewerUserId"), None, given)
        self.assertEqual(result["statements"]["day"], "valid")
        self.assertEqual({t["checkpoint"] for t in stamps._ties(read, bundle, given, result)}, {"witnessed"})
        result["statements"]["day"] = "badSignature"
        self.assertEqual({t["checkpoint"] for t in stamps._ties(read, bundle, given, result)}, {"unverified"})


class Helper(unittest.TestCase):
    def test_each_line_written_back_reads(self):
        cases = [c for c in SPEC["share"] if c["op"] == "stampLine"]
        self.assertEqual(len(cases), 7)
        written = 0
        for c in cases:
            line = stamps.line(envelope.read(c["text"].encode("utf-8")), c["digest"])
            self.assertEqual({"line": line}, c["expected"])
            if line is None:
                continue
            env = copy.deepcopy(c["envelope"])
            env["lines"].append(dict({"type": "stamp"}, **line))
            with self.subTest(c["name"]):
                data = envelope.write(env)
                self.assertEqual(data, c["text"].encode("utf-8") + data.split(b"\n")[-2] + b"\n")
                self.assertEqual(envelope.read(data), env)
            written += 1
        self.assertEqual(written, 6)


class Claim(unittest.TestCase):
    def test_unclaimed_stamps_cases_skip_before_their_inputs_are_read(self):
        spec = {"corpusVersion": SPEC["corpusVersion"], "share": [], "statements": []}
        for group in ("share", "statements"):
            for c in SPEC[group]:
                if "stamps" in c.get("requires", []):
                    spec[group].append({"op": "neverBuilt", "name": c["name"], "requires": c["requires"]})
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "record.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(spec, f)
            with mock.patch.object(corpus, "CLAIMED_TAGS", corpus.CLAIMED_TAGS - {"stamps"}):
                rows = corpus.run(path)
        self.assertEqual(len(rows), 49)
        self.assertTrue(all(r[4].startswith("SKIPPED: requires ") and "stamps" in r[4] for r in rows))


if __name__ == "__main__":
    unittest.main()
