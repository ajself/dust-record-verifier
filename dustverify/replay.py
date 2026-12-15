"""Replaying a record's streams: §6.1 Replay, §6.2 Arrivals and the origins §6.4 Counts needs.

A record here is the corpus's replay shape, normalized by `record_from_case`:
each stream lists its genesis `from` (or None), its device label, and its
receipts in order, a checkpoint's last receipt carrying that checkpoint's
`lenAfter`. Every receipt is a dict with seq, t, kind, pos, del, insLen and,
when present, inherit, from, source, redact, wordless (its seal is the empty
seal) and, for counts, its words as UTF-16 units and its opening's form.

A partial opening is the case's `segments` ({kept: text}, one token each, or
{withheld: units, tokens: n}), or, named with no segments, one redacted run of
one token and insLen units. With words, a unit a redacted opening entered
without its words carries WITHHELD as its code unit.

Every position is in UTF-16 code units. A replay fails, never guesses, by
raising Unavailable with the reason §6.4 Counts names.

The spec asks a checker to bound the text a reading materializes (§6 Reading
a record) and recommends 2^25 UTF-16 units (§11 Security considerations, the
replay bound). A receipt of a few bytes can claim any insLen, so a state is
held to UNIT_LIMIT units and a replay that would pass it fails as `overLimit`
before the units are built. That doesn't make the replay safe on a hostile
record: a state costs about 190 bytes a unit, and the removal log and every
state a `from` names are held beside it.
"""

from . import codec
from .chain import copy_chain, resolves

V0_KINDS = frozenset((
    "typed", "dictated", "text-replacement", "pasted", "moved", "translated", "undo", "redo",
    "find-replace", "restored", "imported", "forked", "arrived", "changed-outside", "baseline",
    "seeded", "unrecorded", "redact", "label",
))
LOG_LIMIT = 64  # the removal log keeps the newest 64 entries
DAY = 86400
UNIT_LIMIT = 1 << 25  # the replay bound §11 Security considerations recommends
WITHHELD = -1  # a unit whose words aren't known; the word rule reads it as a space


class Unavailable(Exception):
    """A replay that can't go on. `reason` is one §6.4 Counts names."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def drive(key, start):
    """Runs `start(key)`, a generator that yields the key of each state it
    needs and is sent that state, and returns what it returns. The states in
    progress sit on a list here, not the call stack, so no chain of `from`s is
    too deep to read (§11 Security considerations: every reader is bounded). A
    key needed while it is in progress is a `from` that comes back to itself,
    which can't resolve."""
    stack, active, got = [(key, start(key))], {key}, None
    while True:
        key, gen = stack[-1]
        try:
            need = gen.send(got)
        except StopIteration as done:
            stack.pop()
            active.discard(key)
            if not stack:
                return done.value
            got = done.value
            continue
        if need in active:
            raise Unavailable("unreplayable")
        active.add(need)
        stack.append((need, start(need)))
        got = None


def v0_kind(kind):
    return kind if kind in V0_KINDS else "other"


# --- the record ------------------------------------------------------------------

def record_from_case(case):
    """The corpus's replay/tally/timeline shape as a record. A stream's `link`
    {recordId, copyOf} is its genesis's facts for the copy chain; a stream with
    none extends nothing."""
    streams, links = [], []
    for s in case["streams"]:
        link = s.get("link")
        if link is not None:
            links.append((link.get("recordId"), link.get("copyOf")))
        receipts = []
        for cp in s.get("checkpoints") or []:
            rs = [dict(r) for r in cp["receipts"]]
            if rs:
                rs[-1]["_lenAfter"] = cp["lenAfter"]
            receipts += rs
        receipts += [dict(r) for r in s.get("pending") or []]
        for r in receipts:
            if "text" in r:
                r["_units"] = codec.utf16_units(r["text"])
            elif "insUtf16" in r:
                r["_units"] = list(r["insUtf16"])
            r["_insert"] = _insert_of(r)
        streams.append({"streamId": s["streamId"], "recorderId": s.get("recorderId"), "from": s.get("from"),
                        "device": s.get("device"), "receipts": receipts})
    return {"recordId": case["recordId"], "streams": streams, "chain": copy_chain(case["recordId"], links)}


