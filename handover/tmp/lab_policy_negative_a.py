"""Evidence only: step 1 of the direct-insert probe, split to find where the connection closes."""
import os
import psycopg

DOC = "09413583-1415-4790-bbda-4331df5d138e"
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    print("status:", conn.execute("SELECT status FROM public.deliverables WHERE id=%s", (DOC,)).fetchone())
    print("open/closed before:", conn.closed)
    row = conn.execute(
        "SELECT d.tenant_id,d.title,d.qa_approved_digest FROM public.deliverables d WHERE d.id=%s", (DOC,)).fetchone()
    print("doc:", row[0], row[1][:40], row[2][:12], "| closed:", conn.closed)
    row = conn.execute("SELECT count(*) FROM public.deliverables d JOIN public.workforce_runs r ON r.deliverable_id=d.id WHERE d.id=%s", (DOC,)).fetchone()
    print("join:", row, "| closed:", conn.closed)
