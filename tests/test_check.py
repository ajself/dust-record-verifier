"""The file checker (dustverify/check.py, dustverify/report.py and check.py):
pages written here around the corpus's own envelope texts, those envelopes and
their carriers bare, and temp copies of the published key file changed in
memory."""

import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import corpus, outputs, page, report  # noqa: E402
from dustverify.check import KeyFileError, check, check_file, kind_of, load_keys  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)
KEYS_PATH = os.path.join(ROOT, "spec", "witness-keys.json")
with open(KEYS_PATH, encoding="utf-8") as f:
    KEY_FILE = json.load(f)


def html(text):
    return ("<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>Replay</title></head><body>\n" + page.TAG +
            base64.b64encode(text.encode("utf-8")).decode("ascii") + "</script>\n</body></html>\n").encode("utf-8")


def carrier_of(text):
    """The bytes of the first record an envelope's text carries."""
    line = next(x for x in text.split("\n") if x.startswith('{"type":"record"'))
    return base64.b64decode(json.loads(line)["carrier"])


def command(*args, data=None, keys=None):
    """check.py run on a temp file holding `data`: FILE in `args` is its path,
    KEYS the path of a key file holding `keys`."""
    with tempfile.TemporaryDirectory() as d:
        paths = {"FILE": os.path.join(d, "replay.html"), "KEYS": os.path.join(d, "keys.json")}
        if data is not None:
            with open(paths["FILE"], "wb") as f:
                f.write(data)
        if keys is not None:
            with open(paths["KEYS"], "w", encoding="utf-8") as f:
                json.dump(keys, f)
        return subprocess.run([sys.executable, "-I", "-B", "check.py"] + [paths.get(a, a) for a in args],
                              cwd=ROOT, capture_output=True, text=True)


def first(op):
    return next(c for c in SPEC["statements"] if c["op"] == op and "text" in c)


class Check(unittest.TestCase):
    def test_each_statements_case_with_an_envelope_through_a_page(self):
        forms = set()
        n = 0
        for c in SPEC["statements"]:
            if c["op"] not in ("verify", "stamps") or "text" not in c or corpus._unclaimed(c):
                continue
            with self.subTest(c["name"]):
                got = check(html(c["text"]), c.get("keys") or [], c.get("viewerUserId"))
                self.assertEqual(got["envelope"], {k: c["envelope"][k] for k in ("id", "form", "madeAt")})
                if c["op"] == "verify":
                    self.assertTrue(outputs.match(outputs.VERIFY, c["expected"], got["verify"]))
                else:
                    self.assertTrue(outputs.match(outputs.STAMPS, c["expected"], {"stamps": got["stamps"]}))
                forms.add((c["op"], got["envelope"]["form"]))
                # Every result reads as a report, and the bare envelope as its page does.
                self.assertTrue(all(isinstance(x, str) for x in report.lines("page", got)))
                self.assertEqual(check_file(c["text"].encode("utf-8"), c.get("keys") or [], c.get("viewerUserId")),
                                 ("envelope", dict(got, warnings=[])))
            n += 1
        self.assertGreaterEqual(n, 23)
        self.assertTrue({("verify", "full"), ("verify", "shape"), ("stamps", "full"), ("stamps", "shape")} <= forms)


    def test_a_file_is_told_by_the_bytes_it_opens_with(self):
        text = first("verify")["text"]
        self.assertEqual(kind_of(text.encode("utf-8")), "envelope")
        self.assertEqual(kind_of(carrier_of(text)), "record")
        self.assertEqual(kind_of(html(text)), "page")
        self.assertEqual(kind_of(b""), "page")

    def test_a_carrier_alone_is_verified_without_step_7(self):
        c = first("verify")
        kind, got = check_file(carrier_of(c["text"]), c["keys"])
        self.assertEqual(kind, "record")
        self.assertEqual(sorted(got), ["record", "verify", "warnings"])
        self.assertIsNone(got["verify"]["statements"])
        self.assertEqual([n["verdict"] for n in got["verify"]["notes"]], ["witnessed"] * 3)
        self.assertEqual(got["verify"]["findings"], [])


