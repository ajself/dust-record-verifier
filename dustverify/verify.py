"""Verification steps 1-7, the spec (§5 Verification).

The bundle is the corpus's JSON shape: {recordId, streams: [{streamId, genesis,
checkpoints: [...]}], notes: [{hex, signature}]}; a shape bundle's stream row
carries `genesisHash` in place of `genesis`, withholding it. The ledger, an input outside
the bundle, is the corpus's shape too: [{hex, signature, confirmedAt}], with
`confirmedAt` null for a note the witness hasn't confirmed.
A checkpoint copy may carry `unreadable` ("malformed" or "unsupportedVersion")
when it was read from a stored body that didn't parse (checkpoint_from_row).
"""

import bisect

from . import codec, ed25519
from .assemble import assemble
from .chain import copy_chain, genesis_link
from .codec import FormatError

_CP_FIELDS = ("idx", "firstSeq", "lastSeq", "lenAfter")


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool) and 0 <= v < codec.MAX_INT


def _hex(v, n=None):
    if not isinstance(v, str):
        return None
    try:
        b = bytes.fromhex(v)
    except ValueError:
        return None
    if n is not None and len(b) != n:
        return None
    return b


def _present(cp, key):
    return key in cp and cp[key] is not None


class Copy:
    """One checkpoint copy as the bundle gives it, read once."""

    def __init__(self, raw):
        self.raw = raw
        self.idx_given = raw.get("idx")
        self.hash = _hex(raw.get("hash"), 32)
        self.malformed = self._read()

    def _read(self):
        raw = self.raw
        if raw.get("unreadable"):
            return raw["unreadable"]
        for f in _CP_FIELDS:
            if not _is_int(raw.get(f)):
                return "malformed"
        if raw["idx"] < 1:
            return "malformed"
        self.prev = _hex(raw.get("prev"), 32)
        self.mcommit = _hex(raw.get("minuteCommit"), 32)
        if self.hash is None or self.prev is None or self.mcommit is None:
            return "malformed"
        rh = raw.get("receiptHashes")
        if not isinstance(rh, list):
            return "malformed"
        self.receipt_hashes = [_hex(h, 32) for h in rh]
        if any(h is None for h in self.receipt_hashes):
            return "malformed"
        self.has_minute = _present(raw, "minute")
        self.has_blind = _present(raw, "minuteBlind")
        if self.has_minute and not _is_int(raw["minute"]):
            return "malformed"
        if self.has_blind:
            self.blind = _hex(raw["minuteBlind"], 16)
            if self.blind is None:
                return "malformed"
        self.receipts = None
        if _present(raw, "receipts"):
            if not isinstance(raw["receipts"], list):
                return "malformed"
            self.receipts = []
            for r in raw["receipts"]:
                b = _hex(r.get("blind"))
                body = _hex(r.get("hex"))
                if b is None or body is None:
                    return "malformed"
                self.receipts.append((b, body))
        self.openings = None
        if _present(raw, "openings"):
            self.openings = _hex(raw["openings"])
            if self.openings is None:
                return "malformed"
        return None

    @property
    def idx(self):
        v = self.idx_given
        return v if _is_int(v) and v >= 1 else None


class StreamState:
    def __init__(self, stream_id):
        self.stream_id = stream_id
        self.rows = []
        # Findings by place in the stream's order (§5.3 Findings and verdicts,
        # "Order"): step 1's copies, the genesis, conflicts, the walk, step 3,
        # step 4's forks, then step 6's lengths.
        self.f1, self.fg, self.fc, self.f2, self.f3, self.f4, self.f6 = [], [], [], [], [], [], []
        self.verified = set()
        self.verified_copies = {}  # idx -> the Copy the walk verified
        self.stopped_at = None
        self.pool = {}  # idx -> [Copy] distinct, in bundle order
        self.readable = {}  # idx -> [hash] of every copy whose idx and hash read
        self.genesis = None
        self.withheld = False  # a shape bundle's row: its genesisHash in place of its genesis
        self.walked = []  # (idx, Copy, [Receipt]) for verified Full checkpoints


def _finding(stream_id, idx, kind, seq=None):
    f = {"streamId": stream_id, "idx": idx, "kind": kind}
    if seq is not None:
        f["seq"] = seq
    return f


def _minute_of(copy):
    """The checkpoint's `minute` field, or None. A checkpoint without the field
    neither reports a clock change nor becomes the comparison, whatever minute
    its receipt bodies share (§5.4.2 Step 2)."""
    return copy.raw["minute"] if copy.has_minute else None


