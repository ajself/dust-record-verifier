"""Runs the corpus (spec/record.json) against this checker.

Each in-scope case is checked from its inputs; every other case is listed as
out of scope with the reason. Nothing in the corpus is changed.
"""

import json

from . import (carrier, codec, counts, digest, ed25519, envelope, link, outputs, replay, runs, shape, stamps, statements,
               timeline)
from .assemble import assemble
from .codec import FormatError
from .verify import bundle_from_rows, verify

# The recorder-class ops this checker doesn't run (the corpus guide's groups
# table), each with the section of the spec it tests.
OUT_OF_SCOPE = {
    ("encoding", "v5"): "recorder: id minting (Appendix A.1); a checker never derives an id",
    ("encoding", "derivedId"): "recorder: derived row and record ids (Appendix A.1); a checker never derives an id",
    ("coalesce", None): "recorder: coalescing edits into receipts (Appendix A.2)",
    ("checkpoint", "cut"): "recorder: the cut rule (Appendix A.3)",
    ("streams", "durable"): "recorder: durability of a referenced state (Appendix A.5)",
    ("streams", "trimmedDiff"): "recorder: the trimmed diff after a heal (Appendix A.6)",
    ("streams", "markTrust"): "recorder: whether a mark is trustworthy (Appendix A.4)",
    ("streams", "mark"): "recorder: a mark's encoding (Appendix A.4); marks never enter a bundle",
    ("body", "pending"): "recorder: pending receipts (§3.9); they never enter a bundle",
    ("body", "pendingRejects"): "recorder: pending receipts (§3.9); they never enter a bundle",
    ("carrier", "restore"): "recorder: restoring a backup (Appendix A.10)",
    ("redact", "plan"): "recorder: planning a redaction (Appendix A.9)",
    ("share", "write"): "recorder: writing a share from its own state (Appendix A.11)",
}


def _words(spec, key="words", units_key="utf16"):
    if units_key in spec:
        return codec.from_utf16(spec[units_key])
    return spec.get(key, "")


def _err(fn):
    try:
        fn()
    except FormatError as e:
        return e.code
    return "accepted"


def _receipt_bytes(r):
    """A corpus receipt spec to (receiptBytes, seal, insLen)."""
    words = r.get("words")
    if words is None and "insUtf16" in r:
        words = codec.from_utf16(r["insUtf16"])
    w8 = codec.utf8(words) if words else b""
    seal = codec.seal_words(bytes.fromhex(r["salt"]), w8) if w8 else codec.EMPTY_SEAL
    ins_len = r["insLen"] if "insLen" in r else (codec.utf16_len(words) if words else 0)
    ext = codec.enc_ext_spec(r.get("ext"))
    data = codec.encode_receipt(r["seq"], r["t"], r["kind"], r["pos"], r["del"], ins_len, seal, ext)
    return data, seal, ins_len


def _inherit_consistent(rc):
    v = codec.ext_value(rc.ext, codec.EXT_INHERIT)
    if v is None:
        return True
    total = sum(s["len"] for s in codec.dec_inherit(v))
    if rc.kind in ("moved", "forked"):
        return total == rc.insLen
    if rc.kind == "translated":
        return total == rc.del_
    return True


def _cmp(expected, actual):
    return expected == actual, json.dumps(expected, sort_keys=True), json.dumps(actual, sort_keys=True)


def _read(shape, expected, actual):
    """A checker output compared under the compatibility rule (outputs.py)."""
    return (outputs.match(shape, expected, actual), json.dumps(expected, sort_keys=True),
            json.dumps(actual, sort_keys=True))


# --- per-op checks: each returns (steps, ok, expected, actual) -----------------

def c_encoding(c):
    op = c["op"]
    if op == "varint":
        enc = codec.varint(c["value"]).hex()
        dec = codec.read_varint(bytes.fromhex(c["hex"]))
        return "1", *_cmp({"hex": c["hex"], "value": c["value"]}, {"hex": enc, "value": dec})
    if op == "varintRejects":
        return "1", *_cmp(c["error"], _err(lambda: codec.read_varint(bytes.fromhex(c["hex"]))))
    if op == "str":
        return "1", *_cmp(c["hex"], codec.str_(_words(c, "text")).hex())
    if op == "ext":
        enc = codec.ext_encode([(e["tag"], bytes.fromhex(e["hex"])) for e in c["entries"]]).hex()
        return "1", *_cmp(c["hex"], enc)
    if op == "extRejects":
        return "1", *_cmp(c["error"], _err(lambda: codec.read_ext(bytes.fromhex(c["hex"]))))
    if op == "extRoundTrip":
        entries = codec.read_ext(bytes.fromhex(c["hex"]))
        return "1", *_cmp({"tags": c["tags"], "hex": c["hex"]},
                          {"tags": [t for t, _ in entries], "hex": codec.ext_encode(entries).hex()})
    if op == "uuid":
        return "1", *_cmp(c["hex"], codec.uuid_bytes(c["uuid"]).hex())
    if op == "fixed":
        return "1", *_cmp(c["count"], len(bytes.fromhex(c["hex"])))
    if op == "attest":
        built = codec.str_(c["appId"]) + codec.str_(c["environment"])
        back = codec.dec_attest(bytes.fromhex(c["hex"]))
        read = [x.decode("utf-8", "replace") for x in back] if back else [None, None]
        return "1", *_cmp({"hex": c["hex"], "appId": c["appId"], "environment": c["environment"]},
                          {"hex": built.hex(), "appId": read[0], "environment": read[1]})
    raise KeyError(op)


