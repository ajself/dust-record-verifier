"""Runs every corpus case and prints how each group did.

    python3 -I run.py [CORPUS] [--group NAME] [--table] [--full]

CORPUS defaults to spec/record.json. The default output is one line per group;
--table prints one row per case, with long values cut to fit, and --full prints
that table with nothing cut. --group keeps one group's cases. Either way the
full values of any failing case follow, then a last line `TOTAL: ...`.

Exit 0: no case failed. Exit 1: one did. Exit 2: the corpus was refused, one
line `REFUSED: ...`. Exit 64: a usage error, one line on stderr.
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from dustverify.cli import Once, Parser, Usage, exit_code, one_line  # noqa: E402
from dustverify.corpus import CorpusRefused, run  # noqa: E402

COLUMNS = ("passed", "failed", "out of scope", "skipped")


def arguments(argv):
    p = Parser(prog="python3 -I run.py",
               description="Runs every case of a corpus against this checker.",
               epilog="Exit 0: no case failed. Exit 1: one did. Exit 2: the corpus was refused. "
                      "Exit 64: a usage error.")
    p.add_argument("corpus", metavar="CORPUS", nargs="?", default=os.path.join(ROOT, "spec", "record.json"),
                   help="the corpus to run (default spec/record.json)")
    p.add_argument("--group", action=Once, metavar="NAME", help="run one group's cases only, e.g. verify")
    p.add_argument("--table", action="store_true", help="print one row per case, not one line per group")
    p.add_argument("--full", action="store_true", help="--table with every expected and actual value printed whole")
    return p.parse_args(argv)


def shown(s):
    """A corpus's text made safe to print on one line: control characters and
    lone surrogates as escapes."""
    return re.sub("[\\x00-\\x1f\\x7f-\\x9f\\ud800-\\udfff]", lambda m: "\\u%04x" % ord(m.group()), s)


def cell(s):
    return shown(s).replace("|", "\\|")


def column(result):
    if result == "PASS":
        return 0
    if result == "FAIL":
        return 1
    return 2 if result.startswith("OUT OF SCOPE") else 3


def cut(s, n):
    return s if len(s) <= n else s[:n - 1] + "…"


def by_group(rows):
    """One aligned line per group, in the corpus's order: its cases and how they came out."""
    counts = {}
    for _, (_, _, _, _, result, group) in rows:
        counts.setdefault(shown(group), [0] * len(COLUMNS))[column(result)] += 1
    wide = max([len("group")] + [len(g) for g in counts])
    yield "%-*s  cases  %s" % (wide, "group", "  ".join(COLUMNS))
    for g, n in counts.items():
        yield "%-*s  %5d  %s" % (wide, g, sum(n), "  ".join("%*d" % (len(c), v) for c, v in zip(COLUMNS, n)))


def table(rows, full):
    """One Markdown row per case, numbered as in the whole corpus."""
    width = 2000 if full else 60
    yield "| # | case | steps | expected | actual | result |"
    yield "|---|---|---|---|---|---|"
    for i, (name, steps, exp, act, result, _) in rows:
        e = "`%s`" % cut(exp, width) if exp != "-" else "-"
        a = "`%s`" % cut(act, width) if act != "-" else "-"
        if result == "PASS" and exp == act and not full:
            a = "(same)"
        yield "| %d | %s | %s | %s | %s | %s |" % (i, cell(name), steps, cell(e), cell(a), cell(result))


def main(argv):
    try:
        args = arguments(argv)
        try:
            rows = list(enumerate(run(args.corpus), 1))
        except OSError as e:
            raise Usage("can't read %s: %s" % (args.corpus, e.strerror or e))
        if args.group is not None:
            groups = list(dict.fromkeys(r[5] for _, r in rows))
            if args.group not in groups:
                raise Usage("no group %r in the corpus: it holds %s"
                            % (args.group, ", ".join(map(shown, groups)) or "no cases"))
            rows = [(i, r) for i, r in rows if r[5] == args.group]
    except Usage as e:
        print(one_line(e), file=sys.stderr)
        return 64
    except CorpusRefused as e:
        print("REFUSED: %s" % one_line(e))
        return 2
    print("\n".join(table(rows, args.full) if args.table or args.full else by_group(rows)))
    for _, (name, _, exp, act, result, _) in rows:
        if result == "FAIL":
            print("\nFAILED: %s\n  expected: %s\n  actual:   %s" % (shown(name), shown(exp), shown(act)))
    n = [0] * len(COLUMNS)
    for _, r in rows:
        n[column(r[4])] += 1
    print("\nTOTAL: %d cases: %d passed, %d failed, %d out of scope%s"
          % (len(rows), n[0], n[1], n[2], ", %d skipped" % n[3] if n[3] else ""))
    return 1 if n[1] else 0


if __name__ == "__main__":
    sys.exit(exit_code(main))
