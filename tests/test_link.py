"""The share link (the spec, §9.7 The share link): the link's text,
the seal, the gzip member and opening, over the corpus's own `link` cases,
changed in memory."""

import copy
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import aesgcm, carrier, corpus, link  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)


def k(i):
    return copy.deepcopy(SPEC["link"][i])


def ops(name):
    return [copy.deepcopy(c) for c in SPEC["link"] if c["op"] == name]


def link_write_rejects():
    """The `writeRejects` cases of the first form, `host`, `shareId` and `key`:
    the link's writer. The second form, an `envelope` and its `bound`, is the
    envelope's writer (tests/test_line_bound.py)."""
    return [c for c in ops("writeRejects") if "envelope" not in c]


def code(fn):
    try:
        fn()
    except carrier.CarrierError as e:
        return e.code
    return "accepted"


class Seal(unittest.TestCase):
    def test_each_seal_case(self):
        for c in ops("seal"):
            with self.subTest(c["name"]):
                out = link.seal(c["shareId"], bytes.fromhex(c["key"]), bytes.fromhex(c["nonce"]), bytes.fromhex(c["gzip"]))
                self.assertEqual(out.hex(), c["sealed"])
                self.assertEqual(len(out), 12 + len(bytes.fromhex(c["gzip"])) + 16)
                self.assertTrue(corpus.c_link(c)[1])

    def test_the_first_seal_is_the_first_opens_body(self):
        self.assertEqual(k(0)["sealed"], k(3)["sealed"])
        self.assertEqual(k(0)["shareId"], k(3)["shareId"])

    def test_the_ad_is_the_str_of_the_label_and_the_ids_16_bytes(self):
        share_id = k(0)["shareId"]
        self.assertEqual(link.ad(share_id), bytes([13]) + b"dust.share.v0" + bytes.fromhex(share_id.replace("-", "")))

    def test_seal_doesnt_read_its_gzip(self):
        c = k(0)
        out = link.seal(c["shareId"], bytes.fromhex(c["key"]), bytes.fromhex(c["nonce"]), b"not a gzip")
        self.assertEqual(len(out), 12 + 10 + 16)


def plain(c):
    """The gzip member an open case seals, decrypted under its own key and id."""
    sealed = bytes.fromhex(c["sealed"])
    return aesgcm.open(bytes.fromhex(c["key"]), sealed[:12], link.ad(c["shareId"]), sealed[12:])


def gzip_of(i):
    return bytes.fromhex(SPEC["link"][i]["gzip"])