def _insert_of(r):
    """What the receipt's opening gives, as dustverify.runs reads it. The case
    shape names a partial opening without its tokens; it reads as one redacted
    run of insLen units."""
    form = opening_form(r)
    if form == "full":
        return ("full", r["_units"])
    if form == "partial":
        return ("partial", [("bar", r["insLen"])])
    return (form,)


def by_reference(r):
    """A by-reference `arrived`: the empty seal, a `from`, insLen above 0."""
    return r["kind"] == "arrived" and r.get("wordless") and r.get("from") is not None and r["insLen"] > 0


def opening_form(r):
    """The receipt's opening form: full, none, missing, partial or redacted."""
    if "opening" in r:
        return r["opening"]
    if "segments" in r:
        return "partial"
    return "full" if "_units" in r else "none"


def redacted_words(r):
    """A partial or redacted opening's units (kept code units, WITHHELD for
    each withheld one) and the token ranges [(from, to)] it redacts, None for
    all of it. A segment's counts are the writer's word: units past insLen
    fail before they are built, and tokens are kept as ranges, never listed."""
    if opening_form(r) == "redacted":
        return [WITHHELD] * r["insLen"], None
    segs = r.get("segments")
    if segs is None:
        return [WITHHELD] * r["insLen"], [(0, 1)]
    units, red, i = [], [], 0
    for g in segs:
        if "kept" in g:
            units += codec.utf16_units(g["kept"])
            i += 1
        else:
            if g["withheld"] > r["insLen"] - len(units):
                raise Unavailable("lengthMismatch")
            units += [WITHHELD] * g["withheld"]
            red.append((i, i + g["tokens"]))
            i += g["tokens"]
    return units, red


def covered(targets, stream_id, seq, red):
    """Whether `redact` targets cover an opening as §5.4.3 Step 3
    requires: any target for a full redaction (red None), else one holding
    each redacted token."""
    ranges = sorted(targets.get((stream_id, seq), []))
    if red is None:
        return bool(ranges)
    for lo, hi in red:
        for a, b in ranges:
            if a <= lo < b:
                lo = b
        if lo < hi:
            return False
    return True


# --- a stream's state ------------------------------------------------------------

class Entry:
    """One removal-log entry: where it sits and the units it removed."""
    __slots__ = ("pos", "units", "pasted")

    def __init__(self, pos, units):
        self.pos = pos
        self.units = units  # [Unit]
        self.pasted = False  # a paste took it; each entry resolves once


class Unit:
    """One UTF-16 unit of a state: its arrival (kind, day), its origin and its
    code unit (None when the replay carries no words)."""
    __slots__ = ("kind", "day", "origin", "cu")

    def __init__(self, kind, day, origin, cu):
        self.kind, self.day, self.origin, self.cu = kind, day, origin, cu


class State:
    def __init__(self, units, seq=0):
        self.units = units
        self.seq = seq
        self.log = []  # [Entry], newest last
        self.last_pure_delete = None  # the Entry the receipt just before logged, if a pure delete


def runs(units):
    """Units as the run-length arrivals list [(len, kind, day)] the corpus shows."""
    out = []
    for u in units:
        if out and out[-1]["kind"] == u.kind and out[-1]["day"] == u.day:
            out[-1]["len"] += 1
        else:
            out.append({"len": 1, "kind": u.kind, "day": u.day})
    return out


def inherit_span(run_list, pos, length):
    """The arrivals of `length` units at `pos` of a run list; None past its end."""
    if pos + length > sum(r["len"] for r in run_list):
        return None
    out, at = [], 0
    for r in run_list:
        n = min(at + r["len"], pos + length) - max(at, pos)
        at += r["len"]
        if n <= 0:
            continue
        if out and out[-1]["kind"] == r["kind"] and out[-1]["day"] == r["day"]:
            out[-1]["len"] += n
        else:
            out.append({"len": n, "kind": r["kind"], "day": r["day"]})
    return out


