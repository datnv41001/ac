---
name: amc-protected-docs-need-approval
description: For the AMC auto-dev loop, the owner decides changes to the
  schedule prompt and protected governance docs; present the exact scope for
  approval instead of applying, and keep governance work minimal so the loop
  returns to product work
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

For the AMC project, when a change touches the automation prompt (and its verbatim copy `docs/AMC-AUTO-DEV-INSTRUCTIONS.md`), ledger sections 1, 3, 4, 5, 6, existing rows of section 10, or `docs/AMC-MASTER-INSTRUCTIONS.md`, do not apply it: present the exact scope (place, old text, new text, real impact) for the owner's approval. Everything else (ledger sections 0, 7, 8, 9, 11, 12, the archive, new docs, scripts and tests) can be changed directly.

**Why:** On 2026-12-11 the owner confirmed the V2 operating method and then wrote (in Vietnamese) "Với những nội dung cần sửa Instructions hoặc tài liệu được bảo vệ, hãy trình đúng phạm vi thay đổi để tôi phê duyệt, không tự vượt cơ chế khóa", plus: no full rewrite of the Instructions, no re-initialisation, "không dành thêm nhiều lượt chỉ để hoàn thiện hệ thống quản trị", "Không tiếp tục tranh luận hoặc chỉnh sửa Instructions nếu không phát hiện vấn đề có ảnh hưởng thực tế", and "Hãy tiếp tục từ AD-01 theo trạng thái hiện tại".

**How to apply:**
- Record each pending change as a numbered proposal in archive part G of `docs/AMC-AUTO-DEV-ARCHIVE.md` (old and new text) and summarise it in the reply; apply only after the owner approves, then update the prompt and its copy together and verify with the script noted in [[amc-project-location-and-env-caveats]].
- Section 10 of the ledger is protected as a whole in practice. The owner's wording protects «các dòng có sẵn ở mục 10» (existing rows), and on 2026-12-13 (run 74) I read that as permission to add a NEW row for a question to the owner; the closing guard (`$W/tmp/r72_guard.py`) compares the whole section with HEAD and refused the write, so the three record files had to be restored to the item's commit before writing again. A new question for the owner that changes the order of work goes to archive part G as the next numbered proposal with old and new text (G-8 and G-10 are order proposals), plus the run report. Before deciding where such a row goes, read the guard's list of protected sections; my note above saying «existing rows» was my reading, not the guard's rule.
- Before drafting a proposal G-n or a new «awaiting the owner» note, read the whole table of ledger section 10 first: the question may already have its row there. On 2026-12-13 (run 76) I drafted a proposal for a secret store (KMS) for the webhook signing secrets; the read-only reader that had read the ledger in full reported that section 10 already holds the row «Triển khai production: KMS, TLS, sao lưu, giám sát», so the proposal was dropped before any write and the sheet and the risk row only point at the existing row. A session that reads only the lines it edits does not see such rows, which is one more reason the full read of the ledger stays mandatory (lesson 125 of `docs/AMC-AUTO-DEV-LESSONS.md`).
- Only propose a protected change when a verified problem has real impact (a contradiction with an owner instruction, a state that can be lost, a count that can be silently reset). Handle everything else directly in the ledger's working sections.
- Keep one session of governance work short; the owner measures the loop by product value (who benefits, what work AMC can take over, whether the output is usable, cost), not by commits, documents, tests or modules.
- When the owner's message is ambiguous about approval (they asked "you've updated and finalized the Instructions, right?" instead of saying "approved"), answer with the true state and ask one clear question with "approve all" as the first option; that resolved it on 2026-12-11 (they chose "Duyệt cả sáu").
- The protected texts mirror each other: the prompt's ten steps and ledger section 5's ten steps carry the same sentences. A proposal must name every mirror, otherwise one place keeps the old sentence; check with `grep` for the old sentence across the prompt copy, the ledger and the Master Instructions after applying.
- A rule that tells lock-free (BUSY) runs to write the ledger contradicts the lock itself. Count such runs through an append-only file outside the repo (`$W/logs/run-tally.log`) that the next lock holder folds into the ledger counters.
- The owner asked for these specific mechanisms, so check they exist before claiming they do: separate counters for total, productive, failed and BUSY runs with independent 8-run and 32-run review counters; classification of every skipped test; a tested restore of the backup; decision packages with 11 fields for the owner; verification of the first three productive automated runs against 12 proofs (archive part F).

Clauses moved from the index line on 2026-12-17:
- G-1 to G-6 were approved and applied on 2026-12-11
- G-7 (the lock owner interrupted by a restart), G-8 (one AD-20 research run between AD-05 groups, proposed by the 32-run review) and G-9 (breadth of the matrix row-3 sweep: test every identifier field, or classify fields by what they reference and test only those that select a record of another scope
- proposed by the fifth eight-run review in run 42, the classification applied meanwhile as the automation's stated reading of criterion (2) of M3) are awaiting the owner since 2026-12-12, and G-10 (an item on the output quality of the AI roles before AD-58, AD-57, AD-60, AD-59
- proposed by review 9) since 2026-12-13
- keep governance sessions short and return to product work (AD-01 onward)
