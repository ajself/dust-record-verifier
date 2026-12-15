"""The `shape` carrier (the spec, §7.3 The shape carrier):
the Full carrier's stream and checkpoint rows less every time, word and note.

`read` gives the carrier as {recordId, head?, lines: [{stream|checkpoint|
unknown: ...}]}, bytes as lowercase hex, an unreadable checkpoint as
{idx, firstSeq, lastSeq, hash, unreadable}. `write` gives the bytes back,
`from_full` writes a read Full carrier as a shape, and `to_bundle` gives the
shape-only assembler's bundle with each genesis withheld. The line grammar
is carrier.py's; the Full reader and writer stay as they are.
"""

from . import codec
from .carrier import _TYPE, CarrierError, _bad, _Line, _named, _object, _unknown, _w_object, header_of

HEADER = (("version", "N", False), ("form", "S", False), ("recordId", "U", False), ("head", "H", True))
STREAM = (("type", "S", False), ("streamId", "U", False), ("genesisHash", "B", False))
_CP_HEAD = (("type", "S", False), ("idx", "N", False), ("firstSeq", "N", False), ("lastSeq", "N", False),
            ("hash", "B", False))
CHECKPOINT = _CP_HEAD + (("prev", "B", False), ("minuteCommit", "B", False), ("lenAfter", "N", False),
                         ("receiptHashes", "B", False))
UNREADABLE = _CP_HEAD + (("unreadable", "S", False),)
# `note` stays a known name with no form here, so a note line is malformedLine.
KNOWN = ("stream", "checkpoint", "note")
REASONS = ("malformed", "unsupportedVersion")


def _length(hexed, n):
    if len(hexed) != 2 * n:
        raise _bad()


def _checkpoint(line):
    """The checkpoint's form is chosen by the key after `hash`."""
    ln = _Line(line)
    try:
        for key, kind, _ in _CP_HEAD:
            ln.lit((b"{" if key == "type" else b",") + b'"' + key.encode() + b'":')
            ln.number() if kind == "N" else ln.string()
        ln.lit(b',"')
        after = ln.d[ln.i:].split(b'"', 1)[0]
    except CarrierError:
        after = None
    if after == b"prev":
        v = _object(line, CHECKPOINT)
        _length(v["prev"], 32)
        _length(v["minuteCommit"], 32)
        if len(v["receiptHashes"]) % 64:
            raise _bad()
    elif after == b"unreadable":
        v = _object(line, UNREADABLE)
        if v["unreadable"] not in REASONS:
            raise _bad()
    else:
        raise _bad()
    return v


def read(data):
    data = bytes(data)
    if not data or data[-1] != 0x0A:
        raise CarrierError("truncated")
    lines = data[:-1].split(b"\n")
    # §7.3 applies the carrier's rules: one pass, header first, each
    # `malformedLine` naming its line.
    h = _named(1, header_of, lines[0], "shape", HEADER)
    out = {"recordId": h["recordId"]}
    if "head" in h:
        out["head"] = h["head"]

    body = []
    seen = [False]
    for n, line in enumerate(lines[1:], 2):
        body.append(_named(n, _body_line, line, seen))
    out["lines"] = body
    return out


def _body_line(line, seen):
    m = _TYPE.match(line)
    if not m:
        raise _bad()
    name = m.group(1).decode()
    if name not in KNOWN:
        return _unknown(line)
    if name == "stream":
        v = _object(line, STREAM)
        _length(v["genesisHash"], 32)
        seen[0] = True
    elif name == "checkpoint":
        if not seen[0]:
            raise _bad()
        v = _checkpoint(line)
    else:
        raise _bad()
    del v["type"]
    return {name: v}


def write(shape):
    """The shape's bytes. Refuses, as invalidValue, one its reader won't take back."""
    try:
        out = [_w_object(HEADER, dict(shape, version=0, form="shape"))]
        for line in shape["lines"]:
            (name, v), = line.items()
            if name == "unknown":
                out.append(v.encode("utf-8"))
            elif name == "stream":
                out.append(_w_object(STREAM, dict(v, type=name)))
            else:
                out.append(_w_object(UNREADABLE if "unreadable" in v else CHECKPOINT, dict(v, type=name)))
        data = b"\n".join(out) + b"\n"
    except (KeyError, ValueError, TypeError, AttributeError, UnicodeEncodeError):
        raise CarrierError("invalidValue")
    try:
        read(data)
    except CarrierError:
        raise CarrierError("invalidValue")
    return data


def _row_line(row):
    """A checkpoint row as a shape line: its own columns and the fields its body
    gives the shape-only assembler, or an unreadable line."""
    from .verify import checkpoint_from_row
    cp = checkpoint_from_row(row, None, full=False)
    head = {k: row[k] for k in ("idx", "firstSeq", "lastSeq", "hash")}
    if "unreadable" in cp:
        return dict(head, unreadable=cp["unreadable"])
    return dict(head, prev=cp["prev"], minuteCommit=cp["minuteCommit"], lenAfter=cp["lenAfter"],
                receiptHashes="".join(cp["receiptHashes"]))


def from_full(full):
    """A read Full carrier written as a shape. A row the Full writer wrote once
    per openings form is one line; notes and unknown lines aren't rows."""
    out = {"recordId": full["recordId"]}
    if "head" in full:
        out["head"] = full["head"]
    lines, last = [], None
    for line in full["lines"]:
        (name, v), = line.items()
        if name == "stream":
            lines.append({"stream": {"streamId": v["streamId"],
                                     "genesisHash": codec.H(bytes.fromhex(v["genesis"])).hex()}})
            last = None
        elif name == "checkpoint":
            row = {k: x for k, x in v.items() if k != "openings"}
            if row != last:
                lines.append({"checkpoint": _row_line(row)})
            last = row
    out["lines"] = lines
    return out


def to_bundle(shape):
    """The shape-only assembler's bundle for the shape's rows, each genesis
    withheld as its `genesisHash`, with no notes."""
    streams = []
    for line in shape["lines"]:
        (name, v), = line.items()
        if name == "stream":
            streams.append({"streamId": v["streamId"], "genesisHash": v["genesisHash"], "checkpoints": []})
        elif name == "checkpoint":
            cp = {k: v[k] for k in ("idx", "firstSeq", "lastSeq", "hash")}
            if "unreadable" in v:
                cp.update({"prev": "", "minuteCommit": "", "lenAfter": 0, "receiptHashes": [],
                           "unreadable": v["unreadable"]})
            else:
                rh = v["receiptHashes"]
                cp.update({"prev": v["prev"], "minuteCommit": v["minuteCommit"], "lenAfter": v["lenAfter"],
                           "receiptHashes": [rh[i:i + 64] for i in range(0, len(rh), 64)]})
            streams[-1]["checkpoints"].append(cp)
    return {"recordId": shape["recordId"], "streams": streams, "notes": []}