class GzipMember(unittest.TestCase):
    def test_each_malformed_gzip_case_is_refused_by_inflate_member_alone(self):
        for i in range(16, 29):
            c = k(i)
            with self.subTest(c["name"]):
                self.assertEqual(c["error"], "malformedGzip")
                self.assertEqual(code(lambda: link.inflate_member(plain(c))), "malformedGzip")

    def test_each_header_fault_is_in_the_first_ten_bytes(self):
        good = plain(k(3))
        for i in range(16, 20):
            data = plain(k(i))
            with self.subTest(k(i)["name"]):
                self.assertNotEqual(data[:10], good[:10])
                self.assertEqual(code(lambda: link.inflate_member(data)), "malformedGzip")

    def test_any_flag_set_on_a_real_member_is_refused(self):
        data = gzip_of(0)
        self.assertEqual(data[3], 0)
        for bit in range(8):
            flagged = data[:3] + bytes([1 << bit]) + data[4:]
            with self.subTest(bit=bit):
                self.assertEqual(code(lambda: link.inflate_member(flagged)), "malformedGzip")

    def test_mtime_xfl_and_os_are_read_and_ignored(self):
        other = plain(k(5))
        self.assertNotEqual(other[4:10], gzip_of(0)[4:10])
        self.assertEqual(link.inflate_member(other).decode("utf-8"), k(5)["text"])
        data = gzip_of(0)
        self.assertEqual(link.inflate_member(data[:4] + b"\xff" * 6 + data[10:]), link.inflate_member(data))

    def test_each_opens_member_inflates_to_its_text(self):
        for i in range(3, 8):
            c = k(i)
            with self.subTest(c["name"]):
                self.assertEqual(link.inflate_member(plain(c), c.get("bound", link.BOUND)).decode("utf-8"), c["text"])

    def test_fewer_than_18_bytes_is_malformed(self):
        data = gzip_of(0)
        for n in (0, 4, 10, 17):
            with self.subTest(n):
                self.assertEqual(code(lambda: link.inflate_member(data[:n])), "malformedGzip")

    def test_a_cut_stream_or_trailer_is_malformed(self):
        data = gzip_of(0)
        for cut in (1, 4, 8, 9, 20):
            with self.subTest(cut=cut):
                self.assertEqual(code(lambda: link.inflate_member(data[:-cut])), "malformedGzip")

    def test_bytes_repeating_the_trailer_are_refused(self):
        """Input left after the stream ends is refused, even when the
        last eight bytes are the member's own trailer."""
        data = gzip_of(0)
        self.assertEqual(code(lambda: link.inflate_member(data + data[-8:])), "malformedGzip")

    def test_the_bound_at_both_edges(self):
        data = plain(k(7))
        size = len(k(7)["text"].encode("utf-8"))
        self.assertEqual((k(7)["bound"], k(31)["bound"]), (size, size - 1))
        self.assertEqual(len(link.inflate_member(data, size)), size)
        self.assertEqual(code(lambda: link.inflate_member(data, size - 1)), "tooLarge")
        self.assertEqual(code(lambda: link.inflate_member(data, 0)), "tooLarge")
        self.assertEqual(len(link.inflate_member(data)), size)

    def test_past_the_bound_is_too_large_before_the_trailer_is_read(self):
        """Past the bound with a bad CRC-32 is tooLarge; lift the bound
        and the same member is malformedGzip."""
        data = plain(k(36))
        self.assertEqual(code(lambda: link.inflate_member(data, k(36)["bound"])), "tooLarge")
        self.assertEqual(code(lambda: link.inflate_member(data)), "malformedGzip")

    def test_a_crc_or_isize_one_off_is_malformed(self):
        data = gzip_of(0)
        for i in (-8, -5, -4, -1):
            altered = data[:i] + bytes([data[i] ^ 1]) + (data[i + 1:] if i != -1 else b"")
            with self.subTest(i):
                self.assertEqual(code(lambda: link.inflate_member(altered)), "malformedGzip")


def reseal(c, gzip, share_id=None):
    """`gzip` sealed under the corpus's own key and nonce for `c`'s id (or another)."""
    seal = k(0)
    return link.seal(share_id or c["shareId"], bytes.fromhex(seal["key"]), bytes.fromhex(seal["nonce"]), gzip)


def opened(c, sealed=None, bound=None, share_id=None, key=None):
    return code(lambda: link.open(share_id or c["shareId"], bytes.fromhex(key or c["key"]),
                                  bytes.fromhex(c["sealed"]) if sealed is None else sealed,
                                  c.get("bound", link.BOUND) if bound is None else bound))


