"""Run 107, read-only: the facts of management review 13, all by script — the journal rows of the window (review 12 was written at the
start of run 99, so the window is runs 99..106): lock minutes, failed runs; Git between the commit before the records of run 99 and
HEAD; the size of the ledger and the archive at both ends; the default floor at both ends; the log files and the helper scripts of
the window; the sheet of AD-60 at both ends; the items at both ends; the gaps between the runs. Numbers are printed and written as
JSON; none is typed by hand.
Usage: r107_review_facts.py <repo> <W> <out json>"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
LEDGER, ARCHIVE, LESSONS = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def text_at(commit, name):
    return git("show", f"{commit}:{name}").replace("\r\n", "\n")


# --- the window starts at the review written before these runs: its time is read from the ledger --------------------------------------
lich = next(line for line in text_at("HEAD", LEDGER).split("\n") if line.startswith("| Lịch |"))
last = re.search(r"review 8 gần nhất ở đầu lượt (\d\d):(\d\d) ngày (\d\d)/(\d\d)/(\d{4}) \(lần thứ (\d+)\)", lich)
assert last, lich[:300]
A = text_at("HEAD", ARCHIVE).split("\n")
window_start = None  # the window opens with the run that wrote the previous review: its row is the newest one naming that review
for n, line in enumerate(A):
    m = re.match(r"^\| (2026-12-1[45]), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ([^|]+?) \| (.*?) \| ([^|]*) \|", line)
    if m and f"Review quản trị lần thứ {last.group(6)}" in m.group(7):
        window_start = datetime(2026, 12, int(m.group(1)[-2:]), int(m.group(2)), int(m.group(3)))
        break
assert window_start, "no journal row names the previous review"
rows = []
for n, line in enumerate(A):
    m = re.match(r"^\| (2026-12-1[45]), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ([^|]+?) \| (.*?) \| ([^|]*) \|", line)
    if not m:
        continue
    start = datetime(2026, 12, int(m.group(1)[-2:]), int(m.group(2)), int(m.group(3)))
    end = start.replace(hour=int(m.group(4)), minute=int(m.group(5)))
    if end < start:
        end += timedelta(days=1)
    if start >= window_start:
        rows.append({"line": n + 1, "day": m.group(1), "start": f"{m.group(2)}:{m.group(3)}", "end": f"{m.group(4)}:{m.group(5)}", "item": m.group(6).strip(),
                     "minutes": int((end - start).total_seconds() // 60), "start_ts": start.timestamp(), "end_ts": end.timestamp(),
                     "failed": m.group(7).startswith("Lượt có khóa mà không ra kết quả"), "result_head": m.group(7)[:160], "commit_cell": m.group(8).strip()[:80],
                     "cells": line.count(" | ") + 1, "result": m.group(7), "model_called": "gọi mô hình" in m.group(7) and "không gọi mô hình" not in m.group(7),
                     "review": bool(re.search(r"[Rr]eview quản trị", m.group(7)))})
rows.sort(key=lambda r: r["start_ts"])
assert len(rows) == 8, [(r["day"], r["start"], r["item"]) for r in rows]
assert all(r["cells"] == 6 for r in rows), [r["cells"] for r in rows]
assert sum(r["review"] for r in rows) == 1 and rows[0]["review"], [(r["start"], r["review"]) for r in rows]
gaps = [int((rows[i + 1]["start_ts"] - rows[i]["end_ts"]) // 60) for i in range(len(rows) - 1)]
# --- the window before this one, measured the same way: from the row that wrote review 11 to the row before the row of review 12 ----
ROW = re.compile(r"^\| (2026-12-1[45]), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ([^|]+?) \| (.*?) \| ([^|]*) \|")


def span(line):
    m = ROW.match(line)
    if not m:
        return None
    st = datetime(2026, 12, int(m.group(1)[-2:]), int(m.group(2)), int(m.group(3)))
    en = st.replace(hour=int(m.group(4)), minute=int(m.group(5)))
    if en < st:
        en += timedelta(days=1)
    return st, en, m.group(7)


first = [span(line) for line in A if span(line) and "Review quản trị lần thứ 11" in span(line)[2]]
assert len(first) == 1 and first[0][0] < window_start, (len(first), first and first[0][0], window_start)
between = sorted(s for s in (span(line) for line in A) if s and first[0][0] < s[0] < window_start)
pw = [int((first[0][1] - first[0][0]).total_seconds() // 60)] + [int((en - st).total_seconds() // 60) for st, en, result in between if not result.startswith("Lượt có khóa mà không ra kết quả")]
previous = {"first_start": first[0][0].strftime("%d/%m %H:%M"), "runs": len(pw), "minutes": sum(pw), "mean": round(sum(pw) / len(pw)), "longest": max(pw), "shortest": min(pw),
            "over60": sum(x > 60 for x in pw), "over20": sum(x > 20 for x in pw), "failed_inside": sum(result.startswith("Lượt có khóa mà không ra kết quả") for st, en, result in between), "per_run": pw}
stall = [r["result"][max(0, mm.start() - 160):mm.end() + 220] for r in rows if "treo" in r["result"] for mm in re.finditer("treo", r["result"])]
# --- Git: from the commit before the records of run 99 to HEAD ----------------------------------------------------------------
log = [line for line in git("log", "--reverse", "--format=%h %s", f"HEAD~40..HEAD").split("\n") if line]
rec99 = next(line.split()[0] for line in log if re.match(r"(?i)^record run 99[:. ]", line.split(" ", 1)[1]))
base_failed = next(line.split()[0] for line in log if re.match(r"(?i)^record run 98[:. ]", line.split(" ", 1)[1]))
base = git("rev-parse", "--short", f"{rec99}~1").strip()
assert base == base_failed, (base, base_failed)  # the window opens after the records of the run that failed before review 12
commits = [line for line in git("log", "--reverse", "--format=%h %ad %s", "--date=format:%m-%d %H:%M", f"{base}..HEAD").split("\n") if line]
kinds, files_by_area, lines_added = Counter(), Counter(), Counter()
for line in commits:
    h = line.split()[0]
    files = git("show", "--name-only", "--format=", h).split()
    kinds["code" if any(f.startswith(("app/", "migrations/")) for f in files) else ("tests" if any(f.startswith("tests/") for f in files) else "docs")] += 1
    for f in files:
        files_by_area[f.split("/")[0]] += 1
    for part in git("show", "--numstat", "--format=", h).strip().split("\n"):
        if part.strip():
            a, d, name = part.split("\t")
            area = next((x for x in ("app/", "migrations/", "tests/", "docs/") if name.startswith(x)), "other")
            lines_added[area + "+"] += int(a)
            lines_added[area + "-"] += int(d)


def size(commit, name):
    return len(git("show", f"{commit}:{name}").encode("utf-8"))


def floor(commit):
    row_ = next(line for line in text_at(commit, LEDGER).split("\n") if line.startswith("| Sàn test |"))
    m = re.search(r": (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", row_)
    return tuple(int(x) for x in m.groups())


def items(commit):
    rows_ = [line for line in text_at(commit, LEDGER).split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", line)]
    return len(rows_), dict(Counter(re.search(r"\| (DONE|OPEN|IN_PROGRESS|BLOCKED-OWNER) \|$", line.rstrip()).group(1) for line in rows_))


def sheet(commit, code):
    where = text_at(commit, LEDGER).split("\n")
    start = next(n for n, line in enumerate(where) if line.startswith(f"### {code} · "))
    end = next(n for n in range(start + 1, len(where)) if where[n].startswith(("### ", "## ")))
    return {int(re.match(r"^\| (\d+)\. ", line).group(1)): len(line) for line in where[start:end] if re.match(r"^\| \d+\. ", line)}


def caps(commit):
    """Growth of fields 10 and 11 of the AD-60 sheet per records commit, measured against the parent of that commit."""
    out_ = []
    for h in [c.split()[0] for c in commits]:
        parent = git("rev-parse", "--short", f"{h}~1").strip()
        try:
            before, after = sheet(parent, "AD-60"), sheet(h, "AD-60")
        except StopIteration:
            continue
        if before != after:
            out_.append({"commit": h, "field10": after[10] - before[10], "field11": after[11] - before[11]})
    return out_


count = lambda text: len([line for line in text.split("\n") if re.match(r"^\d+\. ", line)])  # noqa: E731
window_end = datetime.fromtimestamp(rows[-1]["end_ts"]) + timedelta(minutes=10)
own = sys.argv[4]  # the label of the run that writes this review: its own files are not part of the window


def labels_of(name):
    return re.sub(r"^((?:AD|XD)-\d+[a-z]?).*", r"\1", name)


logs = [p for p in (W / "logs").iterdir() if window_start <= datetime.fromtimestamp(p.stat().st_mtime) <= window_end and p.is_file() and labels_of(p.name) != own]
labels = Counter(labels_of(p.name) for p in logs)
attempts = {label: Counter() for label in labels}
for p in logs:
    for word in ("dry", "sqlite", "lab", "journey", "attempt", "spotcheck", "check", "default", "mutat", "write"):
        if word in p.name.lower():
            attempts[labels_of(p.name)][word] += 1
scripts = sorted(p.name for p in (W / "tmp").iterdir() if re.match(r"^r(99|10[0-6])(_|\.py$)", p.name) and p.suffix == ".py")
scripts_per_run = dict(Counter(re.match(r"^r(\d+)", name).group(1) for name in scripts))
model_files = {}
for lab in labels:
    vals = {}
    for kind in ("before", "after"):
        path = W / "logs" / f"{lab}-model-{kind}.txt"
        found = re.search(r"model calls after: (\d+)", path.read_text(encoding="utf-8")) if path.exists() else None
        vals[kind] = int(found.group(1)) if found else None
    model_files[lab] = vals
sheets = {"base": sheet(base, "AD-60"), "head": sheet("HEAD", "AD-60")}
facts = {"review_number": int(last.group(6)) + 1, "previous_review": {"run_time": last.group(0), "number": int(last.group(6))},
         "rows": [{k: v for k, v in r.items() if not k.endswith("_ts") and k != "result"} for r in rows], "gaps_minutes": gaps,
         "rows_stating_no_model": sum(bool(re.search(r"không gọi mô hình|0 lần gọi mô hình", r["result"].lower())) for r in rows),
         "model_after_zero": sum(v["after"] == 0 for v in model_files.values()), "model_labels": len(model_files), "log_word_totals": {w: sum(v[w] for v in attempts.values()) for w in ("journey", "dry", "lab", "mutat", "default", "sqlite", "write")},
         "previous_window": previous, "stall": stall, "model_files": model_files,
         "minutes_total": sum(r["minutes"] for r in rows), "minutes_longest": max(r["minutes"] for r in rows), "minutes_shortest": min(r["minutes"] for r in rows),
         "longest_run_start": max(rows, key=lambda r: r["minutes"])["start"], "over20": sum(r["minutes"] > 20 for r in rows), "over30": sum(r["minutes"] > 30 for r in rows),
         "over60": sum(r["minutes"] > 60 for r in rows), "mean": round(sum(r["minutes"] for r in rows) / len(rows)), "mean_without_longest": round((sum(r["minutes"] for r in rows) - max(r["minutes"] for r in rows)) / (len(rows) - 1)),
         "productive_runs": sum(not r["failed"] for r in rows), "failed_runs": sum(r["failed"] for r in rows), "model_calls_in_rows": sum(r["model_called"] for r in rows),
         "first_start": rows[0]["day"] + " " + rows[0]["start"], "last_end": rows[-1]["day"] + " " + rows[-1]["end"], "base": base, "rec99": rec99, "commits_since": len(commits),
         "commit_kinds": dict(kinds), "commit_log": commits, "lines_by_area": dict(lines_added), "files_by_area": dict(files_by_area),
         "ledger_chars": [size(base, LEDGER), size("HEAD", LEDGER)], "archive_chars": [size(base, ARCHIVE), size("HEAD", ARCHIVE)],
         "lessons": [count(text_at(base, LESSONS)), count(text_at("HEAD", LESSONS))], "floor": [floor(base), floor("HEAD")], "items": [items(base), items("HEAD")],
         "sheet_AD60": sheets, "sheet_grown": {n: sheets["head"][n] - sheets["base"][n] for n in sheets["head"]}, "caps": caps(base),
         "log_files": len(logs), "log_labels": dict(labels), "log_words": {k: dict(v) for k, v in attempts.items()}, "new_scripts": len(scripts), "scripts_per_run": scripts_per_run, "script_names": scripts}
out.write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
print(json.dumps({k: v for k, v in facts.items() if k not in ("rows", "script_names", "commit_log", "log_words", "model_files", "stall", "previous_window")}, ensure_ascii=False, default=str))
for r in rows:
    print(f"{r['day']} {r['start']}-{r['end']} {r['item']} {r['minutes']} min failed={r['failed']} review={r['review']} | {r['result_head'][:100]}")
print("gaps:", gaps)
for line in commits:
    print("commit", line[:140])
print("log words:", json.dumps(facts["log_words"], ensure_ascii=False))
print("previous window:", json.dumps({k: v for k, v in previous.items() if k != "per_run"}), previous["per_run"])
print("stall:", stall)
print("model files:", model_files)
print("scripts per run:", scripts_per_run)
