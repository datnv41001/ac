"""Run 123, read-only: the facts of management review 15, all by script — the eight journal rows of the window (review 14 was
written at the head of run 115, so the window is runs 115..122): lock minutes from the journal rows, the gaps between the runs,
the commits named in the rows, Git from the parent of the first commit of run 115 to HEAD (commits, files, code against docs),
the size of the ledger, the archive and the lessons at both ends, the counters at both ends, the default floors measured in the
window, the tally lines folded, the log files, journey logs, rehearsal drivers and clone directories, the evidence files and the
spot-check results of the window, the erratum rows of the window. Numbers are printed and written as JSON; the review text is
filled from the JSON by r123_review_text.py, so none is typed by hand.
Usage: r123_review_facts.py <repo> <W> <out json>"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
LEDGER, ARCHIVE, LESSONS = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"
WINDOW = list(range(115, 123))
LABELS = ["AD-59" + chr(ord("a") + n - 115) for n in WINDOW]  # run 115 = AD-59a … run 122 = AD-59h
assert LABELS[-1] == "AD-59h"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def text_at(commit, name):
    return git("show", f"{commit}:{name}").replace("\r\n", "\n")


facts = {"window": WINDOW, "labels": LABELS}

# --- the review this window follows: number and time from the «Lịch» row at HEAD; the review 8 of this run ----------------
lich = next(line for line in text_at("HEAD", LEDGER).split("\n") if line.startswith("| Lịch |"))
last = re.search(r"review 8 gần nhất ở đầu lượt (\d\d):(\d\d) ngày (\d\d)/(\d\d)/(\d{4}) \(lần thứ (\d+)\)", lich)
nxt = re.search(r"lần thứ (\d+) mở ở đầu lượt (\d+)", lich)
assert last and nxt, lich[:400]
facts["review_before"] = {"no": int(last.group(6)), "at": f"{last.group(1)}:{last.group(2)} ngày {last.group(3)}/{last.group(4)}/{last.group(5)}"}
facts["review_next"] = {"no": int(nxt.group(1)), "run": int(nxt.group(2))}
assert facts["review_before"]["no"] == 14 and facts["review_next"] == {"no": 15, "run": 123}, (facts["review_before"], facts["review_next"])
review_text = re.search(r"Review quản trị sau tám lượt có tiến triển \(lần thứ 14\) · viết lúc (\d\d:\d\d) ngày (\d\d)/\d\d/(\d{4}) ở đầu lượt (\d+)", text_at("HEAD", ARCHIVE))
assert review_text and review_text.group(4) == "115", review_text
facts["review_before"]["written_at"] = f"{review_text.group(1)} ngày {review_text.group(2)}/12/{review_text.group(3)} ở đầu lượt {review_text.group(4)}"

# --- the journal rows of the window ----------------------------------------------------------------------------------------------------------
A = text_at("HEAD", ARCHIVE).split("\n")
ROW = re.compile(r"^\| (2026-12-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ([^|]+?) \| (.*?) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|$")


def span(m):
    day = int(m.group(1)[-2:])
    st = datetime(2026, 12, day, int(m.group(2)), int(m.group(3)))
    en = st.replace(hour=int(m.group(4)), minute=int(m.group(5)))
    if en < st:
        en += timedelta(days=1)
    return st, en


rows = []
for n, line in enumerate(A, 1):
    m = ROW.match(line)
    if m and line.count(" | ") == 5:
        rows.append((n, line, m))
runs = rows[:8][::-1]  # the journal is newest first: oldest (run 115) first here
assert len(runs) == 8 and "review quản trị lần thứ 14" in runs[0][1].lower(), [r[1][:60] for r in runs]
assert "| AD-60 |" not in runs[-1][1] and "AD-59h" in runs[-1][1]
details, prev_end, gaps, total = [], None, [], 0
for (n, line, m), run, label in zip(runs, WINDOW, LABELS):
    st, en = span(m)
    minutes = int((en - st).total_seconds() // 60)
    total += minutes
    gap = None if prev_end is None else int((st - prev_end).total_seconds() // 60)
    if gap is not None:
        gaps.append(gap)
    prev_end = en
    body = m.group(6)
    details.append({
        "run": run, "label": label, "archive_line": n, "date": m.group(1), "start": m.group(2) + ":" + m.group(3), "end": m.group(4) + ":" + m.group(5),
        "minutes": minutes, "gap_before_min": gap, "item": m.group(5).strip(), "no_model": "không gọi mô hình" in line,
        "commits": sorted(set(re.findall(r"`([0-9a-f]{7})`", m.group(7) + " " + m.group(6)))),
        "result_head": m.group(6)[:160], "next_head": m.group(9)[:120],
    })
assert [d["run"] for d in details] == WINDOW
facts["rows_naming_their_label"] = [run for (_, line, _), run, label in zip(runs, WINDOW, LABELS) if label in line]
facts["logs_naming_each_label"] = {label: sum(1 for n in sorted(p.name for p in (W / "logs").iterdir() if p.is_file()) if n.startswith(label + "-")) for label in LABELS}
facts["runs"] = details
facts["lock_total_min"] = total
facts["lock_avg_min"] = round(total / 8, 1)
facts["lock_max_min"] = max(d["minutes"] for d in details)
facts["lock_max_runs"] = [d["run"] for d in details if d["minutes"] == facts["lock_max_min"]]
facts["lock_min_min"] = min(d["minutes"] for d in details)
facts["lock_min_runs"] = [d["run"] for d in details if d["minutes"] == facts["lock_min_min"]]
facts["gaps_min"] = gaps
facts["model_calls_named_zero"] = sum(1 for d in details if d["no_model"])
errata = [n for (n, line, m) in rows[8:16] if "đính chính" in m.group(5) or "đính chính" in line[:120]]
facts["erratum_rows_near_window"] = len(errata)

# --- Git: from the parent of the first commit of run 115 to HEAD -------------------------------------------------------------------------
first = git("log", "--reverse", "--format=%h", "--grep=^AD-59 run 115", "HEAD").split("\n")[0]
assert re.fullmatch(r"[0-9a-f]{7,}", first), first
base = git("rev-parse", first + "^").strip()
facts["base"] = git("rev-parse", "--short", base).strip()
log = [l for l in git("log", "--format=%h %ci %s", f"{base}..HEAD").split("\n") if l]
facts["commits_in_window"] = len(log)
facts["commit_subjects"] = [l[:150] for l in log]


def shortstat(*paths):
    s = git("diff", "--shortstat", f"{base}..HEAD", "--", *paths).strip()
    m = re.search(r"(\d+) files? changed(?:, (\d+) insertions?\(\+\))?(?:, (\d+) deletions?\(-\))?", s)
    return {"files": int(m.group(1)), "insertions": int(m.group(2) or 0), "deletions": int(m.group(3) or 0)} if m else {"files": 0, "insertions": 0, "deletions": 0}


facts["diff_all"] = shortstat()
facts["diff_code"] = shortstat("app", "migrations", "tests", "scripts")
facts["diff_docs"] = shortstat("docs")
facts["commits_code"] = sum(1 for l in log if " records:" not in l and " sheet:" not in l and "run 1" not in l.split(" ")[3][:3])
facts["commits_records"] = sum(1 for l in log if " records:" in l)
facts["commits_sheet"] = sum(1 for l in log if " sheet:" in l)

# --- sizes and counters at both ends -------------------------------------------------------------------------------------------------------
for name, doc in (("ledger", LEDGER), ("archive", ARCHIVE)):
    for rev in (base, "HEAD"):
        t = text_at(rev, doc)
        facts[f"{name}_{'base' if rev == base else 'head'}"] = {"chars": len(t), "bytes": len(t.encode("utf-8")), "lines": t.count("\n")}
    facts[f"{name}_growth_chars"] = facts[f"{name}_head"]["chars"] - facts[f"{name}_base"]["chars"]
lessons_rows = lambda rev: sum(1 for l in text_at(rev, LESSONS).split("\n") if re.match(r"^\d+\. ", l))
facts["lessons_base"], facts["lessons_head"] = lessons_rows(base), lessons_rows("HEAD")


def counters(rev):
    led = text_at(rev, LEDGER).split("\n")
    out = {}
    for line in led:
        m = re.match(r"^\| (Lượt đã lấy khóa, tính dồn|Trong đó có tiến triển|Lượt có khóa mà không ra kết quả kiểm chứng|Lượt BUSY hoặc BLOCKED: không có khóa|Lượt có tiến triển từ review 8 gần nhất|Lượt có tiến triển từ lần rà 32 gần nhất) \| (\d+) \|", line)
        if m:
            out[m.group(1)] = int(m.group(2))
    sec7 = lambda rev: [l for l in text_at(rev, LEDGER).split("\n")]
    return out


facts["counters_base"], facts["counters_head"] = counters(base), counters("HEAD")
facts["counters_base_keys"] = sorted(facts["counters_base"])


def items(rev):
    lines = text_at(rev, LEDGER).split("\n")
    start, end = lines.index("## 7. Hạng mục"), lines.index("## 8. Phiếu hạng mục đang làm")
    from collections import Counter
    c = Counter()
    for l in lines[start:end]:
        m = re.match(r"^\| (AD-\d+) \|.*\| (DONE|IN_PROGRESS|OPEN|BLOCKED[A-Z-]*) \|$", l)
        if m:
            c[m.group(2)] += 1
    return dict(c)


facts["items_base"], facts["items_head"] = items(base), items("HEAD")

# --- default floors measured inside the window (part D) -------------------------------------------------------------------------------------
floors = []
for l in A:
    m = re.match(r"^\| Bộ mặc định trên SQLite, cây sạch `([0-9a-f]{7})` \(.*?\), xong lúc (\d\d:\d\d) ngày (\d\d)/\d\d/\d{4} \| (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", l)
    if m:
        floors.append({"commit": m.group(1), "at": f"{m.group(2)} ngày {m.group(3)}/12", "collected": int(m.group(4)), "passed": int(m.group(5)), "skipped": int(m.group(6)), "subtests": int(m.group(7)), "seconds": m.group(8)})
facts["floors_newest_first"] = floors[:5]
in_window = [f for f in floors[:5] if f["at"].endswith("16/12") or f["at"].endswith("17/12")]
facts["floors_in_window"] = len(in_window)
facts["floor_window_last"] = floors[0]
facts["floor_before_window"] = next(f for f in floors if not (f["at"].endswith("16/12") or f["at"].endswith("17/12")))

# --- logs, journeys, rehearsals, clones, evidence -----------------------------------------------------------------------------------------
logs = sorted(p.name for p in (W / "logs").iterdir() if p.is_file())
facts["log_files_window"] = sum(1 for n in logs if any(n.startswith(label + "-") for label in LABELS))
facts["journey_logs_window"] = sum(1 for n in logs if any(n.startswith(label + "-") for label in LABELS) and "journey" in n)
tmp_names = sorted(p.name for p in (W / "tmp").iterdir())
facts["rehearsal_drivers_window"] = sum(1 for n in tmp_names if re.match(r"^r(11[5-9]|12[0-2])m?-reh", n) and n.endswith((".out", ".log", ".txt")))
facts["clone_dirs_tmp"] = sum(1 for n in tmp_names if re.match(r"^r\d+-(records-)?clone", n))
facts["clone_dirs_window"] = sum(1 for n in tmp_names if re.match(r"^r(11[5-9]|12[0-2])-(records-)?clone", n))
ev = W / "evidence" / "AD-59"
facts["evidence_files_ad59"] = sum(1 for p in ev.iterdir() if p.is_file()) if ev.exists() else 0
spot = {}
for run in WINDOW:
    p = ev / f"spotcheck-{run}.txt"
    if p.exists():
        m = re.search(r"RESULT: spot check (\d+) ok, (\d+) red", p.read_text(encoding="utf-8", errors="replace"))
        spot[run] = f"{m.group(1)} ok, {m.group(2)} red" if m else "no RESULT line"
    else:
        spot[run] = "file absent"
facts["spotcheck_window"] = spot
tally = [l for l in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").split("\n") if l.strip()]
folded = int((W / "logs" / "run-tally.folded").read_text().strip()) if (W / "logs" / "run-tally.folded").exists() else None
facts["tally_lines_total"], facts["tally_folded"] = len(tally), folded
facts["tally_unfolded_now"] = (len(tally) - folded) if folded is not None else None
facts["lockless_in_window"] = facts["counters_head"].get("Lượt BUSY hoặc BLOCKED: không có khóa", 0) - facts["counters_base"].get("Lượt BUSY hoặc BLOCKED: không có khóa", 0)

out.write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
r = facts["runs"]
print("window", WINDOW[0], "..", WINDOW[-1], "| review before:", facts["review_before"], "| next:", facts["review_next"])
for d in r:
    print(f"run {d['run']} {d['label']} | {d['date']} {d['start']}-{d['end']} | lock {d['minutes']} min | gap before {d['gap_before_min']} | commits {d['commits']}")
print("lock total", facts["lock_total_min"], "min | avg", facts["lock_avg_min"], "| max", facts["lock_max_min"], facts["lock_max_runs"], "| min", facts["lock_min_min"], facts["lock_min_runs"])
print("gaps", gaps)
print("rows saying no model call:", facts["model_calls_named_zero"], "of 8")
print("git", facts["base"], "..HEAD | commits", facts["commits_in_window"], "(records", facts["commits_records"], "sheet", facts["commits_sheet"], ") | all", facts["diff_all"], "| code", facts["diff_code"], "| docs", facts["diff_docs"])
print("ledger", facts["ledger_base"], "->", facts["ledger_head"], "| archive", facts["archive_base"], "->", facts["archive_head"])
print("lessons", facts["lessons_base"], "->", facts["lessons_head"])
print("counters base", facts["counters_base"])
print("counters head", facts["counters_head"])
print("items base", facts["items_base"], "| head", facts["items_head"])
print("floors newest first", floors[:5])
print("floor before window", facts["floor_before_window"])
print("logs of the window", facts["log_files_window"], "| journey logs", facts["journey_logs_window"], "| rehearsal drivers", facts["rehearsal_drivers_window"], "| clone dirs", facts["clone_dirs_tmp"], "(window", facts["clone_dirs_window"], ")")
print("evidence AD-59 files", facts["evidence_files_ad59"], "| spot checks", spot)
print("tally lines", facts["tally_lines_total"], "folded", folded, "| lockless added in window", facts["lockless_in_window"])
print("erratum rows right under the window rows:", facts["erratum_rows_near_window"])