class PageBound(unittest.TestCase):
    def test_a_page_past_its_bound_is_too_large_wherever_its_slot_sits(self):
        from unittest import mock
        from dustverify import carrier
        slot = page.TAG.encode("ascii") + b"QUJD</script>"
        for data in (b"<html>" + b" " * 64 + slot, b"<html>" + slot + b" " * 64):
            with self.subTest(data[:12]), mock.patch.object(page, "FILE_BOUND", 32):
                with self.assertRaises(carrier.CarrierError) as e:
                    check_file(data, [])
                self.assertEqual(e.exception.code, "tooLarge")


class RecordBound(unittest.TestCase):
    def test_a_dustrecord_past_the_checkers_bound_is_too_large(self):
        from unittest import mock
        from dustverify import carrier, check as file_check
        data = carrier_of(first("verify")["text"])
        self.assertEqual(check_file(data, [])[0], "record")
        with mock.patch.object(file_check, "RECORD_BOUND", len(data)):
            self.assertEqual(check_file(data, [])[0], "record")
        with mock.patch.object(file_check, "RECORD_BOUND", len(data) - 1):
            with self.assertRaises(carrier.CarrierError) as e:
                check_file(data, [])
        self.assertEqual(e.exception.code, "tooLarge")


class SecondSlot(unittest.TestCase):
    """A file can hold an envelope slot other than the one checked. The spec's
    page reader takes the first and is silent on a second (§9.6), so the check
    says what it left unread."""

    def setUp(self):
        self.c = first("verify")
        self.page = html(self.c["text"])
        self.slot = self.page[self.page.index(page.TAG.encode("ascii")):self.page.index(b"</script>") + 9]

    def checked(self, data):
        kind, got = check_file(data, self.c["keys"])
        return kind, got, "\n".join(report.lines(kind, got)), report.summary(kind, got)

    def test_an_ordinary_file_carries_no_warning(self):
        for data in (self.page, self.c["text"].encode("utf-8"), carrier_of(self.c["text"])):
            kind, got, text, last = self.checked(data)
            with self.subTest(kind):
                self.assertEqual(got["warnings"], [])
                self.assertNotIn("Warning", text)
                self.assertNotIn("warnings", last)

    def test_a_page_with_a_slot_hidden_ahead_of_the_one_shown_is_checked_with_a_warning(self):
        shown = next(html(c["text"]) for c in SPEC["statements"] if c["op"] == "verify" and "text" in c
                     and check(html(c["text"]), self.c["keys"])["envelope"] != check(self.page, self.c["keys"])["envelope"])
        decoy = shown.replace(b"<body>\n", b"<body>\n<!-- " + self.slot + b" -->\n")
        _, got, text, last = self.checked(decoy)
        self.assertEqual(len(got["warnings"]), 1)
        self.assertIn("\nWarning: this page holds 2 envelope slots. Only the first was checked", text)
        self.assertTrue(last.endswith("; warnings 1"))
        hidden = check(self.page, self.c["keys"])
        self.assertEqual((got["envelope"], got["verify"]), (hidden["envelope"], hidden["verify"]))

    def test_an_envelope_or_carrier_holding_a_slot_is_checked_with_a_warning(self):
        # An unknown line is kept byte for byte, its body unparsed (§7.5 rule 4), so it can hold the tag as a page does.
        line = b'{"type":"x-page","html":"' + self.slot + b'"}\n'
        for data, name in ((self.c["text"].encode("utf-8"), "an envelope"), (carrier_of(self.c["text"]), "a .dustrecord")):
            kind, got, text, last = self.checked(data + line)
            with self.subTest(kind):
                self.assertNotEqual(kind, "page")
                self.assertIn("It was read as %s by the bytes it opens with" % name, text)
                self.assertTrue(last.endswith("; warnings 1"))