def c_tokenize(c):
    data = bytes.fromhex(c["utf8"]) if "utf8" in c else codec.utf8(c["text"])
    return "3", *_cmp(c["tokens"], [t.hex() for t in codec.tokenize(data)])


def c_seal(c):
    if c["op"] == "emptySeal":
        return "3", *_cmp(c["seal"], codec.EMPTY_SEAL.hex())
    _, salts, leaves, seal = codec.seal_parts(bytes.fromhex(c["salt"]), codec.utf8(c["words"]))
    return "3", *_cmp({"tokenSalts": c["tokenSalts"], "leaves": c["leaves"], "seal": c["seal"]},
                      {"tokenSalts": [s.hex() for s in salts], "leaves": [x.hex() for x in leaves],
                       "seal": seal.hex()})


def c_receipt(c):
    data = _receipt_bytes(c["receipt"])[0]
    blind = bytes.fromhex(c["blind"])
    rc = codec.parse_receipt(data)
    actual = {"hex": data.hex(), "hash": codec.receipt_hash(blind, data).hex(),
              "seal": rc.seal.hex(), "insLen": rc.insLen, "inheritConsistent": _inherit_consistent(rc),
              "blindLength": 16 if rc.seal == codec.EMPTY_SEAL else 0}
    expected = {"hex": c["hex"], "hash": c["hash"], "seal": c["seal"], "insLen": c["insLen"],
                "inheritConsistent": c["inheritConsistent"], "blindLength": len(blind)}
    return "2", *_cmp(expected, actual)


def _opening_from_spec(o):
    form = o["form"] if isinstance(o, dict) and "form" in o else "partial"
    if form == "none":
        return ("none",)
    if form == "redacted":
        return ("redacted",)
    salt = bytes.fromhex(o["salt"])
    w8 = codec.utf8(o["words"])
    if form == "full":
        return ("full", salt, w8)
    partial = codec.make_partial(salt, w8, o["redactTokens"])
    if "runLengths" in o:  # a run's stored length as written, in run order
        lengths = iter(o["runLengths"])
        partial = ("partial", [("run", sg[1], next(lengths), sg[3]) if sg[0] == "run" else sg for sg in partial[1]])
    return partial


def c_openings(c):
    if c["op"] == "opening":
        built = codec.encode_opening(_opening_from_spec(c["opening"])).hex()
        parsed = codec.parse_opening(bytes.fromhex(c["hex"]))
        seal = codec.opening_seal(parsed)
        actual = {"hex": built, "seal": seal.hex() if seal else None,
                  "sealMatches": None if seal is None else seal.hex() == c["receiptSeal"]}
        return "3", *_cmp({"hex": c["hex"], "seal": c["seal"], "sealMatches": c["sealMatches"]}, actual)
    base = {"salt": c["salt"], "words": c["words"]}
    forms = []
    for f in c["forms"]:
        if f == "redacted":
            forms.append(("redacted",))
        elif isinstance(f, dict):
            forms.append(_opening_from_spec(dict(f, form="partial")))
        elif f == []:
            forms.append(_opening_from_spec(dict(base, form="full")))
        else:
            forms.append(_opening_from_spec(dict(base, form="partial", redactTokens=f)))
    merged = codec.merge_openings(forms)
    if c.get("refused"):
        return "3", *_cmp({"refused": True}, {"refused": merged is None})
    seal = codec.opening_seal(merged) if merged else None
    actual = {"hex": codec.encode_opening(merged).hex() if merged else None,
              "seal": seal.hex() if seal else None}
    return "3", *_cmp({"hex": c["hex"], "seal": c["seal"]}, actual)


def c_notes(c):
    op = c["op"]
    if op == "keyId":
        return "4", *_cmp(c["keyId"], codec.key_id(bytes.fromhex(c["publicKey"])).hex())
    if op == "accountTag":
        return "4", *_cmp(c["hex"], codec.account_tag(codec.uuid_bytes(c["userId"]),
                                                      codec.uuid_bytes(c["recordId"])).hex())
    if op == "note":
        built = codec.encode_note(c["note"]).hex()
        n = codec.parse_note(bytes.fromhex(c["hex"]))
        back = {"keyId": n["keyId"].hex(), "noteId": codec.uuid_text(n["noteId"]), "acctTag": n["acctTag"].hex(),
                "recordId": codec.uuid_text(n["recordId"]), "streamId": codec.uuid_text(n["streamId"]),
                "idx": n["idx"], "checkpointHash": n["checkpointHash"].hex(), "serverTime": n["serverTime"]}
        want = {k: v for k, v in c["note"].items() if k != "ext"}
        return "4", *_cmp({"hex": c["hex"], "parsed": want}, {"hex": built, "parsed": back})
    if op == "signature":
        ok = ed25519.verify(bytes.fromhex(c["publicKey"]), bytes.fromhex(c["message"]),
                            bytes.fromhex(c["signature"]))
        return "4", *_cmp(c["valid"], ok)
    raise KeyError(op)


