# Carriers, the share envelope and the offline share page

How this checker reads §7 Carriers, §7.3 The shape carrier, §9.1 The share envelope and
§9.2 Reading an envelope.

Code: `dustverify/carrier.py`, `dustverify/shape.py`, `dustverify/envelope.py`,
`dustverify/page.py`.

## The `.dustrecord` carrier

The `carrier` group: a strict reader with the spec's reject codes, a writer, and the bundle a
carrier reads back to, which the corpus also verifies.

The writer writes from a carrier's lines, not from stored rows. The order a backup gives its rows
in is therefore read but not exercised.

## The shape carrier

The shape reader applies the carrier's file rules with the shape forms.

- Any form but `shape` is refused as `unsupportedForm`.
- A checkpoint's form is picked by the key after `hash`: `prev` or `unreadable`.
- These are refused as `malformedLine`: the lengths §7.3 states (`genesisHash`, `prev` and
  `minuteCommit` 32 bytes; `receiptHashes` a multiple of 32), an unknown `unreadable` reason, a
  note line, and a checkpoint before any stream.
- The writer refuses what the reader won't take back.

The corpus's `twin` cases:

1. verify the Full carrier;
2. write the shape from its rows (one line per row, however many openings forms it was written in;
   no notes or unknown lines) and compare it whole;
3. verify the case's shape as a bundle with each genesis withheld
   ([verification.md](verification.md#a-withheld-genesis)).

## The share envelope

**The bound comes first.** The reader refuses as `tooLarge` an envelope past its bound before
reading anything else. So an envelope past the bound is `tooLarge` whatever else is wrong with it.

- The bound is 2^25 bytes by default, or the bound `open` is given.
- An envelope is past it when it is longer than the bound, or has more lines than one per 128
  bytes of the bound.
- Its lines are its `0x0A` bytes, plus one when its last byte isn't `0x0A`.
- Empty input is 0 bytes and 0 lines, so it goes on to `truncated`.

**What the reader requires and keeps:**

- The `id` must be a version 4 RFC 4122 UUID.
- The writer's order is read over the first `record` and the other known lines only. Unknown lines
  and every later `record` stand anywhere and are kept unread, byte for byte.
- A `record`'s carrier is any bytes. The first `record` is read by its form's carrier reader in the
  order pass, never judged with the line's form.
- A shape envelope's claims are read for their form and order only, never checked against the
  record.
- `countersign` and `day` lines come after the view (Full) or the claims (shape): at most one of
  each, and `day` in a shape envelope only.

**The writer** takes a bound too, 2^25 bytes by default or a case's `bound`, and judges it first,
as the reader does: an envelope past it is `tooLarge` whatever else is wrong with it.

- The one exception is a value no number or UUID field can hold, such as a negative integer, or an
  `id` that isn't a lowercase, hyphenated UUID. The writer refuses it as `invalidValue` as it
  writes it, before the bound.
- Anything else its reader won't take back is `invalidValue`.
- It also refuses a shape envelope whose countersignature reads with a time of day.

A `link` group `writeRejects` case that carries an `envelope` and a `bound` runs this writer.

A sealed share is read through the `link` group's `open` ([share-link.md](share-link.md)).

## The offline share page

An offline share page carries its envelope as base64 in a script element. `dustverify/page.py`
follows the spec's reading order (§9.6) step for step, and searches the page's text without parsing
it as HTML:

1. a file longer than `ceil(2^25 / 3) × 4` bytes plus 16 MiB is `tooLarge`, and `check.py` stops
   reading at that bound;
2. the file is decoded as UTF-8 with replacement, so a stray ill-formed byte refuses nothing, and
   the payload runs from the first exact `<script type="application/octet-stream" id="dust-envelope">`
   to the next `<`, or to the end of the file;
3. every whitespace character the spec lists is removed;
4. a payload longer than `ceil(2^25 / 3) × 4` characters is `tooLarge`;
5. the payload is decoded with the WHATWG Infra Standard's forgiving-base64 decode, so `=` padding
   is optional and leftover bits are dropped.

A page with no slot, or an empty one, **holds no envelope**; a payload that doesn't decode **is
damaged**. The spec gives neither a refusal code, so each is a `PageError` with a plain reason and
its `outcome`, `none` or `damaged`. The decoded bytes go to the envelope reader unchanged, at its
default bound, and the record inside is read as any envelope's is. The corpus has no page cases;
`tests/test_page.py` holds each step.

## Line numbers

§7.5 rule 5, §9.2 rule 7. A `malformedLine` names its line, numbered from
1 with the header as 1. Any other refusal names none.

### Carrier and shape readers

They make one pass and refuse a carrier at its first line that breaks a rule, in this order:

1. rule 1;
2. the version and form. An unknown `form` is `unsupportedForm` whatever follows, and a header
   that doesn't go on `,"form":` and a string is `malformedLine` at 1;
3. the rest of the header;
4. each later line in turn, including a checkpoint before any stream, and a witness note line
   whose `streamId` or `idx` isn't its bytes'.

### Envelope reader

It judges in this order:

1. the bound;
2. `truncated`;
3. the version: `unsupportedVersion` whatever follows;
4. the header's `,"id":` and a string, then `,"form":` and a string, else line 1. An unknown
   `form` is `unsupportedForm` whatever the `id` string holds and whatever follows;
5. the rest of the header's form;
6. every later line's form, the first line not exactly its form naming itself;
7. the header's `id` version, and a shape envelope's `madeAt` off its UTC day, naming line 1;
8. one order pass over lines 2 down (below);
9. a missing line, naming the last line there is.

The order pass passes over newer types' lines and every `record` after the first. The first line
that breaks any rule names itself:

- a known line before the first `record`. An envelope with no `record` therefore names its first
  known line;
- a first `record` its carrier reader refuses, naming the record's own line, never the carrier's
  inner one;
- a stamp out of order;
- any other known line out of the writer's order;
- a second of a type other than `arrival` and `sitting`;
- a claims or `day` line in a Full envelope;
- a `sitting` whose `day` isn't `NNNN-NN-NN`;
- a shape envelope's `view` `true`.

It is one pass: each line is judged against every rule before the next line is read.

### A newer recorder's record

A refused first `record` also names, beside `malformedLine`, its carrier's `unsupportedVersion`,
or its `unsupportedForm` when the carrier's form is neither `full` nor `shape`. A display can then
say a newer recorder made the record.
