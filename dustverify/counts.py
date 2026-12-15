"""The counts (the spec, §6.4 Counts): a tally of a record.

A tally replays every stream from its genesis to its last receipt, in the order
the record lists them, carrying each unit's arrival, origin and code unit. It
is whole or not given: the first failure, in stream then seq order, is its one
reason.
"""

from . import codec, replay, words
from .chain import resolves

SITTING_GAP = 1800


def _utf16_key(s):
    return codec.utf16_units(s)


def _tag5(record):
    """Every `redact` receipt with a readable tag 5 the tally replays, any
    stream's, pending ones included."""
    return [r for s in record["streams"] for r in s["receipts"]
            if r["kind"] == "redact" and r.get("redact") is not None]


def _targets(record):
    """(streamId, seq) -> [(tokFrom, tokTo)] from every readable tag 5."""
    targets = {}
    for r in _tag5(record):
        for t in r["redact"]["targets"]:
            targets.setdefault((t["streamId"], t["seq"]), []).append((t["tokenFrom"], t["tokenTo"]))
    return targets


def _cus(units):
    """Code units for the word rule, a withheld unit read as a space."""
    return [0x20 if u.cu == replay.WITHHELD else u.cu for u in units]


def tally(record, head_stream):
    """The tally as the corpus shows it, plus the head's text as UTF-16 units."""
    typed = set()

    def judge(units, lo=None, hi=None):
        """Add the origins of typed words that start in [lo, hi), or anywhere."""
        cus = _cus(units)
        for start in words.words(cus):
            if lo is not None and not lo <= start < hi:
                continue
            if units[start].kind == "typed":
                typed.add(units[start].origin)

    def on_delete(_sid, st, r):
        judge(st.units, r["pos"], r["pos"] + r["del"])

    rp = replay.Replayer(record, words=True, on_delete=on_delete, targets=_targets(record))
    try:
        last = {}
        for s in record["streams"]:
            st = rp.replay(s["streamId"])
            judge(st.units)
            last[s["streamId"]] = st
        if head_stream not in last:
            raise replay.Unavailable("unreplayable")
        # The head is judged once every stream has replayed: one holding a
        # unit a redacted opening entered without its words can't be counted.
        if any(u.cu == replay.WITHHELD for u in last[head_stream].units):
            raise replay.Unavailable("wordsRedacted")
    except replay.Unavailable as e:
        return {"unavailable": e.reason}, None

    head = last[head_stream].units
    head_words = words.words([u.cu for u in head])
    rows = {}
    kept = 0
    for start in head_words:
        u = head[start]
        if u.kind == "typed":
            kept += 1
        key = (u.kind, _device(rp, u) if u.kind == "arrived" else None)
        rows[key] = rows.get(key, 0) + 1
    by_arrival = []
    for (kind, device), n in sorted(rows.items(), key=lambda kv: (
            _utf16_key(kv[0][0]), kv[0][1] is not None, _utf16_key(kv[0][1] or ""))):
        row = {"kind": kind, "words": n}
        if device is not None:
            row["device"] = device
        by_arrival.append(row)

    # Every readable tag 5 `words` is added: the count a redaction sealed of
    # the words it withheld, held at 2^53 (§6.4 Counts).
    sealed = [r["redact"]["words"] for r in _tag5(record)]
    out = {"typed": min(len(typed) + sum(sealed), codec.MAX_INT), "kept": kept, "words": len(head_words), "byArrival": by_arrival,
           "sittings": _sittings(record),
           "redacted": {"passages": len(sealed), "words": min(sum(sealed), codec.MAX_INT)}}
    return out, [u.cu for u in head]


def _device(rp, unit):
    """An `arrived` word's device: the genesis device of the stream the `from`
    of the embedded `arrived` that entered it names, if the record holds it."""
    sid, seq, _ = unit.origin
    r = rp.receipts.get((sid, seq))
    if r is None or r["kind"] != "arrived" or replay.by_reference(r):
        return None
    frm = r.get("from")
    if frm is None or not resolves(rp.record, frm.get("recordId")):
        return None
    named = rp.streams.get(frm.get("streamId"))
    return named.get("device") if named else None


def _sittings(record):
    ts = sorted(r["t"] for s in record["streams"] for r in s["receipts"] if not replay.by_reference(r))
    out = []
    for t in ts:
        if out and t - out[-1]["last"] <= SITTING_GAP:
            out[-1]["last"] = t
        else:
            out.append({"first": t, "last": t})
    return out
