"""Run 97: the message of the records commit, every number and hash read from closing-facts-97.json (never typed).
Usage: r97_commit_msg.py <closing facts json> <out>"""
import json
import sys
from pathlib import Path

F = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
D = F["default"]
assert (F["run"], F["code"], D["exit"], F["collected"], D["passed"], D["skipped"]) == (97, "26253da", 0, 1232, 758, 474), (F["run"], F["code"], D)
assert F["counters_after"] == [97, 96, 1, 20, 7, 31], F["counters_after"]
assert F["mutations_killed"] == F["mutations"] == 4 and F["fingerprint_count"] == 213, (F["mutations_killed"], F["fingerprint_count"])
text = (f"Record run {F['run']}: AD-60 part five code (the outcomes of a handed-over brief, each about one prospect or one draft with the source of "
        f"its figures, declared until the digest of a receipt is recorded, totals computed when read, migration influence v6, {F['code']}), "
        f"floor {F['collected']}/{D['passed']}/{D['skipped']}/{F['subtests']}, fingerprint {F['fingerprint'][:8]}, counters {F['counters_after']}\n")
Path(sys.argv[2]).write_text(text, encoding="utf-8", newline="\n")
print(text.strip())
