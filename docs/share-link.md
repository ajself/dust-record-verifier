# The share link

How this checker reads §9.7 The share link, the `link` group.

Code: `dustverify/aesgcm.py`, `dustverify/link.py`.

Only the corpus's fixed keys and nonces are read. Nothing here draws a key or a nonce.

## The seal

- AES-256-GCM, written from FIPS 197 and NIST SP 800-38D: a 12-byte nonce only, a 16-byte tag.
- The associated data is `str("dust.share.v0") ‖ fixed16(id)`.
- A sealed share is `nonce ‖ ciphertext ‖ tag`, the ciphertext as long as the gzip member.
- `seal` doesn't read the gzip member it encrypts.

## The gzip member

The header and trailer are read by hand:

- the header is exactly `1f 8b 08 00` and six more bytes, with no flag set;
- the trailer is the last eight bytes: CRC-32 and ISIZE, little-endian.

Only the bytes between are given to the standard library's `zlib`, as a raw deflate stream, and
its output is bounded as it arrives:

- output past the bound is `tooLarge`, before the stream's end or its trailer is read. The bound
  is 2^25 (the envelope reader's) or a case's `bound`, inclusive;
- input left after the stream ends is `malformedGzip`, as rule 2 refuses any byte after the
  member's end.

## Opening a sealed share

`open` holds the envelope reader to the same bound, so a case's `bound` caps the envelope's lines
as well as its bytes.

It refuses in this order:

1. `unauthentic`: under 28 bytes, or a tag that doesn't verify;
2. `malformedGzip` or `tooLarge`;
3. the envelope reader's own code;
4. `idMismatch`.

## The link's text

Read in order: the scheme, the host to the next `/`, `/r/` and the id to `#`, then the key.

- The host is the literal set `a`–`z`, `0`–`9`, `.` and `-`, with an optional `:` and digits, kept
  as part of the host.
- The id is a lowercase version 4 UUID.
- The key is 43 base64url characters that encode 32 bytes back to the same text.
- Any misfit is `malformedLink`.

The writer refuses, as `invalidValue`, a host or id the reader wouldn't take, or a key that isn't
32 bytes of lowercase hex.
