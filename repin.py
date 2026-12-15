"""Moves the pin to another revision of the published spec.

    python3 -I repin.py REVISION [--base URL]

REVISION is a revision's date, such as 2026-12-13. Reads the README's pin
table, downloads each file it lists from BASE/REVISION/ (BASE defaults to
https://dust.md/spec/record/v0) and the revision's page, BASE/REVISION, and
checks that the page lists each file's SHA-256. It then writes the files the
table keeps into spec/, and rewrites the table's hashes and the revision the
README names. It fetches nothing else, follows no redirect, and commits
nothing. With --base the files and the page that vouches for their hashes both
come from URL, so URL is what is trusted.

Nothing is written unless every file is fetched and listed. A revision that
isn't published, a file that isn't there, or a hash the page doesn't list: one
line `REFUSED: ...`; exit 2. A usage error, or a pin that can't be read or
written: one line on stderr; exit 64.
"""

import hashlib
import http.client
import os
import re
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from dustverify.cli import Parser, Usage, one_line  # noqa: E402

README = os.path.join(ROOT, "README.md")
SPEC = os.path.join(ROOT, "spec")
BASE = "https://dust.md/spec/record/v0"
LIMIT = 64 * 2**20
TIMEOUT = 60
ROW = re.compile(r"^(\| `([^`/]+)` \| (?:`spec/\2`|-) \| `)[0-9a-f]{64}(` \|)$", re.M)
PIN = re.compile(r"revision `[0-9]{4}-[0-9]{2}-[0-9]{2}` of format v0, at <https://dust\.md/spec/record/v0/[0-9]{4}-[0-9]{2}-[0-9]{2}>")
LEAD = re.compile(r"pinned here to revision `[0-9]{4}-[0-9]{2}-[0-9]{2}`")
REVISION = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")


class Refused(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is refused as the HTTP status it is: the files come from the
    URL named and nowhere it points to."""

    def redirect_request(self, *args, **kwargs):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def fetch(url):
    """The bytes at `url`, at most LIMIT of them."""
    try:
        # A plain client name: some hosts refuse urllib's default one.
        request = urllib.request.Request(url, headers={"User-Agent": "dust-record-verifier-repin"})
        with _OPENER.open(request, timeout=TIMEOUT) as r:
            data = r.read(LIMIT + 1)
    except urllib.error.HTTPError as e:
        raise Refused("%s: HTTP %d" % (url, e.code))
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as e:
        raise Refused("%s: %s" % (url, getattr(e, "reason", None) or e))
    if len(data) > LIMIT:
        raise Refused("%s: larger than %d bytes" % (url, LIMIT))
    return data


def read(path):
    with open(path, "rb") as f:
        return f.read()


def kept():
    """The files spec/ holds."""
    return sorted(n for n in os.listdir(SPEC) if not n.startswith("."))


def plan(revision, base):
    """(the README's new text, each kept file's new bytes by name, every file's new hash by name)."""
    try:
        readme = read(README).decode("utf-8")
    except (OSError, UnicodeError) as e:
        raise Usage("can't read the pin: %s" % e)
    if "\r" in readme:
        raise Usage("README.md has CR line endings; this script rewrites LF only")
    rows = [(m.group(2), m.group(0).split(" | ")[1] != "-") for m in ROW.finditer(readme)]
    if (len(PIN.findall(readme)) != 1 or len(LEAD.findall(readme)) != 1
            or sorted(n for n, keep in rows if keep) != kept()):
        raise Usage("README.md's pin table doesn't list spec/'s files in the form this script rewrites")
    base = base.rstrip("/")
    page = fetch("%s/%s" % (base, revision)).decode("utf-8", "replace")
    files = {name: fetch("%s/%s/%s" % (base, revision, name)) for name, _ in rows}
    hashes = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    # The page lists each file on a row of its own, its name beside its hash.
    rows_on_page = page.split("<tr")[1:]
    unlisted = [name for name in sorted(hashes)
                if not any(name in row and hashes[name] in row for row in rows_on_page)]
    if unlisted:
        raise Refused("revision %s's page doesn't list the SHA-256 of %s" % (revision, ", ".join(unlisted)))
    readme = ROW.sub(lambda m: m.group(1) + hashes[m.group(2)] + m.group(3), readme)
    readme = PIN.sub("revision `%s` of format v0, at <https://dust.md/spec/record/v0/%s>" % (revision, revision),
                     readme)
    readme = LEAD.sub("pinned here to revision `%s`" % revision, readme)
    return readme.encode("utf-8"), {name: files[name] for name, keep in rows if keep}, hashes


def write(contents):
    """Every file written beside its place first, then moved in; a move that
    fails puts back the files already moved, so the pin is left as it was."""
    staged = [(path + ".repin", path, data) for path, data in contents]
    before = {path: read(path) if os.path.exists(path) else None for _, path, _ in staged}
    moved = []
    try:
        for tmp, _, data in staged:
            with open(tmp, "wb") as f:
                f.write(data)
        try:
            for tmp, path, _ in staged:
                os.replace(tmp, path)
                moved.append(path)
        except OSError:
            for path in moved:
                if before[path] is None:
                    os.remove(path)
                else:
                    with open(path, "wb") as f:
                        f.write(before[path])
            raise
    finally:
        for tmp, _, _ in staged:
            if os.path.exists(tmp):
                os.remove(tmp)


def main(argv):
    p = Parser(prog="python3 -I repin.py", description="Moves the pin to another revision of the published spec.",
               epilog="Exit 0: spec/ and the README now match REVISION. Exit 2: refused, nothing written. "
                      "Exit 64: a usage error.")
    p.add_argument("revision", metavar="REVISION", help="the revision's date, such as 2026-12-13")
    p.add_argument("--base", default=BASE, metavar="URL", help="where revisions are published (default %s)" % BASE)
    try:
        args = p.parse_args(argv)
        if not REVISION.match(args.revision):
            raise Usage("REVISION must be a date, YYYY-MM-DD")
        if not args.base.startswith(("https://", "http://")):
            raise Usage("--base must be an http or https URL")
        readme, files, hashes = plan(args.revision, args.base)
        old = read(README).decode("utf-8")
        changed = [n for n in sorted(hashes) if hashes[n] not in old]
        try:
            write([(os.path.join(SPEC, n), data) for n, data in files.items()] + [(README, readme)])
        except OSError as e:
            raise Usage("can't write the pin: %s" % e)
    except (Usage, OSError) as e:
        print(one_line(e), file=sys.stderr)
        return 64
    except Refused as e:
        print("REFUSED: %s" % one_line(e))
        return 2
    print("Pinned to revision %s." % args.revision)
    print("Changed: %s." % (", ".join(changed) or "nothing"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
