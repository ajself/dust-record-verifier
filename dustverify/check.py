"""A file checked under the spec. An offline share page or a bare share envelope:
the envelope read (the reader's bound included), its first record verified as
its form's bundle with the envelope's statements (§5.4 and §9.4, steps 1-7, no
ledger), then its stamp lines (§9.5 Stamp lines). A
`.dustrecord` carrier: its bundle verified alone, steps 1-6, since a carrier
holds no statements and no stamp lines.

`kind_of` tells the three apart by the bytes a file opens with. The spec pins
both openings: an envelope's header starts `{"envelope":` and a carrier's
`{"version":`. Anything else is read as a page.

`check_file` also warns, under `warnings`, where a file holds an envelope slot
that wasn't the thing checked. The spec's page reader takes the first slot and
is silent on a second (§9.6 The offline share page), so a page can carry one
envelope for this check and show a browser another.

A `.dustrecord` past RECORD_BOUND is refused as `tooLarge` before it is read.
The spec bounds an envelope and a page but not a bare carrier, so the number
is this checker's own: about six times the carrier of the largest share the
spec sizes (Appendix D, a year of two devices taking turns).

`load_keys` reads a published key file as the spec's §4.1 Witness keys
describes it: only its `keys` list, every entry of one `backend`, a retired
key included, an entry's unknown fields ignored.
"""

import base64
import binascii
import json

from . import carrier, codec, envelope, page, stamps
from .verify import verify

RECORD_BOUND = 2**27


class KeyFileError(Exception):
    """A key file `load_keys` refuses: a usage error, not a reading of the page."""


def load_keys(path, backend=None):
    return key_set(path, backend)[1]


def key_set(path, backend=None):
    """(backend, keys): every entry of the file's `keys` whose `backend` is
    `backend`, as the hex public keys verify takes. A checker trusts one
    backend's keys only (the spec, §4.1 Witness keys), so with `backend` None
    the file's entries must all name one backend, and that one is taken. Each
    chosen entry's `publicKey` must be standard base64 of 32 bytes and its
    `keyId` the one recomputed from it. A backend with no entry is refused:
    under no key every note reads unknownKey, as a forged one would."""
    try:
        with open(path, "rb") as f:
            data = json.loads(f.read().decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as e:
        raise KeyFileError("the key file %s doesn't read: %s" % (path, e))
    entries = data.get("keys") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise KeyFileError("the key file %s has no keys list" % path)
    named = sorted({e["backend"] for e in entries if isinstance(e, dict) and isinstance(e.get("backend"), str)})
    if backend is None:
        if len(named) > 1:
            raise KeyFileError("the key file %s holds keys for more than one backend (%s): choose one with --backend"
                               % (path, ", ".join(named)))
        if any(not isinstance(e, dict) or not isinstance(e.get("backend"), str) for e in entries):
            raise KeyFileError("the key file %s has an entry that names no backend" % path)
        if not named:
            raise KeyFileError("the key file %s holds no keys" % path)
        backend = named[0]
    elif backend not in named:
        raise KeyFileError("the key file %s holds no key for the backend %s: it holds %s"
                           % (path, backend, ", ".join(named) or "none"))
    keys = []
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict) or entry.get("backend") != backend:
            continue
        text, key_id = entry.get("publicKey"), entry.get("keyId")
        try:
            public = base64.b64decode(text.encode("ascii"), validate=True)
        except (AttributeError, UnicodeEncodeError, binascii.Error, ValueError):
            public = None
        if public is None or len(public) != 32 or base64.b64encode(public).decode("ascii") != text:
            raise KeyFileError("the key file's entry %d has a publicKey that isn't base64 of 32 bytes" % i)
        if key_id != codec.key_id(public).hex():
            raise KeyFileError("the key file's entry %d has a keyId that isn't its key's" % i)
        keys.append(public.hex())
    return backend, keys


def kind_of(data):
    """`envelope`, `record` or `page`, by the bytes the file opens with."""
    if data.startswith(b'{"envelope":'):
        return "envelope"
    if data.startswith(b'{"version":'):
        return "record"
    return "page"


def _warnings(kind, data):
    slots = data.count(page.TAG.encode("ascii"))
    if kind == "page" and slots > 1:
        return ["this page holds %d envelope slots. Only the first was checked, as the spec's reader takes it; "
                "a browser may show another. Nothing here checks what the page displays." % slots]
    if kind != "page" and slots:
        return ["this file also holds an offline share page's envelope slot. It was read as %s by the bytes it "
                "opens with, and that slot wasn't checked." % ("a .dustrecord" if kind == "record" else "an envelope")]
    return []


def check_file(data, keys, viewer=None):
    """(kind, result) for a file's bytes: `check_record`'s result for a
    `.dustrecord`, `check_envelope`'s for a page or a bare envelope, each with
    `warnings`, a list of plain sentences that is empty for an ordinary file."""
    kind, result = _checked(data, keys, viewer)
    return kind, dict(result, warnings=_warnings(kind, data))


def _checked(data, keys, viewer):
    kind = kind_of(data)
    if kind == "record":
        if len(data) > RECORD_BOUND:
            raise carrier.CarrierError("tooLarge")
        return kind, check_record(data, keys, viewer)
    if kind == "page" and len(data) > page.FILE_BOUND:
        raise carrier.CarrierError("tooLarge")
    if kind == "page" and page.TAG.encode("ascii") not in data:
        # Said here, since "0 envelope tags" would send the holder of an
        # envelope that opens with a byte-order mark looking for a page.
        raise page.PageError("none", 'not a file this checker reads: it opens with neither {"envelope": nor {"version": '
                             "and holds no offline share page envelope slot")
    return kind, check_envelope(page.payload(data) if kind == "page" else data, keys, viewer)


def check_record(data, keys, viewer=None):
    """{record: {recordId, exportedAt}, verify} for a `.dustrecord`'s bytes,
    steps 1-6. A carrier refused raises carrier.CarrierError."""
    read = carrier.read(data)
    return {"record": {"recordId": read["recordId"], "exportedAt": read["exportedAt"]},
            "verify": verify(carrier.to_bundle(read), keys, viewer)}


def check(page_bytes, keys, viewer=None):
    """`check_envelope` for a page's bytes. A page refused raises page.PageError."""
    return check_envelope(page.payload(page_bytes), keys, viewer)


def check_envelope(data, keys, viewer=None):
    """{envelope: {id, form, madeAt}, verify, stamps} for an envelope's bytes.
    An envelope refused raises carrier.CarrierError."""
    read = envelope.read(data)
    bundle, given = stamps.bundle_of(read)
    result = verify(bundle, keys, viewer, None, given)
    return {"envelope": {"id": read["id"], "form": read["form"], "madeAt": read["madeAt"]}, "verify": result,
            "stamps": stamps.check(read, bundle, given, result)}
