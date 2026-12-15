"""repin.py, run in a copy of this checker against a local HTTP server that
stands in for the published revisions."""

import hashlib
import http.server
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
    ROWS = re.findall(r"^\| `([^`/]+)` \| (`spec/[^`]+`|-) \| `[0-9a-f]{64}` \|$", f.read(), re.M)
NAMES = [name for name, _ in ROWS]
KEPT = [name for name, kept in ROWS if kept != "-"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Site(http.server.ThreadingHTTPServer):
    """Serves `self.files`, a dict of path to bytes; a path in `self.moved`
    redirects to its value; any other path is a 404."""

    def __init__(self):
        self.files = {}
        self.moved = {}
        self.asked = []
        super().__init__(("127.0.0.1", 0), Handler)


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.asked.append(self.path)
        data = self.server.files.get(self.path)
        if self.path in self.server.moved:
            self.send_response(302)
            self.send_header("Location", self.server.moved[self.path])
        else:
            self.send_response(404 if data is None else 200)
        self.end_headers()
        self.wfile.write(data or b"")

    def log_message(self, *args):
        pass


class Repin(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.here = os.path.join(self.dir.name, "here")
        os.makedirs(os.path.join(self.here, "dustverify"))
        for name in ("repin.py", "README.md", os.path.join("dustverify", "cli.py")):
            shutil.copy(os.path.join(ROOT, name), os.path.join(self.here, name))
        os.makedirs(os.path.join(self.here, "spec"))
        for name in KEPT:
            shutil.copy(os.path.join(ROOT, "spec", name), os.path.join(self.here, "spec", name))
        self.site = Site()
        threading.Thread(target=self.site.serve_forever, daemon=True).start()
        self.addCleanup(self.site.server_close)
        self.addCleanup(self.site.shutdown)
        self.base = "http://127.0.0.1:%d/v0" % self.site.server_address[1]
        self.publish("2030-01-01", {name: ("first " + name).encode() for name in NAMES})

    def publish(self, revision, files, listed=None):
        """Serves a revision's files, and its page listing `listed` (default: every file's hash)."""
        for name, data in files.items():
            self.site.files["/v0/%s/%s" % (revision, name)] = data
        listed = files if listed is None else listed
        self.site.files["/v0/" + revision] = ("<table>%s</table>" % "".join(
            "<tr><td>%s</td><td>%s</td></tr>" % (n, sha(d)) for n, d in listed.items())).encode()

    def repin(self, *argv):
        return subprocess.run((sys.executable, "-I", "-B", os.path.join(self.here, "repin.py")) + argv,
                              capture_output=True, text=True)

    def state(self):
        """What a re-pin may write: (spec/'s files by name, the README)."""
        spec = os.path.join(self.here, "spec")
        files = {}
        for name in sorted(os.listdir(spec)):
            with open(os.path.join(spec, name), "rb") as f:
                files[name] = f.read()
        with open(os.path.join(self.here, "README.md"), encoding="utf-8") as f:
            return files, f.read()

    def test_the_files_and_the_readme_move_to_the_revision_named(self):
        out = self.repin("2030-01-01", "--base", self.base)
        self.assertEqual((out.returncode, out.stderr), (0, ""))
        self.assertEqual(out.stdout.splitlines()[0], "Pinned to revision 2030-01-01.")
        files, readme = self.state()
        self.assertEqual(files, {name: ("first " + name).encode() for name in KEPT})
        self.assertIn("pinned here to revision `2030-01-01`", readme)
        self.assertIn("revision `2030-01-01` of format v0, at <https://dust.md/spec/record/v0/2030-01-01>", readme)
        for name, kept in ROWS:
            self.assertIn("| `%s` | %s | `%s` |" % (name, kept, sha(("first " + name).encode())), readme)
        self.assertEqual(self.repin("2030-01-01", "--base", self.base).stdout.splitlines()[1], "Changed: nothing.")

        second = {name: ("first " + name).encode() for name in NAMES}
        second["record.json"], second["record-format.md"] = b"second", b"second spec"
        self.publish("2030-02-01", second)
        out = self.repin("2030-02-01", "--base", self.base)
        self.assertEqual(out.stdout.splitlines(), ["Pinned to revision 2030-02-01.",
                                                   "Changed: record-format.md, record.json."])
        files, readme = self.state()
        self.assertEqual(files["record.json"], b"second")
        self.assertNotIn("record-format.md", files)
        self.assertIn("`%s` |" % sha(b"second spec"), readme)

    def test_only_the_revisions_page_and_files_are_fetched(self):
        self.assertEqual(self.repin("2030-01-01", "--base", self.base).returncode, 0)
        self.assertEqual(sorted(self.site.asked), sorted(["/v0/2030-01-01"] + ["/v0/2030-01-01/" + n for n in NAMES]))

    def test_a_redirect_is_refused_and_not_followed(self):
        before = self.state()
        self.publish("2030-08-01", {name: b"elsewhere" for name in NAMES})
        self.site.moved["/v0/2030-09-01"] = "/v0/2030-08-01"
        out = self.repin("2030-09-01", "--base", self.base)
        self.assertEqual((out.returncode, out.stdout), (2, "REFUSED: %s/2030-09-01: HTTP 302\n" % self.base))
        self.assertEqual(self.site.asked, ["/v0/2030-09-01"])
        self.assertEqual(self.state(), before)

    def test_each_row_takes_its_own_files_hash(self):
        files = {name: ("first " + name).encode() for name in NAMES}
        files["word-count.json"], files["witness-keys.json"] = b"one", b"two"
        self.publish("2030-03-01", files)
        self.assertEqual(self.repin("2030-03-01", "--base", self.base).returncode, 0)
        files, readme = self.state()
        for name in ("word-count.json", "witness-keys.json"):
            self.assertIn("| `%s` | `spec/%s` | `%s` |" % (name, name, sha(files[name])), readme)

    def test_a_refusal_writes_nothing(self):
        before = self.state()
        files = {name: ("first " + name).encode() for name in NAMES}
        self.publish("2030-04-01", files, listed={n: d for n, d in files.items() if n != "record.json"})
        del files["witness-keys.json"]
        self.publish("2030-05-01", files)
        for revision, said in (("2030-04-01", "REFUSED: revision 2030-04-01's page doesn't list the SHA-256 of "
                                              "record.json\n"),
                               ("2030-05-01", "REFUSED: %s/2030-05-01/witness-keys.json: HTTP 404\n" % self.base),
                               ("2030-06-01", "REFUSED: %s/2030-06-01: HTTP 404\n" % self.base)):
            with self.subTest(revision):
                out = self.repin(revision, "--base", self.base)
                self.assertEqual((out.returncode, out.stdout, out.stderr), (2, said, ""))
                self.assertEqual(self.state(), before)

    def test_a_hash_counts_only_on_its_own_files_row(self):
        before = self.state()
        files = {name: ("first " + name).encode() for name in NAMES}
        swapped = dict(files, **{"record.json": files["word-count.json"], "word-count.json": files["record.json"]})
        self.publish("2030-07-01", files, listed=swapped)  # each hash on the other file's row
        out = self.repin("2030-07-01", "--base", self.base)
        self.assertEqual(out.returncode, 2)
        self.assertIn("doesn't list the SHA-256 of record.json, word-count.json", out.stdout)
        self.assertEqual(self.state(), before)

    def test_a_write_that_fails_leaves_the_pin_as_it_was(self):
        before = self.state()
        spec = os.path.join(self.here, "spec")
        os.chmod(spec, 0o555)
        self.addCleanup(os.chmod, spec, 0o755)
        out = self.repin("2030-01-01", "--base", self.base)
        self.assertEqual((out.returncode, out.stdout, out.stderr.count("\n")), (64, "", 1))
        self.assertTrue(out.stderr.startswith("can't write the pin: "), out.stderr)
        self.assertEqual(self.state(), before)

    def test_a_readme_out_of_form_is_refused_before_anything_is_fetched(self):
        before = self.state()
        path = os.path.join(self.here, "README.md")
        for change in (lambda t: t.replace("| `record.json` | `spec/record.json` |", "| `record.json` | `spec/..` |"),
                       lambda t: t.replace("| `record.json` | `spec/record.json` |", "| `record.json` | - |"),
                       lambda t: t.replace("pinned here to revision", "pinned to revision"),
                       lambda t: t.replace("of format v0, at <https://dust.md", "of format v0, at <https://other"),
                       lambda t: t.replace("\n", "\r\n")):
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(change(before[1]))
            out = self.repin("2030-01-01", "--base", self.base)
            self.assertEqual((out.returncode, out.stdout, out.stderr.count("\n")), (64, "", 1))
            self.assertEqual(self.state()[0], before[0])
        self.assertEqual(self.site.asked, [])

    def test_usage_errors_exit_64_and_write_nothing(self):
        before = self.state()
        for argv in ((), ("-x",), ("2030-1-1",), ("2030-01-01\n",), ("2030-01-01", "extra"), ("2030-01-01", "--base"),
                     ("2030-01-01", "--base", "file:///tmp"), ("\u0662\u0660\u0663\u0660-01-01",)):
            with self.subTest(argv):
                out = self.repin(*argv)
                self.assertEqual((out.returncode, out.stdout, out.stderr.count("\n")), (64, "", 1))
        self.assertEqual(self.state(), before)
        self.assertEqual(self.site.asked, [])


if __name__ == "__main__":
    unittest.main()
