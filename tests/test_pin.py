"""The pin: spec/ holds exactly the files the README's table keeps, each with
the SHA-256 the table gives, and the table lists the revision's spec and
corpus guide too."""

import hashlib
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
    README = f.read()
ROWS = re.findall(r"^\| `([^`/]+)` \| (`spec/[^`]+`|-) \| `([0-9a-f]{64})` \|$", README, re.M)


class Pin(unittest.TestCase):
    def test_the_table_lists_the_revisions_files(self):
        self.assertEqual(sorted(n for n, _, _ in ROWS),
                         ["conformance.md", "record-format.md", "record.json", "witness-keys.json", "word-count.json"])

    def test_the_readme_keeps_the_files_spec_holds(self):
        kept = [n for n, k, _ in ROWS if k != "-"]
        for name, k, _ in ROWS:
            if k != "-":
                self.assertEqual(k, "`spec/%s`" % name)
        self.assertEqual(sorted(kept), sorted(os.listdir(os.path.join(ROOT, "spec"))))

    def test_each_kept_file_has_the_hash_the_readme_gives(self):
        for name, k, digest in ROWS:
            if k == "-":
                continue
            with self.subTest(name), open(os.path.join(ROOT, "spec", name), "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), digest)

    def test_the_readme_names_one_revision(self):
        dates = set(re.findall(r"revision `(\d{4}-\d{2}-\d{2})`", README))
        self.assertEqual(len(dates), 1)
        self.assertIn("<https://dust.md/spec/record/v0/%s>" % dates.pop(), README)


if __name__ == "__main__":
    unittest.main()
