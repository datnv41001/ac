"""Run 115, read-only: the facts of management review 14, all by script — the journal rows of the window (review 13 was written at the
head of run 107, so the window is runs 107..114): lock minutes from the journal, hold minutes from the masked lock copies and the
release logs, failed runs; Git from the records commit of run 106 (the commit before the window) to HEAD; the size of the ledger and
the archive at both ends; the default floor at both ends and the full PostgreSQL measurement of run 113; the log files and the helper
scripts of the window; the sheet of AD-60 in the ledger at the base and in the archive part E at HEAD; the items at both ends; the
gaps between the runs; the erratum row and the malformed row of the journal; the defects of the journal, decision and measurement
tables against their headers; the stall recorded at the closing of run 114; the window of review 13 (runs 99..106) recomputed the
same way and compared with the numbers its text states. Numbers are printed and written as JSON; none is typed by hand except the
anchor numbers the previous facts script also had (the base run 106, the review numbers 12 and 13, the letters of the lock labels).
Usage: r115_review_facts.py <repo> <W> <out json> <own label>"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
own = sys.argv[4]  # the label of the run that writes this review: its own files are not part of the window
LEDGER, ARCHIVE, LESSONS = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"
EVID = W / "evidence" / "AD-60"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def text_at(commit, name):
    return git("show", f"{commit}:{name}").replace("\r\n", "\n")


# --- the review this window follows: its number and time are read from the «Lịch» row of the ledger at HEAD ---------------------------
lich = next(line for line in text_at("HEAD", LEDGER).split("\n") if line.startswith("| Lịch |"))
last = re.search(r"review 8 gần nhất ở đầu lượt (\d\d):(\d\d) ngày (\d\d)/(\d\d)/(\d{4}) \(lần thứ (\d+)\)", lich)
assert last, lich[:300]
prev_no = int(last.group(6))
A = text_at("HEAD", ARCHIVE).split("\n")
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


window_start = None  # the window opens with the run whose journal row names the previous review
for line in A:
    s = span(line)
    if s and f"Review quản trị lần thứ {prev_no}" in s[2]:
        window_start = s[0]
        break
assert window_start, "no journal row names the previous review"

rows, erratum = [], None
for n, line in enumerate(A):
    m = ROW.match(line)
    if not m:
        continue
    st = datetime(2026, 12, int(m.group(1)[-2:]), int(m.group(2)), int(m.group(3)))
    en = st.replace(hour=int(m.group(4)), minute=int(m.group(5)))
    if en < st:
        en += timedelta(days=1)
    if st < window_start:
        continue
    cells = line.count(" | ") + 1
    entry = {"line": n + 1, "day": m.group(1), "start": f"{m.group(2)}:{m.group(3)}", "end": f"{m.group(4)}:{m.group(5)}", "item": m.group(6).strip(),
             "minutes": int((en - st).total_seconds() // 60), "start_ts": st.timestamp(), "end_ts": en.timestamp(),
             "failed": m.group(7).startswith("Lượt có khóa mà không ra kết quả"), "result_head": m.group(7)[:160], "commit_cell": m.group(8).strip()[:80],
             "cells": cells, "result": m.group(7), "model_called": "gọi mô hình" in m.group(7) and "không gọi mô hình" not in m.group(7),
             "review": bool(re.search(r"[Rr]eview quản trị", m.group(7)))}
    if "đính chính" in entry["item"]:  # an erratum row placed under a journal row: not a run of the window
        assert erratum is None, entry
        erratum = {"line": entry["line"], "cells": cells, "item": entry["item"]}
        continue
    rows.append(entry)
rows.sort(key=lambda r: r["start_ts"])
assert len(rows) == 8, [(r["day"], r["start"], r["item"]) for r in rows]
assert erratum is not None and erratum["cells"] == 6, erratum
base_run = 106  # the window follows run 106; its records commit is the base below (the previous facts script was anchored on run 99 this way)
for i, r in enumerate(rows):
    r["run"] = base_run + 1 + i
assert sum(r["review"] for r in rows) == 1 and rows[0]["review"], [(r["start"], r["review"]) for r in rows]
malformed = [r["run"] for r in rows if r["cells"] != 6]
assert all(not r["failed"] for r in rows), [r["run"] for r in rows if r["failed"]]  # no failed run inside the window
gaps = [int((rows[i + 1]["start_ts"] - rows[i]["end_ts"]) // 60) for i in range(len(rows) - 1)]
# --- the window of the previous review, measured the same way: from the row that wrote review 12 to the row that wrote review 13 ------
first = [span(line) for line in A if span(line) and f"Review quản trị lần thứ {prev_no - 1}" in span(line)[2]]
assert len(first) == 1 and first[0][0] < window_start, (len(first), first and first[0][0], window_start)
between = sorted(s for s in (span(line) for line in A) if s and first[0][0] < s[0] < window_start)
pw = [int((first[0][1] - first[0][0]).total_seconds() // 60)] + [int((en - st).total_seconds() // 60) for st, en, result in between if not result.startswith("Lượt có khóa mà không ra kết quả")]
failed_inside = sum(result.startswith("Lượt có khóa mà không ra kết quả") for st, en, result in between)
assert len(pw) == 8 and failed_inside == 0, (pw, failed_inside)  # runs 99..106: no failed run and no run without the lock between them
prev = {"first_start": first[0][0].strftime("%d/%m %H:%M"), "runs": len(pw), "minutes": sum(pw), "mean": round(sum(pw) / len(pw)), "longest": max(pw),
        "shortest": min(pw), "over60": sum(x > 60 for x in pw), "over30": sum(x > 30 for x in pw), "over20": sum(x > 20 for x in pw),
        "mean_without_longest": round((sum(pw) - max(pw)) / (len(pw) - 1)), "failed_inside": failed_inside, "per_run": pw}
stated_at = next(n for n, line in enumerate(A) if line.startswith(f"**Review quản trị sau tám lượt có tiến triển (lần thứ {prev_no})"))
stated_block = []
for line in A[stated_at + 1:]:
    if line.startswith("**Review quản trị"):
        break
    stated_block.append(line)
tg = next(line for line in stated_block if line.startswith("2. **Thời gian.**"))
stated = {"minutes_total": int(re.search(r"giữ khóa (\d+) phút", tg).group(1)), "mean": int(re.search(r"trung bình (\d+)", tg).group(1)),
          "minutes_longest": int(re.search(r"dài nhất (\d+)", tg).group(1)), "minutes_shortest": int(re.search(r"ngắn nhất (\d+)", tg).group(1)),
          "over20": int(re.search(r"(\d+) lượt trên 20 phút", tg).group(1)), "over30": int(re.search(r"(\d+) trên 30", tg).group(1)),
          "over60": int(re.search(r"(\d+) quá 60", tg).group(1)),
          "mean_without_longest": int(re.search(r"Bỏ lượt treo, bảy lượt còn lại trung bình (\d+) phút", tg).group(1))}
recomputed = {"minutes_total": prev["minutes"], "mean": prev["mean"], "minutes_longest": prev["longest"], "minutes_shortest": prev["shortest"],
              "over20": prev["over20"], "over30": prev["over30"], "over60": prev["over60"], "mean_without_longest": prev["mean_without_longest"]}
prev["review13_stated"] = stated
prev["recomputed"] = recomputed
prev["matches"] = {k: recomputed[k] == stated[k] for k in stated}
stall = [r["result"][max(0, mm.start() - 160):mm.end() + 220] for r in rows if "treo" in r["result"] for mm in re.finditer("treo", r["result"])]
# --- Git: from the records commit of run 106 (the commit before the window) to HEAD ---------------------------------------------------
head_short = git("rev-parse", "--short", "HEAD").strip()
assert head_short == "33e1031", head_short  # the closing records commit of run 114
base = git("log", "--format=%h", "-1", "--grep", f"^AD-60 run {base_run} records").strip()
assert base, "no records commit of the run before the window"
records_commits = {}
for r in range(base_run + 1, base_run + 9):
    h = git("log", "--format=%h", "-1", "--grep", f"^AD-60 run {r} records").strip()
    assert h, r
    records_commits[str(r)] = h
assert records_commits[str(base_run + 8)] == head_short  # the head is the records commit of run 114
assert git("rev-parse", "--short", f"{records_commits[str(base_run + 1)]}~1").strip() == base  # the window opens right after run 106's records
commits = [line for line in git("log", "--reverse", "--format=%h %ad %s", "--date=format:%m-%d %H:%M", f"{base}..HEAD").split("\n") if line]
commit_times = {}
for line in git("log", "--reverse", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S", f"{base}..HEAD").split("\n"):
    if line:
        h, d, t, subj = line.split(" ", 3)
        commit_times[h] = (datetime.strptime(f"{d} {t}", "%Y-%m-%d %H:%M:%S"), subj)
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
# --- the lock labels of the window runs, their hold minutes, and the proof that every run of the window held the lock -----------------
RUN_LABELS = ["AD-60" + chr(ord("n") + i) for i in range(8)]  # AD-60n (run 107) .. AD-60u (run 114), one letter per locked attempt of AD-60
holds, lock_start, release_dt = {}, {}, {}
for lab in RUN_LABELS:
    lock_txt = (W / "logs" / f"{lab}-lock.txt").read_text(encoding="utf-8")
    m = re.search(r"started=(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)", lock_txt)
    assert m, lab
    st = datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S")
    rel_txt = (W / "logs" / f"{lab}-release.log").read_text(encoding="utf-8")
    m2 = re.search(r"nhả khóa lúc (\d\d):(\d\d):(\d\d)", rel_txt)
    assert m2, lab
    en = st.replace(hour=int(m2.group(1)), minute=int(m2.group(2)), second=int(m2.group(3)))
    if en < st:
        en += timedelta(days=1)
    lock_start[lab], release_dt[lab] = st, en
    holds[lab] = {"lock_start": m.group(1), "released": en.strftime("%H:%M:%S"), "hold_minutes": int((en - st).total_seconds() // 60)}
for lab, r in zip(RUN_LABELS, rows):  # each journal row of the window carries the lock its label held
    st = lock_start[lab]
    assert abs((st - datetime.fromtimestamp(r["start_ts"])).total_seconds()) <= 120, (lab, st, r["start"])
    assert lock_start[lab] <= release_dt[lab]
assert all(lock_start[RUN_LABELS[i]] < lock_start[RUN_LABELS[i + 1]] for i in range(7))  # the eight locks in the order of the rows
item_commits = {str(r): [] for r in range(base_run + 1, base_run + 9)}
for h, (t, subj) in commit_times.items():
    if " records" in subj:
        continue
    for lab, r in zip(RUN_LABELS, rows):
        if lock_start[lab] <= t <= release_dt[lab]:
            item_commits[str(r["run"])].append(h)
            break
# --- sizes, floors, items, lessons at the two ends ------------------------------------------------------------------------------------------------------
def size(commit, name):
    return len(git("show", f"{commit}:{name}").encode("utf-8"))


def floor(commit):
    row_ = next(line for line in text_at(commit, LEDGER).split("\n") if line.startswith("| Sàn test |"))
    m = re.search(r": (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", row_)
    return tuple(int(x) for x in m.groups())


def items(commit):
    rows_ = [line for line in text_at(commit, LEDGER).split("\n") if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", line)]
    return len(rows_), dict(Counter(re.search(r"\| (DONE|OPEN|IN_PROGRESS|BLOCKED-OWNER) \|$", line.rstrip()).group(1) for line in rows_))


def sheet_from(lines, code):
    start = next(n for n, line in enumerate(lines) if line.startswith(f"### {code} · "))
    end = next(n for n in range(start + 1, len(lines)) if lines[n].startswith(("### ", "## ")))
    where = next(lines[n] for n in range(start, -1, -1) if lines[n].startswith("## "))
    fields = {int(re.match(r"^\| (\d+)\. ", line).group(1)): len(line) for line in lines[start:end] if re.match(r"^\| \d+\. ", line)}
    return fields, where


def sheet_at(commit, code="AD-60"):
    """The sheet sits in the ledger until the closing moves it into the archive part E: read it where this commit has it."""
    try:
        fields, where = sheet_from(text_at(commit, LEDGER).split("\n"), code)
        return fields, f"{LEDGER} · {where}"
    except StopIteration:
        fields, where = sheet_from(text_at(commit, ARCHIVE).split("\n"), code)
        return fields, f"{ARCHIVE} · {where}"


def caps():
    """Growth of fields 10 and 11 of the AD-60 sheet per commit of the window, measured against the parent of that commit."""
    out_ = []
    for line in commits:
        h = line.split()[0]
        parent = git("rev-parse", "--short", f"{h}~1").strip()
        try:
            before, _ = sheet_at(parent)
            after, _ = sheet_at(h)
        except StopIteration:
            continue
        if before != after:
            out_.append({"commit": h, "field10": after[10] - before[10], "field11": after[11] - before[11]})
    return out_


san = next(line for line in text_at("HEAD", LEDGER).split("\n") if line.startswith("| Sàn test |"))
msan = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", san)
tsan = re.search(r"cây(?: sạch)? `([0-9a-f]+)`", san)
default_suite_floor = {"collected": int(msan.group(1)), "passed": int(msan.group(2)), "skipped": int(msan.group(3)), "subtests": int(msan.group(4)), "tree": tsan.group(1)}
# --- the defects of the journal, decision and measurement tables of the archive at HEAD, against their headers --------------------------
TABLES = {"journal": "| Lượt | Hạng mục |", "decisions": "| Ngày | Việc quyết |", "measurement": "| Bộ test | Kết quả |"}
defect_detail, record_defects = {}, 0
for name, hdr in TABLES.items():
    hn = next(n for n, line in enumerate(A) if line.startswith(hdr))
    hcells = A[hn].count(" | ")
    bad = []
    n = hn + 1
    while n < len(A) and A[n].startswith("|"):
        if not re.match(r"^\|[-| ]+\|$", A[n]) and A[n].count(" | ") != hcells:
            bad.append(n + 1)
        n += 1
    defect_detail[name] = {"header_line": hn + 1, "cells": hcells + 1, "defect_lines": bad}
    record_defects += len(bad)
# --- the stall recorded at the closing of run 114, and the full PostgreSQL measurement of run 113 --------------------------------------
c114 = json.loads((EVID / "closing-facts-114.json").read_text(encoding="utf-8"))
st114 = c114["stall"]
stalls = {"run": c114["run"], "minutes": st114["minutes"], "first_reading": st114["last_write_before"], "second_reading": st114["first_command_after"]}
c113 = json.loads((EVID / "closing-facts-113.json").read_text(encoding="utf-8"))
pg113 = c113["pg"]
measurement_run_113 = {"run": c113["run"], "tree": c113["code"], "collected": pg113["collected"], "passed": pg113["pg_passed"], "failed": pg113["pg_failed"],
                       "new_failures": len(pg113["new"]), "skipped": pg113["pg_skipped"], "seconds_pytest": pg113["pg_seconds"], "seconds_wall": pg113["pg_wall"],
                       "journeys": c113["journeys"], "lab_journeys": {k: c113["lab_journeys"][k] for k in ("jl_passed", "jl_failed", "jl_skipped")}}
# --- the log files and the helper scripts of the window -------------------------------------------------------------------------------------------------
count = lambda text: len([line for line in text.split("\n") if re.match(r"^\d+\. ", line)])  # noqa: E731
window_end = datetime.fromtimestamp(rows[-1]["end_ts"]) + timedelta(minutes=10)


def labels_of(name):
    return re.sub(r"^((?:AD|XD)-\d+[a-z]?).*", r"\1", name)


logs = [p for p in (W / "logs").iterdir() if window_start <= datetime.fromtimestamp(p.stat().st_mtime) <= window_end and p.is_file() and labels_of(p.name) != own]
labels = Counter(labels_of(p.name) for p in logs)
attempts = {label: Counter() for label in labels}
for p in logs:
    for word in ("dry", "sqlite", "lab", "journey", "attempt", "spotcheck", "check", "default", "mutat", "write"):
        if word in p.name.lower():
            attempts[labels_of(p.name)][word] += 1
scripts = sorted(p.name for p in (W / "tmp").iterdir() if re.match(r"^r(10[7-9]|11[0-4])(_|\.py$)", p.name) and p.suffix == ".py")
scripts_per_run = dict(Counter(re.match(r"^r(\d+)", name).group(1) for name in scripts))
model_files = {}
for lab in labels:
    vals = {}
    for kind in ("before", "after"):
        path = W / "logs" / f"{lab}-model-{kind}.txt"
        found = re.search(r"model calls (?:before|after): (\d+)", path.read_text(encoding="utf-8")) if path.exists() else None  # runs n..t print «after» in both files
        vals[kind] = int(found.group(1)) if found else None
    model_files[lab] = vals
sheets = {"base": sheet_at(base)[0], "head": sheet_at("HEAD")[0]}
facts = {"review_number": prev_no + 1, "previous_review": {"run_time": last.group(0), "number": prev_no},
         "rows": [{k: v for k, v in r.items() if not k.endswith("_ts") and k != "result"} for r in rows], "erratum_row": erratum,
         "malformed_rows": malformed, "gaps_minutes": gaps,
         "rows_stating_no_model": sum(bool(re.search(r"không gọi mô hình|0 lần gọi mô hình", r["result"].lower())) for r in rows),
         "model_after_zero": sum(v["after"] == 0 for v in model_files.values()), "model_labels": len(model_files),
         "log_word_totals": {w: sum(v[w] for v in attempts.values()) for w in ("journey", "dry", "lab", "mutat", "default", "sqlite", "write")},
         "previous_window": prev, "stall": stall, "stalls": stalls, "model_files": model_files,
         "minutes_total": sum(r["minutes"] for r in rows), "minutes_longest": max(r["minutes"] for r in rows), "minutes_shortest": min(r["minutes"] for r in rows),
         "longest_run_start": max(rows, key=lambda r: r["minutes"])["start"], "over20": sum(r["minutes"] > 20 for r in rows), "over30": sum(r["minutes"] > 30 for r in rows),
         "over60": sum(r["minutes"] > 60 for r in rows), "mean": round(sum(r["minutes"] for r in rows) / len(rows)),
         "mean_without_longest": round((sum(r["minutes"] for r in rows) - max(r["minutes"] for r in rows)) / (len(rows) - 1)),
         "productive_runs": sum(not r["failed"] for r in rows), "failed_runs": sum(r["failed"] for r in rows), "model_calls_in_rows": sum(r["model_called"] for r in rows),
         "first_start": rows[0]["day"] + " " + rows[0]["start"], "last_end": rows[-1]["day"] + " " + rows[-1]["end"],
         "base": base, "rec106": base, "records_commits": records_commits, "commits_since": len(commits),
         "commit_kinds": dict(kinds), "commit_log": commits, "lines_by_area": dict(lines_added), "files_by_area": dict(files_by_area),
         "ledger_chars": [size(base, LEDGER), size("HEAD", LEDGER)], "archive_chars": [size(base, ARCHIVE), size("HEAD", ARCHIVE)],
         "lessons": [count(text_at(base, LESSONS)), count(text_at("HEAD", LESSONS))], "floor": [floor(base), floor("HEAD")],
         "default_suite_floor": default_suite_floor, "items": [items(base), items("HEAD")],
         "measurement_run_113": measurement_run_113, "runs_with_item_commit": item_commits,
         "sheet_AD60": sheets, "sheet_place": {"base": sheet_at(base)[1], "head": sheet_at("HEAD")[1]},
         "sheet_grown": {n: sheets["head"][n] - sheets["base"][n] for n in sheets["head"]}, "caps": caps(),
         "hold_minutes": {lab: holds[lab]["hold_minutes"] for lab in RUN_LABELS}, "hold_details": holds,
         "record_defects": record_defects, "record_defect_detail": defect_detail,
         "log_files": len(logs), "log_labels": dict(labels), "log_words": {k: dict(v) for k, v in attempts.items()},
         "new_scripts": len(scripts), "scripts_per_run": scripts_per_run, "script_names": scripts}
out.write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
print(json.dumps({k: v for k, v in facts.items() if k not in ("rows", "script_names", "commit_log", "log_words", "model_files", "stall", "previous_window", "hold_details", "measurement_run_113")}, ensure_ascii=False, default=str))
for r in rows:
    print(f"run {r['run']}: {r['day']} {r['start']}-{r['end']} {r['item']} {r['minutes']} min cells={r['cells']} failed={r['failed']} review={r['review']} | {r['result_head'][:90]}")
print("erratum row:", erratum)
print("gaps:", gaps)
print("hold minutes:", json.dumps(facts["hold_minutes"], ensure_ascii=False))
print("item commits:", json.dumps(item_commits))
print("record defects:", record_defects, json.dumps(defect_detail))
for line in commits:
    print("commit", line[:140])
print("log words:", json.dumps(facts["log_words"], ensure_ascii=False))
print("previous window:", json.dumps({k: v for k, v in prev.items() if k != "per_run"}), prev["per_run"])
print("stall from rows:", stall)
print("stalls of run 114:", json.dumps(stalls, ensure_ascii=False))
print("measurement run 113:", json.dumps(measurement_run_113, ensure_ascii=False))
print("model files:", json.dumps(model_files, ensure_ascii=False))
print("scripts per run:", scripts_per_run)
print("sheet place:", json.dumps(facts["sheet_place"], ensure_ascii=False))
