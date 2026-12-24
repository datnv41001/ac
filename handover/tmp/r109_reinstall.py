"""Lab only, run 109: remove the objects that the first, uncommitted draft of migrations/influence/007_withdrawal.sql installed in
the lab database of this run (a PL/pgSQL trigger read a column without NEW.), so that the corrected file installs them again.
Refuses unless the influence line holds versions 1 to 7; prints how many synthetic test rows written through the draft it removes
(outcomes the draft's tests withdrew) and how many columns and constraints it drops. Prints no DSN.
Usage (with the lab environment loaded): python r109_reinstall.py"""
import os

import psycopg

V6_RECEIPT = ("CHECK ((status = 'reconciled' AND receipt_digest IS NOT NULL AND reconciled_at IS NOT NULL AND reconciled_by IS NOT NULL) "
              "OR (status = 'declared' AND receipt_digest IS NULL AND reconciled_at IS NULL AND reconciled_by IS NULL))")
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    assert conn.info.dbname.startswith("amc_test"), "not the lab database"
    assert conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall() == [(1,), (2,), (3,), (4,), (5,), (6,), (7,)], "not the draft of this run"
    draft_rows = "status = 'withdrawn' OR withdraw_reason IS NOT NULL OR withdrawn_at IS NOT NULL OR withdrawn_by IS NOT NULL"
    print("synthetic test rows written through the draft (withdrawn outcomes), removed with it:", conn.execute(f"SELECT count(*) FROM public.influence_outcomes WHERE {draft_rows}").fetchone()[0])
    conn.execute(f"DELETE FROM public.influence_outcomes WHERE {draft_rows}")
    conn.execute("DELETE FROM amc_acl.influence_versions WHERE version = 7")
    conn.execute("ALTER TABLE public.influence_outcomes DROP CONSTRAINT influence_outcomes_withdraw_reason")
    conn.execute("ALTER TABLE public.influence_outcomes DROP CONSTRAINT influence_outcomes_status")
    conn.execute("ALTER TABLE public.influence_outcomes ADD CONSTRAINT influence_outcomes_status CHECK (status IN ('declared','reconciled'))")
    conn.execute("ALTER TABLE public.influence_outcomes DROP CONSTRAINT influence_outcomes_receipt")
    conn.execute(f"ALTER TABLE public.influence_outcomes ADD CONSTRAINT influence_outcomes_receipt {V6_RECEIPT}")
    conn.execute("ALTER TABLE public.influence_outcomes DROP COLUMN withdraw_reason, DROP COLUMN withdrawn_at, DROP COLUMN withdrawn_by")
    print("influence versions now:", conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall())
    print("columns of influence_outcomes now:", [row[0] for row in conn.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name='influence_outcomes' ORDER BY ordinal_position")])
