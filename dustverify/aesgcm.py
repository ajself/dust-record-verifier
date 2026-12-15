"""AES-256-GCM, pure Python, standard library only.

AES-256 is written from FIPS 197 (the cipher of its section 5.1 and the key
expansion of 5.2, for a 32-byte key: Nk = 8, Nr = 14), its S-box computed from
the definition in 5.1.1: the multiplicative inverse in GF(2^8) under
x^8 + x^4 + x^3 + x + 1, then the affine transformation. Only encryption is
needed: GCM runs the block cipher forward both ways.

GCM is written from NIST SP 800-38D for a 96-bit IV only (J0 = IV || 0^31 || 1)
and a 128-bit tag: GCTR with inc32 on the counter block's low 32 bits, and
GHASH over GF(2^128) with the standard's bit order (bit 0 the leftmost, the
reduction constant R = 11100001 || 0^120). `seal` and `open` share both.
Nothing here is constant time, and nothing here draws a key or a nonce.
"""

# --- AES-256 (FIPS 197) ---------------------------------------------------------


def _xtime(a):
    a <<= 1
    return (a ^ 0x11B) if a & 0x100 else a


def _gmul(a, b):
    """Multiplication in GF(2^8) under FIPS 197's polynomial (4.2)."""
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = _xtime(a)
        b >>= 1
    return r


def _sbox():
    inverse = [0] * 256
    for a in range(1, 256):
        for b in range(1, 256):
            if _gmul(a, b) == 1:
                inverse[a] = b
                break
    box = []
    for x in range(256):
        b = inverse[x]
        s = 0x63
        for i in range(8):
            bit = (b >> i) ^ (b >> ((i + 4) % 8)) ^ (b >> ((i + 5) % 8)) ^ (b >> ((i + 6) % 8)) ^ (b >> ((i + 7) % 8))
            s ^= (bit & 1) << i
        box.append(s)
    return bytes(box)


SBOX = _sbox()
_MUL2 = bytes(_gmul(x, 2) for x in range(256))
_MUL3 = bytes(_gmul(x, 3) for x in range(256))
# ShiftRows on the state as 16 bytes in column order (byte r + 4c is row r, column c):
# row r moves r columns left, s'[r][c] = s[r][(c + r) mod 4].
_SHIFT = tuple(r + 4 * ((c + r) % 4) for c in range(4) for r in range(4))


def expand_key(key):
    """FIPS 197's KeyExpansion for Nk = 8: 60 words, as 15 round keys of 16 bytes."""
    key = bytes(key)
    if len(key) != 32:
        raise ValueError("AES-256 takes a 32-byte key")
    w = [list(key[i:i + 4]) for i in range(0, 32, 4)]
    rcon = 1
    for i in range(8, 60):
        t = list(w[i - 1])
        if i % 8 == 0:
            t = [SBOX[b] for b in t[1:] + t[:1]]
            t[0] ^= rcon
            rcon = _xtime(rcon)
        elif i % 8 == 4:
            t = [SBOX[b] for b in t]
        w.append([a ^ b for a, b in zip(w[i - 8], t)])
    return [bytes(sum(w[4 * r:4 * r + 4], [])) for r in range(15)]


def encrypt_block(round_keys, block):
    """FIPS 197's Cipher on one 16-byte block, 14 rounds, the last without MixColumns."""
    s = [a ^ b for a, b in zip(block, round_keys[0])]
    for rnd in range(1, 15):
        s = [SBOX[s[i]] for i in _SHIFT]  # SubBytes and ShiftRows commute
        if rnd < 14:
            m = []
            for c in range(0, 16, 4):
                a0, a1, a2, a3 = s[c:c + 4]
                m += [_MUL2[a0] ^ _MUL3[a1] ^ a2 ^ a3,
                      a0 ^ _MUL2[a1] ^ _MUL3[a2] ^ a3,
                      a0 ^ a1 ^ _MUL2[a2] ^ _MUL3[a3],
                      _MUL3[a0] ^ a1 ^ a2 ^ _MUL2[a3]]
            s = m
        s = [a ^ b for a, b in zip(s, round_keys[rnd])]
    return bytes(s)


# --- GCM (SP 800-38D) -----------------------------------------------------------

_R = 0xE1 << 120


class Unauthentic(Exception):
    """A tag that doesn't verify."""


def _gf_mul(x, y):
    """SP 800-38D's Algorithm 1: X . Y in GF(2^128), blocks as big-endian integers,
    so the standard's bit 0 is the integer's top bit."""
    z, v = 0, y
    for i in range(127, -1, -1):
        if (x >> i) & 1:
            z ^= v
        v = (v >> 1) ^ _R if v & 1 else v >> 1
    return z


def _ghash(h, data):
    """GHASH_H over `data`, a whole number of 16-byte blocks."""
    y = 0
    for i in range(0, len(data), 16):
        y = _gf_mul(y ^ int.from_bytes(data[i:i + 16], "big"), h)
    return y


def _inc32(block):
    return block[:12] + ((int.from_bytes(block[12:], "big") + 1) % 2**32).to_bytes(4, "big")


def _gctr(round_keys, icb, data):
    out = bytearray()
    cb = icb
    for i in range(0, len(data), 16):
        chunk = data[i:i + 16]
        out += bytes(a ^ b for a, b in zip(chunk, encrypt_block(round_keys, cb)))
        cb = _inc32(cb)
    return bytes(out)


def _pad(data):
    return data + bytes(-len(data) % 16)


def _setup(key, nonce):
    nonce = bytes(nonce)
    if len(nonce) != 12:
        raise ValueError("this GCM takes a 12-byte nonce")
    round_keys = expand_key(key)
    h = int.from_bytes(encrypt_block(round_keys, bytes(16)), "big")
    return round_keys, h, nonce + b"\x00\x00\x00\x01"


def _tag(round_keys, h, j0, ad, ciphertext):
    lengths = (8 * len(ad)).to_bytes(8, "big") + (8 * len(ciphertext)).to_bytes(8, "big")
    s = _ghash(h, _pad(ad) + _pad(ciphertext) + lengths)
    return _gctr(round_keys, j0, s.to_bytes(16, "big"))


def seal(key, nonce, ad, plaintext):
    """GCM-AE: the ciphertext, as long as the plaintext, with the 16-byte tag appended."""
    round_keys, h, j0 = _setup(key, nonce)
    ad, plaintext = bytes(ad), bytes(plaintext)
    ciphertext = _gctr(round_keys, _inc32(j0), plaintext)
    return ciphertext + _tag(round_keys, h, j0, ad, ciphertext)


def open(key, nonce, ad, ciphertext_and_tag):
    """GCM-AD: the plaintext, or Unauthentic when the tag doesn't verify
    (fewer than 16 bytes holds no tag, and is refused alike)."""
    round_keys, h, j0 = _setup(key, nonce)
    ad, data = bytes(ad), bytes(ciphertext_and_tag)
    if len(data) < 16:
        raise Unauthentic()
    ciphertext, tag = data[:-16], data[-16:]
    if _tag(round_keys, h, j0, ad, ciphertext) != tag:
        raise Unauthentic()
    return _gctr(round_keys, _inc32(j0), ciphertext)
