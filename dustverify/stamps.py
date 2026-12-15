"""The envelope's stamp lines (the spec, §9.5 Stamp
lines).

`check` reads them after §5 Verification, over the same record, and changes
nothing verification reports. A note (Full) or a day-summary entry (shape)
**ties** when it matches a checkpoint of the record, `witnessed` or
`unverified`; a day **owes** a path for each tying note a valid
countersignature lists, or each tying entry of a valid day summary, dated that
day. The days checked are the days owed and each `stamp`'s, ascending; a day
owed with no line is `pending`, and a day with one runs the five steps, the
first failure deciding: `pathMalformed`, `unmatched`, `offDay`, `uncovered`,
then the proof and header with §8's codes.

`line` is the writer's helper: the stamp line an envelope keeps for a day's
digest, or None.

`bundle_of` gives an envelope's first record as its form's bundle and the
statements it carries, as step 7 takes them.
"""

from . import carrier, codec, digest, shape, statements, verify
from .codec import FormatError, H

DAY = 86400


def bundle_of(envelope):
    """(bundle, statements) for a read envelope: its first record read by its
    form's reader, and {envelopeId, form, countersign, day}, each {hex, signature} or None."""
    lines = envelope["lines"]
    record = next(x for x in lines if x["type"] == "record")["carrier"].encode("utf-8", "surrogateescape")
    bundle = (carrier.to_bundle(carrier.read(record)) if envelope["form"] == "full"
              else shape.to_bundle(shape.read(record)))

    def given(kind):
        line = next((x for x in lines if x["type"] == kind), None)
        return {"hex": line["statement"], "signature": line["signature"]} if line else None

    return bundle, {"envelopeId": envelope["id"], "form": envelope["form"],
                    "countersign": given("countersign"), "day": given("day")}


def _decoded(given, read):
    if not given:
        return None
    try:
        data = bytes.fromhex(given["hex"])
    except (ValueError, TypeError):
        return None
    try:
        return read(data)
    except FormatError:
        return None


def _note_leaf(note):
    """(parsed note, its digest leaf), or None for a note that doesn't parse
    or whose signature isn't 64 bytes."""
    try:
        data, sig = bytes.fromhex(note["hex"]), bytes.fromhex(note["signature"])
    except (ValueError, KeyError, TypeError):
        return None
    try:
        n = codec.parse_note(data)
    except FormatError:
        return None
    if len(sig) != 64:
        return None
    return n, digest.leaf_hash(n["checkpointHash"], H(data + sig))


def _entry_leaf(e):
    try:
        return statements.entry_leaf(bytes.fromhex(e["checkpointHash"]), bytes.fromhex(e["noteDigest"]))
    except digest.DigestRefusal:
        return None


def _ties(envelope, bundle, given, result):
    """Each tie as {leaf, noteId, streamId, day, checkpoint}, in the bundle's
    note order (Full) or the summary's entry order (shape)."""
    ties = []
    if envelope["form"] == "full":
        for note, out in zip(bundle.get("notes") or [], result["notes"]):
            got = _note_leaf(note) if out["verdict"] in ("witnessed", "unverified") else None
            if got:
                n, leaf = got
                ties.append({"leaf": leaf, "noteId": codec.uuid_text(n["noteId"]),
                             "streamId": codec.uuid_text(n["streamId"]), "day": n["serverTime"] // DAY,
                             "checkpoint": out["verdict"]})
        return ties
    day = _decoded(given["day"], statements.read_day)
    if day is None:
        return ties
    valid = (result["statements"] or {}).get("day") == "valid"
    for e, reading in verify.entry_readings(bundle, day, valid):
        leaf = _entry_leaf(e) if reading in ("witnessed", "unverified") else None
        if leaf:
            ties.append({"leaf": leaf, "noteId": e["noteId"], "streamId": e["streamId"], "day": e["day"],
                         "checkpoint": reading})
    return ties


def _owed(envelope, given, result, ties):
    """{day: [tie]}: the tying notes a valid countersignature lists (Full), or
    every tying entry of a valid day summary (shape), by day."""
    readings = result["statements"] or {}
    if envelope["form"] == "full":
        if readings.get("countersign") != "valid":
            return {}
        cs = _decoded(given["countersign"], statements.read_countersign)
        listed = {(s["streamId"], n) for s in cs["streams"] for n in s["noteIds"]}
        owing = [t for t in ties if (t["streamId"], t["noteId"]) in listed]
    else:
        owing = ties if readings.get("day") == "valid" else []
    out = {}
    for t in owing:
        out.setdefault(t["day"], []).append(t)
    return out


