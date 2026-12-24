---
name: amc-memory-tools-own-only-their-paragraph
description: AMC per-run memory tools — the application's own memory writer adds
  to and rewraps memory files after they were written, so a second pass must
  replace only the paragraph or line the tool owns (run 131); plus the scope of
  an evidence tool's own secret scan
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Run 131 (18/12/2026). The memory patch tool of the run asserted byte equality on its second pass and stopped on «the feedback file on disk differs»: after the first pass (17:22) the application's own memory writer had added two sections and metadata keys (`node_type`, `originSessionId`) to the new feedback file, extended the feedback index line of MEMORY.md, added a paragraph to an older feedback file and changed two frontmatters. Its additions were accurate and worth keeping.

**Why:** two writers share the memory directory; a tool that insists on its own bytes either fails or destroys the other writer's content.

**How to apply:**
- A memory tool touches only what it owns: it replaces ONE paragraph of the closed record (found by a marker, up to the next blank line), inserts an index line or a state bullet only when it is missing, keeps a feedback file that exists, and judges an appended paragraph present by its first 60 characters. Never `assert file == tool_text` on a second pass.
- Write the memory in two passes: first right after the release (the closed record ends with «post-release still open» and what is owed), again when the post-release is done. Rehearse the second pass on a copy of the REAL memory directory taken after the first pass — that is the only way the other writer's changes show.
- An evidence tool's own secret scan must cover what it copies (plus the logs folder and the evidence folder), not the whole workspace: the main session's token scan already reads all of it (run 131: 718 523 files, 53 minutes, clean). The evidence tool's whole-workspace scan took 65 minutes and stopped on week-old lab logs of another run — 15 per-test PostgreSQL DSNs in `logs/AD-05-*.log` and `logs/AD-19b-ruff-all-folders.log` of 12/12/2026, listed in `evidence/AD-61/secret-scan-old-findings-131.txt` for the owner and left untouched. Rule: a secret-like hit in a file OF THE RUN stops the tool; in an older file it is listed (path, offset, category — never the text).
- `.replace()` or `.strip()` on the closing brace of a literal takes the whole run of adjacent literals (implicit concatenation binds first): in a state-close tool every comma of half a line vanished. Compute such a value in a variable of its own.

Run 132 (18/12/2026) additions: a rehearsal copy of an evidence folder must keep the modification times (`cp -p`) — plain `cp` makes every older file look like a file of the run, and the «of this run» stop fired on run 131's old-findings list; and the tool's own old-findings lists name the pattern categories («password=…»), so the evidence tool must skip `secret-scan-old-findings-*` or every run re-lists the list before it. Write the memory in the first pass without the evidence labels (lock time from the masked lock copy, release time from the release log, figures from the closing facts and Git; cross-check the labels only when they exist) — the labels come an hour later, after the token scan.

Related: [[amc-usage-limit-stall-and-takeover]], [[feedback/amc-closing-scripts-joined-operators]], [[feedback/amc-closing-library-gotchas]].
