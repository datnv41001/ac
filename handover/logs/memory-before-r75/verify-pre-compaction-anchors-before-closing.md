---
name: verify-pre-compaction-anchors-before-closing
description: AMC closings — a closing script drafted before a context compaction holds unverified assumptions about files; read every anchor, table shape and history from the real files before the first dry run, and measure each criterion with a tool instead of asserting it passed
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

A closing script written from a summary (before or across a context compaction) carries guesses about the repository. Before running it, read from the real files: the structure of the rows and sheets it edits, the shape of every table it parses, the commit history it counts, and the exact text of swap anchors. When closing against stated criteria (a milestone's "no test was deleted or loosened"), measure each one with Git or a script and report any exception as an exception, not as a clean pass.

**Why:** In AMC run 61 (2026-12-13, closing M3 and AD-05) the drafted script needed 13 dry runs before the real write. Wrong assumptions written from the summary: the matrix's added-test table was read as ending at its first paragraph (it is 43 rows interleaved with paragraphs); a commit was assumed not to touch `migrations/` (it appended the runtime lock record); a commit hash was assumed to be 7 characters; a swap anchor had the backtick in the wrong place; the pre-existing modified test files were six in my head and four in Git. The criterion-(5) check by Git also surfaced a conditional tolerance recorded in run 21 (`4c30f0e`, AD-53) that a "criteria met" sentence would have hidden. This was my own finding, not user feedback.

**How to apply:** After a compaction, treat every anchor and count in a drafted script as unverified until printed from the file. Dump the relevant lines (index, length, first characters) into one UTF-8 file and read it before the first dry run. Put each helper in a script file: in the same run three inline `python -c` one-liners failed on nested quotes, a missing bracket and a non-ASCII shell pattern, and the Read tool rejected files that start mid-character. Write the real files only after the in-memory plan passes (`Closing.write()` first, other documents after). Report recorded exceptions next to the criterion they belong to, and name the decision they leave to the owner. Related: [[check-existing-tools-before-writing]], [[amc-read-a-valid-caller-first]], [[derive-counters-and-silent-checks]], [[amc-report-precision-feedback]].
