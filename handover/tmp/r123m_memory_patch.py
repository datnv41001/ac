"""Run 123, main session: the memory updates after the release (closure facts only; the post-release outcome is appended by
a second, smaller patch). Idempotent through markers: every write asserts that its target text is not already there.
Usage: r123m_memory_patch.py <memory dir>"""
import sys
from pathlib import Path

M = Path(sys.argv[1])


def edit(name, pairs, must_all=True):
    p = M / name
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        assert s.count(old) == 1, (name, s.count(old), old[:70])
        s = s.replace(old, new)
    p.write_text(s, encoding="utf-8", newline="\n")
    print("edited", name, len(pairs))


def append(name, clause):
    p = M / name
    s = p.read_text(encoding="utf-8")
    assert clause[:60] not in s, (name, "clause already there")
    p.write_text(s.rstrip("\n") + "\n" + clause.strip("\n") + "\n", encoding="utf-8", newline="\n")
    print("appended", name, len(clause))


# 1. the run memory: closed instead of in preparation
old = M / "amc-run-123-in-progress.md"
assert old.exists()
old.unlink()
(M / "amc-run-123-closed.md").write_text('''---
name: amc-run-123-closed
description: AMC run 123 (AD-59i, item AD-59) CLOSED 2026-12-17 17:46 — review 8 no. 15 at the head of the run, the page of
  part three of #/billing (fourth Chromium journey), an erratum row for run 122's journal row, five repairs of the full ledger
  read; HEAD cc8bc9c; next = run 124 tests and except mutations of part three (refund decision note decided first); review 8
  no. 16 and ra 32 no. 4 both open at the head of run 131
metadata:
  type: project
---

**Run 123 (label `AD-59i`, item `AD-59`) is CLOSED: lock taken 2026-12-17 17:31:40, released 17:46:22 (14 min 42 s) after 88 minutes of preparation without a lock (first arrival 16:03:16; a second identical arrival at 16:24:47 was the same run).** HEAD `cc8bc9c` on `main`, tree clean, `backup/HEAD.txt` == HEAD. Read `$W/tmp/r123m-state.txt` for the preparation log.

- Commits: `bcc207a` 17:31:51 (sheet: fields 8 and 11 of AD-59 before the page, +2711 and +284 characters), `c4b02db` 17:33:35 (page of part three: `app/static/billing-desk.js`, `app/static/billing-desk.css`, `app/static/index.html`, `tests/browser_billing.py`; +553/−10; NO fingerprint — static files and tests are outside it), `cc8bc9c` 17:46:15 (records: ledger 19 lines, archive +18 rows, lesson 171).
- What the run wrote: management review 8 no. 15 (window runs 115..122, every number from `tmp/r123_review_facts.py`, copy in `evidence/AD-59/review15-facts.json`; counter «từ review 8» 7 → 0); the page of part three of `#/billing` (sections «Thanh toán giả định», «Hoàn tiền», «Nhắc nợ»; journey `test_owner_pays_fails_runs_dunning_and_refunds_through_the_page`, red on the old page then green); an ERRATUM row in archive part A for the journal row of run 122 («hai tệp phép thử đã có» → one existing test file modified, one added, 12 files); five repairs of the full ledger read outside the protected sections (the measurement label of «Lab», the file list of `c054c7b` in «Sàn test» (+`migrations/registry-runtime.lock.json`), the blocker note of the checkpoint (ten malformed rows, not one), one English word, the plan clause of «Hạng mục đang làm» (names review 16 and ra 32 no. 4)).
- Measures: guard counters `123 121 2 45 0 24 62 25`; default suite on `c4b02db` 794 passed, 516 skipped, 43 subtests in 618,41 s — floor 1310/794/516/43 unchanged; four journeys 68,50 s (steps 93–218 ms, 18 readings, 18 pictures of part three among 108, all from the UNDER-LOCK run through `AMC_BILLING_SCREENSHOTS`, `evidence/AD-59/screens-123/`); fingerprint `e7000ae9da77` no. 221 unchanged; 0 model call; three subagents of one session, all finished before the lock (ledger reader 1274916 tokens / 31 tool uses; page 6553246 / 61; closing tools 25472356 / 147).
- Kept as limits in the records: the refund decision note (`note` of `POST /refunds/<refund_id>/decide`, the page's «Ghi chú duyệt») is accepted and length-checked, then dropped everywhere (no column in `billing_refunds`, not in the audit event `billing.refund_decided`, not in `refund_view`) — on both arms; written in field 15 and «Lượt trước»; one intermediate red log of journey 4 (a page bug) was overwritten by the page agent under the same name; the full PostgreSQL suite is still NOT re-run on the rebuilt lab; «Chỉ báo, chưa sửa» carried forward with counts taken by command (run 123 dropped the report about `r116.py`/`r109.py` — not reproducible).
- NEXT = run 124 (label `AD-59j`): FIRST the refund decision note in fields 8 and 15 (store it by a migration = a new fingerprint, or drop the field), then the `except` mutations of part three (`app/billing_payments.py`; model runs 118 and 121), the fixed acceptance journeys of part three and of part two into field 10 and archive part B, then `docs/BILLING-OPERATIONS.md`; a later measurement run for the full PostgreSQL suite. Review 8 no. 16 and ra 32 no. 4 both open at the head of run 131. Guard of a run that closes no item: `124 122 2 45 1 25 62 25`.
- Tools of run 123 in `$W/tmp`: closing `r123.py` (the records agent's file patched by the main session: `r123m_patch1.py`, `r123m_patch2.py`, `r123m_patch3.py` and two direct fixes; originals `r123m-original-1712/`, `r123m-original-1725/`), lock phase `r123_a.sh` → `r123_sheet.sh` → `r123_copy.sh` → `r123_journey.sh` → `r123_commit.sh` → `r123_default.sh` → `r123_c.sh` (dry stops for the preview; `WRITE=1` writes, guard, commit, backup, release), `r123_post.py`, `r123_messages.py`, `r123_item_message.py`, `r123_title.py`, `r123_evidence.py` (53-check `r123_spotcheck.py`, seeds 1–9), `r123_labels.py`, `r123_rehearse_setup.py`, `r123rec_rehrun.sh <finished|running> <n> 1` (fresh clone each, about 35 s), review tools `r123_review_facts.py` / `r123_review_text.py`; main-session helpers `r123m_previewdiff.py`, `r122m_realdiff.py`, `r123m_agentmeta.py`, `r123m_lines.py`, `r123m_tocmp.py`, `r123m_evidence_agents.py`.

**Why:** the next arrival must not re-open a closed run, and run 124 starts from this state (HEAD, counters, the open follow-ups).
**How to apply:** at the next AMC arrival check `git -C $W/main log -1` and the lock first; HEAD at or above `cc8bc9c` and no lock → run 124 starts as written above. Lessons of this run: [[amc-read-the-preview-not-only-the-lint]], [[amc-rehearse-before-lock]], [[amc-closing-library-gotchas]], [[verify-pre-compaction-anchors-before-closing]], [[amc-run-preparation-pitfalls]]. The preceding run: [[amc-run-122-closed]].
''', encoding="utf-8", newline="\n")
print("run memory written; in-progress memory deleted")

