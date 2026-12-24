"""Run 73, read-only: the read-back spot check from the committed files after the records commit, the backup and the release.
Every expected text is built from the closing facts (never typed as a number): the full-suite measurement, the counters, the item
table, the checkpoint, the stage report and the three rows of the archive, the lesson, the sheet of AD-19, the evidence folder,
the token scan, the line endings and the absence of the token from the committed documents. Nothing secret is printed.
Usage: r73_spotcheck.py <repo> <W> <records commit>"""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

repo, W, HEAD = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
EV = W / "evidence" / "AD-19"
F = json.loads((EV / "closing-facts-73.json").read_text(encoding="utf-8"))
FR = F["full_run"]
CNT = FR["counts"]
P, FA, SK, SU, EXIT, WALL = CNT["passed"], CNT["failed"], CNT["skipped"], CNT["subtests"], FR["exit"], FR["wall_seconds"]
SECS = f"{float(FR['seconds']):.2f}".replace(".", ",")
MIN = FR["wall_minutes"]
S, E, TREE, DAY, AT, LOCK = FR["started"][:5], FR["ended"][:5], FR["tree"], F["day"], F["at"], F["started"]
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def load(name):
    return (repo / "docs" / name).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def row(lines, prefix):
    found = [x for x in lines if x.startswith(prefix)]
    return found[0] if len(found) == 1 else None


L, A, LESS = load("AMC-AUTO-DEV-LEDGER.md"), load("AMC-AUTO-DEV-ARCHIVE.md"), load("AMC-AUTO-DEV-LESSONS.md")
check("HEAD is the records commit", git("rev-parse", "--short=7", "HEAD") == HEAD, git("rev-parse", "--short=7", "HEAD"))
check("the tree is clean", git("status", "--porcelain") == "", git("status", "--porcelain")[:200])
check("the backup holds HEAD", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7] == HEAD)
full = row(L, "| Bộ đầy đủ có PostgreSQL |") or ""
MEAS = f"chạy ở lượt {S} đến {E} ngày {DAY} trên cây `{TREE}` (kết thúc giai đoạn bốn module trong sandbox, sau AD-06 đến AD-09): "
NUMS = f"{P} đạt, {FA} lỗi, {SK} bỏ qua, 0 xfail, {SU} subtest đạt ({SECS} s theo pytest, {WALL} s theo đồng hồ; mã thoát {EXIT}). "
check("the full-suite row starts with this run's measurement", full.startswith("| Bộ đầy đủ có PostgreSQL | Mặc định có nhánh PostgreSQL đầy đủ (`AMC_TEST_PG=1`), lược đồ 27, cơ sở dữ liệu lab; " + MEAS + NUMS), full[:260])
check("the full-suite row names this run's evidence and the skipped tests", "`$W/evidence/AD-19/`" in full and "`$W/logs/AD-19a-pg-full.log`" in full
      and all(f"`{a}:{b}` ({n})" in full for a, b, n in FR["skipped_at"]), str(FR["skipped_at"]))
check("the full-suite row keeps the previous measurement and marks its own history", "Lần trước (AD-55): chạy ở lượt 01:08 đến 01:55 ngày 13/12/2026 trên cây `d70af2d` (sau M3; AD-55): " in full
      and "Ghi chú của từng lượt trước lần chạy ở lượt " in full)
check("no ledger line says the suite takes «khoảng 43 phút»", not any("khoảng 43 phút" in x for x in L))
check("no ledger line calls the 01:08 run the latest", not any("lần gần nhất ở lượt 01:08 ngày 13/12/2026" in x for x in L))
r1 = row(L, "| Từ lược đồ 27, cổng khởi động") or ""
check("section 11: the schema-27 row", f"Bộ test đầy đủ trên PostgreSQL (khoảng {MIN} phút theo đồng hồ) đã chạy lại với lược đồ 27, lần gần nhất ở lượt {S} đến {E} ngày {DAY} khi kết thúc giai đoạn bốn module" in r1
      and f"Bộ PostgreSQL đầy đủ chạy lại ở lượt {S} đến {E} ngày {DAY} trên cây `{TREE}` khi kết thúc giai đoạn bốn module: {P} đạt, {FA} lỗi, {SK} bỏ qua, {SU} subtest đạt ({SECS} s)" in r1
      and "bộ đầy đủ chạy lại ở mỗi lần kết thúc giai đoạn)" in r1)
