---
name: check-existing-tools-before-writing
description: Before writing a helper tool or test fixture in the AMC loop, check
  the evidence hash list and the project note's tool span for an existing one —
  especially right after a context compaction
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Before writing any new helper tool for the AMC auto-dev loop, look in `$W/evidence/AD-05/tools-sha256.txt` and the tool notes of the project note ([[amc-project-location-and-env-caveats]]) for one that already exists.

**Why:** In run 45 (2026-12-12), right after a context compaction, I wrote `r45_mutate_pg.py` although `code_mutate_pg.py` (the mutation tool that keeps `AMC_TEST_PG`) had existed since run 35 and was listed in the hash list. I had to record the duplicate in the ledger and lesson 80. This was my own finding, not user feedback.

**How to apply:** After a compaction, treat the tool inventory as unknown until re-read from the hash list or the note; prefer existing tools over new ones, and state it in the records when a duplicate slips through. Related: [[mutation-specs-compile-and-keep-logs]], [[derive-counters-and-silent-checks]].
