"""§6.1 Replay and its **Runs**, the spec: a stream's state as words and bars.

A state is a `Text`: a run-length list of segments, each either words (UTF-16
code units) or a bar (a length, redacted or not), so a bar of 2^53 - 1 units
never has to be spelled out. Adjacent words join, and so do adjacent bars of
the same kind. Words are what a state materializes, so they are what the
replay bound holds (§11 Security considerations): a state whose words pass
replay.UNIT_LIMIT units fails as `overLimit`, whatever its bars come to.

The record is replay.record_from_case's shape, or `record_from_rows`'s from
stored rows. Each receipt carries `_insert`, what its opening gives:
("full", units), ("none",) for 0x00, ("missing",), ("redacted",) for 0x03, or
("partial", [("text", units) | ("bar", len)]) in segment order.

Three modes read openings three ways:
- STRICT, §6.1 Replay itself: words or nothing; a missing or redacted opening fails.
- RUNS: a missing opening is an unredacted bar, a redacted run or 0x03 a
  redacted bar; a bar is still held to insLen.
- LENGTHS: no words at all, every insertion a bar of insLen; a by-reference
  `from` isn't resolved, and a genesis `from` gives its `len`.
"""

from . import codec, replay
from .chain import copy_chain, genesis_link, resolves
from .codec import FormatError
from .replay import Unavailable

STRICT, RUNS, LENGTHS = "strict", "runs", "lengths"
UNREADABLE = "unreadable"  # a `from` that is present but won't read


class Text:
    """A state as segments: ["t", [units]] or ["b", length, redacted]."""

    def __init__(self, segs=()):
        self.segs = []
        self.length = 0
        self.held = 0  # the units held as words
        for s in segs:
            self.add(s)

    @staticmethod
    def words(units):
        return Text([["t", list(units)]])

    @staticmethod
    def bar(length, redacted):
        return Text([["b", length, redacted]])

    def __len__(self):
        return self.length

    def add(self, seg):
        n = len(seg[1]) if seg[0] == "t" else seg[1]
        if n == 0:
            return
        last = self.segs[-1] if self.segs else None
        if last is not None and last[0] == seg[0] == "t":
            last[1] = last[1] + list(seg[1])
        elif last is not None and last[0] == seg[0] == "b" and last[2] == seg[2]:
            last[1] += seg[1]
        else:
            self.segs.append(["t", list(seg[1])] if seg[0] == "t" else ["b", seg[1], seg[2]])
        self.length += n
        if seg[0] == "t":
            self.held += n

    def extend(self, other):
        for s in other.segs:
            self.add(s)
        return self

    def slice(self, a, b):
        out = Text()
        at = 0
        for s in self.segs:
            n = len(s[1]) if s[0] == "t" else s[1]
            lo, hi = max(a, at), min(b, at + n)
            if lo < hi:
                out.add(["t", s[1][lo - at:hi - at]] if s[0] == "t" else ["b", hi - lo, s[2]])
            at += n
            if at >= b:
                break
        return out

    def splice(self, pos, dl, inserted):
        return self.slice(0, pos).extend(inserted).extend(self.slice(pos + dl, self.length))

    def runs(self):
        """The corpus's runs: {"text": …} and {"bar": n, "redacted": bool}."""
        return [{"text": codec.from_utf16(s[1])} if s[0] == "t" else {"bar": s[1], "redacted": s[2]}
                for s in self.segs]

    def text(self):
        """The words of a state that holds no bar."""
        return codec.from_utf16([u for s in self.segs for u in s[1]])


def by_reference(r):
    """A by-reference `arrived`: the empty seal, a readable `from`, insLen above 0."""
    return r["kind"] == "arrived" and bool(r.get("wordless")) and isinstance(r.get("from"), dict) \
        and r["insLen"] > 0