# 2. the index
led = (M / "MEMORY.md").read_text(encoding="utf-8")
lines = led.split("\n")
i122 = next(i for i, l in enumerate(lines) if l.startswith("- [AMC run 122 closed / next run 123]"))
i123 = next(i for i, l in enumerate(lines) if l.startswith("- [AMC run 123 in preparation]"))
iloc = next(i for i, l in enumerate(lines) if l.startswith("- [AMC project location & env caveats]"))
lines[i122] = ("- [AMC run 122 closed](amc-run-122-closed.md) — run 122 (AD-59h, code of part three of AD-59) CLOSED 17/12/2026 15:25 after 18 lockless arrivals: "
               "the STOP STATE of 16/12 is OVER — never report «CẦN CHỦ DỰ ÁN TẠM DỪNG LỊCH» again and never rebuild the lab again; lab rebuilt from empty 17/12 13:47 "
               "(port 51500, billing [1, 2, 3, 4], full PostgreSQL suite NOT re-run); its erratum row was written in run 123; details in the file")
lines[i123] = ("- [AMC run 123 closed / next run 124](amc-run-123-closed.md) — run 123 (AD-59i) CLOSED 17/12/2026 17:46 (lock 14 min 42 s): review 8 #15 at the head of the run, "
               "the page of part three of `#/billing` (`c4b02db`, fourth Chromium journey), erratum row for run 122's journal row, five repairs of the full ledger read; "
               "HEAD `cc8bc9c` (`bcc207a` sheet, `c4b02db` page, `cc8bc9c` records); counters 123/121/2/45/0/24; floor 1310/794/516/43; fingerprint `e7000ae9da77` no. 221; "
               "next run 124 = the refund decision note decided first (fields 8 and 15), then `except` mutations of part three, fixed acceptance journeys of parts two and three, "
               "`docs/BILLING-OPERATIONS.md`; review 8 #16 and rà 32 #4 at the head of run 131; state note `tmp/r123m-state.txt`")
