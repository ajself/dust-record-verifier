"""The share link (the spec, §9.7 The share link).

`seal` encrypts a gzip member as given under AES-256-GCM (aesgcm.py) with
`ad = str("dust.share.v0") || fixed16(id)` and gives `nonce || ciphertext || tag`;
the nonce is the caller's, never drawn here.

`inflate_member` reads one gzip member: the header and trailer by hand, the raw
deflate stream between them through the standard library's zlib, the output
bounded as it arrives. It refuses `malformedGzip`, input left after the
stream's end included (rule 2), or `tooLarge`.

`open` reads a sealed share with its link's id and key, refusing in the spec's
order: `unauthentic`, `malformedGzip` or `tooLarge`, the envelope reader's own
refusal (envelope.read, held to the same bound, so a case's `bound` caps the
envelope's lines as well as its bytes), then `idMismatch`. The bound is the
envelope reader's, 2^25 bytes (rule 3).

`parse` reads a link's text strictly, refusing as `malformedLink` everything
the spec lists, and gives {host, shareId, key} with the key as lowercase hex;
`write` gives the text back, refusing as `invalidValue` a host or id `parse`
wouldn't take. Every refusal raises carrier.CarrierError with the spec's code.
"""

import base64
import re
import struct
import zlib

from . import aesgcm, codec, envelope
from .carrier import CarrierError
from .envelope import _version4

_HOST = re.compile(r"[a-z0-9.-]+(?::[0-9]+)?")
_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_KEY_TEXT = re.compile(r"[A-Za-z0-9_-]{43}")
_KEY_HEX = re.compile(r"[0-9a-f]{64}")


# --- the seal -------------------------------------------------------------------

def ad(share_id):
    return codec.str_("dust.share.v0") + codec.uuid_bytes(share_id)


def seal(share_id, key, nonce, gzip):
    """`nonce || ciphertext || tag`, the ciphertext as long as `gzip`, which isn't read."""
    return bytes(nonce) + aesgcm.seal(key, nonce, ad(share_id), gzip)


# --- the gzip member -------------------------------------------------------------

BOUND = envelope.BOUND
_HEADER = b"\x1f\x8b\x08\x00"


def inflate_member(data, bound=BOUND):
    """One gzip member's output, at most `bound` bytes. In order: the header
    (`1f 8b 08 00`, no flag set, then MTIME, XFL and OS read and ignored); the
    deflate stream, everything between the header and the last eight bytes,
    `tooLarge` as soon as its output passes `bound`; a stream zlib refuses,
    one that doesn't end, or input left after its end, which rule 2
    refuses as any byte after the member's end; then the trailer's CRC-32 and
    ISIZE, both little-endian."""
    data = bytes(data)
    if len(data) < 18 or data[:4] != _HEADER:
        raise CarrierError("malformedGzip")
    inflater = zlib.decompressobj(wbits=-15)
    out = bytearray()
    pending = data[10:-8]
    try:
        while True:
            # max_length is at least 1 here: 0 would mean no limit.
            chunk = inflater.decompress(pending, bound + 1 - len(out))
            pending = inflater.unconsumed_tail
            out += chunk
            if len(out) > bound:
                raise CarrierError("tooLarge")
            if inflater.eof or (not pending and not chunk):
                break
    except zlib.error:
        raise CarrierError("malformedGzip")
    if not inflater.eof or inflater.unused_data or inflater.unconsumed_tail:
        raise CarrierError("malformedGzip")
    crc, isize = struct.unpack("<II", data[-8:])
    if crc != zlib.crc32(out) or isize != len(out) % 2**32:
        raise CarrierError("malformedGzip")
    return bytes(out)


# --- opening ------------------------------------------------------------------

def open(share_id, key, sealed, bound=BOUND):
    """The envelope's text from `sealed` under the link's id and key, the
    inflated bytes and the envelope reader both held to `bound`."""
    sealed = bytes(sealed)
    if len(sealed) < 28:
        raise CarrierError("unauthentic")
    try:
        gzip = aesgcm.open(key, sealed[:12], ad(share_id), sealed[12:])
    except aesgcm.Unauthentic:
        raise CarrierError("unauthentic")
    data = inflate_member(gzip, bound)
    if envelope.read(data, bound)["id"] != share_id:
        raise CarrierError("idMismatch")
    return data.decode("utf-8")


# --- the link's text ------------------------------------------------------------

def _host_ok(host):
    """Lowercase letters, digits, `.` and `-`, then optionally `:` and digits.
    No label rules and no port range: the character set alone."""
    return _HOST.fullmatch(host) is not None


def _id_ok(share_id):
    """A version 4 UUID of the RFC 4122 variant, in its lowercase hyphenated form."""
    return _ID.fullmatch(share_id) is not None and _version4(share_id)


def _b64url(key):
    return base64.urlsafe_b64encode(key).rstrip(b"=").decode("ascii")


def _key(text):
    """43 unpadded base64url characters spelling 32 bytes canonically: the
    decoded bytes must encode back to the same text, so a last character
    whose two unused bits aren't zero is refused."""
    if _KEY_TEXT.fullmatch(text) is None:
        return None
    key = base64.urlsafe_b64decode(text + "=")
    return key if _b64url(key) == text else None


def parse(text):
    """Read a link in order, refusing at the first misfit: the scheme, the host
    up to the next `/`, `/r/` and the id up to `#`, then the key."""
    bad = CarrierError("malformedLink")
    if not text.startswith("https://"):
        raise bad
    rest = text[len("https://"):]
    slash = rest.find("/")
    if slash < 0 or not _host_ok(rest[:slash]):
        raise bad
    host, rest = rest[:slash], rest[slash:]
    if not rest.startswith("/r/"):
        raise bad
    hash_ = rest.find("#")
    if hash_ < 0 or not _id_ok(rest[3:hash_]):
        raise bad
    share_id, fragment = rest[3:hash_], rest[hash_ + 1:]
    key = _key(fragment)
    if key is None:
        raise bad
    return {"host": host, "shareId": share_id, "key": key.hex()}


def write(host, share_id, key):
    """The link's text for `key` given as lowercase hex. A host or id `parse`
    would refuse, and a key that isn't 32 bytes of lowercase hex, is `invalidValue`."""
    if not _host_ok(host) or not _id_ok(share_id) or _KEY_HEX.fullmatch(key) is None:
        raise CarrierError("invalidValue")
    return "https://" + host + "/r/" + share_id + "#" + _b64url(bytes.fromhex(key))