# --- the replay ------------------------------------------------------------------

class Replayer:
    """Replays streams of one record. With `words`, each unit also carries its
    code unit, and each receipt's opening is checked as §6.4 Counts orders it.
    `on_delete(stream_id, state, receipt)` sees each deleting receipt's state
    just before it, for the top-level replay only."""

    def __init__(self, record, words=False, on_delete=None, targets=None):
        self.record = record
        self.words = words
        self.targets = targets or {}
        self.on_delete = on_delete
        self.streams = {s["streamId"]: s for s in record["streams"]}
        self.receipts = {(s["streamId"], r["seq"]): r for s in record["streams"] for r in s["receipts"]}
        self._named = {}  # (streamId, seq) -> the units of each state a `from` named

    def resolve(self, frm):
        """The units of the state a `from` names, resolved within the record
        and replayed once however many times it is named."""
        if not resolves(self.record, frm.get("recordId")) or frm.get("streamId") not in self.streams:
            raise Unavailable("unreplayable")
        key = (frm["streamId"], frm["seq"])
        if key not in self._named:
            self._named[key] = (yield key).units
        units = self._named[key]
        if len(units) != frm["len"]:
            raise Unavailable("unreplayable")
        return units

    def replay(self, stream_id, through=None):
        """The stream's state after seq `through` (its last receipt when None)."""
        if stream_id not in self.streams:
            raise Unavailable("unreplayable")
        head = (stream_id, through)
        # `head` is in progress throughout, so no `from` is ever started under its key.
        return drive(head, lambda key: self._replay(key, key == head))

    def _replay(self, key, top):
        sid, through = key
        stream = self.streams[sid]
        st = State(list((yield from self.resolve(stream["from"]))) if stream.get("from") is not None else [])
        for r in stream["receipts"]:
            if through is not None and st.seq >= through:
                break
            yield from self._apply(sid, st, r, top)
            if "_lenAfter" in r and len(st.units) != r["_lenAfter"]:
                raise Unavailable("unreplayable")
        if through is not None and st.seq != through:
            raise Unavailable("unreplayable")
        return st

    def _apply(self, sid, st, r, top):
        # The seq first, then the words, then the from, then the range.
        if r["seq"] != st.seq + 1:
            raise Unavailable("unreplayable")
        if r["insLen"] > UNIT_LIMIT:  # before anything is sized by it
            raise Unavailable("overLimit")
        byref = by_reference(r)
        cus = self._words(sid, r, byref)
        named = (yield from self.resolve(r["from"])) if byref else None
        if named is not None and len(named) != r["insLen"]:
            raise Unavailable("unreplayable")
        pos, dl, ins = r["pos"], r["del"], r["insLen"]
        if pos + dl > len(st.units):
            raise Unavailable("unreplayable")
        if len(st.units) - dl + ins > UNIT_LIMIT:
            raise Unavailable("overLimit")

        if top and dl > 0 and self.on_delete:
            self.on_delete(sid, st, r)

        if named is not None:
            inserted = [Unit(u.kind, u.day, u.origin, u.cu) for u in named]
        else:
            inserted = self._inserted(sid, st, r, cus)
        self._log_removal(st, pos, dl, ins)
        st.units[pos:pos + dl] = inserted
        st.seq = r["seq"]

    def _words(self, sid, r, byref):
        """The receipt's own words as code units, when words are replayed and it
        carries any; None otherwise. Raises when they can't be had."""
        if not self.words:
            return None
        cus = r.get("_units")
        if byref or (r["insLen"] == 0 and r["kind"] == "label"):
            return cus  # a `label` seals its label, never inserted text
        form = opening_form(r)
        if form in ("missing", "none"):
            if r["insLen"] > 0:
                raise Unavailable("wordsMissing")
            return cus
        red = None
        if form in ("partial", "redacted"):
            cus, red = redacted_words(r)
        if cus is None:
            raise Unavailable("wordsMissing")
        if len(cus) != r["insLen"]:
            raise Unavailable("lengthMismatch")
        if form in ("partial", "redacted") and not covered(self.targets, sid, r["seq"], red):
            raise Unavailable("wordsRedacted")
        return cus

    def _inserted(self, sid, st, r, cus):
        """The units a receipt with no `from` state inserts: their arrivals
        (§6.2's table) and their origins. An undo or redo takes its entry
        out of the removal log, and a moved marks the entry it matches pasted."""
        pos, dl, ins = r["pos"], r["del"], r["insLen"]
        day = r["t"] // DAY
        kd = [(v0_kind(r["kind"]), day)] * ins
        taken = None
        if r["kind"] in ("moved", "forked"):
            segs = r.get("inherit")
            if segs is not None and sum(s["len"] for s in segs) == ins:
                kd = [(v0_kind(s["kind"]), s["day"]) for s in segs for _ in range(s["len"])]
        elif r["kind"] == "translated":
            segs = r.get("inherit")
            if segs and sum(s["len"] for s in segs) == dl:
                kinds = {s["kind"] for s in segs}
                if len(kinds) == 1 and not kinds & {"typed", "dictated", "text-replacement"}:
                    kd = [(v0_kind(kinds.pop()), day)] * ins
        elif r["kind"] in ("undo", "redo") and ins > 0:
            taken = next((e for e in reversed(st.log) if e.pos == pos and len(e.units) == ins), None)
            if taken is not None:
                st.log.remove(taken)
                kd = [(u.kind, u.day) for u in taken.units]
        inserted = [Unit(k, d, (sid, r["seq"], i), cus[i] if cus else None) for i, (k, d) in enumerate(kd)]
        if taken is not None and not taken.pasted:
            for u, t in zip(inserted, taken.units):
                u.origin = t.origin
        if taken is not None and self.words:
            # An undo or redo whose own words are withheld puts back the
            # entry's units, words and all; one it puts back withheld stays
            # withheld, whatever its own opening says (§6.4 Counts).
            for u, t in zip(inserted, taken.units):
                if t.cu == WITHHELD or u.cu == WITHHELD:
                    u.cu = t.cu
        if self.words and r["kind"] == "moved" and r.get("source") is None and ins > 0 \
                and WITHHELD not in cus:
            # A span holding a withheld unit never matches a moved, nor
            # does a moved whose own words are withheld.
            text = [u.cu for u in inserted]
            match = next((e for e in reversed(st.log)
                          if not e.pasted and [u.cu for u in e.units] == text), None)
            if match is not None:
                match.pasted = True
                for u, t in zip(inserted, match.units):
                    u.origin = t.origin
        return inserted

    @staticmethod
    def _log_removal(st, pos, dl, ins):
        """The removal log after a receipt at `pos`: its removal logged, or
        joined to the pure delete it continues; the entries it doesn't touch
        moved; the newest 64 kept."""
        removed = st.units[pos:pos + dl]
        prior = st.last_pure_delete if dl > 0 and ins == 0 else None
        extend = None
        if prior is not None and prior in st.log:
            if pos + dl == prior.pos:
                extend = "back"  # a Backspace run: the new units first
            elif pos == prior.pos:
                extend = "forward"  # a forward delete: the new units last
        moved_log = []
        for e in st.log:
            if e is prior and extend:
                moved_log.append(e)
                continue
            if e.pos >= pos + dl:
                e.pos -= dl
            elif e.pos > pos:
                continue  # strictly inside the removed span: dropped
            if e.pos >= pos:
                e.pos += ins
            moved_log.append(e)
        st.log = moved_log
        if extend == "back":
            prior.pos = pos
            prior.units = removed + prior.units
        elif extend == "forward":
            prior.units = prior.units + removed
        elif dl > 0:
            st.log.append(Entry(pos, removed))
            del st.log[:-LOG_LIMIT]
        if dl > 0 and ins == 0:
            st.last_pure_delete = prior if extend else st.log[-1]
        else:
            st.last_pure_delete = None
