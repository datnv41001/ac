"""Read-only: turn the pytest log of one full run into facts (tree, times, summary counts, failing tests with their file, slowest
durations). Works for a log written with `-q --tb=short` (failure sections with a header and a location line) and for one that
ends with `FAILED <id>` lines. Nothing is printed besides ASCII counts.
Usage: r62_parse.py <log> <out json>"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

log, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = log.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n")
first = re.match(r"tree ([0-9a-f]{7,40}) uncommitted=(\d+)", lines[0]) if lines else None
assert first, lines[:1]


def stamp(prefix):
    found = [line for line in lines if line.startswith(prefix + " ")]
    assert len(found) == 1, (prefix, len(found))
    return datetime.strptime(found[0][len(prefix) + 1:].strip(), "%Y-%m-%d %H:%M:%S")


started, ended = stamp("started"), stamp("ended")
exit_line = [line for line in lines if re.fullmatch(r"pytest exit=\d+", line)]
assert len(exit_line) == 1, exit_line
summaries = [line for line in lines if re.search(r" in \d+(\.\d+)?s( \([\d:]+\))?$", line) and re.search(r"\d+ (passed|failed|error|errors|no tests ran)", line) and not line.startswith(("=", "FAILED", "ERROR"))]
assert len(summaries) == 1, summaries
summary = summaries[0].strip()
counts = {kind: int(value) for value, kind in re.findall(r"(\d+) (failed|passed|skipped|xfailed|xpassed|errors|error|warnings|deselected)", summary)}
counts["subtests"] = sum(int(value) for value in re.findall(r"(\d+) subtests? passed", summary))
seconds = float(re.search(r" in (\d+(?:\.\d+)?)s", summary).group(1))
failed = [line[len("FAILED "):].split(" - ")[0].strip() for line in lines if line.startswith("FAILED ")]
if not failed:
    for n, line in enumerate(lines):
        head = re.match(r"^_{3,} (.+?) _{3,}$", line)
        if not head:
            continue
        where = next((m for m in (re.match(r"^(tests[\\/][^:\s]+\.py):(\d+)", later) for later in lines[n + 1:n + 12]) if m), None)
        assert where, (n, line)
        failed.append(f"{where.group(1).replace(chr(92), '/')}::{head.group(1)}")
assert len(set(failed)) == len(failed), failed
assert len(failed) == counts.get("failed", 0) + counts.get("error", 0) + counts.get("errors", 0), (len(failed), counts)
slow = [m.groups() for m in (re.match(r"^\s*(\d+(?:\.\d+)?)s\s+(setup|call|teardown)\s+(.+?)\s*$", line) for line in lines) if m]
facts = {"tree": first.group(1), "uncommitted": int(first.group(2)), "started": started.strftime("%H:%M:%S"), "ended": ended.strftime("%H:%M:%S"),
         "wall_seconds": int((ended - started).total_seconds()), "summary": summary, "counts": counts, "seconds": seconds, "exit": int(exit_line[0].split("=")[1]),
         "failed": failed, "slow": [{"seconds": float(a), "phase": b, "test": c} for a, b, c in slow], "log_lines": len(lines)}
out.write_text(json.dumps(facts, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(f"tree {facts['tree']} uncommitted={facts['uncommitted']} | {started.strftime('%H:%M:%S')} to {ended.strftime('%H:%M:%S')} ({facts['wall_seconds']} s) | {counts} | exit {facts['exit']} | failed {len(failed)} | slow {len(slow)}")
