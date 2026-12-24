"""Run 61, the memory note: insert one new, compact state bullet above the compact bullet of run 60 (which is kept, demoted), add the
order bullet of the ledger after run 61 and move the index pointer to run 61. Every value comes from the arguments.
Usage: r61_memory.py <memory dir> <W> <write HH:MM> <records commit> <release HH:MM:SS> [--write]"""
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
AT, HEAD, RELEASE = sys.argv[3], sys.argv[4], sys.argv[5]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
OLD = "- Current state after run 60 ("
note = NOTE.read_bytes()
index = INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
at = [n for n, line in enumerate(lines) if line.startswith(OLD)]
assert len(at) == 1, at
ORDER_OLD = "- Next run order written in the ledger after run 60:"
order_at = [n for n, line in enumerate(lines) if line.startswith(ORDER_OLD)]
assert len(order_at) == 1, order_at
for commit in ("8b1e962", HEAD):
    assert len(commit) == 7 and all(char in "0123456789abcdef" for char in commit), commit

STATE = (
    f"- Current state after run 61 (2026-12-13 {AT}, HEAD `{HEAD}`; compact line written instead of extending the long one; read with "
    "`grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`; the superseded long bullets right below keep the older detail): "
    f"lock of run 61 (`AD-05ap`, item `AD-05`) taken 2026-12-13 00:21:50 and released {RELEASE}; commits `8b1e962` (M3 closing sheet opened in ledger section 8) and `{HEAD}` (records: M3 and AD-05 closed at L3 in the lab; ledger, archive, matrix, roadmap); local `main` only, nothing pushed. "
    "M3 IS CLOSED and AD-05 is DONE (items 57, DONE 14). M3 is read as the security criteria block of ledger section 9 (AD-04, AD-05), decision in archive part B; the eight-question report is in archive part A above the M1 report; the M3 sheet and the AD-05 sheet are in archive part E. "
    "Criterion (5) is met with ONE recorded exception, stated as such everywhere: the row 8 test accepts a closed connection on the real lab server (`4c30f0e`, AD-53; recorded since run 21, decision in part B, blind spot of review 3); if the owner rejects it, M3 reopens through AD-53. Parts without tests: row 5 (webhook; new AD-56) and the suspended-tenant case of row 6 (AD-52). "
    "Run 61 also corrected the record of run 60 in the AD-05 row of section 7: the row 7 test is `11f7bd4`, the reverse-direction test is `10794b3`. "
    "NEXT: run 62 (lock item `AD-55`) re-runs the full default suite with the PostgreSQL branch (`AMC_TEST_PG=1`) on the tree after M3 at schema 27: open the AD-55 sheet in section 8 first, run in the background on a clean committed tree (about 43 minutes, short tracebacks), record the numbers in section 0 and archive part D with evidence in `$W/evidence/AD-55/`; the last full run (15:53 on 2026-12-12) had 944 passed and 3 known failures of AD-44. Then AD-06 to AD-09 (sandbox modules, sheet first), then AD-56. "
    "No review at the head of run 62; the eighth eight-run review opens at run 66, the next 32-run review at run 65. Counters after run 61: 61 productive, 12 without lock, 0 failed, 3 since review 7, 28 since the 32-review. "
    "Tools: closing model for a milestone or item closing `$W/tmp/r61.py` (the sheet is opened before the work by `$W/tmp/r61_brief.py` and committed; the closing script moves both sheets verbatim to part E and plans the matrix and the roadmap in memory, writing them only after `Closing.write()` succeeds); `$W/tmp/run_guard.py` allows `docs/AMC-ROADMAP.md` since run 61; "
    "`$W/tmp/r61_whole.py` prints the whole new archive lines and `$W/tmp/r61_moved.py` proves which lines moved verbatim (`$W/tmp/r61_spots.py` shows changed segments only and is noisy for a new report block). Write helper scripts to files: three inline scripts failed on quotes or a missing bracket. "
    "Matrix facts: the table «Dòng thêm bởi AD-05» holds 43 rows for 44 tests in 25 runs and is interleaved with paragraphs, so do not stop at the first non-table line; 7 rows exist on the PostgreSQL lab only; 2 rows rely on an existing default-suite test that was not measured separately for that operation; 1 row is a closure by reason. "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux. Ledger inconsistencies reported by the reader and not fixed: 00:10/00:11 of AD-36, 10:23/10:24 of the 32-review, token totals of AD-35 in section 9 against section 12, and «Cả 337 phép bỏ qua» in the «Kiểm thử» row is the old number. "
    "Housekeeping owed: this note still carries the superseded long state bullets of runs 59 and 60 (about 47k characters); compact them in a run with spare minutes; the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/` "
    "no model calls unless a budget is written first"
)
new_lines = lines[:at[0]] + [STATE, lines[at[0]].replace(OLD, "- Superseded detail kept from the state after run 60 (", 1)] + lines[at[0] + 1:]
order_at = [n for n, line in enumerate(new_lines) if line.startswith(ORDER_OLD)][0]
ORDER = ("- Next run order written in the ledger after run 61: run 62 (lock item `AD-55`) re-runs the full default suite with the PostgreSQL branch on the tree after M3 at schema 27 "
         "(sheet first, background run of about 43 minutes, numbers in section 0 and archive part D, evidence `$W/evidence/AD-55/`); then AD-06 to AD-09, then AD-56; "
         "no review at the head of run 62; the eighth eight-run review opens at run 66, the next 32-run review at run 65")
new_lines = new_lines[:order_at] + [ORDER] + new_lines[order_at:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Current state after run 61 (") == 1
old_pointer = "state after run 60 (2026-12-13 00:18, HEAD `e0f0b61`)"
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1 and itext.count(old_pointer) == 1, (amc, itext.count(old_pointer))
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert old_pointer in line[start:end], line[start:end][:120]
POINTER = (
    f" state after run 61 (2026-12-13 {AT}, HEAD `{HEAD}`): M3 closed and AD-05 DONE at L3 in the lab (M3 read as the security block of ledger section 9; criterion (5) met with one recorded exception: the row 8 test accepts a closed connection on the real lab server, AD-53; report in archive part A, sheets in part E); "
    "two parts lack tests (row 5 → AD-56, suspended tenant of row 6 → AD-52); run 62 (lock item `AD-55`) re-runs the full PostgreSQL suite on the tree after M3, then AD-06 to AD-09; no review at the head of run 62; the eighth review opens at run 66, the next 32-run review at run 65; counters 61 productive, 12 without lock, 3 since review 7, 28 since review 32; items 57, DONE 14 "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 61 (2026-12-13 {AT}, HEAD `{HEAD}`)" in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | state bullet {len(STATE)} chars at line {at[0] + 1} | old bullet demoted | order bullet added | pointer {len(POINTER)} chars | note lines {text.count(chr(10))}")
