"""Run 107: replace the head of the state bullet of the project note with the result of run 107 (the tail from «Review findings to
carry:» is carried, its first sentence updated by counted replacements). Dry by default; --write applies after a backup of the note.
Usage: r107_memory.py <memory dir> <W> <repo> [--write]"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

MEM, W, repo = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
WRITE = "--write" in sys.argv[4:]
note = MEM / "amc-project-location-and-env-caveats.md"
E = W / "evidence" / "AD-60"
F = json.loads((E / "closing-facts-107.json").read_text(encoding="utf-8"))
RV = json.loads((E / "review13-facts.json").read_text(encoding="utf-8"))
META = json.loads((E / "agent-107-metadata.json").read_text(encoding="utf-8"))
HEAD_COMMIT = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
assert HEAD_COMMIT == "76d8a81" and F["run"] == 107 and F["head"]["head"] == "df777db", HEAD_COMMIT
V, N, K = F["facts"], F["review"], F["facts"]["kinds"]
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [i for i, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(hits) == 1 and lines[hits[0]].startswith("- Current state after run 106 ("), hits
old = lines[hits[0]]
TAILMARK = "Review findings to carry:"
assert old.count(TAILMARK) == 1 and old.count("Owner decisions still open:") == 1 and old.index(TAILMARK) < old.index("Owner decisions still open:")
tail = old[old.index(TAILMARK):]
T1 = "Review findings to carry: mean lock time tripled in the review-12 window (runs 91 to 97; run 102 holds 179 minutes because of the stall), "
T2 = "journeys of earlier modules not rerun since the shared static changed; "
assert tail.count(T1) == 1 and tail.count(T2) == 1, (tail.count(T1), tail.count(T2))
tail = tail.replace(T1, (f"Review findings to carry: review 13 (window 99 to 106, numbers by script): {V['total']} minutes over eight runs, mean {V['mean']} "
                         f"({V['previous']} minutes, mean {V['prev_mean']} in the window before), one stalled run ({V['longest_run']}: {V['longest']} minutes), "
                         f"{V['journeys']} journey runs, {V['scripts']} new helper scripts, {V['dry']} dry runs of the closing scripts; earlier: mean lock time tripled in the review-12 window (runs 91 to 97), "))
tail = tail.replace(T2, ("journeys of earlier modules not rerun since the shared static changed (no shared `app/static` file changed in runs 99 to 106, checked by command "
                         "at run 107; only the journeys of AD-60 ran in that window); "))
FLOOR = V["floor"][1]
head = (
    f"- Current state after run 107 (15/12/2026 06:26, HEAD `{HEAD_COMMIT}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    "RUN 107 (`AD-60n`, item `AD-60`) WROTE REVIEW 8 NUMBER 13 at the head of the run and NOTHING ELSE: no code, no document of the product, no test run "
    f"(the tree equals the tree of the floor `0a26104`: {FLOOR[0]} collected, {FLOOR[1]} passed, {FLOOR[2]} skipped, {FLOOR[3]} subtests, measured at run 106). "
    "The review (archive part A, above review 12 and above the run table) covers the eight lock-holding runs 99 to 106 with numbers computed by script IN THE SAME RUN "
    "(`$W/tmp/r107_review_facts.py <repo> <W> <out json> AD-60n` -> `$W/evidence/AD-60/review13-facts.json`; the window opens at the archive journal row that wrote the previous review — its lock start — "
    "not at the time label of «Lịch», which is the write time; the records commit of run N is found by the subject prefix «Record run N:», never by the string «run N»: the subject of run 98 names run 99): "
    f"{V['total']} minutes under the lock (mean {V['mean']}, longest {V['longest']} = run {V['longest_run']} which stalled from {V['stall_from']} to {V['stall_to']}, shortest {V['shortest']} = run {V['shortest_run']}; "
    f"the window before, runs {N['prev_first']} to {N['prev_last']}, recomputed: {V['previous']} minutes), {V['commits']} commits ({K['code']} code, {K['docs']} records), floor {V['floor'][0][0]} -> {V['floor'][1][0]} collected, "
    f"{V['journeys']} Chromium journey runs, {V['scripts']} new helper scripts, no model call (the model files of all {V['model_zero']} runs read 0). "
    "Counter «since review 8» reset to 0; counters now 107 with the lock, 105 with progress, 2 failed (runs 71 and 98), 27 without the lock, 0 since review 13, 8 since ra 32 #3. "
    f"NEXT review 8 (#14) OPENS run {N['next_review_run']} (= review run + 8, the rule of «Lịch»; the counter reads 7 at that moment because the review run itself is not counted), next ra 32 (#4) at the head of run {N['next_r32']} "
    "(each failed or lockless run moves them by one run). Items 62, DONE 24, OPEN 34, IN_PROGRESS 1 (AD-60), BLOCKED-OWNER 3. Lock 06:02:50 -> 06:26:49. "
    "OPEN RECORD ERROR, to repair FIRST in the records of run 108 (the lock was already released when the spot check found it): row «Lịch» says «`active` ở đầu lượt 105 và lượt 107 (lượt 107 mở lúc 06:02» and must say 106 "
    "(the checkpoint row says 106 correctly): one `c.swap` on «Lịch»; the spot check of run 107 fails on it by design (`$W/evidence/AD-60/spotcheck-107.txt`: 36 ok, 1 failed). "
    "Cause: the swap text took `values[0] - 1` for the previous run, and the reading of the preview looked only at the replaced token, not at the words beside it: after a swap that replaces one number inside a list of runs, read the whole clause. "
    "Closing model for a review-only run: `$W/tmp/r107.py <repo> <W> [--dry] --agent-out <reader output file>` (facts JSON read from evidence; review lines via `c.review`; counters with the review run not counted; «Lịch», «Milestone», "
    "«Lượt trước», HD, VK with its review sentence and model list, the tail of «Ké tiếp», the checkpoint, sheet fields 14 and 15 only; 13 dry runs, ten stopped on checks of the script itself: a regex group index, a non-unique `c._line` prefix "
    "(sheet field labels repeat across sheets), a segment of «Kế tiếp» that holds «; » inside parentheses — cut at the last «; Lượt N (»). "
    f"Reader agent (Explore): 507 wrapped lines, {META['totalTokens']} tokens, {META['totalToolUseCount']} tool uses, {META['totalDurationMs'] // 1000} s; report saved verbatim (`$W/tmp/r107-ledger-read.txt`; three findings of the reader checked by command). "
    "AD-60 IN_PROGRESS: code of five parts (1 `7f27941`, 2 `08940d2`, 3 `2d4fb97`, 4 `ecc2f15`, 5 `26253da`), page parts at `152d649`, `1843293`, `68762f4`, `e7c2ee0`, `0a26104`; LEFT: the module doc, the withdrawal code and button, the MKT-14 line, the closing at L3. "
    "NEXT (run 108, lock `AD-60`): repair «Lịch» in the records, then write the module doc `docs/INFLUENCE-OPERATIONS.md` after `docs/PR16-ONBOARDING.md` for the five parts as built (documents only: model `$W/tmp/r91.py`; names taken by script from the code; "
    "field 13 of the AD-60 sheet lists the requirements; module docs are committed on their own before the guard). "
    "Run 109+: code of the withdrawal path — migration v7 of the influence line: `withdrawn` in the two CHECK constraints, transition declared -> withdrawn by staff with a reason of 1..240 characters recorded in the audit event `influence.outcome_withdrawn`, "
    "route `PUT …/outcomes/<id>/withdraw` with the reason and `expected_version` (409 for a second withdrawal, a reconciled outcome or a stale version), totals ignore a withdrawn outcome, tests on SQLite and the lab, mutations on the lab, fingerprint append, "
    "the startup test of the line updated — then the page button «Rút lại» and a journey step. Then the MKT-14 matrix line and the closing of AD-60 at L3 in lab (models `r79.py`, `r86.py`) rerunning ALL browser journeys and the FULL PostgreSQL suite in that closing run "
    "(last full run at run 73); after AD-60: AD-59, AD-61. Field 8 of the AD-60 sheet holds the withdrawal requirement since run 106 (written before the code). Design question of part five: DECIDED at run 106 (decision row in archive part B): a declared outcome is never edited; "
    "a wrong one is withdrawn and declared again. Still open for the owner: no path to correct a RECONCILED outcome. Carried question of part two (decision of run 94, open for the owner or the next ra 32): dates, addresses and phone numbers of a letter count as figures of the scope check. "
)
new = head + tail
for phrase in ("- Current state after run 107 (", TAILMARK, "NEXT (run 108", "Run 109+:", "Owner decisions still open:", "Page hazards found in runs 100 to 102", "OPEN RECORD ERROR"):
    assert new.count(phrase) == 1, (phrase, new.count(phrase))
assert "Run 108: code of the withdrawal path" not in new and "Current state after run 106" not in new
lines[hits[0]] = new
body = eol.join(lines)
print(f"state bullet: {len(old)} -> {len(new)} chars (head {len(head)}, carried tail {len(tail)}); note bytes {len(raw)} -> {len(body.encode('utf-8'))}")
if WRITE:
    backup = W / "logs" / "memory-before-r107"
    backup.mkdir(parents=True, exist_ok=True)
    assert not (backup / note.name).exists(), "the backup of this run exists already"
    for name in ("amc-project-location-and-env-caveats.md", "MEMORY.md", "feedback/amc-closing-library-gotchas.md", "feedback/amc-read-the-preview-not-only-the-lint.md",
                 "feedback/amc-ledger-full-read-in-heavy-context.md"):
        shutil.copy2(MEM / name, backup / name.replace("/", "__"))
    note.write_bytes(body.encode("utf-8"))
    print("written; backup in", backup)
