"""Lab only, run 96: remove the objects that the first, uncommitted draft of migrations/influence/005_event_tasks.sql installed
in the lab database of this run, so that the corrected file installs them again. Refuses unless the influence line holds
versions 1 to 5 and reports the row count it removes. Prints no DSN.
Usage (with the lab environment loaded): python r96_reinstall.py"""
import os

import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    assert conn.info.dbname.startswith("amc_test"), "not the lab database"
    assert conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall() == [(1,), (2,), (3,), (4,), (5,)], "not the draft of this run"
    assert conn.execute("SELECT count(*) FROM public.influence_event_tasks WHERE status <> 'todo' OR done_at IS NOT NULL").fetchone()[0] == 0, "finished tasks on record"
    print("rows removed with the draft objects:", conn.execute("SELECT count(*) FROM public.influence_event_tasks").fetchone()[0])
    conn.execute("DROP TABLE public.influence_event_tasks")
    for name in ("influence_event_task_assignee", "influence_event_task_done", "influence_event_task_fixed", "influence_event_task_step"):
        conn.execute(f"DROP FUNCTION amc_acl.{name}()")
    conn.execute("DELETE FROM amc_acl.influence_versions WHERE version = 5")
    print("influence versions now:", conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall())