def _verify_case(c):
    out = verify(c["bundle"], c.get("keys") or [], c.get("viewerUserId"), c.get("ledger"))
    return "1-6", *_read(outputs.VERIFY, c["expected"], out)


def c_checkpoint(c):
    op = c["op"]
    if op == "minuteCommit":
        return "2", *_cmp(c["hex"], codec.minute_commit(c["minute"], bytes.fromhex(c["minuteBlind"])).hex())
    if op == "checkpoint":
        hi = codec.checkpoint_hash_input(codec.uuid_bytes(c["streamId"]), c["idx"], bytes.fromhex(c["prev"]),
                                         codec.minute_commit(c["minute"], bytes.fromhex(c["minuteBlind"])),
                                         c["firstSeq"], c["lastSeq"], c["lenAfter"],
                                         [bytes.fromhex(h) for h in c["receiptHashes"]])
        return "2", *_cmp({"minuteCommit": c["minuteCommit"], "hashInput": c["hashInput"], "hash": c["hash"]},
                          {"minuteCommit": codec.minute_commit(c["minute"], bytes.fromhex(c["minuteBlind"])).hex(),
                           "hashInput": hi.hex(), "hash": codec.H(hi).hex()})
    if op == "chain":
        g = codec.encode_genesis(c["genesis"])
        prev = codec.H(g)
        sid = codec.uuid_bytes(c["genesis"]["streamId"])
        length = c["length"]
        out = []
        for i, cp in enumerate(c["checkpoints"], 1):
            hashes, seqs, minute = [], [], None
            for r in cp["receipts"]:
                data, _, ins_len = _receipt_bytes(r["receipt"])
                hashes.append(codec.receipt_hash(bytes.fromhex(r["blind"]), data))
                seqs.append(r["receipt"]["seq"])
                minute = r["receipt"]["t"] // 60
                length += ins_len - r["receipt"]["del"]
            mc = codec.minute_commit(minute, bytes.fromhex(cp["minuteBlind"]))
            hi = codec.checkpoint_hash_input(sid, i, prev, mc, seqs[0], seqs[-1], length, hashes)
            h = codec.H(hi)
            out.append({"firstSeq": seqs[0], "hash": h.hex(), "hashInput": hi.hex(), "idx": i, "lastSeq": seqs[-1],
                        "lenAfter": length, "minuteCommit": mc.hex(), "prev": prev.hex(),
                        "receiptHashes": [x.hex() for x in hashes]})
            prev = h
        return "2", *_cmp({"genesisHash": c["genesisHash"], "checkpoints": c["expected"]},
                          {"genesisHash": codec.H(g).hex(), "checkpoints": out})
    if op == "verify":
        return _verify_case(c)
    raise KeyError(op)


def c_streams(c):
    g = c["genesis"]
    built = codec.encode_genesis(g)
    parsed = codec.parse_genesis(bytes.fromhex(c["hex"]))
    back = {"recordId": codec.uuid_text(parsed.recordId), "streamId": codec.uuid_text(parsed.streamId),
            "recorderId": codec.uuid_text(parsed.recorderId), "platform": parsed.platform,
            "start": parsed.start, "t": parsed.t,
            "device": codec.dec_device(codec.ext_value(parsed.ext, codec.EXT_DEVICE))}
    want = {k: v for k, v in g.items() if k != "ext"}
    want["device"] = g["ext"]["device"]
    return "1-2", *_cmp({"hex": c["hex"], "hash": c["hash"], "parsed": want},
                        {"hex": built.hex(), "hash": codec.H(bytes.fromhex(c["hex"])).hex(), "parsed": back})


def _corrupt_body(hexbody, spec):
    b = bytes.fromhex(hexbody)
    if "truncate" in spec:
        b = b[:len(b) - spec["truncate"]]
    if "appendHex" in spec:
        b = b + bytes.fromhex(spec["appendHex"])
    if "layoutVersion" in spec:
        b = codec.varint(spec["layoutVersion"]) + b[1:]
    if "appendReceipts" in spec:
        # Appends `count` receipts after the body's last, seqs running on, each
        # inserting `insLen` units at 0 under the empty seal (and so a 16-byte
        # blind), at the last receipt's t; nothing else in the body changes.
        body = codec.parse_body(b)
        last = codec.parse_receipt(body["receipts"][-1][1])
        add = spec["appendReceipts"]
        extra = [(bytes(16), codec.encode_receipt(last.seq + 1 + i, last.t, "typed", 0, 0, add["insLen"],
                                                  codec.EMPTY_SEAL, codec.ext_encode([])))
                 for i in range(add["count"])]
        b = codec.encode_body(body["prev"], body["minute"], body["minuteBlind"], body["lenAfter"],
                              body["receipts"] + extra)
    if spec.get("dropLastReceipt"):
        body = codec.parse_body(b)
        b = codec.encode_body(body["prev"], body["minute"], body["minuteBlind"], body["lenAfter"],
                              body["receipts"][:-1])
    return b.hex()


