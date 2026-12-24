"""Run 109: replace the head of the state bullet of the project note with the result of run 109 (the tail from «Review findings to
carry:» is carried unchanged: no review in this run). Dry by default; --write applies after a backup of the note.
Usage: r109_memory.py <memory dir> <W> <repo> <agent folder> [--write]"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

MEM, W, repo, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
WRITE = "--write" in sys.argv[5:]
note = MEM / "amc-project-location-and-env-caveats.md"
E = W / "evidence" / "AD-60"
F = json.loads((E / "closing-facts-109.json").read_text(encoding="utf-8"))
meta = json.loads((agent / "metadata.json").read_text(encoding="utf-8"))
HEAD_COMMIT = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
SUBJECT = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%s"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()
assert SUBJECT.startswith("AD-60 run 109 records:") and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip().startswith(HEAD_COMMIT), (SUBJECT, HEAD_COMMIT)
assert F["run"] == 109 and F["code"] == "aa8953a" and F["calls"]["calls"]["used"] == 0, (F["run"], F["code"])
assert F["counters_after"] == [109, 107, 2, 27, 2, 10] and F["items"]["total"] == 62 and F["items"]["done"] == 24, F["counters_after"]
T, N = F["tests"], F["facts"]
LED = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")
FH = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \(.*?\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest",
                next(r for r in LED.split("\n") if r.startswith("| Sàn test |")))
assert FH and FH.group(3) == F["code"] and [int(x) for x in FH.group(4, 5, 6, 7)] == F["floor"], (FH and FH.groups(), F["floor"])
FLOOR = F["floor"]
LOCK_FULL = re.search(r"T(\d\d:\d\d:\d\d)$", F["lock"]).group(1)
RELEASE = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", (W / "logs" / "AD-60p-release.log").read_text(encoding="utf-8")).group(1)
DRIES = sorted(int(re.search(r"dry-(\d+)\.out", p.name).group(1)) for p in (W / "logs").glob("AD-60p-dry-*.out"))
assert DRIES, DRIES
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(hits) == 1 and lines[hits[0]].startswith("- Current state after run 108 ("), hits
old = lines[hits[0]]
TAILMARK = "Review findings to carry:"
assert old.count(TAILMARK) == 1 and old.count("Owner decisions still open:") == 1 and old.index(TAILMARK) < old.index("Owner decisions still open:")
tail = old[old.index(TAILMARK):]
assert "NEXT (run 109" not in tail
head = (
    f"- Current state after run 109 (15/12/2026 {F['at']}, HEAD `{HEAD_COMMIT}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 109 (`AD-60p`, item `AD-60`) WROTE THE WITHDRAWAL CODE of the influence line (commit `{F['code']}`, {len(F['files'])} files): migration `migrations/influence/007_withdrawal.sql` "
    "(influence_versions [1..7]: `withdrawn` in the two CHECK constraints, three withdraw columns — reason of 1..240 characters, time, author —, CHECK of the reason, column grant, two trigger functions replaced), "
    f"route `PUT …/outcomes/<id>/withdraw` with `reason` and `expected_version` in `app/influence_execution.py` ({T['routes']} execution routes; 409 for a second withdrawal, a reconciled outcome or a stale version; a receipt on a withdrawn outcome 409), "
    "SQLite mirror in the model, `migrations/influence_contract.py` = [1..7], startup tests of both files follow version 7, two new test functions (journey + rival/raw SQL; "
    f"the file has {T['functions']}); totals ignore a withdrawn outcome; audit event `influence.outcome_withdrawn`. "
    f"Tests: red on the old code ({T['red'][0]} failed: no route); SQLite final {T['sqlite'][1]} passed, {T['sqlite'][2]} skipped; PostgreSQL lab FIRST {T['lab_first'][0]} failed, {T['lab_first'][1]} passed — "
    "THE LAB CAUGHT A MIGRATION DEFECT: the PL/pgSQL trigger `influence_outcome_reconcile` read its three new columns without `NEW.` (500 instead of 409; SQLite saw nothing because its mirror does not read the migration file) "
    f"-> fixed, draft objects of version 7 removed from the lab (`$W/tmp/r109_reinstall.py`, {F['draft_rows']} rows), fingerprint appended a second time, lab migrated again, lab run 2: {T['lab'][1]} passed; "
    f"mutations {T['mutations'][0]}/{T['mutations'][1]} killed on the lab (file mutated and reverted after each test); inventory 1 passed; {T['varchar']} varchar widths ok; ruff ok; "
    f"default suite on the clean tree {FLOOR[0]} collected, {FLOOR[1]} passed, {FLOOR[2]} skipped, {FLOOR[3]} subtests (NEW FLOOR: +{F['floor_growth'][0]} passed, +{F['floor_growth'][1]} skipped, two functions x two items; "
    "slow — another session rendered video on the same machine). "
    f"Fingerprints: draft `{F['fingerprint_draft']}` ({F['fingerprint_count'] - 1}) then `{F['fingerprint']}` ({F['fingerprint_count']}); the committed tree checked again by command: same fingerprint, APPROVED. "
    "Record repair from the full read: «Lịch» names run 98 by its write time 21:27 (was the lock time 18:51), checked against the journal row. "
    f"Counters now 109 with the lock, 107 with progress, 2 failed (runs 71 and 98), 27 without the lock, {F['counters_after'][4]} since review 13, {F['counters_after'][5]} since ra 32 #3. "
    f"NEXT review 8 (#14) OPENS run {N['next_review_run']} (= review run + 8), next ra 32 (#4) at the head of run {N['next_r32']} (each failed or lockless run moves them by one run). "
    f"Items {F['items']['total']}, DONE {F['items']['done']}, OPEN {F['items']['tally'].get('OPEN')}, IN_PROGRESS 1 (AD-60), BLOCKED-OWNER {F['items']['tally'].get('BLOCKED-OWNER')}. "
    f"Lock {LOCK_FULL} -> {RELEASE} (run-end with the token of this run). "
    f"Reader agent (Explore): {F['lines']} wrapped lines, {meta['totalTokens']} tokens, {meta['totalToolUseCount']} tool uses, {meta['totalDurationMs'] // 1000} s (lock {N['agent_age']} minutes old). "
    "Its six findings were checked by command before use: «Lịch» true (repaired); three not errors (suite hours in «Trước đó»; two annotated section-10 lines; «509» is run 108's own measurement); "
    "two known and left («6/6 đột biến» annotated at run 95; the average of the ra-32 review in the archive). "
    f"Closing model for a code run with a migration and a new version of an open item: `$W/tmp/r109.py <repo> <W> [--dry] [--provisional]` ({len(DRIES)} dry runs in `$W/logs/AD-60p-dry-*.out`: "
    f"{', '.join(str(n) for n in DRIES if n < DRIES[-1])} provisional or stopped on checks of the script; the real write was compared with the last provisional dry run through the reading file). "
    "The caps of review 12 hold (field 10 grew at most 700, field 11 at most 500 characters: details live in the journal row and the measure rows of the archive). "
    "AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), page parts at `152d649`, `1843293`, `68762f4`, `e7c2ee0`, `0a26104`, module document at `6af8fca` "
    f"(STALE for the withdrawal path: 29 routes, [1..6], node id `at_version_6`), withdrawal code at `{F['code']}`. "
    f"LEFT: the page button «Rút lại» on the outcomes block of `#/influence` (reason field, `expected_version` from the view, reload after the withdrawal; `app/static/influence-desk.js` holds only a comment promising it), "
    "a journey step in `tests/browser_influence_execution.py`, the module document update (routes 30, migrations 7, `withdrawn`, the node ids) with a doccheck, the MKT-14 line in `docs/IMPLEMENTATION_STATUS.md` and "
    "`docs/PR9-TRACEABILITY.md`, the closing at L3 in lab (models `r79.py`, `r86.py`) rerunning ALL browser journeys and the FULL PostgreSQL suite in that closing run (last full run at run 73; the lab arm of run 109 ran "
    f"the two influence test files only); after AD-60: AD-59, AD-61. NEXT (run {N['next_run']}, lock `AD-60`): the page button «Rút lại» + the journey step + the module document update. "
    "Field 8 of the AD-60 sheet holds the withdrawal requirement since run 106 (written before the code); fields 10 and 11 were compared with the test files by command before «Chưa làm» was written. "
    "Still open for the owner: no path to correct a RECONCILED outcome; the short blocker row of section 11; the wording «ghi ở lượt» with a time; the cadence (CronList shows */30 where the prompt says 15 minutes). "
    "Carried question of part two (decision of run 94, open for the owner or the next ra 32): dates, addresses and phone numbers of a letter count as figures of the scope check. "
)
new = head + tail
(W / "tmp" / "r109-memory-head.txt").write_text(head, encoding="utf-8", newline="\n")
for phrase in ("- Current state after run 109 (", TAILMARK, f"NEXT (run {N['next_run']}, lock `AD-60`): the page button", "Owner decisions still open:", "Page hazards found in runs 100 to 102"):
    assert new.count(phrase) == 1, (phrase, new.count(phrase))
for stale in ("Current state after run 108", "NEXT (run 109"):
    for m in re.finditer(re.escape(stale), new):
        where = "head" if m.start() < len(head) else "carried tail"
        print(f"STALE «{stale}» in the {where}: …{new[max(0, m.start() - 160):m.end() + 160]}…")
assert "Current state after run 108" not in new and "NEXT (run 109" not in new
assert not any(mark in new for mark in ("N['", "F['", "T['")), "an unevaluated placeholder in the state bullet"
lines[hits[0]] = new
body = eol.join(lines)
print(f"state bullet: {len(old)} -> {len(new)} chars (head {len(head)}, carried tail {len(tail)}); note bytes {len(raw)} -> {len(body.encode('utf-8'))}")
if WRITE:
    backup = W / "logs" / "memory-before-r109"
    backup.mkdir(parents=True, exist_ok=True)
    assert not (backup / note.name).exists(), "the backup of this run exists already"
    for name in ("amc-project-location-and-env-caveats.md", "MEMORY.md", "feedback/amc-closing-library-gotchas.md", "feedback/amc-read-the-preview-not-only-the-lint.md",
                 "feedback/amc-ledger-full-read-in-heavy-context.md", "feedback/amc-new-table-sqlite-vs-postgres.md", "derive-counters-and-silent-checks.md"):
        shutil.copy2(MEM / name, backup / name.replace("/", "__"))
    note.write_bytes(body.encode("utf-8"))
    print("written; backup in", backup)
