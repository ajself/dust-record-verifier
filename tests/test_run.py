"""run.py's command line: the per-group summary, the table, --group, and each
way it exits. Every corpus here is real cases from spec/record.json, changed in
memory and written to a temp file."""

import copy
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

import run as runner  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)


def main(*argv, corpus=None, text=None):
    """(exit code, stdout lines, stderr) of run.py; CORPUS in argv is the temp file."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "record.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(corpus) if text is None else text)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = runner.main([path if a == "CORPUS" else a for a in argv])
            except SystemExit as e:  # --help
                code = e.code
        return code, out.getvalue().splitlines(), err.getvalue()


def small():
    """Two groups: one passing case, one out of scope, one that fails."""
    failing = copy.deepcopy(SPEC["encoding"][0])
    failing["hex"] = "01"
    return {"corpusVersion": 1, "encoding": [SPEC["encoding"][0], failing], "coalesce": SPEC["coalesce"][:1]}


class Summary(unittest.TestCase):
    def test_the_default_is_one_line_per_group_in_corpus_order(self):
        code, lines, err = main("CORPUS", corpus=small())
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(lines[:3], ["group     cases  passed  failed  out of scope  skipped",
                                     "encoding      2       1       1             0        0",
                                     "coalesce      1       0       0             1        0"])
        self.assertEqual(lines[-1], "TOTAL: 3 cases: 1 passed, 1 failed, 1 out of scope")

    def test_a_failing_case_prints_its_full_values_and_exits_1(self):
        code, lines, _ = main("CORPUS", corpus=small())
        at = lines.index("FAILED: encoding/varint: varint 0")
        self.assertEqual(code, 1)
        self.assertEqual(lines[at + 1], '  expected: {"hex": "01", "value": 0}')
        self.assertEqual(lines[at + 2], '  actual:   {"hex": "00", "value": 1}')

    def test_the_shipped_corpus_has_no_failure(self):
        code, lines, err = main(os.path.join(ROOT, "spec", "record.json"))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(len(lines), len([g for g, v in SPEC.items() if isinstance(v, list) and isinstance(v[0], dict)]) + 3)
        self.assertNotIn("FAILED", "\n".join(lines))

    def test_the_columns_line_up_under_a_long_group_name(self):
        _, lines, _ = main("CORPUS", corpus={"aGroupWithALongName": [{"op": "x", "name": "y"}]})
        self.assertEqual(lines[:2], ["group                cases  passed  failed  out of scope  skipped",
                                     "aGroupWithALongName      1       0       0             0        1"])


class Table(unittest.TestCase):
    def test_table_is_a_row_per_case_and_full_leaves_nothing_cut(self):
        long = {"corpusVersion": 1, "digest": [c for c in SPEC["digest"] if c["op"] == "leaf"][:1]}
        code, cut, _ = main("CORPUS", "--table", corpus=long)
        self.assertEqual(code, 0)
        self.assertEqual(cut[0], "| # | case | steps | expected | actual | result |")
        self.assertTrue(cut[2].startswith("| 1 | digest/leaf: "))
        self.assertIn("…` | (same) | PASS |", cut[2])
        for flags in (("--full",), ("--table", "--full")):
            _, full, _ = main("CORPUS", *flags, corpus=long)
            self.assertTrue(full[2].startswith("| 1 | digest/leaf: "))
            self.assertNotIn("…", full[2])
            self.assertNotIn("(same)", full[2])

    def test_the_table_of_the_shipped_corpus_is_the_one_in_results(self):
        _, lines, _ = main(os.path.join(ROOT, "spec", "record.json"), "--table")
        with open(os.path.join(ROOT, "results", "corpus-table.md"), encoding="utf-8") as f:
            self.assertEqual("\n".join(lines) + "\n", f.read())

    def test_a_failing_case_prints_its_full_values_under_the_table_too(self):
        _, lines, _ = main("CORPUS", "--table", corpus=small())
        self.assertIn("FAILED: encoding/varint: varint 0", lines)

    def test_what_a_corpus_names_prints_on_one_line(self):
        odd = {"a\nb|c": [{"op": "x", "name": "one\ntwo|three\x1b[31m\ud800"}],
               "verify": [dict(SPEC["verify"][0], requires=["p|q", "r\ns"])]}
        code, lines, err = main("CORPUS", "--table", corpus=odd)
        self.assertEqual((code, err, len(lines)), (0, "", 6))
        self.assertEqual(lines[2], "| 1 | a\\u000ab\\|c/x: one\\u000atwo\\|three\\u001b[31m\\ud800 "
                                   "| - | - | - | SKIPPED: unknown group |")
        self.assertTrue(lines[3].endswith("| SKIPPED: requires p\\|q, r\\u000as |"))
        _, lines, _ = main("CORPUS", corpus=odd)
        self.assertEqual(lines[1], "a\\u000ab|c      1       0       0             0        1")

    def test_group_keeps_one_groups_cases_and_the_corpus_numbering(self):
        code, lines, _ = main("CORPUS", "--group", "coalesce", "--table", corpus=small())
        self.assertEqual(code, 0)
        self.assertTrue(lines[2].startswith("| 3 | coalesce/"))
        self.assertEqual(lines[-1], "TOTAL: 1 cases: 0 passed, 0 failed, 1 out of scope")
        _, lines, _ = main("CORPUS", "--group", "coalesce", corpus=small())
        self.assertEqual(len(lines), 4)

    def test_a_group_is_its_corpus_key_whatever_the_key_holds(self):
        doc = {"a/b": [{"op": "x", "name": "y"}], "a": [{"op": "x", "name": "y"}, {"op": "x", "name": "z"}]}
        _, lines, _ = main("CORPUS", corpus=doc)
        self.assertEqual([line.split()[:2] for line in lines[1:3]], [["a/b", "1"], ["a", "2"]])
        self.assertEqual(main("CORPUS", "--group", "a/b", corpus=doc)[1][-1].split(":")[1], " 1 cases")
        self.assertEqual(main("CORPUS", "--group", "a", corpus=doc)[1][-1].split(":")[1], " 2 cases")


class Exits(unittest.TestCase):
    def test_usage_errors_are_one_line_on_stderr_and_exit_64(self):
        for argv, said in ((("CORPUS", "--group", "nope"), "no group 'nope' in the corpus: it holds encoding, coalesce\n"),
                           (("CORPUS", "--group", ""), "no group '' in the corpus: it holds encoding, coalesce\n"),
                           (("CORPUS", "--bogus"), "unrecognized arguments: --bogus (python3 -I run.py --help)\n"),
                           (("CORPUS", "--group", "a", "--group", "b"), "--group given twice (python3 -I run.py --help)\n"),
                           (("CORPUS", "--tab"), "unrecognized arguments: --tab (python3 -I run.py --help)\n")):
            with self.subTest(argv):
                self.assertEqual(main(*argv, corpus=small()), (64, [], said))

    def test_a_corpus_that_cant_be_read_exits_64(self):
        code, lines, err = main(os.path.join(ROOT, "no", "such\nfile"))
        self.assertEqual((code, lines), (64, []))
        self.assertEqual(err.count("\n"), 1)
        self.assertTrue(err.startswith("can't read "))

    def test_a_file_that_isnt_a_corpus_is_refused(self):
        for text, said in (("# a page", "REFUSED: not JSON"), ("[1, 2]", "REFUSED: not a JSON object"),
                           ("[" * 200000 + "]" * 200000, "REFUSED: not JSON"), ("{", "REFUSED: not JSON"),
                           ('{"corpusVersion": [2]}', "REFUSED: corpusVersion list; this checker supports 1")):
            with self.subTest(text[:8]):
                self.assertEqual(main("CORPUS", text=text), (2, [said], ""))

    def test_a_corpus_with_no_cases_has_no_group_to_name(self):
        self.assertEqual(main("CORPUS", "--group", "x", corpus={}),
                         (64, [], "no group 'x' in the corpus: it holds no cases\n"))

    def test_a_case_holding_the_wrong_types_is_a_row_not_a_crash(self):
        deep = "[" * 200 + "]" * 200
        text = '{"encoding": [{"op": [1], "name": "x"}, {"op": %s, "name": %s, "requires": %s}]}' % (deep, deep, deep)
        code, lines, err = main("CORPUS", "--table", text=text)
        self.assertEqual((code, err), (1, ""))
        self.assertTrue(lines[2].startswith("| 1 | encoding/?: x | ? | `(case ran)` | "))
        self.assertEqual(lines[3], "| 2 | encoding/?: ? | ? | `(requires)` | `requires is not a list of strings` | FAIL |")

    def test_a_group_entry_that_isnt_a_case_fails_its_row(self):
        for cases in ([SPEC["encoding"][0], "stray"], ["stray", SPEC["encoding"][0]]):
            code, lines, _ = main("CORPUS", corpus={"encoding": cases})
            self.assertEqual((code, lines[-1]), (1, "TOTAL: 2 cases: 1 passed, 1 failed, 0 out of scope"))
            self.assertIn("FAILED: encoding/?: ?", lines)

    def test_help_exits_0(self):
        code, lines, err = main("--help")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("--group NAME", "\n".join(lines))


if __name__ == "__main__":
    unittest.main()
