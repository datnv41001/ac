"""Run 62, the memory note: insert one new, compact state bullet above the compact bullet of run 61 (which is kept, demoted), add the
order bullet of the ledger after run 62 and move the index pointer to run 62. Numbers come from the closing facts of the run and
from the arguments.
Usage: r62_memory.py <memory dir> <W> <evidence json> <write HH:MM> <records commit> <release HH:MM:SS> [--write]"""
import json
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
AT, HEAD, RELEASE = sys.argv[4], sys.argv[5], sys.argv[6]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
OLD = "- Current state after run 61 ("
note = NOTE.read_bytes()
index = INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
at = [n for n, line in enumerate(lines) if line.startswith(OLD)]
assert len(at) == 1, at
ORDER_OLD = "- Next run order written in the ledger after run 61:"
order_at = [n for n, line in enumerate(lines) if line.startswith(ORDER_OLD)]
assert len(order_at) == 1, order_at
RUN, C5 = FACTS["run"], FACTS
assert len(HEAD) == 7 and all(char in "0123456789abcdef" for char in HEAD), HEAD
failed, passed, skipped, subtests, seconds, wall = RUN["counts"].get("failed", 0), RUN["counts"].get("passed", 0), RUN["counts"].get("skipped", 0), RUN["counts"].get("subtests", 0), RUN["seconds"], RUN["wall_seconds"]
still, gone, new, triage = len(C5["still"]), len(C5["gone"]), len(C5["new"]), C5["triage"]
items, done = C5["items"]
new_items = [entry["item"]["code"] if isinstance(entry.get("item"), dict) and "code" in entry["item"] else None for entry in triage if entry.get("item")]

STATE = (
    f"- Current state after run 62 (2026-12-13 {AT}, HEAD `{HEAD}`; compact line written instead of extending the long one; read with "
    "`grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`; the superseded long bullets right below keep the older detail): "
    f"lock of run 62 (`AD-55a`, item `AD-55`) taken 2026-12-13 01:06:02 and released {RELEASE}; commits `d70af2d` (AD-55 sheet opened before the run) and `{HEAD}` (records); local `main` only, nothing pushed. "
    f"AD-55 is DONE at L3 in the lab: the full default suite with the PostgreSQL lab branch (`AMC_TEST_PG=1`, schema 27) ran once on the tree after M3 (`d70af2d`): {passed} passed, {failed} failed, {skipped} skipped, {subtests} subtests passed, {seconds} s by pytest ({wall} s by the clock), {RUN['started']} to {RUN['ended']}, exit {RUN['exit']}. "
    f"Failures: {still} known tests of AD-44 still red{'' if not gone else ', ' + str(gone) + ' of the three now pass'}; {new} new{'' if not new else ': ' + '; '.join(entry['test'] + ' (' + entry['level'] + ', ' + entry['where'] + ')' for entry in triage)}. "
    "The numbers are in the new ledger section-0 row «Bộ đầy đủ có PostgreSQL» (right after «Sàn test»), the «Kiểm thử» row, two section-11 rows and archive part D; evidence `$W/evidence/AD-55/`. "
    "NEXT: run 63 (lock item `AD-06`) starts the four sandbox modules: AD-06 (SAA-09 Support/Admin: charter status «Đặc tả», acceptance signal «Báo sự cố → owner → SLA → xác nhận điều kiện khôi phục», scope in `docs/PRODUCT_SPEC_V1.md`: help center, ticket, SLA, incident, audit, feature flag, model configuration, connector, internal price), then AD-07, AD-08, AD-09, then AD-56. "
    "Open the 15-field sheet in ledger section 8 and commit it before changing code; read the module's row in `docs/AMC-WORK-BREAKDOWN.md`, the paragraph «Module ở giai đoạn 3» in section 9, parts E and F of the Master Instructions; inventory the code that already exists for these jobs before writing. "
    "No review at the head of run 63; the eighth eight-run review opens at run 66, the next 32-run review at run 65. "
    f"Counters after run 62: 62 productive, 12 without lock, 0 failed, 4 since review 7, 29 since the 32-review; items {items}, DONE {done}. "
    "Tools of run 62: `$W/tmp/r62_brief.py` (open a sheet, dry by default, `--write` to write), `$W/tmp/r62.py` (close an item; `--dry --test` tries its anchors on a scratch copy of the previous run's facts in `$W/tmp/r62-test-evidence/`), `$W/tmp/r62_parse.py` (pytest log to facts JSON: counts, failing tests with their file, slowest tests), `$W/tmp/r62_tail.py` (tails of a row in HEAD, worktree and preview). "
    "The full PostgreSQL suite: run it in the background on a clean committed tree with the lab env sourced in a subshell and `AMC_TEST_PG=1 PYTHONPATH=.`; `-q --tb=short --durations=15` gives no node ids in a summary (they were read from failure headers), so next time add `-rf` and `--junitxml`. "
    "Lessons of run 62: proofread the scratch preview, not only the lint (the lint passed while the preview held a dict repr for the date, the time of a scratch run pasted into a row, and a missing separator); `c.tail` takes the end without the final pipe; a grep or `python -c` with Vietnamese letters or backslash-u escapes in the shell silently finds nothing, so put needles in a script file. "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux; AD-44 keeps the three historical-revision tests red. "
    "Housekeeping owed: this note still carries the superseded long state bullets of runs 59 to 61; compact them in a run with spare minutes; the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/` "
    "no model calls unless a budget is written first"
)
new_lines = lines[:at[0]] + [STATE, lines[at[0]].replace(OLD, "- Superseded detail kept from the state after run 61 (", 1)] + lines[at[0] + 1:]
order_at = [n for n, line in enumerate(new_lines) if line.startswith(ORDER_OLD)][0]
ORDER = ("- Next run order written in the ledger after run 62: run 63 (lock item `AD-06`) starts SAA-09 Support/Admin in the sandbox (sheet first, then the smallest vertical slice of the acceptance signal with negative tests across tenants and brands); "
         "then AD-07, AD-08, AD-09, then AD-56; the full PostgreSQL suite runs again only at the end of the stage; no review at the head of run 63; the eighth eight-run review opens at run 66, the next 32-run review at run 65")
new_lines = new_lines[:order_at] + [ORDER] + new_lines[order_at:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Current state after run 62 (") == 1
old_pointer = "state after run 61 (2026-12-13 01:00, HEAD `8de27a6`)"
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1 and itext.count(old_pointer) == 1, (amc, itext.count(old_pointer))
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert old_pointer in line[start:end], line[start:end][:120]
POINTER = (
    f" state after run 62 (2026-12-13 {AT}, HEAD `{HEAD}`): AD-55 DONE, the full PostgreSQL suite ran once on the tree after M3 ({passed} passed, {failed} failed: {still} known tests of AD-44, {new} new; {skipped} skipped); "
    "run 63 (lock item `AD-06`) starts SAA-09 Support/Admin in the sandbox (sheet first), then AD-07 to AD-09, then AD-56; no review at the head of run 63; the eighth review opens at run 66, the next 32-run review at run 65; counters 62 productive, 12 without lock, 4 since review 7, 29 since review 32; "
    f"items {items}, DONE {done} "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 62 (2026-12-13 {AT}, HEAD `{HEAD}`)" in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | state bullet {len(STATE)} chars at line {at[0] + 1} | old bullet demoted | order bullet added | pointer {len(POINTER)} chars | note lines {text.count(chr(10))}")
