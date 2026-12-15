"""Assembling a checkpoint's openings from its stored forms, the spec
(§3.7 Merging openings).

Every form a checkpoint holds is merged at once, receipt by receipt, redacted
winning per token. Byte-identical forms count once and a lone form passes
through byte for byte, undecoded. Two or more forms must each decode and hold
the same count of openings; when one won't, the counts differ, or any
receipt's forms refuse to merge, the checkpoint is given once per distinct
form, in byte order (bytewise, a prefix first), which step 2 reads as altered.
"""

from . import codec
from .codec import FormatError


def _key(form):
    try:
        return 0, bytes.fromhex(form)
    except (ValueError, TypeError):
        return 1, str(form).encode("utf-8")


def assemble(forms):
    """Openings blobs as hex, each one stored form, to the blobs (hex) the
    checkpoint is given with: one, or one per distinct form in byte order."""
    distinct = {}
    for f in forms:
        distinct.setdefault(_key(f), f)
    if len(distinct) <= 1:
        return list(distinct.values())
    ordered = [distinct[k] for k in sorted(distinct)]
    try:
        parsed = [codec.parse_openings_blob(bytes.fromhex(f)) for f in ordered]
    except (FormatError, ValueError, TypeError):
        return ordered
    if len({len(p) for p in parsed}) != 1:
        return ordered
    merged = []
    for opens in zip(*parsed):
        m = codec.merge_openings(list(opens))
        if m is None:
            return ordered
        merged.append(m)
    return [b"".join(codec.encode_opening(o) for o in merged).hex()]
