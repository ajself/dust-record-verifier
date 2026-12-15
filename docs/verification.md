# Verification

How this checker reads the spec's §5 Verification. The spec is the authority; this
page records only where a reading had to be chosen, and where the code for it lives.

Code: `dustverify/verify.py` (steps 1–7), `dustverify/codec.py` (encoding, hashing and every
object's bytes), `dustverify/assemble.py` (merging), `dustverify/chain.py` (the copy chain).

## What runs

Steps 1–6 run wherever a bundle is verified: parse, chain, openings, notes, coverage and dropped
stretches, and lengths. Step 7 runs only when a share's statements are given; it is described in
[statements.md](statements.md).

The primitives the steps depend on are checked too: the canonical encoding, tokenizing and seals,
receipt, genesis and note bytes, checkpoint hashes and bodies, opening forms and merging, keyIds
and account tags.

Witness-note signatures are verified against the keys the caller supplies. Each corpus case
carries its own keys; `check.py` reads `spec/witness-keys.json`, or the key file `--keys` names.

## Step 3: a label's partial opening

A `label`'s partial opening is held to its runs:

- each run is at least one unit per token;
- together the runs are no more than the `utf16Length` of the walked `redact` receipts naming the
  label, held at 2^53.

## Step 5: coverage and dropped stretches

Both halves of step 5 are in every result.

Coverage names, for each verified checkpoint, the earliest witnessed note covering it.

A dropped stretch comes only from the ledger, so the list is empty without one:

- The ledger is an optional input outside the bundle. No share or carrier carries it.
- Its shape is the corpus's: `[{hex, signature, confirmedAt}]`, with `confirmedAt` null when
  unconfirmed.
- A dropped stretch is a confirmed, verified ledger note in the viewer's account, naming a stream
  the bundle holds whose walk didn't stop, past that stream's last walked checkpoint.

## Step 6: lengths

Lengths are replayed arithmetically against every verified checkpoint's `lenAfter`. No text is
rebuilt.

## Merging and assembly

- Merging refuses forms whose merged run reaches 2^53.
- §3.7 doesn't say what `0x00` beside a full opening of no words merges to. Both reproduce the
  empty seal, so nothing in its rule makes them disagree, but it names no form for the result.
  Here they don't merge.
- The assembler merges every openings form a checkpoint holds, receipt by receipt.
- Byte-identical forms count once, and a lone form passes through byte for byte.
- Forms that won't decode, hold different opening counts, or refuse to merge give the checkpoint
  once per distinct form, in byte order. Step 2 reads that as altered.
- A bundle built from stored rows goes through the assembler.

## The copy chain

The copy chain (§5.2 The copy chain) is read wherever the spec puts it.

In verify, it is built over every stream's genesis before any is judged:

- It starts from the bundle's `recordId`.
- A genesis adds its record when it doesn't stop the walk on its own, names a record already
  reached, and has start `copy` with a readable `copyOf`.
- A genesis naming a record the chain doesn't reach is altered at `idx` 0.
- A note naming a reached record is matched as one naming this record, and its account is compared
  under the record it names.
- A genesis `from`, or a verified note, naming a reached record names a missing stream.

The readers (§6.1 Replay, §6.2 Arrivals, §6.4 Counts, §6.5 Timeline) resolve a `from` through the chain built
from the rows they hold:

- from stored rows, the geneses those rows carry;
- from the corpus's replay shape, each stream's `link` `{recordId, copyOf}`, read as that stream's
  genesis facts, as §5.1 names them.

## A withheld genesis

A shape bundle carries a stream's `genesisHash` in place of its genesis. For such a stream:

- the chain starts from `genesisHash`, and the genesis's own checks don't run;
- the stream adds no copy-chain record, names no missing stream, attests nothing and marks no
  dropped stretch;
- rows that differ in what they carry of the genesis, or a `genesisHash` that isn't 32 bytes, are
  altered at `idx` 0.

Whether a withheld genesis is vouched for is step 7's question: see [statements.md](statements.md).

## Tag 8, App Attest

§4.4 The App Attest tag, step 5.

- Tag 8 on a witness note reads as `str appId ‖ str environment` when it is exactly two `str`s.
  A short read, a trailing byte, or no tag reads as none. The bytes aren't checked as UTF-8.
- A note attests its stream when its tag 8 reads, its `environment` is exactly `production`, and
  its own stream's genesis `platform` is exactly `ios` or `ipados`. `appId` is never read.
- Each coverage entry carries `attest` from its own covering note (false with none). A later
  tagged note never lifts an entry an earlier untagged one covers.
- A note from any account attests.
- A tag 8 changes nothing else: no finding, verdict, coverage choice or dropped stretch.

The `encoding` group's `attest` pins build the value from `appId` and `environment` and read their
`hex` back.

## The reserved tag

The spec reserves `dust.witness-link.v0` (Appendix E.3): no object uses it. A blob under that tag
among the notes is read as any blob under a tag that isn't a note's, so it is a note that doesn't
parse: `malformed`.

## The assertion hash

The witness request's assertion hash (`dust.assert.v0`, the `notes` group's `requestHash` cases,
tag `assert`) is a client and server wire computation a checker never needs. The `assert` tag stays
unclaimed, so those cases are skipped, not listed as out of scope.
