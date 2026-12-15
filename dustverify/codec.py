"""Canonical encoding, hashing and the format's objects (the spec).

Every reader raises FormatError with a short code: the spec's where it names
one (Appendix E.1 Primitives), otherwise the corpus's.
"""

import hashlib
import struct
import uuid as _uuid

MAX_INT = 2**53  # varint values are n < 2^53


class FormatError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def H(data):
    return hashlib.sha256(data).digest()


# --- primitives ---------------------------------------------------------------

def varint(n):
    if not isinstance(n, int) or isinstance(n, bool) or n < 0 or n >= MAX_INT:
        raise FormatError("varintOutOfRange")
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def utf16_units(s):
    """A Python str as UTF-16 code units; lone surrogates stay lone units."""
    raw = s.encode("utf-16-le", "surrogatepass")
    return list(struct.unpack("<%dH" % (len(raw) // 2), raw))


def from_utf16(units):
    raw = struct.pack("<%dH" % len(units), *units)
    return raw.decode("utf-16-le", "surrogatepass")


def utf16_len(s):
    return len(utf16_units(s))


def utf8(s):
    """UTF-8 of a UTF-16 string, each unpaired surrogate replaced by U+FFFD."""
    units = utf16_units(s)
    out = []
    i = 0
    while i < len(units):
        u = units[i]
        if 0xD800 <= u <= 0xDBFF and i + 1 < len(units) and 0xDC00 <= units[i + 1] <= 0xDFFF:
            out.append(chr(0x10000 + ((u - 0xD800) << 10) + (units[i + 1] - 0xDC00)))
            i += 2
            continue
        out.append("\ufffd" if 0xD800 <= u <= 0xDFFF else chr(u))
        i += 1
    return "".join(out).encode("utf-8")


def bytes_(x):
    return varint(len(x)) + x


def str_(s):
    return bytes_(utf8(s))


def uuid_bytes(u):
    return _uuid.UUID(u).bytes


def uuid_text(b):
    return str(_uuid.UUID(bytes=bytes(b)))


def utf16_len_of_utf8(b):
    """UTF-16 length of stored UTF-8 bytes, decoded as WHATWG's UTF-8 decode
    without BOM handling (the spec, Appendix E.2 Text and units): a leading
    U+FEFF stays one unit, and each maximal ill-formed subpart becomes one
    U+FFFD. Python's "utf-8" codec keeps the BOM (only "utf-8-sig" strips it)
    and its "replace" handler substitutes per maximal subpart, which
    tests/test_utf16.py pins against the spec's examples."""
    return utf16_len(bytes(b).decode("utf-8", "replace"))


class Reader:
    def __init__(self, data):
        self.data = bytes(data)
        self.pos = 0

    def at_end(self):
        return self.pos >= len(self.data)

    def take(self, n):
        if self.pos + n > len(self.data):
            raise FormatError("truncated")
        out = self.data[self.pos:self.pos + n]
        self.pos += n
        return out

    def byte(self):
        return self.take(1)[0]

    def varint(self):
        n = 0
        shift = 0
        groups = 0
        while True:
            if self.pos >= len(self.data):
                raise FormatError("truncated")
            b = self.data[self.pos]
            self.pos += 1
            groups += 1
            if groups > 8:
                raise FormatError("varintOutOfRange")
            n |= (b & 0x7F) << shift
            shift += 7
            if not b & 0x80:
                if b == 0 and groups > 1:
                    raise FormatError("nonMinimalVarint")
                if n >= MAX_INT:
                    raise FormatError("varintOutOfRange")
                return n

    def bytes_(self):
        return self.take(self.varint())

    def str_bytes(self):
        return self.bytes_()

    def str_(self):
        """A stored str as text. Invalid UTF-8 can't come from an encoder, so
        it decodes with U+FFFD."""
        return self.bytes_().decode("utf-8", "replace")

    def fixed(self, n):
        return self.take(n)

    def ext(self):
        count = self.varint()
        entries = []
        last = None
        for _ in range(count):
            tag = self.varint()
            value = self.bytes_()
            if last is not None:
                if tag == last:
                    raise FormatError("duplicateExtTag")
                if tag < last:
                    raise FormatError("extTagsNotAscending")
            last = tag
            entries.append((tag, value))
        return entries

    def end(self):
        if not self.at_end():
            raise FormatError("trailingBytes")


def read_varint(data):
    r = Reader(data)
    n = r.varint()
    r.end()
    return n


def ext_encode(entries):
    """entries: [(tag, valueBytes)], written in ascending tag order."""
    entries = sorted(entries, key=lambda e: e[0])
    for a, b in zip(entries, entries[1:]):
        if a[0] == b[0]:
            raise FormatError("duplicateExtTag")
    return varint(len(entries)) + b"".join(varint(t) + bytes_(v) for t, v in entries)


def read_ext(data):
    r = Reader(data)
    e = r.ext()
    r.end()
    return e


# --- ext values ---------------------------------------------------------------

EXT_FROM, EXT_SOURCE, EXT_INHERIT, EXT_VERSION, EXT_REDACT, EXT_LABELS, EXT_COPYOF, EXT_ATTEST, EXT_DEVICE = range(1, 10)


def enc_from(v):
    return uuid_bytes(v["recordId"]) + uuid_bytes(v["streamId"]) + varint(v["seq"]) + varint(v["len"])


def dec_from(b):
    r = Reader(b)
    v = {"recordId": uuid_text(r.fixed(16)), "streamId": uuid_text(r.fixed(16)), "seq": r.varint(), "len": r.varint()}
    r.end()
    return v


def enc_source(v):
    return (uuid_bytes(v["recordId"]) + uuid_bytes(v["streamId"]) + varint(v["seq"])
            + varint(v["pos"]) + varint(v["len"]))


def enc_inherit(segs):
    return varint(len(segs)) + b"".join(varint(s["len"]) + str_(s["kind"]) + varint(s["day"]) for s in segs)


def dec_inherit(b):
    r = Reader(b)
    segs = [{"len": r.varint(), "kind": r.str_(), "day": r.varint()} for _ in range(r.varint())]
    r.end()
    return segs


def enc_version(v):
    return varint(v["createdAt"]) + str_(v["tier"])


def enc_redact(v):
    targets = v["targets"]
    return (varint(len(targets))
            + b"".join(uuid_bytes(t["streamId"]) + varint(t["seq"]) + varint(t["tokenFrom"]) + varint(t["tokenTo"])
                       for t in targets)
            + varint(v["utf16Length"]) + varint(v["words"]))


def dec_redact(b):
    r = Reader(b)
    targets = []
    for _ in range(r.varint()):
        targets.append({"streamId": uuid_text(r.fixed(16)), "seq": r.varint(),
                        "tokenFrom": r.varint(), "tokenTo": r.varint()})
    v = {"targets": targets, "utf16Length": r.varint(), "words": r.varint()}
    r.end()
    return v


def dec_copyof(b):
    """Tag 7's `fixed16 recordId`; readable means exactly those 16 bytes."""
    r = Reader(b)
    v = uuid_text(r.fixed(16))
    r.end()
    return v


def enc_labels(v):
    return uuid_bytes(v["streamId"]) + varint(v["seq"])


def dec_device(b):
    """Tag 9's `str label`. Readable means exactly one `str`; its bytes aren't
    checked as UTF-8 (§3.2 Stream genesis), so they decode with U+FFFD for show."""
    r = Reader(b)
    label = r.str_bytes()
    r.end()
    return label.decode("utf-8", "replace")


def dec_attest(b):
    """Tag 8's `str appId ‖ str environment` as (appId, environment) bytes, or
    None when it isn't exactly two strs (or is absent). The bytes aren't
    checked as UTF-8 (§4.4 The App Attest tag)."""
    if b is None:
        return None
    r = Reader(b)
    try:
        app_id, environment = r.str_bytes(), r.str_bytes()
        r.end()
    except FormatError:
        return None
    return app_id, environment


def enc_ext_spec(ext):
    """The corpus's named ext object to (tag, bytes) entries."""
    entries = []
    for name, value in (ext or {}).items():
        if name == "from":
            entries.append((EXT_FROM, enc_from(value)))
        elif name == "source":
            entries.append((EXT_SOURCE, enc_source(value)))
        elif name == "inherit":
            entries.append((EXT_INHERIT, enc_inherit(value)))
        elif name == "version":
            entries.append((EXT_VERSION, enc_version(value)))
        elif name == "redact":
            entries.append((EXT_REDACT, enc_redact(value)))
        elif name == "labels":
            entries.append((EXT_LABELS, enc_labels(value)))
        elif name == "copyOf":
            entries.append((EXT_COPYOF, uuid_bytes(value)))
        elif name == "attest":
            entries.append((EXT_ATTEST, bytes.fromhex(value)))
        elif name == "device":
            entries.append((EXT_DEVICE, str_(value)))
        elif name == "unknown":
            entries.extend((u["tag"], bytes.fromhex(u["hex"])) for u in value)
        else:
            raise ValueError("unknown ext name in corpus: %s" % name)
    return ext_encode(entries)


# --- tokens and seals ---------------------------------------------------------

SPACE = {0x09, 0x0A, 0x0D, 0x20}


def tokenize(b):
    b = bytes(b)
    tokens = []
    i = 0
    n = len(b)
    while i < n:
        c = b[i]
        if c in SPACE:
            j = i
            while j < n and b[j] in SPACE:
                j += 1
            tokens.append(b[i:j])
            i = j
        elif c < 0x80:
            j = i
            while j < n and b[j] < 0x80 and b[j] not in SPACE:
                j += 1
            for k in range(i, j, 64):
                tokens.append(b[k:min(k + 64, j)])
            i = j
        else:
            if 0xC0 <= c <= 0xDF:
                width = 2
            elif 0xE0 <= c <= 0xEF:
                width = 3
            elif 0xF0 <= c <= 0xF7:
                width = 4
            else:
                width = 1
            tokens.append(b[i:min(i + width, n)])
            i = min(i + width, n)
    return tokens


def tsalt(salt, i):
    return H(str_("dust.tsalt.v0") + salt + varint(i))


def leaf(ts, token):
    return H(str_("dust.leaf.v0") + ts + bytes_(token))


def seal_of_leaves(leaves):
    return H(str_("dust.seal.v0") + varint(len(leaves)) + b"".join(leaves))


EMPTY_SEAL = seal_of_leaves([])


def seal_parts(salt, words_utf8):
    tokens = tokenize(words_utf8)
    salts = [tsalt(salt, i) for i in range(len(tokens))]
    leaves = [leaf(s, t) for s, t in zip(salts, tokens)]
    return tokens, salts, leaves, seal_of_leaves(leaves)


def seal_words(salt, words_utf8):
    if not words_utf8:
        return EMPTY_SEAL
    return seal_parts(salt, words_utf8)[3]


# --- receipts -----------------------------------------------------------------

class Receipt:
    __slots__ = ("seq", "t", "kind", "pos", "del_", "insLen", "seal", "ext", "raw")


def encode_receipt(seq, t, kind, pos, del_, ins_len, seal, ext_bytes):
    return (varint(seq) + varint(t) + str_(kind) + varint(pos) + varint(del_) + varint(ins_len)
            + seal + ext_bytes)


def parse_receipt(data):
    r = Reader(data)
    rc = Receipt()
    rc.seq = r.varint()
    rc.t = r.varint()
    rc.kind = r.str_()
    rc.pos = r.varint()
    rc.del_ = r.varint()
    rc.insLen = r.varint()
    rc.seal = r.fixed(32)
    rc.ext = r.ext()
    r.end()
    rc.raw = bytes(data)
    return rc


def ext_value(entries, tag):
    for t, v in entries:
        if t == tag:
            return v
    return None


def receipt_hash(blind, receipt_bytes):
    return H(str_("dust.receipt.v0") + bytes_(blind) + receipt_bytes)


# --- genesis ------------------------------------------------------------------

def encode_genesis(g, domain="dust.stream.v0"):
    return (str_(domain) + uuid_bytes(g["recordId"]) + uuid_bytes(g["streamId"]) + uuid_bytes(g["recorderId"])
            + str_(g["platform"]) + str_(g["start"]) + varint(g["t"]) + enc_ext_spec(g.get("ext")))


class Genesis:
    __slots__ = ("recordId", "streamId", "recorderId", "platform", "start", "t", "ext")


def genesis_domain(data):
    """The genesis's domain tag, or None when even that can't be read."""
    try:
        return Reader(data).str_bytes()
    except FormatError:
        return None


def parse_genesis(data):
    r = Reader(data)
    if r.str_bytes() != b"dust.stream.v0":
        raise FormatError("unsupportedVersion")
    g = Genesis()
    g.recordId = r.fixed(16)
    g.streamId = r.fixed(16)
    g.recorderId = r.fixed(16)
    g.platform = r.str_()
    g.start = r.str_()
    g.t = r.varint()
    g.ext = r.ext()
    r.end()
    return g


def other_version(domain, family):
    """True for `<family>.v<N>`, N a decimal with no leading zero other than 0
    itself: "another version of its own" (§5.4.1 Step 1). `.v00` and
    `.v01` are no version at all."""
    if domain is None or not domain.startswith(family + b".v"):
        return False
    rest = domain[len(family) + 2:]
    return rest.isdigit() and rest[:1] != b"0"


# --- checkpoints --------------------------------------------------------------

def minute_commit(minute, blind):
    return H(str_("dust.minute.v0") + blind + varint(minute))


def checkpoint_hash_input(stream_id, idx, prev, mcommit, first_seq, last_seq, len_after, receipt_hashes):
    return (str_("dust.checkpoint.v0") + stream_id + varint(idx) + prev + mcommit
            + varint(first_seq) + varint(last_seq) + varint(len_after)
            + varint(len(receipt_hashes)) + b"".join(receipt_hashes))


def encode_body(prev, minute, blind, len_after, receipts):
    """receipts: [(blind, receiptBytes)]"""
    return (varint(0) + prev + varint(minute) + blind + varint(len_after) + varint(len(receipts))
            + b"".join(bytes_(b) + bytes_(rc) for b, rc in receipts))


def parse_body(data):
    r = Reader(data)
    if r.varint() != 0:
        raise FormatError("unsupportedVersion")
    prev = r.fixed(32)
    minute = r.varint()
    blind = r.fixed(16)
    len_after = r.varint()
    receipts = [(r.bytes_(), r.bytes_()) for _ in range(r.varint())]
    r.end()
    return {"prev": prev, "minute": minute, "minuteBlind": blind, "lenAfter": len_after, "receipts": receipts}


# --- openings -----------------------------------------------------------------
# Parsed forms:
#   ("none",)
#   ("full", salt, wordsUtf8)
#   ("partial", [("run", k, utf16Len, [leaf...]) | ("kept", tsalt, tokenBytes)])
#   ("redacted",)

def read_opening(r):
    form = r.byte()
    if form == 0x00:
        return ("none",)
    if form == 0x01:
        return ("full", r.fixed(16), r.str_bytes())
    if form == 0x02:
        n = r.varint()
        if n < 1:
            raise FormatError("emptyPartialOpening")
        segs = []
        for _ in range(n):
            kind = r.byte()
            if kind == 0x00:
                k = r.varint()
                if k < 1:
                    raise FormatError("emptyRedactedRun")
                ln = r.varint()
                segs.append(("run", k, ln, [r.fixed(32) for _ in range(k)]))
            elif kind == 0x01:
                segs.append(("kept", r.fixed(32), r.bytes_()))
            else:
                raise FormatError("unknownSegment")
        return ("partial", segs)
    if form == 0x03:
        return ("redacted",)
    raise FormatError("unknownOpeningForm")


def parse_openings_blob(data):
    r = Reader(data)
    out = []
    while not r.at_end():
        out.append(read_opening(r))
    return out


def parse_opening(data):
    r = Reader(data)
    o = read_opening(r)
    r.end()
    return o


def encode_opening(o):
    form = o[0]
    if form == "none":
        return b"\x00"
    if form == "full":
        return b"\x01" + o[1] + bytes_(o[2])
    if form == "redacted":
        return b"\x03"
    segs = o[1]
    out = b"\x02" + varint(len(segs))
    for s in segs:
        if s[0] == "run":
            out += b"\x00" + varint(s[1]) + varint(s[2]) + b"".join(s[3])
        else:
            out += b"\x01" + s[1] + bytes_(s[2])
    return out


def token_utf16_len(token):
    return utf16_len_of_utf8(token)


def opening_seal(o):
    """The seal an opening reproduces, or None for a full redaction."""
    form = o[0]
    if form == "none":
        return EMPTY_SEAL
    if form == "full":
        return seal_words(o[1], o[2])
    if form == "redacted":
        return None
    leaves = []
    for s in o[1]:
        if s[0] == "run":
            leaves.extend(s[3])
        else:
            leaves.append(leaf(s[1], s[2]))
    return seal_of_leaves(leaves)


def opening_utf16_len(o):
    form = o[0]
    if form == "none":
        return 0
    if form == "full":
        return utf16_len_of_utf8(o[2])
    if form == "redacted":
        return None
    return sum(s[2] if s[0] == "run" else token_utf16_len(s[2]) for s in o[1])


def redacted_runs(o):
    """The token ranges a partial opening redacts, each (from, to), in order."""
    out = []
    i = 0
    for s in o[1]:
        if s[0] == "run":
            out.append((i, i + s[1]))
            i += s[1]
        else:
            i += 1
    return out


def partial_from_tokens(entries):
    """entries: per token, ("kept", tsalt, token) or ("red", leaf, utf16Len);
    consecutive redacted tokens group into one run."""
    segs = []
    for e in entries:
        if e[0] == "kept":
            segs.append(("kept", e[1], e[2]))
        elif segs and segs[-1][0] == "run":
            _, k, ln, lv = segs[-1]
            segs[-1] = ("run", k + 1, ln + e[2], lv + [e[1]])
        else:
            segs.append(("run", 1, e[2], [e[1]]))
    return ("partial", segs)


def make_partial(salt, words_utf8, ranges):
    tokens, salts, leaves, _ = seal_parts(salt, words_utf8)
    red = set()
    for a, b in ranges:
        red.update(range(a, b))
    entries = []
    for i, tok in enumerate(tokens):
        if i in red:
            entries.append(("red", leaves[i], token_utf16_len(tok)))
        else:
            entries.append(("kept", salts[i], tok))
    return partial_from_tokens(entries)


def expand_tokens(o):
    """A full or partial opening as per-token entries; runs keep their length
    on the run, not the token: ("kept", tsalt, token) or ("red", leaf, runId)."""
    if o[0] == "full":
        tokens, salts, _, _ = seal_parts(o[1], o[2])
        return [("kept", s, t) for s, t in zip(salts, tokens)], {}
    out = []
    runs = {}
    for n, s in enumerate(o[1]):
        if s[0] == "run":
            runs[n] = s[2]
            out.extend(("red", lf, n) for lf in s[3])
        else:
            out.append(("kept", s[1], s[2]))
    return out, runs


def merge_openings(forms):
    """Per token, redacted winning. None when the forms can't describe one receipt."""
    if any(f[0] == "redacted" for f in forms):
        return ("redacted",)
    if any(f[0] == "none" for f in forms):
        # `0x00` holds no tokens to merge: it stands only beside itself.
        return forms[0] if all(f == forms[0] for f in forms) else None
    expanded = [expand_tokens(f) for f in forms]
    n = len(expanded[0][0])
    if any(len(e[0]) != n for e in expanded):
        return None

    def entry_leaf(e):
        return e[1] if e[0] == "red" else leaf(e[1], e[2])

    for i in range(n):
        lf = entry_leaf(expanded[0][0][i])
        if any(entry_leaf(e[0][i]) != lf for e in expanded[1:]):
            return None
    red = [any(e[0][i][0] == "red" for e in expanded) for i in range(n)]
    if not any(red):
        return forms[0]
    segs = []
    i = 0
    while i < n:
        if not red[i]:
            e = next(e[0][i] for e in expanded if e[0][i][0] == "kept")
            segs.append(("kept", e[1], e[2]))
            i += 1
            continue
        j = i
        while j < n and red[j]:
            j += 1
        # Every form computes the merged run's length: its own runs inside
        # [i, j) plus the text it still keeps there. Forms that disagree don't
        # merge, so no form wins by coming first. A form's run always lies
        # inside one merged run, since a token it redacts is redacted here.
        # A merged run that reaches 2^53 refuses too: no opening can hold that
        # length (§3.7 Merging openings).
        lengths = {_run_length(tokens, runs, i, j) for tokens, runs in expanded}
        if len(lengths) != 1 or next(iter(lengths)) >= MAX_INT:
            return None
        segs.append(("run", j - i, lengths.pop(), [entry_leaf(expanded[0][0][k]) for k in range(i, j)]))
        i = j
    return ("partial", segs)


def _run_length(tokens, runs, i, j):
    length = 0
    seen = set()
    for k in range(i, j):
        e = tokens[k]
        if e[0] == "red":
            if e[2] not in seen:
                seen.add(e[2])
                length += runs[e[2]]
        else:
            length += token_utf16_len(e[2])
    return length


# --- witness notes ------------------------------------------------------------

def key_id(public):
    return H(str_("dust.witness-key.v0") + public)[:8]


def account_tag(user_id, record_id):
    return H(str_("dust.account.v0") + user_id + record_id)


def encode_note(n, domain="dust.witness.v0"):
    return (str_(domain) + bytes.fromhex(n["keyId"]) + uuid_bytes(n["noteId"]) + bytes.fromhex(n["acctTag"])
            + uuid_bytes(n["recordId"]) + uuid_bytes(n["streamId"]) + varint(n["idx"])
            + bytes.fromhex(n["checkpointHash"]) + varint(n["serverTime"]) + enc_ext_spec(n.get("ext")))


def parse_note(data):
    r = Reader(data)
    domain = r.str_bytes()
    if domain != b"dust.witness.v0":
        raise FormatError("unsupportedVersion" if other_version(domain, b"dust.witness") else "unknownDomain")
    n = {"keyId": r.fixed(8), "noteId": r.fixed(16), "acctTag": r.fixed(32), "recordId": r.fixed(16),
         "streamId": r.fixed(16), "idx": r.varint(), "checkpointHash": r.fixed(32), "serverTime": r.varint(),
         "ext": r.ext()}
    r.end()
    return n

