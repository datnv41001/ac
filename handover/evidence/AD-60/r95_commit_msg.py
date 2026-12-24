"""Run 95: the message of the records commit, every number and hash read from closing-facts-95.json (never typed).
Usage: r95_commit_msg.py <closing facts json> <out>"""
import json
import sys
from pathlib import Path

F = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
D = F["default"]
assert (F["run"], F["code"], D["exit"], F["collected"], D["passed"], D["skipped"]) == (95, "2d4fb97", 0, 1216, 750, 466), (F["run"], F["code"], D)
assert F["counters_after"] == [95, 94, 1, 20, 5, 29], F["counters_after"]
text = (f"Record run {F['run']}: AD-60 part three code (the agreement file of a prospect with the client approval by revision and digest and the contract "
        f"to signed, migration influence v4, {F['code']}), floor {F['collected']}/{D['passed']}/{D['skipped']}/{F['subtests']}, fingerprint {F['fingerprint'][:8]}, "
        f"counters {F['counters_after']}\n")
Path(sys.argv[2]).write_text(text, encoding="utf-8", newline="\n")
print(text.strip())
