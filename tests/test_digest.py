"""The daily digest (the spec, §8 The daily digest): leaves,
the tree, paths, the proof, the header and the stamp, over the corpus's own
`digest` cases changed in memory."""

import copy
import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import codec, corpus, digest, ed25519, outputs  # noqa: E402

with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
    SPEC = json.load(f)

# The key the corpus publishes for the digest's notes (record.json's `note`);
# only tests read it, to show the real notes are genuinely signed.
DIGEST_KEY = bytes.fromhex("d759793bbc13a2819a827c76adb6fba8a49aee007f49f2d0992d99b825ad2c48")


def d(i):
    return copy.deepcopy(SPEC["digest"][i])


def handled(c):
    """(ok, actual) as the runner reads the case."""
    _, ok, _, actual = corpus.c_digest(c)
    return ok, json.loads(actual)


def leaf_of(c):
    return digest.leaf(bytes.fromhex(c["note"]), bytes.fromhex(c["signature"]), c["day"])


class Refused:
    def __enter__(self):
        self.code = None
        return self

    def __exit__(self, kind, e, tb):
        if kind is None:
            raise AssertionError("accepted")
        if not issubclass(kind, digest.DigestRefusal):
            return False
        self.code = e.code
        return True


def code(fn):
    with Refused() as r:
        fn()
    return r.code


