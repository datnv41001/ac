"""Run 124, main session (the code agent died on the usage limit before writing anything): the CODE of the refund decision
note, on the clone tmp/r124-clone only, after the tests ran red (r124m_tests.py, log AD-59j-code-red-1.log).
  migrations/billing/005_refund_note.sql  NEW — built FROM THE TEXT OF 004 by this script: the two function bodies are cut
                                           out of 004_payments.sql and changed at two stated places, never retyped;
  migrations/apply.py, migrations/billing_contract.py — the step and the contract of version 5;
  app/billing_models.py — the column; app/billing_payments.py — the SQLite write path, the view, the audit event.
Line endings (CRLF) are kept. Applied once (marker tmp/r124m-code.marker).
Usage: r124m_code.py <clone> <W tmp>"""
import sys
from pathlib import Path

C, T = Path(sys.argv[1]), Path(sys.argv[2])
DRY = len(sys.argv) > 3 and sys.argv[3] == "check"  # every assert, no byte written
MARK = T / "r124m-code.marker"
assert DRY or not MARK.exists(), "the code was already written"
assert DRY or not (C / "migrations/billing/005_refund_note.sql").exists(), "the migration is already there"


def write(p, text):
    if not DRY:
        p.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))


def patch(name, pairs):
    p = C / name
    raw = p.read_bytes().decode("utf-8")
    assert "\r\n" in raw, name
    s = raw.replace("\r\n", "\n")
    for old, new in pairs:
        assert s.count(old) == 1, (name, s.count(old), old[:70])
        s = s.replace(old, new)
    write(p, s)
    print("patched", name, len(pairs))


# ---- 1. the migration, from the text of 004 -----------------------------------------------------------------------------------------
old = (C / "migrations/billing/004_payments.sql").read_text(encoding="utf-8")


def block(start):
    a = old.index(start)
    assert old.count(start) == 1, start
    b = old.index("END $$;", a) + len("END $$;")
    return old[a:b]


STEP_OLD = "CREATE FUNCTION amc_acl.billing_refund_step() RETURNS trigger"
step = block(STEP_OLD)
MOVES = """    OR NOT ((OLD.status = 'requested' AND NEW.status IN ('approved','rejected'))
            OR (OLD.status = 'approved' AND NEW.status = 'recorded')) THEN
"""
assert step.count(MOVES) == 1, step.count(MOVES)
step = step.replace(STEP_OLD, "CREATE OR REPLACE FUNCTION amc_acl.billing_refund_step() RETURNS trigger").replace(MOVES, """    OR NOT ((OLD.status = 'requested' AND NEW.status IN ('approved','rejected'))
            OR (OLD.status = 'approved' AND NEW.status = 'recorded'))
    OR (OLD.status <> 'requested' AND NEW.decision_note IS DISTINCT FROM OLD.decision_note) THEN
""")
DECIDE_OLD = "CREATE FUNCTION amc_acl.refund_decide(p_tenant varchar, p_refund varchar, p_decision varchar, p_note varchar,"
decide = block(DECIDE_OLD)
UPDATE_OLD = """        decided_by=p_actor, decided_at=p_now, version=held.version + 1
  WHERE tenant_id=p_tenant AND id=held.id;
"""
assert decide.count(UPDATE_OLD) == 1, decide.count(UPDATE_OLD)
decide = decide.replace(DECIDE_OLD, "CREATE OR REPLACE FUNCTION amc_acl.refund_decide(p_tenant varchar, p_refund varchar, p_decision varchar, p_note varchar,").replace(
    UPDATE_OLD, """        decided_by=p_actor, decided_at=p_now, version=held.version + 1, decision_note=p_note
  WHERE tenant_id=p_tenant AND id=held.id;
""")
REVOKE_STEP = "REVOKE ALL ON FUNCTION amc_acl.billing_refund_step() FROM PUBLIC,amc_runtime;"
assert old.count(REVOKE_STEP) == 1
GRANTS = ("REVOKE ALL ON FUNCTION amc_acl.refund_decide(varchar,varchar,varchar,varchar,integer,timestamptz,varchar) FROM PUBLIC;\n"
          "GRANT EXECUTE ON FUNCTION amc_acl.refund_decide(varchar,varchar,varchar,varchar,integer,timestamptz,varchar) TO amc_runtime;")
