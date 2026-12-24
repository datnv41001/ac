"""Run 124, main session: the SQLite MIRROR of the new law of the trigger. Sheet AD-59, field 9: every invariant a PostgreSQL
trigger keeps has its mirror in the SQLite guards of app/billing_models.py. The first patch (r124m_code.py) added the line
to the PostgreSQL trigger alone; this script adds, on the clone tmp/r124-clone only:
  step tests (marker tmp/r124m-tests3.marker) — tests/test_billing_payments.py: inside the test for both arms, on the SQLite
                                  arm, two raw writes outside the API: the record step with a change of the note is refused
                                  by the table ('refund_state'), the record step itself is taken; neither stays;
  step code  (marker tmp/r124m-code2.marker) — app/billing_models.py: the SQLite trigger billing_refund_step keeps the note
                                  fixed in the record step (NEW.decision_note IS OLD.decision_note).
Tests first: run step tests, see it red on the old mirror, then step code, then green. Line endings (CRLF) are kept.
Usage: r124m_mirror.py <clone> <W tmp> <tests|code> [check]"""
import sys
from pathlib import Path

C, T = Path(sys.argv[1]), Path(sys.argv[2])
STEP = sys.argv[3]
DRY = len(sys.argv) > 4 and sys.argv[4] == "check"
MARKS = {"tests": T / "r124m-tests3.marker", "code": T / "r124m-code2.marker"}


def patch(name, pairs):
    p = C / name
    raw = p.read_bytes().decode("utf-8")
    assert "\r\n" in raw, name
    s = raw.replace("\r\n", "\n")
    for old, new in pairs:
        assert s.count(old) == 1, (name, s.count(old), old[:70])
        s = s.replace(old, new)
    if not DRY:
        p.write_bytes(s.replace("\n", "\r\n").encode("utf-8"))
    print("patched" if not DRY else "DRY", name, len(pairs))


assert DRY or not MARKS[STEP].exists(), f"step {STEP} was already applied"
if STEP == "tests":
    patch("tests/test_billing_payments.py", [
        ('''    decided refund is still the same after a second decision is refused."""
''', '''    decided refund is still the same after a second decision is refused. On SQLite the mirror of the trigger of the table
    refuses a record step that changes the note and takes the step itself."""
'''),
        ('''                     json={"decision": "reject", "note": "Đổi ý", "expected_version": 2}), 409, "không còn ở trạng thái này")
''', '''                     json={"decision": "reject", "note": "Đổi ý", "expected_version": 2}), 409, "không còn ở trạng thái này")
    if bind_of().dialect.name == "sqlite":  # the mirror of the trigger of the table, read by raw writes outside the API
        record = "UPDATE billing_refunds SET status = 'recorded', version = version + 1, record_reference = 'raw', recorded_at = CURRENT_TIMESTAMP"
        with bind_of().connect() as raw:
            for statement, blocked in ((record + ", decision_note = 'Changed' WHERE id = :id", True), (record + " WHERE id = :id", False)):
                try:
                    raw.execute(text(statement), {"id": with_note["id"]})
                    raw.rollback()
                    assert not blocked, statement
                except DBAPIError as error:
                    raw.rollback()
                    assert blocked and "refund_state" in str(error.orig), str(error.orig)
'''),
    ])
else:
    patch("app/billing_models.py", [
        ('''                     AND NEW.recorded_at IS NOT NULL AND NEW.record_reference <> ''))
''', '''                     AND NEW.decision_note IS OLD.decision_note AND NEW.recorded_at IS NOT NULL AND NEW.record_reference <> ''))
'''),
    ])
if not DRY:
    MARKS[STEP].write_text(f"step {STEP} applied\n", encoding="utf-8")
    print("step", STEP, "applied")