class Open(unittest.TestCase):
    def test_each_open_case(self):
        for c in ops("open"):
            if corpus._unclaimed(c):
                continue
            with self.subTest(c["name"]):
                if "text" in c:
                    got = link.open(c["shareId"], bytes.fromhex(c["key"]), bytes.fromhex(c["sealed"]),
                                    c.get("bound", link.BOUND))
                    self.assertEqual(got, c["text"])
                else:
                    self.assertEqual(opened(c), c["error"])
                self.assertTrue(corpus.c_link(c)[1])

    def test_seal_and_open_invert_each_other(self):
        sealed = reseal(k(0), gzip_of(0))
        self.assertEqual(sealed.hex(), k(0)["sealed"])
        self.assertEqual(sealed.hex(), k(3)["sealed"])
        self.assertEqual(link.open(k(3)["shareId"], bytes.fromhex(k(3)["key"]), sealed), k(3)["text"])

    def test_the_ad_binds_the_id(self):
        self.assertEqual(k(9)["sealed"], k(3)["sealed"])
        self.assertEqual(k(9)["shareId"], k(2)["shareId"])
        self.assertEqual(opened(k(9)), "unauthentic")
        # Sealed under the other id, the same gzip opens there and nowhere else, to idMismatch:
        # the envelope inside names .link[0]'s id.
        other = reseal(k(0), gzip_of(0), k(2)["shareId"])
        self.assertEqual(other.hex(), k(2)["sealed"])
        self.assertEqual(opened(k(3), sealed=other), "unauthentic")
        self.assertEqual(opened(k(3), sealed=other, share_id=k(2)["shareId"]), "idMismatch")

    def test_unauthentic_comes_first(self):
        cut_and_wrong_key = bytes.fromhex(k(13)["sealed"])
        self.assertEqual(opened(k(3), sealed=cut_and_wrong_key, key=k(8)["key"]), "unauthentic")
        # A header fault sealed under the right key, with no room for any output, is still malformedGzip.
        self.assertEqual(opened(k(16), bound=0), "malformedGzip")
        for n in (0, 12, 27):
            with self.subTest(n):
                self.assertEqual(opened(k(3), sealed=bytes.fromhex(k(3)["sealed"])[:n]), "unauthentic")

    def test_past_the_bound_wins_over_a_bad_trailer_and_lifting_it_shows_the_trailer(self):
        self.assertEqual(opened(k(36)), "tooLarge")
        self.assertEqual(opened(k(36), bound=link.BOUND), "malformedGzip")

    def test_the_bound_at_both_edges_and_its_default(self):
        self.assertEqual(k(7)["sealed"], k(3)["sealed"])
        self.assertEqual(k(31)["sealed"], k(3)["sealed"])
        self.assertEqual(link.open(k(7)["shareId"], bytes.fromhex(k(7)["key"]), bytes.fromhex(k(7)["sealed"]), 1760),
                         k(7)["text"])
        self.assertEqual(opened(k(31)), "tooLarge")
        self.assertNotIn("bound", k(3))
        self.assertEqual(link.open(k(3)["shareId"], bytes.fromhex(k(3)["key"]), bytes.fromhex(k(3)["sealed"])),
                         k(3)["text"])
        self.assertEqual(link.BOUND, 2**25)

    def test_bytes_repeating_the_trailer_are_malformed_once_opened(self):
        data = gzip_of(0)
        self.assertEqual(opened(k(3), sealed=reseal(k(3), data + data[-8:])), "malformedGzip")

    def test_the_envelopes_own_refusal_comes_before_id_mismatch(self):
        refused = plain(k(37))
        self.assertEqual(opened(k(37), sealed=reseal(k(37), refused, k(2)["shareId"]), share_id=k(2)["shareId"]),
                         "unsupportedVersion")

    def test_an_envelope_under_its_own_id_opens_and_under_another_is_id_mismatch(self):
        inner = plain(k(39))
        self.assertEqual(opened(k(39)), "idMismatch")
        self.assertEqual(opened(k(3), sealed=reseal(k(3), inner)), "accepted")