def c_body(c):
    op = c["op"]
    if op == "body":
        body = c["body"]
        receipts = [(bytes.fromhex(r["blind"]), bytes.fromhex(r["hex"])) for r in body["receipts"]]
        enc = codec.encode_body(bytes.fromhex(body["prev"]), body["minute"], bytes.fromhex(body["minuteBlind"]),
                                body["lenAfter"], receipts)
        back = codec.parse_body(bytes.fromhex(c["expected"]["hex"]))
        round_trips = (back["prev"].hex() == body["prev"] and back["minute"] == body["minute"]
                       and back["minuteBlind"].hex() == body["minuteBlind"] and back["lenAfter"] == body["lenAfter"]
                       and back["receipts"] == receipts)
        return "1", *_cmp(c["expected"], {"hex": enc.hex(), "roundTrips": round_trips})
    if op == "bodyRejects":
        return "1", *_cmp(c["expected"], _err(lambda: codec.parse_body(bytes.fromhex(c["hex"]))))
    if op == "assemble":
        # The capture half (writing rows from the scenario) is out of scope; the
        # rows the corpus pins for step 0 are taken as given and assembled.
        rows = c["expected"]["steps"][0]
        streams = rows["streamInserts"]
        checkpoints = [dict(r) for r in rows["checkpointInserts"]]
        for step in c["steps"][1:]:
            spec = step["corruptBody"]
            for r in checkpoints:
                if r["streamId"] == spec["streamId"] and r["idx"] == spec["idx"]:
                    r["body"] = _corrupt_body(r["body"], spec)
        bundle = bundle_from_rows(streams, checkpoints, rows["openingsInserts"], c["form"] == "full")
        out = verify(bundle, [], None)
        return "1-4 (verify half)", *_read(outputs.FINDINGS, c["expected"]["findings"], out["findings"])
    raise KeyError(op)


def _corrupt_genesis(hexgenesis, spec):
    """Sets the genesis's tag 1 `from` value to `fromHex`, nothing else."""
    data = bytes.fromhex(hexgenesis)
    g = codec.parse_genesis(data)
    ext = [(t, v) for t, v in g.ext if t != codec.EXT_FROM] + [(codec.EXT_FROM, bytes.fromhex(spec["fromHex"]))]
    return (codec.str_("dust.stream.v0") + g.recordId + g.streamId + g.recorderId + codec.str_(g.platform)
            + codec.str_(g.start) + codec.varint(g.t) + codec.ext_encode(ext)).hex()


def _redact_opening(blob_hex, seq, first_seq, spec):
    """Rewrites one receipt's opening in its checkpoint's openings blob: fully
    redacted (0x03), or with `runs`, a partial opening of `count` redacted runs
    of one leaf and `utf16Length` units each."""
    forms = codec.parse_openings_blob(bytes.fromhex(blob_hex))
    if "runs" in spec:
        n = spec["runs"]
        forms[seq - first_seq] = ("partial", [("run", 1, n["utf16Length"], [bytes(32)])] * n["count"])
    else:
        forms[seq - first_seq] = ("redacted",)
    return b"".join(codec.encode_opening(o) for o in forms).hex()


def _replay_rows(c):
    """The rows the case pins for its write steps, taken as given (the capture
    half stays out), then its damage steps in order. §6.1 Replay reads stream,
    checkpoint and openings rows; pending rows aren't part of it."""
    streams, checkpoints, openings = [], [], []
    for step, pinned in zip(c["steps"], c["expected"]["steps"]):
        if "write" in step:
            streams += [dict(r) for r in pinned["streamInserts"]]
            checkpoints += [dict(r) for r in pinned["checkpointInserts"]]
            openings += [dict(r) for r in pinned["openingsInserts"]]
            continue
        (name, spec), = step.items()
        cp = next((r for r in checkpoints if r["streamId"] == spec.get("streamId") and r["idx"] == spec.get("idx")),
                  None)
        if name == "corruptGenesis":
            for r in streams:
                if r["streamId"] == spec["streamId"]:
                    r["genesis"] = _corrupt_genesis(r["genesis"], spec)
        elif name == "corruptBody":
            cp["body"] = _corrupt_body(cp["body"], spec)
        elif name == "dropOpenings":
            openings = [o for o in openings if o["checkpointId"] != cp["id"]]
        elif name == "redactOpening":
            for o in openings:
                if o["checkpointId"] == cp["id"]:
                    o["openings"] = _redact_opening(o["openings"], spec["seq"], cp["firstSeq"], spec)
        else:
            raise KeyError(name)
    return streams, checkpoints, openings


