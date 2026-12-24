"""Run 109: append what this run taught to five memory notes (append-only; each file must not hold its marker yet).
The index MEMORY.md is over its size limit, so this run adds no hook to it: the lessons are in the topic files and in the state
bullet of the project note, which is read first in every run.
Dry by default (prints the lengths); --write applies.
Usage: r109_feedback.py <memory dir> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv[2:]
MARK = "Run 109:"
NOTES = {
    "feedback/amc-new-table-sqlite-vs-postgres.md": (
        "Run 109 (AD-60, migration v7 of the influence line): SQLite DOES NOT READ THE MIGRATION FILE (the mirror triggers live in the model), so a PL/pgSQL defect is "
        "seen by the lab arm only — the first lab run failed with `column \"withdraw_reason\" does not exist` (500 instead of 409): in a trigger function every column is "
        "`NEW.col` / `OLD.col`; a bare name compiles at CREATE time (PL/pgSQL resolves it at run time, so `migrations and releases are current` said nothing). "
        "The reinstall procedure of run 96 worked again: drop the draft objects of exactly that version (`r109_reinstall.py`: version row, CHECK constraints back to v6, "
        "three columns), append the fingerprint a SECOND time (216; the draft 215 stays recorded), migrate again, lab run 2 green (54 passed)."),
    "feedback/amc-closing-library-gotchas.md": (
        "(125) Run 109 (code run with a migration and a new version): the caps of review 12 are 700 characters on sheet field 10 and 500 on field 11 a run — my draft "
        "asserted 700 for both and the first texts grew 1028 / 1060; shorten the sheet and put the details in the journal row and the measure rows of the archive. "
        "Find a sheet field by its label (`| 8. `) inside the sheet, not by `start + 7`. The number lint flags «007» of a migration file name (register the file number "
        "as a fact taken from the file list) and digit runs of five or more digits inside a full fingerprint (add the digit runs of the new keys to `c.trusted`); seconds "
        "printed with a comma (`315,77`) are numbers too (facts). A `{RUN}` put into a plain string is reported as BRACES (the non-f string would print the placeholder). "
        "A provisional dry run (`--dry --provisional`) may read a placeholder suite log whose first line starts with the asserted text; its numbers must be DERIVED (two "
        "functions × two items = +4 collected, +2 passed, +2 skipped), and the real dry run is compared with it through the reading file. The default suite ran with "
        "another session rendering video on the same machine: 46 % after 22 minutes (run 106: the whole suite in 635 s) — start it right after the mutations and prepare "
        "the post-release tools while it runs."),
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "Run 109: reading the provisional preview (eleven dry runs) caught five wrong statements that the lint passed: «cập nhật ở lượt này» in the checkpoint named "
        "this run where the next run is meant (the module document is updated by run 110); a carried limit dropped («trang chưa rút lại được kết quả đã khai» is still "
        "true until the button exists: a route is not a button); «đột biến trong bộ nhớ» (this run mutated the file and reverted it after each test); «trạng thái 9 "
        "trong 10» (the widths log says longest written 10 of width 10 — cite the tool, not my own arithmetic); «không route nào phải ghim» (the inventory log only says "
        "1 passed). What is claimed left was measured by command before «Chưa làm» was written (`/withdraw|Rút lại` in the page script of `#/influence` and in the "
        "journey: 0; the module document: 0 «withdraw», still 29 routes and [1..6]) — count in the file of THAT page: the other pages have 22 «withdraw» of their own."),
    "feedback/amc-ledger-full-read-in-heavy-context.md": (
        "Run 109: an Explore reader again (510 wrapped lines; the lock was 11 minutes old when it answered). Six findings, checked by command before use: one held and was "
        "repaired («Lịch» names run 98 by its lock time 18:51 among write times: the journal row says 18:51 to 21:27); three were not errors (hours in the «Trước đó» "
        "segments of «Sàn test» are suite run hours; two section-10 lines have their superseding lines; «509 dòng bọc» is the previous run's own measurement — count the "
        "lines like the reader does, interior empty lines kept, or the count comes out 431); two were known and left. The reader's explanation of «509» (a row edited "
        "after the read) was a claim: the fact is the previous run's reader report, which starts with «LINES READ: 509»."),
    "derive-counters-and-silent-checks.md": (
        "Run 109: the expected default-suite numbers typed from head arithmetic were wrong twice (27 passed / 27 skipped for the two files, then 1236 collected); "
        "the real numbers are 26 / 28 and 1238: each test function of the two influence files collects two items (SQLite and lab), so two new functions add four items "
        "— derive the growth from the function count and the parametrization by command (`-rs` for the skipped items), never from a guess, and let the closing script "
        "compute the floor from the measured log."),
}
plan = []
for name, text in NOTES.items():
    path = MEM / name
    data = path.read_bytes()
    eol = b"\r\n" if b"\r\n" in data else b"\n"
    assert MARK.encode("utf-8") not in data, name
    body = data.rstrip(b"\r\n") + eol + eol + text.encode("utf-8") + eol
    plan.append((path, body, f"{name}: {len(data)} -> {len(body)} bytes"))
index = (MEM / "MEMORY.md").read_bytes()
assert b"run 109" not in index
for path, body, report in plan:
    if WRITE:
        path.write_bytes(body)
    print(("written: " if WRITE else "dry: ") + report)
print(f"MEMORY.md left unchanged at {len(index)} bytes (limit 24.4 KB): over the limit before this run")
