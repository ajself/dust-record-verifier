"""An offline share page's envelope (dustverify/page.py; the spec, §9.6): real
envelope texts from the corpus's `share` and `link` groups, wrapped in pages
written here, since the corpus has no page cases."""

import base64
import copy
import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import carrier, corpus, envelope, page  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)


def texts():
    """.link[3]'s text and each `share` roundTrip case's."""
    out = [SPEC["link"][3]["text"]]
    out += [c["text"] for c in SPEC["share"] if c["op"] == "roundTrip"]
    return out


def b64(text):
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def wrap(body, every=76):
    return "\n".join(body[i:i + every] for i in range(0, len(body), every))


def html(payload, tag=page.TAG):
    return ("<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>Replay</title>\n"
            "<script>window.boot = 1;</script>\n"
            "</head><body>\n" + tag + payload + "</script>\n"
            "<p>Read the record below.</p></body></html>\n").encode("utf-8")


def reason(fn):
    try:
        fn()
    except page.PageError:
        return "PageError"
    except carrier.CarrierError as e:
        return e.code
    return "accepted"


class Page(unittest.TestCase):
    def test_each_real_envelope_reads_through_a_page(self):
        cases = texts()
        self.assertGreater(len(cases), 1)
        for text in cases:
            with self.subTest(text[:60]):
                want = envelope.read(text.encode("utf-8"))
                self.assertEqual(page.read(html(b64(text))), want)
                self.assertEqual(page.read(html(wrap(b64(text)))), want)
                self.assertEqual(page.read(html("\r\n\t " + wrap(b64(text), 64) + "\n  ")), want)

    def test_the_envelopes_bytes_go_to_its_reader_unchanged(self):
        text = SPEC["link"][3]["text"]
        self.assertEqual(page.payload(html(wrap(b64(text)))), text.encode("utf-8"))

    def test_each_share_rejects_case_keeps_the_readers_code(self):
        cases = [c for c in SPEC["share"] if c["op"] == "rejects"]
        self.assertTrue(cases)
        for c in cases:
            if corpus._unclaimed(c):
                continue
            with self.subTest(c["name"]):
                # An empty envelope encodes to an empty slot, which the page refuses before
                # the envelope reader sees it.
                want = "PageError" if c["text"] == "" else c["error"]
                self.assertEqual(reason(lambda: page.read(html(b64(c["text"])))), want)
        self.assertEqual(sum(1 for c in cases if c["text"] == ""), 1)

    def outcome(self, data):
        try:
            page.read(data)
        except page.PageError as e:
            self.assertIsInstance(e.reason, str)
            return e.outcome
        except carrier.CarrierError as e:
            return e.code
        return "accepted"

    def test_the_readers_leniencies(self):
        text = SPEC["link"][3]["text"]
        good = b64(text)
        trimmed = good.rstrip("=")
        self.assertNotEqual(trimmed, good, "the test needs a payload that pads")
        last = trimmed[-1]
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
        loose = trimmed[:-1] + alphabet[alphabet.index(last) ^ 1]
        want = envelope.read(text.encode("utf-8"))
        pages = {
            "an ill-formed byte elsewhere": html(good).replace(b"<p>Read", b"<p>\xffRead"),
            "an ill-formed byte before the slot": b"\xc3(" + html(good),
            "a second slot after the first": html(good).replace(b"<p>Read", page.TAG.encode() + b"QUJD</script><p>Read"),
            "a payload ended by any element": html(good).replace(b"</script>\n<p>", b"<!-- end -->\n<p>"),
            "a payload running to the end of the file": html(good).split(b"</script>\n<p>")[0],
            "no padding": html(trimmed),
            "nonzero leftover bits": html(loose),
            "Unicode whitespace": html("\u00a0" + good[:10] + "\u3000\u2028" + good[10:] + "\ufeff\u200a"),
            "a leading byte-order mark": b"\xef\xbb\xbf" + html(good),
        }
        for name, data in pages.items():
            with self.subTest(name):
                self.assertEqual(self.outcome(data), "accepted")
                if name != "nonzero leftover bits":
                    self.assertEqual(page.read(data), want)

    def test_each_outcome(self):
        good = b64(SPEC["link"][3]["text"])
        pages = {
            "no slot": (html(good, tag='<script type="application/octet-stream" id="dust-envelopes">'), "none"),
            "an empty slot": (html(" \n\t\u00a0 "), "none"),
            "only padding": (html("=="), "damaged"),
            "a - in the payload": (html(good[:8] + "-" + good[9:]), "damaged"),
            "a _ in the payload": (html(good[:8] + "_" + good[9:]), "damaged"),
            "one character too many": (html(good.rstrip("=") + "A" * (5 - len(good.rstrip("=")) % 4)), "damaged"),
            "padding mid-payload": (html(good[:8] + "=" + good[8:]), "damaged"),
            "a replacement character in the payload": (html(good[:8] + "@@" + good[9:]).replace(b"@@", b"\xff"), "damaged"),
        }
        for name, (data, want) in pages.items():
            with self.subTest(name):
                self.assertEqual(self.outcome(data), want)

    def test_the_bounds(self):
        self.assertEqual(page.PAYLOAD_BOUND, 44739244)
        self.assertEqual(page.FILE_BOUND, 44739244 + 16777216)
        good = b64(SPEC["link"][3]["text"])
        data = html(good)
        with mock.patch.object(page, "FILE_BOUND", len(data)):
            self.assertEqual(self.outcome(data), "accepted")
        with mock.patch.object(page, "FILE_BOUND", len(data) - 1):
            self.assertEqual(self.outcome(data), "tooLarge")
        with mock.patch.object(page, "PAYLOAD_BOUND", len(good)):
            self.assertEqual(self.outcome(html(wrap(good, 4))), "accepted")
        with mock.patch.object(page, "PAYLOAD_BOUND", len(good) - 1):
            self.assertEqual(self.outcome(html(wrap(good, 4))), "tooLarge")
            # The payload's bound is judged before its base64.
            self.assertEqual(self.outcome(html("-" * len(good))), "tooLarge")

    def test_the_tag_is_matched_exactly(self):
        good = b64(SPEC["link"][3]["text"])
        for tag in ("<script id=\"dust-envelope\" type=\"application/octet-stream\">",
                    "<SCRIPT type=\"application/octet-stream\" id=\"dust-envelope\">",
                    "<script type='application/octet-stream' id='dust-envelope'>"):
            with self.subTest(tag):
                self.assertEqual(self.outcome(html(good, tag=tag)), "none")

    def test_a_page_error_is_its_own_class(self):
        self.assertFalse(issubclass(page.PageError, carrier.CarrierError))
        with self.assertRaises(page.PageError) as e:
            page.read(b"<!DOCTYPE html>")
        self.assertEqual(e.exception.outcome, "none")

    def test_the_reader_is_unchanged_by_wrapping(self):
        text = copy.deepcopy(SPEC["link"][3]["text"])
        self.assertEqual(page.read(html(wrap(b64(text), 4))), page.read(html(b64(text))))


if __name__ == "__main__":
    unittest.main()