def c_replay(c):
    op = c["op"]
    if op == "apply":
        st, r = codec.utf16_units(c["state"]), c["receipt"]
        if r["pos"] + r["del"] > len(st):
            actual = None
        else:
            actual = codec.from_utf16(st[:r["pos"]] + codec.utf16_units(r["ins"]) + st[r["pos"] + r["del"]:])
        return "replay", *_cmp(c["expected"], actual)
    if op not in ("replay", "runs"):
        raise KeyError(op)
    record = runs.record_from_rows(*_replay_rows(c))
    q = c["query"]
    try:
        text = runs.Replay(record, runs.STRICT if op == "replay" else runs.RUNS).state(q["streamId"], q["seq"])
        value = text.text() if op == "replay" else text.runs()
    except replay.Unavailable:
        value = None
    key = "state" if op == "replay" else "runs"
    return "replay (verify half)", *_cmp(c["expected"][key], value)


def c_timeline(c):
    if c["op"] != "timeline":
        raise KeyError(c["op"])
    return "timeline", *_read(outputs.TIMELINE, c["expected"],
                              timeline.timeline(replay.record_from_case(c), c["streamId"]))


def c_arrivals(c):
    if c["op"] == "inherit":
        return "arrivals", *_cmp(c["expected"], replay.inherit_span(c["runs"], c["pos"], c["len"]))
    if c["op"] != "replay":
        raise KeyError(c["op"])
    rp = replay.Replayer(replay.record_from_case(c))
    try:
        st = rp.replay(c["streamId"], c["through"])
        actual = {"seq": st.seq, "runs": replay.runs(st.units),
                  "removals": [{"pos": e.pos, "runs": replay.runs(e.units)} for e in st.log]}
    except replay.Unavailable:
        actual = None
    return "arrivals", *_read(outputs.ARRIVALS_REPLAY, c["expected"], actual)


def c_tally(c):
    if c["op"] != "tally":
        raise KeyError(c["op"])
    out, head = counts.tally(replay.record_from_case(c), c["streamId"])
    ok = outputs.match(outputs.TALLY, c["expected"], out)
    expected, actual = dict(c["expected"]), dict(out)
    # The case's head is the head stream's last state; it's checked too, exactly.
    if "head" in c:
        expected["head"] = c["head"]
        actual["head"] = codec.from_utf16(head) if head is not None else None
        ok = ok and expected["head"] == actual["head"]
    if "headUtf16" in c:
        expected["headUtf16"] = c["headUtf16"]
        actual["headUtf16"] = head
        ok = ok and expected["headUtf16"] == actual["headUtf16"]
    return "counts", ok, json.dumps(expected, sort_keys=True), json.dumps(actual, sort_keys=True)


def c_carrier(c):
    data = bytes.fromhex(c["hex"]) if "hex" in c else c["text"].encode("utf-8")
    if c["op"] == "carrierRejects":
        return "carrier", *_rejects(c, lambda: carrier.read(data))
    if c["op"] != "carrier":
        raise KeyError(c["op"])
    read = carrier.read(data)
    bundle = carrier.to_bundle(read)
    expected = {"carrier": c["carrier"], "bytes": data.hex(), "bundle": c["bundle"]}
    actual = {"carrier": read, "bytes": carrier.write(c["carrier"]).hex(), "bundle": bundle}
    ok = expected == actual  # the carrier half is a recorder decision: whole
    if "verify" in c:
        v = c["verify"]
        expected["verify"] = v["expected"]
        actual["verify"] = verify(bundle, v.get("keys") or [], v.get("viewerUserId"), v.get("ledger"))
        ok = ok and outputs.match(outputs.VERIFY, expected["verify"], actual["verify"])
    return ("carrier (+1-6 on its bundle)" if "verify" in c else "carrier", ok,
            json.dumps(expected, sort_keys=True), json.dumps(actual, sort_keys=True))


def _assembled_bundle(c):
    """The case's bundle rebuilt from its forms: a checkpoint's forms are the
    `redacted` entries naming its (streamId, idx); a checkpoint none names
    keeps the bundle's own openings as its lone form. Each checkpoint's other
    fields are the bundle's, which `redacted` doesn't carry."""
    forms = {}
    for r in c["redacted"]:
        forms.setdefault((r["streamId"], r["idx"]), []).append(r["openings"])
    streams = []
    for s in c["bundle"]["streams"]:
        cps, done = [], set()
        for cp in s["checkpoints"]:
            key = (s["streamId"], cp.get("idx"))
            if key not in forms:
                cps.append(cp)
                continue
            if key in done:
                continue
            done.add(key)
            base = {k: v for k, v in cp.items() if k != "openings"}
            cps += [dict(base, openings=f) for f in assemble(forms[key])]
        streams.append(dict(s, checkpoints=cps))
    return dict(c["bundle"], streams=streams)


