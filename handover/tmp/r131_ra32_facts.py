"""Run 131, read-only: the facts of the fourth 32-run review (rà 32, lần thứ tư), written at the head of run 131. The window =
the 32 progressed runs counted since the third ra 32 (written at the head of run 99): the 31 completed runs 100..130 plus run 131
(the writing run, its own numbers not yet measurable). The counting rule is derived from the ledger counter row «Lượt có tiến
triển từ lần rà 32 gần nhất» (=31 after run 130) and verified against the counter values at the records commit of every run
100..130: each run recorded as «có tiến triển» adds 1, a review-only run included (run 107: 7 -> 8); only a ra 32 resets it.
Measured for the whole roadmap besides the per-run data: the M3 criteria state at HEAD, the module/role/workflow statuses of
docs/IMPLEMENTATION_STATUS.md and catalog/, the owner decisions still open (section 10 and the part G proposals), the lessons,
the code size under app/, migrations/, tests/ at the two commits, the usage and model-call totals, and the sizes of the three
record documents. Every number is computed and ALSO printed with its source. Usage: r131_ra32_facts.py <repo> <W> <out json>"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
LEDGER, ARCHIVE, LESSONS, IMPL = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md", "docs/IMPLEMENTATION_STATUS.md"
WINDOW_DONE = list(range(100, 131))  # completed runs of the window
RUN131 = 131
LETTERS = "ijklmnopqrstu"
LABELS = {}
for i, n in enumerate(range(100, 103)):
    LABELS[n] = "AD-60" + LETTERS[i]
LABELS.update({103: "AD-54a", 104: "AD-54b"})
for i, n in enumerate(range(105, 115)):
    LABELS[n] = "AD-60" + LETTERS[3 + i]
for i, n in enumerate(range(115, 130)):
    LABELS[n] = "AD-59" + chr(ord("a") + i)
LABELS[130] = "AD-61a"
EVID = {103: "AD-54", 104: "AD-54", 130: "AD-61"}
for n in list(range(100, 103)) + list(range(105, 115)):
    EVID[n] = "AD-60"
for n in range(115, 130):
    EVID[n] = "AD-59"
facts, src = {}, {}


def put(key, value, source):
    facts[key] = value
    src[key] = source
    print(f"{key} = {value}   [{source}]")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout


def text_at(commit, name):
    return git("show", f"{commit}:{name}").replace("\r\n", "\n")


put("window_runs_completed", WINDOW_DONE, "runs 100..130: the 31 progressed runs after the third ra 32 per the counter «Lượt có tiến triển từ lần rà 32 gần nhất» = 31 at HEAD")
put("window_run_writing_the_review", RUN131, "run 131 is the 32nd progressed run of the window; its own facts do not exist yet (no labels-131.txt, no closing-facts-131.json)")
put("labels_of_runs", {str(n): LABELS[n] for n in WINDOW_DONE}, "journal rows of part A and the labels-<run>.txt files")

# --- the third ra 32 and the schedule rows at HEAD ------------------------------------------------------------------------------------------------------
lich = next(l for l in text_at("HEAD", LEDGER).split("\n") if l.startswith("| Lịch |"))
WORD2NUM = {"nhất": 1, "hai": 2, "ba": 3, "tư": 4, "năm": 5}
m = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ ([^)]+)\), lần kế ở đầu lượt (\d+)", lich)
assert m and (WORD2NUM[m.group(3)], int(m.group(4))) == (3, 131), m.groups()
put("ra32_before", {"no": WORD2NUM[m.group(3)], "at": f"{m.group(1)} ngày {m.group(2)}", "run": 99}, f"git show HEAD:{LEDGER} (row «Lịch»)")
put("ra32_next", {"no": 4, "run": int(m.group(4))}, f"git show HEAD:{LEDGER} (row «Lịch»)")
counter_row = next(l for l in text_at("HEAD", LEDGER).split("\n") if l.startswith("| Lượt có tiến triển từ lần rà 32 gần nhất |"))
put("ra32_counter_value_at_head", int(re.search(r"\| (\d+) \|", counter_row).group(1)), f"git show HEAD:{LEDGER} counter row «Lượt có tiến triển từ lần rà 32 gần nhất»")
put("ra32_counter_reset_note", re.search(r"\| \d+ \| ([^|]+) \|$", counter_row).group(1).strip(), "same row, column «Đặt lại khi»")

# --- the counting rule, derived and verified: counter value at the records commit of every run 99..130 ----------------------------------
def records_commit(run):
    for pat in (f"^Record run {run}:", f"^AD-.* run {run} records:", f"^AD-.* [(]lượt {run}[)]:"):
        h = git("log", "--format=%h", "-1", f"--grep={pat}").strip()
        if h:
            return h
    return None


counter_walk, prev = {}, None
for run in [99] + WINDOW_DONE:
    c = records_commit(run)
    assert c, run
    v = int(re.search(r"\| Lượt có tiến triển từ lần rà 32 gần nhất \| (\d+) \|", text_at(c, LEDGER)).group(1))
    counter_walk[run] = {"commit": c, "value": v}
counter_increments = {str(n): counter_walk[n]["value"] - counter_walk[n - 1]["value"] for n in WINDOW_DONE}
put("ra32_counter_at_records_commits", {str(k): v for k, v in counter_walk.items()}, "git show <records commit of each run 99..130>:docs/AMC-AUTO-DEV-LEDGER.md counter row")
put("ra32_counter_increment_per_run", counter_increments, "difference of the counter values between consecutive records commits")
put("ra32_counter_rule", "every run recorded as «có tiến triển» adds 1 (all increments are 1, the review-only run 107 included: 7 -> 8); the counter resets only after a ra 32; the note «Chỉ sau một lần rà 32; review 8 không đổi số này» says review 8 does not RESET it (verified also by the journal row of run 110: «bộ đếm từ lần rà 32 tính cả lượt review … 7 thành 8 sau lượt 107»)",
    "counter values at the records commits above + journal row of run 110 in part A")

# --- journal rows of the window (newest first), runs 130..100; erratum rows carry «đính chính» in the first two cells -------------------
# note: the journal row of run 113 is malformed (5 cells for 6 columns, commit and test merged) — recorded by the erratum row of
# run 114; the times are still parsed from its head, so it is collected like any other row.
A = text_at("HEAD", ARCHIVE).split("\n")
TIME = re.compile(r"^\| (2026-12-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ")


def cells_of(line):
    return [c.strip() for c in line.split("|")[1:-1]]


rows, erratum_lines = [], []
for n, line in enumerate(A, 1):
    if not line.startswith("| 2026-"):
        continue
    cells = cells_of(line)
    if "đính chính" in cells[0] or "đính chính" in cells[1]:
        erratum_lines.append((n, cells))
        continue
    m = TIME.match(line)
    if not m:
        continue
    rows.append((n, line, m, cells))
    if len(rows) == 32:
        break
rows = rows[::-1]  # oldest (run 99) first
assert "Review quản trị lần thứ 12 và lần rà 32 lần thứ ba" in rows[0][1], rows[0][1][:150]
runs_rows = rows[1:]  # the 31 rows of runs 100..130
assert len(runs_rows) == 31 and "152d649" in runs_rows[0][1] and "AD-60i" in runs_rows[0][1], runs_rows[0][1][:150]
lo_line, hi_line = min(runs_rows[0][0], runs_rows[-1][0]), max(runs_rows[0][0], runs_rows[-1][0])
errata = [(n, " | ".join(cells[:2])[:90]) for n, cells in erratum_lines if lo_line - 2 <= n <= hi_line + 2]
put("journal_rows", [{"run": n, "line": ln, "date": mm.group(1), "start": f"{mm.group(2)}:{mm.group(3)}", "end": f"{mm.group(4)}:{mm.group(5)}", "item_cell": cells[1]}
                     for (ln, line, mm, cells), n in zip(runs_rows, WINDOW_DONE)], f"git show HEAD:{ARCHIVE} part A, lines {lo_line}..{hi_line}")
put("erratum_rows_in_window", [{"line": n, "cell": c} for n, c in errata], f"part A rows with «đính chính» written inside the window region (lines {sorted(n for n, _ in errata)})")

# --- per-run: kind from the closing facts, lock minutes from the labels, journal minutes as cross-check ----------------------------------
def span(mm):
    day = int(mm.group(1)[-2:])
    st = datetime(2026, 12, day, int(mm.group(2)), int(mm.group(3)))
    en = st.replace(hour=int(mm.group(4)), minute=int(mm.group(5)))
    if en < st:
        en += timedelta(days=1)
    return st, en


def read_labels(run):
    p = W / "evidence" / EVID[run] / f"labels-{run}.txt"
    d = {}
    for line in p.read_text(encoding="utf-8").split("\n"):
        if "=" in line:
            k, v = line.split("=", 1)
            d[k.strip()] = v.strip()
    return d


details, gaps, prev_rel = [], [], None
for (ln, line, mm, cells), run in zip(runs_rows, WINDOW_DONE):
    lab = read_labels(run)
    st, en = span(mm)
    jmin = int((en - st).total_seconds() // 60)
    if "LOCK_STARTED" in lab:
        ls = lab["LOCK_STARTED"]
        lock_dt = datetime.fromisoformat(ls) if ("T" in ls or "-" in ls) else datetime.fromisoformat(f"{mm.group(1)}T{ls}")
        rel = lab["RELEASE"]
        rel_dt = lock_dt.replace(hour=int(rel[:2]), minute=int(rel[3:5]), second=int(rel[6:8]))
        if rel_dt < lock_dt:
            rel_dt += timedelta(days=1)
        hold = int(round(int(lab["HOLD_SECONDS"]) / 60)) if "HOLD_SECONDS" in lab else int(round((rel_dt - lock_dt).total_seconds() / 60))
    else:
        day = lab["DAY"]
        fmt = "%Y-%m-%d %H:%M" if day[4] == "-" else "%d/%m/%Y %H:%M"
        lock_dt = datetime.strptime(day + " " + lab["STARTED"], fmt)
        rel_dt = lock_dt.replace(hour=int(lab["RELEASE"][:2]), minute=int(lab["RELEASE"][3:5]), second=int(lab["RELEASE"][6:8] if len(lab["RELEASE"]) > 5 else 0))
        if rel_dt < lock_dt:
            rel_dt += timedelta(days=1)
        hold = int(round((rel_dt - lock_dt).total_seconds() / 60))
    if prev_rel is not None:
        gaps.append(int((lock_dt - prev_rel).total_seconds() // 60))
    prev_rel = rel_dt
    cf = json.loads((W / "evidence" / EVID[run] / f"closing-facts-{run}.json").read_text(encoding="utf-8"))
    kind = cf.get("kind", "")
    calls = cf.get("calls")
    if isinstance(calls, dict) and "calls" in calls:
        calls = calls["calls"]
    details.append({"run": run, "label": LABELS[run], "archive_line": ln, "start": f"{mm.group(2)}:{mm.group(3)}", "end": f"{mm.group(4)}:{mm.group(5)}",
                    "journal_minutes": jmin, "hold_minutes_labels": hold, "lock_started": lock_dt.isoformat(), "release": rel_dt.isoformat(),
                    "kind_closing_facts": kind[:120], "model_calls_used": calls["used"] if calls else None,
                    "source_labels": f"W\\evidence\\{EVID[run]}\\labels-{run}.txt", "source_facts": f"W\\evidence\\{EVID[run]}\\closing-facts-{run}.json"})
    if "AT" in lab:  # old labels: the journal end is the facts-writing time AT, not the release
        at_dt = lock_dt.replace(hour=int(lab["AT"][:2]), minute=int(lab["AT"][3:5]))
        if at_dt < lock_dt:
            at_dt += timedelta(days=1)
        assert abs(jmin - int((at_dt - lock_dt).total_seconds() // 60)) <= 2, (run, jmin, lab["AT"])
    else:
        assert abs(jmin - hold) <= 2, (run, jmin, hold)
put("runs", details, "labels-<run>.txt, closing-facts-<run>.json, journal rows")
put("lock_total_min", sum(d["hold_minutes_labels"] for d in details), "sum over the 31 labels files (HOLD_SECONDS/60 rounded, or STARTED->RELEASE)")
put("lock_total_min_journal", sum(d["journal_minutes"] for d in details), "sum of the journal row spans (cross-check)")
put("lock_mean_min", round(sum(d["hold_minutes_labels"] for d in details) / 31, 1), "sum/31")
put("lock_longest_min", max(d["hold_minutes_labels"] for d in details), "max of the per-run list")
put("lock_longest_runs", [d["run"] for d in details if d["hold_minutes_labels"] == facts["lock_longest_min"]], "runs at the max")
put("lock_shortest_min", min(d["hold_minutes_labels"] for d in details), "min of the per-run list")
put("runs_over_30_min", [d["run"] for d in details if d["hold_minutes_labels"] > 30], "per-run list")
put("runs_over_60_min", [d["run"] for d in details if d["hold_minutes_labels"] > 60], "per-run list")
put("gaps_min", gaps, "labels: lock of run n minus release of run n-1, for runs 101..130 (30 gaps between the 31 runs)")
put("gap_smallest_min", min(gaps), "min of gaps")
put("gap_largest_min", max(gaps), "max of gaps")
put("lockless_runs_recorded_in_window_note", "18 lượt không có khóa between runs 121 and 122 (Docker Desktop failure and reset, then the paused loop) per review 15 and the counter «Lượt BUSY hoặc BLOCKED» 27 -> 45; a run without the lock writes no journal row",
    f"review 15 scope line in {ARCHIVE} part A and the counter rows of the ledger")
tally = [l for l in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").split("\n") if l.strip()]
w_lo = datetime(2026, 12, 14, 22, 4)
w_hi = prev_rel
in_win = [l for l in tally if w_lo <= datetime.fromisoformat(l.split()[0]) <= w_hi]
put("tally_lines_in_window", len(in_win), f"W\\logs\\run-tally.log lines inside ({w_lo} .. {w_hi}); total lines in the file: {len(tally)}")
put("arrivals_without_lock_in_window", len(in_win), "count of tally lines in the window period")

# --- review-only runs and the window list per the counter rule -------------------------------------------------------------------------------------------
review_only = [d["run"] for d in details if d["kind_closing_facts"].startswith("review8 only")]
put("review_only_runs_since_ra32_3", review_only, "closing-facts-<run>.json key «kind» starting «review8 only» (run 107: review 13, no code, no test, no item work)")
put("window_runs_per_counter_rule", WINDOW_DONE + [RUN131], "the 32 progressed runs: 100..130 (all counted, run 107 included per the verified rule) plus run 131 the writing run")
put("runs_excluded_from_window", [], "none: the counter increments for every progressed run (see ra32_counter_increment_per_run); the two failed runs 71 and 98 are before this window")

# --- Git from the records commit of run 99 (the third ra 32) to HEAD ----------------------------------------------------------------------------------------------------
base = records_commit(99)
assert base and "Record run 99" in git("log", "--format=%s", "-1", base), base
first_item = git("log", "--format=%h", "-1", "--grep=^AD-60 page, part one").strip()
assert git("rev-parse", "--short", first_item + "^").strip() == base, (first_item, base)
put("base_commit", base, f"records commit of run 99 (the commit that wrote the third ra 32) = parent of {first_item}, the first commit of run 100")
put("base_commit_subject", git("log", "--format=%s", "-1", base)[:150], f"git log -1 {base}")
put("head_commit", git("rev-parse", "--short", "HEAD").strip(), "git rev-parse --short HEAD")
log = [l for l in git("log", "--format=%h|%s", f"{base}..HEAD").split("\n") if l]
rec = [l for l in log if re.match(r"^[0-9a-f]+\|(Record run \d+:|AD-\S+ run \d+ records:|AD-\S+ \(lượt \d+\):)", l)]
item = [l for l in log if l not in rec]
put("commits_in_window", len(log), f"git log --format=%h|%s {base}..HEAD")
put("commits_records", len(rec), "subjects starting «Record run <n>:» or «<item> run <n> records:»")
put("commits_item", len(item), "all other subjects (sheet, page, code, docs, closing)")
commit_times = {}
for line in git("log", "--format=%h %ct", f"{base}..HEAD").split("\n"):
    if line.strip():
        h, t = line.split()
        commit_times[h] = int(t)
per_run_commits = {n: [] for n in WINDOW_DONE}
for h, ts_ in commit_times.items():
    for d in details:
        lock_dt = datetime.fromisoformat(d["lock_started"])
        rel_dt = datetime.fromisoformat(d["release"])
        if int(lock_dt.timestamp()) - 60 <= ts_ <= int(rel_dt.timestamp()) + 60:
            per_run_commits[d["run"]].append(h)
            break
put("commits_per_run", {str(n): v for n, v in per_run_commits.items()}, "commit times inside the labels lock window of each run")
put("commit_subjects", [l[:160] for l in log], f"git log {base}..HEAD (truncated to 160 chars)")


def tree_size(commit, top):
    files = [l for l in git("ls-tree", "-r", "--name-only", commit, "--", top).split("\n") if l.strip()]
    lines, binary = 0, 0
    for f in files:
        blob = git("show", f"{commit}:{f}")
        if "\ufffd" in blob:  # undecodable (binary) content: counted as a file, not as lines
            binary += 1
            continue
        lines += blob.count("\n") + (0 if blob.endswith("\n") or not blob else 1)
    return {"files": len(files), "lines": lines, "binary_files_skipped_in_line_count": binary}


put("code_size_base", {t: tree_size(base, t) for t in ("app", "migrations", "tests")}, f"git ls-tree -r --name-only + git show per file at {base}")
put("code_size_head", {t: tree_size("HEAD", t) for t in ("app", "migrations", "tests")}, "same at HEAD")


def numstat(*paths):
    rows = [r for r in git("diff", "--numstat", f"{base}..HEAD", "--", *paths).split("\n") if r.strip()]
    return {"files": len(rows), "insertions": sum(int(r.split("\t")[0]) for r in rows if r.split("\t")[0] != "-"),
            "deletions": sum(int(r.split("\t")[1]) for r in rows if r.split("\t")[1] != "-")}


put("diff_by_area", {"code": numstat("app", "migrations", "catalog", "scripts"), "tests": numstat("tests"), "docs": numstat("docs")}, f"git diff --numstat {base}..HEAD by area")
put("diff_all", numstat(), f"git diff --numstat {base}..HEAD")
fp_commits = [l for l in git("log", "--format=%h %s", f"{base}..HEAD", "--", "migrations/registry-runtime.lock.json").split("\n") if l.strip()]
fp_logs = sorted(p.name for p in (W / "logs").iterdir() if p.is_file() and "fp-append" in p.name and any(p.name.startswith(LABELS[n] + "-") for n in WINDOW_DONE))
fp_runs = sorted(n for n in WINDOW_DONE if any(nm.startswith(LABELS[n] + "-") for nm in fp_logs))
put("fingerprint_append_commits", fp_commits, f"git log {base}..HEAD -- migrations/registry-runtime.lock.json")
put("fingerprint_append_logs", fp_logs, "W\\logs names matching a window label + *fp-append*")
put("fingerprint_runs", fp_runs, "runs whose label has an fp-append log")
mig_new = [l for l in git("diff", "--name-only", "--diff-filter=A", f"{base}..HEAD", "--", "migrations/").split("\n") if l.strip()]
put("migrations_added", mig_new, f"git diff --name-only --diff-filter=A {base}..HEAD -- migrations/")

# --- floors at both ends and measured inside the window --------------------------------------------------------------------------------------------------
def floor_of(commit):
    row = next(l for l in text_at(commit, LEDGER).split("\n") if l.startswith("| Sàn test |"))
    tree = re.search(r"trên cây (?:sạch )?`([0-9a-f]+)`", row)
    m = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", row[tree.start():])
    return {"tree": tree.group(1), "collected": int(m.group(1)), "passed": int(m.group(2)), "skipped": int(m.group(3)), "subtests": int(m.group(4))}


put("floor_base", floor_of(base), f"git show {base}:{LEDGER} row «Sàn test»")
put("floor_head", floor_of("HEAD"), f"git show HEAD:{LEDGER} row «Sàn test»")
D_rows = []
for n, line in enumerate(A, 1):
    mm = re.match(r"^\| Bộ mặc định(?:[^|`]*?)cây (?:sạch )?`([0-9a-f]+)`[^|]*?(?:xong lúc|lượt) (\d\d:\d\d) ngày (\d\d)/(\d\d)/\d{4} \| (\d+) phép thử thu thập(?:, (\d+) đạt, (\d+) bỏ qua)?", line)
    if mm:
        D_rows.append({"at": f"{mm.group(2)} ngày {mm.group(3)}/{mm.group(4)}", "dt": datetime(2026, int(mm.group(4)), int(mm.group(3)), int(mm.group(2)[:2]), int(mm.group(2)[3:])),
                       "tree": mm.group(1), "collected": int(mm.group(5)), "passed": int(mm.group(6)) if mm.group(6) else None, "skipped": int(mm.group(7)) if mm.group(7) else None})
san_row = next(l for l in text_at("HEAD", LEDGER).split("\n") if l.startswith("| Sàn test |"))
chain = []
for mm in re.finditer(r"(?:chạy lại ở lượt|Trước đó, lượt) (\d\d:\d\d) ngày (\d\d)/(\d\d)/\d{4} trên cây (?:sạch )?`([0-9a-f]+)`[^|]*?: (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua", san_row):
    chain.append({"at": f"{mm.group(1)} ngày {mm.group(2)}/{mm.group(3)}", "dt": datetime(2026, int(mm.group(3)), int(mm.group(2)), int(mm.group(1)[:2]), int(mm.group(1)[3:])),
                  "tree": mm.group(4), "collected": int(mm.group(5)), "passed": int(mm.group(6)), "skipped": int(mm.group(7))})
w_lo = datetime(2026, 12, 14, 22, 18)
w_hi = prev_rel
in_D = [r for r in D_rows if w_lo <= r["dt"] <= w_hi]
in_chain = [r for r in chain if w_lo <= r["dt"] <= w_hi]
seen, in_win = set(), []
for r in in_chain + in_D:
    k = (r["dt"].strftime("%H:%M %d/%m"), r["tree"])
    if k not in seen:
        seen.add(k)
        in_win.append({k2: v for k2, v in r.items() if k2 != "dt"} | {"source": "Sàn test chain" if r in in_chain else "part D"})
put("floors_measured_in_window", in_win, f"part D «Bộ mặc định» rows + «Sàn test» chain entries with time inside the window ({w_lo} .. {w_hi})")
put("floors_in_window_count", len(in_win), "count of the measurements above")
pg_rows = [(n, line) for n, line in enumerate(A, 1) if line.startswith("| Bộ PostgreSQL đầy đủ")]
put("pg_full_runs_partD_in_window", [{"line": n, "head": line[:170]} for n, line in pg_rows if "lượt 128" in line or "lượt 113" in line], f"part D rows «Bộ PostgreSQL đầy đủ» naming the window runs (128 and 113)")
window_hashes = set(h for v in per_run_commits.values() for h in v)
jour_rows = [(n, line) for n, line in enumerate(A, 1) if line.startswith("| Hành trình") and any(h in line for h in window_hashes)]
put("journey_rows_partD_in_window", [{"line": n, "head": line[:150]} for n, line in jour_rows], "part D rows «Hành trình …» naming a commit of the window runs")
journey_named = {str(d["run"]): len(re.findall("Hành trình Chromium", runs_rows[i][1])) for i, d in enumerate(details) if "Hành trình Chromium" in runs_rows[i][1]}
put("journey_mentions_in_window_rows", journey_named, "journal rows of the window naming «Hành trình Chromium»")

# --- items at both ends ----------------------------------------------------------------------------------------------------------------------------------
def items(commit):
    lines = text_at(commit, LEDGER).split("\n")
    start, end = lines.index("## 7. Hạng mục"), lines.index("## 8. Phiếu hạng mục đang làm")
    res = {}
    for l in lines[start:end]:
        mm = re.match(r"^\| (AD-\d+) \|.*\| (DONE|IN_PROGRESS|OPEN|BLOCKED[A-Z-]*) \|$", l)
        if mm:
            res[mm.group(1)] = mm.group(2)
    return res


it_base, it_head = items(base), items("HEAD")
tally_ = lambda d: {k: sum(1 for v in d.values() if v == k) for k in ("DONE", "OPEN", "IN_PROGRESS", "BLOCKED-OWNER") if k in set(d.values())}
put("items_base", {"total": len(it_base), **tally_(it_base)}, f"git show {base}:{LEDGER} section 7")
put("items_head", {"total": len(it_head), **tally_(it_head)}, f"git show HEAD:{LEDGER} section 7")
closed = sorted(c for c, s in it_head.items() if s == "DONE" and it_base.get(c) != "DONE")
opened = sorted(c for c, s in it_head.items() if s in ("IN_PROGRESS", "DONE") and it_base.get(c) == "OPEN")
put("items_closed_in_window", closed, "section 7 diff base -> HEAD")
put("items_opened_in_window", opened, "section 7 diff base -> HEAD")
lvls = {}
head_lines = text_at("HEAD", LEDGER).split("\n")
for c in closed:
    row = next(l for l in head_lines if l.startswith(f"| {c} |"))
    mm = re.search(r"đóng ở mức (L\d)", row)
    lvls[c] = mm.group(1) if mm else None
put("closed_items_level", lvls, f"git show HEAD:{LEDGER} rows of the closed items")
put("highest_L_of_closed", max((v for v in lvls.values() if v), default=None), "max of the levels above")

# --- usage and model calls over the window ---------------------------------------------------------------------------------------------------------------
USAGE_KEYS = ["MAIN_TOKENS", "MAIN_REQUESTS", "SUBAGENT_TOKENS", "SUBAGENT_REQUESTS", "SUBAGENT_TOOL_USES"]
usage, usage_missing = {}, []
for run in WINDOW_DONE:
    p = W / "evidence" / EVID[run] / f"agents-usage-{run}.txt"
    if not p.exists():
        usage_missing.append(run)
        continue
    d = {}
    for line in p.read_text(encoding="utf-8").split("\n"):
        mm = re.match(r"^(" + "|".join(USAGE_KEYS) + r")=(\d+)$", line.strip())
        if mm:
            d[mm.group(1)] = int(mm.group(2))
    usage[run] = d
put("agents_usage_files", {str(k): v for k, v in usage.items()}, "W\\evidence\\<item>\\agents-usage-<run>.txt")
put("agents_usage_sums", {k: sum(v[k] for v in usage.values()) for k in USAGE_KEYS}, "sums over the usage files above")
put("runs_without_usage_file", usage_missing, f"runs of the window with no usage file ({len(usage_missing)} of 31)")
put("model_calls_product_total", sum(d["model_calls_used"] or 0 for d in details), "sum of closing-facts «calls.used» over the 31 runs (files listed in runs)")
put("model_calls_product_nonzero_runs", [d["run"] for d in details if d["model_calls_used"]], "runs with a non-zero model call count in closing-facts")

# --- process per run -------------------------------------------------------------------------------------------------------------------------------------
tmp_names = sorted(p.name for p in (W / "tmp").iterdir())
logs_all = sorted(p.name for p in (W / "logs").iterdir() if p.is_file())
proc = {}
tmp_entries = {p.name: p.is_dir() for p in (W / "tmp").iterdir()}
for run in WINDOW_DONE:
    lab = LABELS[run]
    ev = W / "evidence" / EVID[run]
    ev_files = sorted(p.name for p in ev.iterdir() if p.is_file() and re.search(rf"(^|[-_.]){run}([-_.]|$)", p.name))
    dry = [n for n in logs_all if n.startswith(lab + "-dry")]
    reh = [n for n in tmp_names if (n.startswith(f"r{run}") and "reh" in n.lower()) or ("reh" in n.lower() and re.match(rf"^r{run}(m|rec)?[-_.]", n))]
    clones = [n for n, isd in tmp_entries.items() if isd and n.startswith(f"r{run}") and "clone" in n.lower()]
    sp = ev / f"spotcheck-{run}.txt"
    mm = re.search(r"RESULT: spot check (\d+) ok, (\d+) red", sp.read_text(encoding="utf-8", errors="replace")) if sp.exists() else None
    ts = ev / f"token-scan-{run}.txt"
    tsm = re.search(r"files scanned (\d+)", ts.read_text(encoding="utf-8")) if ts.exists() else None
    proc[run] = {"label": lab, "dry_logs": len(dry), "rehearsal_names": len(reh), "clone_dirs": len(clones), "evidence_files": len(ev_files),
                 "spotcheck": (f"{mm.group(1)} ok, {mm.group(2)} red" if mm else ("file absent" if not sp.exists() else "no RESULT line")),
                 "token_scan_files": int(tsm.group(1)) if tsm else None, "token_scan_start_end": None}
put("process_per_run", {str(k): v for k, v in proc.items()}, "W\\logs dry logs, top-level W\\tmp names (reh / clone patterns), evidence files carrying the run number, spotcheck-<run>.txt, token-scan-<run>.txt")
put("totals_process", {"dry_logs": sum(v["dry_logs"] for v in proc.values()), "rehearsal_names": sum(v["rehearsal_names"] for v in proc.values()),
                       "clone_dirs": sum(v["clone_dirs"] for v in proc.values()), "evidence_files": sum(v["evidence_files"] for v in proc.values())}, "sums over the 31 runs")
put("token_scan_duration_note", "no token-scan-<run>.txt of the window carries start and end times, so no duration is measurable from them; only the files-scanned counts above", "token-scan files of runs 100..130")

# --- repairs from the full-book readings, sizes, counters, lessons ----------------------------------------------------------------------------------------
lt = next(l for l in text_at("HEAD", LEDGER).split("\n") if l.startswith("| Lượt trước |"))
put("repairs_from_full_reading", re.findall(r"Sửa trong lượt (\d+) nhờ bản đọc trọn sổ", lt), f"git show HEAD:{LEDGER} row «Lượt trước»")
for name, doc in (("ledger", LEDGER), ("archive", ARCHIVE), ("lessons", LESSONS)):
    for tag, rev in (("base", base), ("head", "HEAD")):
        t = text_at(rev, doc)
        put(f"{name}_{tag}_lines", t.count("\n"), f"git show {rev}:{doc}")
        put(f"{name}_{tag}_chars", len(t), f"git show {rev}:{doc}")
lessons_n = lambda rev: sum(1 for l in text_at(rev, LESSONS).split("\n") if re.match(r"^\d+\. ", l))
put("lessons_numbered_base", lessons_n(base), f"git show {base}:{LESSONS}")
put("lessons_numbered_head", lessons_n("HEAD"), f"git show HEAD:{LESSONS}")


def counters(rev):
    res = {}
    for line in text_at(rev, LEDGER).split("\n"):
        mm = re.match(r"^\| (Lượt đã lấy khóa, tính dồn|Trong đó có tiến triển|Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng|Lượt BUSY hoặc BLOCKED: không có khóa|Lượt có tiến triển từ review 8 gần nhất|Lượt có tiến triển từ lần rà 32 gần nhất) \| (\d+) \|", line)
        if mm:
            res[mm.group(1)] = int(mm.group(2))
    return res


put("counters_base", counters(base), f"git show {base}:{LEDGER}")
put("counters_head", counters("HEAD"), f"git show HEAD:{LEDGER}")

# --- roadmap: section 9 at HEAD, modules, roles, workflows, catalog, owner decisions -----------------------------------------------------------------------
led_head = text_at("HEAD", LEDGER).split("\n")
sec9 = "\n".join(led_head[led_head.index("## 9. Milestone hiện tại và tiêu chí"):led_head.index("## 10. Việc thuộc chủ dự án")])
crit = re.findall(r"\((\d)\)", sec9[sec9.index("Tiêu chí của M3"):sec9.index("**M3 chốt")])
put("m3_criteria_listed", sorted(set(crit)), f"git show HEAD:{LEDGER} section 9 block «Tiêu chí của M3» (numbered criteria found: {sorted(set(crit))})")
m3chot = next(l for l in led_head if l.startswith("**M3 chốt"))
put("m3_criteria_state_sentence", m3chot[:400], f"git show HEAD:{LEDGER} section 9, paragraph «M3 chốt …»")
put("ra32_blocks_in_section9", re.findall(r"\*\*Rà 32 \(", sec9), "section 9 headings of the ra 32 blocks (the first block carries no ordinal in its heading)")
put("milestone_rows_section9", [l[:110] for l in led_head if l.startswith("**M1 ·") or l.startswith("**M2 ·") or l.startswith("**M3 ·") or l.startswith("**M3 chốt") or l.startswith("**Tiêu chí của M3") or l.startswith("**Tiêu chí của giai đoạn") or l.startswith("**Khi đóng") or l.startswith("**Báo cáo khi đóng")], "section 9 milestone and criteria paragraph headings")
impl = text_at("HEAD", IMPL).split("\n")
mod_rows = []
in_mod = False
for l in impl:
    if l.startswith("## 49 module"):
        in_mod = True
        continue
    if in_mod and l.startswith("## "):
        break
    mm = re.match(r"^\| ([A-Z]{3}-\d\d[^|]*?) \| ([^|]+) \|", l)
    if in_mod and mm:
        mod_rows.append((mm.group(1).strip(), mm.group(2).strip()))
statuses = {}
for _, s in mod_rows:
    key = s.split(";")[0].strip()
    statuses[key] = statuses.get(key, 0) + 1
put("module_rows_impl_status", {"rows": len(mod_rows), "statuses_as_written": statuses}, f"git show HEAD:{IMPL} table «49 module» (status cell, first clause, as the document writes it)")
put("module_legend_doc", next(l for l in impl if l.startswith("Quy đổi L0–L6"))[:200], f"git show HEAD:{IMPL} section «Cách đọc trạng thái»")
put("roles_sentence", next(l for l in impl if l.startswith("Tất cả **37/37 ID**"))[:260], f"git show HEAD:{IMPL} section «37 vai trò AI»")
put("workflows_sentence", next(l for l in impl if l.startswith("Tất cả **24/24 workflow mẹ**"))[:260], f"git show HEAD:{IMPL} section «24 workflow nghiệp vụ»")
put("charter_scope_row_ledger", next(l for l in led_head if l.startswith("| Phạm vi điều lệ |"))[:400], f"git show HEAD:{LEDGER} section 12 row «Phạm vi điều lệ»")
cat = [l for l in git("ls-tree", "--name-only", "HEAD", "--", "catalog/").split("\n") if l.strip()]
put("catalog_top_level", cat, "git ls-tree --name-only HEAD -- catalog/")
g_rows = []
in_g = False
for l in A:
    if l.startswith("## G."):
        in_g = True
        continue
    if in_g and l.startswith("## "):
        break
    mm = re.match(r"^\| (G-\d+) \| ([^|]*) \| ([^|]*) \| ([^|]*) \|$", l)
    if mm:
        g_rows.append({"code": mm.group(1), "status": mm.group(4).strip(), "issue": mm.group(3).strip()[:200]})
put("part_G_proposals", g_rows, f"git show HEAD:{ARCHIVE} part G table (Mã | Chỗ sửa | Vấn đề | Trạng thái)")
pending = [g for g in g_rows if g["status"] == "Chờ duyệt"]
put("owner_decisions_open_count", len(pending) + 3, "pending part G proposals + the three XD rows of section 10 (XD-01, XD-02, XD-03 đến XD-05)")
put("owner_decisions_open_list", [{"code": g["code"], "issue": g["issue"]} for g in pending] + [
    {"code": "XD-01", "issue": "Sao lưu ngoài ổ đĩa (section 10 row)"},
    {"code": "XD-02", "issue": "Model mạnh hơn và phần cứng (section 10 row)"},
    {"code": "XD-03 đến XD-05", "issue": "Pilot nghiệp vụ, tích hợp marketing, production (section 10 row)"}], "part G pending rows + section 10 second table rows")

# --- additions requested by the main session of run 131 -----------------------------------------------------------------------------------
dec = lambda x: f"{x:.1f}".replace(".", ",")
put("window_size", 32, "31 completed runs (100..130) + the writing run 131")
put("progressed_runs", 32, "all 32 runs of the window are recorded «có tiến triển» (no failure and no lockless run among them)")
put("runs_failed_in_window", facts["counters_head"]["Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng"] - facts["counters_base"]["Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng"],
    "counter «Trong đó thất bại…» at the base and at HEAD (2 -> 2)")
put("lock_total_hours_text", dec(facts["lock_total_min"] / 60), "lock_total_min / 60, one decimal, comma")
put("lock_mean_text", dec(facts["lock_mean_min"]), "lock_mean_min, one decimal, comma")
put("runs_over_30_count", len(facts["runs_over_30_min"]), "len(runs_over_30_min)")
put("runs_over_60_count", len(facts["runs_over_60_min"]), "len(runs_over_60_min)")
put("closed_items_text", ", ".join(facts["items_closed_in_window"]), "items_closed_in_window joined with «, »")
put("model_calls_runs_measured", sum(1 for d in details if d["model_calls_used"] is not None), "runs of the window with a closing-facts-<run>.json")
put("fingerprint_append_count", len(facts["fingerprint_runs"]), "len(fingerprint_runs)")
cs32 = len([l for l in log if re.match(r"^[0-9a-f]+\|AD-\S+ run \d+ sheet:", l)])
put("commits_sheet", cs32, "window commit subjects starting «<item> run <n> sheet:»")
put("commits_code_or_docs", facts["commits_item"] - cs32, "commits_item - commits_sheet")
put("code_files_changed_after_128", len([l for l in git("diff", "--name-only", "b17a914", "HEAD", "--", "app", "migrations").split("\n") if l.strip()]),
    "git diff --name-only b17a914 HEAD -- app migrations (expected 0: the full PostgreSQL measurement of run 128 is still current)")
put("open_owner_decisions_text", ", ".join(d["code"] for d in facts["owner_decisions_open_list"]), "owner_decisions_open_list codes joined with «, »")

facts["_sources"] = src
out.write_text(json.dumps(facts, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("written", out)
