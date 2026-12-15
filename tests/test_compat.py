"""The corpus compatibility rule as this checker reads it
(the corpus guide's compatibility rule): the version gate,
unknown groups, `requires`, and the reader for checker outputs. Every corpus
here is spec/record.json, or real cases from it, changed in memory and written
to a temp file."""

import copy
import io
import json
import os
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stdout

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

import run as runner  # noqa: E402
from dustverify import corpus, outputs  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)


def spec():
    return copy.deepcopy(SPEC)


def case(group, prefix):
    return copy.deepcopy(next(c for c in SPEC[group] if c["name"].startswith(prefix)))


def run_corpus(doc):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "record.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        return corpus.run(path)


def run_main(doc):
    """run.py's main on the corpus: (exit code, stdout lines)."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "record.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        out = io.StringIO()
        with redirect_stdout(out):
            code = runner.main([path])
        return code, out.getvalue().splitlines()


def mini(**groups):
    """A corpus of version 1 holding only the given groups."""
    doc = {"corpusVersion": 1}
    doc.update(groups)
    return doc


class VersionGate(unittest.TestCase):
    def test_a_higher_version_is_refused_and_runs_no_case(self):
        doc = spec()
        doc["corpusVersion"] = 2
        with self.assertRaises(corpus.CorpusRefused):
            run_corpus(doc)
        code, lines = run_main(doc)
        self.assertEqual(code, 2)
        self.assertEqual(lines, ["REFUSED: corpusVersion 2; this checker supports 1"])

    def test_version_1_and_an_absent_version_both_run(self):
        encoding = [case("encoding", "")]
        self.assertEqual([r[4] for r in run_corpus(mini(encoding=encoding))], ["PASS"])
        self.assertEqual([r[4] for r in run_corpus({"encoding": encoding})], ["PASS"])

    def test_a_version_that_isnt_a_non_negative_integer_is_refused(self):
        for v in (True, -1, 1.0, "1", None):
            with self.subTest(v=v), self.assertRaises(corpus.CorpusRefused):
                run_corpus({"corpusVersion": v, "encoding": [case("encoding", "")]})


class UnknownGroups(unittest.TestCase):
    def test_an_unknown_groups_cases_are_skipped_not_failed(self):
        rows = run_corpus(mini(someNewGroup=[{"op": "x", "name": "a"}, {"op": "y", "name": "b"}],
                               encoding=[case("encoding", "")]))
        self.assertEqual([r[4] for r in rows], ["SKIPPED: unknown group", "SKIPPED: unknown group", "PASS"])

    def test_a_group_out_of_scope_names_is_known(self):
        rows = run_corpus(mini(coalesce=[{"op": "x", "name": "a"}]))
        self.assertTrue(rows[0][4].startswith("OUT OF SCOPE"))

    def test_a_non_list_top_level_key_is_skipped_silently_whatever_its_name(self):
        rows = run_corpus(mini(someNewNote="text", someNewTable={"a": 1}, encoding=[case("encoding", "")]))
        self.assertEqual(len(rows), 1)


class Requires(unittest.TestCase):
    def test_an_unclaimed_tag_skips_the_case_before_its_inputs_are_read(self):
        c = case("verify", "")
        c["requires"] = ["someUnclaimedTag"]
        del c["bundle"]  # the handler would crash on this
        rows = run_corpus(mini(verify=[c]))
        self.assertEqual(rows[0][4], "SKIPPED: requires someUnclaimedTag")
        code, lines = run_main(mini(verify=[c]))
        self.assertEqual((code, lines[-1]), (0, "TOTAL: 1 cases: 0 passed, 0 failed, 0 out of scope, 1 skipped"))

    def test_only_the_unclaimed_tags_are_named(self):
        c = case("verify", "")
        c["requires"] = ["dropped", "b", "a", "b"]
        self.assertEqual(run_corpus(mini(verify=[c]))[0][4], "SKIPPED: requires b, a")

    def test_a_claimed_tag_runs(self):
        c = case("verify", "a dropped stretch: a confirmed ledger note")
        self.assertEqual(c["requires"], ["dropped"])
        self.assertEqual(run_corpus(mini(verify=[c]))[0][4], "PASS")

    def test_a_request_hash_case_is_skipped_and_its_handler_never_runs(self):
        cases = [c for c in SPEC["notes"] if c["op"] == "requestHash"]
        self.assertEqual(len(cases), 3)
        calls = []
        with unittest.mock.patch.dict(corpus.HANDLERS, {"notes": lambda c: calls.append(c)}):
            rows = run_corpus(mini(notes=copy.deepcopy(cases)))
        self.assertEqual([r[4] for r in rows], ["SKIPPED: requires assert"] * 3)
        self.assertEqual(calls, [])

    def test_requires_is_read_before_the_out_of_scope_lookup(self):
        c = case("coalesce", "")
        c["requires"] = ["someUnclaimedTag"]
        self.assertEqual(run_corpus(mini(coalesce=[c]))[0][4], "SKIPPED: requires someUnclaimedTag")

    def test_a_requires_that_isnt_a_list_of_strings_fails_the_row(self):
        for bad in ("dropped", ["dropped", 1], None, {"dropped": True}):
            c = case("verify", "")
            c["requires"] = bad
            with self.subTest(bad=bad):
                row = run_corpus(mini(verify=[c]))[0]
                self.assertEqual(row[4], "FAIL")
                self.assertIn("requires is not a list of strings", row[3])


def result(group, c):
    return run_corpus(mini(**{group: [c]}))[0][4]


class OutputReader(unittest.TestCase):
    def test_an_unknown_output_key_in_a_verify_expected_is_ignored(self):
        c = case("verify", "a clean record, witnessed in this account")
        c["expected"]["someNewOutput"] = {"anything": [1, 2]}
        self.assertEqual(result("verify", c), "PASS")

    def test_an_unknown_item_key_in_a_coverage_entry_and_in_a_finding_is_ignored(self):
        c = case("verify", "a clean record, witnessed in this account")
        c["expected"]["coverage"][0]["someNewKey"] = "x"
        self.assertEqual(result("verify", c), "PASS")
        c = case("verify", "a tampered receipt fails at the first failing checkpoint")
        c["expected"]["findings"][0]["someNewKey"] = {"deep": True}
        self.assertEqual(result("verify", c), "PASS")

    def test_an_unknown_key_in_a_tally_and_in_a_timeline_frame_is_ignored(self):
        c = case("tally", "a typed word deleted still counts as typed")
        c["expected"]["someNewOutput"] = 3
        c["expected"]["byArrival"][0]["someNewKey"] = 3
        self.assertEqual(result("tally", c), "PASS")
        c = case("timeline", "typed receipts play one frame each, in one sitting")
        c["expected"]["frames"][0]["someNewKey"] = 3
        c["expected"]["frames"][0]["edits"][0]["insert"][0]["someNewKey"] = 3
        self.assertEqual(result("timeline", c), "PASS")

    def test_an_absent_dropped_reads_as_empty(self):
        c = case("verify", "a clean record, witnessed in this account")
        self.assertEqual(c["expected"]["dropped"], [])
        del c["expected"]["dropped"]
        self.assertEqual(result("verify", c), "PASS")
        c = case("verify", "a dropped stretch: a confirmed ledger note")
        self.assertNotEqual(c["expected"]["dropped"], [])
        del c["expected"]["dropped"]
        self.assertEqual(result("verify", c), "FAIL")

    def test_a_verify_expected_without_findings_fails(self):
        c = case("verify", "a clean record, witnessed in this account")
        del c["expected"]["findings"]
        self.assertEqual(result("verify", c), "FAIL")

    def test_a_findings_seq_is_optional_both_ways(self):
        c = case("verify", "an opening whose words don't reproduce the seal is altered")
        f = next(f for f in c["expected"]["findings"] if "seq" in f)
        del f["seq"]
        self.assertEqual(result("verify", c), "FAIL")
        c = case("verify", "a tampered receipt fails at the first failing checkpoint")
        f = next(f for f in c["expected"]["findings"] if "seq" not in f)
        f["seq"] = 1
        self.assertEqual(result("verify", c), "FAIL")

    def test_a_byarrival_rows_device_is_optional_both_ways(self):
        c = case("tally", "an embedded arrived shows the device of the stream it came from")
        row = next(r for r in c["expected"]["byArrival"] if "device" in r)
        del row["device"]
        self.assertEqual(result("tally", c), "FAIL")
        c = case("tally", "a typed word deleted still counts as typed")
        c["expected"]["byArrival"][0]["device"] = None
        self.assertEqual(result("tally", c), "FAIL")

    def test_a_tally_reads_unavailable_or_computed_from_the_expected_object(self):
        unavailable = case("tally", "a gap in seqs is unreplayable")
        computed = case("tally", "a typed word deleted still counts as typed")
        self.assertEqual(result("tally", unavailable), "PASS")
        self.assertEqual(result("tally", dict(computed, expected={"unavailable": "unreplayable"})), "FAIL")
        self.assertEqual(result("tally", dict(unavailable, expected=computed["expected"])), "FAIL")
        for key in ("byArrival", "kept", "redacted", "sittings", "typed", "words"):
            c = copy.deepcopy(computed)
            del c["expected"][key]
            with self.subTest(key=key):
                self.assertEqual(result("tally", c), "FAIL")

    def test_a_timeline_reads_unavailable_or_computed_from_the_expected_object(self):
        unavailable = case("timeline", "a seq gap on the main line leaves the timeline unavailable")
        computed = case("timeline", "typed receipts play one frame each, in one sitting")
        self.assertEqual(result("timeline", unavailable), "PASS")
        self.assertEqual(result("timeline", dict(computed, expected={"unavailable": "unreplayable"})), "FAIL")
        self.assertEqual(result("timeline", dict(unavailable, expected=computed["expected"])), "FAIL")
        del computed["expected"]["length"]
        self.assertEqual(result("timeline", computed), "FAIL")

    def test_an_unknown_key_in_an_arrivals_replay_is_ignored_and_a_known_one_is_required(self):
        c = case("arrivals", "typed then deleted")
        c["expected"]["someNewOutput"] = 1
        c["expected"]["runs"][0]["someNewKey"] = 1
        self.assertEqual(result("arrivals", c), "PASS")
        del c["expected"]["seq"]
        self.assertEqual(result("arrivals", c), "FAIL")

    def test_a_restart_entrys_device_is_optional(self):
        c = case("timeline", "a heal's unrecorded receipt restarts on a new stream of the same recorder")
        entry = next(f["entry"] for f in c["expected"]["frames"] if f["entry"] and f["entry"]["kind"] == "restart")
        self.assertNotIn("device", entry)
        self.assertEqual(result("timeline", c), "PASS")
        entry["device"] = None
        self.assertEqual(result("timeline", c), "FAIL")

    def test_body_assemble_findings_are_read_as_a_verify_results(self):
        c = case("body", "a truncated body is malformed at its idx, and the walk stops there")
        c["expected"]["findings"][0]["someNewKey"] = 1
        self.assertEqual(result("body", c), "PASS")
        del c["expected"]["findings"][0]["kind"]
        self.assertEqual(result("body", c), "FAIL")

    def test_recorder_decisions_still_compare_whole(self):
        c = case("carrier", "a witnessed record round-trips, and its bundle verifies with both notes witnessed")
        c["verify"]["expected"]["someNewOutput"] = 1
        self.assertEqual(result("carrier", c), "PASS")
        c["bundle"]["someNewKey"] = 1
        self.assertEqual(result("carrier", c), "FAIL")
        c = case("redact", "concurrent redactions from two devices merge")
        c["verify"]["expected"]["someNewOutput"] = 1
        self.assertEqual(result("redact", c), "PASS")
        # The case's bundle is both input and expected, so the extra key goes
        # on the assembled side only.
        assembled = corpus._assembled_bundle
        with unittest.mock.patch.object(corpus, "_assembled_bundle", lambda c: dict(assembled(c), someNewKey=1)):
            self.assertEqual(result("redact", c), "FAIL")


class Match(unittest.TestCase):
    """outputs.match on its own: which keys are known comes from the table."""

    def test_a_known_key_the_checker_didnt_emit_fails(self):
        self.assertFalse(outputs.match(outputs.FINDING, {"streamId": "s", "idx": 1, "kind": "altered"},
                                       {"streamId": "s", "idx": 1}))

    def test_a_key_the_actual_carries_outside_the_shape_fails(self):
        self.assertFalse(outputs.match(outputs.REDACTED, {"passages": 1, "words": 2},
                                       {"passages": 1, "words": 2, "extra": 0}))

    def test_lists_compare_in_order_with_equal_lengths_and_scalars_exactly(self):
        runs = outputs.ListOf(outputs.ARRIVAL_RUN)
        a = {"day": 1, "kind": "typed", "len": 2}
        b = {"day": 1, "kind": "pasted", "len": 2}
        self.assertTrue(outputs.match(runs, [a, b], [a, b]))
        self.assertFalse(outputs.match(runs, [b, a], [a, b]))
        self.assertFalse(outputs.match(runs, [a], [a, b]))
        self.assertFalse(outputs.match(outputs.REDACTED, {"passages": 1, "words": True},
                                       {"passages": 1, "words": 1}))
        self.assertFalse(outputs.match(outputs.ARRIVALS_REPLAY, None, {"seq": 1, "runs": [], "removals": []}))


class TotalLine(unittest.TestCase):
    def test_with_no_skips_the_total_line_is_unchanged(self):
        code, lines = run_main(mini(encoding=[case("encoding", "")]))
        self.assertEqual((code, lines[-1]), (0, "TOTAL: 1 cases: 1 passed, 0 failed, 0 out of scope"))

    def test_with_skips_the_total_line_counts_them(self):
        code, lines = run_main(mini(someNewGroup=[{"op": "x", "name": "a"}], encoding=[case("encoding", "")]))
        self.assertEqual((code, lines[-1]), (0, "TOTAL: 2 cases: 1 passed, 0 failed, 0 out of scope, 1 skipped"))


if __name__ == "__main__":
    unittest.main()