r2 = row(L, "| Bộ test đầy đủ trên PostgreSQL mất") or ""
check("section 11: the duration row", r2.startswith(f"| Bộ test đầy đủ trên PostgreSQL mất khoảng {MIN} phút theo đồng hồ ({WALL} s ở lần gần nhất), chỉ chạy lúc kết thúc giai đoạn |")
      and r2.endswith(f"chạy lại ở lượt {S} đến {E} ngày {DAY} khi kết thúc giai đoạn bốn module (cây `{TREE}`); lần sau ở giai đoạn kế tiếp |") and r2.count(" | ") == 3, r2[-200:])
r3 = row(L, "| Ba phép thử chạy mã của revision lịch sử không khởi động được trên lược đồ 27") or ""
check("section 11: the row of the known failures", f"Vẫn đỏ ở lần chạy gần nhất, lượt {S} ngày {DAY} khi kết thúc giai đoạn bốn module ({len(FR['failed'])} phép thử)" in r3
      and len(FR["failed"]) == 3 and not FR["new_failures"])
kt = row(L, "| Kiểm thử |") or ""
check("section 12: the test row", f"lần gần nhất ở lượt {S} đến {E} ngày {DAY} trên cây `{TREE}` khi kết thúc giai đoạn bốn module ({P} đạt, {FA} lỗi (" in kt
      and "lần trước: lượt 01:08 ngày 13/12/2026, cây `d70af2d` (1090 đạt, 3 lỗi thuộc AD-44, 4 bỏ qua)." in kt)
st = row(L, "| Sàn test |") or ""
check("section 0: the floor row", f"số đo gần nhất ở dòng «Bộ đầy đủ có PostgreSQL» (chạy lại ở lượt {S} ngày {DAY})" in st
      and f"Bộ PostgreSQL đầy đủ chạy lần gần nhất ở lượt {S} đến {E} ngày {DAY} trên cây `{TREE}` khi kết thúc giai đoạn bốn module ({P} đạt, {FA} lỗi, {SK} bỏ qua). Trước đó," in st)
gd = row(L, "| Giai đoạn |") or ""
check("section 12: the stage row", f"giai đoạn bốn module đã kết thúc ở lượt {AT} ngày {DAY}" in gd and "còn kết thúc giai đoạn" not in gd and "việc hiện tại là AD-19 rồi AD-56;" in gd)
counters = []
for label in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
              "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"):
    found = re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", "\n".join(L), re.M)
    counters.append(int(found.group(1)) if found else None)
