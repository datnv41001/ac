---
name: amc-ledger-full-read-in-heavy-context
description: AMC loop — the ledger must be read in full every run; when the
  context is too heavy for a direct read, delegate the full read to a read-only
  subagent, verify by delta, and never copy hashes from its digest
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

The automation prompt requires `docs/AMC-AUTO-DEV-LEDGER.md` to be read in full before anything else in each run (about 448 wrapped lines, 256 KB — roughly half a context). When my own context cannot hold that (runs 54–56, 2026-12-12), do this instead of silently skipping:

1. Prove identity with `r43_ledger_delta.py <repo> <HEAD>` (expected `removed 0 | added 0`) and read verbatim the rows that will be edited (their joins in the preview).
2. Wrap the ledger (`$W/tmp/r42_wrap.py <ledger> <out>`) and launch a read-only subagent (`general-purpose`, told to use only Read, no writes, no git, never print `.env`/`run-begin.out`) to read all lines in offset/limit chunks and report: read proof, rules for a run, section 0 counters, item statuses, the AD-05 sheet's standing requirements, the M3 criteria, owner decisions, blockers, and any contradiction with the plan. It took about 5 minutes and ran in parallel with the pre-lock checks; the lock was taken before it finished and repo edits began only after cheap read-only prep.
3. Say in the report exactly how the ledger was read (by a subagent, delta-verified), as a limit.

**Why:** run 54 skipped the full read with only a delta (reported as a limit); runs 55–56 showed the subagent read is affordable and caught extra conditions (ruff over `app tests migrations scripts`, the «Khi đóng một milestone» paragraph required when closing M3).

**How to apply:**
- The subagent's digest is second-hand: in run 56 it mistyped one commit hash (`0b1dd1f` for `0b6dd1f`). Take hashes, anchors and numbers only from the file or tool output ([[never-hand-transcribe-hashes]]).
- In a fresh context read directly instead; the project note's NEXT block says which.
- Do not read the agent's output file or poll it; wait for its notification while doing read-only work (a background `sleep 50` keeps the turn alive without ending it with the lock held).

Related: [[amc-project-location-and-env-caveats]], [[amc-read-a-valid-caller-first]].
