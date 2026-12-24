"""Run 98, read-only: facts for review 8 #12 (runs 91..97) and the third 32-run review (runs 66..97): time per run from the
journal rows of archive part A, Git output per commit, model calls, and phrases that repeat in the journal.
Usage: r98_review_facts.py <repo> <W> <out>"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
L = archive.split("\n")
t = next(n for n, line in enumerate(L) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
rows = []
for line in L[t + 2:]:
    if not line.startswith("| 20"):
        break
    m = re.match(r"\| (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d) \| ([^|]+) \| (.*) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|", line)
    if not m:
        rows.append(None)
        continue
    day, start, end, item, result, commit, test, nxt = m.groups()
    a = datetime.strptime(f"{day} {start}", "%Y-%m-%d %H:%M")
    b = datetime.strptime(f"{day} {end}", "%Y-%m-%d %H:%M")
    rows.append({"day": day, "start": start, "end": end, "item": item.strip(), "minutes": (b - a).seconds // 60, "result": result, "commit": commit.strip(),
                 "test": test.strip(), "next": nxt.strip()})
res = [f"journal rows parsed: {sum(r is not None for r in rows)} of {len(rows)} (top row = run 97)"]
top = 97


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


for name, first, last in (("REVENUE-8 WINDOW: review 8 #11 opened run 90; the 7 productive runs after it are 91..97", 91, 97),
                          ("REVIEW-32 WINDOW: rà 32 #2 opened run 65; the 31 productive runs after it are 66..97", 66, 97)):
    win = [(top - i, r) for i, r in enumerate(rows) if r and first <= top - i <= last]
    res.append(f"== {name}: {len(win)} journal rows")
    minutes = [r["minutes"] for _, r in win]
    res.append(f"   minutes with the lock: total {sum(minutes)} ({sum(minutes) / 60:.1f} h) | mean {sum(minutes) / len(minutes):.0f} | min {min(minutes)} | max {max(minutes)} | over 60: {[n for n, r in win if r['minutes'] > 60]}")
    items = Counter(r["item"] for _, r in win)
    res.append("   items: " + ", ".join(f"{k} x{v}" for k, v in items.most_common()))
    for n, r in reversed(win):
        res.append(f"   run {n}: {r['day'][5:]} {r['start']}-{r['end']} {r['minutes']:>3} min | {r['item']} | {r['commit'][:70]} | {r['result'][:150]}")
    text = " ".join(r["result"] + " " + r["test"] for _, r in win)
    phrases = {
        "product defect (lỗi sản phẩm / do sản phẩm / mã còn thiếu)": r"lỗi sản phẩm|lỗi của sản phẩm|do sản phẩm|mã còn thiếu|lab bắt một lỗi",
        "red because of the test (vì phép thử / lỗi phép thử)": r"vì phép thử|ở phía phép thử|lỗi câu lệnh SQL thô|vì lỗi phép thử",
        "second fingerprint / second migrate": r"fingerprint lần hai|ghi fingerprint lần hai|migrate lần hai|migrate thứ hai|lần migrate thứ hai",
        "mutation survived first / rerun": r"sống sót|đột biến còn lại|chạy lại đột biến|mutate_b",
        "stale ledger rows fixed in the run (sửa lại / lỗi thời / đặt lại)": r"sửa lại|lỗi thời|đặt lại ở dòng|bổ sung ở lượt",
        "closing script dry runs repeated": r"[a-z]-dry|dry run|chạy thử",
        "raw SQL test": r"SQL thô",
        "alias/name clash": r"xung đột|trùng tên",
    }
    for label, pattern in phrases.items():
        hits = [n for n, r in reversed(win) if re.search(pattern, r["result"] + " " + r["test"], re.I)]
        res.append(f"   phrase [{label}]: {len(hits)} runs {hits}")
res.append("== MODEL CALLS recorded by the model-after files (newest first)")
calls = []
for path in sorted((W / "logs").glob("*-model-after.txt"), key=lambda p: p.stat().st_mtime, reverse=True)[:40]:
    txt = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"model calls after: (\d+)", txt)
    tm = re.search(r"measured at (\d\d:\d\d:\d\d)", txt)
    calls.append((path.name.replace("-model-after.txt", ""), m.group(1) if m else "?", datetime.fromtimestamp(path.stat().st_mtime).strftime("%d %H:%M"), tm.group(1) if tm else "?"))
res.append("   " + " | ".join(f"{a}: {b}" for a, b, _, _ in calls))
res.append("   files with a non-zero count: " + str([c for c in calls if c[1] not in ("0", "?")]))
res.append("== GIT: commits of the two windows (newest first)")
log = git("log", "--format=%x1f%h%x1f%ad%x1f%s", "--date=format:%Y-%m-%d %H:%M").split("\x1f")
commits = [c for c in (log[i:i + 3] for i in range(1, len(log), 3)) if len(c) == 3]
res.append(f"   commits since 2026-12-13 08:00 (after rà 32 #2): {sum(1 for c in commits if c[1] >= '2026-12-13 08:30')} | since 2026-12-14 09:50 (after review 8 #11): {sum(1 for c in commits if c[1] >= '2026-12-14 09:51')}")
stat = subprocess.run(["git", "-C", str(repo), "log", "--since=2026-12-13 08:30", "--format=", "--numstat"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip().split("\n")
by = Counter()
for line in stat:
    if not line.strip():
        continue
    a, d, path = line.split("\t")
    kind = "tests" if path.startswith("tests/") else "app code" if path.startswith("app/static") is False and path.startswith("app/") else "static" if path.startswith("app/static") else "migrations" if path.startswith("migrations/") else "ledger docs" if path.startswith("docs/AMC-AUTO-DEV") else "other docs" if path.startswith("docs/") else "other"
    by[kind] += int(a) if a.isdigit() else 0
res.append("   lines added since 2026-12-13 08:30 by area: " + ", ".join(f"{k} {v}" for k, v in by.most_common()))
stat2 = subprocess.run(["git", "-C", str(repo), "log", "--since=2026-12-14 09:51", "--format=", "--numstat"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip().split("\n")
by2 = Counter()
for line in stat2:
    if not line.strip():
        continue
    a, d, path = line.split("\t")
    kind = "tests" if path.startswith("tests/") else "app code" if path.startswith("app/") and not path.startswith("app/static") else "static" if path.startswith("app/static") else "migrations" if path.startswith("migrations/") else "ledger docs" if path.startswith("docs/AMC-AUTO-DEV") else "other"
    by2[kind] += int(a) if a.isdigit() else 0
res.append("   lines added since 2026-12-14 09:51 by area: " + ", ".join(f"{k} {v}" for k, v in by2.most_common()))
res.append("== LEDGER SIZE")
led = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
res.append(f"   ledger chars {len(led)} | archive chars {len(archive)} | lessons chars {len((repo / 'docs' / 'AMC-AUTO-DEV-LESSONS.md').read_text(encoding='utf-8'))}")
res.append("== TEST FILES: functions per file of the two windows' modules (tests/ changed since 2026-12-13 08:30)")
names = subprocess.run(["git", "-C", str(repo), "log", "--since=2026-12-13 08:30", "--format=", "--name-only"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.split("\n")
for name in sorted({n for n in names if n.startswith("tests/test_")}):
    src = (repo / name).read_text(encoding="utf-8")
    res.append(f"   {name}: {len(re.findall(r'(?m)^def test_', src))} test functions, {src.count('skipif') + src.count('pytest.skip')} skip markers, {len(src.splitlines())} lines")
for name in sorted({n for n in names if n.startswith("tests/browser_")}):
    res.append(f"   {name}: {len(re.findall(r'(?m)^def test_', (repo / name).read_text(encoding='utf-8')))} journey functions (not in the default suite)")
res.append("== ROUTES added since 2026-12-13 08:30 (lines starting with @router. in app files changed)")
for name in sorted({n for n in names if n.startswith("app/") and n.endswith(".py") and not n.startswith("app/static")}):
    src = (repo / name).read_text(encoding="utf-8")
    res.append(f"   {name}: {len(re.findall(r'(?m)^@router\.', src))} routes, {len(re.findall(r'(?m)^class \w+\(BaseModel\)', src))} body models, {len(src.splitlines())} lines")
for name in sorted({n for n in names if n.startswith("migrations/") and n.endswith(".sql")}):
    src = (repo / name).read_text(encoding="utf-8")
    res.append(f"   {name}: {len(re.findall(r'(?m)^CREATE TABLE ', src))} tables, {len(re.findall(r'(?m)^CREATE POLICY ', src))} policies, {len(re.findall(r'(?m)^CREATE (?:OR REPLACE )?FUNCTION ', src))} functions")
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "lines")