row = lines[iloc]
a = row.index("state after run 122 (17/12/2026 15:25):")
b = row.index("user writes Vietnamese")
new_state = ("state after run 123 (17/12/2026 17:46): HEAD `cc8bc9c`, tree clean; run 123 (AD-59i) is closed — commits `bcc207a` (sheet), `c4b02db` (page of part three of AD-59), "
             "`cc8bc9c` (records); counters 123/121/2/45/0/24; review 8 #16 and rà 32 #4 both at the head of run 131; floor 1310/794/516/43; fingerprint `e7000ae9da77` no. 221; "
             "lab rebuilt from empty 17/12 13:47 on port 51500, billing [1, 2, 3, 4], `amc-auto-model` absent, full PostgreSQL suite NOT re-run on the rebuilt lab; "
             "AD-59 IN_PROGRESS: run 124 = the refund decision note decided first in fields 8 and 15 (it is accepted then dropped), then the `except` mutations of part three "
             "(models runs 118 and 121), the fixed acceptance journeys of parts two and three, `docs/BILLING-OPERATIONS.md`; the state, hazards, closing models and per-run history "
             "are in the note (the run-122 and run-121 bullets are kept below the current one as superseded); ")
lines[iloc] = row[:a] + new_state + row[b:]
text = "\n".join(lines)


def index_clause(start, clause, before=None):
    global text
    lines_ = text.split("\n")
    i = next(i for i, l in enumerate(lines_) if l.startswith(start))
    row = lines_[i]
    assert clause not in row
    if before:
        k = row.index(before)
        row = row[:k] + clause + row[k:]
    else:
        row = row.rstrip() + " " + clause
    lines_[i] = row
    text = "\n".join(lines_)


index_clause("- [Verify pre-compaction anchors before closing]", "Run 123: a carried report is a claim too — one command did not reproduce «r116.py and r109.py carry the same description», so the new «Lượt trước» drops it with the reason; a disputed count is checked against `git show` before it is called wrong.")
index_clause("- [Derive counters; silent check ≠ run]", "run 123: counts quoted in a new «Lượt trước» come from commands inside the closing with asserts that stop it when the wording «hai lần» no longer holds; agents' usage read from metadata copies with `status == completed` asserted.")
index_clause("- [AMC run preparation pitfalls]", "run 123 closed after 88 minutes of preparation for 14 min 42 s of lock: budget the main session's review of the records tools as the longest step; tell a records agent to carry the previous «Chỉ báo, chưa sửa» list and to read usage numbers from metadata copies; copy the page agent's red journey log to `logs/<label>-journey-red.log` before the lock (its name does not match the closing's glob).")
index_clause("- [AMC rehearse before the lock]", "Run 123: the rehearsal's placeholder for the model before-measure hid that NO real script took it — name the producer of every file the closing reads in the real order; a quick dry on the standing rehearsal workspace is two seconds an iteration (reset its clone to the item commit first); `sorted()[-1]` over four journeys' observation files picks journey 1's (name the file); the write stamps its own minute (compare committed rows with the preview with that value masked).")
index_clause("- [Read the preview, not only the lint]", "Run 123: behind `problems 0` — «usage files not there at write time» while all three agents had finished, the previous «Chỉ báo, chưa sửa» list dropped, a «Bắt đầu bằng» repeating the plan of «Việc ưu tiên», a supplement hung on the wrong list, numbers of the page agent's clone run reading as measured under the lock: a rewritten row that carries a list must carry the list. ", before=" (per-run detail")
(M / "MEMORY.md").write_text(text, encoding="utf-8", newline="\n")
print("index updated")