class Report(unittest.TestCase):
    def report(self, c, kind="page"):
        data = {"page": html(c["text"]), "record": carrier_of(c["text"])}[kind]
        got = check_file(data, c.get("keys") or [])[1]
        return "\n".join(report.lines(kind, got)), report.summary(kind, got)

    def test_a_clean_full_share(self):
        text, last = self.report(first("verify"))
        self.assertIn("Findings: none.", text)
        self.assertIn("Witness notes: 3, all witnessed.", text)
        self.assertIn("Checkpoints: 3 verified, 3 of them covered", text)
        self.assertIn("countersignature: valid", text)
        self.assertIn("pending, no stamp yet", text)
        self.assertEqual(last, "CHECKED: full envelope e7e1a000-1111-4222-8333-444455556666: 0 findings; "
                               "notes witnessed 3; stamps pending 2")

    def test_each_finding_is_placed_and_each_kind_glossed_once(self):
        c = next(c for c in SPEC["statements"] if "text" in c and c["op"] == "verify"
                 and [f["kind"] for f in c["expected"]["findings"]].count("incomplete") == 3)
        text, _ = self.report(c)
        self.assertIn("Findings: 5.", text)
        self.assertEqual(text.count("\n  altered at stream "), 2)
        self.assertEqual(text.count("\n  incomplete at stream "), 3)
        self.assertEqual(text.count("\n  altered: "), 1)
        self.assertEqual(text.count("\n  incomplete: "), 1)
        self.assertIn(", genesis\n", text)
        self.assertIn("each genesis reads altered whether or not it was changed", text)

    def test_a_shape_share_reads_its_entries_for_notes(self):
        c = next(c for c in SPEC["statements"] if c.get("text", "").startswith('{"envelope":0')
                 and '"form":"shape"' in c["text"].split("\n")[0] and c["op"] == "verify")
        text, last = self.report(c)
        self.assertIn("the words are withheld", text)
        self.assertIn("The day summary's entries stand in:", text)
        self.assertIn("day summary: valid.", text)
        self.assertIn(", made 2026-11-20\n", text)
        self.assertIn("countersignature: valid, signed 2026-11-20.", text)
        self.assertIn("; notes none; ", last)

    def test_a_stamped_day_beside_unverified_notes_is_not_counted(self):
        text, _ = self.report(first("stamps"))
        self.assertIn("stamped under Bitcoin block header ", text)
        self.assertIn("3 of them not witnessed, so don't count this day as stamped.", text)

    def test_a_carrier_says_what_didnt_run(self):
        text, last = self.report(first("verify"), "record")
        self.assertIn("Steps 1 to 6 only.", text)
        self.assertIn("That is the record alone. The notes are read below.", text)
        self.assertNotIn("Stamps", text)
        self.assertEqual(last, "CHECKED: full record 3e8b1c47-2d9a-4f60-8a1b-7c5d9e2f4a83: 0 findings; "
                               "notes witnessed 3")

    def test_an_unknown_key_points_at_the_keys(self):
        text = "\n".join(report.lines("page", check(html(first("verify")["text"]), [])))
        self.assertEqual(text.count("unknownKey: signed under a key this check wasn't given."), 2)

    def test_no_findings_speaks_for_the_record_alone(self):
        c = next(c for c in SPEC["statements"] if c["name"].startswith("Full: a countersignature whose signature"))
        text, _ = self.report(c)
        self.assertIn("Findings: none. The record holds together", text)
        self.assertIn("countersignature: badSignature.", text)
        self.assertNotIn("sharing account", text)

    def test_a_time_past_any_date_prints_as_its_number(self):
        self.assertEqual(report._when(2 ** 53), str(2 ** 53))


