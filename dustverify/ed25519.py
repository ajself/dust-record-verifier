"""Ed25519 (RFC 8032, section 5.1), pure Python, standard library only.

Written from the RFC's text, made strict as the spec's §4.3 Witness notes
requires: a public key A or a signature's R must be the
one canonical encoding of its point (5.1.3's decoding, which refuses y >= p
and x = 0 with the sign bit set) and must not be one of the eight small-order
points, and the group equation is the cofactorless [S]B = R + [k]A. Key
generation and signing (5.1.5, 5.1.6) exist only so the RFC 8032 section 7.1
vectors can be checked end to end; the Writing Record never needs to sign.
"""

import functools
import hashlib

p = 2**255 - 19
d = (-121665 * pow(121666, p - 2, p)) % p
L = 2**252 + 27742317777372353535851937790883648493  # group order


def _sha512(data):
    return hashlib.sha512(data).digest()


# Points are extended homogeneous coordinates (X, Y, Z, T), x = X/Z, y = Y/Z, x*y = T/Z.
_IDENTITY = (0, 1, 1, 0)

def _add(P, Q):
    A = (P[1] - P[0]) * (Q[1] - Q[0]) % p
    B = (P[1] + P[0]) * (Q[1] + Q[0]) % p
    C = 2 * P[3] * Q[3] * d % p
    D = 2 * P[2] * Q[2] % p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % p, G * H % p, F * G % p, E * H % p)


def _double(P):
    A = P[0] * P[0] % p
    B = P[1] * P[1] % p
    C = 2 * P[2] * P[2] % p
    H = A + B
    E = H - (P[0] + P[1]) ** 2
    G = A - B
    F = C + G
    return (E * F % p, G * H % p, F * G % p, E * H % p)


def _mul(s, P):
    Q = _IDENTITY
    while s > 0:
        if s & 1:
            Q = _add(Q, P)
        P = _double(P)
        s >>= 1
    return Q


def _equal(P, Q):
    # x1/z1 == x2/z2 and y1/z1 == y2/z2
    if (P[0] * Q[2] - Q[0] * P[2]) % p != 0:
        return False
    return (P[1] * Q[2] - Q[1] * P[2]) % p == 0


_SQRT_M1 = pow(2, (p - 1) // 4, p)


def _recover_x(y, sign):
    """Section 5.1.3, steps 2-4. Returns None when decoding fails."""
    if y >= p:
        return None
    x2 = (y * y - 1) * pow(d * y * y + 1, p - 2, p) % p
    if x2 == 0:
        if sign:
            return None
        return 0
    x = pow(x2, (p + 3) // 8, p)
    if (x * x - x2) % p != 0:
        x = x * _SQRT_M1 % p
    if (x * x - x2) % p != 0:
        return None
    if (x & 1) != sign:
        x = p - x
    return x


_GY = 4 * pow(5, p - 2, p) % p
_GX = _recover_x(_GY, 0)
B = (_GX, _GY, 1, _GX * _GY % p)


def _compress(P):
    zinv = pow(P[2], p - 2, p)
    x = P[0] * zinv % p
    y = P[1] * zinv % p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decompress(s):
    if len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    x = _recover_x(y, sign)
    if x is None:
        return None
    return (x, y, 1, x * y % p)


def _small_order(P):
    """True for the eight points of order dividing 8: [8]P is the identity."""
    return _equal(_mul(8, P), _IDENTITY)


def _decode_strict(s):
    """A point from its canonical encoding, or None for a non-canonical or
    small-order one."""
    P = _decompress(s)
    if P is None or _small_order(P):
        return None
    return P


def _secret_expand(secret):
    if len(secret) != 32:
        raise ValueError("secret key must be 32 bytes")
    h = _sha512(secret)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def public_key(secret):
    a, _ = _secret_expand(secret)
    return _compress(_mul(a, B))


def sign(secret, message):
    a, prefix = _secret_expand(secret)
    A = _compress(_mul(a, B))
    r = int.from_bytes(_sha512(prefix + message), "little") % L
    R = _compress(_mul(r, B))
    k = int.from_bytes(_sha512(R + A + message), "little") % L
    S = (r + k * a) % L
    return R + int.to_bytes(S, 32, "little")


def verify(public, message, signature):
    """True only for a valid signature. Never raises: anything that isn't
    bytes is refused.

    The format's checks come first (the spec, §4.3 Witness notes): a
    32-byte public key, a 64-byte signature, S below L, and A and R each the
    canonical encoding of a point outside the small-order subgroup.
    """
    if not isinstance(public, (bytes, bytearray)) or len(public) != 32:
        return False
    if not isinstance(signature, (bytes, bytearray)) or len(signature) != 64:
        return False
    if not isinstance(message, (bytes, bytearray)):
        return False
    return _verify(bytes(public), bytes(message), bytes(signature))


# One file is checked against the same notes at more than one step, and each
# check costs two scalar multiplications.
@functools.lru_cache(maxsize=4096)
def _verify(public, message, signature):
    S = int.from_bytes(signature[32:], "little")
    if S >= L:
        return False
    A = _decode_strict(public)
    if A is None:
        return False
    R = _decode_strict(signature[:32])
    if R is None:
        return False
    k = int.from_bytes(_sha512(signature[:32] + public + message), "little") % L
    return _equal(_mul(S, B), _add(R, _mul(k, A)))
