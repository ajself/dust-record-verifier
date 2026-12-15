"""Tag 8, App Attest (the spec, §4.4 The App Attest tag and §5.4.5 Step 5):
its reading, and each coverage
entry's `attest`, over the corpus's own `attest` cases and the tag 8 values
in their real notes."""

import copy
import json
import os
import sys
import tempfile
import unittest
import unittest.mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import codec, corpus, outputs, verify as verify_mod  # noqa: E402
from dustverify.verify import verify  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)

ATTEST = [c for c in SPEC["verify"] if "attest" in c.get("requires", [])]


def named(prefix):
    c = next(c for c in ATTEST if c["name"].startswith(prefix))
    return copy.deepcopy(c)


def tag8(c, n=0):
    """The tag 8 value of the case's n-th bundle note, as its bytes hold it."""
    note = codec.parse_note(bytes.fromhex(c["bundle"]["notes"][n]["hex"]))
    return codec.ext_value(note["ext"], codec.EXT_ATTEST)


def run_case(c):
    v = verify(c["bundle"], c.get("keys") or [], c.get("viewerUserId"), c.get("ledger"))
    return v


def attests(c):
    return [e["attest"] for e in run_case(c)["coverage"]]


def result(c):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "record.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"corpusVersion": 1, "verify": [c]}, f)
        return corpus.run(path)[0][4]


class Reader(unittest.TestCase):
    def test_the_encoding_pins_read_back(self):
        pins = [c for c in SPEC["encoding"] if c["op"] == "attest"]
        self.assertEqual(len(pins), 2)
        for c in pins:
            with self.subTest(c["name"]):
                self.assertEqual(codec.dec_attest(bytes.fromhex(c["hex"])),
                                 (codec.utf8(c["appId"]), codec.utf8(c["environment"])))

    def test_the_corpus_has_fifteen_attest_cases_each_with_tag_8_on_a_bundle_note(self):
        self.assertEqual(len(ATTEST), 15)
        self.assertEqual([SPEC["verify"].index(c) for c in ATTEST], list(range(141, 156)))
        for c in ATTEST:
            self.assertTrue(any(tag8(c, i) is not None for i in range(len(c["bundle"]["notes"]))), c["name"])

    def test_readable_values_read_as_two_strs(self):
        self.assertEqual(codec.dec_attest(tag8(named("a production App Attest tag on an ipados stream")))[1],
                         b"production")
        self.assertEqual(codec.dec_attest(tag8(named("a development App Attest tag")))[1], b"development")
        self.assertEqual(codec.dec_attest(tag8(named("an App Attest environment matches exactly")))[1],
                         b"Production")

    def test_an_unreadable_value_and_one_with_a_trailing_byte_read_as_none(self):
        unreadable = tag8(named("an unreadable App Attest tag"))
        trailing = tag8(named("an App Attest tag with a byte after its two strings"))
        self.assertIsNotNone(unreadable)
        self.assertIsNone(codec.dec_attest(unreadable))
        self.assertIsNone(codec.dec_attest(trailing))
        # Without its last byte, the trailing one is two strs: the byte is what fails it.
        self.assertIsNotNone(codec.dec_attest(trailing[:-1]))

    def test_an_empty_appid_and_an_appid_of_0xff_read(self):
        self.assertEqual(codec.dec_attest(tag8(named("a checker doesn't read the App Attest tag's appId"))),
                         (b"", b"production"))
        self.assertEqual(codec.dec_attest(tag8(named("an App Attest tag's bytes aren't checked as UTF-8"))),
                         (b"\xff", b"production"))

    def test_a_missing_tag_and_a_short_read_read_as_none(self):
        self.assertIsNone(codec.dec_attest(None))
        value = tag8(named("a production App Attest tag on an ipados stream"))
        self.assertIsNone(codec.dec_attest(value[:-1]))


class Coverage(unittest.TestCase):
    def check(self, prefix, want):
        c = named(prefix)
        self.assertEqual([e["attest"] for e in c["expected"]["coverage"]], want)
        self.assertEqual(attests(c), want)

    def test_every_attest_case_gives_its_expected_attest_list(self):
        for c in ATTEST:
            with self.subTest(c["name"]):
                self.assertEqual(attests(c), [e["attest"] for e in c["expected"]["coverage"]])

    def test_ios_and_ipados_production_attest(self):
        self.check("a production App Attest tag on an ipados stream", [True, True, False])
        self.check("a production App Attest tag on an ios stream", [True, True, False])

    def test_macos_and_web_dont(self):
        self.check("a production App Attest tag on a macos stream", [False, False, False])
        self.check("a production App Attest tag on a web stream", [False, False, False])

    def test_platform_and_environment_match_exactly(self):
        self.check("a genesis platform matches exactly: iPadOS", [False, False, False])
        self.check("an App Attest environment matches exactly: Production", [False, False, False])
        self.check("a development App Attest tag", [False, False, False])

    def test_an_unreadable_tag_doesnt_attest_and_its_note_still_covers(self):
        c = named("an unreadable App Attest tag")
        out = run_case(c)
        self.assertEqual([n["verdict"] for n in out["notes"]], ["witnessed"])
        self.assertEqual([e["attest"] for e in out["coverage"]], [False, False, False])
        self.assertEqual([e["noteId"] is not None for e in out["coverage"]], [True, True, False])

    def test_each_entry_reads_its_own_covering_note(self):
        self.check("each coverage entry reads App Attest from its own covering note", [False, True, False])
        self.check("a later note's production App Attest tag attests nothing", [False, False, False])

    def test_each_stream_reads_its_own_genesis(self):
        self.check("App Attest reads each stream's own genesis", [True, True, False, False, False, False])

    def test_a_note_from_another_account_attests(self):
        c = named("a production App Attest tag on a note from another account")
        self.assertEqual([n["account"] for n in run_case(c)["notes"]], ["other"])
        self.check("a production App Attest tag on a note from another account", [True, True, False])

    def test_a_tag_8_changes_nothing_else(self):
        for c in ATTEST:
            with self.subTest(c["name"]):
                outs = []
                for value in (False, True):
                    with unittest.mock.patch.object(verify_mod, "_attests", lambda n, g, v=value: v):
                        out = run_case(c)
                    for e in out["coverage"]:
                        del e["attest"]
                    outs.append(out)
                self.assertEqual(outs[0], outs[1])

    def test_every_pre_at0_verify_case_attests_nothing(self):
        for c in SPEC["verify"]:
            if c in ATTEST:
                continue
            with self.subTest(c["name"]):
                self.assertTrue(all(e["attest"] is False for e in run_case(c)["coverage"]))


class Default(unittest.TestCase):
    def test_an_absent_attest_reads_as_false(self):
        c = named("a production App Attest tag on an ipados stream")
        for e in c["expected"]["coverage"]:
            del e["attest"]
        self.assertEqual(result(c), "FAIL")  # its first two entries attest
        c = named("a production App Attest tag on a macos stream")
        for e in c["expected"]["coverage"]:
            del e["attest"]
        self.assertEqual(result(c), "PASS")

    def test_the_dropped_entry_doesnt_gain_attest(self):
        self.assertNotIn("attest", outputs.DROPPED_ENTRY.keys)
        ledger = next(c for c in SPEC["verify"] if c["expected"].get("dropped"))
        self.assertTrue(all("attest" not in d for d in run_case(ledger)["dropped"]))

    def test_an_attest_case_runs(self):
        c = named("a production App Attest tag on an ipados stream")
        self.assertEqual(c["requires"], ["attest"])
        self.assertEqual(result(c), "PASS")


if __name__ == "__main__":
    unittest.main()
