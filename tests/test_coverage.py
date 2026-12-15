"""Step 5's coverage choice (the spec, §5.4.5 Step 5): the one-pass
`_coverage` against the rule applied note by note, on small random records."""

import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from dustverify import verify  # noqa: E402


class Checkpoint:
    def __init__(self, minute):
        self.has_minute = minute is not None
        self.raw = {"minute": minute}


class Stream:
    def __init__(self, stream_id, copies):
        self.stream_id = stream_id
        self.verified_copies = copies


def by_the_rule(states, witnessed):
    """For each verified checkpoint, the stream's witnessed note at or past its
    idx with the earliest serverTime, ties to the lower idx, then the lower noteId."""
    out = []
    for st in states:
        for idx in sorted(st.verified_copies):
            cp = st.verified_copies[idx]
            reach = [w for w in witnessed if w[0] == st.stream_id and w[1] >= idx]
            best = min(reach, key=lambda w: (w[2], w[1], w[3])) if reach else None
            out.append({"streamId": st.stream_id, "idx": idx, "minute": cp.raw["minute"] if cp.has_minute else None,
                        "noteId": best[3] if best else None, "serverTime": best[2] if best else None,
                        "attest": best[4] if best else False})
    return out


class Coverage(unittest.TestCase):
    def test_it_chooses_as_the_rule_does(self):
        rnd = random.Random(1)
        for trial in range(2000):
            states, witnessed = [], []
            for sid in "abc"[:rnd.randint(1, 3)]:
                idxs = rnd.sample(range(1, 12), rnd.randint(0, 8))
                states.append(Stream(sid, {i: Checkpoint(rnd.choice([None, 5])) for i in idxs}))
                for _ in range(rnd.randint(0, 8)):
                    witnessed.append((rnd.choice("abcz"), rnd.randint(0, 13), rnd.randint(1, 4),
                                      "%02x" % rnd.randint(0, 9), rnd.random() < .5))
            self.assertEqual(verify._coverage(states, witnessed), by_the_rule(states, witnessed), trial)

    def test_a_long_stream_is_covered_from_end_to_end(self):
        n = 20000
        stream = Stream("s", {i: Checkpoint(1) for i in range(1, n + 1)})
        witnessed = [("s", i, 1000 + i % 7, "%032x" % i, False) for i in range(1, n + 1)]
        out = verify._coverage([stream], witnessed)
        self.assertEqual(len(out), n)
        self.assertEqual((out[0]["idx"], out[0]["serverTime"], out[-1]["noteId"]), (1, 1000, "%032x" % n))


if __name__ == "__main__":
    unittest.main()