def c_redact(c):
    op = c["op"]
    if op == "verify":
        return _verify_case(c)
    if op != "assemble":
        raise KeyError(op)
    # The verify half: assemble the bundle from the forms, then verify it. The
    # carrier, text and tally halves aren't run here.
    bundle = _assembled_bundle(c)
    v = c["verify"]
    out = verify(bundle, v.get("keys") or [], v.get("viewerUserId"), v.get("ledger"))
    # The assembled bundle is a recorder decision, compared whole.
    ok = bundle == c["bundle"] and outputs.match(outputs.VERIFY, v["expected"], out)
    return ("assemble + 1-6 (verify half)", ok,
            json.dumps({"bundle": c["bundle"], "verify": v["expected"]}, sort_keys=True),
            json.dumps({"bundle": bundle, "verify": out}, sort_keys=True))


def _refusal(fn):
    """A digest checker output: its computed object, or {refusal}."""
    try:
        return fn()
    except digest.DigestRefusal as e:
        return {"refusal": e.code}


def c_digest(c):
    op = c["op"]
    if op == "leaf":
        out = _refusal(lambda: {"leaf": digest.leaf(bytes.fromhex(c["note"]), bytes.fromhex(c["signature"]),
                                                     c["day"]).hex()})
        return "digest", *_read(outputs.DIGEST_LEAF, c["expected"], out)
    if op == "node":
        return "digest", *_cmp(c["node"], digest.node(bytes.fromhex(c["left"]), bytes.fromhex(c["right"])).hex())
    if op == "root":
        return "digest", *_cmp(c["root"], digest.root(c["day"], c["leafCount"], bytes.fromhex(c["top"])).hex())
    if op == "tree":
        paths, top = digest.tree(c["day"], [bytes.fromhex(x) for x in c["leaves"]])
        return "digest", *_cmp({"paths": c["paths"], "root": c["root"]},
                               {"paths": [x.hex() for x in paths], "root": top.hex()})
    if op == "path":
        def walk():
            index, top = digest.path(c["day"], c["leafCount"], bytes.fromhex(c["leaf"]), bytes.fromhex(c["path"]))
            return {"index": index, "root": top.hex()}
        return "digest", *_read(outputs.DIGEST_PATH, c["expected"], _refusal(walk))
    if op == "stamp":
        out = _refusal(lambda: digest.stamp(bytes.fromhex(c["root"]), bytes.fromhex(c["proof"]),
                                            bytes.fromhex(c["header"])))
        return "digest", *_read(outputs.DIGEST_STAMP, c["expected"], out)
    raise KeyError(op)


def _code(fn):
    try:
        fn()
    except carrier.CarrierError as e:
        return e.code
    return "accepted"


def _rejects(c, fn):
    """A reader's refusal against a case's `error`, its `line` only on a case
    tagged `line` (null when accepted or refused with another code), and its
    `record` only on a case tagged `newerRecord`."""
    try:
        fn()
        got = carrier.CarrierError("accepted")
    except carrier.CarrierError as e:
        got = e
    tags = c.get("requires") or []
    if "line" not in tags and "newerRecord" not in tags:
        return _cmp(c["error"], got.code)
    expected, actual = {"error": c["error"]}, {"error": got.code}
    if "line" in tags:
        expected["line"], actual["line"] = c["line"], got.line
    if "newerRecord" in tags:
        expected["record"], actual["record"] = c["record"], got.record
    return _cmp(expected, actual)


def c_share(c):
    op = c["op"]
    if op == "shapeRejects":
        return "shape", *_rejects(c, lambda: shape.read(c["text"].encode("utf-8")))
    if op == "twin":
        return _twin(c)
    if op == "roundTrip":
        return "envelope", *_round_trip(c)
    if op == "rejects":
        return "envelope", *_rejects(c, lambda: envelope.read(c["text"].encode("utf-8")))
    if op == "stampLine":
        return "stamps", *_stamp_line(c)
    raise KeyError(op)


def _stamp_line(c):
    """The writer's helper on `text`'s envelope and `digest`: whole (its stamp
    line is no checker output), the envelope compared whole too."""
    read = envelope.read(c["text"].encode("utf-8"))
    got = {"line": stamps.line(read, c["digest"])}
    ok, expected, actual = _cmp(c["expected"], got)
    return ok and read == c["envelope"], expected, actual


def _round_trip(c):
    """The reader on `text` gives `envelope`, and the writer on `envelope` gives `text`: whole."""
    def written():
        try:
            return envelope.write(c["envelope"]).decode("utf-8")
        except carrier.CarrierError as e:
            return {"refused": e.code}
    try:
        read = envelope.read(c["text"].encode("utf-8"))
    except carrier.CarrierError as e:
        read = {"refused": e.code}
    return _cmp({"envelope": c["envelope"], "text": c["text"]}, {"envelope": read, "text": written()})


def _verify_of(bundle, v):
    return verify(bundle, v.get("keys") or [], v.get("viewerUserId"), v.get("ledger"))


