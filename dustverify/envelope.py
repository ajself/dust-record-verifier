"""The share envelope (the spec, §9.1 The share envelope and §9.2 Reading an
envelope): canonical
JSON Lines under the carrier's rules, with `true` and `false` besides.

`read` gives the envelope as the corpus shows it: {id, form, madeAt, lines},
each line {"type": <name>, ...} with a `record`'s carrier as its UTF-8 text
and a line of another type kept as {"type": "unknown", "text": <line>}.
`write` gives the bytes back. A shape envelope's claims are read for their
form and order only, never checked against the record: they are the writer's
word. Every refusal raises carrier.CarrierError with the code the spec names.

Before anything else, `read` refuses as `tooLarge` an envelope past its bound
(2^25 bytes by default, §9.2): one longer than the bound, or
with more lines than one per 128 bytes of the bound, its lines being its
`0x0A` bytes plus one when its last byte isn't `0x0A`.
"""

import re

from . import carrier, shape, statements
from .codec import FormatError
from .carrier import _DIGITS, _TYPE, CarrierError, _b64, _bad, _Line, _named, _uuid, _w_str

HEADER = (("envelope", "N", False), ("id", "U", False), ("form", "S", False), ("madeAt", "N", False))
FORMS = {
    "record": (("carrier", "B", False),),
    "title": (("text", "S", False),),
    "view": (("timesOfDay", "T", False),),
    "counts": (("typed", "N", False), ("kept", "N", False), ("words", "N", False)),
    "arrival": (("kind", "S", False), ("device", "S", True), ("words", "N", False)),
    "sitting": (("day", "S", False),),
    "redacted": (("passages", "N", False), ("words", "N", False)),
    "countersign": (("statement", "B", False), ("signature", "B", False)),
    "day": (("statement", "B", False), ("signature", "B", False)),
    # `paths` ("P"): a JSON array of {"leaf":B,"path":B}, no whitespace, at
    # least one item. Its order by `leaf` is judged with the lines' order.
    "stamp": (("day", "N", False), ("leafCount", "N", False), ("proof", "B", False), ("header", "B", False),
              ("paths", "P", False)),
}
# The writer's order: each known line's rank, and the lines there must be
# exactly one of. Unknown lines and every `record` past the first may stand
# anywhere, so the order reads the first `record` and the other known lines;
# a second of any type but `arrival` and `sitting` is refused.
ORDER = {
    "full": ("record", "title", "view", "countersign"),
    "shape": ("record", "title", "view", "counts", "arrival", "sitting", "redacted", "countersign", "day"),
}
EXACTLY_ONE = {"full": ("record", "title", "view"), "shape": ("record", "title", "view", "counts", "redacted")}
DAY = 86400
BOUND = 2**25
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")


# --- the line grammar, with `true` and `false` --------------------------------

def _object(data, form):
    """A line read as exactly `form`; {key: value}, `B` as lowercase hex."""
    ln = _Line(data)
    ln.lit(b"{")
    out = {}
    first = True
    for key, kind, optional in form:
        if optional and not ln.d.startswith((b"" if first else b",") + b'"' + key.encode() + b'":', ln.i):
            continue
        ln.lit((b"" if first else b",") + b'"' + key.encode() + b'":')
        first = False
        if kind == "N":
            out[key] = ln.number()
        elif kind == "T":
            out[key] = ln.d.startswith(b"true", ln.i)
            ln.lit(b"true" if out[key] else b"false")
        elif kind == "P":
            out[key] = _paths(ln)
        else:
            v = ln.string()
            out[key] = {"S": lambda x: x, "U": _uuid, "B": _b64}[kind](v)
    ln.lit(b"}")
    if ln.i != len(data):
        raise _bad()
    return out


def _paths(ln):
    ln.lit(b"[")
    items = []
    while True:
        ln.lit(b'{"leaf":')
        leaf = _b64(ln.string())
        ln.lit(b',"path":')
        items.append({"leaf": leaf, "path": _b64(ln.string())})
        ln.lit(b"}")
        if ln.peek() != b",":
            break
        ln.lit(b",")
    ln.lit(b"]")
    return items


