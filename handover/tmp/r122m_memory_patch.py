# r122m_memory_patch.py — run 122 (main session, after the release): bring the memory files to the state after run 122.
# Index (MEMORY.md): the stop-state line -> the closed-run line + the new feedback line; the project-location line's state;
# the closing-library line's clause; the lab-down line's outcome. Project-location note: a new «Current state after run 122»
# bullet above the run-121 bullet (which is demoted, not deleted). Closing-library topic file: the detail of run 122.
# Idempotent. Usage: r122m_memory_patch.py
import os
import pathlib

M = pathlib.Path(r"C:\Users\PC\.zcode\cli\memories\projects\app-flutter-4011cd2fabf832d8\memory")
OLD_MEM = M / "amc-run-122-in-progress.md"
NEW_MEM = M / "amc-run-122-closed.md"


def load(path):
    raw = path.read_bytes()
    return raw.decode("utf-8").replace("\r\n", "\n"), (b"\r\n" in raw)


def save(path, text, crlf):
    path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))


assert NEW_MEM.exists() and (M / "feedback" / "amc-stop-state-resume-signals.md").exists()

# ---------- MEMORY.md (the index) ----------
index = M / "MEMORY.md"
text, crlf = load(index)
if "(amc-run-122-closed.md)" in text:
    print("index: already applied")
else:
    lines = text.split("\n")
    stop = [n for n, line in enumerate(lines) if line.startswith("- [AMC STOP STATE — run 122 not closed](amc-run-122-in-progress.md) — ")]
    assert len(stop) == 1, stop
    lines[stop[0]:stop[0] + 1] = [
        "- [AMC run 122 closed / next run 123](amc-run-122-closed.md) — run 122 (AD-59h, code of part three of AD-59) CLOSED 17/12/2026 15:25 "
        "after 18 lockless arrivals: the STOP STATE of 16/12 is OVER — never report «CẦN CHỦ DỰ ÁN TẠM DỪNG LỊCH» again and never rebuild the lab "
        "again; HEAD `5e78f8f` (`c23662c` sheet, `c054c7b` code, `5e78f8f` records); counters 122/120/2/45/7/23; floor 1310/794/516/43; fingerprint "
        "`e7000ae9da77` no. 221; lab rebuilt from empty 17/12 13:47 (port 51500, billing [1, 2, 3, 4], full PostgreSQL suite NOT re-run); follow-ups: "
        "an erratum row for «hai tệp phép thử đã có» (archive line 424: one existing test file, 12 files), the checkpoint's schedule sentence format "
        "(patch 6 of r122.py), two open risk rows, a measurement run for the full PostgreSQL suite; state note `tmp/r122m-state.txt`",
        "- [AMC stop state: resume signals](feedback/amc-stop-state-resume-signals.md) — during a stop state the arriving prompt text is the same "
        "whether the owner resumed or a flood keeps sending: run `CronList` and one engine check first; resume only when the automation's own counters "
        "moved (enabled true, runCount advanced, lastRunAt = this arrival) and record the reading as an assumption in the closing, the report and the "
        "risk table; each stop-state arrival = one tally line + one note + the report, no ledger write, never `CronPauseSelf` again after `paused:false`",
    ]
    text = "\n".join(lines)
    head = "- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) — "
    pl = [n for n, line in enumerate(text.split("\n")) if line.startswith(head)]
    assert len(pl) == 1, pl
    line = text.split("\n")[pl[0]]
    marker = "state after run 121: HEAD `52416d8`"
    assert line.count(marker) == 1 and line.endswith("user writes Vietnamese"), line[line.index(marker):line.index(marker) + 80]
    new_state = (
        "state after run 122 (17/12/2026 15:25): HEAD `5e78f8f`, tree clean; run 122 (AD-59h) is closed — commits `c23662c` (sheet), `c054c7b` "
        "(code of part three of AD-59, 12 files), `5e78f8f` (records); counters 122/120/2/45/7/23 (18 lockless arrivals folded), review 8 #15 at the "
        "head of run 123, rà 32 #4 at run 131; floor 1310/794/516/43; fingerprint `e7000ae9da77` no. 221; the STOP STATE of 16/12 is OVER (the owner "
        "repaired Docker Desktop and re-enabled the automation; the «continue» was read from the owner's acts and recorded as an assumption — see the "
        "run 122 memory and the stop-state feedback above); lab rebuilt from empty 17/12 13:47 on port 51500, billing [1, 2, 3, 4], `amc-auto-model` "
        "absent, full PostgreSQL suite NOT re-run on the rebuilt lab; AD-59 IN_PROGRESS: run 123 = review 8 #15 then the page of part three (field 8 "
        "for the page first, model run 120), then a later run for the `except` mutations and the fixed acceptance journey of part three; known record "
        "defect awaiting an erratum row: «hai tệp phép thử đã có» in the journal row of run 122 (one existing test file, 12 files in all); the state, "
        "hazards, closing models and per-run history are in the note (its run-121 bullet is kept below the current one as superseded); user writes Vietnamese"
    )
    text = text.replace(line, line[:line.index(marker)] + new_state)
    old_detail = " (per-run detail: 42 further clauses live in the topic file; 41 of them moved from the index on 2026-12-15)."
    assert text.count(old_detail) == 1, text.count(old_detail)
    text = text.replace(old_detail, "; run 122: when the application's state changes twice in a row the checkpoint's parenthetical «(sau chuỗi … báo "
                             "tạm dừng)» is left dangling behind the middle state (found by reading the REAL preview, fixed under the lock by a "
                             "format-preserving patch and one 90-second rehearsal); count the files of the item commit by `git show --name-status` "
                             "before writing a group list into a journal row (a hard-coded «hai tệp phép thử đã có» was wrong: one existing test file)"
                             " (per-run detail: 43 further clauses live in the topic file; 42 of them moved from the index on 2026-12-15).")
    old_lab = "the lab is rebuilt with `auto_lab.py up` then (fingerprint APPROVED) `migrate`, and must be verified before new migrations; iterate a migration on a scratch copy `amc_test_*` of the lab database before the real rehearsal;"
    assert text.count(old_lab) == 1, text.count(old_lab)
    text = text.replace(old_lab, "the lab WAS rebuilt this way on 17/12/2026 in 37 seconds (`auto_lab.py up` → fingerprint APPROVED → `migrate`, every "
                             "line read by SELECT); iterate a migration on a scratch copy `amc_test_*` of the lab database before the real rehearsal "
                             "(proven with 004 on 17/12);")
    save(index, text, crlf)
    print("index: updated (stop-state line replaced, project-location state, closing-library clause, lab-down outcome)")