def _day(line, ties, owed):
    """A day with a stamp line: its reading, and on `stamped` its block and notes."""
    def refused(code):
        return {"reading": code, "blockTime": None, "blockHash": None, "notes": []}

    roots = []
    for p in line["paths"]:  # 1. each path, as §8 The daily digest checks it
        try:
            roots.append(digest.path(line["day"], line["leafCount"], bytes.fromhex(p["leaf"]),
                                     bytes.fromhex(p["path"]))[1])
        except digest.DigestRefusal:
            return refused("pathMalformed")
    by_leaf = {}
    for t in ties:
        by_leaf.setdefault(t["leaf"], t)
    named = [by_leaf.get(bytes.fromhex(p["leaf"])) for p in line["paths"]]
    if any(t is None for t in named):  # 2. each leaf names a tying note or entry
        return refused("unmatched")
    if any(t["day"] != line["day"] for t in named):  # 3. on the line's day
        return refused("offDay")
    leaves = {bytes.fromhex(p["leaf"]) for p in line["paths"]}
    if any(t["leaf"] not in leaves for t in owed):  # 4. a path for everything owed
        return refused("uncovered")
    block = None
    for root in dict.fromkeys(roots):  # 5. each distinct root, in path order
        try:
            block = digest.stamp(root, bytes.fromhex(line["proof"]), bytes.fromhex(line["header"]))
        except digest.DigestRefusal as e:
            return refused(e.code)
    return {"reading": "stamped", "blockTime": block["blockTime"], "blockHash": block["blockHash"],
            "notes": [{"noteId": t["noteId"], "checkpoint": t["checkpoint"]} for t in named]}


def check(envelope, bundle, given, result):
    """The stamp check over a read envelope, its first record's bundle, the
    statements given and verify's result for them: [{day, reading, blockTime,
    blockHash, notes}], days ascending."""
    ties = _ties(envelope, bundle, given, result)
    owed = _owed(envelope, given, result, ties)
    lines = {v["day"]: v for v in envelope["lines"] if v["type"] == "stamp"}
    out = []
    for day in sorted(set(owed) | set(lines)):
        if day in lines:
            out.append(dict({"day": day}, **_day(lines[day], ties, owed.get(day, []))))
        else:
            out.append({"day": day, "reading": "pending", "blockTime": None, "blockHash": None, "notes": []})
    return out


# --- the writer's helper ---------------------------------------------------------

def _holds(bundle, stream_id, idx, checkpoint_hash):
    """Whether the record holds a checkpoint at `streamId` and `idx` stored under `checkpointHash`."""
    for st in bundle["streams"]:
        if not verify._same_uuid(st["streamId"], stream_id):
            continue
        for cp in st["checkpoints"]:
            if cp.get("idx") == idx and cp.get("hash") == checkpoint_hash:
                return True
    return False


def line(envelope, digest_):
    """The stamp line's values an envelope keeps for `digest_` ({day,
    leafCount, proof, header, paths}, bytes as hex): only the paths whose leaf
    its own record yields in that day's digest (a Full note's or a day-summary
    entry's dated that day) and whose checkpoint it holds, ascending by leaf;
    None when none is left."""
    bundle, given = bundle_of(envelope)
    yields = set()
    if envelope["form"] == "full":
        for note in bundle["notes"]:
            got = _note_leaf(note)
            # A note yields a leaf only in its own day's digest (§8 The daily digest: offDay).
            if got and got[0]["serverTime"] // DAY == digest_["day"] and _holds(bundle, codec.uuid_text(got[0]["streamId"]), got[0]["idx"],
                              got[0]["checkpointHash"].hex()):
                yields.add(got[1])
    else:
        day = _decoded(given["day"], statements.read_day)
        for e in (day["entries"] if day else []):
            leaf = _entry_leaf(e)
            if leaf and e["day"] == digest_["day"] and _holds(bundle, e["streamId"], e["idx"], e["checkpointHash"]):
                yields.add(leaf)
    paths = sorted((p for p in digest_["paths"] if bytes.fromhex(p["leaf"]) in yields),
                   key=lambda p: bytes.fromhex(p["leaf"]))
    if not paths:
        return None
    def hexed(v):
        return bytes.fromhex(v).hex()

    return {"day": digest_["day"], "leafCount": digest_["leafCount"], "proof": hexed(digest_["proof"]),
            "header": hexed(digest_["header"]),
            "paths": [{"leaf": hexed(p["leaf"]), "path": hexed(p["path"])} for p in paths]}
