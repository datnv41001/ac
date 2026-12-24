"""Run 114: replace the head of the state bullet of the memory note (the part before the tail's anchor) with the state after run 114; the
tail from that anchor on is kept byte for byte. The new head must not hold the anchor at all. Numbers come from the closing facts, the
labels, the spot checks, Git and the files. Backups go to $W/logs/memory-before-r114/. MEMORY.md is not changed here.
Usage: r114_memory.py <memory dir> <W> <repo>"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

MEM, W, REPO = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
ANCHOR = "Review findings to carry:"
F = json.loads((E / "closing-facts-114.json").read_text(encoding="utf-8"))
F113 = json.loads((E / "closing-facts-113.json").read_text(encoding="utf-8"))
C, I, D, P, J, L = F["counters_after"], F["items"], F["docs"], F["measure"]["pg"], F["measure"]["journeys"], F["measure"]["lab_journeys"]
assert F["run"] == 114 and C == [114, 112, 2, 27, 7, 15] and F["head"]["backup"] == "70830ea" and I["done"] == 25 and I["tally"].get("IN_PROGRESS", 0) == 0, (F["run"], C, F["head"], I)
spot = re.search(r"run 114 spot check on Git HEAD \w+: (\d+) ok, (\d+) red", (E / "spotcheck-114.txt").read_text(encoding="utf-8"))
seeded = re.search(r"RESULT: seeded copies: (\d+) ok, (\d+) red", (E / "spotcheck-114-seeded.txt").read_text(encoding="utf-8"))
assert spot and spot.group(2) == "0" and seeded, (spot, seeded)
labels = dict(line.split("=", 1) for line in (E / "labels-114.txt").read_text(encoding="utf-8").strip().split("\n"))
assert labels["DAY"] == "2026-12-15" and labels["AT"] == F["at"] and labels["STARTED"] == F["lock"][19:24], labels
day = f"{labels['DAY'][8:10]}/{labels['DAY'][5:7]}/{labels['DAY'][:4]}"


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, encoding="utf-8", check=True).stdout


head = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 run 114 records:") and git("rev-parse", "--short", "HEAD~1").strip() == F["code"], head
dries = sorted(p.name for p in (W / "tmp").glob("r114-rehearsal-dry-*.txt"))
ran = [n for n in dries if "dry run complete" in (W / "tmp" / n).read_text(encoding="utf-8", errors="replace")]
stopped = sorted(set(dries) - set(ran))
sec = lambda s: int(s[0:2]) * 3600 + int(s[3:5]) * 60 + int(s[6:8])  # noqa: E731
LOCK_SECS = sec(labels["RELEASE"]) - sec(F["lock"][len("started="):][11:])
ST = F["stall"]
assert ST["repo_at_the_return"]["lock_present"] is False and ST["repo_at_the_return"]["head"] == F["head"]["backup"], ST
assert 0 < LOCK_SECS < 300, LOCK_SECS  # the lock was held under five minutes
assert sec(ST["first_command_after"]) < sec(F["lock"][19:]) < sec(labels["AT"] + ":00"), (ST["first_command_after"], F["lock"], labels["AT"])  # the turn resumed, then the lock was taken
since = f"{C[0]} with the lock, {C[1]} with progress, {C[2]} failed (runs 71 and 98), {C[3]} without the lock, {C[4]} since review 13, {C[5]} since ra 32 #3"
text = (
    f"- Current state after run 114 ({day} {labels['AT']}, HEAD `{head}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 114 (`AD-60u`, item `AD-60`) WAS THE WRITING RUN OF THE CLOSING: **AD-60 IS CLOSED AT L3 IN LAB (DONE; not accepted, lab evidence only)**. Item commit `{F['code']}` = three documents (module document `docs/INFLUENCE-OPERATIONS.md` D7 + the paragraph «Sàn PostgreSQL» D49; MKT-14 paragraph and table row of `docs/IMPLEMENTATION_STATUS.md`; link cell and text cell of the MKT-14 row of `docs/PR9-TRACEABILITY.md`, the `in_progress` and «mở» cells stay): "
    f"{D['edits']} edits by `$W/tmp/r114_patch_docs.py`, checked by `$W/tmp/r114_doccheck.py` ({D['names_ok']}/{D['names_total']} names, {D['statements_ok']} statement checks, the printout before the commit equals the one after it). Records commit `{head}`: item row DONE, the 15-field sheet moved to archive part E with CLOSING, RESULT and «Thách thức dành cho người phản biện», three risk rows of section 11, counters [{', '.join(str(x) for x in C)}], items {I['total']}: DONE {I['done']}, OPEN {I['tally']['OPEN']}, IN_PROGRESS 0, BLOCKED-OWNER 3 (AD-35, AD-49, AD-50). "
    f"NO TEST RAN IN RUN 114 (the code tree equals the measured tree `{F['measure']['tree']}`): the closing stands on run 113 (full PostgreSQL suite {P['pg_passed']} passed, {P['pg_failed']} known AD-44 failures, {P['pg_skipped']} skipped, {len(P['new'])} new; lab journeys {J['runnable_files']} files {L['jl_passed']} passed, {L['jl_skipped']} skipped, {L['jl_failed']} failed = contrast audits of other modules; the billing journey is intermittent; {J['server_files']} journey files need a live server and never ran here). Lock {labels['STARTED']}:{F['lock'][-2:]} -> {labels['RELEASE']} ({LOCK_SECS} seconds). "
    f"THE TURN STALLED {ST['minutes']} MINUTES BEFORE THE LOCK ({ST['last_write_before'][:5]} -> {ST['first_command_after'][:5]}): two queued scheduled prompts reached the running turn; no lock was held and the repository did not change (checked by command when the turn resumed: `$W/tmp/r114_stall.py` -> `r114-stall.json`); the rehearse-before-lock method is what kept this run from becoming a stale lock. "
    f"(1) OPEN RECORD DEFECT THAT NEEDS THE OWNER: the journal row of run 113 in `docs/AMC-AUTO-DEV-ARCHIVE.md` (part F) has FIVE cells for six columns and STAYS SO: the guard `$W/tmp/r72_guard.py` requires the archive's numstat to start «0 removed» (the archive only gains lines), so run 114 added an ERRATUM ROW directly below it instead of editing it; repairing the row itself needs the owner's permission to change one committed archive line (it is in the checkpoint's list of record rows left for the owner or ra 32 #4). Never plan to edit a committed archive line; write an erratum row (`c.journal` twice: the erratum first, then the run's row). "
    f"(2) Section 11 edits of run 114: the full-suite duration row ({F['old_duration']['old_minutes']} min / {F['old_duration']['old_seconds']} s -> {P['wall_minutes']} min / {P['pg_wall']} s), the two-hour rule row («tác tử chỉ đọc đang đọc sổ»; run 113 held {F['hold_113']} minutes), the MKT-14 row (AD-60 closed). The ledger reader (Explore) read {F['lines']} wrapped lines ({F['agent']['agent_tokens']} tokens, {F['agent']['agent_tool_uses']} tool uses; its `metadata.json` was overwritten when it was resumed to resend the report: the first usage is kept in `r114-agent-meta-first.json`); seven remarks located by command (`$W/tmp/r114_remarks.py`): two held, five history or definition. "
    f"(3) NEXT (run {F['next_run']}): OPENS WITH REVIEW 8 #14 (counter {C[4]} after run 114; models `$W/tmp/r107.py` for a review-only run, `$W/tmp/r90.py` and `r82.py` for a review with item work); THEN OPEN AD-59 (SAA-05 beyond the acceptance signal: payment provider, invoices, tax, refunds, proration, dunning, trial and credit, the operator's plan console; connecting the job gate to the real orchestration) WITH A 15-FIELD SHEET IN SECTION 8 BEFORE CODE and a design decision in archive part B (model `$W/tmp/r76.py`); start from `docs/PRODUCT_SPEC_V1.md` line 85 (SAA-05), `app/billing.py`, `app/billing_models.py`, `migrations/billing_contract.py`, `tests/test_billing.py`, `tests/browser_billing.py`, `app/static/billing-desk.js`, the sheet of AD-08 in archive part E; if the lock is past sixty minutes when the review ends, the sheet goes to run {F['next_run'] + 1}. Then AD-61. Next ra 32 (#4) at the head of run {F['next_r32']}. "
    f"(4) Tools of run 114 in `$W/tmp`: `r114.py <repo> <W> [--dry]` (writing run of a closing: sheet move, CLOSING, RESULT, CHALLENGE, erratum row, counters, checkpoint; facts from `closing-facts-113.json` and by command), `r114_a.sh` (lock, item documents: patch, doccheck, commit, doccheck again, dry run), `r114_b.sh` (prewrite, real write, shape, guard, records commit, backup, release; `REHEARSAL=1` with `R=<clone> WS=<temporary W>`), `r114_prewrite.py`, `r114_messages.py item|records`, `r114_model.py`, `r114_patch_docs.py`, `r114_doccheck.py`, `r114_spotcheck.py <repo> <W> [--seeded <dir>]`, `r114_seeded.py`, `r114_rehearse_setup.py` (temporary W `tmp/r114-w`), `r114_rehearse.sh <n>` (dry run on the clone), `r114_rehearse_b.sh` (whole part B on the clone), reading: `r106_readdelta.py`, `r113_cutread.py`, `r113_readdiff.py <rehearsal reading> <real reading>`, `r114_problems.py` (context of each problem), `r114_readnew.py` (new archive texts in full, doubled words old and new), `r114_facts.py` and `r114_facts2.py` (anchors and per-part facts), `r114_shapes.py` (cells of the archive tables). Rehearsal: {len(ran)} dry runs through, {len(stopped)} stopped on faults of the script, all before the lock; the lock phase took {LOCK_SECS} seconds. "
    f"(5) LESSONS OF THE TURN: rehearse the WHOLE lock phase on a `git clone --shared` + a temporary W whose logs carry the real names (masked lock copy, model files, a run-begin record with a fictitious hex token, `r114-dry-final.out` and a reading file newer than the preview) — it caught, while no lock was held, a KeyError of the messages tool (a Counter tally loses the keys that fall to zero), two wrong needles of the spot check and the guard's append-only rule; the rehearsal's reading of the documents found three stale sentences outside the first edit list; after an agent reports, read its «did not work as intended» part before using the result; a dry run rewrites the preview only in a real write: redo dry run and reading copy before each rerun of part B; `cut -c` splits UTF-8 (do not use it on Vietnamese output that must be read). "
    f"Spot check of the committed records: {spot.group(1)} ok, {spot.group(2)} red (seeded copies: {seeded.group(2)} red = the five checks fed by four seeds). Counters now {since}. "
    "Still open for the owner: no path to correct a RECONCILED outcome; the short blocker row of section 11; the wording «ghi ở lượt» with a time; the cadence (CronList shows */30 where the prompt says 15 minutes); the billing journey anomaly and three contrast audits (section 11); permission to repair the journal row of run 113 (see (1)); two counters named «có tiến triển» follow two rules (the total counts the review-only run 107, the ra 32 counter does not: the rule is written in its own cell). Carried question of part two (decision of run 94, open for the owner or the next ra 32): dates, addresses and phone numbers of a letter count as figures of the scope check."
)
note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(hits) == 1 and lines[hits[0]].startswith("- Current state after run 113 ("), hits
old = lines[hits[0]]
assert old.count(ANCHOR) == 1 and "r114" not in old
tail = old[old.index(ANCHOR):]
assert text.rstrip().endswith("scope check.") and text.count(ANCHOR) == 0
backup = W / "logs" / "memory-before-r114"
if backup.exists():  # a second attempt after a failed assert: the note is put back from this backup first
    assert (backup / "amc-project-location-and-env-caveats.md").read_bytes() == note.read_bytes(), "the note differs from its backup"
else:
    backup.mkdir()
    (backup / "memory-index").mkdir()
    shutil.copy2(note, backup / "amc-project-location-and-env-caveats.md")
    shutil.copy2(MEM / "MEMORY.md", backup / "memory-index" / "MEMORY.md")
index_before = (MEM / "MEMORY.md").read_bytes()
lines[hits[0]] = text + tail
note.write_bytes(eol.join(lines).encode("utf-8"))
after = note.read_bytes().decode("utf-8").split(eol)
check = [line for line in after if line.startswith("- Current state after run ")]
assert len(check) == 1 and check[0].count(ANCHOR) == 1 and check[0][len(text):] == tail and "\n" not in check[0] and "\r" not in check[0], (len(check), check[0].count(ANCHOR))
assert len(after) == len(lines) and (MEM / "MEMORY.md").read_bytes() == index_before
(W / "tmp" / "r114-memory-head.txt").write_text(text + "\n", encoding="utf-8", newline="\n")
print(f"state bullet: {len(old)} -> {len(check[0])} chars (head {len(text)}, tail {len(tail)} kept) | eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'} | lines {len(lines)} | index {len(index_before)} bytes unchanged | anchor count {check[0].count(ANCHOR)} | rehearsal dry runs {len(ran)} ({len(stopped)} stopped) | lock seconds {LOCK_SECS}")