# ---------- project-location note ----------
note = M / "amc-project-location-and-env-caveats.md"
text, crlf = load(note)
old_head = "- Current state after run 121 (16/12/2026 09:50, HEAD `52416d8`;"
if "- Current state after run 122 (17/12/2026 15:25, HEAD `5e78f8f`;" in text:
    print("project-location note: already applied")
else:
    old_full = (old_head + " compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
                "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): ")
    assert text.count(old_full) == 1, (text.count(old_head), text.count(old_full))
    new_bullet = (
        "- Current state after run 122 (17/12/2026 15:25, HEAD `5e78f8f`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > "
        "<tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): run 122 (label `AD-59h`, item `AD-59`; first arrival 10:53:55 on 16/12, lock "
        "17/12 14:52:09–15:25:19) is CLOSED and the STOP STATE of 16/12 14:27 – 17/12 13:41 is over: do NOT report «CẦN CHỦ DỰ ÁN TẠM DỪNG LỊCH» and do "
        "NOT rebuild the lab again. Commits on `main`: `c23662c` (sheet: fields 8, 9, 11 of AD-59 before the code), `c054c7b` (code of part three, 12 "
        "files: new `migrations/billing/004_payments.sql`, `app/billing_payments.py`, `tests/test_billing_payments.py`; modified the billing modules, "
        "`app/main.py`, `migrations/apply.py`, `migrations/billing_contract.py`, `tests/test_billing.py`, the runtime lock record), `5e78f8f` "
        "(records: ledger, archive +6 rows, lesson 170); tree clean, `backup/HEAD.txt` == HEAD. Guard counters `122 120 2 45 7 23 62 25` (18 lockless "
        "arrivals folded: 3 with the Docker error, 15 in the stop state); floor 1310/794/516/43 (default suite 718,11 s on `c054c7b`); fingerprint "
        "`e7000ae9da77` no. 221; targeted SQLite 38 passed / 43 skipped, lab arm 81 passed; 0 model call. The «continue» of 17/12 was read from the "
        "owner's acts (Docker repaired; automation `enabled:true` / `active`, `runCount` 222, `lastRunAt` 13:41:16 = that arrival), no message "
        "«tiếp tục»: recorded as an assumption in «Lượt trước» and the journal row («giả định ghi ở đây») — if the owner says otherwise, follow the "
        "owner. LAB: rebuilt from empty 17/12 13:47:21–13:47:58 after Docker Desktop's factory reset of 16/12 13:18:29 (not the loop's; other "
        "projects' Docker data gone too): `amc-auto-pg` on loopback port **51500** (the env file was rewritten by `up`: source `$W/lab/auto.env`, "
        "never type a port), every line at its last version read by SELECT, billing `[1, 2, 3, 4]` (004 first executed on the scratch copy "
        "`amc_test_r122_scratch` at 13:50 and dropped afterwards; applied to the lab by the pre-lock rehearsal at 14:10), `amc-auto-model` absent "
        "(image gone; `model-up` only when the sheet allows model calls, do not pull weights). The FULL PostgreSQL suite was NOT re-run on the "
        "rebuilt lab (said in «Lab», the checkpoint and a risk row): plan a measurement run after part three. AD-59 (IN_PROGRESS): parts one and two "
        "complete, part three has its code (assumed gateway `AssumedGateway` in process, payments with a request key, refunds, dunning `past_due` → "
        "`unpaid`; decision row in archive part B); NEXT = run 123: review 8 #15 at the head of the run (7 progressed runs since #14), then the PAGE "
        "of part three (field 8 for the page first; model of a page run: run 120), then a later run for the `except` mutations and the fixed "
        "acceptance journey of part three (models: runs 118 and 121); rà 32 #4 at the head of run 131. Open with the owner: proposals G-7 to G-10; "
        "two risk rows of section 11 added by run 122 (the Docker reset; `CronPauseSelf` answering `paused:false` under a prompt flood); the sender "
        "of the 16/12 prompt flood. Known record defect to correct by an ERRATUM ROW in the next closing (the archive only gains lines): the journal "
        "row of run 122 (archive line 424) says of `c054c7b` «hai tệp phép thử đã có» — the commit modifies ONE existing test file "
        "(`tests/test_billing.py`) and adds one, 12 files in all (`git show --name-status c054c7b`; the builder is r122.py line 609, hard-coded "
        "«hai»); the wording indicators of the full ledger read stand under «Chỉ báo, chưa sửa» in «Lượt trước» (documentation run). Tools of run "
        "122 in `$W/tmp`: closing `r122.py` (patches 5, 5b–5e, 6; reads the tally log, `r122m-state.txt`, `r122m-resume-facts.json` and the "
        "`labrebuild-1-*` logs — a copy must drop or feed those reads), `r122_messages.py`, `r122_sheet.py`, `r122_item_message.py`, `r122_title.py`, "
        "`r122_evidence.py`, `r122_labels.py`, `r122_spotcheck.py` (44 checks, seeds 1–9), lock phase `r122_a.sh` → `r122_sheet.sh` → `r122_fp.sh` → "
        "`r122_commit.sh` → `r122_default.sh` → `r122_c.sh` (dry stops for the preview; `WRITE=1` writes), post driver `r122m_post.py` (the token "
        "scan reads every file under tmp, rehearsal clones included), helpers `r122m_lab_rebuild.sh`, `r122m_scratch.py` (create|apply|arm|drop), "
        "`r122m_lab_rehearse.sh`, `r122m_rehrun.sh <finished|running> <n> 1` (records rehearsal on a fresh clone, about 90 s), `r122m_realdiff.py` "
        "(two previews line by line, token diff), `r122m_realdiff2.py` (a preview against the previous records commit as a readable token diff), "
        "`r122m_rowprint.py`; state note `$W/tmp/r122m-state.txt` (head = closed, history below). The checkpoint's schedule sentence now reads «…trước "
        "đó `paused` ở đầu lượt 121 (sau chuỗi 15 lượt 74..88 báo tạm dừng, rồi `active` ở đầu lượt 119 và lượt 120); tiếp tục kiểm…»: print it "
        "before writing the next closing's regexes. Lessons of the stop state and of this closing: [[amc-stop-state-resume-signals]], "
        "[[amc-run-122-closed]], [[amc-closing-library-gotchas]].\n"
        "- Superseded state bullet after run 121 (16/12/2026 09:50, HEAD `52416d8`; kept for the details it still holds — tools, hazards and open "
        "decisions of the runs to 121; the current state is the bullet above; a 29 KB line, read with `grep -m1 \"^- Superseded state bullet after "
        "run 121\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    )
    text = text.replace(old_full, new_bullet)
    save(note, text, crlf)
    print("project-location note: new current bullet inserted, run-121 bullet demoted")

# ---------- closing-library topic file ----------
topic = M / "feedback" / "amc-closing-library-gotchas.md"
text, crlf = load(topic)
if "**Run 122 (17/12/2026), the schedule state changed twice in a row.**" in text:
    print("closing-library topic: already applied")
else:
    clause = (
        "\n\n**Run 122 (17/12/2026), the schedule state changed twice in a row.** The checkpoint's schedule sentence is rebuilt by a regex on the old "
        "sentence (`CP_B`: «trước đó `<status>` (ở đầu lượt N) (sau chuỗi …»), and the parenthetical «(sau chuỗi 15 lượt 74..88 báo tạm dừng)» — it "
        "describes the OLDER state (`active` again after the series) — stayed at the end of the new sentence, now behind the MIDDLE state: «`paused` ở "
        "đầu lượt 121 (sau chuỗi 15 lượt 74..88 báo tạm dừng)». `problems 0`, the spot check (44 checks) and nine seeds were green; only reading the "
        "changed passages of the REAL preview found it — the character diff of `r122m_previewdiff.py` was too noisy on a 12 KB row, a token diff with "
        "context (`r122m_realdiff2.py`) made it readable, and comparing the real preview with the green rehearsal (`r122m_realdiff.py`) proved that "
        "values were the only other differences. Fix under the lock (patch 6 of `r122.py`, original kept beside it): the replaced span now ends with "
        "the parenthetical and the new text keeps the older clause inside it — «(sau chuỗi 15 lượt 74..88 báo tạm dừng, rồi `active` ở đầu lượt 119 "
        "và lượt 120)» — a form the next run's `CP_B` regex still matches; a three-state chain «trước đó …, trước đó nữa …» was rejected because the "
        "copied regexes would have misparsed it silently as shape A. One rehearsal on a fresh clone (90 s), then the dry run again: the new real "
        "preview differed from the read one by the time label and the repaired parenthetical only; lock held 33 minutes in all. Also from this run: a "
        "group list hard-coded in a journal row («hai tệp phép thử đã có») did not match the commit (ONE existing test file modified, 12 files) and "
        "was committed — count the files of the item commit by `git show --name-status` and compare them with every group list before the write; the "
        "correction is an erratum row in the next closing.\n"
    )
    save(topic, text.rstrip("\n") + clause, crlf)
    print("closing-library topic: clause appended")

# ---------- the outdated stop-state memory ----------
if OLD_MEM.exists():
    OLD_MEM.unlink()
    print("removed", OLD_MEM.name)
print("memory patch done")
