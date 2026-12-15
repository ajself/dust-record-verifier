# Checking a file

`check.py` checks one file: an offline share page, a bare share envelope or a `.dustrecord`.

```
python3 -I check.py FILE [--json] [--backend NAME] [--keys KEYFILE]
```

It reads the file and the key file only. It fetches nothing and writes no file of its own. Python
itself may keep compiled copies of the checker's modules in `__pycache__`; `-B` stops that.

Code: `check.py` (the command), `dustverify/check.py` (the check and the key file),
`dustverify/report.py` (the report), `dustverify/page.py` (the page).

## What it takes

The file is told by the bytes it opens with, never by its name. The spec pins both openings.

| the file opens with | it is read as | what runs |
| --- | --- | --- |
| `{"envelope":` | a share envelope | steps 1–7 and the stamp check |
| `{"version":` | a `.dustrecord` carrier | steps 1–6 |
| anything else that holds the page's envelope slot | an offline share page | its envelope, then as an envelope |

A file that is none of these is refused as not one this checker reads. That includes an envelope
or a `.dustrecord` with anything before its opening bytes, a byte-order mark among them.

A sealed share link isn't taken. Opening one needs the key from the link's fragment, and the
checker's link code is held to the corpus only ([share-link.md](share-link.md)).

## What it does

For a page or an envelope:

1. Reads the envelope, from the page when there is one
   ([carriers-and-envelope.md](carriers-and-envelope.md#the-offline-share-page)).
2. Verifies the envelope's first record as its form's bundle, with the statements the envelope
   carries: steps 1–7, with no ledger and no viewer.
3. Checks the envelope's stamp lines ([digest-and-stamps.md](digest-and-stamps.md#the-stamp-check)).

For a `.dustrecord`, it reads the carrier and verifies its bundle alone: steps 1–6, with no ledger
and no viewer. A carrier holds no server statements and no stamp lines, so step 7 and the stamp
check don't run, and the report says so. Nothing in the result then says which notes the record
should hold.

## Keys

The witness's public keys come from `spec/witness-keys.json`, chosen by `--backend`:

- `prod`, the default, is the only backend whose keys check a real share.
- `staging` is a test witness's. Nothing it signs is a real share's, so a real share's notes
  never read `witnessed` under it.

`--keys KEYFILE` reads another key file in the same format in place of the published one. A
checker trusts one backend's keys only (the spec, §4.1), so the file's entries must all name one
backend, whatever its name, or `--backend NAME` must choose one; a file whose keys name more than
one, with no `--backend`, is refused as a usage error. So is a backend the key file holds no key
for, a mistyped name among them: under no key every note would read `unknownKey`, the verdict a
forged note gets, and the fault would be the command's. The error names the backends the file
holds. This is how the
samples in `examples/` are checked: they are signed by the corpus's test key, which
`examples/keys.json` holds. A note or statement read as `witnessed` or `valid` under a key file
you were handed says only that whoever holds that key signed it.

How the key file is read:

- Every entry of the chosen backend is taken, a retired key included.
- With no `--backend`, every entry must name a backend. With one, an entry naming none is passed
  over.
- Any field of an entry the checker doesn't know is ignored.
- Each entry's `publicKey` must be base64 of 32 bytes, and its `keyId` the one recomputed from that
  key. Otherwise the key file is refused.
- Only the file's `keys` list is read, as the corpus guide says, so its `version` and `$comment`
  aren't.

## What it prints

### `CHECKED`, exit 0

A report in plain language, a blank line, then a last line. For a page or an envelope:

```
CHECKED: <form> envelope <id>: <n> findings; notes <verdict> <count>, …; stamps <reading> <count>, …[; warnings <n>]
```

For a `.dustrecord`:

```
CHECKED: full record <recordId>: <n> findings; notes <verdict> <count>, …[; warnings <n>]
```

- The report names what was read, the keys it was judged against (how many, which backend's and
  from which key file), each finding and where it sits, the note verdicts, how many
  verified checkpoints a witnessed note covers, each statement's reading and each day's stamp. Its
  one-line glosses shorten the spec's own senses. The report is for people; its wording may change.
- `--json` prints the result as JSON in place of the report, then the same last line. For a page or
  an envelope the JSON holds `envelope` (its `id`, `form` and `madeAt`), `verify` (the verify
  result) and `stamps` (the stamp check). For a `.dustrecord` it holds `record` (its `recordId`
  and `exportedAt`) and `verify`. Both hold `warnings` and `keys` (the key `file` as it was named, a
  control character in it shown escaped, or `spec/witness-keys.json`, the `backend` and the `count` of keys it gave).
- In the last line, names are sorted, and a list is `none` when empty.
- A warning ends the last line with `; warnings <n>` and is printed in the report, or listed under
  `warnings` in the JSON, which is `[]` for an ordinary file. See [Warnings](#warnings).
- Exit 0 says the file was read and checked, whatever it found. Judging the findings is the
  reader's.

### Warnings

The check reads one envelope or carrier and never what a page displays. A file can hold a second
envelope slot the check didn't read, and then the result is about something other than what a
person opening the file sees. The check says so:

- **A page with more than one envelope slot.** The spec's reader takes the first slot in the
  file's text (§9.6) and is silent on a second, though its writer refuses to make such a page. A
  slot placed first where no browser shows it, inside an HTML comment for one, is the one
  checked, while the browser shows another. The first is checked, as the spec says, and the
  warning gives the count.
- **A bare envelope or a `.dustrecord` that also holds a slot.** A file is told apart by the bytes
  it opens with, so one that opens as an envelope and carries a page's slot in a line of an
  unknown type is checked as the envelope.

A warning is this checker's own and not a spec outcome. It changes no finding and no verdict.
Treat a file that draws one as not checked.

### `REFUSED`, exit 2

The page, envelope or carrier can't be read. One line, in one of two forms:

- `REFUSED: <reason>`, for a page that holds no envelope or whose envelope is damaged, the two
  outcomes the spec gives a page without a refusal code;
- `REFUSED: <code>[ at line <n>][; the record is <code>, made by a newer recorder]`, with the spec's
  refusal code.

An envelope past the size bound reads `REFUSED: tooLarge`, and so does a page past either of the
page's bounds, which is refused before the rest of the file is read.

A `.dustrecord` longer than 2^27 bytes (128 MiB) reads `REFUSED: tooLarge` too, before the rest of
it is read. This bound is the checker's own. The spec bounds an envelope and a page but gives a
bare carrier none, and its sizing appendix puts the record inside the largest share it measures, a
year of two devices taking turns, at about a sixth of this. A carrier under the bound is read
whole, so checking one takes memory in proportion to its size.

### Exit 64

A usage error, one line on stderr: no file, a file that can't be read, an unknown backend or flag,
`--backend` or `--keys` given twice, or a key file that's refused: a mixed one with no `--backend`,
or one with no key for the backend chosen, among them. `--help` prints the usage and exits 0. An error line is printed as one line of
printable text: a control character in a file's name is shown escaped.

If whatever reads the output goes away before all of it is written, as `head` can, the checker
stops with exit 1 and prints nothing more.

## The samples

`examples/clean.html` and `examples/tampered.html` are offline share pages around one corpus share.
The second has one word of the record changed after the fact, so its opening no longer matches
what its receipt committed to. `examples/build.py` writes both, and `examples/keys.json`, from the
corpus; `tests/test_examples.py` holds the files to what it writes.
