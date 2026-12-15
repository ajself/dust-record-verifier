# Replay, arrivals, counts and the timeline

Beyond verification, the checker implements the spec's readers and holds them to the corpus. None
of them is reached by `check.py`; they run from the corpus and the unit tests.

Code: `dustverify/replay.py`, `dustverify/runs.py`, `dustverify/counts.py`,
`dustverify/timeline.py`, `dustverify/words.py`.

## Replay and runs

§6.1 Replay and its **Runs**, the `replay` group:

- one receipt applied to a state;
- a stream's state at a seq;
- that state as words and bars, a checkpoint whose openings rows don't merge read as one with no
  openings row (§3.7 Merging openings).

## Arrivals

§6.2 Arrivals, the `arrivals` group: a replay of receipt shapes with the 64-entry removal log.

The rule on how arrivals resolve is read whole:

- a `translated` receipt's shared `inherit` kind outside v0's set is `other`;
- a by-reference `arrived` whose `from` state isn't its `insLen` units long fails the replay.

## The replay bound

The spec asks a checker that reads records to bound the text it materializes (§6 Reading a record)
and recommends 2^25 UTF-16 units (§11 Security considerations, the replay bound). Every reader
here holds that bound, and a reading that would pass it is unavailable as `overLimit`.

- The unit-by-unit replay behind arrivals and counts (`dustverify/replay.py`) holds a state to
  2^25 units, withheld ones included, since it builds each one. A receipt of a few bytes can claim
  any `insLen`, so the bound is checked before the units are built.
- The replay behind runs and the timeline (`dustverify/runs.py`) holds a state's words to 2^25
  units. A bar is a length and is never built, so here bars don't count toward the bound and a
  state of bars is held only to 2^53. That is this checker's reading of "materializes"; the corpus
  has a timeline of one long bar that must read `unreplayable`, not `overLimit`.
- The timeline (`dustverify/timeline.py`) reports `overLimit` as its reason (§6.5 Timeline).

The spec leaves open which failure a receipt gives when more than one applies at the bound, and
the two replays differ. In runs and the timeline, a range outside the state and a length that
reaches 2^53 are `unreplayable` before the bound is checked. In the unit-by-unit replay, a receipt
whose `insLen` alone passes the bound is `overLimit` before its range is looked at.

The bound is a backstop, not a guarantee. In the unit-by-unit replay a state costs about 190 bytes
a unit, so one at the bound takes about 6 GB, and the removal log and every state a `from` names
are held beside it. This replay isn't safe to run on a hostile record, which is one reason
`check.py` doesn't reach it.

A state a `from` names is replayed once for a reading and kept, and the states in progress are
held on a list, not the call stack, so a long chain of handoffs or joined streams neither repeats
that work nor runs out of stack.

`tests/test_replay_limit.py` holds the bound.

## A `from` and the copy chain

A `from` naming a record the copy chain reaches is followed as one naming this record (§5.2 The
copy chain). Two readings go past what the spec states outright:

- §3.10 says nothing resolves through an embedded `arrived`'s `from`, so §5.2 doesn't cover it in
  so many words. It is still read through the chain for the device it names, in a
  tally's by-arrival rows and a timeline's `replaced` entry: the stream it names is in the record
  either way.
- The timeline follows a `from` through the chain too, where §6.5 says a followed `from` names
  this record. A restored copy's timeline would otherwise stop at the restore.

## Counts

§6.4 Counts, the `tally` group: origins, words typed and kept, by arrival, sittings, redaction totals,
and the one reason a tally is unavailable.

- A receipt that inserts nothing is still held to §6.4's table when it carries an opening: one
  that holds words is a length mismatch, and a partial or redacted one needs a `redact` covering
  it. A `label`, which seals its label and inserts nothing, is the exception. Runs differ, as
  §6.1.1 says such a receipt inserts nothing whatever its opening holds.
- A redacted opening is read where `redact` targets from any stream, pending ones included, cover
  it. Its withheld units read as spaces.
- Every readable tag 5 `words` is added to words typed.
- Both totals are held at 2^53.

## Timeline

§6.5 Timeline, the `timeline` group:

- the main line, from the head back through adoptions and joins;
- its frames, with their edits and `restart`/`replaced` entries;
- sittings;
- the one reason a timeline is unavailable.

## Words

Words follow the spec's §6.3 Words exactly: `dustverify/words.py` runs its rule step for step, and
`dustverify/wordtables.py` holds its character classes (extends, prepend, ends, whitespace, letter
or number) as Unicode 16.0 gives them, so the count doesn't depend on the Python running it.

`make_wordtables.py` writes that table from four files of Unicode 16.0.0's character database,
whose SHA-256s the table records; the files themselves aren't kept here. To regenerate it, download
`DerivedCoreProperties.txt`, `PropList.txt`, `extracted/DerivedGeneralCategory.txt` and
`emoji/emoji-data.txt` from <https://www.unicode.org/Public/16.0.0/ucd/> into one folder, then run
`python3 -I make_wordtables.py FOLDER`.

`tests/test_words.py` runs every `spec/word-count.json` case and the rule's own edges. Where
Python's `unicodedata` is Unicode 16.0 too, it also checks the table's categories against it.
