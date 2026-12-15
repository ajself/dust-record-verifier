# Running the corpus

`spec/record.json` is the spec's conformance corpus. `run.py` runs every case in it against this checker
and prints how each group did. This page covers what the runner reports, which cases it
doesn't run and why, and how it reads the corpus's compatibility rule.

Code: `dustverify/corpus.py` (the runner), `dustverify/outputs.py` (the reader for checker
outputs), `run.py` (the command).

A failing case is reported as failing. The corpus is never edited to make a case pass.

## Commands

```
python3 -I run.py                 # every corpus case, one line per group
python3 -I run.py --table         # one table row per case
python3 -I run.py --full          # that table, with uncut expected/actual values
python3 -I run.py --group verify  # one group's cases only; goes with any of the above
python3 -I run.py other.json      # another corpus
```

The default output is a count per group and a last line:

```
group       cases  passed  failed  out of scope  skipped
encoding      <n>     <n>     <n>           <n>      <n>
...
TOTAL: <n> cases: <n> passed, <n> failed, <n> out of scope, <n> skipped
```

The table numbers each case by its place in the whole corpus, so a row keeps its number under
`--group`.

Python 3.9 or later, standard library only. `.github/workflows/tests.yml` runs the unit tests and
the corpus on 3.9, on 3.14 (whose Unicode tables are the ones the word tables are checked
against) and on the newest Python 3.

## What the runner reports

Each case gets one of four results:

| result | meaning |
| --- | --- |
| `PASS` | the checker's value matched the case's |
| `FAIL` | it didn't; the full expected and actual values are printed before the TOTAL line |
| `OUT OF SCOPE: …` | the case tests a recorder op, with the reason |
| `SKIPPED: …` | the compatibility rule says to skip it (below) |

- `run.py` exits 0 when no case fails and 1 when any does.
- A usage error, a corpus file that can't be read among them, is one line on stderr and exit 64.
- A corpus whose `corpusVersion` the checker doesn't support is refused before any case runs: one
  line, `REFUSED: corpusVersion <n>; this checker supports 1`, and exit 2. A file that isn't a JSON
  object is refused the same way.
- Skipped cases are counted neither passed, failed nor out of scope. The TOTAL line ends
  `, N skipped` when there are any.
- `results/corpus-table.md` holds the output of `python3 -I run.py --table` for the pinned corpus.
  `tests/test_run.py` fails while it is stale.

The unit tests cover what the corpus doesn't reach directly, the word-count cases among them.
`spec/word-count.json` carries no `corpusVersion`; the compatibility rule covers `record.json`
alone.

## Out of scope

The corpus guide splits its ops into conformance classes (the spec's §2.2). The ops this checker
doesn't run are recorder ops: each tests what a recorder decides, not what a checker verifies. They
are counted per group and listed in the table with their reason, never silently dropped.

| what | corpus cases | the spec |
| --- | --- | --- |
| Id minting | `encoding` `v5`, `derivedId` | Appendix A.1 |
| Coalescing edits | `coalesce` | Appendix A.2 |
| The cut rule | `checkpoint` `cut` | Appendix A.3 |
| Marks | `streams` `mark`, `markTrust` | Appendix A.4 |
| Durability | `streams` `durable` | Appendix A.5 |
| The trimmed diff | `streams` `trimmedDiff` | Appendix A.6 |
| Pending receipts | `body` `pending`, `pendingRejects` | §3.9 |
| Restoring a backup | `carrier` `restore` | Appendix A.10 |
| Planning a redaction | `redact` `plan` | Appendix A.9 |
| Writing a share | `share` `write` | Appendix A.11 |

What `write` adds beyond `roundTrip` and `twin` is the writer's own: a drawn id, the time made,
the title, the view, the claims. A shape envelope also dates each sitting in the writer's own time
zone, which needs time-zone data outside the pinned inputs.

## Beyond the checker's class

The guide's class table gives each op to a checker, a recorder or the witness. This checker runs
some ops outside the checker's column, because the code a checker needs already does the work.
They count as passed like any other case.

| ops | the guide's class | what runs |
| --- | --- | --- |
| `digest` `node`, `root`, `tree` | witness | whole: a path is checked against the same tree |
| `link` `seal`, `write`, `writeRejects` | recorder | whole: the seal and the link's text, written as well as read |
| `body` `assemble` | recorder | in part, below |
| `replay` `replay`, `runs` | recorder | in part, below |
| `redact` `assemble` | recorder | in part, below |

The rest of the witness's side, signing notes and statements and stamping digests (the spec's
Appendix B), isn't run.

