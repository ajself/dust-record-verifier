# The daily digest and the stamp lines

How this checker reads §8 The daily digest and §9.5 Stamp lines.

Code: `dustverify/digest.py`, `dustverify/stamps.py`.

Nothing is fetched. Only the proof and block header a corpus case or an envelope carries are read.
The corpus's published digest key is read only by tests, to show its notes are genuinely signed.

## The daily digest

The `digest` group's `leaf`, `node`, `root`, `tree`, `path` and `stamp` ops.

### Leaves

- A leaf takes its `checkpointHash` from its note and hashes `H(note ‖ signature)`.
- The signature is not verified here; step 4 does that.
- A note that doesn't parse as a witness note (another version's tag included), or a signature
  that isn't 64 bytes, is `noteMalformed`.
- Only after that is a `serverTime` off the digest's day `offDay`.

### Tree and paths

- The tree takes the day's distinct leaves sorted bytewise, and promotes an odd last node
  unchanged.
- A path is read from the top down against `leafCount`'s shape.
- These are all `pathMalformed`: any misfit, a bad side byte, an unreadable or trailing byte, a
  `leafCount` below 1, an out-of-range `day` or `leafCount`, or a leaf that isn't 32 bytes.

### The stamp

A stamp reads the OpenTimestamps subset:

- SHA-256, append, prepend, and one Bitcoin attestation; linear;
- at most 1,024 ops before the attestation, and 4,096-byte messages;
- each `x` at least one byte;
- the op count is checked before an op's byte;
- an attestation's tag and payload are read before its tag is judged.

Then, in this order, the first failure deciding:

1. the header's 80 bytes and compact `bits`;
2. its work against its own target;
3. the pinned maximum target, 2^179 (compact `0x17080000`);
4. the proof's result against bytes 36–67.

It reports `blockTime` and `blockHash` (display order). The attestation's height is read as one
varint and dropped, never reported.

## Stamp lines in an envelope

A `stamp` line's form is

```
{"type":"stamp","day":N,"leafCount":N,"proof":B,"header":B,"paths":[{"leaf":B,"path":B}]}
```

with `paths` holding no whitespace and at least one item.

### What the reader and writer do

- The reader orders stamp lines only among themselves, after the first `record`: days ascending,
  and each line's leaves strictly ascending bytewise.
- It judges no other byte of a stamp. A short leaf, or a path, proof or header that doesn't read,
  is left for the stamp check to report.
- The writer writes the lines in the order it's given and never moves a stamp.

### The stamp check

It runs after verification, over the same record, and changes nothing verification reports.

**What ties.** A note (Full), or a day-summary entry (shape, when the summary decodes, signed or
not), ties when it matches a checkpoint of the record. It reads `witnessed` or `unverified` as
steps 4 and 7 read it. A summary that doesn't verify vouches for no withheld genesis, so its ties
read `unverified`.

**What a day owes.** A day owes a path for each tying note a valid countersignature lists, or each
tying entry of a valid day summary, dated that day. A note is dated by its `serverTime`'s UTC day,
an entry by its own `day`.

**What is checked.** The days checked are the days owed and each stamp's, ascending:

- a day owed with no stamp line is `pending`;
- a day with one is, at the first failure, `pathMalformed`, `unmatched`, `offDay`, `uncovered`, or
  the proof and header's own code over each distinct root its paths reach. A path reaching another
  root is `proofMismatch`;
- otherwise it is `stamped`, with `blockTime`, `blockHash` and, in path order, each note or entry
  its paths name and whether it tied `witnessed` or `unverified`.

`stamped` alone is not a pass. The spec has a display show a day as stamped only when every one of
its ties reads `witnessed`, so a stamp never vouches beside a checkpoint the walk didn't verify.

The output's key names (`reading`, `notes`, `noteId`, `checkpoint`) are the corpus's.

### The writer's helper

For one day's digest, it keeps only the paths:

- whose leaf the envelope's record yields in that day's digest (a Full envelope's notes, or a shape
  envelope's day-summary entries, dated that day), and
- whose checkpoint the record holds under that hash.

It writes them ascending by leaf, and writes no line when none is left.
