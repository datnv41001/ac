"""List tables of the app database and the columns of those that look like automation storage. Read-only."""
import sqlite3, sys
from pathlib import Path

con = sqlite3.connect(Path(sys.argv[1]).as_uri() + "?mode=ro", uri=True)
for (name,) in con.execute("select name from sqlite_master where type='table' order by name"):
    columns = [r[1] for r in con.execute(f'pragma table_info("{name}")')]
    if any(word in name.lower() for word in ("auto", "cron", "sched", "task")) or any(c in columns for c in ("prompt", "cron", "title")):
        print(name, columns, con.execute(f'select count(*) from "{name}"').fetchone()[0])
