"""Checks one file under the spec, offline.

    python3 -I check.py FILE [--json] [--backend NAME] [--keys KEYFILE]

FILE is an offline share page, a bare share envelope or a `.dustrecord`, told
apart by the bytes it opens with. Reads FILE and the key file only, fetches
nothing and writes no file. The witness keys are spec/witness-keys.json's
entries for the backend chosen (default prod), or KEYFILE's: the entries of
the one backend it names, or with --backend that backend's. The result names
the key file, the backend and how many keys that gave.

On success: a report in plain language, or with --json the result as JSON,
then a last line `CHECKED: ...`; exit 0, whatever the findings. A file
refused: one line `REFUSED: ...`; exit 2. A usage error: one line on stderr;
exit 64.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from dustverify import carrier, page, report  # noqa: E402
from dustverify.check import RECORD_BOUND, KeyFileError, check_file, key_set, kind_of  # noqa: E402
from dustverify.cli import Once, Parser, Usage, exit_code, one_line  # noqa: E402

BACKENDS = ("prod", "staging")
PUBLISHED = "spec/witness-keys.json"


def arguments(argv):
    p = Parser(prog="python3 -I check.py",
               description="Checks an offline share page, a share envelope or a .dustrecord under the spec, offline.",
               epilog="Exit 0: checked, whatever was found. Exit 2: the file was refused. Exit 64: a usage error.")
    p.add_argument("file", metavar="FILE", help="the file to check")
    p.add_argument("--json", action="store_true", help="print the result as JSON, not as a report")
    p.add_argument("--backend", action=Once, metavar="NAME",
                   help="which of the key file's entries to use: prod (the default) or staging, "
                        "or with --keys any name that file uses")
    p.add_argument("--keys", action=Once, metavar="KEYFILE",
                   help="a key file to use in place of spec/witness-keys.json")
    return p.parse_args(argv)


def keys_for(args):
    """(keys, what the result says of them)."""
    if args.keys is not None:
        shown, (backend, keys) = one_line(args.keys), key_set(args.keys, args.backend)
    else:
        backend = "prod" if args.backend is None else args.backend
        if backend not in BACKENDS:
            raise Usage("unknown backend %r: use prod or staging" % backend)
        shown, (backend, keys) = PUBLISHED, key_set(os.path.join(ROOT, *PUBLISHED.split("/")), backend)
    return keys, {"file": shown, "backend": backend, "count": len(keys)}


def refused(e):
    if isinstance(e, page.PageError):
        return "REFUSED: " + e.reason
    out = "REFUSED: " + e.code
    if e.line is not None:
        out += " at line %d" % e.line
    if e.record is not None:
        out += "; the record is %s, made by a newer recorder" % e.record
    return out


def main(argv):
    try:
        args = arguments(argv)
        keys, given = keys_for(args)
        try:
            with open(args.file, "rb") as f:
                # A file past its bound is refused before the rest of it is
                # read: a page's bound is the spec's (§9.6), a .dustrecord's
                # larger one this checker's own.
                data = f.read(page.FILE_BOUND + 1)
                if len(data) > page.FILE_BOUND and kind_of(data) == "record":
                    data += f.read(RECORD_BOUND + 1 - len(data))
        except OSError as e:
            raise Usage("can't read %s: %s" % (args.file, e.strerror or e))
    except (Usage, KeyFileError) as e:
        print(one_line(e), file=sys.stderr)
        return 64
    try:
        kind, result = check_file(data, keys)
        result["keys"] = given
    except (page.PageError, carrier.CarrierError) as e:
        print(refused(e))
        return 2
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print("\n".join(report.lines(kind, result)) + "\n")
    print(report.summary(kind, result))
    return 0


if __name__ == "__main__":
    sys.exit(exit_code(main))