def _w_paths(v):
    if not isinstance(v, list):
        raise CarrierError("invalidValue")
    return b"[" + b",".join(b'{"leaf":' + carrier._w_value("B", x["leaf"]) + b',"path":' +
                            carrier._w_value("B", x["path"]) + b"}" for x in v) + b"]"


def _w_object(form, values):
    parts = []
    for key, kind, optional in form:
        if key not in values:
            if optional:
                continue
            raise CarrierError("invalidValue")
        v = values[key]
        if kind == "N":
            if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= carrier.MAX_N:
                raise CarrierError("invalidValue")
            text = b"%d" % v
        elif kind == "T":
            if not isinstance(v, bool):
                raise CarrierError("invalidValue")
            text = b"true" if v else b"false"
        elif kind == "B":
            text = carrier._w_value("B", v)
        elif kind == "P":
            text = _w_paths(v)
        else:
            if not isinstance(v, str) or (kind == "U" and not (v.isascii() and carrier._UUID.match(v.encode()))):
                raise CarrierError("invalidValue")
            text = _w_str(v)
        parts.append(b'"' + key.encode() + b'":' + text)
    return b"{" + b",".join(parts) + b"}"


# --- reading --------------------------------------------------------------------

def _version4(u):
    """A version 4 UUID of the RFC 4122 variant."""
    groups = u.split("-")
    return groups[2][0] == "4" and groups[3][0] in "89ab"


def _header(line):
    """Rules 2 and 3, then the rest of the header's form. The `id`'s version
    and a shape's `madeAt` are judged later, after every line's form."""
    prefix = b'{"envelope":'
    if not line.startswith(prefix):
        raise _bad()
    run = _DIGITS.match(line, len(prefix)).group(0)
    if not run:
        raise _bad()
    if run != b"0":
        raise CarrierError("unsupportedVersion")
    # Rule 3: `,"id":` and an S, then `,"form":` and an S, else malformedLine
    # with the form unjudged; an unknown form is unsupportedForm whatever follows.
    ln = _Line(line)
    ln.i = len(prefix) + 1
    ln.lit(b',"id":')
    ln.string()
    ln.lit(b',"form":')
    if ln.string() not in ORDER:
        raise CarrierError("unsupportedForm")
    return _object(line, HEADER)


def _line(line):
    m = _TYPE.match(line)
    if not m:
        raise _bad()
    name = m.group(1).decode()
    if name not in FORMS:
        # A newer client's line, kept byte for byte at its place.
        if any(b < 0x20 for b in line) or not line.endswith(b"}"):
            raise _bad()
        try:
            return {"type": "unknown", "text": line.decode("utf-8")}
        except UnicodeDecodeError:
            raise _bad()
    v = _object(line, (("type", "S", False),) + FORMS[name])
    if name == "record":
        # `B` is any bytes: a carrier's own refusal is the order pass's, and a
        # later record is kept byte for byte, so the text keeps bytes that
        # aren't UTF-8 as surrogate escapes, and the writer gives them back.
        v["carrier"] = bytes.fromhex(v["carrier"]).decode("utf-8", "surrogateescape")
    return v


def _check(form, lines):
    """Rule 4's order pass over lines 2 down, then a missing line. It passes
    over a newer type's line and every `record` after the first; the first
    line that breaks a rule names itself, and a missing line names the last."""
    ranks = {name: i for i, name in enumerate(ORDER[form])}
    seen, last, stamp_day = set(), -1, None
    for n, v in enumerate(lines, 2):
        name = v["type"]
        if name == "unknown" or (name == "record" and "record" in seen):
            continue
        if "record" not in seen and name != "record":
            raise _bad_at(n)  # a known line before the first record
        if name == "stamp":
            # Ordered only among themselves: days ascending, and each line's
            # leaves strictly ascending bytewise. No byte of a stamp is judged.
            leaves = [bytes.fromhex(p["leaf"]) for p in v["paths"]]
            if (stamp_day is not None and v["day"] <= stamp_day) or any(a >= b for a, b in zip(leaves, leaves[1:])):
                raise _bad_at(n)
            stamp_day = v["day"]
            continue
        if name == "record":
            data = v["carrier"].encode("utf-8", "surrogateescape")
            try:
                (carrier.read if form == "full" else shape.read)(data)
            except CarrierError as e:
                raise CarrierError("malformedLine", n, _newer(e.code, data))
        elif (name not in ranks or ranks[name] < last
              or (name in seen and name not in ("arrival", "sitting"))
              or (name == "sitting" and not _DATE.match(v["day"]))
              or (name == "view" and form == "shape" and v["timesOfDay"])):
            raise _bad_at(n)
        seen.add(name)
        last = ranks[name]
    if any(name not in seen for name in EXACTLY_ONE[form]):
        raise _bad_at(len(lines) + 1)


