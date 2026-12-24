"""Run 81: two feedback memories grow by what the run taught, and their index lines grow with them. Dry by default; `--write` writes.
Usage: r81_feedback.py <memory dir> <W> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv
A = MEM / "feedback" / "amc-new-table-sqlite-vs-postgres.md"
B = MEM / "feedback" / "amc-closing-library-gotchas.md"
INDEX = MEM / "MEMORY.md"
raw = {path: path.read_bytes() for path in (A, B, INDEX)}
assert all(b"\r" not in data for data in raw.values()), "a memory file holds CR"

NEW_TABLES = (
    "Added in run 81 (2026-12-14, AD-58, the quote module): read the INSERT policies of the adjacent closed module at DESIGN time, before the sheet is final — `sow_add` of AD-07 takes "
    "staff authors only, so «the client's order creates the SOW» became «a staff member writes the SOW from the order with one action», and the sheet was amended BEFORE any code (cheap) instead of after (expensive). "
    "A new test file's read helpers follow the module's own way: on PostgreSQL read through the migration owner with the context set — a read through the API engine without an actor returns 0 and None under RLS "
    "while SQLite stays green (first lab run of AD-58: 2 failed, a count of 0 and a state of None where the test expected the rows it had just written); a `%s` placeholder written for psycopg breaks SQLite (`near \"%\": syntax error`) — bind with `:value` and replace it "
    "with `%s` only for the psycopg connection. A slip found only at the end of the run, after the records were committed: field 11 of the sheet asks one rival-insertion test per `except` branch of a write path, "
    "the test file had none for the five branches of `app/quotes.py`, and no mutation was run — and the progress note of the run did not list it as owed. Check each requirement of fields 10 and 11 against the test "
    "file BY SCRIPT (grep the construct) before writing «Chưa làm: …»; a mutation run on the lab is the measure of an empty branch.\n\n"
)
GOTCHAS = (
    "Added in run 81 (2026-12-14): `r70_model_after.py <out>` WRITES to its first argument — pass the `-model-after.txt` path, never the before file (run 81 overwrote its before file at the end of the run: same count, a later stamp). "
    "When the default suite ran with the ledger alone uncommitted, call `c.pytest_log` WITHOUT `tree=` and assert the first lines by hand (the tree is on the first line, the uncommitted file on the SECOND); read the floor from the "
    "«Sàn test» row before comparing. In the run-81 model the list of paused runs is built from the numbers of the «Lịch» row itself. Three check scripts of run 81 failed first on their OWN expectation while the record was right "
    "(counter rows whose third cell is a note, not «Không»; archive lines counted together with the lessons; a phrase listed as gone that is the new counter row; the tail of the floor row taken from a sentence that exists only in "
    "the new row) — print the facts behind a failed check before touching the record. `c.counters`/`c.swap`/`c.replace` were right the first time.\n\n"
)
LINE_A = ("; run 81 (AD-58): read the insert policies of the adjacent closed module at design time (AD-07's `sow_add` takes staff authors only, so the SOW of an order became a staff action), "
          "new test helpers read through the migration owner on PostgreSQL and `%s` breaks SQLite, and check fields 10 and 11 against the test file by script before writing what is still owed "
          "(the rival-insertion tests of the five `except` branches were missing and not listed)")
LINE_B = ("; run 81: `r70_model_after.py <out>` writes to its first argument (never pass the before file), `c.pytest_log` without `tree=` when the default suite ran with the ledger alone uncommitted "
          "(the uncommitted file is on the second line of its log), three check scripts failed first on their own expectation")


def once(text, old, new):
    assert text.count(old) == 1, (old[:50], text.count(old))
    return text.replace(old, new)


a, b, index = (raw[path].decode("utf-8") for path in (A, B, INDEX))
a = once(a, "**How to apply:**", NEW_TABLES + "**How to apply:**")
b = once(b, "\nRelated: [[amc-read-the-preview-not-only-the-lint]]", "\n" + GOTCHAS.rstrip("\n") + "\n\nRelated: [[amc-read-the-preview-not-only-the-lint]]")
lines = index.split("\n")
ia = [n for n, line in enumerate(lines) if line.startswith("- [AMC new tables: SQLite vs PostgreSQL](")]
ib = [n for n, line in enumerate(lines) if line.startswith("- [AMC closing library gotchas](")]
assert len(ia) == len(ib) == 1 and "run 81" not in lines[ia[0]] and "run 81" not in lines[ib[0]], (ia, ib)
lines[ia[0]] += LINE_A
lines[ib[0]] += LINE_B
index = "\n".join(lines)
for text in (a, b, index):
    assert "Added in run 81" in text or "run 81" in text
if WRITE:
    A.write_bytes(a.encode("utf-8"))
    B.write_bytes(b.encode("utf-8"))
    INDEX.write_bytes(index.encode("utf-8"))
else:
    (Path(sys.argv[2]) / "tmp" / "r81-feedback-dry.txt").write_text(
        "===== A =====\n" + NEW_TABLES + "\n===== B =====\n" + GOTCHAS + "===== INDEX =====\n" + lines[ia[0]][-700:] + "\n" + lines[ib[0]][-420:] + "\n", encoding="utf-8")
print(("written" if WRITE else "dry") + f" | A {len(raw[A])} -> {len(a.encode('utf-8'))} | B {len(raw[B])} -> {len(b.encode('utf-8'))} | index {len(raw[INDEX])} -> {len(index.encode('utf-8'))} bytes, {len(lines)} lines")
