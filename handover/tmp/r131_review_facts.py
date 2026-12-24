"""Run 131, read-only: the facts of management review 8 no. 16, written at the head of run 131. Window = the eight progressed
runs 123..130 (review 15 was written at the head of run 123). Labels: 123=AD-59i .. 129=AD-59o (evidence AD-59), 130=AD-61a
(evidence AD-61). Every number is computed by a command or a file read and ALSO printed with its source; nothing typed by hand.
Measured: lock minutes per run from labels-<run>.txt (LOCK_STARTED, RELEASE, HOLD_SECONDS) with the journal rows as cross-check;
the gaps between a release and the next lock; the tally arrivals without a lock; Git from the parent of the first commit of the
window (the sheet commit bcc207a of run 123) to HEAD: commits by kind, files and lines by area, fingerprints appended, migrations
added; the test floor at both ends and the floors measured inside the window; the full PostgreSQL suite runs and journey runs named
in the journal rows; the items at both ends and which opened/closed inside the window; the agents usage files and the model calls
of the product; the dry-run logs, rehearsal names, clone directories, evidence files, spot checks and token scans per run; the
erratum rows and the repairs found by the full-book readings; the sizes of the three record documents and the counters at both ends.
Usage: r131_review_facts.py <repo> <W> <out json>"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
LEDGER, ARCHIVE, LESSONS = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"
WINDOW = list(range(123, 131))
LABELS = {123: "AD-59i", 124: "AD-59j", 125: "AD-59k", 126: "AD-59l", 127: "AD-59m", 128: "AD-59n", 129: "AD-59o", 130: "AD-61a"}
ITEM = {n: ("AD-61" if n == 130 else "AD-59") for n in WINDOW}
facts, src = {}, {}


def put(key, value, source):
    facts[key] = value
    src[key] = source
    print(f"{key} = {value}   [{source}]")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def text_at(commit, name):
    return git("show", f"{commit}:{name}").replace("\r\n", "\n")


put("window", WINDOW, "constant per the brief (review 15 written at the head of run 123, eight progressed runs follow)")
put("labels_of_runs", {str(n): LABELS[n] for n in WINDOW}, "brief; matches the journal rows and the labels-<run>.txt files below")

# --- the review this window follows: number and time from the «Lịch» row at HEAD ------------------------------------------------------
lich = next(l for l in text_at("HEAD", LEDGER).split("\n") if l.startswith("| Lịch |"))
last = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+)", lich)
assert last and (last.group(3), last.group(4), last.group(5)) == ("15", "16", "131"), last.groups()
put("review_before", {"no": 15, "at": f"{last.group(1)} ngày {last.group(2)}", "run": 123}, f"git show HEAD:{LEDGER} (row «Lịch»)")
put("review_next", {"no": int(last.group(4)), "run": int(last.group(5))}, f"git show HEAD:{LEDGER} (row «Lịch»)")
A = text_at("HEAD", ARCHIVE).split("\n")
head_block = next(l for l in A if l.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 15)"))
put("review_before_written_at", re.search(r"viết lúc (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) ở đầu lượt (\d+)", head_block).groups(), f"git show HEAD:{ARCHIVE} (review 15 heading)")

# --- the journal rows of the window (newest first), each mapped to its run; erratum rows excluded from the runs ------------------------
ROW = re.compile(r"^\| (2026-12-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ([^|]+?) \| (.*?) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|$")
rows, errata = [], []
for n, line in enumerate(A, 1):
    m = ROW.match(line)
    if not m or line.count(" | ") != 5:
        continue
    if len(rows) >= 8:
        break
    rows.append((n, line, m))
runs_rows = list(reversed(rows))  # oldest (run 123) first
assert [r[2].group(6).strip() for r in runs_rows] == ["AD-59"] * 7 + ["AD-61"], [r[2].group(6) for r in runs_rows]
assert "Review quản trị lần thứ 15" in runs_rows[0][1] and "AD-59i" in runs_rows[0][1], runs_rows[0][1][:120]
assert "AD-61a" in runs_rows[-1][1] and "Mở hạng mục" in runs_rows[-1][2].group(7), runs_rows[-1][1][:120]
lo_line, hi_line = runs_rows[-1][0], runs_rows[0][0]
errata = [(n, line.split("|")[1].strip()[:90]) for n, line in enumerate(A, 1)
          if lo_line - 2 <= n <= hi_line + 4 and line.startswith("| 2026-") and "đính chính" in line and not ROW.match(line)]
put("journal_rows", [{"run": n, "line": ln, "date": m.group(1), "start": f"{m.group(2)}:{m.group(3)}", "end": f"{m.group(4)}:{m.group(5)}"}
                     for (ln, line, m), n in zip(runs_rows, WINDOW)], f"git show HEAD:{ARCHIVE} part A, lines " + str([r[0] for r in runs_rows]))

# --- lock minutes per run from the labels files; journal minutes as cross-check --------------------------------------------------------
def span(m):
    day = int(m.group(1)[-2:])
    st = datetime(2026, 12, day, int(m.group(2)), int(m.group(3)))
    en = st.replace(hour=int(m.group(4)), minute=int(m.group(5)))
    if en < st:
        en += timedelta(days=1)
    return st, en


def labels_of(run):
    p = W / "evidence" / ITEM[run] / f"labels-{run}.txt"
    d = {}
    for line in p.read_text(encoding="utf-8").split("\n"):
        if "=" in line:
            k, v = line.split("=", 1)
            d[k.strip()] = v.strip()
    return d, f"W\\evidence\\{ITEM[run]}\\labels-{run}.txt"


details, prev_release_dt = [], None
for (ln, line, m), run in zip(runs_rows, WINDOW):
    lab, labsrc = labels_of(run)
    st, en = span(m)
    jmin = int((en - st).total_seconds() // 60)
    if "LOCK_STARTED" in lab:
        lock_dt = datetime.fromisoformat(lab["LOCK_STARTED"])
        rel = lab["RELEASE"]
        rel_dt = lock_dt.replace(hour=int(rel[:2]), minute=int(rel[3:5]), second=int(rel[6:8]))
        if rel_dt < lock_dt:
            rel_dt += timedelta(days=1)
        hold = int(round(int(lab["HOLD_SECONDS"]) / 60)) if "HOLD_SECONDS" in lab else int(round((rel_dt - lock_dt).total_seconds() / 60))
    else:  # old labels format: DAY / STARTED / RELEASE
        lock_dt = datetime.strptime(lab["DAY"] + " " + lab["STARTED"], "%Y-%m-%d %H:%M")
        rel_dt = lock_dt.replace(hour=int(lab["RELEASE"][:2]), minute=int(lab["RELEASE"][3:5]), second=int(lab["RELEASE"][6:8] if len(lab["RELEASE"]) > 5 else 0))
        if rel_dt < lock_dt:
            rel_dt += timedelta(days=1)
        hold = int(round((rel_dt - lock_dt).total_seconds() / 60))
    gap = None if prev_release_dt is None else int((lock_dt - prev_release_dt).total_seconds() // 60)
    prev_release_dt = rel_dt
    d = {"run": run, "label": LABELS[run], "archive_line": ln, "start": f"{m.group(2)}:{m.group(3)}", "end": f"{m.group(4)}:{m.group(5)}",
         "journal_minutes": jmin, "hold_minutes_labels": hold, "hold_seconds": lab.get("HOLD_SECONDS"), "lock_started": lab.get("LOCK_STARTED", lab.get("STARTED")),
         "release": lab.get("RELEASE"), "gap_before_min": gap, "floor_labels": lab.get("FLOOR"), "floor_delta_labels": lab.get("FLOOR_DELTA"),
         "fingerprint_fields": {k: v for k, v in lab.items() if k.startswith("FINGERPRINT")}, "source": labsrc}
    assert abs(d["journal_minutes"] - hold) <= 2, (run, d["journal_minutes"], hold)
    details.append(d)
put("runs", details, "labels-<run>.txt in W\\evidence\\<item>\\ and journal rows of part A")
put("lock_total_min", sum(d["hold_minutes_labels"] for d in details), "sum of HOLD_SECONDS/60 (rounded) of the eight labels files")
put("lock_total_min_journal", sum(d["journal_minutes"] for d in details), "sum of the journal row spans (cross-check)")
put("lock_mean_min", round(sum(d["hold_minutes_labels"] for d in details) / 8, 1), "sum/8")
put("lock_longest_min", max(d["hold_minutes_labels"] for d in details), "max of the per-run list")
put("lock_longest_runs", [d["run"] for d in details if d["hold_minutes_labels"] == facts["lock_longest_min"]], "runs at the max")
put("lock_shortest_min", min(d["hold_minutes_labels"] for d in details), "min of the per-run list")
put("lock_shortest_runs", [d["run"] for d in details if d["hold_minutes_labels"] == facts["lock_shortest_min"]], "runs at the min")
put("runs_over_30_min", [d["run"] for d in details if d["hold_minutes_labels"] > 30], "per-run list")
put("runs_over_60_min", [d["run"] for d in details if d["hold_minutes_labels"] > 60], "per-run list")
gaps = [d["gap_before_min"] for d in details if d["gap_before_min"] is not None]
put("gaps_min", gaps, "labels-<run>.txt: LOCK_STARTED of run n minus RELEASE of run n-1, for runs 124..130 (7 gaps between the 8 runs of the window)")
put("gap_smallest_min", min(gaps), "min of gaps")
put("gap_largest_min", max(gaps), "max of gaps")
# arrivals answered without a lock: run-tally.log lines inside the window period
tally = [l for l in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").split("\n") if l.strip()]
w_lo = datetime.fromisoformat(details[0]["lock_started"]) if details[0]["lock_started"][4] == "-" else None
w_hi = prev_release_dt
in_win = [l for l in tally if w_lo <= datetime.fromisoformat(l.split()[0]) <= w_hi] if w_lo else []
put("tally_lines_in_window", in_win, f"W\\logs\\run-tally.log ({len(tally)} lines total, window {w_lo} .. {w_hi})")
put("arrivals_without_lock_in_window", len(in_win), "count of tally lines in the window period")

# --- Git: from the parent of the first commit of the window (run 123 sheet commit) to HEAD ---------------------------------------------
first = git("log", "--format=%h", "-1", "--grep=^AD-59 run 123 sheet").strip()
assert re.fullmatch(r"[0-9a-f]{7,}", first), first
base = git("rev-parse", "--short", first + "^").strip()
base_subj = git("log", "--format=%s", "-1", base).strip()
assert "run 122 records" in base_subj, base_subj
head = git("rev-parse", "--short", "HEAD").strip()
put("base_commit", base, f"git rev-parse {first}^ (parent of the first commit of the window, {first})")
put("base_commit_subject", base_subj[:150], "git log -1 " + base)
put("head_commit", head, "git rev-parse --short HEAD (must be 88b5a33)")
log = [l for l in git("log", "--format=%h|%s", f"{base}..HEAD").split("\n") if l]
rec = [l for l in log if re.match(r"^[0-9a-f]+\|AD-\S+ run \d+ records:", l)]
item = [l for l in log if l not in rec]
put("commits_in_window", len(log), f"git log --format=%h|%s {base}..HEAD")
put("commit_subjects", [l for l in log], "git log " + base + "..HEAD")
put("commits_records", len(rec), "subjects starting «<item> run <n> records»")
put("commits_item", len(item), "all other subjects (sheet, page, code, docs, closing)")
commit_times = {}
for line in git("log", "--format=%h %ct", f"{base}..HEAD").split("\n"):
    if line.strip():
        h, t = line.split()
        commit_times[h] = int(t)
per_run_commits = {n: [] for n in WINDOW}
for h, ts_ in commit_times.items():
    for d in details:
        lock_dt = datetime.fromisoformat(d["lock_started"]) if "T" in d["lock_started"] else datetime.strptime(d["lock_started"], "%Y-%m-%d %H:%M")
        rel = d["release"]
        rel_dt = lock_dt.replace(hour=int(rel[:2]), minute=int(rel[3:5]), second=int(rel[6:8] if len(rel) > 5 else 0))
        if rel_dt < lock_dt:
            rel_dt += timedelta(days=1)
        if int(lock_dt.timestamp()) - 60 <= ts_ <= int(rel_dt.timestamp()) + 60:
            per_run_commits[d["run"]].append(h)
            break
put("commits_per_run", {str(n): v for n, v in per_run_commits.items()}, "git log --format=%h %ct assigned to the run whose labels lock window contains the commit time")


def numstat(*paths):
    rows = [r for r in git("diff", "--numstat", f"{base}..HEAD", "--", *paths).split("\n") if r.strip()]
    a = sum(int(r.split("\t")[0]) for r in rows if r.split("\t")[0] != "-")
    d = sum(int(r.split("\t")[1]) for r in rows if r.split("\t")[1] != "-")
    return {"files": len(rows), "insertions": a, "deletions": d}


areas = {"code": ("app", "migrations", "catalog", "scripts"), "tests": ("tests",), "docs": ("docs",)}
per_area = {}
all_files = [r for r in git("diff", "--numstat", f"{base}..HEAD").split("\n") if r.strip()]
tops = {}
for r in all_files:
    p = r.split("\t")[2].replace("\\", "/")
    tops.setdefault(p.split("/")[0], []).append(r)
for name, tops_ in areas.items():
    rows = [r for t in tops_ for r in tops.get(t, [])]
    per_area[name] = {"files": len(rows), "insertions": sum(int(r.split("\t")[0]) for r in rows if r.split("\t")[0] != "-"),
                      "deletions": sum(int(r.split("\t")[1]) for r in rows if r.split("\t")[1] != "-")}
other = {"files": len(all_files) - sum(v["files"] for v in per_area.values())}
put("diff_by_area", {**per_area, "other_files": other["files"]}, f"git diff --numstat {base}..HEAD, files classified by top directory (code=app/migrations/catalog/scripts, tests=tests, docs=docs)")
put("diff_all", {"files": len(all_files), "insertions": sum(int(r.split("\t")[0]) for r in all_files if r.split("\t")[0] != "-"),
                 "deletions": sum(int(r.split("\t")[1]) for r in all_files if r.split("\t")[1] != "-")}, f"git diff --numstat {base}..HEAD")
fp_commits = [l for l in git("log", "--format=%h %s", f"{base}..HEAD", "--", "migrations/registry-runtime.lock.json").split("\n") if l.strip()]
fp_logs = sorted(p.name for p in (W / "logs").iterdir() if p.is_file() and "fp-append" in p.name and any(p.name.startswith(LABELS[n] + "-") for n in WINDOW))
put("fingerprint_append_commits", fp_commits, f"git log {base}..HEAD -- migrations/registry-runtime.lock.json")
put("fingerprint_append_logs", fp_logs, "W\\logs names matching <label of the window>-*fp-append*")
fp_runs = sorted(n for n in WINDOW if any(nm.startswith(LABELS[n] + "-") for nm in fp_logs))
put("fingerprint_runs", fp_runs, "runs of the window whose label has an fp-append log (agrees with the lock-record commits above)")
mig_new = [l for l in git("diff", "--name-only", "--diff-filter=A", f"{base}..HEAD", "--", "migrations/").split("\n") if l.strip()]
put("migrations_added", mig_new, f"git diff --name-only --diff-filter=A {base}..HEAD -- migrations/")

# --- test floor at both ends and the floors measured inside the window -----------------------------------------------------------------
def floor_of(commit):
    row = next(l for l in text_at(commit, LEDGER).split("\n") if l.startswith("| Sàn test |"))
    tree = re.search(r"trên cây (?:sạch )?`([0-9a-f]+)`", row)
    m = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", row[tree.start():])
    return {"tree": tree.group(1), "collected": int(m.group(1)), "passed": int(m.group(2)), "skipped": int(m.group(3)), "subtests": int(m.group(4))}


put("floor_base", floor_of(base), f"git show {base}:{LEDGER} row «Sàn test» (first measurement of the row)")
put("floor_head", floor_of("HEAD"), f"git show HEAD:{LEDGER} row «Sàn test» (first measurement of the row)")
D_rows = []
for n, line in enumerate(A, 1):
    m = re.match(r"^\| Bộ mặc định(?:[^|`]*?)cây (?:sạch )?`([0-9a-f]+)`[^|]*?(?:xong lúc|lượt) (\d\d:\d\d) ngày (\d\d)/(\d\d)/\d{4} \| (\d+) phép thử thu thập(?:, (\d+) đạt, (\d+) bỏ qua)?", line)
    if m:
        D_rows.append({"line": n, "tree": m.group(1), "at": f"{m.group(2)} ngày {m.group(3)}/{m.group(4)}", "dt": datetime(2026, int(m.group(4)), int(m.group(3)), int(m.group(2)[:2]), int(m.group(2)[3:])),
                       "collected": int(m.group(5)), "passed": int(m.group(6)) if m.group(6) else None, "skipped": int(m.group(7)) if m.group(7) else None, "row": line[:120]})
san_row = next(l for l in text_at("HEAD", LEDGER).split("\n") if l.startswith("| Sàn test |"))
chain = []
for m in re.finditer(r"(?:chạy lại ở lượt|Trước đó, lượt) (\d\d:\d\d) ngày (\d\d)/(\d\d)/\d{4} trên cây (?:sạch )?`([0-9a-f]+)`[^|]*?: (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua", san_row):
    chain.append({"at": f"{m.group(1)} ngày {m.group(2)}/{m.group(3)}", "dt": datetime(2026, int(m.group(3)), int(m.group(2)), int(m.group(1)[:2]), int(m.group(1)[3:])),
                  "tree": m.group(4), "collected": int(m.group(5)), "passed": int(m.group(6)), "skipped": int(m.group(7))})
put("floor_chain_san_test_row", [{k: v for k, v in r.items() if k != "dt"} for r in chain], f"git show HEAD:{LEDGER} row «Sàn test»: every «(chạy lại ở lượt|Trước đó, lượt) HH:MM … : N phép thử thu thập» entry")
w_lo, w_hi = span(runs_rows[0][2])[0], span(runs_rows[-1][2])[1]
in_D = [r for r in D_rows if w_lo <= r["dt"] <= w_hi]
in_chain = [r for r in chain if w_lo <= r["dt"] <= w_hi]
seen, in_win = set(), []
for r in in_chain + in_D:
    k = (r["dt"].strftime("%H:%M %d/%m"), r["tree"])
    if k not in seen:
        seen.add(k)
        in_win.append({"at": r["at"], "tree": r["tree"], "collected": r["collected"], "passed": r.get("passed"), "skipped": r.get("skipped"), "source": "Sàn test chain" if r in in_chain else "part D"})
put("floors_measured_in_window", in_win, f"part D rows «Bộ mặc định» + the «Sàn test» chain entries with time inside the window ({w_lo} .. {w_hi}); dedup by (time, tree)")
put("floors_in_window_count", len(in_win), "count of the measurements above")
pg_rows = [(n, line) for n, line in enumerate(A, 1) if line.startswith("| Bộ PostgreSQL đầy đủ")]
put("pg_full_rows_partD", [{"line": n, "head": line[:200]} for n, line in pg_rows], f"git show HEAD:{ARCHIVE} part D rows «Bộ PostgreSQL đầy đủ»")
pg_named = {str(d["run"]): len(re.findall("Bộ PostgreSQL đầy đủ", runs_rows[i][1])) for i, d in enumerate(details) if "Bộ PostgreSQL đầy đủ" in runs_rows[i][1]}
put("pg_full_named_in_window_rows", pg_named, "journal rows of the window naming «Bộ PostgreSQL đầy đủ» (run 128 measured it; run 129 names the measurement of 128)")
journey_named = {str(d["run"]): len(re.findall("Hành trình Chromium", runs_rows[i][1])) for i, d in enumerate(details) if "Hành trình Chromium" in runs_rows[i][1]}
put("journey_mentions_in_window_rows", journey_named, "journal rows of the window naming «Hành trình Chromium»")

# --- items at both ends -----------------------------------------------------------------------------------------------------------------
def items(commit):
    lines = text_at(commit, LEDGER).split("\n")
    start, end = lines.index("## 7. Hạng mục"), lines.index("## 8. Phiếu hạng mục đang làm")
    res = {}
    for l in lines[start:end]:
        m = re.match(r"^\| (AD-\d+) \|.*\| (DONE|IN_PROGRESS|OPEN|BLOCKED[A-Z-]*) \|$", l)
        if m:
            res[m.group(1)] = m.group(2)
    return res


it_base, it_head = items(base), items("HEAD")
tally_ = lambda d: {k: sum(1 for v in d.values() if v == k) for k in ("DONE", "OPEN", "IN_PROGRESS", "BLOCKED-OWNER") if k in set(d.values())}
put("items_base", {"total": len(it_base), **tally_(it_base)}, f"git show {base}:{LEDGER} section 7")
put("items_head", {"total": len(it_head), **tally_(it_head)}, f"git show HEAD:{LEDGER} section 7")
closed = {c: s for c, s in it_head.items() if s == "DONE" and it_base.get(c) != "DONE"}
opened = {c: s for c, s in it_head.items() if s == "IN_PROGRESS" and it_base.get(c) != "IN_PROGRESS"}
put("items_closed_in_window", sorted(closed), "section 7 diff base -> HEAD (DONE now, not DONE at the base)")
put("items_opened_in_window", sorted(opened), "section 7 diff base -> HEAD (IN_PROGRESS now, not IN_PROGRESS at the base)")
lvls = {}
head_lines = text_at("HEAD", LEDGER).split("\n")
for c in closed:
    row = next(l for l in head_lines if l.startswith(f"| {c} |"))
    m = re.search(r"đóng ở mức (L\d)", row)
    lvls[c] = m.group(1) if m else None
put("closed_items_level", lvls, f"git show HEAD:{LEDGER} rows of the closed items (regex «đóng ở mức L<n>»)")
put("highest_L_of_closed", max((v for v in lvls.values() if v), default=None), "max of the levels above (L2 < L3)")

# --- cost: agents usage files and the model calls of the product -----------------------------------------------------------------------
USAGE_KEYS = ["MAIN_TOKENS", "MAIN_REQUESTS", "SUBAGENT_TOKENS", "SUBAGENT_REQUESTS", "SUBAGENT_TOOL_USES"]
usage, usage_missing = {}, []
for run in WINDOW:
    p = W / "evidence" / ITEM[run] / f"agents-usage-{run}.txt"
    if not p.exists():
        usage_missing.append(run)
        continue
    d = {}
    for line in p.read_text(encoding="utf-8").split("\n"):
        m = re.match(r"^(" + "|".join(USAGE_KEYS) + r")=(\d+)$", line.strip())
        if m:
            d[m.group(1)] = int(m.group(2))
    usage[run] = d
put("agents_usage", {str(k): v for k, v in usage.items()}, "W\\evidence\\<item>\\agents-usage-<run>.txt (key=value lines)")
put("agents_usage_sums", {k: sum(v[k] for v in usage.values()) for k in USAGE_KEYS}, "sums over the six usage files above")
put("runs_without_usage_file", usage_missing, "runs of the window with no agents-usage-<run>.txt in their evidence folder")
calls = {}
for run in WINDOW:
    p = W / "evidence" / ITEM[run] / f"closing-facts-{run}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    c = d.get("calls")
    if isinstance(c, dict) and "calls" in c:
        c = c["calls"]
    calls[run] = {"before": c["before"], "after": c["after"], "used": c["used"]}
put("model_calls_product", {str(k): v for k, v in calls.items()}, "W\\evidence\\<item>\\closing-facts-<run>.json key «calls»")
put("model_calls_product_total", sum(v["used"] for v in calls.values()), "sum of calls.used over the eight closing-facts files")

# --- process: dry logs, rehearsals, clones, evidence files, spot checks, token scans ----------------------------------------------------
tmp_names = sorted(p.name for p in (W / "tmp").iterdir())
logs_all = sorted(p.name for p in (W / "logs").iterdir() if p.is_file())
proc = {}
tmp_entries = {p.name: p.is_dir() for p in (W / "tmp").iterdir()}
for run in WINDOW:
    lab = LABELS[run]
    ev = W / "evidence" / ITEM[run]
    ev_files = sorted(p.name for p in ev.iterdir() if p.is_file() and re.search(rf"(^|[-_.]){run}([-_.]|$)", p.name))
    dry = [n for n in logs_all if n.startswith(lab + "-dry")]
    reh = [n for n in tmp_names if (n.startswith(f"r{run}") and "reh" in n.lower()) or ("reh" in n.lower() and re.match(rf"^r{run}(m|rec)?[-_.]", n))]
    clone_dirs = [n for n, isd in tmp_entries.items() if isd and n.startswith(f"r{run}") and "clone" in n.lower()]
    clones_brief = [n for n, isd in tmp_entries.items() if n.startswith(f"r{run}-clone") or n.startswith(f"r{run}m-own-clone") or n.startswith(f"r{run}m-locktest-") or n.startswith(f"r{run}-records-clone")]
    spfiles = sorted(ev.glob(f"spotcheck-{run}*.txt"))
    val, valfile = ("file absent", None)
    if spfiles:
        plain = ev / f"spotcheck-{run}.txt"
        order = [plain] + [p for p in spfiles if p != plain]
        val, valfile = None, None
        for spf in order:
            t = spf.read_text(encoding="utf-8", errors="replace")
            mm2 = re.search(r"RESULT: spot check (\d+) ok, (\d+) red", t)
            if mm2:
                val, valfile = f"{mm2.group(1)} ok, {mm2.group(2)} red", spf.name
                break
        if val is None:
            t = order[0].read_text(encoding="utf-8", errors="replace")
            nok, nred = len(re.findall(r"^ok\b", t, re.M)), len(re.findall(r"^red\b", t, re.M))
            val, valfile = f"{nok} ok, {nred} red (counted lines, no RESULT line)", order[0].name
    ts = ev / f"token-scan-{run}.txt"
    tsm = re.search(r"files scanned (\d+)", ts.read_text(encoding="utf-8")) if ts.exists() else None
    tdur = None
    if ts.exists():
        t = ts.read_text(encoding="utf-8")
        dm = re.search(r"(?:started|start)[^\d]*(\d\d:\d\d:\d\d).*?(?:ended|end)[^\d]*(\d\d:\d\d:\d\d)", t, re.S)
        tdur = dm.groups() if dm else None
    proc[run] = {"label": lab, "dry_logs": len(dry), "dry_names": dry, "rehearsal_names": len(reh), "rehearsal_list": reh,
                 "clone_dirs": len(clone_dirs), "clone_names": clone_dirs, "clone_dirs_brief_patterns": len(clones_brief),
                 "evidence_files": len(ev_files), "evidence_names": ev_files,
                 "spotcheck": val, "spotcheck_file": valfile,
                 "token_scan_files": (int(tsm.group(1)) if tsm else None), "token_scan_start_end": tdur}
put("process_per_run", {str(k): v for k, v in proc.items()}, "W\\logs (glob <label>-dry-*), top-level names of W\\tmp (r<run>*reh* names; clone DIRECTORIES starting r<run>), W\\evidence\\<item>\\ files carrying the run number, spotcheck-<run>.txt, token-scan-<run>.txt")
put("totals_process", {"dry_logs": sum(v["dry_logs"] for v in proc.values()), "rehearsal_names": sum(v["rehearsal_names"] for v in proc.values()),
                       "clone_dirs": sum(v["clone_dirs"] for v in proc.values()), "evidence_files": sum(v["evidence_files"] for v in proc.values())}, "sums over the eight runs")

# --- errata and the repairs found by the full-book readings ----------------------------------------------------------------------------------------------
put("erratum_rows_in_window", [{"line": n, "cell": c} for n, c in errata], f"git show HEAD:{ARCHIVE} part A rows with «đính chính» written in the window (lines {sorted(n for n, _ in errata)})")
lt = next(l for l in text_at("HEAD", LEDGER).split("\n") if l.startswith("| Lượt trước |"))
repairs = re.findall(r"Sửa trong lượt (\d+) nhờ bản đọc trọn sổ", lt)
put("repairs_from_full_reading", repairs, f"git show HEAD:{LEDGER} row «Lượt trước» (pattern «Sửa trong lượt <n> nhờ bản đọc trọn sổ»)")

# --- additions requested by the main session of run 131 (all by command) ------------------------------------------------------------------
dec = lambda x: f"{x:.1f}".replace(".", ",")
put("this_run", 131, "constant: the run writing review 16 and ra 32 no. 4")
put("run_before_window", WINDOW[0] - 1, "window[0] - 1 (run 122; its records commit is the base of the window)")
put("review_later", {"no": facts["review_next"]["no"] + 1, "run": facts["review_next"]["run"] + 8}, "review_next.run + 8 = 139 (a review every 8 progressed runs, ledger section 5)")
put("ra32_later", {"no": 5, "run": facts["review_next"]["run"] + 32}, "131 + 32 = 163 (a ra 32 every 32 progressed runs, ledger section 5)")
put("review_every", 8, "ledger section 5, «Sau mỗi 8 lượt có tiến triển»")
put("ra_every", 32, "ledger section 5, «Sau mỗi 32 lượt»")
put("window_size", len(WINDOW), "len(window)")
led_lines = text_at("HEAD", LEDGER).split("\n")
s8 = led_lines[led_lines.index("## 8. Phiếu hạng mục đang làm"):led_lines.index("## 9. Milestone hiện tại và tiêu chí")]
k61 = next(i for i, l in enumerate(s8) if l.startswith("### AD-61"))
s8_ad61 = s8[k61:]
s8_ad61 = s8_ad61[:s8_ad61.index("### ", 1)] if "### " in s8_ad61[1:] else s8_ad61
put("fields", len([l for l in s8_ad61 if re.match(r"^\| \d+\. ", l)]), f"git show HEAD:{LEDGER} section 8, the sheet of AD-61 (rows «| n. …» under «### AD-61 ·»); section 8 also holds the sheet of AD-35 ({len([l for l in s8 if re.match(r'^\| \d+\. ', l)])} rows total)")
put("runs_of_item", {k: sum(1 for (ln, line, m) in runs_rows if m.group(6).strip() == k) for k in ("AD-59", "AD-61")}, "item cells of the eight window journal rows")
put("lock_total_hours_text", dec(facts["lock_total_min"] / 60), "lock_total_min / 60, one decimal, comma")
put("lock_mean_text", dec(facts["lock_mean_min"]), "lock_mean_min, one decimal, comma")
put("runs_over_30_count", len(facts["runs_over_30_min"]), "len(runs_over_30_min)")
put("runs_over_60_count", len(facts["runs_over_60_min"]), "len(runs_over_60_min)")
gz = facts["gaps_min"]
put("gaps_text", ", ".join(str(x) for x in gz[:-1]) + " và " + str(gz[-1]), "gaps_min joined with «, », the last with «và»")
shortest_run = facts["lock_shortest_runs"][0]
put("lock_min_seconds", next(d["hold_seconds"] for d in details if d["run"] == shortest_run), f"labels-{shortest_run}.txt HOLD_SECONDS of the shortest run of the window")
pwd_row = next(l for l in text_at("HEAD", ARCHIVE).split("\n") if l.startswith("| Cửa sổ tám lượt của review quản trị lần thứ 15"))
m1 = re.search(r"lượt (\d+) đến (\d+)", pwd_row)
m2 = re.search(r"giữ khóa (\d+) phút", pwd_row)
m3 = re.search(r"trung bình ([\d,]+\d)", pwd_row)
m4 = re.search(r"dài nhất (\d+)", pwd_row)
assert m1 and m2 and m3 and m4, (m1, m2, m3, m4)
put("previous_window", {"first_run": int(m1.group(1)), "last_run": int(m1.group(2)), "total": int(m2.group(1)), "mean_text": m3.group(1), "longest": int(m4.group(1))},
    "part D row «| Cửa sổ tám lượt của review quản trị lần thứ 15 …» of the archive at HEAD")
row_of = {run: runs_rows[i][1] for i, run in enumerate(WINDOW)}
blv = []
for run in WINDOW:
    for grp in re.findall(r"\[([0-9, ]+)\]", row_of[run]):
        blv.append(int(grp.split(",")[-1].strip()))
put("billing_line_version_head", max(blv), "largest last version of the bracketed billing-version lists in the window journal rows (runs 124 and 125 name [1, 2, 3, 4, 5])")
mutations_window = []
for run in WINDOW:
    row = row_of[run]
    if "đột biến" in row:
        mt, mk = re.search(r"(\d+) đột biến", row), re.search(r"(\d+) bị bắt", row)
        mc = re.search(r"(\d+) phép đối chứng", row)
        if mt and mk:
            mutations_window.append({"run": run, "total": int(mt.group(1)), "killed": int(mk.group(1)), "controls": int(mc.group(1)) if mc else None})
put("mutations_window", mutations_window, "window journal rows carrying «N đột biến … N bị bắt, M phép đối chứng»")
mg = re.search(r"(hai|ba|bốn|\d+) bản sao", row_of[125])
WORDNUM = {"hai": 2, "ba": 3, "bốn": 4}
put("guard_copies_125", WORDNUM[mg.group(1)] if mg.group(1) in WORDNUM else int(mg.group(1)), "journal row of run 125, «… bản sao của lớp bảo vệ của write_run»")
ns = git("show", "--numstat", "--format=", "13eddc9", "--", "app/billing_payments.py").strip().split("\t")
put("guard_lines_removed_125", int(ns[1]), "git show --numstat 13eddc9 -- app/billing_payments.py (deletions)")
pg128_row = next(l for n, l in pg_rows if "lượt 128" in l)
mpg = re.search(r"đo ở lượt 128 \((\d\d:\d\d) đến (\d\d:\d\d)", pg128_row)
jr128 = row_of[128]
mj = re.search(r"chạy ở lượt (\d\d:\d\d) đến (\d\d:\d\d) ngày \S+ trên cây (?:sạch )?`([0-9a-f]+)` \((\d+) phép thử thu thập\): (\d+) đạt, (\d+) lỗi.*?, (\d+) bỏ qua, (\d+) subtest đạt \(([\d,]+) s theo pytest, (\d+) s theo đồng hồ", jr128)
mjn = re.search(r"(\d+) tệp còn lại thu thập (\d+) phép thử", jr128)
mjl = re.search(r"(\d+) đạt, (\d+) bỏ qua, (\d+) lỗi \([^)]*\) \(([\d,]+) s\)", jr128[mj.end():])
put("pg_full_128", {"collected": int(mj.group(4)), "passed": int(mj.group(5)), "failed": int(mj.group(6)), "skipped": int(mj.group(7)), "subtests": int(mj.group(8)),
                    "pytest_seconds_text": mj.group(9), "wall_seconds": int(mj.group(10)), "tree": mj.group(3),
                    "journeys_files": int(mjn.group(1)), "journeys_collected": int(mjn.group(2)),
                    "journeys_passed": int(mjl.group(1)), "journeys_skipped": int(mjl.group(2)), "journeys_failed": int(mjl.group(3)), "journeys_seconds_text": mjl.group(4),
                    "journal_start": mj.group(1), "journal_end": mj.group(2), "partD_end_label": mpg.group(2)},
    f"journal row of run 128 (line {row_of[128] and 439}) AND part D row «Bộ PostgreSQL đầy đủ … lượt 128» (the two end labels differ: journal {mj.group(2)} vs part D {mpg.group(2)})")
mjb = re.search(r"xanh dưới khóa \((\d+) đạt", row_of[127])
put("journeys_billing_count", int(mjb.group(1)), "journal row of run 127, «Hành trình Chromium thứ năm … rồi xanh dưới khóa (N đạt …)»")
spot_vals = {str(d["run"]): proc[d["run"]]["spotcheck"] for d in details}
spot_nums = {}
for k, v in spot_vals.items():
    m = re.match(r"(\d+) ok", v)
    if m:
        spot_nums[k] = int(m.group(1))
put("spotcheck_window", {"values_text": spot_vals, "ok_values": spot_nums, "min": min(spot_nums.values()), "max": max(spot_nums.values())},
    "spotcheck-<run>*.txt of the window: «RESULT: spot check N ok, M red», else ok/red lines counted (runs 129 and 130 have no RESULT line)")
fp_nums = []
for run in fp_runs:
    m = re.search(r"\((\d+) trong tệp khóa\)|số (\d+) ghi", row_of[run])
    fp_nums.append(int(m.group(1) or m.group(2)))
put("fingerprint_append_count", len(fp_runs), "len(fingerprint_runs)")
put("fingerprint_numbers", fp_nums, "«(N trong tệp khóa)» / «số N ghi» in the journal rows of the fingerprint runs (124, 125)")
msp = re.search(r"với (bốn|\d+) mẫu \(([^)]*)\)", row_of[130])
put("scan_patterns_130", {"count": len(msp.group(2).split("`, `")), "patterns": [p.strip("`") for p in msp.group(2).split("`, `")]},
    "journal row of run 130, «quét `tests/` với bốn mẫu (…)»")
csheet = len([l for l in log if re.match(r"^[0-9a-f]+\|AD-\S+ run \d+ sheet:", l)])
put("commits_sheet", csheet, "window commit subjects starting «AD-59 run <n> sheet:»")
put("commits_code_or_docs", facts["commits_item"] - csheet, "commits_item - commits_sheet")
put("diff_code_and_tests", {"files": per_area["code"]["files"] + per_area["tests"]["files"], "insertions": per_area["code"]["insertions"] + per_area["tests"]["insertions"],
                            "deletions": per_area["code"]["deletions"] + per_area["tests"]["deletions"]}, "diff_by_area: code + tests")
put("ledger_growth_chars", len(text_at("HEAD", LEDGER)) - len(text_at(base, LEDGER)), f"git show HEAD:{LEDGER} vs git show {base}:{LEDGER} (chars)")
put("archive_growth_chars", len(text_at("HEAD", ARCHIVE)) - len(text_at(base, ARCHIVE)), f"git show HEAD:{ARCHIVE} vs git show {base}:{ARCHIVE} (chars)")
stat129 = git("show", "--numstat", "--format=", "7dbd3be", "--", ARCHIVE).strip().split("\t")
led_base_s8 = text_at(base, LEDGER).split("\n")
s8b = led_base_s8[led_base_s8.index("## 8. Phiếu hạng mục đang làm"):led_base_s8.index("## 9. Milestone hiện tại và tiêu chí")]
put("ledger_shrank_reason", {"sentence": re.search(r"\(2\) Sổ: dòng hạng mục sang DONE; (phiếu 15 trường chuyển sang lưu trữ phần E[^.;]*)", row_of[129]).group(1)[:150],
                             "archive_lines_added_by_07d6810": int(stat129[0]), "ledger_section8_rows_base": len([l for l in s8b if re.match(r"^\| \d+\. ", l)]),
                             "ledger_section8_rows_head": facts["fields"]},
    "journal row of run 129 + git show --numstat 07d6810 -- ARCHIVE + section 8 row counts at both ends")
mch = re.search(r"(\d+) module, (\d+) vai trò, (\d+) workflow", next(l for l in led_lines if l.startswith("| Phạm vi điều lệ |")))
put("charter", {"modules": int(mch.group(1)), "roles": int(mch.group(2)), "workflows": int(mch.group(3))}, "ledger section 12 row «Phạm vi điều lệ»")
field4 = next(l for l in s8_ad61 if re.match(r"^\| 4\. ", l))
mmr = re.search(r"dòng (\d+) \(dòng (\d+)\)", field4)
put("matrix_requirement_row", int(mmr.group(2)) if mmr else None, "field 4 of the AD-61 sheet at HEAD («… dòng 13 (dòng 3) …» → the matrix row)")
put("clone_dirs_now", sum(1 for p in (W / "tmp").iterdir() if p.is_dir() and "clone" in p.name.lower()), "top-level directories under W\\tmp whose name contains «clone» (os-level listing at run time)")
put("tmp_names_now", len(list((W / "tmp").iterdir())), "count of top-level names under W\\tmp at run time")
ts130 = (W / "evidence" / "AD-61" / "token-scan-130.txt").read_text(encoding="utf-8")
put("token_scan_files_130", int(re.search(r"files scanned (\d+)", ts130).group(1)), "W\\evidence\\AD-61\\token-scan-130.txt line «files scanned N»")
put("token_scan_minutes_130", None, "not measurable from a file: token-scan-130.txt carries no start or end time (only «files scanned», «files holding the token», «SCAN clean»)")

# --- sizes and counters at both ends ---------------------------------------------------------------------------------------------------------------------
for name, doc in (("ledger", LEDGER), ("archive", ARCHIVE), ("lessons", LESSONS)):
    for tag, rev in (("base", base), ("head", "HEAD")):
        t = text_at(rev, doc)
        put(f"{name}_{tag}_lines", t.count("\n"), f"git show {rev}:{doc}")
        put(f"{name}_{tag}_chars", len(t), f"git show {rev}:{doc}")
lessons_n = lambda rev: sum(1 for l in text_at(rev, LESSONS).split("\n") if re.match(r"^\d+\. ", l))
put("lessons_numbered_base", lessons_n(base), f"git show {base}:{LESSONS} (lines starting «<n>. »)")
put("lessons_numbered_head", lessons_n("HEAD"), f"git show HEAD:{LESSONS}")


def counters(rev):
    led = text_at(rev, LEDGER).split("\n")
    res = {}
    for line in led:
        m = re.match(r"^\| (Lượt đã lấy khóa, tính dồn|Trong đó có tiến triển|Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng|Lượt BUSY hoặc BLOCKED: không có khóa|Lượt có tiến triển từ review 8 gần nhất|Lượt có tiến triển từ lần rà 32 gần nhất) \| (\d+) \|", line)
        if m:
            res[m.group(1)] = int(m.group(2))
    return res


put("counters_base", counters(base), f"git show {base}:{LEDGER} counter rows")
put("counters_head", counters("HEAD"), f"git show HEAD:{LEDGER} counter rows")

facts["_sources"] = src
out.write_text(json.dumps(facts, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("written", out)
