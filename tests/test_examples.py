"""The files in examples/: each is what examples/build.py writes from the
corpus today, and each reads as the README says it does."""

import base64
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EXAMPLES = os.path.join(ROOT, "examples")
sys.path.insert(0, EXAMPLES)

import build  # noqa: E402

sys.path.insert(0, ROOT)
from dustverify import page  # noqa: E402


def checked(name):
    out = subprocess.run([sys.executable, "-I", "-B", "check.py", os.path.join("examples", name), "--keys",
                          os.path.join("examples", "keys.json")], cwd=ROOT, capture_output=True, text=True)
    return out.returncode, out.stdout


class Examples(unittest.TestCase):
    def test_each_file_is_what_the_builder_writes(self):
        for name, data in build.files().items():
            with self.subTest(name), open(os.path.join(EXAMPLES, name), "rb") as f:
                self.assertEqual(f.read(), data)

    def test_the_clean_share_checks_out(self):
        code, out = checked("clean.html")
        self.assertEqual(code, 0)
        self.assertIn("Findings: none.", out)
        self.assertTrue(out.endswith(": 0 findings; notes witnessed 3; stamps pending 2\n"), out)

    def test_the_tampered_share_names_the_changed_receipt(self):
        code, out = checked("tampered.html")
        self.assertEqual(code, 0)
        self.assertIn("  altered at stream 6a2f8d14-3b7c-4e19-a05d-8c1e2b9f7d40, checkpoint 1, receipt 1\n", out)
        self.assertTrue(out.endswith(": 1 findings; notes witnessed 3; stamps pending 2\n"), out)

    def test_the_two_pages_differ_by_one_word(self):
        built = build.files()
        clean, tampered = (base64.b64decode(json.loads(page.payload(built[n]).split(b"\n")[1])["carrier"])
                           for n in ("clean.html", "tampered.html"))
        changed = [(a, b) for a, b in zip(clean.split(b"\n"), tampered.split(b"\n")) if a != b]
        self.assertEqual(len(clean), len(tampered))
        self.assertEqual(len(changed), 1)
        was, now = (base64.b64decode(json.loads(x)["openings"]) for x in changed[0])
        self.assertEqual((was[-11:], now[-11:]), (b"Hello world", b"Hello there"))


if __name__ == "__main__":
    unittest.main()
