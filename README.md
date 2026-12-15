# dust-record-verifier

An independent checker for the Writing Record, format v0.

**The spec it checks against:** [the Writing Record format v0](https://dust.md/spec/record/v0),
pinned here to revision `2026-12-13` ([the pin](#the-pin)). Weigh anything this checker says
against that text.

[Dust](https://dust.md) keeps a Writing Record beside a document: a hash-chained log of how the
text was written, countersigned by a witness server and anchored in Bitcoin. This checker lets you
find out whether a shared record holds up without trusting Dust's own apps to tell you.

It comes from the maker of Dust. Independent here means independent of Dust's code: it is written
from the published spec and its corpus alone, with no app or server source read or copied, and
held to every checker case in that corpus. Anyone can hold it to the same text. The spec
governs: where the corpus and the spec disagree, the spec says the disagreement is an erratum and
the spec's text holds.

A record's terms, as the reports below use them: each edit is a **receipt**; receipts run in
**streams**, one writer each; a **checkpoint** is one minute of a stream's receipts, chained by
hash to the one before. A record travels in one of two forms: `full`, which holds the words, and
`shape`, which withholds every word and every time.

## Try it

Python 3.9 or later, standard library only. There is nothing to install: clone the repository and
run it from there. Nothing is fetched from the network. `-I` runs Python isolated from your
environment variables and user site packages, so only this repository and the standard library
are loaded.

Run the spec's corpus against the checker:

```
python3 -I run.py
```

It prints one line per group of cases and a last line, `TOTAL: …`. `0 failed` is the thing to look
for. The line also counts the cases that are out of scope for a checker and any that were skipped.
[results/corpus-table.md](results/corpus-table.md) has each case's result.

Check a file. `check.py` takes an offline share page (a share saved as one HTML file), a bare
share envelope or a `.dustrecord` (the record as it sits beside a document's text in a backup).
It reads a file you already have and doesn't open a share link. Two sample
pages are in `examples/`: the same share, once as it
was made and once with a single word changed afterward.

```
python3 -I check.py examples/tampered.html --keys examples/keys.json
```

```
Read an offline share page carrying a full share (the words are included).
  envelope e7e1a000-1111-4222-8333-444455556666, made 2026-11-20 18:40 UTC
  judged against 1 witness key: the corpus backend's in examples/keys.json

Findings: 1. Each names a place in the record and what was found there.
  altered at stream 6a2f8d14-3b7c-4e19-a05d-8c1e2b9f7d40, checkpoint 1, receipt 1

  altered: something present doesn't match what it commits to; the record changes from here.

Witness notes: 3, all witnessed.
…
CHECKED: full envelope e7e1a000-1111-4222-8333-444455556666: 1 findings; notes witnessed 3; stamps pending 2
```

Run it on `examples/clean.html` and the findings section reads `Findings: none.` The samples are
signed by the corpus's test key, which is why they need `--keys`. A real share needs no flag: the
published witness keys are the default. `--json` prints the whole result for a program to read.

Run the unit tests:

```
python3 -I -m unittest discover -s tests
```

## Reading a result

The checker reports facts, never a score. `CHECKED` and exit 0 mean the file was read and checked,
whatever was found. Judging the findings is yours.

**Findings** name a place in the record and what was found there. No findings means the record
itself holds together. Its notes, statements and stamps each have a reading of their own, below; a
note that contradicts the record, or one the server countersigned that the record lacks, is a
finding too. A `full` share carries the words, so that covers its chains, openings and lengths. A
`shape` share withholds the words, so only its chains are checked.

| finding | means |
| --- | --- |
| `altered` | something present doesn't match what it commits to: the record changes from here |
| `incomplete` | a checkpoint, stream, openings row or countersigned note is missing |
| `malformed` | a checkpoint can't be read: the record is damaged from here |
| `unsupportedVersion` | made by a newer version of the format. Unverified, never a pass, and not tampering |
| `clockChange` | the device's clock moved backward. Not tampering |
| `wordsUnavailable` | words were withheld with no matching redaction in the record |

**Notes** are the witness server's signed statements that a checkpoint existed by a given time.
`witnessed` is the good verdict: the signature verifies under a published key and the note matches
a checkpoint the chain verified. Any other verdict (`unverified`, `altered`, `unmatched`,
`otherRecord`, `badSignature`, `unknownKey`, `malformed`, `unsupportedVersion`) proves nothing
about the record. A `shape` share carries no notes, so its summary line reads `notes none`; the
report counts the day summary's entries in their place.

**Stamps** tie a day's notes to a Bitcoin block. `stamped` means the day's paths, proof and block
header all check out, and lists each note it covers. Count a day as stamped only when every note
it lists reads `witnessed`. `pending` means a day has no stamp yet. Anything else names what
failed.

**What a clean result doesn't show.** A record with no findings and every note `witnessed` shows
that its edits existed by the times the witness signed, in the order the chain gives, and that
nobody rewrote the witnessed history afterward without it showing. It doesn't show that a person
typed the words rather than a program, that the device's clock was right, or who the author is.
Past the last witnessed checkpoint the record is only consistent with itself. The spec's §1.2,
"What it proves, and what it doesn't", is the full statement.

A file that isn't a readable page, envelope or `.dustrecord` ends in one line, `REFUSED: …`, and
exit 2. A file that can't be opened, or a mistake in the command, is one line on stderr and exit
64.
[docs/checking-a-file.md](docs/checking-a-file.md) has the details, including which witness keys
are used.

## What it checks

| area | what is checked |
| --- | --- |
| Verification, steps 1–7 | parse, chain, openings, notes, coverage and dropped stretches, lengths, and the server's statements |
| Carriers | the `.dustrecord` and `shape` carriers: strict readers, writers, and the bundles they read back to |
| Share envelope | its reader and writer, its size bound, its line numbering, and its stamp lines |
| Share link | the AES-256-GCM seal, the gzip member, opening a sealed share, and the link's text |
| Bitcoin proofs | the daily digest's leaves, trees and paths, the OpenTimestamps proof and the block header |
| Server statements | the countersignature and the day summary |
| Readers | replay, arrivals, word counts and the timeline |
| Signatures | Ed25519, written from RFC 8032 and made strict |

It doesn't run what only a recorder decides: id minting, coalescing edits, the cut rule, marks,
durability and the trimmed diff, pending receipts, restoring a backup, planning a redaction, and
writing a share from its own state. The corpus guide marks those ops as the recorder class; they
are listed as out of scope with their reason, never silently dropped.
[docs/corpus.md](docs/corpus.md#out-of-scope) has the full list.

It does run a few ops the guide gives to a recorder or the witness, where a checker's own code
does the work, some of them in part.
[docs/corpus.md](docs/corpus.md#beyond-the-checkers-class) names them.

A failing case is reported as failing. The corpus is never edited to make a case pass.

## The pin

The checker is pinned to revision `2026-12-13` of format v0, at <https://dust.md/spec/record/v0/2026-12-13>.
These are that revision's files and their SHA-256s, as its page lists them. The three JSON files
are kept in `spec/`, byte for byte; the spec and the corpus guide are read at their URLs and not
copied here.

| file | kept here as | SHA-256 |
| --- | --- | --- |
| `record-format.md` | - | `ebeac65c100be1e5398e6566e784a58441f7d042ed3d47c6a98b4c5a7fbc72a5` |
| `conformance.md` | - | `007c62e258de770d95c918dc926edf6c17acd366469dc254963b6ee0d1574c36` |
| `record.json` | `spec/record.json` | `79f7b9cbe47a9c4d5c41fcaf5a1c8461a6d25b5021327284e7f3b2ba4f3ea848` |
| `word-count.json` | `spec/word-count.json` | `826d0e94b354b33ae477c7158544484b66d5a22e3aaf887cda3ab04bbd67773c` |
| `witness-keys.json` | `spec/witness-keys.json` | `f1de45d8ddac7dd4861e87eb5aa1cf5ac0c7ce470a899614efda9b6497776bf0` |

`record-format.md` is the spec and `conformance.md` the corpus guide, with its compatibility rule,
tags table and change log. `run.py` reads `record.json` and needs no key file, because corpus
cases carry their own keys. The unit tests read `word-count.json`. `check.py` reads
`witness-keys.json`. [docs/repinning.md](docs/repinning.md) has the clean-room rule and how to
move the pin.

## Going deeper

The spec is the authority. These pages record how this checker reads it wherever a reading had to
be chosen, and where the code for each part lives.

| page | covers |
| --- | --- |
| [docs/checking-a-file.md](docs/checking-a-file.md) | `check.py`: what it takes, keys, the report and exit codes |
| [docs/corpus.md](docs/corpus.md) | `run.py`: results, out-of-scope cases and the compatibility rule |
| [docs/verification.md](docs/verification.md) | steps 1–6, the copy chain, a withheld genesis, App Attest |
| [docs/statements.md](docs/statements.md) | the server's statements and step 7 |
| [docs/carriers-and-envelope.md](docs/carriers-and-envelope.md) | carriers, the share envelope, the offline share page, line numbers |
| [docs/share-link.md](docs/share-link.md) | the seal, the gzip member and the link's text |
| [docs/digest-and-stamps.md](docs/digest-and-stamps.md) | the daily digest and the envelope's stamp lines |
| [docs/readers.md](docs/readers.md) | replay, arrivals, counts, the timeline and words |
| [docs/ed25519.md](docs/ed25519.md) | the strict Ed25519 and how it is tested |
| [docs/repinning.md](docs/repinning.md) | the clean-room rule and `repin.py`, which moves the pin |

The code is in `dustverify/`, one module per area, each opening with a docstring that says what it
implements and, where it follows the spec, which section. The tests are in `tests/`.

## Contributing and security

[CONTRIBUTING.md](CONTRIBUTING.md) holds the clean-room rule every change keeps to.
[SECURITY.md](SECURITY.md) says how to report a security problem privately.

## License

Copyright 2026 AJ Self.

The checker (its code, tests, docs, samples and results) is licensed under the Apache License 2.0
([`LICENSE`](LICENSE)). So are the corpus files in `spec/`, as the spec publishes them.

`dustverify/wordtables.py` is drawn from Unicode 16.0's character database and carries the Unicode
License v3 notice that comes with it.

The spec's text is licensed under CC BY 4.0 at its URL. This repository doesn't hold it: the docs
cite it by section and quote it only in passing.
