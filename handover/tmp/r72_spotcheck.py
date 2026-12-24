"""Run 72, read-only: read the records back from the committed files and compare each fact with `closing-facts-72.json`, the logs
and Git; nothing is typed by hand. The needles live in this file because they hold Vietnamese letters.
Usage: r72_spotcheck.py <repo> <W> <out log>"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
F = json.loads((W / "evidence" / "AD-09" / "closing-facts-72.json").read_text(encoding="utf-8"))
ok = []


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def check(name, condition, detail=""):
    ok.append((name, bool(condition)))
    print(("ok   " if condition else "FAIL ") + name + ("" if condition else " | " + str(detail)[:300]))


LEDGER, ARCHIVE, LESSONS = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"
ledger = (repo / LEDGER).read_text(encoding="utf-8").replace("\r\n", "\n")
archive = (repo / ARCHIVE).read_text(encoding="utf-8").replace("\r\n", "\n")
lessons = (repo / LESSONS).read_text(encoding="utf-8").replace("\r\n", "\n")
status = (repo / "docs" / "IMPLEMENTATION_STATUS.md").read_text(encoding="utf-8")
trace = (repo / "docs" / "PR9-TRACEABILITY.md").read_text(encoding="utf-8")
AT, DAY, CODE, DOCS, RECORDS = F["at"], F["day"], F["code"], "4983d31", git("rev-parse", "--short=7", "HEAD")
check("HEAD is the records commit, tree clean", git("status", "--porcelain") == "" and RECORDS == git("rev-parse", "--short=7", "HEAD"), RECORDS)
check("three commits of the run", [h for h in git("log", "--format=%h", "-3").split()] == [RECORDS, DOCS, CODE], git("log", "--format=%h", "-3"))
check("code commit holds the eight files of the page", sorted(git("show", "--name-only", "--format=", CODE).split()) == sorted([
    "app/static/app.js", "app/static/design-system.css", "app/static/index.html", "app/static/interface-icons.svg", "app/static/screens.js", "app/static/influence-desk.css",
    "app/static/influence-desk.js", "tests/browser_influence.py"]))
check("docs commit holds the two module docs", sorted(git("show", "--name-only", "--format=", DOCS).split()) == ["docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"])
check("records commit holds ledger, archive and lessons", sorted(git("show", "--name-only", "--format=", RECORDS).split()) == sorted([LEDGER, ARCHIVE, LESSONS]))
check("closing facts name the code and the records head", F["head"] == CODE and F["prev_code"] == "3164b91" and F["run"] == 72)
rows = ledger.split("\n")


def row(prefix):
    found = [line for line in rows if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


labels = ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại", "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")
values = [int(re.search(rf"\| {re.escape(label)}[^|]*\| (\d+) \|", "\n".join(ledger.split("## 1.")[0].splitlines())).group(1)) for label in labels]
check("six counters", values == F["counters"] == [72, 71, 1, 12, 5, 6], values)
items = re.findall(r"^\| (AD-[0-9A-Z]+) \|.*\| (DONE|OPEN|IN_PROGRESS|BLOCKED-\w+|DROPPED) \|$", ledger, flags=re.M)
check("item rows and DONE", len(items) == 58 and sum(1 for _, state in items if state == "DONE") == 19 and dict(items)["AD-09"] == "DONE" and not [c for c, s in items if s == "IN_PROGRESS"], (len(items), F["items"]))
check("item summary row", f"| Hạng mục của vòng tự động | 58 hạng mục (AD-00 đến AD-57): DONE 19, OPEN 36, IN_PROGRESS 0, BLOCKED 3 (AD-35, AD-49, AD-50; chờ chủ dự án) |" in rows)
check("item row of AD-09", row("| AD-09 |").endswith("phiếu và thách thức phản biện ở lưu trữ phần E | DONE |") and "còn giao diện và phần đóng" not in row("| AD-09 |"))
section8 = ledger.split("## 8.")[1].split("## 9.")[0].split("\n")
check("no sheet of AD-09 in section 8 (the sheet of AD-35 stays)", "### AD-09 " not in ledger and not any(line.startswith("| 1. Task ID | AD-09.") for line in section8)
      and all(line.startswith("### AD-35 ") for line in section8 if line.startswith("### ")), [line[:40] for line in section8 if line.startswith("### ")])
check("current item row", row("| Hạng mục đang làm |").startswith("| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: AD-09 (MKT-14 PR & Influence trong sandbox) đóng ở mức L3 trong lab ở lượt " + AT + " ngày " + DAY))
check("previous run row", row("| Lượt trước |").startswith(f"| Lượt trước | Lượt định kỳ 2026-12-13, {F['started']} đến {AT}: `AD-09` (DONE), không gọi mô hình.") and f"(`{DOCS}`)" in row("| Lượt trước |") and f"(`{CODE}`)" in row("| Lượt trước |"))
check("checkpoint", row("**Checkpoint cho lượt kế").startswith(f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt 73 lấy khóa với mã `AD-19`") and "$W/tmp/r72_guard.py" in row("**Checkpoint cho lượt kế") and row("**Checkpoint cho lượt kế").endswith("không tự tạo lịch mới."))
check("fingerprint row", "Trong lượt 70 fingerprint được ghi trước mỗi lần chạy migrate của lab" in row("| Fingerprint runtime |") and F["fingerprint"] in row("| Fingerprint runtime |"))
D = F["default"]
SECONDS = str(D["seconds"]).replace(".", ",")
check("floor row", f"chạy lại ở lượt {AT} ngày {DAY} trên cây `{CODE}`" in row("| Sàn test |")
      and f"{F['collected']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt ({SECONDS} s)" in row("| Sàn test |"))
check("test row", f"Mặc định {F['collected']} phép thử trên SQLite: {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, 0 xfail, {D['subtests']} subtest đạt (lượt {AT} ngày {DAY}, cây `{CODE}`" in row("| Kiểm thử |"))
check("full PostgreSQL row got its sentence", f"Trong lượt {AT} (AD-09 có giao diện rồi đóng): bộ này vẫn chưa chạy lại sau các thay đổi của AD-06 đến AD-09, chạy lại ở lượt 73 khi kết thúc giai đoạn" in row("| Bộ đầy đủ có PostgreSQL |"))
check("risk row has four cells", row("| MKT-14 ở sandbox (AD-09, lượt").count(" | ") == 3 and f"giao diện có từ lượt {AT}; hạng mục AD-09 đóng ở mức L3 trong lab" in row("| MKT-14 ở sandbox (AD-09, lượt"))
stale = ["còn giao diện và phần đóng", "AD-09 đang làm", "hiện tại một module còn lại", "chưa có giao diện nên chưa rà và chưa đóng", "AD-09 vẫn còn giao diện", "xem trường 15 của phiếu", "Bảy mươi mốt lượt định kỳ có khóa", "Trong lượt này fingerprint được ghi"]
left = [(phrase, n + 1) for phrase in stale for n, line in enumerate(rows) if phrase in line]
check("stale phrases gone from the ledger", not left, left)
arows = archive.split("\n")
heads = [n for n, line in enumerate(arows) if line.startswith("### AD-09 ")]
check("one sheet of AD-09 in the archive", len(heads) == 1)
h = heads[0]
f = next(n for n, line in enumerate(arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
block = arows[h:f]
check("closing line, sheet, result and challenge before part F", arows[h + 2].startswith(f"Đóng ở lượt định kỳ {AT} ngày {DAY}. Mức đạt: L3 trong lab") and f"Phiếu mở ở commit `{F['sheet_commit']}`" in arows[h + 2]
      and arows[f - 1] == "" and arows[f - 2].startswith("**Thách thức dành cho người phản biện.** (1)") and arows[f - 4].startswith("**Kết quả.** Đóng ở mức L3 trong lab") and arows[f - 3] == "")
fields = [line for line in block if re.match(r"^\| \d+\. ", line)]
check("fifteen fields in the moved sheet", len(fields) == 15 and len(block) - 1 == F["part_e_block"] and block[-1] == "", (len(fields), len(block), F["part_e_block"]))
check("five grown fields carry this run", all(any(("lượt " + AT) in line for line in fields if line.startswith(f"| {number}. ")) for number in (6, 10, 11, 14, 15))
      and not any(("lượt " + AT) in line for line in fields if line.split("|")[1].strip().split(".")[0] not in ("6", "10", "11", "14", "15")))
check("challenge has eleven points", arows[f - 2].startswith("**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên") and "(11) Bộ PostgreSQL đầy đủ chưa chạy lại" in arows[f - 2])
table = next(n for n, line in enumerate(arows) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
check("journal row first, six cells", arows[table + 2].startswith(f"| 2026-12-13, {F['started']} đến {AT} | AD-09 | Giao diện của module PR & Influence (`{CODE}`)") and arows[table + 2].count(" | ") == 5
      and f"`{DOCS}` (hai tài liệu của module lúc đóng)" in arows[table + 2] and f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({F['wrapped']} dòng bao)" in arows[table + 2])
part_b = archive.split("## B. Quyết định")[1].split("## C.")[0].split("\n")
table_b = [line for line in part_b if line.startswith("| ")]
decisions = table_b[1:3]
measure_head = next(n for n, line in enumerate(arows) if line == "| Bộ test | Kết quả |")
measure = arows[measure_head + 2]
# The two rows of this run sit on top of the table of part B, in the order the closing script added them.
parts27 = [len(decisions) == 2, decisions[0].startswith(f"| {DAY} | Nút «Bàn giao brief» chỉ bấm được khi mọi mục đều đã duyệt ở bản hiện tại"), decisions[1].startswith(f"| {DAY} | Trên trang brief, lịch sử các bản của một mục hiện cả nội dung từng bản"),
           all(line.count(" | ") == 5 for line in decisions), table_b[0] == "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |",
           measure.startswith(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày {DAY} | {D['passed']} đạt"), measure.count(" | ") == 1]
check("two decisions on top of part B and one measurement row on top of part D", all(parts27),
      {"parts": parts27, "d0": decisions[0][:70], "d1": decisions[1][:70], "h": table_b[0][:60], "m": measure[:90]})
numbered = [line for line in lessons.split("\n") if re.match(r"^\d+\. ", line)]
check("three lessons 118 to 120", [line.split(".")[0] for line in numbered[-3:]] == ["118", "119", "120"] and len(numbered) == 120 and all(("ượt 72" in line) for line in numbered[-3:]), [line.split(".")[0] for line in numbered[-3:]])
para = [line for line in status.split("\n") if line.startswith("**Brief truyền thông và quyền duyệt (MKT-14) ·")]
check("module paragraph once, closed level, page and limits", len(para) == 1 and f"mục `AD-09` đóng ở mức L3 trong lab.**" in para[0] and "bằng bàn phím). Bằng chứng ở mức L3 trong lab" in para[0] and "Chưa chạy trên CI." in para[0] and "Chờ chủ dự án:" in para[0]
      and "4 bảng, 10 chính sách dòng" in para[0] and "API (7 thao tác)" in para[0] and "[Hành trình Chromium](../tests/browser_influence.py)" in para[0])
check("status row of MKT-14", "| MKT-14 | Đặc tả; phần trong sandbox ở mức L3 trong lab | Chưa có run đủ điều kiện cho PR/Influencer/Events; mới có phần trong sandbox" in status and "not_started" not in [l for l in trace.split("\n") if l.startswith("| MKT-14 |")][0])
trow = [line for line in trace.split("\n") if line.startswith("| MKT-14 | PR & Influence |")]
check("trace row of MKT-14", len(trow) == 1 and trow[0].startswith("| MKT-14 | PR & Influence | in_progress |") and trow[0].endswith("| mở |") and f"mục `AD-09` đóng ngày {DAY}" in trow[0])
def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


default, journeys = log("AD-09c-default.log"), log("AD-09c-journeys-committed.log")
check("default log matches the facts", default.split("\n")[0] == f"tree {CODE} uncommitted=0" and D["line"] in default and "pytest exit=0" in default, D["line"])
check("four journeys on the committed tree", journeys.split("\n")[0] == f"tree {CODE} uncommitted=0" and F["journey"]["line"] in journeys and "pytest exit=0" in journeys, F["journey"]["line"])
attempts = sorted(p.name for p in (W / "logs").glob("AD-09c-journey-attempt[0-9].log"))
check("nine attempt logs and the red-first log", len(attempts) == 9 and "1 failed" in log("AD-09c-journey-red.log") and "1 passed" in log("AD-09c-journey-attempt9.log"), attempts)
check("guard copy passed, token scan clean", "counters [72, 71, 1, 12, 5, 6] | items 58 | DONE 19" in log("AD-09c-guard.log") and "SCAN clean" in log("AD-09c-token-scan.log"))
check("lock released, none left", "run lock released" in log("AD-09c-release.log") and "run lock: none" in log("AD-09c-release.log") and not (W / "lab" / "RUN.lock").exists())
check("backup holds the records commit", (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip() == git("rev-parse", "HEAD"))
check("observations of the committed tree", json.loads((W / "evidence" / "AD-09" / "browser-committed" / "browser-observations.json").read_text(encoding="utf-8"))["readings"].__len__() == F["ui"]["readings"] == 24
      and len(list((W / "evidence" / "AD-09" / "browser-committed").glob("*.png"))) == 24)
print(f"{sum(1 for _, good in ok if good)} ok | {sum(1 for _, good in ok if not good)} failed | {len(ok)} checks | read at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
assert all(good for _, good in ok), "spot check failed"
