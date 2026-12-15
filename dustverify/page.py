"""The offline share page's envelope (the spec, §9.6 The offline share page).

`payload` finds the envelope's bytes by searching the page's text, never by
parsing it as HTML, in the spec's order: the file's bound, a UTF-8 decode with
replacement, the first exact slot tag, the payload up to the next `<`, every
listed whitespace character removed, the payload's bound, then the
forgiving-base64 decode of the WHATWG Infra Standard. `read` gives what
envelope.read gives for those bytes.

Past either bound the page is refused as a carrier.CarrierError `tooLarge`.
A page that holds no envelope, or whose payload doesn't decode, raises a
PageError: the spec gives these outcomes no refusal code, so each carries a
plain reason and its `outcome`, `none` or `damaged`. The envelope reader's own
refusals reach the caller unchanged.
"""

import base64
import binascii

from . import envelope
from .carrier import CarrierError

TAG = '<script type="application/octet-stream" id="dust-envelope">'
PAYLOAD_BOUND = -(-envelope.BOUND // 3) * 4
FILE_BOUND = PAYLOAD_BOUND + 16 * 2**20
WHITESPACE = ("\t\n\x0b\x0c\r \u00a0\u1680" + "".join(chr(c) for c in range(0x2000, 0x200B))
              + "\u2028\u2029\u202f\u205f\u3000\ufeff")
ALPHABET = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/")
_STRIP = str.maketrans("", "", WHITESPACE)


class PageError(Exception):
    """A page that holds no envelope (`none`) or whose payload is damaged."""

    def __init__(self, outcome, reason):
        super().__init__(reason)
        self.outcome = outcome
        self.reason = reason


def forgiving_base64(text):
    """The Infra Standard's forgiving-base64 decode of whitespace-free text,
    or None where it fails."""
    if len(text) % 4 == 0 and text.endswith("="):
        text = text[:-2] if text.endswith("==") else text[:-1]
    if len(text) % 4 == 1 or not ALPHABET.issuperset(text):
        return None
    try:
        return base64.b64decode(text + "=" * (-len(text) % 4), validate=True)
    except (binascii.Error, ValueError):
        return None


def payload(data):
    """The envelope's bytes the page carries."""
    data = bytes(data)
    if len(data) > FILE_BOUND:
        raise CarrierError("tooLarge")
    text = data.decode("utf-8", "replace")
    at = text.find(TAG)
    if at < 0:
        raise PageError("none", "the page holds no envelope: it has no envelope slot")
    start = at + len(TAG)
    end = text.find("<", start)
    b64 = text[start:] if end < 0 else text[start:end]
    b64 = b64.translate(_STRIP)
    if not b64:
        raise PageError("none", "the page holds no envelope: its envelope slot is empty")
    if len(b64) > PAYLOAD_BOUND:
        raise CarrierError("tooLarge")
    raw = forgiving_base64(b64)
    if raw is None:
        raise PageError("damaged", "the page is damaged: its envelope isn't base64")
    return raw


def read(data):
    return envelope.read(payload(data))
