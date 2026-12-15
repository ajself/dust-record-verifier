# Contributing

## The one rule: clean room

The checker is written from the pinned revision's published spec and corpus, and nothing else.
**No implementation of the format is read or copied**: no other checker's or recorder's source, and
no tests but the corpus. This holds for a person and for a coding agent working on a change.

If you have read an implementation of the format, please report the problem as an issue and leave
the fix to someone who hasn't. The full rule and the reason for it are in
[docs/repinning.md](docs/repinning.md#the-clean-room-rule).

## What a change needs

- **Standard library only.** The checker has no dependencies and runs on Python 3.9 and later.
- **A section to point at.** A change in what the checker accepts or reports names the section of
  the pinned spec it follows. Where the spec leaves a reading open, the reading chosen is written
  down in `docs/`.
- **A test.** Both of these pass before and after:

  ```bash
  python3 -I -m unittest discover -s tests
  ```

  ```bash
  python3 -I run.py
  ```

- **The corpus as published.** The files in `spec/` are never edited to make a case pass. They
  change only by re-pinning, which [docs/repinning.md](docs/repinning.md) covers.

## Reporting a problem

- A security problem goes through [SECURITY.md](SECURITY.md), not a public issue.
- A problem in the format or its corpus is an erratum for the spec, reported as the
  [pinned revision](https://dust.md/spec/record/v0/2026-12-13) asks.
- Anything else is an issue here. The file, the command and what was printed make it quick to
  act on. Don't attach a record that holds writing you wouldn't publish.

## License

Contributions are accepted under the Apache License 2.0, the license of the repository
([`LICENSE`](LICENSE)).
