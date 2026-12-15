"""Checker outputs read under the corpus's compatibility rule
(the corpus guide's compatibility rule).

At each object of a declared shape: an expected key the shape doesn't know is
ignored, value and all; a known key absent from expected reads as its listed
default (the guide's Defaults); a key the format lets be absent is optional, absent in
expected meaning absent in actual; every other known key is required on both
sides. The actual is this checker's own output, so a key it carries outside
the shape fails. Lists compare item by item in order; scalars and null compare
exactly. Which keys a shape knows is declared here, never read off the values.

Recorder decisions don't come through here: they compare whole.
"""


class Obj:
    """A fixed-shape object: its known keys, each with the shape of its value
    (None for a scalar or a list of scalars)."""

    def __init__(self, keys, defaults=None, optional=()):
        self.keys = dict(keys)
        self.defaults = dict(defaults or {})
        self.optional = frozenset(optional)


class ListOf:
    def __init__(self, item):
        self.item = item


class OneOf:
    """Alternative shapes the format lets an output take, chosen from the
    expected object: the first alternative whose key it carries, else the
    last, whose key is None."""

    def __init__(self, *alternatives):
        self.alternatives = alternatives


def _same(e, a):
    if isinstance(e, bool) or isinstance(a, bool):
        return type(e) is type(a) and e == a
    if isinstance(e, list) and isinstance(a, list):
        return len(e) == len(a) and all(_same(x, y) for x, y in zip(e, a))
    if isinstance(e, list) or isinstance(a, list):
        return False
    return e == a


def match(shape, expected, actual):
    """Whether `actual` reads as `expected` under the rule, at `shape`."""
    if shape is None:
        return _same(expected, actual)
    if isinstance(shape, ListOf):
        if not (isinstance(expected, list) and isinstance(actual, list)):
            return _same(expected, actual)
        return len(expected) == len(actual) and all(match(shape.item, e, a) for e, a in zip(expected, actual))
    if not (isinstance(expected, dict) and isinstance(actual, dict)):
        return _same(expected, actual)
    if isinstance(shape, OneOf):
        shape = next(s for key, s in shape.alternatives if key is None or key in expected)
    if any(k not in shape.keys for k in actual):
        return False
    for key, child in shape.keys.items():
        if key in expected:
            if key not in actual or not match(child, expected[key], actual[key]):
                return False
        elif key in shape.defaults:
            if key not in actual or not match(child, shape.defaults[key], actual[key]):
                return False
        elif key in shape.optional:
            if key in actual:
                return False
        else:
            return False
    return True


# --- the verify result (§5 Verification; verify.py) ---------------------------

FINDING = Obj({"streamId": None, "idx": None, "kind": None, "seq": None, "noteId": None}, optional={"seq"},
              defaults={"noteId": None})
NOTE_VERDICT = Obj({"noteId": None, "verdict": None, "account": None})
COVERAGE_ENTRY = Obj({"streamId": None, "idx": None, "minute": None, "noteId": None, "serverTime": None,
                      "attest": None, "day": None, "live": None},
                     defaults={"attest": False, "day": None, "live": None})
DROPPED_ENTRY = Obj({"streamId": None, "idx": None, "minute": None, "noteId": None, "serverTime": None,
                     "original": None})
ENTRY_READING = Obj({"noteId": None, "verdict": None})
SUMMARY_STREAM = Obj({"streamId": None, "platform": None, "device": None})
STATEMENTS = Obj({"countersign": None, "day": None, "account": None, "serverTime": None, "boundTime": None,
                  "extra": None, "entries": ListOf(ENTRY_READING), "streams": ListOf(SUMMARY_STREAM)})
VERIFY = Obj({"findings": ListOf(FINDING), "notes": ListOf(NOTE_VERDICT), "coverage": ListOf(COVERAGE_ENTRY),
              "dropped": ListOf(DROPPED_ENTRY), "statements": STATEMENTS},
             defaults={"dropped": [], "statements": None})
FINDINGS = ListOf(FINDING)

# --- arrivals replay (§6.2 Arrivals; replay.py) ---------------------------------

ARRIVAL_RUN = Obj({"day": None, "kind": None, "len": None})
REMOVAL = Obj({"pos": None, "runs": ListOf(ARRIVAL_RUN)})
ARRIVALS_REPLAY = Obj({"seq": None, "runs": ListOf(ARRIVAL_RUN), "removals": ListOf(REMOVAL)})

# --- the tally (§6.4 Counts; counts.py) -----------------------------------------

BY_ARRIVAL_ROW = Obj({"kind": None, "words": None, "device": None}, optional={"device"})
TALLY_SITTING = Obj({"first": None, "last": None})
REDACTED = Obj({"passages": None, "words": None})
TALLY = OneOf(
    ("unavailable", Obj({"unavailable": None})),
    (None, Obj({"byArrival": ListOf(BY_ARRIVAL_ROW), "kept": None, "redacted": REDACTED,
                "sittings": ListOf(TALLY_SITTING), "typed": None, "words": None})),
)

# --- the timeline (§6.5 Timeline; timeline.py, runs.py) -------------------------

INSERT_RUN = OneOf(("text", Obj({"text": None})), (None, Obj({"bar": None, "redacted": None})))
EDIT = Obj({"pos": None, "del": None, "insert": ListOf(INSERT_RUN)})
ENTRY = Obj({"kind": None, "device": None}, optional={"device"})
FRAME = Obj({"streamId": None, "seq": None, "t": None, "kind": None, "sitting": None, "edits": ListOf(EDIT),
             "entry": ENTRY})
TIMELINE_SITTING = Obj({"first": None, "last": None, "frames": None})
TIMELINE = OneOf(
    ("unavailable", Obj({"unavailable": None})),
    (None, Obj({"frames": ListOf(FRAME), "length": None, "sittings": ListOf(TIMELINE_SITTING)})),
)

# --- the daily digest (§8 The daily digest; digest.py) ----------------------------

REFUSAL = Obj({"refusal": None})
DIGEST_LEAF = OneOf(("refusal", REFUSAL), (None, Obj({"leaf": None})))
DIGEST_PATH = OneOf(("refusal", REFUSAL), (None, Obj({"index": None, "root": None})))
DIGEST_STAMP = OneOf(("refusal", REFUSAL), (None, Obj({"blockTime": None, "blockHash": None})))

# --- the server's statements (§9.3 Server statements; statements.py) ------------

ENTRY_LEAF = OneOf(("refusal", REFUSAL), (None, Obj({"leaf": None})))

# --- the stamp lines (§9.5 Stamp lines; stamps.py) ------
# Every key required: the Defaults table adds no row for the stamp check.

STAMP_NOTE = Obj({"noteId": None, "checkpoint": None})
STAMP_DAY = Obj({"day": None, "reading": None, "blockTime": None, "blockHash": None, "notes": ListOf(STAMP_NOTE)})
STAMPS = Obj({"stamps": ListOf(STAMP_DAY)})