def _twin(c):
    """The Full carrier verified, the shape written from it (compared whole),
    and the case's shape verified as a bundle with each genesis withheld."""
    full = carrier.read(c["full"].encode("utf-8"))
    written = shape.write(shape.from_full(full)).decode("utf-8")
    out = _verify_of(carrier.to_bundle(full), c["verify"])
    shape_out = _verify_of(shape.to_bundle(shape.read(c["shape"].encode("utf-8"))), c["shapeVerify"])
    ok = (written == c["shape"] and outputs.match(outputs.VERIFY, c["verify"]["expected"], out)
          and outputs.match(outputs.VERIFY, c["shapeVerify"]["expected"], shape_out))
    expected = {"shape": c["shape"], "verify": c["verify"]["expected"], "shapeVerify": c["shapeVerify"]["expected"]}
    actual = {"shape": written, "verify": out, "shapeVerify": shape_out}
    return "shape (+1-6 on both bundles)", ok, json.dumps(expected, sort_keys=True), json.dumps(actual, sort_keys=True)


def _statement(read, write, c):
    """The reader on `hex` gives `statement`, and the writer on `statement` gives `hex`: whole."""
    try:
        got = read(bytes.fromhex(c["hex"]))
    except FormatError as e:
        got = {"refused": e.code}
    try:
        written = write(c["statement"]).hex()
    except FormatError as e:
        written = {"refused": e.code}
    return _cmp({"hex": c["hex"], "statement": c["statement"]}, {"hex": written, "statement": got})


def c_statements(c):
    op = c["op"]
    if op == "countersign":
        return "statements", *_statement(statements.read_countersign, statements.write_countersign, c)
    if op == "day":
        return "statements", *_statement(statements.read_day, statements.write_day, c)
    if op == "countersignRejects":
        return "statements", *_cmp(c["error"], _err(lambda: statements.read_countersign(bytes.fromhex(c["hex"]))))
    if op == "dayRejects":
        return "statements", *_cmp(c["error"], _err(lambda: statements.read_day(bytes.fromhex(c["hex"]))))
    if op == "leaf":
        out = _refusal(lambda: {"leaf": statements.entry_leaf(bytes.fromhex(c["checkpointHash"]),
                                                             bytes.fromhex(c["noteDigest"])).hex()})
        return "statements", *_read(outputs.ENTRY_LEAF, c["expected"], out)
    if op == "verify":
        return _statements_verify(c)
    if op == "stamps":
        return _statements_stamps(c)
    if op == "envelope":
        return "statements", *_round_trip(c)
    if op == "envelopeRejects":
        return "statements", *_cmp(c["error"], _code(lambda: envelope.read(c["text"].encode("utf-8"))))
    raise KeyError(op)


def _refused(fn):
    """What a reader or writer gives, or {"refused": code} on a CarrierError."""
    try:
        return fn()
    except carrier.CarrierError as e:
        return {"refused": e.code}


def c_link(c):
    """Every op compares whole (the corpus guide: none is a checker output)."""
    op = c["op"]
    if op == "seal":
        sealed = link.seal(c["shareId"], bytes.fromhex(c["key"]), bytes.fromhex(c["nonce"]), bytes.fromhex(c["gzip"]))
        return "link", *_cmp(c["sealed"], sealed.hex())
    if op == "open":
        args = (c["shareId"], bytes.fromhex(c["key"]), bytes.fromhex(c["sealed"]), c.get("bound", link.BOUND))
        if "error" in c:
            return "link", *_cmp(c["error"], _code(lambda: link.open(*args)))
        return "link", *_cmp(c["text"], _refused(lambda: link.open(*args)))
    if op == "parse":
        return "link", *_cmp({"host": c["host"], "shareId": c["shareId"], "key": c["key"]},
                             _refused(lambda: link.parse(c["text"])))
    if op == "write":
        return "link", *_cmp(c["text"], _refused(lambda: link.write(c["host"], c["shareId"], c["key"])))
    if op == "parseRejects":
        return "link", *_cmp(c["error"], _code(lambda: link.parse(c["text"])))
    if op == "writeRejects":
        if "envelope" in c:
            # The second form: the envelope's writer under the case's bound.
            return "link", *_cmp(c["error"], _code(lambda: envelope.write(c["envelope"], c["bound"])))
        return "link", *_cmp(c["error"], _code(lambda: link.write(c["host"], c["shareId"], c["key"])))
    raise KeyError(op)


def _statements_verify(c):
    """Step 7 on an envelope's statements (its first record verified as its
    form's bundle), or on the case's own in the bundle variant."""
    ok = True
    if "bundle" in c:
        bundle, given = c["bundle"], c["statements"]
    else:
        read = envelope.read(c["text"].encode("utf-8"))
        ok = read == c["envelope"]  # the envelope half compares whole
        bundle, given = stamps.bundle_of(read)
    out = verify(bundle, c.get("keys") or [], c.get("viewerUserId"), None, given)
    ok = ok and outputs.match(outputs.VERIFY, c["expected"], out)
    return "1-7", ok, json.dumps(c["expected"], sort_keys=True), json.dumps(out, sort_keys=True)


