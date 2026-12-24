"""Run 115: verify, by commands of this run that share no code with the facts script, the numbers the review 14 text will use,
and compare each with review14-facts.json. Writes tmp/r115-verify.json. A mismatch stops with a non-zero exit.
Usage: r115_verify.py <repo> <W>"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
RV = json.loads((W / "evidence" / "AD-60" / "review14-facts.json").read_text(encoding="utf-8"))


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


BASE = git("log", "--format=%h", "-1", "--grep=^AD-60 run 106 records").strip()
assert BASE and BASE == RV["base"], (BASE, RV["base"])
led_b, led_h = git("show", f"{BASE}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
arc_h = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
V = {"base": BASE, "head": git("rev-parse", "--short=7", "HEAD").strip()}
# --- 1. journal minutes of the eight lock-holding runs 107..114, mapped by the write time of each run in «Kế tiếp» ------------------
segs = {int(a): b for a, b in re.findall(r"Lượt (\d+) \((\d\d:\d\d)\)", next(l for l in led_h if l.startswith("| Kế tiếp |")))}
ROW = r"^\| (2026-12-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d) \| "


def row_of(run):
    """The one journal row that ends at the write time of the run; the erratum row under run 113's row is not a run."""
    found = [l for l in arc_h if re.match(ROW, l) and re.match(ROW, l).group(4, 5) == tuple(x for x in segs[run].split(":")) and "đính chính dòng ngay dưới đây" not in l[:120]]
    assert len(found) == 1, (run, segs[run], len(found))
    return found[0]


rows = [row_of(r) for r in range(107, 115)]


def minutes(line):
    d, a, b, c, e = re.match(ROW, line).groups()
    m = (int(c) * 60 + int(e)) - (int(a) * 60 + int(b))
    return m + 1440 if m < 0 else m


M = [minutes(l) for l in rows]
assert all(re.match(ROW, l).group(1) == "2026-12-15" for l in rows)
V["minutes"] = M
V["total"], V["longest"], V["shortest"] = sum(M), max(M), min(M)
V["mean"] = round(sum(M) / 8)
V["mean_wo"] = round((sum(M) - max(M)) / 7)
V["over20"], V["over30"], V["over60"] = sum(m > 20 for m in M), sum(m > 30 for m in M), sum(m > 60 for m in M)
V["longest_run"], V["shortest_run"] = 107 + M.index(max(M)), 107 + M.index(min(M))
assert [r["minutes"] for r in RV["rows"]] == M and [r["run"] for r in RV["rows"]] == list(range(107, 115)), ([r["minutes"] for r in RV["rows"]], M)
# --- 2. commits since the base: count and kinds -------------------------------------------------------------------------------------------
subjects = git("log", "--format=%h", f"{BASE}..HEAD").split()
code, docs = [], []
for h in subjects:
    files = [f for f in git("show", "--format=", "--name-only", h).split("\n") if f]
    (code if any(f.startswith(("app/", "migrations/")) for f in files) else docs).append(h)
V["commits"], V["code"], V["docs"] = len(subjects), len(code), len(docs)
assert len(subjects) == RV["commits_since"] and RV["commit_kinds"] == {"code": len(code), "docs": len(docs)}, (len(subjects), code, docs, RV["commit_kinds"])
V["item_commits"] = [h for h in subjects if not git("log", "-1", "--format=%s", h).startswith(("Run ", "AD-60 run "))]
# --- 3. lines by area since the base: the sum over each commit (what the facts script measures; a line edited twice counts twice) and the net ----
area, churn = Counter(), Counter()
for line in git("diff", "--numstat", f"{BASE}..HEAD").split("\n"):
    if line.strip():
        a, d, name = line.split("\t")
        key = name.split("/")[0] + "/"
        area[key + "+"] += int(a)
        area[key + "-"] += int(d)
for h in subjects:
    for line in git("show", "--numstat", "--format=", h).split("\n"):
        if line.strip():
            a, d, name = line.split("\t")
            key = name.split("/")[0] + "/"
            churn[key + "+"] += int(a)
            churn[key + "-"] += int(d)
V["net"], V["churn"] = dict(area), dict(churn)
assert all(RV["lines_by_area"][k] == v for k, v in churn.items()) and len(RV["lines_by_area"]) == len(churn), (RV["lines_by_area"], dict(churn))
# --- 4. sizes (the facts script's «chars» keys hold UTF-8 BYTES: `size()` encodes; characters are counted here too), lessons, items, floor ----
texts = {name: [git("show", f"{BASE}:{name}"), git("show", f"HEAD:{name}")] for name in ("docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md")}
V["ledger_bytes"] = [len(t.encode("utf-8")) for t in texts["docs/AMC-AUTO-DEV-LEDGER.md"]]
V["archive_bytes"] = [len(t.encode("utf-8")) for t in texts["docs/AMC-AUTO-DEV-ARCHIVE.md"]]
V["ledger_chars"], V["archive_chars"] = [len(t) for t in texts["docs/AMC-AUTO-DEV-LEDGER.md"]], [len(t) for t in texts["docs/AMC-AUTO-DEV-ARCHIVE.md"]]
assert V["ledger_bytes"] == RV["ledger_chars"] and V["archive_bytes"] == RV["archive_chars"], (V["ledger_bytes"], V["archive_bytes"])
V["unit_note"] = "review13-facts.json and review14-facts.json name ledger_chars/archive_chars but hold UTF-8 bytes (size() encodes); reviews up to 13 wrote «ký tự» for these numbers"


