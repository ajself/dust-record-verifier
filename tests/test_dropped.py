"""Step 5's dropped stretches (the spec, §5.4.5 Step 5), on the
rules the spec states outright, over the bundle of the corpus's first
dropped-stretch case with ledger notes signed here."""

import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from dustverify import codec, ed25519  # noqa: E402
from dustverify.verify import verify  # noqa: E402

SECRET = bytes(range(32))
PUBLIC = ed25519.public_key(SECRET)


def _case():
    with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
        cases = json.load(f)["verify"]
    return next(c for c in cases if c["name"].startswith("a dropped stretch: a confirmed ledger note"))


class Dropped(unittest.TestCase):
    def setUp(self):
        c = _case()
        self.bundle, self.viewer = c["bundle"], c["viewerUserId"]
        self.keys = list(c["keys"]) + [PUBLIC.hex()]
        self.stream = self.bundle["streams"][0]["streamId"]
        self.last = max(cp["idx"] for cp in self.bundle["streams"][0]["checkpoints"])

    def note(self, n, idx, server_time, confirmed=1, domain="dust.witness.v0"):
        data = codec.encode_note({
            "keyId": codec.key_id(PUBLIC).hex(), "noteId": "00000000-0000-4000-8000-%012x" % n,
            "acctTag": codec.account_tag(codec.uuid_bytes(self.viewer),
                                         codec.uuid_bytes(self.bundle["recordId"])).hex(),
            "recordId": self.bundle["recordId"], "streamId": self.stream, "idx": idx,
            "checkpointHash": "ab" * 32, "serverTime": server_time}, domain)
        return {"hex": data.hex(), "signature": ed25519.sign(SECRET, data).hex(),
                "confirmedAt": confirmed}

    def dropped(self, ledger):
        return verify(self.bundle, self.keys, self.viewer, ledger)["dropped"]

    def test_the_last_walked_checkpoint_itself_is_no_stretch_and_the_next_idx_is(self):
        self.assertEqual(self.dropped([self.note(1, self.last, 5)]), [])
        got = self.dropped([self.note(1, self.last + 1, 5)])
        self.assertEqual([(d["streamId"], d["idx"], d["serverTime"]) for d in got], [(self.stream, self.last, 5)])

    def test_ledger_order_never_changes_which_note_names_the_stretch(self):
        a, b = self.note(1, self.last + 2, 9), self.note(2, self.last + 5, 3)
        self.assertEqual(self.dropped([a, b]), self.dropped([b, a]))
        self.assertEqual(self.dropped([a, b])[0]["noteId"], "00000000-0000-4000-8000-000000000002")

    def test_any_confirmation_time_counts_and_only_null_withholds_it(self):
        self.assertEqual(len(self.dropped([self.note(1, self.last + 1, 5, confirmed=0)])), 1)
        self.assertEqual(self.dropped([self.note(1, self.last + 1, 5, confirmed=None)]), [])

    def test_a_note_under_another_version_is_no_stretch(self):
        self.assertEqual(self.dropped([self.note(1, self.last + 1, 5, domain="dust.witness.v1")]), [])

    def test_a_ledger_changes_no_finding_verdict_or_coverage(self):
        with_ledger = verify(self.bundle, self.keys, self.viewer, [self.note(1, 1, 0), self.note(2, self.last + 1, 0)])
        without = verify(self.bundle, self.keys, self.viewer, None)
        for key in ("findings", "notes", "coverage"):
            self.assertEqual(with_ledger[key], without[key])
        self.assertEqual(without["dropped"], [])


if __name__ == "__main__":
    unittest.main()