class ReportLines(unittest.TestCase):
    """The lines no corpus case reaches through a file, from results built by hand."""

    def statements(self, notes=("witnessed",), form="full", **st):
        st = dict({"countersign": "valid", "serverTime": 86400, "account": "this", "extra": [], "day": "absent"}, **st)
        return report._statements({"statements": st, "notes": [{"verdict": v} for v in notes]}, form)

    def test_the_account_is_said_as_it_was_read(self):
        for account, said in (("this", "the witnessed notes are in the sharing account"),
                              ("other", "a witnessed note is in another account"),
                              ("unchecked", "the account wasn't checked"), ("aNewerReading", "aNewerReading")):
            self.assertEqual(self.statements(account=account)[1],
                             "  countersignature: valid, signed 1970-01-02 00:00 UTC; %s." % said)
        self.assertEqual(self.statements(notes=("unknownKey",))[1],
                         "  countersignature: valid, signed 1970-01-02 00:00 UTC.")

    def test_notes_the_countersignature_doesnt_name_are_counted(self):
        self.assertTrue(self.statements(extra=["a", "b"])[1].endswith("; 2 held that it doesn't name."))

    def test_a_day_summary_is_printed_when_there_is_one_or_the_share_is_a_shape(self):
        self.assertEqual(len(self.statements()), 2)
        self.assertEqual(self.statements(day="badSignature")[2], "  day summary: badSignature.")
        self.assertEqual(self.statements(notes=(), form="shape")[1:], ["  countersignature: valid, signed 1970-01-02.",
                                                             "  day summary: absent."])

    def test_each_stamp_reading_has_its_line(self):
        note = {"checkpoint": "witnessed"}
        self.assertEqual(report._stamps([]), ["Stamps: none, and no day is owed one."])
        got = report._stamps([{"day": 1, "reading": "stamped", "blockHash": "ab", "blockTime": 90000, "notes": [note] * 2},
                              {"day": 2, "reading": "rootMismatch"}])
        self.assertEqual(got[1:], ["  1970-01-02: stamped under Bitcoin block header ab (1970-01-02 01:00 UTC), "
                                   "covering 2. All of them witnessed.",
                                   "  1970-01-03: rootMismatch, the stamp doesn't check out."])

    def test_notes_are_counted_by_verdict(self):
        v = {"notes": [{"verdict": "witnessed"}, {"verdict": "badSignature"}, {"verdict": "badSignature"}]}
        self.assertEqual(report._notes(v, "full")[0], "Witness notes: 2 badSignature, 1 witnessed. "
                                                      "Only a witnessed note proves anything about the record.")
        self.assertEqual(report._notes({"notes": []}, "full"),
                         ["Witness notes: none. Nothing here says when any of this existed."])
        self.assertEqual(report._notes({"notes": [], "statements": None}, "shape"),
                         ["Witness notes: none. A shape share carries no notes, and no day summary's entries stand in."])

    def test_coverage_gives_the_span_the_witness_put_on_it(self):
        self.assertEqual(report._coverage([]), ["Checkpoints: none verified."])
        self.assertEqual(report._coverage([{"noteId": None}]),
                         ["Checkpoints: 1 verified, 0 of them covered by a witnessed note."])
        timed = [{"noteId": "a", "serverTime": 90000}, {"noteId": "b", "serverTime": 86400}, {"noteId": None}]
        self.assertEqual(report._coverage(timed),
                         ["Checkpoints: 3 verified, 2 of them covered by a witnessed note.",
                          "  The witness signed for them between 1970-01-02 00:00 UTC and 1970-01-02 01:00 UTC."])
        dated = [{"noteId": "a", "serverTime": None, "day": 3}, {"noteId": "b", "serverTime": None, "day": 1}]
        self.assertEqual(report._coverage(dated)[1], "  The witness dated them between 1970-01-02 and 1970-01-04.")

    def test_a_finding_kind_with_no_gloss_says_so(self):
        got = report._findings([{"kind": "aNewerKind", "streamId": "s", "idx": 2, "seq": 5, "noteId": "n"}], "full", None)
        self.assertEqual(got[1], "  aNewerKind at stream s, checkpoint 2, receipt 5, note n")
        self.assertEqual(got[-1], "  aNewerKind: a code this checker has no gloss for.")


