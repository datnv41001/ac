# r122m_activity.py — run 122 (main session): why is a statement of the scratch tool waiting? Prints, for every session of
# the lab server except its own: pid, database, state, wait event type and name, and the first 50 characters of the query
# (never a password or a DSN). Env sourced by the calling shell in a subshell. Usage: r122m_activity.py
import os

import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as conn:
    rows = conn.execute(
        "SELECT pid, datname, usename, state, wait_event_type, wait_event, now()-state_change AS in_state, left(query, 50) "
        "FROM pg_stat_activity WHERE backend_type='client backend' AND pid<>pg_backend_pid() ORDER BY datname, pid").fetchall()
    for row in rows:
        print(row)
    print("sessions:", len(rows))
