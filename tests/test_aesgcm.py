"""AES-256-GCM (FIPS 197, NIST SP 800-38D) as aesgcm.py writes it. The vectors
are FIPS 197's Appendix C.3 and the corpus's own `link` seal cases; nothing
here is a ciphertext or tag made by hand."""

import copy
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import aesgcm, link  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)


def k(i):
    return copy.deepcopy(SPEC["link"][i])


def parts(c):
    sealed = bytes.fromhex(c["sealed"])
    return bytes.fromhex(c["key"]), sealed[:12], link.ad(c["shareId"]), sealed[12:]


class AES256(unittest.TestCase):
    def test_fips_197_appendix_c3(self):
        rk = aesgcm.expand_key(bytes(range(32)))
        out = aesgcm.encrypt_block(rk, bytes.fromhex("00112233445566778899aabbccddeeff"))
        self.assertEqual(out.hex(), "8ea2b7ca516745bfeafc49904b496089")

    def test_the_sbox_is_a_permutation_from_fips_197s_definition(self):
        self.assertEqual(sorted(aesgcm.SBOX), list(range(256)))
        self.assertEqual(aesgcm.SBOX[0x00], 0x63)
        self.assertEqual(aesgcm.SBOX[0x53], 0xED)  # FIPS 197, 5.1.1's example

    def test_the_key_schedule_has_15_round_keys_and_starts_with_the_key(self):
        rk = aesgcm.expand_key(bytes(range(32)))
        self.assertEqual(len(rk), 15)
        self.assertEqual(rk[0] + rk[1], bytes(range(32)))

    def test_a_key_that_isnt_32_bytes_is_refused(self):
        for n in (0, 16, 24, 31, 33):
            with self.subTest(n), self.assertRaises(ValueError):
                aesgcm.expand_key(bytes(n))


class GCM(unittest.TestCase):
    def test_each_seal_case(self):
        for c in (k(0), k(1), k(2)):
            with self.subTest(c["name"]):
                key, nonce = bytes.fromhex(c["key"]), bytes.fromhex(c["nonce"])
                out = nonce + aesgcm.seal(key, nonce, link.ad(c["shareId"]), bytes.fromhex(c["gzip"]))
                self.assertEqual(out.hex(), c["sealed"])

    def test_the_ciphertext_is_the_plaintexts_length_and_the_tag_follows_once(self):
        for c in (k(0), k(1), k(2)):
            with self.subTest(c["name"]):
                self.assertEqual(len(bytes.fromhex(c["sealed"])), 12 + len(bytes.fromhex(c["gzip"])) + 16)

    def test_open_inverts_seal(self):
        for c in (k(0), k(1), k(2)):
            with self.subTest(c["name"]):
                self.assertEqual(aesgcm.open(*parts(c)), bytes.fromhex(c["gzip"]))

    def test_a_changed_byte_anywhere_or_a_changed_input_doesnt_verify(self):
        key, nonce, ad, body = parts(k(0))
        for i in (0, len(body) // 2, len(body) - 17, len(body) - 16, len(body) - 1):
            altered = body[:i] + bytes([body[i] ^ 1]) + body[i + 1:]
            with self.subTest(byte=i), self.assertRaises(aesgcm.Unauthentic):
                aesgcm.open(key, nonce, ad, altered)
        for args in ((key[:-1] + b"\x00", nonce, ad, body), (key, nonce[:-1] + b"\x00", ad, body),
                     (key, nonce, ad + b"\x00", body), (key, nonce, ad, body[:-1]), (key, nonce, ad, body[:15])):
            with self.subTest(args=[len(a) for a in args]), self.assertRaises(aesgcm.Unauthentic):
                aesgcm.open(*args)

    def test_the_ad_binds_the_id(self):
        self.assertEqual(k(0)["gzip"], k(2)["gzip"])
        self.assertNotEqual(k(0)["shareId"], k(2)["shareId"])
        self.assertNotEqual(k(0)["sealed"], k(2)["sealed"])
        # The ciphertext is the same keystream; only the tag differs.
        self.assertEqual(k(0)["sealed"][:-32], k(2)["sealed"][:-32])
        key, nonce, _, body = parts(k(0))
        with self.assertRaises(aesgcm.Unauthentic):
            aesgcm.open(key, nonce, link.ad(k(2)["shareId"]), body)

    def test_what_was_sealed_under_no_ad_opens_under_no_other(self):
        key, nonce, ad, _ = parts(k(0))
        sealed = aesgcm.seal(key, nonce, b"", b"words")
        self.assertEqual(aesgcm.open(key, nonce, b"", sealed), b"words")
        with self.assertRaises(aesgcm.Unauthentic):
            aesgcm.open(key, nonce, ad, sealed)

    def test_an_empty_plaintext_seals_to_a_tag_alone_and_opens(self):
        key, nonce, ad, _ = parts(k(0))
        sealed = aesgcm.seal(key, nonce, ad, b"")
        self.assertEqual(len(sealed), 16)
        self.assertEqual(aesgcm.open(key, nonce, ad, sealed), b"")

    def test_a_nonce_that_isnt_12_bytes_is_refused(self):
        key = bytes.fromhex(k(0)["key"])
        for n in (0, 8, 11, 13, 16):
            with self.subTest(n), self.assertRaises(ValueError):
                aesgcm.seal(key, bytes(n), b"", b"")

    def test_inc32_wraps_the_low_32_bits_only(self):
        block = bytes(range(12)) + b"\xff\xff\xff\xff"
        self.assertEqual(aesgcm._inc32(block), bytes(range(12)) + b"\x00\x00\x00\x00")
        self.assertEqual(aesgcm._inc32(bytes(16))[12:], b"\x00\x00\x00\x01")

    def test_gf_multiplication_by_one_is_the_identity_in_the_standards_bit_order(self):
        one = 1 << 127  # the block 80 00 .. 00: bit 0, the leftmost, set
        for x in (0, 1, one, 0x0123456789ABCDEF0123456789ABCDEF):
            with self.subTest(x):
                self.assertEqual(aesgcm._gf_mul(x, one), x)
                self.assertEqual(aesgcm._gf_mul(one, x), x)


if __name__ == "__main__":
    unittest.main()
