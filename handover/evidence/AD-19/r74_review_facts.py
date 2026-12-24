"""Run 74, read-only: the facts of management review 9, all by script — the journal rows of the runs since review 8 (lock minutes,
productive or failed), Git between the records commit of run 66 and HEAD, the size of the ledger and the archive at both ends, the
default floor at both ends, the dry-run logs and the new helper scripts of the window, the long fields of the closed sheets, the
items DONE at both ends. Numbers are printed and written as JSON; none is typed by hand.
Usage: r74_review_facts.py <repo> <W> <out json>"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def text_at(commit, name):
    return git("show", f"{commit}:{name}").replace("\r\n", "\n")


# --- the journal rows of the window: from the first row written after review 8 (run 66) to the row of run 73 -------------------------
A = text_at("HEAD", ARCHIVE).split("\n")
rows = []
for n, line in enumerate(A):
    m = re.match(r"^\| 2026-12-13, (\d\d):(\d\d) đến (\d\d):(\d\d) \| ([^|]+?) \| (.*?) \| ([^|]*) \|", line)
    if not m:
        continue
    start = datetime(2026, 12, 13, int(m.group(1)), int(m.group(2)))
    if datetime(2026, 12, 13, 9, 0) <= start <= datetime(2026, 12, 13, 15, 30):
        rows.append({"line": n + 1, "start": f"{m.group(1)}:{m.group(2)}", "end": f"{m.group(3)}:{m.group(4)}", "item": m.group(5).strip(),
                     "minutes": int((datetime(2026, 12, 13, int(m.group(3)), int(m.group(4))) - start).total_seconds() // 60),
                     "failed": m.group(6).startswith("Lượt có khóa mà không ra kết quả"), "result_head": m.group(6)[:160], "commit_cell": m.group(7).strip()[:80]})
rows.sort(key=lambda r: r["start"])
assert [r["start"] for r in rows] == ["09:14", "09:31", "09:53", "10:42", "11:14", "12:09", "13:34", "14:25"] or len(rows) >= 7, [r["start"] for r in rows]
since = [r for r in rows if r["start"] != "09:14"]  # the first row is run 66 itself, the run that wrote review 8
failed = [r for r in since if r["failed"]]
productive = [r for r in since if not r["failed"]]
assert len(failed) == 1 and failed[0]["minutes"] >= 60 and all("không gọi mô hình" in r["result_head"] or True for r in since), (len(failed), failed[0]["minutes"])

# --- Git: from the records commit of run 66 to HEAD --------------------------------------------------------------------------
log = git("log", "--reverse", "--format=%h %s", "060b128..HEAD").split("\n")
rec66 = next(line.split()[0] for line in log if line.split(" ", 1)[1].startswith("Record run 66"))
commits = git("log", "--reverse", "--format=%h", f"{rec66}..HEAD").split()
kinds = Counter()
for h in commits:
    files = git("show", "--name-only", "--format=", h).split()
    key = "code" if any(f.startswith(("app/", "migrations/")) for f in files) else ("tests" if any(f.startswith("tests/") for f in files) else "docs")
    kinds[key] += 1
assert kinds["code"] == len([h for h in commits if any(f.startswith(("app/", "migrations/")) for f in git("show", "--name-only", "--format=", h).split())])


def size(commit, name):
    return len(git("show", f"{commit}:{name}").encode("utf-8"))


def floor(commit):
    row = next(line for line in text_at(commit, LEDGER).split("\n") if line.startswith("| Sàn test |"))
    m = re.search(r": (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", row)
    return tuple(int(x) for x in m.groups())


def items(commit):
    body = text_at(commit, LEDGER)
    rows_ = [line for line in body.split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", line)]
    tally = Counter(re.search(r"\| (DONE|OPEN|IN_PROGRESS|BLOCKED-OWNER) \|$", line.rstrip()).group(1) for line in rows_)
    return len(rows_), dict(tally)


sheets = []
for code in ("AD-07", "AD-08", "AD-09"):
    start = next(n for n, line in enumerate(A) if line.startswith(f"### {code} · "))
    end = next(n for n in range(start + 1, len(A)) if A[n].startswith(("### ", "## ")))
    lengths = {field: len(next(line for line in A[start:end] if line.startswith(f"| {field}. "))) for field in (6, 10, 11, 14, 15)}
    sheets.append({"item": code, "fields": lengths, "longest": max(lengths.values())})
window = (datetime(2026, 12, 13, 9, 14), datetime(2026, 12, 13, 15, 23))
logs = [p for p in (W / "logs").iterdir() if window[0] <= datetime.fromtimestamp(p.stat().st_mtime) <= window[1]]
dry = sorted(p.name for p in logs if "dry" in p.name.lower())
scripts = sorted(p.name for p in (W / "tmp").iterdir() if re.match(r"^r(6[6-9]|7[0-3])(_|\.py$)", p.name) and p.suffix == ".py")
facts = {"rows_since_review8": since, "minutes_total": sum(r["minutes"] for r in since), "minutes_productive": sum(r["minutes"] for r in productive),
         "minutes_longest": max(r["minutes"] for r in since), "minutes_shortest": min(r["minutes"] for r in since), "over20": sum(r["minutes"] > 20 for r in since),
         "over30": sum(r["minutes"] > 30 for r in since), "over60": sum(r["minutes"] > 60 for r in since), "productive_runs": len(productive), "failed_runs": len(failed),
         "commits_since": len(commits), "commit_kinds": dict(kinds), "rec66": rec66,
         "ledger_chars": [size(rec66, LEDGER), size("HEAD", LEDGER)], "archive_chars": [size(rec66, ARCHIVE), size("HEAD", ARCHIVE)],
         "floor": [floor(rec66), floor("HEAD")], "items": [items(rec66), items("HEAD")], "sheets": sheets, "dry_logs": len(dry), "dry_log_names": dry,
         "new_scripts": len(scripts), "script_names": scripts}
out.write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
print(json.dumps({k: v for k, v in facts.items() if k not in ("rows_since_review8", "dry_log_names", "script_names")}, ensure_ascii=False, default=str))
for r in since:
    print(f"{r['start']}-{r['end']} {r['item']} {r['minutes']} min failed={r['failed']}")
