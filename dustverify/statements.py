"""The server's statements (the spec, §9.3 Server statements): the
countersignature and the day summary, and a day-summary entry's digest leaf.

A statement's object is the corpus's: UUIDs as lowercase text, `keyId`,
tags and hashes as lowercase hex, a day entry's `flags` as `live` (bit 0) and
`attested` (bit 1), and `noteDigest` for H(note ‖ signature). A statement
decodes whole or not at all: every read refusal is a FormatError with the
codec's code, and each canonical check §9.3 lists is `invalidValue`.
"""

from . import codec, digest
from .codec import FormatError, Reader

COUNTERSIGN = b"dust.countersign"
DAY = b"dust.day"


def _tag(r, family):
    """Its own tag reads on; another version of it is unsupportedVersion; any
    other tag is invalidValue (a witness note's reader would say unknownDomain)."""
    domain = r.str_bytes()
    if domain == family + b".v0":
        return
    raise FormatError("unsupportedVersion" if codec.other_version(domain, family) else "invalidValue")


def _ascending(values):
    return all(a < b for a, b in zip(values, values[1:]))


def _invalid(condition):
    if condition:
        raise FormatError("invalidValue")


def _ext_out(ext):
    """`ext` kept only when it holds an entry; v0 writes none."""
    return {"ext": [{"tag": t, "hex": v.hex()} for t, v in ext]} if ext else {}


def _ext_in(obj):
    return codec.ext_encode([(e["tag"], bytes.fromhex(e["hex"])) for e in obj.get("ext", [])])


# --- the countersignature -----------------------------------------------------

def read_countersign(data):
    r = Reader(data)
    _tag(r, COUNTERSIGN)
    key_id, envelope_id, record_id, acct_tag = r.fixed(8), r.fixed(16), r.fixed(16), r.fixed(32)
    server_time, bound_time = r.varint(), r.varint()
    streams = []
    for _ in range(r.varint()):
        stream_id = r.fixed(16)
        streams.append((stream_id, [r.fixed(16) for _ in range(r.varint())]))
    chain = [(r.fixed(16), r.fixed(32)) for _ in range(r.varint())]
    ext = r.ext()
    r.end()
    # Read whole first; then the rules.
    _invalid(not _ascending([s for s, _ in streams]))
    _invalid(any(not notes or not _ascending(notes) for _, notes in streams))
    _invalid(bound_time > server_time)
    _invalid(not _ascending([c for c, _ in chain]) or any(c == record_id for c, _ in chain))
    return dict({"keyId": key_id.hex(), "envelopeId": codec.uuid_text(envelope_id),
                 "recordId": codec.uuid_text(record_id), "acctTag": acct_tag.hex(),
                 "serverTime": server_time, "boundTime": bound_time,
                 "streams": [{"streamId": codec.uuid_text(s), "noteIds": [codec.uuid_text(n) for n in notes]}
                             for s, notes in streams],
                 "chainTags": [{"recordId": codec.uuid_text(c), "acctTag": t.hex()} for c, t in chain]},
                **_ext_out(ext))


def write_countersign(s):
    try:
        return (codec.str_("dust.countersign.v0") + bytes.fromhex(s["keyId"]) + codec.uuid_bytes(s["envelopeId"])
                + codec.uuid_bytes(s["recordId"]) + bytes.fromhex(s["acctTag"]) + codec.varint(s["serverTime"])
                + codec.varint(s["boundTime"]) + codec.varint(len(s["streams"]))
                + b"".join(codec.uuid_bytes(x["streamId"]) + codec.varint(len(x["noteIds"]))
                           + b"".join(codec.uuid_bytes(n) for n in x["noteIds"]) for x in s["streams"])
                + codec.varint(len(s["chainTags"]))
                + b"".join(codec.uuid_bytes(c["recordId"]) + bytes.fromhex(c["acctTag"]) for c in s["chainTags"])
                + _ext_in(s))
    except (KeyError, ValueError, TypeError, AttributeError):
        raise FormatError("invalidValue")


# --- the day summary ------------------------------------------------------------

def _entry(r):
    """One day-summary entry. A `flags` bit above bit 1 is invalidValue as the
    entry is read, so it decides before anything later in the bytes."""
    note_id, stream_id, idx, checkpoint_hash, day, flags = (r.fixed(16), r.fixed(16), r.varint(), r.fixed(32),
                                                            r.varint(), r.byte())
    _invalid(flags & ~0x03)
    return note_id, stream_id, idx, checkpoint_hash, day, flags, r.fixed(32)


def read_day(data):
    r = Reader(data)
    _tag(r, DAY)
    key_id, envelope_id, record_id = r.fixed(8), r.fixed(16), r.fixed(16)
    streams = [(r.fixed(16), r.fixed(32), r.str_(), r.str_()) for _ in range(r.varint())]
    entries = [_entry(r) for _ in range(r.varint())]
    ext = r.ext()
    r.end()
    # Read whole first; then the canonical checks.
    listed = [s[0] for s in streams]
    _invalid(not _ascending(listed))
    _invalid(not _ascending([e[0] for e in entries]))
    named = set(listed)
    _invalid(any(e[1] not in named or e[2] < 1 for e in entries))
    return dict({"keyId": key_id.hex(), "envelopeId": codec.uuid_text(envelope_id),
                 "recordId": codec.uuid_text(record_id),
                 "streams": [{"streamId": codec.uuid_text(s), "genesisHash": g.hex(), "platform": p, "device": d}
                             for s, g, p, d in streams],
                 "entries": [{"noteId": codec.uuid_text(n), "streamId": codec.uuid_text(s), "idx": idx,
                              "checkpointHash": h.hex(), "day": day, "live": bool(flags & 1),
                              "attested": bool(flags & 2), "noteDigest": nd.hex()}
                             for n, s, idx, h, day, flags, nd in entries]},
                **_ext_out(ext))


def write_day(s):
    try:
        return (codec.str_("dust.day.v0") + bytes.fromhex(s["keyId"]) + codec.uuid_bytes(s["envelopeId"])
                + codec.uuid_bytes(s["recordId"]) + codec.varint(len(s["streams"]))
                + b"".join(codec.uuid_bytes(x["streamId"]) + bytes.fromhex(x["genesisHash"])
                           + codec.str_(x["platform"]) + codec.str_(x["device"]) for x in s["streams"])
                + codec.varint(len(s["entries"]))
                + b"".join(codec.uuid_bytes(e["noteId"]) + codec.uuid_bytes(e["streamId"]) + codec.varint(e["idx"])
                           + bytes.fromhex(e["checkpointHash"]) + codec.varint(e["day"])
                           + bytes([int(e["live"]) | int(e["attested"]) << 1]) + bytes.fromhex(e["noteDigest"])
                           for e in s["entries"])
                + _ext_in(s))
    except (KeyError, ValueError, TypeError, AttributeError):
        raise FormatError("invalidValue")


# --- an entry's leaf --------------------------------------------------------------

def entry_leaf(checkpoint_hash, note_digest):
    """The digest leaf an entry carries without its note. It takes no day: the
    off-day check an entry meets under another day's digest has no op here."""
    if len(checkpoint_hash) != 32 or len(note_digest) != 32:
        raise digest.DigestRefusal("noteMalformed")
    return digest.leaf_hash(checkpoint_hash, note_digest)
