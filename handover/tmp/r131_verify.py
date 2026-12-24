"""Run 131, read-only: independent verification of r131-review-facts.json and r131-ra32-facts.json. Written from scratch, sharing
no code with the two fact scripts: lock minutes are recomputed from the raw label strings by hand arithmetic (seconds of day with
a day rollover) instead of datetime objects; commit counts come from `git rev-list --count` with and without --extended-regexp
--grep; sums are recomputed from the JSON per-run lists and, where possible, re-extracted from the files with different regexes;
the items, floors, counters, lessons and sizes are recounted with different parsing (split by cells, splitlines). One line per
checked number: «OK <key> <value>» or «MISMATCH <key> <a> <b>»; exit 1 on any mismatch.
Usage: r131_verify.py <repo> <W> <review json> <ra32 json>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, rj, aj = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
R = json.loads(rj.read_text(encoding="utf-8"))
A32 = json.loads(aj.read_text(encoding="utf-8"))
results = []


def ok(key, value):
    results.append(("OK", key, value))


def check(key, a, b, tol=0):
    if isinstance(a, list) and isinstance(b, list) and tol:
        good = len(a) == len(b) and all(abs(x - y) <= tol for x, y in zip(a, b))
    else:
        good = (a == b) if tol == 0 else (abs(a - b) <= tol)
    results.append(("OK" if good else "MISMATCH", key, a if good else f"{a} vs {b}"))


def sh(*args):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout


def g(*args):
    return sh("git", "-C", str(repo), *args)


def daysec(hhmmss):
    p = hhmmss.split(":")
    s = int(p[0]) * 3600 + int(p[1]) * 60 + (int(p[2]) if len(p) > 2 else 0)
    return s


# ============================== review 8 no. 16 (window 123..130) ==============================
assert R["window"] == list(range(123, 131))
ok("review.window", "123..130")
check("review.head_commit", R["head_commit"], g("rev-parse", "--short", "HEAD").strip())
# lock minutes recomputed from the raw label strings, no datetime objects
tot = 0
for d in R["runs"]:
    run, item = d["run"], ("AD-61" if d["run"] == 130 else "AD-59")
    txt = (W / "evidence" / item / f"labels-{run}.txt").read_text(encoding="utf-8")
    ls = dict(re.findall(r"^([A-Z_0-9]+)=(.*)$", txt, re.M))
    if "HOLD_SECONDS" in ls:
        mins = int(round(int(ls["HOLD_SECONDS"]) / 60))
        lock = ls["LOCK_STARTED"]
        rel = ls["RELEASE"]
        day = lock[:10]
        diff = (daysec(ls["RELEASE"]) - daysec(lock[11:])) // 60
        if diff < 0:
            diff += 1440
        check(f"review.hold_from_lock_release.run{run}", mins, diff, tol=1)
    else:
        day = ls["DAY"]
        diff = daysec(ls["RELEASE"]) - daysec(ls["STARTED"])
        if diff < 0:
            diff += 86400
        mins = int(round(diff / 60))
    check(f"review.hold_minutes.run{run}", d["hold_minutes_labels"], mins, tol=1)
    tot += d["hold_minutes_labels"]
check("review.lock_total_min", R["lock_total_min"], tot)
check("review.lock_longest_min", R["lock_longest_min"], max(d["hold_minutes_labels"] for d in R["runs"]))
check("review.lock_shortest_min", R["lock_shortest_min"], min(d["hold_minutes_labels"] for d in R["runs"]))
check("review.runs_over_30", len(R["runs_over_30_min"]), sum(1 for d in R["runs"] if d["hold_minutes_labels"] > 30))
check("review.runs_over_60", len(R["runs_over_60_min"]), sum(1 for d in R["runs"] if d["hold_minutes_labels"] > 60))
# journal minutes via a different extraction: take the line at the recorded archive_line, parse its head independently,
# and assert the label appears in that line
arch = g("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
lines_arch = arch.split("\n")
jtot = 0
for d in R["runs"]:
    row = lines_arch[d["archive_line"] - 1]
    assert row.startswith("| 2026-12-"), (d["run"], row[:80])
    m = re.match(r"\| (2026-12-\d\d), (\d\d:\d\d) đến (\d\d:\d\d) \|", row)
    dm = daysec(m.group(3)) - daysec(m.group(2))
    if dm < 0:
        dm += 1440
    check(f"review.journal_minutes.run{d['run']}", d["journal_minutes"], dm // 60, tol=2)
    jtot += d["journal_minutes"]
check("review.lock_total_min_journal", R["lock_total_min_journal"], jtot, tol=2)
# gaps recomputed from the label strings
rel_prev = None
gaps = []
for d in R["runs"]:
    run, item = d["run"], ("AD-61" if d["run"] == 130 else "AD-59")
    ls = dict(re.findall(r"^([A-Z_0-9]+)=(.*)$", (W / "evidence" / item / f"labels-{run}.txt").read_text(encoding="utf-8"), re.M))
    lock = ls.get("LOCK_STARTED", ls.get("STARTED"))
    rel = ls["RELEASE"]
    if rel_prev is not None:
        locksec = daysec(lock[-8:] if len(lock) > 8 else lock)
        diff = locksec - rel_prev
        if diff < 0:
            diff += 86400
        gaps.append(diff // 60)
    rel_prev = daysec(rel)
check("review.gaps_min", R["gaps_min"], gaps, tol=1)
check("review.gap_smallest", R["gap_smallest_min"], min(gaps), tol=1)
check("review.gap_largest", R["gap_largest_min"], max(gaps), tol=1)
# commits via rev-list
base = R["base_commit"]
check("review.base_commit", base, g("rev-parse", "--short", R["commit_subjects"][-1].split("|")[0] + "^").strip())
check("review.commits_in_window", R["commits_in_window"], int(g("rev-list", "--count", f"{base}..HEAD").strip()))
nrec = int(g("rev-list", "--count", "--extended-regexp", r"--grep=^AD-.* run [0-9]+ records:", f"{base}..HEAD").strip())
check("review.commits_records", R["commits_records"], nrec)
check("review.commits_item", R["commits_item"], R["commits_in_window"] - nrec)
# clone directories recounted as real directories starting with the run number
cl2 = len([p for p in (W / "tmp").iterdir() if p.is_dir() and re.match(r"r(12[3-9]|130)", p.name) and "clone" in p.name.lower()])
check("review.clone_dirs_total", R["totals_process"]["clone_dirs"], cl2)
per_run_total = sum(len(v) for v in R["commits_per_run"].values())
check("review.commits_per_run_sum", per_run_total, R["commits_in_window"])
# fingerprints and migrations
fps = [p.name for p in (W / "logs").iterdir() if p.is_file() and "fp-append" in p.name and re.match(r"AD-59[j-o]|AD-61a", p.name)]
check("review.fingerprint_append_logs", len(R["fingerprint_append_logs"]), len(fps))
nmig = [l for l in g("diff", "--name-status", f"{base}..HEAD", "--", "migrations/").split("\n") if l.startswith("A\t")]
check("review.migrations_added", len(R["migrations_added"]), len(nmig))
# commits_records recounted over SUBJECTS only (rev-list --grep searches whole messages, which over-counts here)
subs = [l for l in g("log", "--format=%s", f"{base}..HEAD").split("\n") if l.strip()]
nrec_s = len([s for s in subs if re.match(r"^AD-\S+ run \d+ records:", s)])
check("review.commits_records_subjects", R["commits_records"], nrec_s)
# floors: different parse of the Sàn row
led_head = g("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
san = [l for l in led_head.split("\n") if l.startswith("| Sàn test |")][0]
nums = re.search(r"trên cây (?:sạch )?`([0-9a-f]+)`[^|]*?: (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua", san)
check("review.floor_head.tree", R["floor_head"]["tree"], nums.group(1))
check("review.floor_head.collected", R["floor_head"]["collected"], int(nums.group(2)))
check("review.floor_head.passed", R["floor_head"]["passed"], int(nums.group(3)))
check("review.floor_head.skipped", R["floor_head"]["skipped"], int(nums.group(4)))
led_base = g("show", f"{base}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
sanb = [l for l in led_base.split("\n") if l.startswith("| Sàn test |")][0]
numsb = re.search(r"trên cây (?:sạch )?`([0-9a-f]+)`[^|]*?: (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua", sanb)
check("review.floor_base.tree", R["floor_base"]["tree"], numsb.group(1))
check("review.floor_base.collected", R["floor_base"]["collected"], int(numsb.group(2)))
# items recounted by cell split
def items2(commit):
    led = g("show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
    sec = led[led.index("## 7. Hạng mục"):led.index("## 8. Phiếu hạng mục đang làm")]
    res = {}
    for l in sec:
        cells = [c.strip() for c in l.split("|")]
        if len(cells) >= 4 and re.fullmatch(r"AD-\d+", cells[1]) and cells[-2] in ("DONE", "OPEN", "IN_PROGRESS", "BLOCKED-OWNER", "BLOCKED-TECHNICAL", "DROPPED"):
            res[cells[1]] = cells[-2]
    return res


ib, ih = items2(base), items2("HEAD")
check("review.items_base.total", R["items_base"]["total"], len(ib))
check("review.items_head.total", R["items_head"]["total"], len(ih))
check("review.items_head.DONE", R["items_head"].get("DONE", 0), sum(1 for v in ih.values() if v == "DONE"))
check("review.items_head.OPEN", R["items_head"].get("OPEN", 0), sum(1 for v in ih.values() if v == "OPEN"))
check("review.items_head.IN_PROGRESS", R["items_head"].get("IN_PROGRESS", 0), sum(1 for v in ih.values() if v == "IN_PROGRESS"))
check("review.items_closed", len(R["items_closed_in_window"]), sum(1 for c, v in ih.items() if v == "DONE" and ib.get(c) != "DONE"))
# usage sums recomputed from the per-run JSON lists
for k in ("MAIN_TOKENS", "MAIN_REQUESTS", "SUBAGENT_TOKENS", "SUBAGENT_REQUESTS", "SUBAGENT_TOOL_USES"):
    check(f"review.usage_sum.{k}", R["agents_usage_sums"][k], sum(v[k] for v in R["agents_usage"].values()))
files_present = sorted(int(k) for k in R["agents_usage"])
check("review.usage_files_present", len(files_present), len([p for p in (W / "evidence" / "AD-59").iterdir() if re.fullmatch(r"agents-usage-1(2[5-9]).txt", p.name)]) + len([p for p in (W / "evidence" / "AD-61").iterdir() if p.name == "agents-usage-130.txt"]))
# model calls: re-extract from the closing facts text
tot_calls = 0
for d in R["runs"]:
    txt = (W / "evidence" / ("AD-61" if d["run"] == 130 else "AD-59") / f"closing-facts-{d['run']}.json").read_text(encoding="utf-8")
    tot_calls += int(re.search(r'"used":\s*(\d+)', txt).group(1))
check("review.model_calls_product_total", R["model_calls_product_total"], tot_calls)
# process totals recomputed with different patterns
dry = len([p for p in (W / "logs").iterdir() if p.is_file() and re.match(r"AD-59[i-o]-dry|AD-61a-dry", p.name)])
check("review.dry_logs_total", R["totals_process"]["dry_logs"], dry)
sp_ok = 0
for d in R["runs"]:
    p = W / "evidence" / ("AD-61" if d["run"] == 130 else "AD-59") / f"spotcheck-{d['run']}.txt"
    if p.exists():
        txt = p.read_text(encoding="utf-8", errors="replace")
        mm = re.search(r"RESULT: spot check (\d+) ok, (\d+) red", txt)
        val = R["process_per_run"][str(d["run"])]["spotcheck"]
        if mm:
            check(f"review.spotcheck.run{d['run']}", val, f"{mm.group(1)} ok, {mm.group(2)} red")
        else:
            nok = len(re.findall(r"^ok\b", txt, re.M))
            nred = len(re.findall(r"^red\b", txt, re.M))
            if val.startswith(f"{nok} ok, {nred} red"):
                ok(f"review.spotcheck.run{d['run']}", f"{nok} ok, {nred} red (counted lines, no RESULT line)")
            else:
                results.append(("MISMATCH", f"review.spotcheck.run{d['run']}", f"{val} vs {nok} ok lines, {nred} red lines"))
        sp_ok += 1
ok("review.spotcheck_files_found", sp_ok)
# errata counted differently: lines with «đính chính» in the first two cells, inside the line span of the window's journal rows
jr_lines = [d["line"] for d in R["journal_rows"]]
err = [n for n, l in enumerate(lines_arch, 1) if l.startswith("| 2026-") and "đính chính" in "|".join(l.split("|")[:3])]
region = [n for n in err if min(jr_lines) - 2 <= n <= max(jr_lines) + 4]
check("review.erratum_rows_in_window", len(R["erratum_rows_in_window"]), len(region))
check("review.erratum_lines", sorted(d["line"] for d in R["erratum_rows_in_window"]), sorted(region))
# sizes recounted via splitlines
for name, doc in (("ledger", "docs/AMC-AUTO-DEV-LEDGER.md"), ("archive", "docs/AMC-AUTO-DEV-ARCHIVE.md"), ("lessons", "docs/AMC-AUTO-DEV-LESSONS.md")):
    check(f"review.{name}_head_lines", R[f"{name}_head_lines"], len(g("show", f"HEAD:{doc}").splitlines()), tol=1)
    check(f"review.{name}_base_lines", R[f"{name}_base_lines"], len(g("show", f"{base}:{doc}").splitlines()), tol=1)
check("review.lessons_numbered_head", R["lessons_numbered_head"], len([l for l in g("show", "HEAD:docs/AMC-AUTO-DEV-LESSONS.md").splitlines() if re.match(r"\d+\. ", l)]))
# counters re-extracted by cell split
def counters2(commit):
    res = {}
    names = ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
             "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")
    for l in g("show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n"):
        cells = [c.strip() for c in l.split("|")]
        if len(cells) >= 3 and cells[0] == "" and cells[-1] == "":
            inner = cells[1:-1]
            if len(inner) >= 2 and inner[0] in names and inner[1].isdigit():
                res[inner[0]] = int(inner[1])
    return res


cb, ch = counters2(base), counters2("HEAD")
for k, v in ch.items():
    check(f"review.counters_head.{k[:25]}", R["counters_head"].get(k), v)
check("review.counters_head_pairs", len(R["counters_head"]), len(ch))
check("review.counters_base_pairs", len(R["counters_base"]), len(cb))
# the keys added for the main session, checked against independent re-derivations
check("review.this_run", R["this_run"], 131)
check("review.gaps_text", R["gaps_text"], ", ".join(str(x) for x in R["gaps_min"][:-1]) + " và " + str(R["gaps_min"][-1]))
check("review.lock_total_hours_text", R["lock_total_hours_text"], f"{R['lock_total_min'] / 60:.1f}".replace(".", ","))
check("review.lock_mean_text", R["lock_mean_text"], f"{sum(d['hold_minutes_labels'] for d in R['runs']) / 8:.1f}".replace(".", ","))
row128 = lines_arch[438]
check("review.pg_full_128.passed", R["pg_full_128"]["passed"], int(re.search(r": (\d+) đạt, (\d+) lỗi", row128).group(1)))
check("review.pg_full_128.collected", R["pg_full_128"]["collected"], int(re.search(r"`[0-9a-f]+` \((\d+) phép thử thu thập\)", row128).group(1)))
check("review.pg_full_128.journal_end", R["pg_full_128"]["journal_end"], re.search(r"chạy ở lượt \d\d:\d\d đến (\d\d:\d\d)", row128).group(1))
subs_r = [l for l in g("log", "--format=%s", f"{base}..HEAD").split("\n") if l.strip()]
check("review.commits_sheet", R["commits_sheet"], len([s for s in subs_r if re.match(r"^AD-\S+ run \d+ sheet:", s)]))
check("review.commits_code_or_docs", R["commits_code_or_docs"], R["commits_item"] - R["commits_sheet"])
check("review.charter", (R["charter"]["modules"], R["charter"]["roles"], R["charter"]["workflows"]), (49, 37, 24))
_ll = led_head.replace("\r\n", "\n").split("\n")
_s8 = _ll[_ll.index("## 8. Phiếu hạng mục đang làm"):_ll.index("## 9. Milestone hiện tại và tiêu chí")]
_k61 = next(i for i, l in enumerate(_s8) if l.startswith("### AD-61"))
check("review.fields", R["fields"], len([l for l in _s8[_k61:] if re.match(r"^\| \d+\. ", l)]))

# ============================== ra 32 no. 4 (window 100..131) ==============================
assert A32["window_runs_completed"] == list(range(100, 131))
ok("ra32.window_completed", "100..130 (+ run 131 the writing run)")
check("ra32.head_commit", A32["head_commit"], g("rev-parse", "--short", "HEAD").strip())
# counter rule: re-extract at three decisive commits via rev-list
def rec_by_revlist(run):
    for pat in (f"^Record run {run}:", f"^AD-.* run {run} records:", f"^AD-.* [(]lượt {run}[)]:"):
        h = g("rev-list", "--extended-regexp", f"--grep={pat}", "--max-count=1", "HEAD").strip()
        if h:
            return g("rev-parse", "--short", h).strip()
    return None


for run, expect in ((99, 0), (106, 7), (107, 8), (130, 31)):
    c = rec_by_revlist(run)
    v = int(re.search(r"\| Lượt có tiến triển từ lần rà 32 gần nhất \| (\d+) \|", g("show", f"{c}:docs/AMC-AUTO-DEV-LEDGER.md")).group(1))
    check(f"ra32.counter_at_run{run}_records", A32["ra32_counter_at_records_commits"][str(run)]["value"], v)
check("ra32.counter_value_at_head", A32["ra32_counter_value_at_head"], int(ch["Lượt có tiến triển từ lần rà 32 gần nhất"]))
check("ra32.increments_all_one", sum(A32["ra32_counter_increment_per_run"].values()), 31)
# lock totals recomputed from raw labels
tot32 = 0
for d in A32["runs"]:
    run = d["run"]
    folders = ["AD-60", "AD-54", "AD-59", "AD-61"]
    txt = None
    for f in folders:
        p = W / "evidence" / f / f"labels-{run}.txt"
        if p.exists():
            txt = p.read_text(encoding="utf-8")
            break
    ls = dict(re.findall(r"^([A-Z_0-9]+)=(.*)$", txt, re.M))
    if "HOLD_SECONDS" in ls:
        mins = int(round(int(ls["HOLD_SECONDS"]) / 60))
    elif "LOCK_STARTED" in ls:
        diff = daysec(ls["RELEASE"]) - daysec(ls["LOCK_STARTED"])
        if diff < 0:
            diff += 1440
        mins = int(round(diff / 60))
    else:
        diff = daysec(ls["RELEASE"]) - daysec(ls["STARTED"])
        if diff < 0:
            diff += 86400
        mins = int(round(diff / 60))
    check(f"ra32.hold_minutes.run{run}", d["hold_minutes_labels"], mins, tol=1)
    tot32 += d["hold_minutes_labels"]
check("ra32.lock_total_min", A32["lock_total_min"], tot32)
check("ra32.runs_over_60", len(A32["runs_over_60_min"]), sum(1 for d in A32["runs"] if d["hold_minutes_labels"] > 60))
check("ra32.commits_in_window", A32["commits_in_window"], int(g("rev-list", "--count", f"{A32['base_commit']}..HEAD").strip()))
nrec32 = len([s for s in [l for l in g("log", "--format=%s", f"{A32['base_commit']}..HEAD").split("\n") if l.strip()]
              if re.match(r"^(Record run \d+:|AD-\S+ run \d+ records:|AD-\S+ \(lượt \d+\):)", s)])
check("ra32.commits_records", A32["commits_records"], nrec32)
check("ra32.commits_per_run_sum", sum(len(v) for v in A32["commits_per_run"].values()), A32["commits_in_window"])
# review-only runs re-derived from the closing facts text
rev_only = sorted(int(re.search(r"closing-facts-(\d+)\.json", str(p)).group(1)) for f in ("AD-60", "AD-54", "AD-59", "AD-61")
                  for p in (W / "evidence" / f).iterdir() if p.is_file() and p.name.startswith("closing-facts-")
                  and re.search(r'"kind":\s*"review8 only', p.read_text(encoding="utf-8", errors="replace")))
check("ra32.review_only_runs", A32["review_only_runs_since_ra32_3"], rev_only)
# items recounted
ib32 = items2(A32["base_commit"])
check("ra32.items_base.total", A32["items_base"]["total"], len(ib32))
check("ra32.items_head.DONE", A32["items_head"].get("DONE", 0), sum(1 for v in ih.values() if v == "DONE"))
check("ra32.items_closed", len(A32["items_closed_in_window"]), sum(1 for c, v in ih.items() if v == "DONE" and ib32.get(c) != "DONE"))
check("ra32.items_opened", len(A32["items_opened_in_window"]), sum(1 for c, v in ih.items() if v in ("IN_PROGRESS", "DONE") and ib32.get(c) == "OPEN"))
# model calls over the window re-extracted
tot32c = 0
for d in A32["runs"]:
    for f in ("AD-60", "AD-54", "AD-59", "AD-61"):
        p = W / "evidence" / f / f"closing-facts-{d['run']}.json"
        if p.exists():
            tot32c += int(re.search(r'"used":\s*(\d+)', p.read_text(encoding="utf-8")).group(1))
            break
check("ra32.model_calls_product_total", A32["model_calls_product_total"], tot32c)
for k in ("MAIN_TOKENS", "SUBAGENT_TOKENS", "SUBAGENT_TOOL_USES"):
    check(f"ra32.usage_sum.{k}", A32["agents_usage_sums"][k], sum(v[k] for v in A32["agents_usage_files"].values()))
check("ra32.usage_files_count", len(A32["agents_usage_files"]), 31 - len(A32["runs_without_usage_file"]))
# floors re-parsed
b32 = A32["base_commit"]
san32 = [l for l in g("show", f"{b32}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n") if l.startswith("| Sàn test |")][0]
n32 = re.search(r"trên cây (?:sạch )?`([0-9a-f]+)`[^|]*?: (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua", san32)
check("ra32.floor_base.tree", A32["floor_base"]["tree"], n32.group(1))
check("ra32.floor_base.collected", A32["floor_base"]["collected"], int(n32.group(2)))
check("ra32.floor_head.collected", A32["floor_head"]["collected"], int(nums.group(2)))
# M3 criteria recounted
led_all = led_head.replace("\r\n", "\n").split("\n")
sec9 = "\n".join(led_all[led_all.index("## 9. Milestone hiện tại và tiêu chí"):led_all.index("## 10. Việc thuộc chủ dự án")])
blk = sec9[sec9.index("Tiêu chí của M3"):sec9.index("**M3 chốt")]
check("ra32.m3_criteria_listed", A32["m3_criteria_listed"], sorted(set(re.findall(r"\((\d)\)", blk))))
check("ra32.m3_criteria_count", len(A32["m3_criteria_listed"]), 5)
check("ra32.ra32_blocks_in_section9", len(A32["ra32_blocks_in_section9"]), len(re.findall(r"\*\*Rà 32 \(", sec9)))
# code size recounted (file counts via rev-list? no: ls-tree with a different listing call)
for top in ("app", "migrations", "tests"):
    nb = len(g("ls-tree", "-r", b32, "--", top).strip().split("\n"))
    nh = len(g("ls-tree", "-r", "HEAD", "--", top).strip().split("\n"))
    check(f"ra32.code_size_base.{top}.files", A32["code_size_base"][top]["files"], nb)
    check(f"ra32.code_size_head.{top}.files", A32["code_size_head"][top]["files"], nh)
# lessons and counters
check("ra32.lessons_numbered_head", A32["lessons_numbered_head"], len([l for l in g("show", "HEAD:docs/AMC-AUTO-DEV-LESSONS.md").splitlines() if re.match(r"\d+\. ", l)]))
for k, v in ch.items():
    check(f"ra32.counters_head.{k[:25]}", A32["counters_head"].get(k), v)
check("ra32.counters_head_pairs", len(A32["counters_head"]), len(ch))
# tally arrivals in the ra32 window recounted by string compare
tally = [l for l in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").split("\n") if l.strip()]
inw = [l for l in tally if "2026-12-14T22:04" <= l[:16] and l[:16] <= "2026-12-18T11:21"]
check("ra32.tally_lines_in_window", A32["tally_lines_in_window"], len(inw))
check("ra32.arrivals_without_lock", A32["arrivals_without_lock_in_window"], len(inw))
# runs measured = 31, window list constant
check("ra32.runs_measured", len(A32["runs"]), 31)
ok("ra32.run131_note", A32["window_run_writing_the_review"])

bad = [r for r in results if r[0] == "MISMATCH"]
for kind, key, val in results:
    print(f"{kind} {key} {val}")
print(f"--- {len(results) - len(bad)} OK, {len(bad)} MISMATCH of {len(results)} checks")
sys.exit(1 if bad else 0)