class Command(unittest.TestCase):
    def test_a_page_is_checked(self):
        c = first("stamps")
        out = command("FILE", "--json", data=html(c["text"]))
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stderr, "")
        body, last = out.stdout.rstrip("\n").rsplit("\n", 1)
        self.assertTrue(last.startswith("CHECKED: full envelope %s: " % c["envelope"]["id"]), last)
        self.assertEqual(sorted(json.loads(body)), ["envelope", "keys", "stamps", "verify", "warnings"])

    def test_the_report_is_the_default_and_ends_in_the_same_line(self):
        c = first("stamps")
        plain, as_json = (command("FILE", *flags, data=html(c["text"])) for flags in ((), ("--json",)))
        self.assertEqual(plain.returncode, 0, plain.stderr)
        self.assertTrue(plain.stdout.startswith("Read an offline share page carrying a full share"))
        self.assertEqual(plain.stdout.splitlines()[-1], as_json.stdout.splitlines()[-1])

    def test_an_envelope_and_a_carrier_are_checked_bare(self):
        text = first("verify")["text"]
        out = command("FILE", data=text.encode("utf-8"))
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertTrue(out.stdout.startswith("Read a share envelope carrying a full share"))
        out = command("FILE", "--json", data=carrier_of(text))
        self.assertEqual(out.returncode, 0, out.stderr)
        body, last = out.stdout.rstrip("\n").rsplit("\n", 1)
        self.assertEqual(sorted(json.loads(body)), ["keys", "record", "verify", "warnings"])
        self.assertTrue(last.startswith("CHECKED: full record 3e8b1c47-2d9a-4f60-8a1b-7c5d9e2f4a83: 0 findings; "))

    def test_a_carrier_refused(self):
        whole = carrier_of(first("verify")["text"])
        out = command("FILE", data=whole[:-1])
        self.assertEqual((out.returncode, out.stdout, out.stderr), (2, "REFUSED: truncated\n", ""))
        out = command("FILE", data=whole.replace(b'{"type":"checkpoint"', b'{"type": "checkpoint"', 1))
        self.assertEqual((out.returncode, out.stdout, out.stderr), (2, "REFUSED: malformedLine at line 3\n", ""))

    def test_a_key_file_given_replaces_the_published_one(self):
        c = first("verify")
        entry = {"keyId": "376cda1c55a37562", "publicKey": base64.b64encode(bytes.fromhex(c["keys"][0])).decode()}
        keys = {"keys": [dict(entry, backend="corpus")]}
        for flags, verdict in ((("--keys", "KEYS"), "witnessed"), (("--keys", "KEYS", "--backend", "corpus"), "witnessed"),
                               ((), "unknownKey")):
            with self.subTest(flags):
                out = command("FILE", *flags, data=html(c["text"]), keys=keys)
                self.assertEqual(out.returncode, 0, out.stderr)
                self.assertIn("; notes %s 3; " % verdict, out.stdout.splitlines()[-1])
        mixed = {"keys": [dict(entry, backend="corpus"), dict(entry, backend="other")]}
        out = command("FILE", "--keys", "KEYS", data=html(c["text"]), keys=mixed)
        self.assertEqual((out.returncode, out.stdout), (64, ""))
        self.assertIn("more than one backend", out.stderr)
        out = command("FILE", "--keys", "KEYS", "--backend", "corpus", data=html(c["text"]), keys=mixed)
        self.assertIn("; notes witnessed 3; ", out.stdout.splitlines()[-1])

    def test_the_result_names_the_keys_it_was_judged_against(self):
        c = first("verify")
        entry = {"keyId": "376cda1c55a37562", "publicKey": base64.b64encode(bytes.fromhex(c["keys"][0])).decode()}
        keys = {"keys": [dict(entry, backend="corpus")]}
        out = command("FILE", "--keys", "KEYS", data=html(c["text"]), keys=keys)
        self.assertRegex(out.stdout.splitlines()[2], r"^  judged against 1 witness key: the corpus backend's in .*keys\.json$")
        out = command("FILE", "--keys", "KEYS", "--json", data=html(c["text"]), keys=keys)
        given = json.loads(out.stdout.rsplit("\n", 2)[0])["keys"]
        self.assertEqual((given["backend"], given["count"]), ("corpus", 1))
        out = command("FILE", "--backend", "staging", "--json", data=html(c["text"]))
        staging = sum(1 for e in KEY_FILE["keys"] if e["backend"] == "staging")
        self.assertEqual(json.loads(out.stdout.rsplit("\n", 2)[0])["keys"],
                         {"file": "spec/witness-keys.json", "backend": "staging", "count": staging})

    def test_a_backend_the_key_file_holds_no_key_for_is_a_usage_error(self):
        c = first("verify")
        entry = {"keyId": "376cda1c55a37562", "publicKey": base64.b64encode(bytes.fromhex(c["keys"][0])).decode()}
        for keys in ({"keys": [dict(entry, backend="corpus")]}, {"keys": []}):
            with self.subTest(keys):
                out = command("FILE", "--keys", "KEYS", "--backend", "prod", data=html(c["text"]), keys=keys)
                self.assertEqual((out.returncode, out.stdout), (64, ""))
                self.assertIn("holds no key for the backend prod", out.stderr)
        self.assertIn("it holds corpus", command("FILE", "--keys", "KEYS", "--backend", "prod", data=html(c["text"]),
                                                 keys={"keys": [dict(entry, backend="corpus")]}).stderr)

    def test_help_exits_0(self):
        out = command("--help")
        self.assertEqual((out.returncode, out.stderr), (0, ""))
        self.assertIn("--keys KEYFILE", out.stdout)

    def test_staging_is_a_backend_too(self):
        c = next(c for c in SPEC["statements"] if c["op"] == "stamps")
        out = command("FILE", "--backend", "staging", data=html(c["text"]))
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertTrue(out.stdout.rstrip("\n").rsplit("\n", 1)[1].startswith("CHECKED: "))

    def test_a_refused_envelope_names_its_line(self):
        c = next(c for c in SPEC["share"] if c["op"] == "rejects" and c.get("line") == 4)
        out = command("FILE", data=html(c["text"]))
        self.assertEqual((out.returncode, out.stdout, out.stderr), (2, "REFUSED: malformedLine at line 4\n", ""))

    def test_a_newer_record_is_named(self):
        c = SPEC["share"][77]
        out = command("FILE", data=html(c["text"]))
        self.assertEqual(out.stdout, "REFUSED: malformedLine at line 2; the record is unsupportedVersion, "
                                     "made by a newer recorder\n")
        self.assertEqual(out.returncode, 2)

    def test_a_page_refused(self):
        for data, said in ((page.TAG.encode("ascii"), "the page holds no envelope: its envelope slot is empty"),
                           (page.TAG.encode("ascii") + b"A-B=", "the page is damaged: its envelope isn't base64")):
            with self.subTest(said):
                out = command("FILE", data=data)
                self.assertEqual((out.returncode, out.stdout), (2, "REFUSED: %s\n" % said))

    def test_a_file_of_no_kind_is_refused_as_one(self):
        said = ('REFUSED: not a file this checker reads: it opens with neither {"envelope": nor {"version": '
                "and holds no offline share page envelope slot\n")
        text = first("verify")["text"].encode("utf-8")
        for data in (b"<html></html>\n", b"", b"\xff\xfe\x00", b"\xef\xbb\xbf" + text, b" " + text,
                     b"\n" + carrier_of(text.decode("utf-8"))):
            with self.subTest(data[:12]):
                out = command("FILE", data=data)
                self.assertEqual((out.returncode, out.stdout, out.stderr), (2, said, ""))

    def test_usage_errors(self):
        for args in ((), ("FILE",), ("FILE", "--backend", "nope"), ("FILE", "--backend"), ("FILE", "--viewer"),
                     ("FILE", "--backend", "prod", "--backend", "staging"), ("FILE", "FILE"), ("FILE", "--js"),
                     ("FILE", "--keys", "KEYS"), ("FILE", "--keys", "KEYS", "--keys", "KEYS"),
                     ("FILE", "--backend", ""), ("bad\nname",)):
            with self.subTest(args):
                data = html(SPEC["share"][0]["text"]) if args[1:] else None
                out = command(*args, data=data)
                self.assertEqual(out.returncode, 64)
                self.assertEqual(out.stdout, "")
                self.assertEqual(len(out.stderr.splitlines()), 1)

    def test_an_error_line_shows_control_characters_as_text(self):
        out = command("no\x1b[31msuch\u202efile")
        self.assertEqual((out.returncode, out.stdout), (64, ""))
        self.assertIn("no\\x1b[31msuch\\u202efile", out.stderr)
        self.assertTrue(out.stderr.rstrip("\n").isprintable())

    def test_a_reader_that_leaves_ends_it_quietly(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "replay.html")
            with open(path, "wb") as f:
                f.write(html(first("verify")["text"]))
            p = subprocess.Popen([sys.executable, "-I", "-B", "check.py", path, "--json"], cwd=ROOT,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            p.stdout.close()
            err = p.stderr.read()
            p.stderr.close()
            self.assertEqual((p.wait(), err), (1, b""))


class LoadKeys(unittest.TestCase):
    def loaded(self, data, backend="prod"):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "witness-keys.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f)
            return load_keys(path, backend)

    def test_each_backend_loads_only_its_own_entries(self):
        for backend in ("prod", "staging"):
            want = [base64.b64decode(e["publicKey"]).hex() for e in KEY_FILE["keys"] if e["backend"] == backend]
            with self.subTest(backend):
                self.assertTrue(want)
                self.assertEqual(load_keys(KEYS_PATH, backend), want)
        self.assertNotEqual(load_keys(KEYS_PATH, "prod"), load_keys(KEYS_PATH, "staging"))

    def test_with_no_backend_the_files_one_backend_is_taken(self):
        with self.assertRaises(KeyFileError) as e:
            load_keys(KEYS_PATH, None)
        self.assertIn("prod, staging", str(e.exception))
        data = {"keys": [k for k in KEY_FILE["keys"] if k["backend"] == "staging"]}
        self.assertEqual(self.loaded(data, None), load_keys(KEYS_PATH, "staging"))

    def test_with_no_backend_every_entry_must_name_one(self):
        staging = [k for k in KEY_FILE["keys"] if k["backend"] == "staging"]
        unnamed = {k: v for k, v in staging[0].items() if k != "backend"}
        for entries in ([unnamed], staging + [unnamed], staging + [dict(unnamed, backend=7)], staging + ["x"], []):
            with self.subTest(entries):
                with self.assertRaises(KeyFileError):
                    self.loaded({"keys": entries}, None)
        self.assertEqual(self.loaded({"keys": staging + [unnamed]}, "staging"), load_keys(KEYS_PATH, "staging"))

    def test_a_backend_with_no_entry_is_refused(self):
        with self.assertRaises(KeyFileError) as e:
            load_keys(KEYS_PATH, "nope")
        self.assertIn("it holds prod, staging", str(e.exception))

    def test_only_the_keys_list_is_read(self):
        want = load_keys(KEYS_PATH, "prod")
        data = json.loads(json.dumps(KEY_FILE))
        data["keys"][0]["revokedAt"] = "2027-01-01"
        data["keys"][2]["note"] = 7
        self.assertEqual(self.loaded(data), want)
        data["version"] = 9
        del data["$comment"]
        self.assertEqual(self.loaded(data), want)
        del data["version"]
        self.assertEqual(self.loaded(data), want)

    def test_a_key_id_one_digit_off_is_refused(self):
        data = json.loads(json.dumps(KEY_FILE))
        entry = next(e for e in data["keys"] if e["backend"] == "prod")
        entry["keyId"] = entry["keyId"][:-1] + ("0" if entry["keyId"][-1] != "0" else "1")
        with self.assertRaises(KeyFileError):
            self.loaded(data)

    def test_a_public_key_that_isnt_32_bytes_is_refused(self):
        data = json.loads(json.dumps(KEY_FILE))
        entry = next(e for e in data["keys"] if e["backend"] == "prod")
        entry["publicKey"] = base64.b64encode(base64.b64decode(entry["publicKey"])[:31]).decode("ascii")
        with self.assertRaises(KeyFileError):
            self.loaded(data)


if __name__ == "__main__":
    unittest.main()
