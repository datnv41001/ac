"""Run 108: replace the head of the state bullet of the project note with the result of run 108 (the tail from «Review findings to
carry:» is carried unchanged: no review in this run). Dry by default; --write applies after a backup of the note.
Usage: r108_memory.py <memory dir> <W> <repo> <agent folder> [--write]"""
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
F = json.loads((E / "closing-facts-108.json").read_text(encoding="utf-8"))
meta = json.loads((agent / "metadata.json").read_text(encoding="utf-8"))
HEAD_COMMIT = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
SUBJECT = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%s"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()
assert SUBJECT.startswith("AD-60 run 108 records:") and (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip().startswith(HEAD_COMMIT), (SUBJECT, HEAD_COMMIT)
assert F["run"] == 108 and F["head"]["head"] == "6af8fca" and F["doc"]["code"] == "6af8fca" and F["calls"]["calls"]["used"] == 0, (F["run"], F["head"])
assert F["counters_after"] == [108, 106, 2, 27, 1, 9] and F["items"]["total"] == 62 and F["items"]["done"] == 24, F["counters_after"]
D, RG, WD, N = F["doc"], F["registry"], F["wording"], F["facts"]
LED = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")
FH = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \(.*?\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest",
                next(r for r in LED.split("\n") if r.startswith("| Sàn test |")))
assert FH and FH.group(3) == "0a26104" and N["floor_run"] == 106, (FH and FH.groups(), N["floor_run"])
FLOOR = [int(x) for x in FH.group(4, 5, 6, 7)]  # the floor row of the committed ledger; this run did not change it
LOCK_FULL = re.search(r"T(\d\d:\d\d:\d\d)$", F["lock"]).group(1)
LOCK_AT = LOCK_FULL[:5]
RELEASE = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", (W / "logs" / "AD-60o-release.log").read_text(encoding="utf-8")).group(1)
DRIES = len(list((W / "logs").glob("AD-60o-dry-*.out")))
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(hits) == 1 and lines[hits[0]].startswith("- Current state after run 107 ("), hits
old = lines[hits[0]]
TAILMARK = "Review findings to carry:"
assert old.count(TAILMARK) == 1 and old.count("Owner decisions still open:") == 1 and old.index(TAILMARK) < old.index("Owner decisions still open:")
tail = old[old.index(TAILMARK):]
assert "OPEN RECORD ERROR" not in tail
head = (
    f"- Current state after run 108 (15/12/2026 {F['at']}, HEAD `{HEAD_COMMIT}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 108 (`AD-60o`, item `AD-60`) WROTE THE MODULE DOCUMENT `docs/INFLUENCE-OPERATIONS.md` (commit `{D['code']}`, {D['lines']} lines, {N['template_sections']} sections after `docs/PR16-ONBOARDING.md`, for AD-09 and the execution line of AD-60; "
    "level stated exactly: AD-09 closed at L3 in lab, AD-60 NOT closed) and REPAIRED THE OPEN RECORD ERROR of run 107 in «Lịch»: the row now reads "
    f"«`active` ở đầu lượt 107 và lượt 108 (lượt 108 mở lúc {LOCK_AT}, {F['gap']} phút sau khi lượt 107 nhả khóa lúc {F['prev_release']}), lượt thứ hai mươi liên tiếp» (the whole clause is compared after the swap). "
    f"No code, no test, no model call: the code tree equals the tree of the floor `0a26104` ({len(F['files_since_floor'])} files changed since that tree, all under docs/; {FLOOR[0]} collected, {FLOOR[1]} passed, {FLOOR[2]} skipped, {FLOOR[3]} subtests, measured at run {N['floor_run']}). "
    f"Every name of the document taken by script from the code and checked again before the commit (`$W/tmp/r108_doccheck.py <repo> <W> <out>`: {D['names_ok']}/{D['names_total']} names, {D['statements_ok']} statement checks ok; two drafts caught: "
    f"execution routes are declared relative to the router prefix and open with the brief id path parameter `/{{brief_id}}`; step times must be read from the run the document cites). "
    f"Counters now 108 with the lock, 106 with progress, 2 failed (runs 71 and 98), 27 without the lock, 1 since review 13, 9 since ra 32 #3. "
    f"NEXT review 8 (#14) OPENS run {F['next_review_run']} (= review run + 8), next ra 32 (#4) at the head of run {F['next_r32']} (each failed or lockless run moves them by one run). "
    "Items 62, DONE 24, OPEN 34, IN_PROGRESS 1 (AD-60), BLOCKED-OWNER 3. "
    f"Lock {LOCK_FULL} -> {RELEASE} (run-end with the token of this run). "
    f"Reader agent (Explore): {F['lines']} wrapped lines, {meta['totalTokens']} tokens, {meta['totalToolUseCount']} tool uses, {meta['totalDurationMs'] // 1000} s (lock {F['agent_age']} minutes old). "
    "Its three findings were checked by command before use: «Lịch» true (repaired); «wrong minute of the last fingerprint» did NOT hold "
    f"(`migrations/registry-runtime.lock.json` was written at {RG['registry_written']}, inside run {RG['fp_run']} ({RG['fp_run_start']} to {RG['fp_run_end']}); «ghi ở lượt» followed by a time is the wording of {WD['uses_timed']} places in {WD['rows_with_convention']} ledger rows "
    "and names the time of writing inside a run, not a run label: kept unchanged, listed in the checkpoint as easy to misread, for the owner or the next ra 32); "
    f"blocker row true and left as it is (second data row of the blocker table of section {N['blocker_section']} has {N['blocker_cells']} cells for {N['blocker_cols']} columns, unclear which cell is missing: for the owner or the next ra 32; listed in the checkpoint). "
    "Closing model for a run that adds the module document of an open item and repairs one ledger row: `$W/tmp/r108.py <repo> <W> [--dry] --agent-out <reader output file>` "
    f"({DRIES} dry runs in `$W/logs/AD-60o-dry-*.out`: 1 to 9 and 12 stopped on checks of the script or on a fact defined after its use — the journal row is built BEFORE the ledger swaps, so define a fact before the journal row; "
    "the real write was compared with the last dry run: the reading files were identical). "
    "AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), page parts at `152d649`, `1843293`, `68762f4`, `e7c2ee0`, `0a26104`, module document at `6af8fca`; "
    "LEFT: the withdrawal code and button, the MKT-14 line, the closing at L3. "
    "NEXT (run 109, lock `AD-60`): code of the withdrawal path — migration v7 of the influence line: `withdrawn` in the two CHECK constraints, transition declared -> withdrawn by staff with a reason of 1..240 characters recorded in the audit event `influence.outcome_withdrawn`, "
    "route `PUT …/outcomes/<id>/withdraw` with the reason and `expected_version` (409 for a second withdrawal, a reconciled outcome or a stale version), totals ignore a withdrawn outcome, tests on SQLite and the lab, mutations on the lab, fingerprint append, "
    "the startup test of the line updated — then the page button «Rút lại» and a journey step. Then the MKT-14 matrix line and the closing of AD-60 at L3 in lab (models `r79.py`, `r86.py`) rerunning ALL browser journeys and the FULL PostgreSQL suite in that closing run "
    "(last full run at run 73); after AD-60: AD-59, AD-61. Field 8 of the AD-60 sheet holds the withdrawal requirement since run 106 (written before the code). Design question of part five: DECIDED at run 106 (decision row in archive part B): a declared outcome is never edited; "
    "a wrong one is withdrawn and declared again. Still open for the owner: no path to correct a RECONCILED outcome; the short blocker row of section 11; the wording «ghi ở lượt» with a time. Carried question of part two (decision of run 94, open for the owner or the next ra 32): dates, addresses and phone numbers of a letter count as figures of the scope check. "
)
new = head + tail
(W / "tmp" / "r108-memory-head.txt").write_text(head, encoding="utf-8", newline="\n")
for phrase in ("- Current state after run 108 (", TAILMARK, "NEXT (run 109, lock `AD-60`): code of the withdrawal path", "Owner decisions still open:", "Page hazards found in runs 100 to 102"):
    assert new.count(phrase) == 1, (phrase, new.count(phrase))
for stale in ("Current state after run 107", "OPEN RECORD ERROR, to repair FIRST", "NEXT (run 108"):
    for m in re.finditer(re.escape(stale), new):
        where = "head" if m.start() < len(head) else "carried tail"
        print(f"STALE «{stale}» in the {where}: …{new[max(0, m.start() - 160):m.end() + 160]}…")
assert "Current state after run 107" not in new and "OPEN RECORD ERROR, to repair FIRST" not in new and "NEXT (run 108" not in new
assert not any(mark in new for mark in ("N['", "F['", "D['", "RG['", "WD['")), "an unevaluated placeholder in the state bullet"
lines[hits[0]] = new
body = eol.join(lines)
print(f"state bullet: {len(old)} -> {len(new)} chars (head {len(head)}, carried tail {len(tail)}); note bytes {len(raw)} -> {len(body.encode('utf-8'))}")
if WRITE:
    backup = W / "logs" / "memory-before-r108"
    backup.mkdir(parents=True, exist_ok=True)
    assert not (backup / note.name).exists(), "the backup of this run exists already"
    for name in ("amc-project-location-and-env-caveats.md", "MEMORY.md", "feedback/amc-closing-library-gotchas.md", "feedback/amc-read-the-preview-not-only-the-lint.md",
                 "feedback/amc-ledger-full-read-in-heavy-context.md"):
        shutil.copy2(MEM / name, backup / name.replace("/", "__"))
    note.write_bytes(body.encode("utf-8"))
    print("written; backup in", backup)
