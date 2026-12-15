# The server's statements and step 7

How this checker reads §9.3 Server statements and §9.4 Step 7, the
`statements` group.

Code: `dustverify/statements.py`; step 7 is in `dustverify/verify.py`.

The countersignature and the day summary are read and written in the corpus's object form. Their
signatures are verified against the keys the caller supplies, as witness notes are.

## Reading a statement

1. The tag is judged first. Another version of the statement's own tag is `unsupportedVersion`;
   any other tag is `invalidValue`.
2. The statement is then read whole, so `truncated`, `trailingBytes` and the codec's codes decide
   before §9.3's canonical checks. The one exception: a day-summary entry's `flags` with a bit above
   bit 1 is `invalidValue` as the entry is read, so it decides before anything later in the bytes.
3. Each canonical check §9.3 lists is `invalidValue`.

About entries:

- An entry's leaf is the digest leaf of its `checkpointHash` and note digest. A hash that isn't 32
  bytes is `noteMalformed`.
- A day entry's `live` bit is read as the witness set it. It is never computed from a minute or a
  `serverTime`.
- The off-day check reads an entry's own `day`, since its leaf holds none: an entry's path under
  another day's digest is `offDay`. The corpus has no case for it yet (its guide lists the gap), so
  `tests/test_stamps.py` holds it.

Where the statements sit in an envelope is covered in
[carriers-and-envelope.md](carriers-and-envelope.md#the-share-envelope).

## Step 7

Step 7 runs only when a share's statements are given.

**Each statement's reading** is one of `absent`, `unsupportedVersion`, `malformed`, `unknownKey`,
`badSignature`, `otherEnvelope`, `otherRecord` or `valid`.

**A withheld genesis** is vouched for by a valid day summary naming its stream with the same
`genesisHash`. Otherwise:

- it is altered at `idx` 0, unless it is already so with no `seq`;
- it covers nothing;
- its matching entries read `unverified`.

**Entries** match as notes do. A fork is reported once per `(streamId, idx)`.

**Coverage.** A vouched stream's coverage comes from its witnessed entries, ordered by `day`,
`idx`, then `noteId`.

- `attest` is set only on a summary `platform` of `ios` or `ipados`.
- `live` is set only at the entry's own checkpoint.

**The account** compares each witnessed note under its record's countersigned tag: `other`, else
`unchecked`, else `this`.

**Completeness** reports the countersignature's missing streams (after those steps 2–4 list) and
its missing notes.

**Extra** lists the ids of the held notes the countersignature doesn't name, each once and
ascending. A note counts as named only under the stream the countersignature lists it for. It is
`[]` without a valid countersignature.
