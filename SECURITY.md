# Reporting a security problem

The checker is run on files from people the reader doesn't know, so a file that misleads it or
brings it down is a security problem.

Report one privately: on this repository's **Security** tab, choose **Report a vulnerability**.
Please don't open a public issue for it.

## What counts

- A file the checker reports wrongly: a finding it misses, a note it calls verified that isn't, or
  a `CHECKED` line that doesn't match the file.
- A file that makes `check.py` crash with a traceback, run without end, or use time or memory far
  out of proportion to its size.
- Anything that makes the checker write a file, or reach the network when it wasn't asked to.

A report is most useful with the file, the command that was run and what was printed. If the file
holds writing that isn't yours to share, say so and send the smallest file that still shows the
problem.

## What goes elsewhere

- A problem in the format itself, or a disagreement between the spec and its corpus, is an erratum
  for the spec. Report it as the [pinned revision](https://dust.md/spec/record/v0/2026-12-13) asks.
- A bug with no security effect is an ordinary issue.

## Which version

Fixes land on `main`. Only the newest revision of `main` is supported.
