"""Argument parsing shared by check.py and run.py: a usage error is raised,
not printed with a traceback or argparse's two-line usage, so each script can
put one line on stderr and exit 64."""

import argparse
import os
import sys


class Usage(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def __init__(self, **kwargs):
        super().__init__(allow_abbrev=False, **kwargs)

    def error(self, message):
        raise Usage("%s (%s --help)" % (message, self.prog))


class Once(argparse.Action):
    """An option given twice is a usage error, not the last one winning."""

    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error("%s given twice" % option_string)
        setattr(namespace, self.dest, values)


def one_line(e):
    """An error as one line of printable text: a path or a file's own text in
    it may hold a newline or a terminal's control characters."""
    return "".join(ch if ch.isprintable() else ch.encode("unicode_escape").decode("ascii")
                   for ch in " ".join(str(e).splitlines()))


def exit_code(main):
    """`main`'s exit code, or 1 with nothing more written when the reader of
    its output has gone, as in `... | head`."""
    try:
        code = main(sys.argv[1:])
        sys.stdout.flush()
    except BrokenPipeError:
        # Python flushes stdout again as it exits, and would report the same error.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        code = 1
    return code