def inserted(r, mode):
    """What a receipt other than a by-reference `arrived` inserts."""
    ins = r["insLen"]
    form = r["_insert"]
    if mode == LENGTHS:
        return Text.bar(ins, False)
    if ins == 0 and (mode == RUNS or r["kind"] == "label"):
        return Text()  # insLen 0 inserts nothing whatever its opening holds
    if form[0] == "full":
        if len(form[1]) != ins:
            raise Unavailable("lengthMismatch")
        return Text.words(form[1])
    if form[0] == "none":
        if ins != 0:
            raise Unavailable("lengthMismatch")  # 0x00's words are no words
        return Text()
    if mode == STRICT:
        raise Unavailable("wordsMissing" if form[0] == "missing" else "wordsRedacted")
    if form[0] == "missing":
        return Text.bar(ins, False)
    if form[0] == "redacted":
        return Text.bar(ins, True)
    # A partial opening: kept tokens as words, each redacted run a redacted bar,
    # held to insLen, read in order and stopping as soon as they pass it.
    out = Text()
    for seg in form[1]:
        out.add(["t", seg[1]] if seg[0] == "text" else ["b", seg[1], True])
        if len(out) > ins:
            raise Unavailable("lengthMismatch")
    if len(out) != ins:
        raise Unavailable("lengthMismatch")
    return out


def place(text, r, ins_text):
    """Remove `del` at `pos` and insert; fails on a range outside the state, a
    length that reaches 2^53, or words past the replay bound, in that order."""
    pos, dl = r["pos"], r["del"]
    if pos + dl > len(text):
        raise Unavailable("unreplayable")
    if len(text) - dl + len(ins_text) >= codec.MAX_INT:
        raise Unavailable("unreplayable")
    return bounded(text.splice(pos, dl, ins_text))


def bounded(text):
    if text.held > replay.UNIT_LIMIT:
        raise Unavailable("overLimit")
    return text


class Replay:
    """Replays streams of one record from their geneses, as §6.1 Replay reads them."""

    def __init__(self, record, mode):
        self.record = record
        self.mode = mode
        self.streams = {s["streamId"]: s for s in record["streams"]}
        self._named = {}  # (streamId, seq) -> each state a `from` named

    def resolve(self, frm):
        """The state a `from` names, within the record, `len` units long,
        replayed once however many times it is named."""
        if not isinstance(frm, dict) or not resolves(self.record, frm.get("recordId")) \
                or frm.get("streamId") not in self.streams:
            raise Unavailable("unreplayable")
        key = (frm["streamId"], frm["seq"])
        if key not in self._named:
            self._named[key] = yield key
        text = self._named[key]
        if len(text) != frm["len"]:
            raise Unavailable("unreplayable")
        return text

    def start(self, stream):
        """The state at seq 0."""
        frm = stream.get("from")
        if frm is None:
            return Text()
        if frm == UNREADABLE:
            raise Unavailable("unreplayable")
        if self.mode == LENGTHS:
            return Text.bar(frm["len"], False)
        return (yield from self.resolve(frm))

    def state(self, stream_id, through=None):
        """The stream's state after seq `through` (its last receipt when None)."""
        if stream_id not in self.streams:
            raise Unavailable("unreplayable")
        return replay.drive((stream_id, through), self._state)

    def _state(self, key):
        stream = self.streams[key[0]]
        through = key[1]
        text = yield from self.start(stream)
        seq = 0
        for r in stream["receipts"]:
            if through is not None and seq >= through:
                break
            text = yield from self.apply(text, seq, r)
            seq = r["seq"]
        if through is not None and seq != through:
            raise Unavailable("unreplayable")
        return text

    def apply(self, text, seq, r):
        """One receipt after seq `seq`: its seq, then its words, then its
        `from`, then its range; then its checkpoint's lenAfter."""
        if r.get("_broken") or r["seq"] != seq + 1:
            raise Unavailable("unreplayable")
        if by_reference(r):
            if self.mode == LENGTHS:
                ins_text = Text.bar(r["insLen"], False)
            else:
                ins_text = yield from self.resolve(r["from"])
                if len(ins_text) != r["insLen"]:
                    raise Unavailable("unreplayable")
        else:
            ins_text = inserted(r, self.mode)
        text = place(text, r, ins_text)
        if "_lenAfter" in r and len(text) != r["_lenAfter"]:
            raise Unavailable("unreplayable")
        return text


# --- a record from stored rows -----------------------------------------------------

def _units(b):
    """Stored UTF-8 as UTF-16 units, decoded as Appendix E.2 Text and units says."""
    return codec.utf16_units(bytes(b).decode("utf-8", "replace"))


