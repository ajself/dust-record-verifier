"""The line a `malformedLine` names (the spec, §7.5 rule 5,
§9.2 rule 7): the corpus's `line` cases through their
readers, and orderings no case pins, built from real cases changed in memory."""

import base64
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import carrier, corpus, envelope, shape  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)


def refusal(fn, data):
    try:
        fn(data)
    except carrier.CarrierError as e:
        return {"error": e.code, "line": e.line}
    return {"error": "accepted", "line": None}


def lines_of(text):
    return text.encode("utf-8").split(b"\n")[:-1]


def joined(lines):
    return b"\n".join(lines) + b"\n"


READERS = {("carrier", "carrierRejects"): carrier.read, ("share", "shapeRejects"): shape.read,
           ("share", "rejects"): envelope.read}


class Line(unittest.TestCase):
    def test_each_line_case_through_its_reader(self):
        n = 0
        for group in ("carrier", "share"):
            for c in SPEC[group]:
                if "line" not in c.get("requires", []) or corpus._unclaimed(c):
                    continue
                data = bytes.fromhex(c["hex"]) if "hex" in c else c["text"].encode("utf-8")
                with self.subTest(c["name"]):
                    got = refusal(READERS[(group, c["op"])], data)
                    self.assertEqual(got, {"error": c["error"], "line": c["line"]})
                n += 1
        self.assertGreaterEqual(n, 26)

    def test_a_line_appears_only_on_a_malformed_line(self):
        for c in SPEC["share"]:
            if c["op"] == "rejects" and c["error"] != "malformedLine" and not corpus._unclaimed(c):
                with self.subTest(c["name"]):
                    self.assertIsNone(refusal(envelope.read, c["text"].encode("utf-8"))["line"])

    def test_the_ids_version_before_a_known_line_before_any_record(self):
        x = lines_of(SPEC["share"][85]["text"])
        x[1], x[2] = x[2], x[1]  # the title before the record
        self.assertEqual(refusal(envelope.read, joined(x)), {"error": "malformedLine", "line": 1})

    def test_a_shapes_made_at_before_a_missing_redacted(self):
        x = lines_of(SPEC["share"][95]["text"])
        self.assertTrue(x[9].startswith(b'{"type":"redacted"'))
        del x[9]
        self.assertEqual(refusal(envelope.read, joined(x)), {"error": "malformedLine", "line": 1})

    def test_an_order_failure_before_a_missing_line(self):
        x = lines_of(SPEC["share"][97]["text"])
        unknown = lines_of(SPEC["share"][85]["text"])[3]
        x = x + [x[2], unknown]  # a second title on line 4, no view, a newer line last
        self.assertEqual(refusal(envelope.read, joined(x)), {"error": "malformedLine", "line": 4})

    def test_a_refused_first_record_before_a_second_title(self):
        x = lines_of(SPEC["share"][99]["text"])
        x.insert(5, x[2])  # a second title after the view
        self.assertEqual(refusal(envelope.read, joined(x)), {"error": "malformedLine", "line": 2})

    def test_a_checkpoint_before_any_stream_before_a_later_form_failure(self):
        c = SPEC["carrier"][100]
        x = lines_of(c["text"])
        self.assertEqual(refusal(carrier.read, joined(x)), {"error": "malformedLine", "line": 2})
        x[2] = b"{ " + x[2][1:]
        self.assertEqual(refusal(carrier.read, joined(x)), {"error": "malformedLine", "line": 2})
        twin = next(c for c in SPEC["share"] if c["op"] == "twin")
        x = lines_of(twin["shape"])
        x[1], x[2] = x[2], x[1]  # a checkpoint before any stream, the stream on line 3
        self.assertEqual(refusal(shape.read, joined(x)), {"error": "malformedLine", "line": 2})
        x[2] = b"{ " + x[2][1:]
        self.assertEqual(refusal(shape.read, joined(x)), {"error": "malformedLine", "line": 2})


def flipped_record(line):
    """A real record line with one byte of its carrier, inside its recordId
    string, flipped to 0xff: a carrier that isn't UTF-8."""
    v = json.loads(line)
    raw = bytearray(base64.b64decode(v["carrier"]))
    raw[raw.index(b'"recordId":"') + len(b'"recordId":"')] = 0xFF
    return b'{"type":"record","carrier":"' + base64.b64encode(bytes(raw)) + b'"}'


class CarrierBytes(unittest.TestCase):
    """`B` is any bytes: a record's carrier is judged by its reader in the
    order pass, never as the line's form (§9.2 rule 7)."""

    def test_a_newer_carrier_that_isnt_utf8_still_names_its_refusal(self):
        x = lines_of(SPEC["share"][77]["text"])
        x[1] = flipped_record(x[1])
        with self.assertRaises(carrier.CarrierError) as e:
            envelope.read(joined(x))
        self.assertEqual((e.exception.code, e.exception.line, e.exception.record),
                         ("malformedLine", 2, "unsupportedVersion"))

    def test_a_later_lines_form_before_a_carrier_that_isnt_utf8(self):
        x = lines_of(SPEC["share"][97]["text"])
        x[1] = flipped_record(x[1])
        x[2] = b'{"type":"title","text":1}'
        self.assertEqual(refusal(envelope.read, joined(x)), {"error": "malformedLine", "line": 3})

    def test_a_later_record_that_isnt_utf8_is_kept_byte_for_byte(self):
        x = lines_of(SPEC["share"][3]["text"])
        self.assertTrue(x[3].startswith(b'{"type":"record"'))
        x[3] = flipped_record(x[3])
        read = envelope.read(joined(x))
        self.assertEqual(envelope.write(read), joined(x))


if __name__ == "__main__":
    unittest.main()
