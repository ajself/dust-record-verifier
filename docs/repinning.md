# Re-pinning

The checker is pinned to one revision of the published spec: the README names the revision and
lists its files with their SHA-256s, and `spec/` keeps the three JSON files byte for byte. This page
covers the rule that keeps the checker independent and how to move the pin.

Code: `repin.py`. Tests: `tests/test_repin.py`, `tests/test_pin.py`.

## The clean-room rule

The checker is written from the pinned revision's published files and nothing else.

- What it follows is the spec, `record-format.md`, and the corpus guide, `conformance.md`, at the
  revision's URL, and the corpus files kept in `spec/`.
- No implementation of the format is read or copied: no other checker's or recorder's source, and
  no tests but the corpus. This holds for a person and for a coding agent working here.
- Where the spec leaves a reading open, one is chosen and written down in these pages, and the
  corpus decides whether it was right. A disagreement between the spec and the corpus is reported
  as an erratum, as the spec asks, and the spec's text is followed until it is settled.

The reason is that the checker is only worth having if it is independent. One written with an
implementation in view would repeat that implementation's mistakes and call them correct.

`repin.py` keeps to the rule by construction. It fetches the revision's page and the files the
README's table lists, from the published URL, and nothing else. The table is the list of what may
be taken.

## Moving the pin

1. Take the files:

   ```
   python3 -I repin.py REVISION
   ```

   `REVISION` is the revision's date, as its URL gives it. The script downloads each file the
   table lists from `https://dust.md/spec/record/v0/REVISION/`, checks that the revision's page
   lists each file's SHA-256, writes the JSON files into `spec/`, and rewrites the README's revision
   and hashes. It prints which files changed and commits nothing. If the revision or any file isn't
   published, or the page doesn't list a file's hash, it prints one `REFUSED:` line, exits 2 and
   writes nothing. A redirect is refused the same way and never followed.

   `--base URL` takes the files from another place that publishes revisions the same way, a mirror
   for one. The page that vouches for the hashes then comes from there too, so that place is what
   you are trusting.

2. Read what changed: the change log in the spec's §14 and in `conformance.md`, and `git diff spec/`
   for the corpus.

3. Run both suites:

   ```
   python3 -I -m unittest discover -s tests
   python3 -I run.py
   ```

   A case that now fails is work to do from the spec text. The corpus is never edited to make a
   case pass. A case carrying a tag the checker doesn't claim is skipped, by the
   [compatibility rule](corpus.md#the-compatibility-rule), until the checker claims it.

4. Write the table again:

   ```
   python3 -I run.py --table > results/corpus-table.md
   ```

   `tests/test_run.py` fails while the table is stale, and `tests/test_pin.py` fails while `spec/`
   and the README's hashes disagree.

5. Commit `spec/`, the README, the table and the checker's changes together, naming the new
   revision in the message.
