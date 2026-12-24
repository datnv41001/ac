"""Print one line per recorded run of one automation: trigger, scheduled time, outcome. Read-only."""
import sqlite3, sys, time
from pathlib import Path

con = sqlite3.connect(Path(sys.argv[1]).as_uri() + "?mode=ro", uri=True)
for trigger, scheduled, outcome, status, run_id in con.execute(
    "select trigger, scheduled_at, outcome, dispatch_status, run_id from automation_runs where automation_id=? order by scheduled_at",
    (sys.argv[2],),
):
    moment = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(int(scheduled) / 1000))
    print(moment, "|", trigger, "|", status, "|", outcome, "|", run_id.rsplit(":", 1)[-1])