def _newer(code, data):
    """The refusal a refused first `record` names beside malformedLine: its
    reader's `unsupportedVersion`, or its `unsupportedForm` for a carrier whose
    form neither reader reads; else None (§9.2 rule 7)."""
    if code == "unsupportedVersion":
        return code
    if code == "unsupportedForm":
        ln = _Line(data.split(b"\n", 1)[0])
        try:
            ln.lit(b'{"version":0,"form":')
            if ln.string() not in ORDER:
                return code
        except CarrierError:
            pass
    return None


def _bad_at(n):
    return CarrierError("malformedLine", n)


def _past_bound(data, bound):
    """Longer than `bound`, or more lines than one per 128 bytes of `bound`.
    Empty input is 0 bytes and 0 lines."""
    lines = data.count(b"\n") + (1 if data and data[-1] != 0x0A else 0)
    return len(data) > bound or lines * 128 > bound


def read(data, bound=BOUND):
    """Judged in §9.2's order: the bound, then rules 1 to 8:
    `truncated`, the version and form, the header's form, each later line's
    form, the header's `id` and a shape's `madeAt`, the one order pass, then
    a missing line."""
    data = bytes(data)
    if _past_bound(data, bound):
        raise CarrierError("tooLarge")
    if not data or data[-1] != 0x0A:
        raise CarrierError("truncated")
    raw = data[:-1].split(b"\n")
    h = _named(1, _header, raw[0])
    lines = [_named(n, _line, line) for n, line in enumerate(raw[1:], 2)]
    if not _version4(h["id"]) or (h["form"] == "shape" and h["madeAt"] % DAY):
        raise _bad_at(1)
    _check(h["form"], lines)
    return {"id": h["id"], "form": h["form"], "madeAt": h["madeAt"], "lines": lines}


# --- writing --------------------------------------------------------------------

def write(envelope, bound=BOUND):
    """The envelope's bytes. Refuses, as invalidValue, one its reader won't take
    back, and as tooLarge one past `bound`: the bound is judged first, as the
    reader judges it, so an envelope past it is tooLarge whatever else is wrong,
    but for a value no `N` or `U` can hold, refused as invalidValue as it is
    written."""
    try:
        out = [_w_object(HEADER, dict(envelope, envelope=0))]
        for v in envelope["lines"]:
            name = v["type"]
            if name == "unknown":
                out.append(v["text"].encode("utf-8"))
            elif name == "record":
                out.append(_w_object((("type", "S", False),) + FORMS[name],
                                     dict(v, carrier=v["carrier"].encode("utf-8", "surrogateescape").hex())))
            else:
                out.append(_w_object((("type", "S", False),) + FORMS[name], v))
        data = b"\n".join(out) + b"\n"
    except (KeyError, ValueError, TypeError, AttributeError, UnicodeEncodeError):
        raise CarrierError("invalidValue")
    try:
        read(data, bound)
    except CarrierError as e:
        raise CarrierError("tooLarge" if e.code == "tooLarge" else "invalidValue")
    if envelope["form"] == "shape" and _time_of_day(envelope):
        raise CarrierError("invalidValue")
    return data


def _time_of_day(envelope):
    """Whether a countersignature that reads has a serverTime or boundTime off
    its UTC day: the reader takes it, but step 7 reads it malformed. The
    reader itself never decodes a statement."""
    for v in envelope["lines"]:
        if v["type"] == "countersign":
            try:
                s = statements.read_countersign(bytes.fromhex(v["statement"]))
            except FormatError:
                continue
            if s["serverTime"] % DAY or s["boundTime"] % DAY:
                return True
    return False