class Leaf(unittest.TestCase):
    def test_each_leaf_case_reads_as_expected(self):
        for i in range(0, 11):
            with self.subTest(i):
                self.assertTrue(handled(d(i))[0])

    def test_refusal_names(self):
        self.assertEqual(code(lambda: leaf_of(d(6))), "noteMalformed")  # another version
        self.assertEqual(code(lambda: leaf_of(d(9))), "noteMalformed")  # a short signature
        self.assertEqual(code(lambda: leaf_of(d(4))), "offDay")

    def test_malformed_is_judged_before_the_day(self):
        c = d(10)
        note = codec.parse_note(bytes.fromhex(c["note"]))
        self.assertNotEqual(note["serverTime"] // 86400, c["day"])
        self.assertNotEqual(len(bytes.fromhex(c["signature"])), 64)
        self.assertEqual(code(lambda: leaf_of(c)), "noteMalformed")

    def test_the_day_at_both_edges(self):
        for i in (3, 2):
            c = d(i)
            self.assertEqual(leaf_of(c).hex(), c["expected"]["leaf"])
        self.assertEqual(codec.parse_note(bytes.fromhex(d(3)["note"]))["serverTime"], 20775 * 86400)
        self.assertEqual(codec.parse_note(bytes.fromhex(d(2)["note"]))["serverTime"], 20776 * 86400 - 1)
        for i in (4, 5):
            self.assertEqual(code(lambda: leaf_of(d(i))), "offDay")
        for day in (20774, 20776):
            c = d(0)
            c["day"] = day
            self.assertEqual(code(lambda: leaf_of(c)), "offDay")

    def test_signatures_stay_unchecked(self):
        self.assertEqual(codec.key_id(DIGEST_KEY).hex(), "376cda1c55a37562")
        for i in range(0, 7):
            c = d(i)
            with self.subTest(i):
                self.assertTrue(ed25519.verify(DIGEST_KEY, bytes.fromhex(c["note"]), bytes.fromhex(c["signature"])))
        c = d(0)
        c["signature"] = d(1)["signature"]
        self.assertFalse(ed25519.verify(DIGEST_KEY, bytes.fromhex(c["note"]), bytes.fromhex(c["signature"])))
        swapped = leaf_of(c).hex()
        self.assertNotEqual(swapped, d(0)["expected"]["leaf"])
        self.assertEqual(len(swapped), 64)


class Tree(unittest.TestCase):
    def tree(self, c):
        paths, top = digest.tree(c["day"], [bytes.fromhex(x) for x in c["leaves"]])
        return [p.hex() for p in paths], top.hex()

    def test_each_tree_node_and_root_case(self):
        for i in range(11, 22):
            with self.subTest(i):
                self.assertTrue(handled(d(i))[0])

    def test_promoted_nodes(self):
        for i in (19, 20):
            c = d(i)
            self.assertEqual(self.tree(c), (c["paths"], c["root"]))
        # the fifth leaf's path is one step: promoted at two levels
        self.assertEqual(self.tree(d(20))[0][4][:2], "01")

    def test_duplicates_count_once_and_leaves_sort(self):
        self.assertEqual(self.tree(d(21)), (d(19)["paths"], d(19)["root"]))
        c = d(20)
        c["leaves"] = list(reversed(c["leaves"]))
        c["leaves"] = c["leaves"][2:] + c["leaves"][:2]
        self.assertEqual(self.tree(c), (d(20)["paths"], d(20)["root"]))

    def test_a_lone_leaf_is_its_own_top(self):
        c = d(17)
        top = bytes.fromhex(c["leaves"][0])
        self.assertEqual(digest.root(c["day"], 1, top).hex(), c["root"])

    def test_the_encodings_compare_whole(self):
        c = d(19)
        c["paths"] = c["paths"][:2]
        self.assertFalse(handled(c)[0])
        c = d(11)
        c["node"] = c["node"].upper()
        self.assertFalse(handled(c)[0])


def walk(c):
    return digest.path(c["day"], c["leafCount"], bytes.fromhex(c["leaf"]), bytes.fromhex(c["path"]))


class Path(unittest.TestCase):
    def test_each_path_case_reads_as_expected(self):
        for i in range(22, 42):
            with self.subTest(i):
                self.assertTrue(handled(d(i))[0])

    def test_refusal_name(self):
        for i in range(29, 42):
            with self.subTest(i):
                self.assertEqual(code(lambda: walk(d(i))), "pathMalformed")

    def test_a_promoted_node_takes_no_step(self):
        for i in (24, 27):
            c = d(i)
            self.assertEqual(bytes.fromhex(c["path"])[0], 1)  # one step
            index, top = walk(c)
            self.assertEqual({"index": index, "root": top.hex()}, c["expected"])
        self.assertEqual(code(lambda: walk(d(31))), "pathMalformed")  # a step where the node is promoted

    def test_both_sides(self):
        c = d(23)
        sides = [bytes.fromhex(c["path"])[1], bytes.fromhex(c["path"])[34]]
        self.assertEqual(sides, [0x00, 0x01])
        self.assertEqual(walk(c)[0], 1)
        c = d(26)
        raw = bytes.fromhex(c["path"])
        self.assertEqual([raw[1], raw[34], raw[67]], [0x00, 0x00, 0x01])
        self.assertEqual(walk(c)[0], 3)

    def test_every_tree_path_walks_back_to_its_root(self):
        for i in (17, 18, 19, 20):
            c = d(i)
            leaves = sorted(set(bytes.fromhex(x) for x in c["leaves"]))
            for n, (leaf_value, p) in enumerate(zip(leaves, c["paths"])):
                with self.subTest((i, n)):
                    self.assertEqual(digest.path(c["day"], len(leaves), leaf_value, bytes.fromhex(p)),
                                     (n, bytes.fromhex(c["root"])))


def proof_of(c):
    return digest.read_proof(bytes.fromhex(c["root"]), bytes.fromhex(c["proof"]))


class Proof(unittest.TestCase):
    def test_refusal_names(self):
        for i in range(54, 72):
            c = d(i)
            with self.subTest(i):
                self.assertEqual(code(lambda: proof_of(c)), c["expected"]["refusal"])

    def test_the_real_proof_ends_on_its_headers_merkle_root(self):
        c = d(74)
        self.assertEqual(proof_of(c), bytes.fromhex(c["header"])[36:68])

    def test_the_op_bound_is_checked_before_the_ops_byte(self):
        c = d(68)  # 1,024 ops, then an unknown byte
        self.assertEqual(code(lambda: proof_of(c)), "proofMalformed")
        c["proof"] = c["proof"][2:]  # one op fewer: the unknown byte is judged
        self.assertEqual(code(lambda: proof_of(c)), "proofUnsupported")

    def test_1024_ops_and_a_4096_byte_message_read(self):
        c = d(72)
        raw = bytes.fromhex(c["proof"])
        self.assertEqual(raw[:3].hex(), "f0e01f")  # 32 + 4,064 bytes
        self.assertEqual(len(proof_of(c)), 32)
        c = d(67)  # one op more
        self.assertEqual(code(lambda: proof_of(c)), "proofMalformed")

    def test_an_attestation_is_read_whole_before_its_tag(self):
        self.assertEqual(code(lambda: proof_of(d(56))), "proofUnsupported")  # a whole pending attestation
        self.assertEqual(code(lambda: proof_of(d(69))), "proofMalformed")  # cut short

    def test_a_byte_after_the_attestation(self):
        c = d(74)
        c["proof"] += "08"
        self.assertEqual(code(lambda: proof_of(c)), "proofMalformed")


def stamp_of(c):
    return digest.stamp(bytes.fromhex(c["root"]), bytes.fromhex(c["proof"]), bytes.fromhex(c["header"]))


def bits(c):
    return int.from_bytes(bytes.fromhex(c["header"])[72:76], "little")


def work(c):
    return int.from_bytes(codec.H(codec.H(bytes.fromhex(c["header"]))), "little")


class Stamp(unittest.TestCase):
    def test_each_stamp_case_reads_as_expected(self):
        names = set()
        for i in range(42, 77):
            c = d(i)
            with self.subTest(i):
                self.assertTrue(handled(c)[0])
            names.add(c["expected"].get("refusal"))
        self.assertEqual(names, {None, "headerMalformed", "headerWork", "headerBelowMinimum", "proofMismatch",
                                 "proofUnsupported", "proofMalformed"})

    def test_the_real_proof(self):
        out = stamp_of(d(74))
        self.assertEqual(out, {"blockTime": 1795035303,
                               "blockHash": "00000000000000000000fcb736af098ea1de62831d701543377400272d5cb2d0"})
        self.assertTrue(handled(d(74))[0])
        self.assertEqual(sorted(handled(d(74))[1]), ["blockHash", "blockTime"])  # no height

    def test_the_chain_end_to_end(self):
        leaves = [leaf_of(d(i)) for i in range(0, 3)]
        paths, top = digest.tree(20775, leaves)
        self.assertEqual(([p.hex() for p in paths], top.hex()), (d(19)["paths"], d(19)["root"]))
        self.assertTrue(top.hex().startswith("522104bd"))
        for n, (leaf_value, p) in enumerate(zip(sorted(leaves), paths)):
            self.assertEqual(digest.path(20775, 3, leaf_value, p), (n, top))
        c = d(74)
        self.assertEqual(c["root"], top.hex())
        self.assertEqual(digest.stamp(top, bytes.fromhex(c["proof"]), bytes.fromhex(c["header"]))["blockHash"],
                         c["expected"]["blockHash"])

    def test_the_proof_is_read_before_the_header(self):
        c = d(73)
        self.assertEqual(len(bytes.fromhex(c["header"])), 10)
        self.assertEqual(code(lambda: stamp_of(c)), "proofUnsupported")
        c = d(74)
        c["proof"] += "08"
        c["header"] = c["header"][:-2]
        self.assertEqual(code(lambda: stamp_of(c)), "proofMalformed")
        c = d(74)
        c["header"] = c["header"][:-2]
        self.assertEqual(code(lambda: stamp_of(c)), "headerMalformed")

    def test_work_is_checked_before_the_pin(self):
        a, b = d(44), d(42)
        self.assertEqual(bits(a), 0x207FFFFF)
        self.assertEqual(bits(b), 0x207FFFFF)
        target = digest.compact_target(0x207FFFFF)
        self.assertTrue(2**254 < target < 2**255)
        self.assertGreater(work(a), target)
        self.assertLessEqual(work(b), target)
        self.assertEqual(code(lambda: stamp_of(a)), "headerWork")
        self.assertEqual(code(lambda: stamp_of(b)), "headerBelowMinimum")
        c = d(76)  # the real header, one nonce bit flipped
        self.assertLessEqual(digest.compact_target(bits(c)), digest.MAX_TARGET)
        self.assertEqual(code(lambda: stamp_of(c)), "headerWork")
        c = d(45)  # at the pin, its hash missing it
        self.assertEqual(digest.compact_target(bits(c)), digest.MAX_TARGET)
        self.assertEqual(code(lambda: stamp_of(c)), "headerWork")

    def test_the_pin_is_checked_before_the_result(self):
        for i in (43, 72):
            c = d(i)
            with self.subTest(i):
                self.assertNotEqual(proof_of(c), bytes.fromhex(c["header"])[36:68])
                self.assertTrue(digest.below_minimum(digest.compact_target(bits(c))))
                self.assertEqual(code(lambda: stamp_of(c)), "headerBelowMinimum")

    def test_the_result_is_compared_whole(self):
        c = next(c for c in SPEC["digest"] if c["op"] == "stamp" and "blockHash" in c["expected"])
        result = proof_of(c)
        easy = (0x207FFFFF).to_bytes(4, "little")

        def stamp_under(merkle):
            header = next(h for h in (bytes(36) + merkle + bytes(4) + easy + n.to_bytes(4, "little") for n in range(64))
                          if int.from_bytes(codec.H(codec.H(h)), "little") <= digest.compact_target(0x207FFFFF))
            return digest.stamp(bytes.fromhex(c["root"]), bytes.fromhex(c["proof"]), header)

        # A header that meets the pinned work can't be made here, so the pin is lifted to reach the comparison.
        with mock.patch.object(digest, "MAX_TARGET", 2**255):
            self.assertEqual(stamp_under(result)["blockTime"], 0)
            self.assertEqual(code(lambda: stamp_under(result[:-1] + bytes([result[-1] ^ 1]))), "proofMismatch")

    def test_the_pin(self):
        self.assertEqual(digest.MAX_TARGET, 2**179)
        self.assertEqual(digest.compact_target(0x17080000), 2**179)
        self.assertFalse(digest.below_minimum(2**179))
        self.assertTrue(digest.below_minimum(2**179 + 1))

    def test_the_compact_target(self):
        for i in range(46, 54):
            c = d(i)
            with self.subTest(i):
                self.assertEqual(code(lambda: stamp_of(c)), "headerMalformed")
        self.assertEqual(code(lambda: digest.compact_target(bits(d(51)))), "headerMalformed")  # rounds to 0


class OutputShapes(unittest.TestCase):
    def test_an_unknown_key_is_ignored(self):
        self.assertTrue(outputs.match(outputs.DIGEST_LEAF, {"leaf": "ab", "x": 1}, {"leaf": "ab"}))
        self.assertTrue(outputs.match(outputs.DIGEST_PATH, {"index": 0, "root": "ab", "x": 1},
                                      {"index": 0, "root": "ab"}))
        self.assertTrue(outputs.match(outputs.DIGEST_STAMP, {"blockTime": 1, "blockHash": "ab", "x": 1},
                                      {"blockTime": 1, "blockHash": "ab"}))
        self.assertTrue(outputs.match(outputs.DIGEST_STAMP, {"refusal": "headerWork", "x": 1},
                                      {"refusal": "headerWork"}))

    def test_a_refusal_never_reads_as_a_computed_value(self):
        for shape, computed in ((outputs.DIGEST_LEAF, {"leaf": "ab"}),
                                (outputs.DIGEST_PATH, {"index": 0, "root": "ab"}),
                                (outputs.DIGEST_STAMP, {"blockTime": 1, "blockHash": "ab"})):
            self.assertFalse(outputs.match(shape, {"refusal": "x"}, computed))
            self.assertFalse(outputs.match(shape, computed, {"refusal": "x"}))

    def test_a_missing_key_fails(self):
        self.assertFalse(outputs.match(outputs.DIGEST_STAMP, {"blockTime": 1},
                                       {"blockTime": 1, "blockHash": "ab"}))
        self.assertFalse(outputs.match(outputs.DIGEST_STAMP, {"blockTime": 1, "blockHash": "ab"},
                                       {"blockTime": 1, "blockHash": "ab", "height": 976483}))


if __name__ == "__main__":
    unittest.main()