## Cases that run in part

Some cases have a half that isn't a checker's. Only the other half runs, and the case passes on
that half alone.

- **`body` group, `assemble`** (a capture scenario; its verify half runs). The rows the corpus pins
  for the scenario's first step are taken as given, the case's `corruptBody` steps are applied, and
  the bundle built from those rows is verified.
- **`replay` group, `replay` and `runs`** (capture scenarios; their replay half runs). The rows the
  corpus pins for each write step are taken as given. The case's damage steps (`corruptGenesis`,
  `redactOpening`, `dropOpenings`, `corruptBody`) are applied to them in order, and only the state
  or runs are compared.
- **`redact` group, `assemble`** (its verify half runs). A checkpoint's forms are the case's
  `redacted` entries naming its `(streamId, idx)`; a checkpoint none names keeps the bundle's own
  openings. The assembled bundle is compared with the case's `bundle` and then verified. The
  `carrier`, `text` and `tally` halves aren't run.

The `redact` group's `verify` cases run whole.

## The compatibility rule

The rule is in the corpus guide, `conformance.md`, at the pinned revision's URL. It lets a checker
built against an older corpus keep passing a newer one. This is how the checker reads it.

### Version

The checker supports `corpusVersion` 1 (absent is 0). Anything higher, or a value that isn't a
non-negative integer, is refused.

### Tags

It claims these tags: `dropped`, `attest`, `envelope`, `shape`, `statements`, `link`, `lineBound`,
`withheld`, `line`, `newerRecord`, `stamps` and `writeBound`.

- A case's `requires` is read before anything else in it.
- A case naming any other tag is skipped (`SKIPPED: requires <tags>`) without reading its inputs.
- A `requires` that isn't a list of strings fails its row.

`assert` is the one tag left unclaimed ([verification.md](verification.md#the-assertion-hash)).

### Unknown groups

- A top-level group of cases the checker doesn't know (neither run nor listed out of scope) is
  skipped case by case: `SKIPPED: unknown group`.
- A top-level key that isn't a list of cases is passed over, whatever its name.
- An entry of a group that isn't a case object fails its row.

### Checker outputs

Checker outputs go through one reader, `dustverify/outputs.py`, which declares the keys each output
and item shape knows.

- An unknown expected key is ignored at any depth.
- A known key absent from expected reads as its default from the Defaults table: `dropped` `[]`; a
  coverage entry's `attest` `false`; and `null` for the verify result's `statements`, a finding's
  `noteId`, and a coverage entry's `day` and `live`.
- Three keys are optional, absent meaning absent: a finding's `seq`, a byArrival row's `device`,
  and a timeline entry's `device`.
- Alternative shapes are chosen from the expected object and matched key for key: `{unavailable}`
  or computed, for a tally and a timeline; `{text}` or `{bar, redacted}`, for an insert run;
  `{refusal}` or computed, for the digest's and an entry's outputs.
- Every other known key is required.

The reader is used for:

- the verify result: the `verify` group, `checkpoint`'s and `redact`'s `verify` cases, and the
  verify halves of `carrier` and `redact`'s `assemble`;
- the `body` group's `assemble` findings;
- `arrivals` `replay`;
- `tally` (the case's `head`/`headUtf16` are still compared exactly);
- `timeline`;
- the `digest` group's `leaf`, `path` and `stamp`;
- `twin`'s `verify` and `shapeVerify`;
- the `statements` group's `leaf`, `stamps` and `verify`. Every key of the stamp check is
  required: the Defaults table adds no row for it.

### What compares whole

Recorder decisions, and the other encodings the guide lists, compare whole:

- `carrier`'s carrier half, and `assemble`'s assembled `bundle`;
- `body`'s `body` and `bodyRejects`, and `replay`'s `apply`;
- `arrivals` `inherit`;
- the `replay` group's `state` and `runs`;
- the digest's `node`, `root` and `tree`;
- `roundTrip`, and `twin`'s shape text;
- the `statements` group's `countersign`, `day` and `envelope`;
- the `share` group's `stampLine`;
- every op of the `link` group;
- every other comparison.

### Refusals

- A refusal's `line` is compared exactly, and only on a case tagged `line` (in the `carrier`
  group's `carrierRejects` and the `share` group's `rejects` and `shapeRejects`).
- A refused record's `record` is compared only on a case tagged `newerRecord`.
- Elsewhere a refusal compares its code alone.

Inputs are read as strictly as before. The guide lets a runner checking its own implementation also
fail on a key or tag it doesn't know; this runner reads the rule as a checker does, and doesn't.
