"""The `.dustrecord` carrier (the spec, §7 Carriers): canonical JSON Lines.

`read` takes the file's bytes and gives the carrier as the corpus shows it:
{recordId, head?, exportedAt, lines: [{stream|checkpoint|note|unknown: ...}]},
bytes as lowercase hex. `write` gives the bytes back. `to_bundle` reads the
carrier as the Full assembler reads stored rows. Every refusal raises
CarrierError with the code the spec names.
"""

import base64
import re

from . import codec
from .codec import FormatError

MAX_N = 2**53 - 1
# A longer run is past MAX_N whatever its digits, and int() raises on one long enough.
_MAX_N_DIGITS = len(str(MAX_N))


class CarrierError(Exception):
    """A refusal: its code, the line a `malformedLine` names (numbered from 1,
    the header 1), and for an envelope's refused first `record` the refusal of
    a newer recorder's carrier (§9.2 rule 7)."""

    def __init__(self, code, line=None, record=None):
        super().__init__(code)
        self.code = code
        self.line = line
        self.record = record


def _named(n, fn, *args):
    """fn(*args), its `malformedLine` naming line `n`; any other refusal unchanged."""
    try:
        return fn(*args)
    except CarrierError as e:
        if e.code == "malformedLine":
            raise CarrierError("malformedLine", n) from None
        raise


def _bad():
    return CarrierError("malformedLine")


_UUID = re.compile(rb"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\Z")
_TYPE = re.compile(rb'\{"type":"([a-z0-9-]+)"[,}]')
_DIGITS = re.compile(rb"[0-9]*")

# Each known line's keys in order: (key, value kind, optional).
HEADER = (("version", "N", False), ("form", "S", False), ("recordId", "U", False), ("head", "H", True),
          ("exportedAt", "N", False))
FORMS = {
    "stream": (("type", "S", False), ("streamId", "U", False), ("role", "S", False), ("genesis", "B", False)),
    "checkpoint": (("type", "S", False), ("idx", "N", False), ("firstSeq", "N", False), ("lastSeq", "N", False),
                   ("hash", "B", False), ("body", "B", False), ("openings", "B", True)),
    "note": (("type", "S", False), ("id", "U", False), ("streamId", "U", False), ("idx", "N", False),
             ("kind", "S", False), ("bytes", "B", False), ("signature", "B", False)),
}


# --- the strict line grammar --------------------------------------------------

class _Line:
    """A cursor over one line's bytes, for the one spelling the spec allows."""

    def __init__(self, data):
        self.d = data
        self.i = 0

    def lit(self, s):
        if not self.d.startswith(s, self.i):
            raise _bad()
        self.i += len(s)

    def peek(self):
        return self.d[self.i:self.i + 1]

    def string(self):
        """A JSON string escaping only `"`, `\\` and U+0000-U+001F (as \\u00xx,
        lowercase), every other character raw UTF-8."""
        self.lit(b'"')
        out = bytearray()
        d = self.d
        while True:
            if self.i >= len(d):
                raise _bad()
            b = d[self.i]
            self.i += 1
            if b == 0x22:
                break
            if b < 0x20:
                raise _bad()
            if b == 0x5C:
                e = d[self.i:self.i + 1]
                if e in (b'"', b"\\"):
                    out += e
                    self.i += 1
                elif e == b"u" and re.fullmatch(rb"00[01][0-9a-f]", d[self.i + 1:self.i + 5] or b""):
                    out.append(int(d[self.i + 1:self.i + 5], 16))
                    self.i += 5
                else:
                    raise _bad()
                continue
            out.append(b)
        try:
            return bytes(out).decode("utf-8")
        except UnicodeDecodeError:
            raise _bad()

    def number(self):
        """N: 0 to 2^53 - 1, no sign, leading zero, fraction or exponent."""
        m = _DIGITS.match(self.d, self.i)
        run = m.group(0)
        if not run or (len(run) > 1 and run[:1] == b"0") or len(run) > _MAX_N_DIGITS:
            raise _bad()
        self.i = m.end()
        n = int(run)
        if n > MAX_N:
            raise _bad()
        return n


def _uuid(s):
    if not _UUID.match(s.encode()):
        raise _bad()
    return s


def _b64(s):
    """RFC 4648 section 4 base64 with padding and zero unused bits: the one
    spelling that re-encodes to itself."""
    try:
        raw = base64.b64decode(s.encode("ascii"), validate=True)
    except (ValueError, UnicodeEncodeError):
        raise _bad()
    if base64.b64encode(raw).decode("ascii") != s:
        raise _bad()
    return raw.hex()


def _n_text(s):
    if not re.fullmatch(r"0|[1-9][0-9]*", s) or len(s) > _MAX_N_DIGITS or int(s) > MAX_N:
        raise _bad()
    return int(s)


def _head(s):
    parts = s.split(":")
    if len(parts) != 4:
        raise _bad()
    return {"recordId": _uuid(parts[0]), "streamId": _uuid(parts[1]), "seq": _n_text(parts[2]),
            "len": _n_text(parts[3])}