class LinkText(unittest.TestCase):
    def test_each_write_case_parses_back_to_its_inputs(self):
        for c in ops("write"):
            with self.subTest(c["name"]):
                self.assertEqual(link.write(c["host"], c["shareId"], c["key"]), c["text"])
                self.assertEqual(link.parse(c["text"]), {"host": c["host"], "shareId": c["shareId"], "key": c["key"]})

    def test_each_parse_case_writes_back_to_its_text(self):
        for c in ops("parse"):
            with self.subTest(c["name"]):
                self.assertEqual(link.parse(c["text"]), {"host": c["host"], "shareId": c["shareId"], "key": c["key"]})
                self.assertEqual(link.write(c["host"], c["shareId"], c["key"]), c["text"])

    def test_the_host_keeps_its_port(self):
        c = k(45)
        self.assertEqual(c["host"], "localhost:8080")
        self.assertEqual(link.parse(c["text"])["host"], "localhost:8080")

    def test_each_rejects_case_and_only_it_is_refused_with_its_code(self):
        for c in ops("parseRejects"):
            with self.subTest(c["name"]):
                self.assertEqual(code(lambda: link.parse(c["text"])), c["error"])
                self.assertTrue(corpus.c_link(c)[1])
        for c in link_write_rejects():
            with self.subTest(c["name"]):
                self.assertEqual(code(lambda: link.write(c["host"], c["shareId"], c["key"])), c["error"])
                self.assertTrue(corpus.c_link(c)[1])

    def test_a_key_differing_only_in_its_unused_bits_is_refused(self):
        good, bad = k(41)["text"], k(72)["text"]
        self.assertEqual(good[:-1], bad[:-1])
        self.assertNotEqual(good[-1], bad[-1])
        self.assertEqual(link.parse(good)["key"], k(41)["key"])
        self.assertEqual(code(lambda: link.parse(bad)), "malformedLink")
        # Each of the other three spellings of the same last six bits' top four is refused too.
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
        base = alphabet.index(good[-1]) & ~3
        for low in (1, 2, 3):
            text = good[:-1] + alphabet[base | low]
            with self.subTest(text[-1]):
                self.assertEqual(code(lambda: link.parse(text)), "malformedLink")

    def test_write_and_parse_share_one_host_and_id_check(self):
        host = k(46)["host"]
        good = k(41)
        self.assertEqual(code(lambda: link.write(host, good["shareId"], good["key"])), "invalidValue")
        text = good["text"].replace("https://" + good["host"] + "/", "https://" + host + "/", 1)
        self.assertNotEqual(text, good["text"])
        self.assertEqual(code(lambda: link.parse(text)), "malformedLink")
        # Each writeRejects input, put into a real link's text, is malformedLink.
        for c in link_write_rejects():
            text = "https://" + c["host"] + "/r/" + c["shareId"] + good["text"][good["text"].index("#"):]
            with self.subTest(c["name"]):
                self.assertEqual(code(lambda: link.parse(text)), "malformedLink")

    def test_writes_refusal_of_a_key_that_isnt_32_bytes_of_lowercase_hex(self):
        c = k(40)
        for key in (c["key"][:-2], c["key"] + "00", c["key"].upper(), "", c["key"][:-1] + "g"):
            with self.subTest(key):
                self.assertEqual(code(lambda: link.write(c["host"], c["shareId"], key)), "invalidValue")

    def test_misfits_in_reading_order(self):
        text = k(41)["text"]
        i = text.index("/r/")
        for bad in (text.replace("https://", "https:/", 1),
                    text[:i] + ":" + text[i:],                  # an empty port
                    text[:i] + ":443x" + text[i:],
                    text[:8] + "a@" + text[8:],
                    text[:i] + "?x" + text[i:],
                    text.replace("#", "?#", 1),
                    text.replace("/r/", "/r//", 1),
                    text.replace("#", "/#", 1),
                    text + "#",
                    text[:-1] + "=",
                    "https://dust.md"):
            with self.subTest(bad):
                self.assertEqual(code(lambda: link.parse(bad)), "malformedLink")

    def test_an_unclaimed_tag_skips_every_link_case_first(self):
        spec = copy.deepcopy(SPEC)
        for c in spec["link"]:
            c["requires"] = ["linkFuture"]
            c["op"] = "neverBuilt"
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "record.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(spec, f)
            rows = corpus.run(path)
        link_rows = [r for r in rows if r[0].startswith("link/")]
        self.assertEqual(len(link_rows), 74)
        self.assertTrue(all(r[4] == "SKIPPED: requires linkFuture" for r in link_rows))


if __name__ == "__main__":
    unittest.main()
