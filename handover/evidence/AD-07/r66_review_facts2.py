"""Read-only facts for the eighth eight-run review that the first facts script does not hold: the records commits of the
window, the growth of the five long fields of the open sheet in each run (the measure promised by the seventh review), the
size of the ledger and the archive then and now, the minutes the seventh review recorded, the dry runs of the closing script
and the new tool scripts of each run (by the time window of the run).
Usage: r66_review_facts2.py <repo> <W> <facts json of the first script> <out json>"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

repo, W, first, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
F = json.loads(first.read_text(encoding="utf-8"))
ROW = re.compile(r"^\| (2026-12-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ((?:AD-\d\d[a-z]?)|M\d) \| ")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").split("\n")
rows = [(n, line) for n, line in enumerate(archive) if ROW.match(line)]
records = []
for commit in git("log", "--format=%H", "--", "docs/AMC-AUTO-DEV-ARCHIVE.md").splitlines():
    added = [line[1:] for line in git("show", "--format=", "--unified=0", commit, "--", "docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
             if line.startswith("+| 2026-12-") and ROW.match(line[1:])]
    if added:
        records.append((commit, ROW.match(added[0])))
    if len(records) == F["run_rows_window"] + 1:
        break
records = records[:F["run_rows_window"]]
assert len(records) == F["run_rows_window"] and records[-1][0].startswith(F["base"]), (len(records), F["base"])


def span(m):
    start = datetime.strptime(f"{m.group(1)} {m.group(2)}:{m.group(3)}", "%Y-%m-%d %H:%M")
    end = start.replace(hour=int(m.group(4)), minute=int(m.group(5)))
    if end < start:
        end += timedelta(days=1)
    return start, end


def sheet_length(commit, item):
    """The five long fields of the sheet of one item, read where the sheet lives at that commit (ledger section 8 or archive part E)."""
    lines = []
    for name in ("LEDGER", "ARCHIVE"):
        lines += git("show", f"{commit}:docs/AMC-AUTO-DEV-{name}.md").split("\n")
    heads = [n for n, line in enumerate(lines) if line.startswith(f"### {item} ·")]
    if len(heads) != 1:
        return None
    end = next(n for n in range(heads[0] + 1, len(lines)) if lines[n].startswith(("### ", "## ")))
    return sum(len(line) for line in lines[heads[0]:end] if re.match(r"^\| (6|10|11|14|15)\. ", line))


def chars(commit, name):
    return len(git("show", f"{commit}:docs/AMC-AUTO-DEV-{name}.md"))


per_run, previous_commit = [], git("rev-parse", f"{records[-1][0]}^").strip()
logs = sorted(p for p in (W / "logs").iterdir() if p.is_file())
tools = sorted(p for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"^r\d+_", p.name))
for commit, m in reversed(records):
    start, end = span(m)
    now, then = sheet_length(commit, m.group(6)), sheet_length(previous_commit, m.group(6))
    dry = [p.name for p in logs if "dry" in p.name.lower() and start - timedelta(minutes=2) <= datetime.fromtimestamp(p.stat().st_mtime) <= end + timedelta(minutes=12)]
    scripts = [p.name for p in tools if re.match(r"^r\d+_[a-z0-9_]+\.py$", p.name) and start - timedelta(minutes=2) <= datetime.fromtimestamp(p.stat().st_mtime) <= end + timedelta(minutes=12)]
    per_run.append({"item": m.group(6), "opened": m.group(2) + ":" + m.group(3), "minutes": int((end - start).total_seconds() // 60), "sheet_then": then, "sheet_now": now,
                    "sheet_growth": None if then is None or now is None else now - then, "dry_logs": len(dry), "new_tool_scripts": len(scripts),
                    "probe_or_debug_scripts": sum(bool(re.search(r"probe|mutat|debug|reinstall", name)) for name in scripts)})
    previous_commit = commit
review7 = next(n for n, line in enumerate(archive) if line.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 7)"))
text7 = "\n".join(archive[review7:review7 + 26])
minutes7 = re.search(r"Tám lượt giữ khóa (\d+),(\d) phút", text7)
facts = {
    "records": [commit[:7] for commit, _ in records], "per_run": per_run,
    "ledger_chars_then": chars(records[-1][0], "LEDGER"), "ledger_chars_now": chars("HEAD", "LEDGER"),
    "archive_chars_then": chars(records[-1][0], "ARCHIVE"), "archive_chars_now": chars("HEAD", "ARCHIVE"),
    "review7_minutes": float(f"{minutes7.group(1)}.{minutes7.group(2)}"),
    "growth_over_1500": [run["item"] for run in per_run if run["sheet_growth"] is not None and run["sheet_growth"] > 1500],
    "growth_measured": sum(run["sheet_growth"] is not None for run in per_run), "dry_logs_total": sum(run["dry_logs"] for run in per_run),
    "new_tool_scripts_total": sum(run["new_tool_scripts"] for run in per_run), "probe_or_debug_total": sum(run["probe_or_debug_scripts"] for run in per_run),
}
out.write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(facts, ensure_ascii=False))