assert old.count(GRANTS) == 1
migration = "\n".join([
    "-- Billing line version 5 (AD-59: the note of a refund decision). Version 4 took the note of the person who decides a",
    "-- request for a refund and checked its length, but kept it nowhere: the row had no column, so the note was lost as soon",
    "-- as the answer was sent. The note is kept with the decision now: the one who asked, the one who records the returned",
    "-- money and the auditor read why a refund was approved or rejected next to its status, and the audit event of the",
    "-- decision carries it too. The column is written in the decision step alone and never moves after it; the trigger of",
    "-- the table keeps that law as it keeps the steps themselves. The runtime role keeps the read of the whole table that",
    "-- 004 granted (a grant on a table covers a column added later) and still writes nothing itself; no policy changes.",
    "-- Shares amc_acl.billing_versions -> [1, 2, 3, 4, 5]. Re-run only through the migration publisher.",
    "ALTER TABLE public.billing_refunds ADD COLUMN decision_note varchar(160) NOT NULL DEFAULT '';",
    "",
    "-- A refund moves requested -> approved or rejected, then approved -> recorded, at its next version. Everything but the",
    "-- status, the version and the decision columns is fixed; a rejected refund never moves again. The note of the decision",
    "-- arrives with the first move alone: in the recording it is fixed like the rest. The body is the one of 004 plus that",
    "-- one line.",
    step,
    REVOKE_STEP,
    "",
    "-- Decides a requested refund as an administrator or the owner: approved, or rejected, now with the note of the decision",
    "-- on the row. A stale version or a refund that is no longer requested is refused. An approval never lets the approved",
    "-- and recorded refunds of the payment go past what the payment carries, so two requests approved together cannot",
    "-- overdraw it. The body is the one of 004; the update writes the note it received.",
    decide,
    GRANTS,
    "",
    "INSERT INTO amc_acl.billing_versions VALUES (5);",
    "",
])
write(C / "migrations/billing/005_refund_note.sql", migration)
print("migration written:", migration.count("\n"), "lines")
if DRY:
    (T / "r124m-code-dry-migration.sql").write_bytes(migration.replace("\n", "\r\n").encode("utf-8"))
    print("DRY: nothing written into the clone; the migration text is in tmp/r124m-code-dry-migration.sql")

# ---- 2. the publisher and the contract ---------------------------------------------------------------------------------------------
patch("migrations/apply.py", [(
    """        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() == [(1,), (2,), (3,)]:
            conn.execute((HERE / "billing" / "004_payments.sql").read_text(encoding="utf-8"))
        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() != [(1,), (2,), (3,), (4,)]:
            raise ValueError("Unsupported billing schema version")
""",
    """        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() == [(1,), (2,), (3,)]:
            conn.execute((HERE / "billing" / "004_payments.sql").read_text(encoding="utf-8"))
        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() == [(1,), (2,), (3,), (4,)]:
            conn.execute((HERE / "billing" / "005_refund_note.sql").read_text(encoding="utf-8"))
        if conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() != [(1,), (2,), (3,), (4,), (5,)]:
            raise ValueError("Unsupported billing schema version")
""")])
patch("migrations/billing_contract.py", [
    ('''"""The billing line is installed whole when its own version table holds versions 1, 2, 3 and 4: the subscription of 001, the
invoicing of 002, the trial with the credit ledger of 003 and the payments with the refunds and the dunning of 004."""''',
     '''"""The billing line is installed whole when its own version table holds versions 1 to 5: the subscription of 001, the
invoicing of 002, the trial with the credit ledger of 003, the payments with the refunds and the dunning of 004, and the
note of a refund decision of 005."""'''),
    ('''== [1, 2, 3, 4]''', '''== [1, 2, 3, 4, 5]'''),
])

# ---- 3. the model, the write path, the view and the audit event ----------------------------------------------------------------------
patch("app/billing_models.py", [
    ('''    recorded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
''', '''    recorded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_note: Mapped[str] = mapped_column(String(160), default="", server_default="")
'''),
    ('''    decide or a record reads."""
''', '''    decide or a record reads; the note of the decision is kept on the row since version 5."""
'''),
])
patch("app/billing_payments.py", [
    ('''    Returns True when the decision was written."""
''', '''    Returns True when the decision was written, the note of it kept on the row as the database function keeps it."""
'''),
    ('''    refund.decided_by, refund.decided_at, refund.version = user.id, now, refund.version + 1
''', '''    refund.decided_by, refund.decided_at, refund.version = user.id, now, refund.version + 1
    refund.decision_note = body.note
'''),
    ('''            "reason": refund.reason, "version": refund.version, "record_reference": refund.record_reference,
''', '''            "reason": refund.reason, "version": refund.version, "record_reference": refund.record_reference,
            "decision_note": refund.decision_note,
'''),
    ('''    reject closes it. The version is the one the caller read; the decision leaves one audit event."""
''', '''    reject closes it. The version is the one the caller read; the note of the decision is kept with the refund, and the
    decision leaves one audit event."""
'''),
    ('''    audit(db, user, "billing.refund_decided", refund, decision=body.decision, amount_minor=refund.amount_minor,
          payment_id=refund.payment_id)
''', '''    audit(db, user, "billing.refund_decided", refund, decision=body.decision, note=refund.decision_note,
          amount_minor=refund.amount_minor, payment_id=refund.payment_id)
'''),
])
if not DRY:
    MARK.write_text("code written\n", encoding="utf-8")
print("code written" if not DRY else "DRY: every assert held")