def _walk(st):
    """Step 2's checkpoint walk. Fills st.f2, st.verified, st.stopped_at."""
    sid = st.stream_id
    prev = st.start_hash
    expected_seq = 1
    prev_minute = None
    top = max(st.pool) if st.pool else 0
    idx = 1
    while True:
        copies = st.pool.get(idx)
        if copies is None:
            if idx < top:
                st.f2.append(_finding(sid, idx, "incomplete"))
                st.stopped_at = idx
            return
        if any(c.malformed for c in copies) or idx in st.conflicts:
            st.stopped_at = idx
            return
        cp = copies[0]
        parsed, minute = _check_checkpoint(st, cp, prev, expected_seq)
        if parsed is False:
            st.f2.append(_finding(sid, idx, "altered"))
            st.stopped_at = idx
            return
        if prev_minute is not None and minute is not None and minute < prev_minute:
            st.f2.append(_finding(sid, idx, "clockChange"))
        if minute is not None:
            prev_minute = minute
        st.verified.add(idx)
        st.verified_copies[idx] = cp
        if parsed is not None:
            st.walked.append((idx, cp, parsed))
        prev = cp.hash
        expected_seq = cp.raw["lastSeq"] + 1
        idx += 1


def _check_checkpoint(st, cp, prev, expected_seq):
    """(parsedReceipts | None for shape-only | False for altered, minute)."""
    raw = cp.raw
    first, last = raw["firstSeq"], raw["lastSeq"]
    if cp.prev != prev or first != expected_seq or last < first:
        return False, None
    if len(cp.receipt_hashes) != last - first + 1:
        return False, None
    if cp.has_minute != cp.has_blind:
        return False, None
    if cp.has_minute and codec.minute_commit(raw["minute"], cp.blind) != cp.mcommit:
        return False, None
    parsed = None
    if cp.receipts is not None:
        if len(cp.receipts) != len(cp.receipt_hashes):
            return False, None
        parsed = []
        for i, (blind, body) in enumerate(cp.receipts):
            if codec.receipt_hash(blind, body) != cp.receipt_hashes[i]:
                return False, None
            try:
                rc = codec.parse_receipt(body)
            except FormatError:
                return False, None
            if rc.seq != first + i:
                return False, None
            if len(blind) != (16 if rc.seal == codec.EMPTY_SEAL else 0):
                return False, None
            parsed.append(rc)
        minutes = {rc.t // 60 for rc in parsed}
        if len(minutes) > 1:
            return False, None
        if cp.has_minute and minutes and minutes != {raw["minute"]}:
            return False, None
    stream_id = codec.uuid_bytes(st.stream_id)
    want = codec.H(codec.checkpoint_hash_input(stream_id, raw["idx"], cp.prev, cp.mcommit, first, last,
                                               raw["lenAfter"], cp.receipt_hashes))
    if want != cp.hash:
        return False, None
    return parsed, _minute_of(cp)


def _redact_targets(states):
    """From every walked redact receipt: (streamId, seq) -> [(tokFrom, tokTo)],
    and (streamId, seq) -> the `utf16Length` summed over the receipts naming it,
    each receipt once, held at 2^53 (step 3's bound on a `label`'s runs)."""
    targets, bounds = {}, {}
    for st in states:
        for _, _, parsed in st.walked:
            for rc in parsed:
                if rc.kind != "redact":
                    continue
                v = codec.ext_value(rc.ext, codec.EXT_REDACT)
                if v is None:
                    continue
                try:
                    red = codec.dec_redact(v)
                except FormatError:
                    continue
                named = set()
                for t in red["targets"]:
                    key = (t["streamId"], t["seq"])
                    targets.setdefault(key, []).append((t["tokenFrom"], t["tokenTo"]))
                    named.add(key)
                for key in named:
                    bounds[key] = min(bounds.get(key, 0) + red["utf16Length"], codec.MAX_INT)
    return targets, bounds


def _check_openings(st, targets, bounds):
    """Step 3, once per checkpoint the walk verified."""
    sid = st.stream_id
    for idx, cp, parsed in st.walked:
        if cp.openings is None:
            st.f3.append(_finding(sid, idx, "incomplete"))
            continue
        try:
            openings = codec.parse_openings_blob(cp.openings)
        except FormatError:
            st.f3.append(_finding(sid, idx, "altered"))
            continue
        if len(openings) != len(parsed):
            st.f3.append(_finding(sid, idx, "altered"))
            continue
        for rc, o in zip(parsed, openings):
            kind = _opening_finding(sid, rc, o, targets, bounds)
            if kind:
                st.f3.append(_finding(sid, idx, kind, rc.seq))


def readable_from(rc):
    """A receipt's tag 1 `from`, decoded, or None when absent or unreadable."""
    v = codec.ext_value(rc.ext, codec.EXT_FROM)
    if v is None:
        return None
    try:
        return codec.dec_from(v)
    except FormatError:
        return None


def _allowed_none(rc):
    """`0x00` stands for insLen 0 or an `arrived` with a readable `from` (§3.6 Openings)."""
    return rc.insLen == 0 or (rc.kind == "arrived" and readable_from(rc) is not None)


def _opening_finding(sid, rc, o, targets, bounds):
    form = o[0]
    if form == "redacted":
        return None if targets.get((sid, rc.seq)) else "wordsUnavailable"
    seal = codec.opening_seal(o)
    if seal != rc.seal:
        return "altered"
    if seal == codec.EMPTY_SEAL and not _allowed_none(rc):
        return "altered"
    if form in ("full", "partial") and rc.kind != "label":
        if codec.opening_utf16_len(o) != rc.insLen:
            return "altered"
    if form == "partial" and rc.kind == "label":
        # A label's partial opening is held to its runs instead: each run at
        # least one unit per token, and together no more than the utf16Length of
        # the walked redact receipts naming it; with none, only the floor
        # applies and the targets check decides. Kept tokens are its words.
        runs = [seg for seg in o[1] if seg[0] == "run"]
        if any(seg[2] < seg[1] for seg in runs):
            return "altered"
        bound = bounds.get((sid, rc.seq))
        if bound is not None and sum(seg[2] for seg in runs) > bound:
            return "altered"
    if form == "partial" and not _covered(codec.redacted_runs(o), targets.get((sid, rc.seq), [])):
        return "wordsUnavailable"
    return None


def _covered(runs, ranges):
    """Whether every token of every run falls in some range, each (from, to).
    A run holds at least one token."""
    joined = []
    for a, b in sorted(r for r in ranges if r[0] < r[1]):
        if joined and a <= joined[-1][1]:
            joined[-1][1] = max(joined[-1][1], b)
        else:
            joined.append([a, b])
    starts = [a for a, _ in joined]
    for a, b in runs:
        i = bisect.bisect_right(starts, a) - 1
        if i < 0 or joined[i][1] < b:
            return False
    return True


def _note_verdicts(bundle, states, keys, viewer, chain):
    by_key = {codec.key_id(k): k for k in keys}
    by_stream = {st.stream_id: st for st in states}

    def viewer_tag(record):
        return codec.account_tag(codec.uuid_bytes(viewer), codec.uuid_bytes(record)) if viewer else None

    verdicts, missing = [], []
    witnessed = []  # (streamId, idx, serverTime, noteId text, attests) of witnessed notes
    verified = []  # (verdict, parsed note) for each note whose signature verifies, for step 7
    forks = set()
    held, altered = {}, {}  # per (streamId, idx) and per stream, so a note costs no scan of the rows
    for note in bundle.get("notes") or []:
        out = {"noteId": None, "verdict": None, "account": "unknown"}
        verdicts.append(out)
        try:
            data = bytes.fromhex(note["hex"])
        except (ValueError, KeyError, TypeError):
            out["verdict"] = "malformed"
            continue
        if codec.other_version(codec.genesis_domain(data), b"dust.witness"):
            out["verdict"] = "unsupportedVersion"
            continue
        try:
            n = codec.parse_note(data)
        except FormatError:
            out["verdict"] = "malformed"
            continue
        out["noteId"] = codec.uuid_text(n["noteId"])
        key = by_key.get(n["keyId"])
        if key is None:
            out["verdict"] = "unknownKey"
            continue
        try:
            sig = bytes.fromhex(note["signature"])
        except (ValueError, KeyError, TypeError):
            sig = b""
        if not ed25519.verify(key, data, sig):
            out["verdict"] = "badSignature"
            continue
        verified.append((out, n))
        # A note naming a record the copy chain reaches is matched as one naming
        # this record, its account compared under the record it names; any other
        # is compared under the bundle's (§5.4.4 Step 4, and §5.2 The copy chain).
        named = codec.uuid_text(n["recordId"])
        reached = named in chain
        if viewer:
            out["account"] = "this" if n["acctTag"] == viewer_tag(named if reached else bundle["recordId"]) else "other"
        if not reached:
            out["verdict"] = "otherRecord"
            continue
        sid = codec.uuid_text(n["streamId"])
        st = by_stream.get(sid)
        if st is None:
            out["verdict"] = "unmatched"
            if sid not in missing:
                missing.append(sid)
            continue
        if (sid, n["idx"]) not in held:
            held[sid, n["idx"]] = frozenset(st.readable.get(n["idx"]) or ())
        hashes = held[sid, n["idx"]]
        if not hashes:
            out["verdict"] = "unmatched"
        elif n["checkpointHash"] in hashes:
            out["verdict"] = "witnessed" if n["idx"] in st.verified else "unverified"
            if out["verdict"] == "witnessed":
                witnessed.append((sid, n["idx"], n["serverTime"], out["noteId"], _attests(n, st.genesis)))
        else:
            out["verdict"] = "altered"
            # One finding per (streamId, idx), and none where steps 2-3 already
            # read that idx as altered with no seq (§5.4.4 Step 4).
            if sid not in altered:
                altered[sid] = {f["idx"] for f in st.fc + st.f2 + st.f3 if f["kind"] == "altered" and "seq" not in f}
            if (sid, n["idx"]) not in forks and n["idx"] not in altered[sid]:
                forks.add((sid, n["idx"]))
                st.f4.append(_finding(sid, n["idx"], "altered"))
    return verdicts, missing, witnessed, verified


def _lengths(st):
    """Step 6: replay the stream's lengths arithmetically over the checkpoints
    the walk verified, from the genesis `from`'s `len` (0 without one). The
    first checkpoint whose `lenAfter` isn't reached, or where the running
    length reaches +-2^53, is altered with no seq, unless that idx already is;
    the lengths stop there. A genesis `from` that won't read, or the first
    verified checkpoint without receipt bodies, ends it with no finding."""
    if st.genesis is None:
        return
    length = 0
    frm = codec.ext_value(st.genesis.ext, codec.EXT_FROM)
    if frm is not None:
        try:
            length = codec.dec_from(frm)["len"]
        except FormatError:
            return
    bodies = {idx: parsed for idx, _, parsed in st.walked}
    for idx in sorted(st.verified_copies):
        parsed = bodies.get(idx)
        if parsed is None:
            return
        bad = False
        for rc in parsed:
            length += rc.insLen - rc.del_
            if not -codec.MAX_INT < length < codec.MAX_INT:
                bad = True
                break
        if not bad and length != st.verified_copies[idx].raw["lenAfter"]:
            bad = True
        if bad:
            already = any(f["idx"] == idx and f["kind"] == "altered" and "seq" not in f
                          for f in st.f2 + st.f3 + st.f4)
            if not already:
                st.f6.append(_finding(st.stream_id, idx, "altered"))
            return


def _attests(note, genesis):
    """Whether a note's tag 8 attests its stream: readable, `environment`
    exactly `production`, and the stream's genesis `platform` exactly `ios` or
    `ipados`. `appId` is never read, and a tag 8 changes nothing else."""
    tag = codec.dec_attest(codec.ext_value(note["ext"], codec.EXT_ATTEST))
    return (tag is not None and tag[1] == b"production" and genesis is not None
            and genesis.platform in ("ios", "ipados"))


def _coverage(states, witnessed):
    """Step 5's coverage: for each checkpoint the walk verified, the witnessed
    note on its stream at or past its idx with the earliest serverTime, ties to
    the lower idx, then the lower noteId as lowercase hex; any account. Its
    `attest` is that note's own, false with no note."""
    by_stream = {}
    for w in witnessed:
        by_stream.setdefault(w[0], []).append(w)
    out = []
    for st in states:
        # Walked from the last checkpoint back, so each note is weighed once:
        # `best` is the choice among the notes at or past the checkpoint reached.
        notes = sorted(by_stream.get(st.stream_id, ()), key=lambda w: w[1])
        best, rows = None, []
        for idx in sorted(st.verified_copies, reverse=True):
            while notes and notes[-1][1] >= idx:
                w = notes.pop()
                if best is None or (w[2], w[1], w[3]) <= (best[2], best[1], best[3]):
                    best = w
            cp = st.verified_copies[idx]
            rows.append({"streamId": st.stream_id, "idx": idx,
                         "minute": cp.raw["minute"] if cp.has_minute else None,
                         "noteId": best[3] if best else None, "serverTime": best[2] if best else None,
                         "attest": best[4] if best else False})
        out += reversed(rows)
    return out


def _dropped(states, ledger, keys, viewer, chain, record_id):
    """Step 5's dropped stretches: per stream, the earliest confirmed ledger
    note in the viewer's account past the last checkpoint the stream's
    unstopped walk verified, ordered as coverage orders notes. A ledger note
    changes no finding, verdict or coverage entry."""
    if not viewer:
        return []
    by_key = {codec.key_id(k): k for k in keys}
    by_stream = {st.stream_id: st for st in states}
    best = {}  # streamId -> (serverTime, idx, noteId text)
    for entry in ledger or []:
        if entry.get("confirmedAt") is None:
            continue
        try:
            data = bytes.fromhex(entry["hex"])
            sig = bytes.fromhex(entry["signature"])
            n = codec.parse_note(data)
        except (ValueError, KeyError, TypeError, FormatError):
            continue
        key = by_key.get(n["keyId"])
        if key is None or not ed25519.verify(key, data, sig):
            continue
        named = codec.uuid_text(n["recordId"])
        if named not in chain:
            continue
        st = by_stream.get(codec.uuid_text(n["streamId"]))
        if st is None or st.stopped_at is not None or st.withheld:
            continue
        if n["idx"] <= max(st.verified_copies, default=0):
            continue
        if n["acctTag"] != codec.account_tag(codec.uuid_bytes(viewer), codec.uuid_bytes(named)):
            continue
        cand = (n["serverTime"], n["idx"], codec.uuid_text(n["noteId"]))
        if st.stream_id not in best or cand < best[st.stream_id]:
            best[st.stream_id] = cand
    out = []
    for st in states:
        if st.stream_id not in best:
            continue
        server_time, _, note_id = best[st.stream_id]
        last = max(st.verified_copies, default=0)
        cp = st.verified_copies.get(last)
        out.append({"streamId": st.stream_id, "idx": last,
                    "minute": cp.raw["minute"] if cp is not None and cp.has_minute else None,
                    "noteId": note_id, "serverTime": server_time,
                    "original": codec.uuid_text(st.genesis.recordId) != record_id})
    return out


def verify(bundle, keys=(), viewer=None, ledger=None, statements=None):
    """Steps 1-6, and step 7 when `statements` is given: {envelopeId, form,
    countersign?, day?}, each statement {hex, signature}."""
    keys = [bytes.fromhex(k) for k in keys]
    states, chain, from_refs, record_id = _streams(bundle)
    targets, bounds = _redact_targets(states)
    for st in states:
        _check_openings(st, targets, bounds)
    verdicts, note_missing, witnessed, verified = _note_verdicts(bundle, states, keys, viewer, chain)
    for st in states:
        _lengths(st)
    coverage = _coverage(states, witnessed)
    step7, f7, named_missing = None, {}, []
    if statements is not None:
        step7, coverage, f7, named_missing = _step7(statements, states, keys, record_id, verified, coverage)

    findings = []
    for st in states:
        findings += st.f1 + st.fg + st.fc + st.f2 + st.f3 + st.f4 + st.f6 + f7.get(st.stream_id, [])
    present = {st.stream_id for st in states}
    seen = set()
    # A stream only the countersignature names comes after every missing
    # stream steps 2-4 list (§9.4 Step 7).
    for sid in from_refs + note_missing + named_missing:
        if sid not in present and sid not in seen:
            seen.add(sid)
            findings.append(_finding(sid, None, "incomplete"))
    # Step 7's keys, `null` where it doesn't set them (the corpus guide's Defaults).
    return {"findings": [dict(f, noteId=f.get("noteId")) for f in findings], "notes": verdicts,
            "coverage": [dict({"day": None, "live": None}, **e) for e in coverage],
            "dropped": _dropped(states, ledger, keys, viewer, chain, record_id), "statements": step7}


def _streams(bundle):
    """Steps 1 and 2 over the bundle's rows: (states, chain, from_refs, record_id)."""
    states, order = {}, []
    for row in bundle.get("streams") or []:
        sid = row["streamId"]
        if sid not in states:
            states[sid] = StreamState(sid)
            order.append(sid)
        states[sid].rows.append(row)
    states = [states[s] for s in order]

    # The copy chain is built over every stream's genesis before any is judged
    # against it (§5.2 The copy chain).
    for st in states:
        st.genesis_kind = _genesis_finding(st)
    record_id = codec.uuid_text(codec.uuid_bytes(bundle["recordId"]))
    chain = copy_chain(record_id,
                       [genesis_link(st.genesis) for st in states if st.genesis_kind is None and not st.withheld])

    from_refs = []
    for st in states:
        _read_stream(st, chain, from_refs)
    return states, chain, from_refs, record_id


class _Seen:
    """Values seen, told apart exactly as `==` tells them, without comparing
    each to every other. A value of JSON's types is looked up by a hashable
    key; any other is compared the slow way, so the answer never differs."""

    def __init__(self):
        self.keys, self.keyed, self.unkeyed = set(), [], []

    def _key(self, value):
        if isinstance(value, dict):
            return ("d", frozenset((k, self._key(v)) for k, v in value.items()))
        if isinstance(value, list):
            return ("l", tuple(self._key(v) for v in value))
        if value is None or isinstance(value, (str, int, float)):
            return ("v", value)
        raise TypeError

    def add(self, value):
        """Whether `value` was seen before; it is now."""
        try:
            key = self._key(value)
        except TypeError:
            seen = any(v == value for v in self.keyed + self.unkeyed)
            self.unkeyed.append(value)
            return seen
        if key in self.keys or any(v == value for v in self.unkeyed):
            return True
        self.keys.add(key)
        self.keyed.append(value)
        return False


def _read_stream(st, chain, from_refs):
    sid = st.stream_id

    # Step 1: the checkpoint copies, pooled across rows.
    # A record of one idx repeated, or of rows that don't read, is otherwise
    # compared pair by pair.
    seen_malformed, seen_hashes, seen_raw = _Seen(), set(), {}
    first_by_idx = {}
    st.conflicts = set()
    for row in st.rows:
        for raw in row.get("checkpoints") or []:
            c = Copy(raw)
            if c.malformed:
                if not seen_malformed.add(raw):
                    kind = "unsupportedVersion" if c.malformed == "unsupportedVersion" else "malformed"
                    st.f1.append(_finding(sid, c.idx_given, kind))
            if c.idx is not None and c.hash is not None and (c.idx, c.hash) not in seen_hashes:
                seen_hashes.add((c.idx, c.hash))
                st.readable.setdefault(c.idx, []).append(c.hash)
            if c.idx is None:
                continue
            group = st.pool.setdefault(c.idx, [])
            if seen_raw.setdefault(c.idx, _Seen()).add(raw):
                continue
            group.append(c)
            if c.malformed:
                continue
            first = first_by_idx.get(c.idx)
            if first is None:
                first_by_idx[c.idx] = c
            elif c.idx not in st.conflicts:
                st.conflicts.add(c.idx)
                st.fc.append(_finding(sid, c.idx, "altered"))

    # Step 2's genesis. When it stops the walk, step 1's findings stand but no
    # conflict is reported (§5.4.2 Step 2, "Conflicts").
    kind = st.genesis_kind
    if kind is None and not st.withheld and codec.uuid_text(st.genesis.recordId) not in chain:
        kind = "altered"
    if kind:
        st.genesis = None
        st.fg.append(_finding(sid, 0, kind))
        st.fc = []
        st.stopped_at = 0
        return
    # A withheld genesis adds no `from`, so it names no missing stream.
    frm = None if st.withheld else codec.ext_value(st.genesis.ext, codec.EXT_FROM)
    if frm is not None:
        try:
            f = codec.dec_from(frm)
            # A `from` naming this record or one its copy chain reaches names a
            # stream here (§5.3 Findings and verdicts).
            if f["recordId"] in chain:
                from_refs.append(f["streamId"])
        except FormatError:
            pass
    _walk(st)


def _genesis_finding(st):
    """None for a genesis that stops the walk on nothing but, perhaps, the copy
    chain (and st.genesis set), or for a withheld one (st.withheld set), else
    its finding's kind. Rows differ at the genesis when their bytes differ,
    their hashes differ, or one carries it and another withholds it."""
    geneses = []
    for row in st.rows:
        g = ("hash", row["genesisHash"]) if _withholds(row) else ("bytes", row.get("genesis"))
        if g not in geneses:
            geneses.append(g)
        if len(geneses) > 1:
            return "altered"
    carried, value = geneses[0]
    if carried == "hash":
        # The chain starts from the hash; the genesis's own checks don't run.
        st.withheld = True
        st.start_hash = _hex(value, 32)
        return "altered" if st.start_hash is None else None
    data = _hex(value)
    if data is not None and codec.other_version(codec.genesis_domain(data), b"dust.stream"):
        return "unsupportedVersion"
    try:
        if data is None:
            raise FormatError("malformed")
        g = codec.parse_genesis(data)
        device = codec.ext_value(g.ext, codec.EXT_DEVICE)
        if device is None:
            raise FormatError("noDevice")
        codec.dec_device(device)
    except FormatError:
        return "altered"
    if codec.uuid_text(g.streamId) != st.stream_id:
        return "altered"
    st.genesis, st.start_hash = g, codec.H(data)
    return None


def _withholds(row):
    return "genesisHash" in row and "genesis" not in row


# --- bundles from stored rows (the spec, §3.9 Checkpoint body) -------------

def checkpoint_from_row(row, openings, full):
    """One stored checkpoint row as a bundle checkpoint, read as _Checkpoint
    body_ says: a body that won't read is unreadable at that idx, `malformed`
    or, for another layout version, `unsupportedVersion`."""
    cp = {"idx": row["idx"], "firstSeq": row["firstSeq"], "lastSeq": row["lastSeq"], "hash": row["hash"]}
    try:
        body = codec.parse_body(bytes.fromhex(row["body"]))
    except FormatError as e:
        cp.update({"prev": "", "minuteCommit": "", "lenAfter": 0, "receiptHashes": [],
                   "unreadable": "unsupportedVersion" if e.code == "unsupportedVersion" else "malformed"})
        return cp
    cp["prev"] = body["prev"].hex()
    cp["minuteCommit"] = codec.minute_commit(body["minute"], body["minuteBlind"]).hex()
    cp["lenAfter"] = body["lenAfter"]
    cp["receiptHashes"] = [codec.receipt_hash(b, r).hex() for b, r in body["receipts"]]
    if full:
        cp["minute"] = body["minute"]
        cp["minuteBlind"] = body["minuteBlind"].hex()
        cp["receipts"] = [{"blind": b.hex(), "hex": r.hex()} for b, r in body["receipts"]]
        if openings is not None:
            cp["openings"] = openings
    return cp


def bundle_from_rows(streams, checkpoints, openings, full):
    """Builds a bundle from stream, checkpoint and openings rows. Every
    openings row a checkpoint holds is one of its forms, assembled as
    §3.7 Merging openings says; forms that don't merge give the checkpoint once per form."""
    by_cp = {}
    for o in openings:
        by_cp.setdefault(o["checkpointId"], []).append(o["openings"])
    out_streams = []
    for s in streams:
        cps = []
        for row in checkpoints:
            if row["streamId"] != s["streamId"]:
                continue
            forms = assemble(by_cp[row["id"]]) if row["id"] in by_cp else [None]
            copies = []
            for form in forms:
                cp = checkpoint_from_row(row, form, full)
                if cp not in copies:  # a shape-only bundle carries no openings
                    copies.append(cp)
            cps += copies
        out_streams.append({"streamId": s["streamId"], "genesis": s["genesis"], "checkpoints": cps})
    return {"recordId": streams[0]["recordId"], "streams": out_streams}


# --- step 7: the share envelope's statements (§9.4 Step 7) -----------

WHOLE_DAY = 86400
ATTESTING_PLATFORMS = ("ios", "ipados")


def _same_uuid(a, b):
    try:
        return codec.uuid_bytes(a) == codec.uuid_bytes(b)
    except (ValueError, TypeError, AttributeError):
        return False


def _reading(given, kind, form, envelope_id, record_id, by_key):
    """(reading, statement): `absent`, or the first that holds of
    unsupportedVersion, malformed, unknownKey, badSignature, otherEnvelope,
    otherRecord; else `valid` with the statement read."""
    from . import statements
    if not given:
        return "absent", None
    data = _hex(given.get("hex"))
    sig = _hex(given.get("signature")) or b""
    if data is None:
        return "malformed", None
    try:
        s = (statements.read_countersign if kind == "countersign" else statements.read_day)(data)
    except FormatError as e:
        return ("unsupportedVersion" if e.code == "unsupportedVersion" else "malformed"), None
    if kind == "countersign" and form == "shape" and (s["serverTime"] % WHOLE_DAY or s["boundTime"] % WHOLE_DAY):
        return "malformed", None
    if kind == "day" and form == "full":
        return "malformed", None
    key = by_key.get(bytes.fromhex(s["keyId"]))
    if key is None:
        return "unknownKey", None
    if not ed25519.verify(key, data, sig):
        return "badSignature", None
    if not _same_uuid(s["envelopeId"], envelope_id):
        return "otherEnvelope", None
    if s["recordId"] != record_id:
        return "otherRecord", None
    return "valid", s


def _altered_at(st, idx):
    """Whether steps 1-4 already read `idx` as altered with no seq."""
    return any(f["idx"] == idx and f["kind"] == "altered" and "seq" not in f
               for f in st.fg + st.fc + st.f2 + st.f3 + st.f4)


def _vouching(states, day):
    """(vouched, unvouched): each withheld stream's, by whether the valid day
    summary `day` (or None) names it with the same genesisHash."""
    listed = {s["streamId"]: s for s in day["streams"]} if day else {}
    vouched, unvouched = set(), set()
    for st in states:
        if not st.withheld:
            continue
        named = listed.get(st.stream_id)
        if named and st.start_hash is not None and bytes.fromhex(named["genesisHash"]) == st.start_hash:
            vouched.add(st.stream_id)
        else:
            unvouched.add(st.stream_id)
    return vouched, unvouched


def entry_readings(bundle, day, valid):
    """A decoded day summary's entries matched to the bundle's chain exactly as
    step 7 matches them, each (entry, reading). Only a `valid` summary vouches
    for a withheld genesis; otherwise every withheld stream's matching entries
    read `unverified`. For the stamp check (§9.5 Stamp lines)."""
    states = _streams(bundle)[0]
    by_stream = {st.stream_id: st for st in states}
    unvouched = _vouching(states, day if valid else None)[1]
    return _match_entries(day, by_stream, unvouched, {})


def _match_entries(day, by_stream, unvouched, forks):
    """Each entry matched by (streamId, idx, checkpointHash) as step 4 matches
    a note; a fork is one finding per (streamId, idx). An unvouched stream's
    matching entries read unverified."""
    readings = []
    for e in day["entries"]:
        st = by_stream.get(e["streamId"])
        hashes = st.readable.get(e["idx"]) if st else None
        if not hashes:
            verdict = "unmatched"
        elif bytes.fromhex(e["checkpointHash"]) in hashes:
            verdict = ("witnessed" if e["idx"] in st.verified and st.stream_id not in unvouched
                       else "unverified")
        else:
            verdict = "altered"
            seen = forks.setdefault(st.stream_id, [])
            if e["idx"] not in [f["idx"] for f in seen] and not _altered_at(st, e["idx"]):
                seen.append(_finding(st.stream_id, e["idx"], "altered"))
        readings.append((e, verdict))
    return readings


def _entry_coverage(coverage, readings, vouched, unvouched, platforms):
    """A vouched stream's coverage from its witnessed entries, ordered by day,
    idx, then noteId; a checkpoint no entry reaches keeps its step 5 entry.
    An unvouched stream covers nothing."""
    witnessed = {}
    for e, v in readings:
        if v == "witnessed":
            witnessed.setdefault(e["streamId"], []).append(e)
    out = []
    for entry in coverage:
        sid = entry["streamId"]
        if sid in unvouched:
            continue
        reach = [e for e in witnessed.get(sid, []) if e["idx"] >= entry["idx"]]
        if sid not in vouched or not reach:
            out.append(entry)
            continue
        best = min(reach, key=lambda e: (e["day"], e["idx"], e["noteId"]))
        out.append(dict(entry, noteId=best["noteId"], minute=None, serverTime=None,
                        attest=best["attested"] and platforms.get(sid) in ATTESTING_PLATFORMS,
                        day=best["day"], live=best["live"] if best["idx"] == entry["idx"] else False))
    return out


def _account(cs, verified):
    """Each witnessed note compared under the tag the countersignature gives the
    record it names: `other` on a mismatch, else `unchecked` for a note whose
    record has no tag, else `this`."""
    tags = {cs["recordId"]: cs["acctTag"]}
    tags.update({c["recordId"]: c["acctTag"] for c in cs["chainTags"]})
    mismatch = uncompared = False
    for out, n in verified:
        if out["verdict"] != "witnessed":
            continue
        tag = tags.get(codec.uuid_text(n["recordId"]))
        if tag is None:
            uncompared = True
        elif n["acctTag"].hex() != tag:
            mismatch = True
    return "other" if mismatch else "unchecked" if uncompared else "this"


def _step7(given, states, keys, record_id, verified, coverage):
    """(statements result, coverage, findings by stream, streams the
    countersignature names that the bundle lacks)."""
    by_key = {codec.key_id(k): k for k in keys}
    by_stream = {st.stream_id: st for st in states}
    form, envelope_id = given.get("form"), given.get("envelopeId")
    cs_reading, cs = _reading(given.get("countersign"), "countersign", form, envelope_id, record_id, by_key)
    day_reading, day = _reading(given.get("day"), "day", form, envelope_id, record_id, by_key)

    # A withheld genesis is vouched for by a valid day summary naming its
    # stream with the same genesisHash; otherwise it is altered at idx 0 and
    # reads as a genesis that stops the walk, for coverage and entries.
    vouched, unvouched = _vouching(states, day)
    genesis = {sid: [_finding(sid, 0, "altered")] for sid in unvouched if not _altered_at(by_stream[sid], 0)}

    forks = {}
    readings = _match_entries(day, by_stream, unvouched, forks) if day else []
    if day:
        coverage = _entry_coverage(coverage, readings, vouched, unvouched,
                                   {s["streamId"]: s["platform"] for s in day["streams"]})
    else:
        coverage = [e for e in coverage if e["streamId"] not in unvouched]

    # A note (Full) or entry (shape) is held when it reads witnessed or
    # unverified, as a (streamId, noteId) pair.
    if form == "shape":
        held = {(e["streamId"], e["noteId"]) for e, v in readings if v in ("witnessed", "unverified")}
    else:
        held = {(codec.uuid_text(n["streamId"]), codec.uuid_text(n["noteId"])) for out, n in verified
                if out["verdict"] in ("witnessed", "unverified")}
    incomplete, named_missing, extra = {}, [], []
    account = "unchecked"
    if cs:
        account = _account(cs, verified)
        named = set()
        for s in cs["streams"]:
            named.update((s["streamId"], n) for n in s["noteIds"])
            if s["streamId"] not in by_stream:
                named_missing.append(s["streamId"])
                continue
            for n in s["noteIds"]:
                if (s["streamId"], n) not in held:
                    f = _finding(s["streamId"], None, "incomplete")
                    f["noteId"] = n
                    incomplete.setdefault(s["streamId"], []).append(f)
        extra = sorted({n for sid, n in held if (sid, n) not in named})

    findings = {st.stream_id: genesis.get(st.stream_id, []) + forks.get(st.stream_id, [])
                + incomplete.get(st.stream_id, []) for st in states}
    result = {"countersign": cs_reading, "day": day_reading, "account": account,
              "serverTime": cs["serverTime"] if cs else None, "boundTime": cs["boundTime"] if cs else None,
              "extra": extra,
              "entries": [{"noteId": e["noteId"], "verdict": v} for e, v in readings],
              "streams": [{"streamId": s["streamId"], "platform": s["platform"], "device": s["device"]}
                          for s in (day["streams"] if day else [])]}
    return result, coverage, findings, named_missing