check("the six counters", counters == F["counters"] == [73, 72, 1, 12, 6, 7], str(counters))
items = [x for x in L if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", x)]
tally = Counter(re.search(r"\| (DONE|OPEN|IN_PROGRESS|BLOCKED-OWNER) \|$", x.rstrip()).group(1) for x in items)
check("the item table", (len(items), tally["DONE"], tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (F["items"]["total"], F["items"]["done"], 61 - 19 - 1 - 3, 1, 3) == (61, 19, 38, 1, 3), str(tally))
check("AD-19 is the only item in progress", [x.split(" | ")[0] for x in items if x.rstrip().endswith("| IN_PROGRESS |")] == ["| AD-19"])
check("the three new items are open and named in the facts", all(any(x.startswith(f"| {code} |") and x.rstrip().endswith("| OPEN |") for x in items) for code in ("AD-58", "AD-59", "AD-60"))
      and F["items"]["added"] == ["AD-58", "AD-59", "AD-60"])
check("the item summary row", row(L, "| Hạng mục của vòng tự động |") == "| Hạng mục của vòng tự động | 61 hạng mục (AD-00 đến AD-60): DONE 19, OPEN 38, IN_PROGRESS 1, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |")
cp = next((x for x in L if x.startswith("**Checkpoint cho lượt kế (ghi lúc")), "")
check("the checkpoint is for run 74 with review 9, then AD-19", cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt 74 mở đầu bằng review quản trị lần thứ 9 (sổ định lần này mở ở lượt 74, ")
      and "rồi tiếp tục `AD-19`" in cp and "`$W/tmp/r73.py` cho lượt kết thúc giai đoạn" in cp and "`$W/tmp/r72_guard.py`" in cp)
check("the model list is not doubled in the checkpoint or in «Việc kế»", cp.count("(mẫu: `$W/tmp/") == 1 and (row(L, "| Việc kế |") or "").count("(mẫu: `$W/tmp/") == 1
      and (row(L, "| Việc kế |") or "").count("`$W/tmp/r73.py` cho lượt kết thúc giai đoạn") == 1)
check("no stale wording in the ledger", not any(p in x for x in L for p in ("còn kết thúc giai đoạn", "mở bằng phiếu ở mục 8 sau báo cáo đó", "Việc kế: kết thúc giai đoạn", "lập hạng mục riêng khi bắt đầu")))
lt = row(L, "| Lượt trước |") or ""
check("the previous-run row", f"Lượt định kỳ 2026-12-13, {LOCK} đến {AT}: `AD-19` (IN_PROGRESS), không gọi mô hình. Kết thúc giai đoạn bốn module trong sandbox: " in lt and f"{P} đạt, {FA} lỗi (" in lt,
      (f"Lượt định kỳ 2026-12-13, {LOCK} đến {AT}: `AD-19` (IN_PROGRESS), không gọi mô hình. Kết thúc giai đoạn bốn module trong sandbox: " in lt, f"{P} đạt, {FA} lỗi (" in lt, lt[:200]))
i_rep = next((n for n, x in enumerate(A) if x.startswith("**Báo cáo kết thúc giai đoạn bốn module trong sandbox")), None)
i_m3 = next((n for n, x in enumerate(A) if x.startswith("**Báo cáo đóng milestone M3")), None)
i_rev = next((n for n, x in enumerate(A) if x.startswith("**Review quản trị")), None)
check("the stage report sits above the M3 report and below the review blocks", None not in (i_rep, i_m3, i_rev) and i_rev < i_rep < i_m3, str((i_rev, i_rep, i_m3)))
rep = A[i_rep:i_m3] if i_rep is not None and i_m3 is not None else []
check("the report's heading", rep[:1] == [f"**Báo cáo kết thúc giai đoạn bốn module trong sandbox · đóng lúc {AT} ngày {DAY} · mức L3 trong phòng lab, chưa nghiệm thu nghiệp vụ (L4).**"])
check("the report's eight questions, conclusion and challenges", all(any(x.startswith(p) for x in rep) for p in ("**1. ", "**2. ", "**3. ", "**4. ", "**5. ", "**6. ", "**7. ", "**8. ", "**Kết luận.**", "**Thách thức dành cho người phản biện ở mức giai đoạn.**")))
check("the report's suite numbers and the count of its lines", any(x.startswith(f"**2. Bộ đầy đủ có PostgreSQL.** Trên cây `{TREE}`, {S} đến {E}: {P} đạt, {FA} lỗi (") for x in rep)
      and len(rep) == F["report_lines"] + 1, (len(rep), F["report_lines"]))
jr = [x for x in A if x.startswith(f"| 2026-12-13, {LOCK} đến {AT} | AD-19 |")]
check("one journal row with six cells", len(jr) == 1 and jr[0].count(" | ") == 5 and f"({S} đến {E}): {P} đạt, {FA} lỗi (" in jr[0])
dc = [x for x in A if x.startswith(f"| {DAY} | ")]
check("two decisions of this run, six cells each", any("Lập ba hạng mục AD-58, AD-59 và AD-60" in x and x.count(" | ") == 5 for x in dc) and any("chạy với `-rs`" in x and x.count(" | ") == 5 for x in dc))
ms = [x for x in A if x.startswith(f"| Bộ mặc định có nhánh PostgreSQL đầy đủ, cây `{TREE}`, lượt {S} đến {E} ngày {DAY} |")]
check("one measurement row with two cells", len(ms) == 1 and ms[0].count(" | ") == 1 and f"{P} đạt, {FA} lỗi (" in ms[0]
      and f", {SK} bỏ qua, 0 xfail, {SU} subtest đạt ({SECS} s theo pytest, {WALL} s theo đồng hồ; mã thoát {EXIT})" in ms[0])
numbered = [x for x in LESS if re.match(r"^\d+\. ", x)]
check("the last lesson is 121 and is this run's", len(numbered) == 121 and numbered[-1].startswith("121. ") and "chạy với `-rs`" in numbered[-1])
h = [n for n, x in enumerate(L) if x.startswith("### AD-19 · ")]
sh = L[h[0]:next(n for n in range(h[0] + 1, len(L)) if L[n].startswith(("### ", "## ")))] if len(h) == 1 else []
check("the sheet of AD-19: fields 14 and 15 grew", any(x.startswith("| 15. Stop, rollback, handoff |") and f"Lượt {AT} ngày {DAY}: mở phiếu trong lúc bộ đầy đủ chạy ở nền" in x for x in sh)
      and any(x.startswith("| 14. Required evidence |") and "`closing-facts-73.json`, `summary-lines-73.txt`" in x for x in sh))
check("the evidence folder holds this run's files", all((EV / n).exists() and (EV / n).stat().st_size > 0 for n in ("inventory.json", "full-run.json", "closing-facts-73.json", "summary-lines-73.txt", "tools-sha256.txt")))
check("the evidence lists the tools of this run", all(name in (EV / "tools-sha256.txt").read_text(encoding="utf-8") for name in ("r73.py", "r73_brief.py", "r73_inventory.py", "r62_parse.py", "r72_guard.py")))
fr2 = json.loads((EV / "full-run.json").read_text(encoding="utf-8"))
check("the suite's JSON equals the ledger numbers and names the three known failures only", (fr2["counts"]["passed"], fr2["counts"]["failed"], fr2["counts"]["skipped"], fr2["wall_seconds"], fr2["tree"]) == (P, FA, SK, WALL, TREE)
      and sorted(fr2["failed"]) == sorted(FR["known"]) == sorted(F["full_run"]["known"]))
check("the provisional files are not in the evidence folder", not (EV / "full-run.provisional.json").exists(), "full-run.provisional.json is still there")
scan = (W / "logs" / "AD-19a-token-scan.log").read_text(encoding="utf-8", errors="replace")
check("the token scan is clean", "SCAN clean" in scan)
raw, rawa = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_bytes(), (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_bytes()
check("the ledger and the archive keep CRLF only", raw.count(b"\n") == raw.count(b"\r\n") and rawa.count(b"\n") == rawa.count(b"\r\n"))
begin = (W / "logs" / "AD-19a-run-begin.out").read_text(encoding="utf-8", errors="replace")
tok = re.search(r"token=(\S+)", begin)
joined = "\n".join(L) + "\n".join(A) + "\n".join(LESS)
check("the token is in none of the three committed documents", tok is not None and tok.group(1) not in joined and tok.group(1) not in json.dumps(F))
for n, (name, ok, detail) in enumerate(results, start=1):
    print(("ok | " if ok else "FAIL | ") + f"{n} | {name}" + ("" if ok else " | " + str(detail)[:300]))
bad = [name for name, ok, _ in results if not ok]
print(f"RESULT: {len(results) - len(bad)} ok, {len(bad)} failed" + ("" if not bad else " | " + "; ".join(bad)))
sys.exit(1 if bad else 0)
