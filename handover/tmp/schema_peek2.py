"""Print every table of the given SQLite files with the row count. Read-only."""
import sqlite3, sys
from pathlib import Path

for name in sys.argv[1:]:
    con = sqlite3.connect(Path(name).as_uri() + "?mode=ro", uri=True)
    print(name)
    for (table,) in con.execute("select name from sqlite_master where type='table' order by name"):
        print("   ", table, con.execute(f'select count(*) from "{table}"').fetchone()[0])
