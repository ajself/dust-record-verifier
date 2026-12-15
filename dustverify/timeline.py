"""The timeline, the spec (§6.5 Timeline): the record's main line as frames
grouped into sittings.

The record is replay.record_from_case's shape, pending receipts included. The
main line runs back from the head: within a stream from its last receipt toward
seq 1, into the state a by-reference `arrived`'s `from` names, or at seq 1 into
the state a genesis `from` names. Each main-line receipt gives one frame, its
edits applied in order, each `insert` as runs (dustverify.runs).

The shapes returned are the corpus's: {frames, sittings, length}, or
{unavailable: reason}.
"""

from . import codec, runs
from .chain import resolves
from .replay import Unavailable, drive
from .runs import Text

SITTING_GAP = 1800


def timeline(record, head):
    try:
        text, frames = _MainLine(record).play(head, None)
    except Unavailable as e:
        return {"unavailable": e.reason if e.reason in ("overLimit", "lengthMismatch") else "unreplayable"}
    return {"frames": [f for f, _ in frames], "sittings": _sittings(frames), "length": len(text)}


def _embedded_arrived(r):
    return r["kind"] == "arrived" and isinstance(r.get("from"), dict) and not runs.by_reference(r)


class _MainLine:
    def __init__(self, record):
        self.record = record
        self.streams = {s["streamId"]: s for s in record["streams"]}
        self.words = runs.Replay(record, runs.RUNS)
        self.lengths = runs.Replay(record, runs.LENGTHS)

    def _named(self, frm):
        """The stream a `from` the main line follows names, held by this record."""
        if not resolves(self.record, frm.get("recordId")) or frm.get("streamId") not in self.streams:
            raise Unavailable("unreplayable")
        return self.streams[frm["streamId"]]

    def _follow(self, frm):
        """The main line into the state a `from` names: (text, frames)."""
        text, frames = yield (self._named(frm)["streamId"], frm["seq"])
        if len(text) != frm["len"]:
            raise Unavailable("unreplayable")
        return text, frames

    def _replaced(self, stream, frm):
        """A `replaced` entry for an `arrived` with a readable `from`, or None."""
        named = self.streams.get(frm.get("streamId")) if resolves(self.record, frm.get("recordId")) else None
        if named is None:
            return {"kind": "replaced", "device": None}
        if named.get("recorderId") == stream.get("recorderId"):
            return None
        return {"kind": "replaced", "device": named.get("device")}

    def play(self, stream_id, through):
        """The stream's main line through seq `through` (its last receipt when
        None): its text there and its frames, each (frame, counted)."""
        if stream_id not in self.streams:
            raise Unavailable("unreplayable")
        return drive((stream_id, through), self._play)

    def _play(self, key):
        sid, through = key
        stream = self.streams[sid]
        rs = stream["receipts"]
        upto = len(rs) if through is None else through
        if upto > len(rs):
            raise Unavailable("unreplayable")
        k = next((p for p in range(upto - 1, -1, -1) if runs.by_reference(rs[p])), None)

        restart = False
        if k is not None:
            text, frames, start = yield from self._adopt(stream, rs[k], k)
        elif isinstance(stream.get("from"), dict):
            text, frames = yield from self._follow(stream["from"])
            restart = self._named(stream["from"]).get("recorderId") == stream.get("recorderId")
            start = 0
        elif stream.get("from") is not None:
            raise Unavailable("unreplayable")
        else:
            text, frames, start = Text(), [], 0
            restart = upto > 0 and rs[0]["kind"] == "unrecorded"

        for p in range(start, upto):
            r = rs[p]
            if r["seq"] != p + 1:
                raise Unavailable("unreplayable")
            ins = runs.inserted(r, runs.RUNS)
            text = runs.place(text, r, ins)
            if "_lenAfter" in r and len(text) != r["_lenAfter"]:
                raise Unavailable("unreplayable")
            entry = None
            if restart and p == start:
                entry = {"kind": "restart"}
            elif _embedded_arrived(r):
                entry = self._replaced(stream, r["from"])
            if r["del"] == 0 and len(ins) == 0 and entry is None:
                continue  # it changes nothing and carries no entry
            frames.append((_frame(sid, r, [{"pos": r["pos"], "del": r["del"], "insert": ins.runs()}], entry),
                           True))
        return text, frames

    def _adopt(self, stream, r, k):
        """A by-reference `arrived` at position k: the main line passes into the
        state its `from` names; its frame turns that state into the adopting
        stream's state after it."""
        sid = stream["streamId"]
        if r["seq"] != k + 1:
            raise Unavailable("unreplayable")
        adopted, frames = yield from self._follow(r["from"])
        if len(adopted) != r["insLen"]:
            raise Unavailable("unreplayable")
        own_len = len(self.lengths.state(sid, k))
        pos, dl = r["pos"], r["del"]
        if pos + dl > own_len:
            raise Unavailable("unreplayable")
        if own_len - dl + len(adopted) >= codec.MAX_INT:
            raise Unavailable("unreplayable")
        edits = []
        text = adopted
        if not (pos == 0 and dl == own_len):
            own = self.words.state(sid, k)
            before, after = own.slice(0, pos), own.slice(pos + dl, len(own))
            if len(before):
                edits.append({"pos": 0, "del": 0, "insert": before.runs()})
            if len(after):
                edits.append({"pos": len(before) + len(adopted), "del": 0, "insert": after.runs()})
            text = runs.bounded(Text().extend(before).extend(adopted).extend(after))
        if "_lenAfter" in r and len(text) != r["_lenAfter"]:
            raise Unavailable("unreplayable")
        entry = self._replaced(stream, r["from"])
        if edits or entry is not None:
            frames.append((_frame(sid, r, edits, entry), False))
        return text, frames, k + 1


def _frame(sid, r, edits, entry):
    return {"streamId": sid, "seq": r["seq"], "t": r["t"], "kind": r["kind"], "sitting": None,
            "edits": edits, "entry": entry}


def _sittings(frames):
    """Frames split in main-line order where a counted frame's t is more than
    1800 s after the last counted frame's. A by-reference `arrived`'s frame isn't
    counted: it joins the current sitting, or opens the first."""
    out = []
    last_t = None
    for i, (f, counted) in enumerate(frames):
        if not out or (counted and last_t is not None and f["t"] - last_t > SITTING_GAP):
            out.append({"first": None, "last": None, "frames": [i, i]})
        s = out[-1]
        s["frames"][1] = i + 1
        if counted:
            if s["first"] is None:
                s["first"] = f["t"]
            s["last"] = last_t = f["t"]
        f["sitting"] = len(out) - 1
    return out
