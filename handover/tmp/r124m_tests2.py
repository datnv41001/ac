"""Run 124, main session: the SECOND patch of the tests (the first one, r124m_tests.py, is applied): the lab-only test gets
controls that can tell the new line of the trigger from the law 004 already kept. Changes, on the clone tmp/r124-clone only:
  tests/test_billing_payments.py — owner_writes returns the number of rows a passing write touched (a write that matches no
                                  row is silent under RLS), so each passing control names its row; the record step without
                                  a change of the note passes (1 row) and with one is refused; the decision step by the
                                  owner, with a note, passes (1 row); both rows are read back unchanged at the end; the
                                  docstring no longer cites a 42501 reading that no test of the run makes.
Line endings (CRLF) are kept. Applied once (marker tmp/r124m-tests2.marker). `check` as a third argument asserts only.
Usage: r124m_tests2.py <clone> <W tmp> [check]"""
import sys
from pathlib import Path

C, T = Path(sys.argv[1]), Path(sys.argv[2])
DRY = len(sys.argv) > 3 and sys.argv[3] == "check"
MARK = T / "r124m-tests2.marker"
assert DRY or not MARK.exists(), "the second tests patch was already applied"
p = C / "tests/test_billing_payments.py"
raw = p.read_bytes().decode("utf-8")
assert "\r\n" in raw
s = raw.replace("\r\n", "\n")
PAIRS = [
    ('''    refund lets move in the decision step alone. The owner of the table writes where the runtime role may not (42501, read
    in the test above), so the law is read through the owner: the note cannot be set on a request still waiting, cannot
    change once the refund is decided, not even in the step that records an approved refund, while that same step without
    a change of the note passes; nothing of these writes stays committed."""
''', '''    refund lets move in the decision step alone. The runtime role writes nothing on this table, so the law is read through
    its owner: a note set on a decided refund is refused, the record step — a move the owner may make — is refused when it
    also changes the note and passes without that change, and the decision step passes with a note. Every write that
    passes names its row; nothing of them stays committed."""
'''),
    ('''        def owner_writes(statement, refund):
            """The SQLSTATE of one write of the table owner, or None when the database took it; nothing stays committed."""
            try:
                monitor.execute(statement, (refund,))
                monitor.rollback()
                return None
            except psycopg.errors.Error as error:
                monitor.rollback()
                return error.sqlstate

        def note():
            return monitor.execute("SELECT decision_note FROM public.billing_refunds WHERE id = %s", (approved["id"],)).fetchone()[0]

        record = "UPDATE public.billing_refunds SET status = 'recorded', version = version + 1, record_reference = 'raw', recorded_at = now()"
        assert owner_writes("UPDATE public.billing_refunds SET decision_note = 'Changed' WHERE id = %s", approved["id"]) == "55000"
        assert owner_writes("UPDATE public.billing_refunds SET decision_note = 'Changed', version = version + 1 WHERE id = %s", waiting["id"]) == "55000"
        assert owner_writes(record + ", decision_note = 'Changed' WHERE id = %s", approved["id"]) == "55000"
        assert owner_writes(record + " WHERE id = %s", approved["id"]) is None  # the step itself is a move the owner may make
        assert note() == "Ghi chú của người duyệt"
''', '''        def owner_writes(statement, *params):
            """The SQLSTATE of one refused write of the table owner, or the number of rows a write that passed touched; nothing
            stays committed."""
            try:
                touched = monitor.execute(statement, params).rowcount
                monitor.rollback()
                return touched
            except psycopg.errors.Error as error:
                monitor.rollback()
                return error.sqlstate

        def row(refund):
            return monitor.execute("SELECT status, version, decision_note FROM public.billing_refunds WHERE id = %s", (refund,)).fetchone()

        record = "UPDATE public.billing_refunds SET status = 'recorded', version = version + 1, record_reference = 'raw', recorded_at = now()"
        decision = "UPDATE public.billing_refunds SET status = 'approved', version = version + 1, decided_by = %s, decided_at = now()"
        # The law of the steps that 004 already kept: the version did not move, and a request still waiting did not move.
        assert owner_writes("UPDATE public.billing_refunds SET decision_note = 'Changed' WHERE id = %s", approved["id"]) == "55000"
        assert owner_writes("UPDATE public.billing_refunds SET decision_note = 'Changed', version = version + 1 WHERE id = %s", waiting["id"]) == "55000"
        # The line of version 5 alone refuses this one: the record step is a move the owner may make, as the next write shows.
        assert owner_writes(record + ", decision_note = 'Changed' WHERE id = %s", approved["id"]) == "55000"
        assert owner_writes(record + " WHERE id = %s", approved["id"]) == 1
        # The note arrives with the decision step: that move passes the trigger of the table when it carries a note.
        assert owner_writes(decision + ", decision_note = 'Changed' WHERE id = %s", owner["id"], waiting["id"]) == 1
        assert (row(approved["id"]), row(waiting["id"])) == (("approved", 2, "Ghi chú của người duyệt"), ("requested", 1, ""))
'''),
]
for old, new in PAIRS:
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)
if not DRY:
    p.write_bytes(s.replace("\n", "\r\n").encode("utf-8"))
    MARK.write_text("second tests patch applied\n", encoding="utf-8")
print("tests patched", len(PAIRS)) if not DRY else print("DRY: every assert held")
