"""Run 96: the message of the records commit, every number and hash read from closing-facts-96.json (never typed).
Usage: r96_commit_msg.py <closing facts json> <out>"""
import json
import sys
from pathlib import Path

F = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
D = F["default"]
assert (F["run"], F["code"], D["exit"], F["collected"], D["passed"], D["skipped"]) == (96, "ecc2f15", 0, 1224, 754, 470), (F["run"], F["code"], D)
assert F["counters_after"] == [96, 95, 1, 20, 6, 30], F["counters_after"]
text = (f"Record run {F['run']}: AD-60 part four code (the event tasks of a handed-over brief with a deadline that is an instant, a staff member in "
        f"charge and todo -> done, overdue computed when read, migration influence v5 with amc_acl.influence_staff, {F['code']}), floor {F['collected']}/{D['passed']}/{D['skipped']}/{F['subtests']}, "
        f"fingerprint {F['fingerprint'][:8]}, counters {F['counters_after']}\n")
Path(sys.argv[2]).write_text(text, encoding="utf-8", newline="\n")
print(text.strip())
