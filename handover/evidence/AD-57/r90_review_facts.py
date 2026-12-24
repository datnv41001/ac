"""Run 90, read-only: the facts of management review 11, all by script — the journal rows of the runs since review 10 (lock minutes),
Git between the records commit of run 81 and HEAD, the size of the ledger and the archive at both ends, the default floor at both
ends, the log files and the new helper scripts of the window, the long fields of the sheet in progress, the items at both ends,
the gaps between the runs. Numbers are printed and written as JSON; none is typed by hand.
Usage: r90_review_facts.py <repo> <W> <out json>"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def text_at(commit, name):
    return git("show", f"{commit}:{name}").replace("\r\n", "\n")


# --- the journal rows of the window: review 10 was written at the start of run 82, so the window is runs 82..89 --------------------
A = text_at("HEAD", ARCHIVE).split("\n")
rows = []
for n, line in enumerate(A):
    m = re.match(r"^\| (2026-12-1[34]), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ([^|]+?) \| (.*?) \| ([^|]*) \|", line)
    if not m:
        continue
    day = int(m.group(1)[-2:])
    start = datetime(2026, 12, day, int(m.group(2)), int(m.group(3)))
    end = start.replace(hour=int(m.group(4)), minute=int(m.group(5)))
    if end < start:
        end += timedelta(days=1)
    if datetime(2026, 12, 14, 2, 0) <= start <= datetime(2026, 12, 14, 8, 20):
        rows.append({"line": n + 1, "day": m.group(1), "start": f"{m.group(2)}:{m.group(3)}", "end": f"{m.group(4)}:{m.group(5)}", "item": m.group(6).strip(),
                     "minutes": int((end - start).total_seconds() // 60), "start_dt": start.timestamp(), "end_dt": end.timestamp(),
                     "failed": m.group(7).startswith("Lượt có khóa mà không ra kết quả"), "result_head": m.group(7)[:200], "commit_cell": m.group(8).strip()[:90],
                     "cells": line.count(" | ") + 1, "paused_note": "lượt thứ" in m.group(7) and "liên tiếp" in m.group(7)})
rows.sort(key=lambda r: r["start_dt"])
assert len(rows) == 8, [r["start"] for r in rows]
assert [r["item"] for r in rows] == ["AD-58", "AD-58", "AD-58", "AD-58", "AD-58", "AD-57", "AD-57", "AD-57"], [r["item"] for r in rows]
assert all(r["cells"] == 6 for r in rows) and not any(r["failed"] for r in rows)
gaps = [int((rows[i + 1]["start_dt"] - rows[i]["end_dt"]) // 60) for i in range(len(rows) - 1)]

# --- Git: from the records commit of run 81 to HEAD --------------------------------------------------------------------------
log = git("log", "--reverse", "--format=%h %s", "e306809..HEAD").split("\n")
rec81 = next(line.split()[0] for line in log if line.split(" ", 1)[1].startswith("Record run 81"))
commits = [line for line in git("log", "--reverse", "--format=%h %ad %s", "--date=format:%m-%d %H:%M", f"{rec81}..HEAD").split("\n") if line]
kinds, code_files, lines_added = Counter(), Counter(), Counter()
for line in commits:
    h = line.split()[0]
    files = git("show", "--name-only", "--format=", h).split()
    key = "code" if any(f.startswith(("app/", "migrations/")) for f in files) else ("tests" if any(f.startswith("tests/") for f in files) else "docs")
    kinds[key] += 1
    for f in files:
        code_files[f.split("/")[0]] += 1
    for part in git("show", "--numstat", "--format=", h).strip().split("\n"):
        if part.strip():
            a, d, name = part.split("\t")
            lines_added[("app/" if name.startswith("app/") else "migrations/" if name.startswith("migrations/") else "tests/" if name.startswith("tests/") else "docs/" if name.startswith("docs/") else "other")] += int(a) if a.isdigit() else 0


def size(commit, name):
    return len(git("show", f"{commit}:{name}").encode("utf-8"))


def floor(commit):
    row_ = next(line for line in text_at(commit, LEDGER).split("\n") if line.startswith("| Sàn test |"))
    m = re.search(r": (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail", row_)
    return tuple(int(x) for x in m.groups())


def items(commit):
    body = text_at(commit, LEDGER)
    rows_ = [line for line in body.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", line)]
    tally = Counter(re.search(r"\| (DONE|OPEN|IN_PROGRESS|BLOCKED-OWNER) \|$", line.rstrip()).group(1) for line in rows_)
    return len(rows_), dict(tally)


sheets = []
LEDGER_NOW = text_at("HEAD", LEDGER).split("\n")
for code, where in (("AD-57", LEDGER_NOW),):
    start = next(n for n, line in enumerate(where) if line.startswith(f"### {code} · "))
    end = next(n for n in range(start + 1, len(where)) if where[n].startswith(("### ", "## ")))
    fieldrows = {int(re.match(r"^\| (\d+)\. ", line).group(1)): len(line) for line in where[start:end] if re.match(r"^\| \d+\. ", line)}
    sheets.append({"item": code, "place": "ledger 8", "ledger_line": start + 1, "fields": fieldrows, "longest": max(fieldrows.values()), "sum": sum(fieldrows.values())})
# AD-58 was closed in this window: measure its sheet in archive E now, and in ledger 8 at the records commit of run 81
A_E = A
start = next(n for n, line in enumerate(A_E) if line.startswith("### AD-58 · "))
end = next(n for n in range(start + 1, len(A_E)) if A_E[n].startswith(("### ", "## ")))
fieldrows = {int(re.match(r"^\| (\d+)\. ", line).group(1)): len(line) for line in A_E[start:end] if re.match(r"^\| \d+\. ", line)}
sheets.append({"item": "AD-58", "place": "archive E", "archive_line": start + 1, "fields": fieldrows, "longest": max(fieldrows.values()), "sum": sum(fieldrows.values())})
window = (datetime(2026, 12, 14, 2, 0), datetime(2026, 12, 14, 8, 20))
logs = [p for p in (W / "logs").iterdir() if window[0] <= datetime.fromtimestamp(p.stat().st_mtime) <= window[1]]
labels = Counter(re.sub(r"^((?:AD|XD)-\d+[a-z]?).*", r"\1", p.name) for p in logs)
attempts = {label: Counter() for label in labels}
for p in logs:
    label = re.sub(r"^((?:AD|XD)-\d+[a-z]?).*", r"\1", p.name)
    for word in ("dry", "sqlite", "lab", "journey", "attempt", "spotcheck", "check", "default", "mutat", "probe"):
        if word in p.name.lower():
            attempts[label][word] += 1
scripts = sorted(p.name for p in (W / "tmp").iterdir() if re.match(r"^r(8[2-9]|90)(_|\.py$)", p.name) and p.suffix == ".py")
dry = sorted(p.name for p in logs if "dry" in p.name.lower())
lessons_then = text_at(rec81, "docs/AMC-AUTO-DEV-LESSONS.md")
lessons_now = text_at("HEAD", "docs/AMC-AUTO-DEV-LESSONS.md")
count = lambda text: len([line for line in text.split("\n") if re.match(r"^\d+\. ", line)])  # noqa: E731
facts = {"rows_since_review10": [{k: v for k, v in r.items() if not k.endswith("_dt")} for r in rows], "gaps_minutes": gaps, "minutes_total": sum(r["minutes"] for r in rows),
         "minutes_longest": max(r["minutes"] for r in rows), "minutes_shortest": min(r["minutes"] for r in rows), "over20": sum(r["minutes"] > 20 for r in rows),
         "over30": sum(r["minutes"] > 30 for r in rows), "over60": sum(r["minutes"] > 60 for r in rows), "mean": round(sum(r["minutes"] for r in rows) / len(rows)),
         "productive_runs": sum(not r["failed"] for r in rows), "failed_runs": sum(r["failed"] for r in rows), "first_start": rows[0]["day"] + " " + rows[0]["start"],
         "last_end": rows[-1]["day"] + " " + rows[-1]["end"], "commits_since": len(commits), "commit_kinds": dict(kinds), "rec81": rec81, "commit_log": commits,
         "lines_added_by_area": dict(lines_added), "files_by_area": dict(code_files),
         "ledger_chars": [size(rec81, LEDGER), size("HEAD", LEDGER)], "archive_chars": [size(rec81, ARCHIVE), size("HEAD", ARCHIVE)],
         "lessons": [count(lessons_then), count(lessons_now)], "floor": [floor(rec81), floor("HEAD")], "items": [items(rec81), items("HEAD")], "sheets": sheets,
         "log_files": len(logs), "log_labels": dict(labels), "log_words": {k: dict(v) for k, v in attempts.items()}, "dry_logs": len(dry), "new_scripts": len(scripts), "script_names": scripts}
out.write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
print(json.dumps({k: v for k, v in facts.items() if k not in ("rows_since_review10", "script_names", "commit_log")}, ensure_ascii=False, default=str))
for r in rows:
    print(f"{r['day']} {r['start']}-{r['end']} {r['item']} {r['minutes']} min failed={r['failed']} paused_note={r['paused_note']} | {r['result_head'][:90]}")
print("gaps:", gaps)
for line in commits:
    print("commit", line[:150])