def _statements_stamps(c):
    """The stamp check after steps 1-7 on the envelope's first record and
    statements, read as a checker output; the envelope half compares whole."""
    read = envelope.read(c["text"].encode("utf-8"))
    bundle, given = stamps.bundle_of(read)
    result = verify(bundle, c.get("keys") or [], c.get("viewerUserId"), None, given)
    out = {"stamps": stamps.check(read, bundle, given, result)}
    ok = read == c["envelope"] and outputs.match(outputs.STAMPS, c["expected"], out)
    return "1-7, stamps", ok, json.dumps(c["expected"], sort_keys=True), json.dumps(out, sort_keys=True)


HANDLERS = {
    "encoding": c_encoding, "tokenize": c_tokenize, "seal": c_seal, "receipt": c_receipt,
    "openings": c_openings, "notes": c_notes, "verify": lambda c: _verify_case(c),
    "checkpoint": c_checkpoint, "streams": c_streams, "body": c_body, "arrivals": c_arrivals,
    "tally": c_tally, "carrier": c_carrier, "replay": c_replay, "timeline": c_timeline,
    "redact": c_redact, "digest": c_digest, "share": c_share, "statements": c_statements,
    "link": c_link,
}


SUPPORTED_VERSION = 1

# The rule tags this checker implements (the corpus guide's Tags).
CLAIMED_TAGS = frozenset({"dropped", "attest", "envelope", "shape", "statements", "link", "lineBound", "withheld", "line", "newerRecord", "stamps", "writeBound"})


class CorpusRefused(Exception):
    """A corpus this checker won't run: a file that isn't a JSON object, or a
    `corpusVersion` it doesn't support (the compatibility rule,
    the corpus guide)."""


def _check_version(corpus):
    """Absent is version 0. Anything but a non-negative integer, or a version
    past the one supported, is refused before any case runs."""
    v = corpus.get("corpusVersion", 0)
    if isinstance(v, bool) or not isinstance(v, int) or v < 0 or v > SUPPORTED_VERSION:
        shown = json.dumps(v) if isinstance(v, (int, float, str)) or v is None else type(v).__name__
        raise CorpusRefused("corpusVersion %s; this checker supports %d" % (shown, SUPPORTED_VERSION))


def _unclaimed(c):
    """A case's `requires` tags this checker doesn't claim, in the order listed.
    Raises ValueError when `requires` isn't a list of strings."""
    if "requires" not in c:
        return []
    tags = c["requires"]
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
        raise ValueError("requires is not a list of strings")
    return [t for i, t in enumerate(tags) if t not in CLAIMED_TAGS and t not in tags[:i]]


def _known_group(group):
    return group in HANDLERS or any(g == group for g, _ in OUT_OF_SCOPE)


def _label(v):
    """A case's `op` or `name` for its row: a corpus may hold anything there."""
    return v if isinstance(v, str) else "?"


def _run_case(group, c):
    """One case's (steps, expected, actual, result)."""
    # `requires` is read before anything else in the case: a case this
    # checker skips may hold inputs it has never seen.
    try:
        unclaimed = _unclaimed(c)
    except ValueError as e:
        return "?", "(requires)", str(e), "FAIL"
    if unclaimed:
        return "-", "-", "-", "SKIPPED: requires " + ", ".join(unclaimed)
    op = c.get("op")
    reason = OUT_OF_SCOPE.get((group, op if isinstance(op, str) else "?")) or OUT_OF_SCOPE.get((group, None))
    if reason:
        return "-", "-", "-", "OUT OF SCOPE: " + reason
    try:
        steps, ok, exp, act = HANDLERS[group](c)
    except Exception as e:  # a crash is a failure, reported as one
        steps, ok, exp, act = "?", False, "(case ran)", "%s: %s" % (type(e).__name__, e)
    return steps, exp, act, "PASS" if ok else "FAIL"


def run(path):
    """Every case's row: (name, steps, expected, actual, result, group)."""
    with open(path, "rb") as f:
        data = f.read()
    try:
        corpus = json.loads(data)
    except (ValueError, RecursionError):
        raise CorpusRefused("not JSON")
    if not isinstance(corpus, dict):
        raise CorpusRefused("not a JSON object")
    _check_version(corpus)
    rows = []
    for group, cases in corpus.items():
        if not isinstance(cases, list) or not any(isinstance(c, dict) for c in cases):
            continue
        known = _known_group(group)
        for c in cases:
            if not isinstance(c, dict):
                rows.append((group + "/?: ?", "?", "(a case)", "not an object", "FAIL", group))
                continue
            name = "%s/%s: %s" % (group, _label(c.get("op")), _label(c.get("name")))
            if not known:
                rows.append((name, "-", "-", "-", "SKIPPED: unknown group", group))
                continue
            rows.append((name,) + _run_case(group, c) + (group,))
    return rows