def lessons(commit):
    return sum(1 for l in git("show", f"{commit}:docs/AMC-AUTO-DEV-LESSONS.md").split("\n") if re.match(r"^\d+\. ", l))


def done(commit):
    sec = [l for l in git("show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")]
    start = next(i for i, l in enumerate(sec) if l.startswith("## 7. "))
    end = next(i for i, l in enumerate(sec) if l.startswith("## 8. "))
    rows7 = re.findall(r"^\| (AD-[0-9A-Z]+) \|.*\| (DONE|OPEN|IN_PROGRESS|BLOCKED-\w+|DROPPED) \|$", "\n".join(sec[start:end]), flags=re.M)
    return len(rows7), sum(1 for _, s in rows7 if s == "DONE")


def floor(commit):
    m = re.search(r"Mặc định (\d+) phép thử trên SQLite: (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", next(l for l in git("show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n") if l.startswith("| Kiểm thử |")))
    return [int(x) for x in m.groups()]


V["lessons"], V["items"], V["floor"] = [lessons(BASE), lessons("HEAD")], [done(BASE), done("HEAD")], [floor(BASE), floor("HEAD")]
RI = RV["items"]
assert V["lessons"] == RV["lessons"] and RI[0][0] == RI[1][0] == 62 and (RI[0][1]["DONE"], RI[1][1]["DONE"]) == (24, 25) and V["floor"] == RV["floor"], (V["lessons"], V["items"], V["floor"], RV["floor"])
# --- 5. helper scripts, model files, lock holds and gaps of the window -------------------------------------------------------------------
scripts = sorted(p.name for p in (W / "tmp").iterdir() if re.match(r"^r(10[7-9]|11[0-4])(_|\.py$)", p.name) and p.suffix == ".py")
per_run = dict(Counter(re.match(r"^r(\d+)", n).group(1) for n in scripts))
V["scripts"], V["scripts_per_run"] = len(scripts), per_run
assert len(scripts) == RV["new_scripts"] and per_run == RV["scripts_per_run"], (len(scripts), per_run)
LABELS = ["AD-60n", "AD-60o", "AD-60p", "AD-60q", "AD-60r", "AD-60s", "AD-60t", "AD-60u"]
model, holds, clocks = [], [], {}
for lab in LABELS:
    calls = [int(re.search(r"model calls (?:before|after): (\d+)", (W / "logs" / f"{lab}-model-{kind}.txt").read_text(encoding="utf-8")).group(1)) for kind in ("before", "after")]
    model.append(calls)
    start = re.search(r"started=(\S+)", (W / "logs" / f"{lab}-lock.txt").read_text(encoding="utf-8")).group(1)
    released = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", (W / "logs" / f"{lab}-release.log").read_text(encoding="utf-8")).group(1)
    s = datetime.fromisoformat(start)
    e = s.replace(hour=int(released[:2]), minute=int(released[3:5]), second=int(released[6:8]))
    if e < s:
        e += timedelta(days=1)
    holds.append(int((e - s).total_seconds() // 60))
    clocks[lab] = (s, e)
assert model == [[0, 0]] * 8 and RV["model_after_zero"] == 8, model
V["model"], V["holds"], V["hold_sum"] = model, holds, sum(holds)
assert holds == [RV["hold_minutes"][lab] for lab in LABELS], (holds, RV["hold_minutes"])
V["hold_seconds"] = [int((clocks[lab][1] - clocks[lab][0]).total_seconds()) for lab in LABELS]
gaps = [int((clocks[LABELS[i + 1]][0] - clocks[LABELS[i]][1]).total_seconds() // 60) for i in range(7)]
V["gaps"] = gaps
V["gap_biggest"] = max(gaps)
V["window_clock"] = [clocks["AD-60n"][0].strftime("%H:%M"), clocks["AD-60u"][1].strftime("%H:%M:%S")]
V["window_hours"] = round((clocks["AD-60u"][1] - clocks["AD-60n"][0]).total_seconds() / 3600, 1)
# --- 6. the measurements the window stands on -----------------------------------------------------------------------------------------------
C113 = json.loads((W / "evidence" / "AD-60" / "closing-facts-113.json").read_text(encoding="utf-8"))
C114 = json.loads((W / "evidence" / "AD-60" / "closing-facts-114.json").read_text(encoding="utf-8"))
V["pg113"] = {k: C113["pg"][k] for k in ("collected", "pg_passed", "pg_failed", "pg_skipped", "pg_subtests", "pg_seconds", "pg_wall", "wall_minutes")} | {"new": len(C113["pg"]["new"]), "tree": C113["code"]}
V["journeys113"] = {k: C113["journeys"][k] for k in ("browser_files", "server_files", "runnable_files", "journey_collected")} | {k: C113["lab_journeys"][k] for k in ("jl_passed", "jl_failed", "jl_skipped", "jl_seconds")}
V["stall114"] = C114["stall"]
V["log_word_totals"] = RV["log_word_totals"]
V["log_files"] = RV["log_files"]
V["caps"] = [(x["field10"], x["field11"]) for x in RV["caps"]]
V["caps_max"] = [max(x["field10"] for x in RV["caps"]), max(x["field11"] for x in RV["caps"])]
V["previous_window_scalars"] = {k: RV["previous_window"][k] for k in RV["previous_window"] if not isinstance(RV["previous_window"][k], (list, dict))}
(W / "tmp" / "r115-verify.json").write_text(json.dumps(V, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
print(json.dumps(V, ensure_ascii=False, indent=1, default=str))
print("VERIFY OK: every compared number equals review14-facts.json")
