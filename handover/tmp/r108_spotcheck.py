"""Run 108: read the committed records of run 108 back with commands of their own (Git, the ledger, the archive, the lessons, the
logs, the evidence folder and the memory note) and compare them with what the run measured. Every expectation is read from Git, from
the run's own fact files or from another row; nothing is typed from memory. Prints ok / FAIL per check and exits 1 when one failed.
Usage: r108_spotcheck.py <repo> <W> <memory dir>"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W, MEM = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
results = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def text_at(commit, name):
    return git("show", f"{commit}:{name}").replace("\r\n", "\n")


def row(rows, prefix):
    hits = [r for r in rows if r.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


def check(name, ok):
    results.append((name, bool(ok)))
    print(("ok   " if ok else "FAIL ") + name)


LEDGER, ARCHIVE, LESSONS = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"
PREV = "HEAD~2"  # HEAD~1 is the document commit: it touched the module document only (checked below)
led, led_old = text_at("HEAD", LEDGER), text_at(PREV, LEDGER)
arc, arc_old = text_at("HEAD", ARCHIVE), text_at(PREV, ARCHIVE)
les, les_old = text_at("HEAD", LESSONS), text_at(PREV, LESSONS)
R, RO = led.split("\n"), led_old.split("\n")
F = json.loads((E / "closing-facts-108.json").read_text(encoding="utf-8"))
AT, DAY = F["at"], F["day"]
LOCK_AT = re.search(r"T(\d\d:\d\d):\d\d$", F["lock"]).group(1)
D, K, N, RG, WD = F["doc"], F["counts"], F["facts"], F["registry"], F["wording"]
WROTE = re.search(r"ledger lines (\d+), archive lines (\d+), lesson lines (\d+), problems (\d+)", (W / "logs" / "AD-60o-write.out").read_text(encoding="utf-8"))
assert WROTE and WROTE.group(4) == "0", WROTE
LINES = tuple(int(x) for x in WROTE.group(1, 2, 3))
# --- Git and the lock ---------------------------------------------------------------------------------------------------------------------
check("HEAD equals the backup and the tree is clean", git("rev-parse", "HEAD").strip() == (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() and not git("status", "--porcelain").strip())
check("the records commit touches the three record documents only and its subject names run 108",
      sorted(git("show", "--name-only", "--format=", "HEAD").split()) == sorted([ARCHIVE, LEDGER, LESSONS]) and git("log", "-1", "--format=%s").startswith("AD-60 run 108 records:"))
check("the commit before the records is the document commit of this run (one file, subject of the module documentation)",
      git("show", "--name-only", "--format=", "HEAD~1").split() == ["docs/INFLUENCE-OPERATIONS.md"] and git("rev-parse", "--short", "HEAD~1").strip().startswith(F["head"]["head"])
      and git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-60 module documentation:"))
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", "HEAD").strip().split("\n") if line.strip()}
STAT = lambda name: numstat.get(name, (0, 0))  # a commit that does not touch a document counts as (0, 0), so a wrong commit fails a check instead of stopping the script
check(f"numstat of the records commit equals the summary line of the real write: ledger {LINES[0]} changed, archive {LINES[1]} added, lessons {LINES[2]} added",
      LINES[2] == 1 and STAT(LEDGER) == (LINES[0], LINES[0]) and STAT(ARCHIVE) == (LINES[1], 0) and STAT(LESSONS) == (LINES[2], 0))
check("no lock file is left", not (W / "lab" / "RUN.lock").exists())
token = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-60o-run-begin.out").read_text(encoding="utf-8", errors="replace")).group(1)
check("the token of the run is in none of the committed documents", token not in led + arc + les + text_at("HEAD", "docs/INFLUENCE-OPERATIONS.md"))
since = git("diff", "--name-only", "0a26104", "HEAD").split()
check(f"code tree equals the tree of the floor 0a26104: {len(F['files_since_floor'])} files changed since it, all under docs/, the same list as the fact file",
      sorted(since) == sorted(F["files_since_floor"]) and since and all(n.startswith("docs/") for n in since))
document = text_at("HEAD", "docs/INFLUENCE-OPERATIONS.md")
check("the module document at HEAD has the line count and the five headings of the fact file",
      len(document.rstrip("\n").split("\n")) == D["lines"] and [line[3:] for line in document.split("\n") if line.startswith("## ")] == D["headings"])
check("the document check on disk states the numbers of the fact file", f"RESULT: names {D['names_ok']}/{D['names_total']}; statement checks {D['statements_ok']} ok, {D['statements_failed']} failed" in (E / "doccheck-108.txt").read_text(encoding="utf-8"))


# --- protected sections and untouched rows ------------------------------------------------------------------------------------------------
def sections(text):
    out, name = {}, None
    for line in text.split("\n"):
        m = re.match(r"^## (\d+)\. ", line)
        if m:
            name = m.group(1)
        if name is not None:
            out[name] = out.get(name, "") + line + "\n"
    return out


S, SO = sections(led), sections(led_old)
check("sections 1, 3, 4, 5, 6, 10 identical to the commit before the records", all(S[n] == SO[n] for n in ("1", "3", "4", "5", "6", "10")))
check("only sections 0, 7, 8 and 12 changed", sorted(n for n in S if n in SO and S[n] != SO[n]) == ["0", "12", "7", "8"] and set(S) == set(SO))
check("the floor row, «Kiểm thử», «Milestone» and «Fingerprint runtime» are unchanged", all(row(R, p) == row(RO, p) for p in ("| Sàn test |", "| Kiểm thử |", "| Milestone |", "| Fingerprint runtime |")))
items = [r for r in R if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
check("62 items: DONE 24, OPEN 34, IN_PROGRESS 1, BLOCKED-OWNER 3; the AD-60 row gained the document and stays IN_PROGRESS",
      (len(items), tally["DONE"], tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 24, 34, 1, 3) == (F["items"]["total"], F["items"]["done"], tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"])
      and row(R, "| AD-60 |") != row(RO, "| AD-60 |") and row(R, "| AD-60 |").rstrip().endswith("còn mã lối rút lại và nút «Rút lại», dòng MKT-14 và đóng L3 | IN_PROGRESS |")
      and f"tài liệu module `docs/INFLUENCE-OPERATIONS.md` ở `{D['code']}` (lượt {AT} ngày {DAY}: {D['names_ok']}/{D['names_total']} tên đối chiếu với mã bằng script" in row(R, "| AD-60 |"))
# --- counters, schedule --------------------------------------------------------------------------------------------------------------------
labels_rows = ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
               "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")
new = [int(row(R, f"| {label} |").split("|")[2].strip()) for label in labels_rows]
old = [int(row(RO, f"| {label} |").split("|")[2].strip()) for label in labels_rows]
check("counters 108 / 106 / 2 / 27 / 1 / 9: lock, progress, review and ra-32 counters +1, failed and lockless unchanged",
      new == F["counters_after"] == [108, 106, 2, 27, 1, 9] and new == [old[0] + 1, old[1] + 1, old[2], old[3], old[4] + 1, old[5] + 1] and new[1] + new[2] == new[0])
lich, lich_old = row(R, "| Lịch |"), row(RO, "| Lịch |")
REV_OLD = re.search(r"review 8 gần nhất ở đầu lượt .*?dời thêm một lượt\) \|", lich_old).group(0)
check("«Lịch»: the review and ra 32 sentences are those of the commit before the records", REV_OLD in lich and REV_OLD.startswith("review 8 gần nhất ở đầu lượt 06:26 ngày 15/12/2026 (lần thứ 13), lần thứ 14 mở ở đầu lượt 115 "))
CLAUSE = f"`active` ở đầu lượt {F['facts']['prev']} và lượt {F['run']} (lượt {F['run']} mở lúc {LOCK_AT}, {F['gap']} phút sau khi lượt {F['facts']['prev']} nhả khóa lúc {F['prev_release']}), lượt thứ {F['facts']['ordinal']} liên tiếp"
WRONG = f"`active` ở đầu lượt {F['facts']['lich_wrong']} và lượt {F['facts']['prev']} (lượt {F['facts']['prev']} mở lúc "
check("«Lịch»: the repaired clause names runs 107 and 108 with the lock start, the gap, the release of run 107 and the twentieth consecutive arrival; the wrong clause is gone",
      CLAUSE in lich and WRONG not in lich and lich.count("`active` ở đầu lượt ") == 1 and f"(lần kiểm gần nhất {DAY} lúc {F['app']['app']['checked']})" in lich)
check("positive control of the repair: the wrong clause (105 and 107) IS in the commit before the records", WRONG in lich_old and CLAUSE not in lich_old)
check("«Lịch»: totals one hundred and eight with a lock, one hundred and six with progress, twenty-seven without a lock",
      "Một trăm tám lượt định kỳ có khóa tính đến lượt này; trong đó một trăm sáu lượt có tiến triển" in lich and "hai mươi bảy lượt không có khóa" in lich and "Một trăm bảy lượt" not in lich)
check("counter note row unchanged (review 13, its write time)", row(R, "| Lượt có tiến triển từ review 8 gần nhất |").split("|")[3] == row(RO, "| Lượt có tiến triển từ review 8 gần nhất |").split("|")[3]
      and "Sau review quản trị lần thứ 13" in row(R, "| Lượt có tiến triển từ review 8 gần nhất |"))
# --- archive -------------------------------------------------------------------------------------------------------------------------------
A, AO = arc.split("\n"), arc_old.split("\n")
table = [i for i, line in enumerate(A) if re.match(r"^\| 2026-12-1[45], \d\d:\d\d đến \d\d:\d\d \| ", line)]
table_old = [i for i, line in enumerate(AO) if re.match(r"^\| 2026-12-1[45], \d\d:\d\d đến \d\d:\d\d \| ", line)]
j = A[table[0]]
cells = [c.strip() for c in j.split(" | ")]
check(f"the archive gained exactly {LINES[1]} lines", STAT(ARCHIVE) == (LINES[1], 0) and len(A) - len(AO) == LINES[1])
check("the journal row of run 108 is the first row of the run table with six cells, the lock start and the write time of the labels",
      j.startswith(f"| 2026-12-15, {LOCK_AT} đến {AT} | AD-60 | Tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho `AD-09` và `AD-60` (`{D['code']}`, {D['lines']} dòng, ")
      and j.count(" | ") == 5 and cells[-1].startswith(f"Lượt {F['next_run']}: mã của lối rút lại (migration v7) và nút «Rút lại» |")
      and f"lượt thứ {F['facts']['ordinal']} liên tiếp, mở {F['gap']} phút sau khi lượt 107 nhả khóa" in j and "không gọi mô hình" in j and cells[3] == f"`{D['code']}` (tài liệu) và commit sổ của lượt này")
check("the journal row states the repair, the registry time of the reader's second finding and the blocker row",
      f"Sửa lỗi ghi sổ của lượt 107 ở dòng «Lịch» ({F['facts']['lich_wrong']} thành {F['facts']['lich_right']}" in j and f"giờ sửa của tệp registry của khóa runtime là {RG['registry_written']}, trong lượt {RG['fp_run']} giữ khóa {RG['fp_run_start']} đến {RG['fp_run_end']}" in j
      and f"dòng thứ hai của bảng blocker ở mục {F['facts']['blocker_section']} có {F['facts']['blocker_cells']} ô cho {F['facts']['blocker_cols']} cột" in j and f"({WD['uses_timed']} chỗ)" in j)
check("the next row of the table is the journal row of run 107 (first row of the table before this commit)", len(table) >= 2 and len(table_old) >= 1 and A[table[1]] == AO[table_old[0]] and AO[table_old[0]].startswith("| 2026-12-15, 06:02 đến 06:26 | AD-60 | Review quản trị lần thứ 13"))
m = [line for line in A if line.startswith("| Tài liệu module `docs/INFLUENCE-OPERATIONS.md`, cây")]
check("one measurement row with two cells: document, write time, names, and the counts recomputed from the code",
      len(m) == 1 and m[0].count(" | ") == 1 and m[0].startswith(f"| Tài liệu module `docs/INFLUENCE-OPERATIONS.md`, cây `{D['code']}`, lượt {AT} ngày {DAY}; kiểm bằng `$W/tmp/r108_doccheck.py` | {D['lines']} dòng, ")
      and f"{D['names_ok']}/{D['names_total']} tên trong tài liệu có trong mã" in m[0]
      and f"{K['routes_brief']} route của brief, {K['routes_execution']} route của pha thực thi, {K['rls']} bảng bật RLS, {K['policies']} chính sách dòng, {K['triggers']} trigger, {K['tests']} hàm phép thử API, {K['journeys']} hành trình Chromium" in m[0])
check("the heading of review 13 is still there once and nothing above the run table was removed",
      sum(line.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 13) ·") for line in A) == 1 and A[:table[0]] == AO[:table_old[0]])
# --- lessons --------------------------------------------------------------------------------------------------------------------------------
numbered = [line for line in les.split("\n") if re.match(r"^\d+\. ", line)]
numbered_old = [line for line in les_old.split("\n") if re.match(r"^\d+\. ", line)]
check("lessons grow by one and the new one is about names taken by script and a reader's claim checked by command",
      len(numbered) == len(numbered_old) + 1 and numbered[:-1] == numbered_old and numbered[-1].startswith(f"{len(numbered)}. Khi viết tài liệu module, lấy mọi tên từ mã bằng script")
      and f"giờ sửa của tệp registry của khóa runtime là {RG['registry_written']}" in numbered[-1] and f"({WD['uses_timed']} chỗ ở {WD['rows_with_convention']} dòng sổ; một chỗ khác ghi số lượt)" in numbered[-1])
# --- the handoff rows of the ledger --------------------------------------------------------------------------------------------------------
check("«Lượt trước» describes run 108", row(R, "| Lượt trước |").startswith(f"| Lượt trước | Lượt định kỳ 2026-12-15, {LOCK_AT} đến {AT}: `AD-60` (IN_PROGRESS), không gọi mô hình. Tài liệu module `docs/INFLUENCE-OPERATIONS.md` cho `AD-09` và `AD-60`")
      and "Sửa lỗi ghi sổ của lượt 107 ở dòng «Lịch» (105 thành 106)" in row(R, "| Lượt trước |"))
hd, vk, cp = row(R, "| Hạng mục đang làm |"), row(R, "| Việc kế |"), row(R, "**Checkpoint cho lượt kế")
NEXT = f"Việc kế: lượt {F['next_run']} lấy khóa bằng mã `AD-60` và viết mã của lối rút lại (migration v7 của dòng influence, yêu cầu ở trường 8 của phiếu)"
check("«Hạng mục đang làm» and «Việc kế» hand over to run 109 (withdrawal code) and no longer open run 108",
      NEXT in hd and NEXT in vk and f"lượt {F['run']} lấy khóa" not in hd + vk + cp and "lượt kế nữa: cập nhật dòng MKT-14 ở hai tệp trạng thái rồi đóng AD-60 ở mức L3 trong lab" in hd
      and f"tài liệu module `docs/INFLUENCE-OPERATIONS.md` ở `{D['code']}` từ lượt {AT} ngày {DAY}" in hd)
VK_REV = re.search(r"Review quản trị lần thứ 13 viết ở đầu lượt 107 .*?dời thêm một lượt\);", row(RO, "| Việc kế |"))
check("«Việc kế»: its review sentence (its own wording, not the one of «Lịch») is unchanged, the model list names r108.py",
      VK_REV is not None and VK_REV.group(0) in vk and "`$W/tmp/r108.py` cho lượt viết tài liệu module của một hạng mục đã mở kèm sửa một dòng sổ, " in vk)
ke = row(R, "| Kế tiếp |")
check("«Kế tiếp» ends with the segment of run 108", ke.rstrip().endswith(f"; Lượt {F['run']} ({AT}): tài liệu module `docs/INFLUENCE-OPERATIONS.md` của `AD-09` và `AD-60` (`{D['code']}`; {D['names_ok']}/{D['names_total']} tên đối chiếu với mã bằng script), sửa «Lịch» của lượt 107 (105 thành 106), không đổi mã, không chạy test |"))
for part, ok in (
        ("written at the run's time with the priority of run 109 and the document", cp.startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt {F['next_run']} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `docs/INFLUENCE-OPERATIONS.md` ở `{D['code']}`;")),
        ("next review at 115 and the next ra 32 at 131", "Lần review 8 kế (lần thứ 14) ở đầu lượt 115, lần rà 32 kế (lần thứ tư) ở đầu lượt 131" in cp),
        ("schedule clause names runs 107 and 108", f"`active` ở đầu lượt {F['facts']['prev']} và lượt {F['run']} (sau chuỗi" in cp),
        ("schedule checked at 109", "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 109, không tự tạo lịch mới." in cp),
        ("step (3) follows the withdrawal code", "(3) sau mã của lối rút lại (chi tiết ở trường 8 của phiếu:" in cp)):
    check(f"checkpoint: {part}", ok)
check("checkpoint: the carried list for the owner or the next ra 32 holds the short blocker row and the wording «ghi ở lượt»",
      f"dòng thứ hai của bảng blocker ở mục {F['facts']['blocker_section']} có {F['facts']['blocker_cells']} ô cho {F['facts']['blocker_cols']} cột" in cp and "cách ghi «ghi ở lượt» kèm giờ nghĩa là giờ ghi trong lượt, không phải nhãn của một lượt" in cp)
blk = [r for r in R if r.startswith("| Một dòng của ma trận còn phần chưa có phép thử")]
head_blk = row(R, "| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |")
check("the blocker row itself is left as recorded (4 cells in a 5-column table, second data row, section 11)",
      len(blk) == 1 and blk[0].count(" | ") == F["facts"]["blocker_cells"] - 1 and head_blk.count(" | ") == F["facts"]["blocker_cols"] - 1 and R[R.index(head_blk) + 3] == blk[0]
      and [int(re.match(r"## (\d+)\.", r).group(1)) for r in R[:R.index(head_blk)] if re.match(r"## \d+\.", r)][-1] == F["facts"]["blocker_section"])
reg = repo / "migrations" / "registry-runtime.lock.json"
REG_STAMP = datetime.fromtimestamp(reg.stat().st_mtime)
check("the registry file still carries the minute the ledger names for the last fingerprint (the reader's second finding)",
      REG_STAMP.strftime("%H:%M:%S") == RG["registry_written"] and f"fingerprint mới nhất `{F['fingerprint']['fingerprints'][0]}` ghi ở lượt {RG['registry_written'][:5]} ngày {REG_STAMP:%d/%m/%Y}" in row(R, "| Fingerprint runtime |"))
# --- the sheet of AD-60: fields 10, 11, 14 and 15 grow, the others are untouched ------------------------------------------------------------
def sheet(text, code):
    lines = text.split("\n")
    s = next(i for i, line in enumerate(lines) if line.startswith(f"### {code} · "))
    e = next(i for i in range(s + 1, len(lines)) if lines[i].startswith(("### ", "## ")))
    return {re.match(r"^\| (\d+)\. ", lines[i]).group(1): lines[i] for i in range(s, e) if re.match(r"^\| \d+\. ", lines[i])}


SN, SO_SN = sheet(led, "AD-60"), sheet(led_old, "AD-60")
check("AD-60 sheet: only fields 10, 11, 14 and 15 changed, each by the growth of the fact file; field 8 (withdrawal requirement) untouched",
      sorted(k for k in SN if SN[k] != SO_SN[k]) == ["10", "11", "14", "15"] and set(SN) == set(SO_SN) and {k: len(SN[k]) - len(SO_SN[k]) for k in SN} == F["grown"]
      and "rút lại" in SN["8"] and SN["10"].rstrip().endswith("Chưa làm: mã của lối rút lại một kết quả đã khai và nút «Rút lại» của trang, dòng MKT-14 ở hai tệp trạng thái và đóng L3. |"))
check("field 15 ends with the carried limits and holds the handoff of run 108; field 11 states that no test ran",
      SN["15"].rstrip().endswith("Giới hạn mang theo không đổi: trang chưa rút lại được kết quả đã khai; chưa có API liệt kê nhân viên của tenant cho editor. |")
      and f"Bàn giao từ lượt {F['run']}: tài liệu module ở `{D['code']}`; lỗi ghi sổ của lượt 107 ở dòng «Lịch» đã sửa (105 thành 106). Lượt {F['next_run']} lấy khóa" in SN["15"]
      and f"Lượt {F['run']}: không chạy test (không đổi mã, không đổi phép thử; cây mã bằng cây của sàn `0a26104`)" in SN["11"] and f"{D['names_ok']}/{D['names_total']} tên trong tài liệu có trong mã" in SN["11"])
segment = SN["14"][SN["14"].index(f"Thêm lượt {F['run']}:"):]
named = re.findall(r"\$W/evidence/AD-60/([A-Za-z0-9._-]+)", segment) + re.findall(r"`([A-Za-z]+-" + str(F["run"]) + r"\.txt)`", segment)  # full paths and bare names of the segment
check(f"every evidence file that field 14 names for run 108 exists ({len(named)} names)", len(named) >= 6 and len(set(named)) == len(named) and all((E / n).is_file() for n in named))
check("the sheet of AD-35 is untouched", sheet(led, "AD-35") == sheet(led_old, "AD-35"))
# --- logs, evidence, memory -------------------------------------------------------------------------------------------------------------------
rel = (W / "logs" / "AD-60o-release.log").read_text(encoding="utf-8")
check("release log: own token matched, released by run-end, no lock after", "token của lượt này khớp token trong tệp khóa: yes" in rel and "run-status sau đó: run lock: none" in rel and "không gọi run-revoke" in rel)
lab = dict(line.split("=", 1) for line in (E / "labels-108.txt").read_text(encoding="utf-8").strip().split("\n"))
check("labels agree with the release log, the ledger and the lock start of the fact file", lab["RELEASE"] in rel and f"Lượt định kỳ {lab['DAY']}, {lab['STARTED']} đến {lab['AT']}:" in row(R, "| Lượt trước |")
      and lab["AT"] == AT and lab["STARTED"] == LOCK_AT and lab["DAY"] == "2026-12-15")
check("close receipt of run 108 equals the release log", (E / "close-receipt-108.txt").read_text(encoding="utf-8").strip() == rel[rel.index(next(line for line in rel.split("\n") if line.startswith("=== ") and not line.startswith("=== Lượt "))):].strip())
guard = (E / "guard-108.log").read_text(encoding="utf-8")
check("guard log: the four sections changed, archive additions, token scan clean, counters of the run",
      "sections changed: ['## 0. Trạng thái hiện tại', '## 7. Hạng mục', '## 8. Phiếu hạng mục đang làm', '## 12. Bảng điều khiển và chi phí']" in guard
      and f"archive numstat: 0 removed, {LINES[1]} added" in guard and "token and secret scan of the diff: clean" in guard and "counters [108, 106, 2, 27, 1, 9] | items 62 | DONE 24" in guard)
scan = (E / "token-scan-108.txt").read_text(encoding="utf-8")
check("token scan of the folder is clean: only the run-begin record holds the token", scan.rstrip().endswith("SCAN clean") and "files holding the token 1 ['logs/AD-60o-run-begin.out']" in scan)
meta = json.loads((E / "agent-108-metadata.json").read_text(encoding="utf-8"))
wrapped = (W / "tmp" / "r108-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while wrapped and wrapped[-1] == "":  # the count of the reader: every wrapped line, empty ones inside the file included; trailing empty ones dropped
    wrapped.pop()
check("the reader's report and usage are on disk (the wrapped line count equals the fact file; the reader answered while the lock was under half an hour old)",
      (E / "agent-108-read.txt").read_text(encoding="utf-8").startswith(f"LINES READ: {F['lines']}") and len(wrapped) == F["lines"] and "totalTokens" in meta and "prompt" not in meta
      and 0 < F["agent_age"] <= 30 and 0 < meta["totalDurationMs"] <= (F["agent_age"] + 1) * 60000)
check("model calls of the run: 0 before and after", F["calls"]["calls"] == {"before": 0, "after": 0, "used": 0} and "model calls after: 0" in (W / "logs" / "AD-60o-model-after.txt").read_text(encoding="utf-8"))
note = (MEM / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
bullets = [line for line in note.split("\n") if line.startswith("- Current state after run ")]
check("memory note: one state bullet, for run 108, without the stale repair instruction", len(bullets) == 1 and bullets[0].startswith(f"- Current state after run {F['run']} (") and "OPEN RECORD ERROR, to repair FIRST" not in bullets[0] and "NEXT (run 108" not in bullets[0])
failed = [name for name, ok in results if not ok]
print(f"RESULT: spotcheck-108: {len(results) - len(failed)} ok, {len(failed)} failed")
sys.exit(1 if failed else 0)