def _insert_of(o):
    if o is None:
        return ("missing",)
    if o[0] == "none":
        return ("none",)
    if o[0] == "full":
        return ("full", _units(o[2]))
    if o[0] == "redacted":
        return ("redacted",)
    return ("partial", [("text", _units(s[2])) if s[0] == "kept" else ("bar", s[2]) for s in o[1]])


def _from_of(ext):
    v = codec.ext_value(ext, codec.EXT_FROM)
    if v is None:
        return None
    try:
        return codec.dec_from(v)
    except FormatError:
        return UNREADABLE


BROKEN = {"_broken": True, "seq": None}


def record_from_rows(streams, checkpoints, openings):
    """A record from stream, checkpoint and openings rows. §6.1 Replay reads
    checkpoints, so pending rows aren't part of it. A body, receipt or openings
    blob that won't read ends its stream's receipts in a receipt that fails, so a
    replay reaching it fails rather than guess; one checkpoint's several openings
    rows merge per receipt, redacted winning, and rows that don't merge read as
    no openings row (§3.7 Merging openings). The copy chain is built
    from these rows' geneses as §5 Verification builds it: only a genesis that
    decodes whole, names its row's stream, has a readable device and sits in no
    rows whose genesis bytes differ extends it."""
    blobs = {}
    geneses = {}
    for s in streams:
        geneses.setdefault(s["streamId"], set()).add(s["genesis"])
    links = []
    for o in openings:
        blobs.setdefault(o["checkpointId"], []).append(o["openings"])
    out = []
    for s in streams:
        stream = {"streamId": s["streamId"], "recorderId": s.get("recorderId"), "from": UNREADABLE,
                  "device": None, "receipts": []}
        out.append(stream)
        try:
            g = codec.parse_genesis(bytes.fromhex(s["genesis"]))
            stream["from"] = _from_of(g.ext)
            stream["device"] = codec.dec_device(codec.ext_value(g.ext, codec.EXT_DEVICE))
            if codec.uuid_text(g.streamId) == s["streamId"] and len(geneses[s["streamId"]]) == 1:
                links.append(genesis_link(g))
        except (FormatError, ValueError, TypeError):
            pass
        rows = sorted((r for r in checkpoints if r["streamId"] == s["streamId"]), key=lambda r: r["idx"])
        for row in rows:
            got = _checkpoint_receipts(row, blobs.get(row["id"]))
            stream["receipts"] += got
            if got and got[-1] is BROKEN:
                break
    record_id = streams[0]["recordId"] if streams else None
    return {"recordId": record_id, "streams": out, "chain": copy_chain(record_id, links)}


def _effective_openings(blobs, count):
    """One opening per receipt, None where the checkpoint gives none: it has no
    openings row, or its forms don't merge and it reads as one with no row
    (the spec, §3.7 Merging openings). Identical forms count once, and a lone
    form that won't read or holds another count raises FormatError."""
    distinct = {bytes.fromhex(b) for b in blobs}
    if len(distinct) == 1:
        lone = codec.parse_openings_blob(distinct.pop())
        if len(lone) != count:
            raise FormatError("an openings blob of another count")
        return lone
    try:
        forms = [codec.parse_openings_blob(f) for f in sorted(distinct)]
        if forms and all(len(f) == count for f in forms):
            merged = [codec.merge_openings([f[i] for f in forms]) for i in range(count)]
            if None not in merged:
                return merged
    except FormatError:
        pass
    return [None] * count


def _checkpoint_receipts(row, blobs):
    try:
        body = codec.parse_body(bytes.fromhex(row["body"]))
        parsed = [codec.parse_receipt(rc) for _, rc in body["receipts"]]
        opens = _effective_openings(blobs or (), len(parsed))
    except (FormatError, ValueError):
        return [BROKEN]
    out = []
    for rc, o in zip(parsed, opens):
        out.append({"seq": rc.seq, "t": rc.t, "kind": rc.kind, "pos": rc.pos, "del": rc.del_,
                    "insLen": rc.insLen, "wordless": rc.seal == codec.EMPTY_SEAL, "from": _from_of(rc.ext),
                    "_insert": _insert_of(o)})
    if out:
        out[-1]["_lenAfter"] = body["lenAfter"]
    return out