# 3. the project note: the current state bullet after run 123, the run-122 bullet demoted
head122 = ("- Current state after run 122 (17/12/2026 15:25, HEAD `5e78f8f`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): ")
assert (M / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8").count(head122) == 1
new_bullet = (
    "- Current state after run 123 (17/12/2026 17:46, HEAD `cc8bc9c`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    "run 123 (label `AD-59i`, item `AD-59`; first arrival 16:03:16 on 17/12, a second identical arrival 16:24:47 during the preparation, lock 17:31:40–17:46:22) is CLOSED: management review 8 no. 15 at the head of the run "
    "(window 115..122, numbers by `tmp/r123_review_facts.py`, copy in `evidence/AD-59/review15-facts.json`), the PAGE of part three of `#/billing` (sections «Thanh toán giả định», «Hoàn tiền», «Nhắc nợ»; fourth Chromium journey "
    "`test_owner_pays_fails_runs_dunning_and_refunds_through_the_page` in `tests/browser_billing.py`), an ERRATUM ROW in archive part A for the journal row of run 122, and five repairs of the full ledger read outside the protected "
    "sections (label of «Lab», file list of `c054c7b` in «Sàn test», blocker note of the checkpoint (ten malformed rows), one English word, plan clause of «Hạng mục đang làm»). Commits on `main`: `bcc207a` (sheet: fields 8 and 11 before the page), "
    "`c4b02db` (page: three static files + the journey file; NO fingerprint), `cc8bc9c` (records: ledger 19 lines, archive +18 rows, lesson 171); tree clean, `backup/HEAD.txt` == HEAD. Guard counters `123 121 2 45 0 24 62 25`; "
    "floor 1310/794/516/43 UNCHANGED (default suite 618,41 s on `c4b02db`); four journeys 68,50 s (steps 93–218 ms; 18 pictures of part three among 108, all from the under-lock run: `evidence/AD-59/screens-123/`); "
    "fingerprint `e7000ae9da77` no. 221 unchanged; 0 model call; three subagents of one session, all finished before the lock (reader 1274916 tokens / 31 tool uses; page 6553246 / 61; closing tools 25472356 / 147). "
    "LAB unchanged since run 122: `amc-auto-pg` on loopback port **51500** (source `$W/lab/auto.env`, never type a port), billing `[1, 2, 3, 4]`, `amc-auto-model` absent; the FULL PostgreSQL suite was NOT re-run on the rebuilt lab (a measurement run after part three). "
    "NEXT = run 124 (label `AD-59j`; models runs 118 and 121): FIRST decide the refund decision note (P1: `note` of `POST /refunds/<refund_id>/decide` is accepted, length-checked, then dropped — no column, not in the audit event, not in the view; "
    "written in field 15 and «Lượt trước») by writing fields 8 and 15 (store it by a migration = a new fingerprint, or drop the field), then the `except` mutations of part three (`app/billing_payments.py`), the fixed acceptance journeys of part three "
    "and of part two into field 10 and archive part B, then `docs/BILLING-OPERATIONS.md`. Review 8 no. 16 and rà 32 no. 4 BOTH open at the head of run 131. Open with the owner: G-7 to G-10; two risk rows of section 11 added by run 122; the sender of the 16/12 prompt flood. "
    "«Chỉ báo, chưa sửa» carried in «Lượt trước» with counts taken by command: seven doubled closing sentences in «Việc kế», the end of stage four, the rule sentence about the full PostgreSQL suite, field 6 without a page sentence for part two, "
    "ten malformed blocker rows, «mục tiêu SQLite»; run 123 DROPPED the carried report about `r116.py`/`r109.py` (not reproducible by `tmp/r123m_tocmp.py`). Tools of run 123 in `$W/tmp`: closing `r123.py` (the agent's file patched by the main session; originals "
    "`r123m-original-1712/`, `r123m-original-1725/`), `r123_messages.py`, `r123_item_message.py`, `r123_title.py`, `r123_evidence.py`, `r123_labels.py`, `r123_spotcheck.py` (53 checks, seeds 1–9), lock phase `r123_a.sh` → `r123_sheet.sh` → `r123_copy.sh` → "
    "`r123_journey.sh` (AMC_BILLING_SCREENSHOTS) → `r123_commit.sh` → `r123_default.sh` → `r123_c.sh`, post driver `r123_post.py`, rehearsal `r123_rehearse_setup.py` + `r123rec_rehrun.sh <finished|running> <n> 1`, review tools `r123_review_facts.py` / "
    "`r123_review_text.py` (regenerated by `r123_c.sh` with the real AT; the facts JSON is measured BEFORE the lock), helpers `r123m_previewdiff.py`, `r122m_realdiff.py`, `r123m_agentmeta.py`, `r123m_lines.py`; state note `$W/tmp/r123m-state.txt` (head = closed, preparation log below). "
    "The checkpoint's «Bắt đầu bằng» now names only the first step (the plan stands once in «Việc ưu tiên»): print both before writing the next closing's regexes. Lessons: [[amc-run-123-closed]], [[amc-read-the-preview-not-only-the-lint]], [[amc-rehearse-before-lock]], [[amc-closing-library-gotchas]].\n"
    "- Superseded state bullet after run 122 (17/12/2026 15:25, HEAD `5e78f8f`; kept for the details it still holds — the lab rebuild, the stop state, the tools of run 122; the current state is the bullet above; read with "
    "`grep -m1 \"^- Superseded state bullet after run 122\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): ")
edit("amc-project-location-and-env-caveats.md", [(head122, new_bullet)])

# 4. the topic files
append("feedback/amc-read-the-preview-not-only-the-lint.md", '''
Run 123 (the records agent's preview, 56 KB, read span by span behind `problems 0` and green rehearsals): «Lượt trước» said the agents' usage files were «not there at write time» although all three agents had finished before the lock (the main session read the numbers from the metadata copies instead); the new row dropped run 122's whole «Chỉ báo, chưa sửa» list; the new «Bắt đầu bằng» of the checkpoint repeated the plan of «Việc ưu tiên» almost word for word — the doubled-passage class the ledger reader had reported in the same run; the page supplement of «Việc kế» hung on «12 quyết định» instead of inside the bracket of amendments; the erratum said the defect was found «after the commit of run 123»; step timings, readings and pictures came from the page agent's clone run while the text read as measured under the lock (the journey test writes them through `AMC_BILLING_SCREENSHOTS`; run 120's script set it — a closing's numbers must name the run that produced them). A row that carries a list (open reports, follow-ups) must carry the list when another session rewrites it: print the old row's items and count each again by command before the new row is written. One carried item did not survive its command (see [[verify-pre-compaction-anchors-before-closing]]).''')
append("feedback/amc-rehearse-before-lock.md", '''
Run 123 (a records run with three agents; 21 rehearsals, 14 min 42 s of lock): (a) the rehearsal's PLACEHOLDER inputs hid a missing producer — no real lock-phase script took the model before-measure (`logs/<label>-model-before.txt`: the agent's part A never called `r116_model.py`; runs 121 and 122 did) and only a line-by-line comparison of the scripts with the earlier runs found it: list every file the closing reads and name the script that writes it in the REAL order; (b) a quick dry on the standing rehearsal workspace (copy the patched tools into `tmp/<run>-recw/tmp`, run `r<N>_c.sh` dry only) is two seconds an iteration — iterate there and prove with the full runner in both modes afterwards (35 s each once stable); the workspace's clone must sit on the item commit (drop the rehearsal records commit) or `r<N>_c.sh` refuses; (c) a real-mode-only bug the rehearsal cannot see: four journeys write `browser-observations*.json` into one folder and `sorted()[-1]` returns journey 1's file (`.` sorts after `-`) — name the file a closing must read; (d) `r<N>_c.sh` regenerates the review text with AT = now at each call, so the committed rows differ from the preview that was read by the write minute (17:44 → 17:46 in two places): compare committed rows with the preview with that value masked; (e) the runner prints only the last 30 lines of the spot check — when it goes red, run the spot check by hand on the workspace to see the line (my own repair of «Sàn test» tripped its «unchanged» check; the check now expects the old row plus exactly the inserted file).''')
append("feedback/amc-closing-library-gotchas.md", '''
Run 123: the review header must keep the library's shape «(lần thứ N) · viết lúc HH:MM ngày DD/MM/YYYY ở đầu lượt R» — a header «viết ở đầu lượt …, ghi vào lưu trữ lúc HH:MM cùng ngày» failed `_schedule_problems` (caught in the records agent's fifth rehearsal); the library's `git()` helper returns `git show <rev>:<doc>` without the trailing newline — count lines as `len(split) - (1 if last == "" else 0)` and never equate `wc -l` with a reader's count (426 against 427: state both); the cap of field 11 (500 characters a run) is shared between a page agent's sheet amendment and the closing's progress note — a 441-character requirements text left 58 for the note, replaced by 283 before the sheet commit (`c.brief` measures whole-run growth); `Closing.replace()` trusts nothing of the old row — call `trust_text(old_row)` when the new text quotes numbers of the row it replaces; facts measured before the rehearsals go stale where rehearsal clones multiply (`r123-records-clone-<n>`): measure review facts right before the lock and scope a count to its window (the 52nd clone dir was the run's own, not «before the window»).''')
append("verify-pre-compaction-anchors-before-closing.md", '''
Run 123: a carried report is a claim too — «`r116.py` and `r109.py` carry the same description sentence» had been carried from «Lượt trước» to «Lượt trước» since run 118; one command (`tmp/r123m_tocmp.py`: docstring sentences and long identical lines of the two files) did not reproduce it, so the new row drops it with the reason instead of copying it again. And the other way round: the ledger reader's ««sửa ở hai tệp phép thử» repeats the archive's wrong count» did not stand — `git show` and the two files showed the two fixes of run 122 in two different files (one existing, one new): check a disputed count against the commit before writing that it is wrong.''')
append("derive-counters-and-silent-checks.md", '''
Run 123: counts quoted in a new «Lượt trước» came from commands inside the closing itself (seven doubled closing sentences counted per phrase = 2 each, the end of stage four, the malformed blocker rows by pipes outside code spans, the ledger's lines, the reader's own line count parsed from its report file) with asserts that stop the closing when the wording «hai lần» no longer holds; agents' usage is read from metadata copies (`r123m_agentmeta.py`) with `status == "completed"` and integer totals asserted; a key typed into an f-string but registered under another name (`BAD['blocker_cols']`) stopped the first rehearsal — when the text uses a dict's keys, register the dict with all of them; `sorted()[-1]` of file names is not «the file of the newest journey» (see [[amc-rehearse-before-lock]]).''')
append("feedback/amc-run-preparation-pitfalls.md", '''
Run 123 (closed 17:46 after 88 minutes of preparation, 14 min 42 s of lock): the three agents finished at 16:25, 16:29 and 16:56, and the main session's review of the records tools (599 lines plus the preview) then took 90 minutes and found six wording or structure faults behind green rehearsals — budget that review as the longest step of a run, and tell a records agent up front to carry the open reports of the previous «Lượt trước» and to read usage numbers from the metadata copies when the agents have finished. The journey red log lives in the page agent's workspace under a name the closing's glob does not match (`AD-59i-page-red-journey4.log`): copy it byte for byte to `logs/<label>-journey-red.log` before the lock, and let the closing assert that the journey file was not modified after that red run (mtime against mtime) and that the page files are younger. A review's facts JSON is measured before the rehearsals and only the TEXT is regenerated under the lock — re-measure the facts right before the lock, after the last clone was created.''')
print("memory patch done")
