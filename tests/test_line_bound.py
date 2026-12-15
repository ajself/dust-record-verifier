"""The reader's bound on an envelope's bytes and lines (the spec, §9.2 Reading
an envelope and §9.7 rule 3): the corpus's `lineBound`
cases and real envelopes changed in memory."""

import base64
import copy
import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import carrier, corpus, envelope, link, page  # noqa: E402

SPEC_PATH = os.path.join(ROOT, "spec", "record.json")
with open(SPEC_PATH, encoding="utf-8") as f:
    SPEC = json.load(f)


def k(i):
    return copy.deepcopy(SPEC["link"][i])


def code(fn):
    try:
        fn()
    except carrier.CarrierError as e:
        return e.code
    return "accepted"


def html(data):
    return (b'<!DOCTYPE html>\n<html><body>\n' + page.TAG.encode() + base64.b64encode(data) +
            b"</script>\n</body></html>\n")


def opened(c):
    return code(lambda: link.open(c["shareId"], bytes.fromhex(c["key"]), bytes.fromhex(c["sealed"]), c["bound"]))


class LineBound(unittest.TestCase):
    def test_the_four_cases_are_the_tagged_ones(self):
        tagged = [i for i, c in enumerate(SPEC["link"]) if c["op"] == "open" and "lineBound" in c.get("requires", [])]
        self.assertEqual(tagged, [32, 33, 34, 35])

    def test_each_case_through_open_with_its_bound(self):
        self.assertEqual(link.open(k(32)["shareId"], bytes.fromhex(k(32)["key"]), bytes.fromhex(k(32)["sealed"]),
                                   k(32)["bound"]), k(32)["text"])
        for i in (33, 34, 35):
            with self.subTest(k(i)["name"]):
                self.assertEqual(opened(k(i)), k(i)["error"])
                self.assertEqual(k(i)["error"], "tooLarge")

    def test_the_line_arm_at_its_edge(self):
        text = k(32)["text"].encode("utf-8")
        self.assertEqual((len(text), text.count(b"\n")), (1942, 20))
        self.assertEqual(envelope.read(text, 2560)["id"], k(32)["shareId"])
        self.assertEqual(code(lambda: envelope.read(text, 2559)), "tooLarge")

    def test_a_last_line_without_a_newline_still_counts(self):
        text = k(32)["text"].encode("utf-8")[:-1]
        self.assertEqual(code(lambda: envelope.read(text, 2560)), "truncated")
        self.assertEqual(code(lambda: envelope.read(text, 2559)), "tooLarge")

    def test_the_byte_arm_alone(self):
        text = SPEC["share"][0]["text"].encode("utf-8")
        self.assertLess(text.count(b"\n") * 128, len(text) - 1)
        self.assertEqual(code(lambda: envelope.read(text, len(text) - 1)), "tooLarge")
        self.assertEqual(envelope.read(text, len(text)), SPEC["share"][0]["envelope"])

    def test_empty_input_passes_the_bound_and_is_truncated(self):
        self.assertEqual(code(lambda: envelope.read(b"", 0)), "truncated")

    def test_the_default_bound_in_lines(self):
        self.assertEqual(envelope.BOUND, 2**25)
        self.assertEqual(link.BOUND, envelope.BOUND)
        c = copy.deepcopy(SPEC["share"][1])
        lines = c["envelope"]["lines"]
        at = next(i for i, v in enumerate(lines) if v["type"] == "sitting")
        raw = c["text"].encode("utf-8").split(b"\n")
        line = raw[at + 1]
        self.assertTrue(line.startswith(b'{"type":"sitting"') and len(line) < 128)
        extra = 2**25 // 128 + 1 - c["text"].count("\n")
        text = b"\n".join(raw[:at + 2] + [line] * extra + raw[at + 2:])
        self.assertGreater(text.count(b"\n") * 128, 2**25)
        self.assertLess(len(text), 2**25)
        self.assertEqual(code(lambda: envelope.read(text)), "tooLarge")
        c["envelope"]["lines"] = lines[:at + 1] + [lines[at]] * extra + lines[at + 1:]
        self.assertEqual(code(lambda: envelope.write(c["envelope"])), "tooLarge")
        self.assertEqual(code(lambda: page.read(html(text))), "tooLarge")

    def test_the_cases_skip_when_the_tag_is_unclaimed(self):
        with mock.patch.object(corpus, "CLAIMED_TAGS", corpus.CLAIMED_TAGS - {"lineBound"}):
            rows = corpus.run(SPEC_PATH)
        names = {"link/open: " + SPEC["link"][i]["name"] for i in (32, 33, 34, 35)}
        got = [r for r in rows if r[0] in names]
        self.assertEqual(len(got), 4)
        self.assertTrue(all(r[4] == "SKIPPED: requires lineBound" for r in got))


def write_bound_case():
    (c,) = [copy.deepcopy(c) for c in SPEC["link"] if "writeBound" in c.get("requires", [])]
    return c


class WriteBound(unittest.TestCase):
    """The envelope writer's bound (§9.1 The share envelope, "Writing"; the `writeBound`
    tag): judged first, but for a value no `N` or `U` can hold."""

    def test_the_case_is_tooLarge_under_its_bound_and_invalidValue_without_it(self):
        c = write_bound_case()
        self.assertEqual((c["op"], c["bound"], c["error"]), ("writeRejects", 128, "tooLarge"))
        self.assertTrue(corpus.c_link(c)[1])
        self.assertEqual(code(lambda: envelope.write(c["envelope"], c["bound"])), "tooLarge")
        # Under the default bound the missing record line decides.
        self.assertEqual(code(lambda: envelope.write(c["envelope"])), "invalidValue")

    def test_an_id_no_U_can_hold_is_invalidValue_ahead_of_the_bound(self):
        c = write_bound_case()
        for bad in ("nope", c["envelope"]["id"].upper()):
            env = dict(c["envelope"], id=bad)
            with self.subTest(bad):
                self.assertEqual(code(lambda: envelope.write(env, c["bound"])), "invalidValue")

    def test_a_negative_madeAt_is_invalidValue_ahead_of_the_bound(self):
        c = write_bound_case()
        env = dict(c["envelope"], madeAt=-1)
        self.assertEqual(code(lambda: envelope.write(env, c["bound"])), "invalidValue")


if __name__ == "__main__":
    unittest.main()