def _object(data, form):
    """A line read as exactly `form`; {key: value} with values converted."""
    ln = _Line(data)
    ln.lit(b"{")
    out = {}
    first = True
    for key, kind, optional in form:
        if optional and not ln.d.startswith((b"," if not first else b"") + b'"' + key.encode() + b'":', ln.i):
            continue
        if not first:
            ln.lit(b",")
        ln.lit(b'"' + key.encode() + b'":')
        first = False
        if kind == "N":
            out[key] = ln.number()
        else:
            v = ln.string()
            out[key] = {"S": lambda x: x, "U": _uuid, "B": _b64, "H": _head}[kind](v)
    ln.lit(b"}")
    if ln.i != len(data):
        raise _bad()
    return out


# --- reading --------------------------------------------------------------------

def read(data):
    data = bytes(data)
    if not data or data[-1] != 0x0A:
        raise CarrierError("truncated")
    lines = data[:-1].split(b"\n")
    # One pass, header first: a carrier is refused at its first line that
    # breaks a rule (rule 5).
    h = _named(1, header_of, lines[0], "full", HEADER)
    out = {"recordId": h["recordId"]}
    if "head" in h:
        out["head"] = h["head"]
    out["exportedAt"] = h["exportedAt"]

    body = []
    seen = [False]
    for n, line in enumerate(lines[1:], 2):
        body.append(_named(n, _body_line, line, seen))
    out["lines"] = body
    return out


def header_of(header, own, form):
    """Rules 2 and 3, then the rest of the header read as exactly `form`."""
    prefix = b'{"version":'
    if not header.startswith(prefix):
        raise _bad()
    run = _DIGITS.match(header, len(prefix)).group(0)
    if not run:
        raise _bad()
    if run != b"0":
        raise CarrierError("unsupportedVersion")
    ln = _Line(header)
    ln.i = len(prefix) + 1
    ln.lit(b',"form":')
    if ln.string() != own:
        raise CarrierError("unsupportedForm")
    return _object(header, form)


def _body_line(line, seen):
    m = _TYPE.match(line)
    if not m:
        raise _bad()
    name = m.group(1).decode()
    if name not in FORMS:
        return _unknown(line)
    v = _object(line, FORMS[name])
    del v["type"]
    if name == "stream":
        seen[0] = True
    elif name == "checkpoint" and not seen[0]:
        raise _bad()
    elif name == "note" and v["kind"] == "note":
        n = witness_note(bytes.fromhex(v["bytes"]))
        if n is not None and (v["streamId"] != codec.uuid_text(n["streamId"]) or v["idx"] != n["idx"]):
            raise _bad()
    return {name: v}


def _unknown(line):
    """A newer client's line, kept byte for byte at its place."""
    if any(b < 0x20 for b in line) or not line.endswith(b"}"):
        raise _bad()
    try:
        return {"unknown": line.decode("utf-8")}
    except UnicodeDecodeError:
        raise _bad()


def witness_note(data):
    """The bytes read as a v0 witness note, or None when they don't."""
    try:
        return codec.parse_note(data)
    except FormatError:
        return None


# --- writing --------------------------------------------------------------------

def _w_str(s):
    raw = codec.utf8(s)  # an unpaired surrogate is written as U+FFFD
    out = bytearray(b'"')
    for b in raw:
        if b == 0x22:
            out += b'\\"'
        elif b == 0x5C:
            out += b"\\\\"
        elif b < 0x20:
            out += b"\\u%04x" % b
        else:
            out.append(b)
    return bytes(out + b'"')


def _w_value(kind, v):
    if kind == "N":
        if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= MAX_N:
            raise CarrierError("invalidValue")
        return b"%d" % v
    if kind == "B":
        return _w_str(base64.b64encode(bytes.fromhex(v)).decode("ascii"))
    if kind == "H":
        return _w_str("%s:%s:%d:%d" % (v["recordId"], v["streamId"], v["seq"], v["len"]))
    return _w_str(v)


def _w_object(form, values):
    parts = []
    for key, kind, optional in form:
        if key not in values:
            if optional:
                continue
            raise CarrierError("invalidValue")
        parts.append(b'"' + key.encode() + b'":' + _w_value(kind, values[key]))
    return b"{" + b",".join(parts) + b"}"


def write(carrier):
    """The carrier's bytes. Refuses, as invalidValue, one its reader won't take back."""
    try:
        header = dict(carrier, version=0, form="full")
        out = [_w_object(HEADER, header)]
        for line in carrier["lines"]:
            (name, v), = line.items()
            if name == "unknown":
                out.append(v.encode("utf-8"))
            else:
                out.append(_w_object(FORMS[name], dict(v, type=name)))
        data = b"\n".join(out) + b"\n"
    except (KeyError, ValueError, TypeError, UnicodeEncodeError):
        raise CarrierError("invalidValue")
    try:
        read(data)
    except CarrierError:
        raise CarrierError("invalidValue")
    return data


# --- the bundle -----------------------------------------------------------------

def to_bundle(carrier):
    from .verify import checkpoint_from_row
    streams, notes = [], []
    for line in carrier["lines"]:
        (name, v), = line.items()
        if name == "stream":
            streams.append({"streamId": v["streamId"], "genesis": v["genesis"], "checkpoints": []})
        elif name == "checkpoint":
            streams[-1]["checkpoints"].append(checkpoint_from_row(v, v.get("openings"), full=True))
        elif name == "note" and v["kind"] == "note":
            notes.append({"hex": v["bytes"], "signature": v["signature"]})
    return {"recordId": carrier["recordId"], "streams": streams, "notes": notes}
