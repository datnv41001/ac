"""Count the runs the app recorded for one automation, grouped by status. Read-only."""
import collections, sqlite3, sys
from pathlib import Path

con = sqlite3.connect(Path(sys.argv[1]).as_uri() + "?mode=ro", uri=True)
columns = [row[1] for row in con.execute('pragma table_info("automation_runs")')]
print("columns:", columns)
rows = [dict(zip(columns, row)) for row in con.execute("select * from automation_runs where automation_id=?", (sys.argv[2],))]
print("rows for this automation:", len(rows))
for key in columns:
    if key in ("id", "automation_id", "session_id", "prompt", "error", "result", "meta_json") or key.endswith("_json"):
        continue
    values = collections.Counter(str(row.get(key))[:60] for row in rows)
    if len(values) <= 12:
        print(f"  {key}: {dict(values)}")
