"""Run 80: open AD-58 (the part of AGY-03 beyond its acceptance signal) with its sheet of fifteen fields in ledger section 8 BEFORE any
code, write the design decisions to archive part B, the sources to part C, and record the run. In the same records write: the two
lessons that run 79 drafted for the lessons file, and the sentence of the «Sàn test» row that named the floor of run 78 and that the
closing of run 79 had replaced. No file under app/, migrations/ or tests/ is touched, so the default suite is not run again.
Usage: r80.py <repo> <W> [--dry]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, one  # noqa: E402

PREFIX, PREV, CODE, PREV_RECORDS = "AD-58a", "dee4985", "AD-58", "b2528be"
LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"
EVIDENCE = W / "evidence" / "AD-58"
c = Closing(repo, W, DRY, "r80")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))["day"]


def git(*args, check=True):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=check).stdout.strip()


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


def rows_of(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


# --- facts: Git, the lock, the model, the automation, the charter, the inventory ------------------------------------------------
H = c.head()
assert H["head"] == PREV and H["backup"] == PREV, H
c.commits(PREV, {})
assert git("status", "--porcelain") == "", "the tree must be clean at the records commit of run 79 before this run writes"
# The closing library computed the problems of the archive rows and never added them (found in this run); the copy kept with the
# evidence of run 79 is the version without the fix, the one in use now merges them.
LIB_OLD = (W / "evidence" / "AD-56" / "run_close-r79.py").read_text(encoding="utf-8")
LIB_NEW = (W / "tmp" / "run_close.py").read_text(encoding="utf-8")
assert "anew, aproblems = self._finish(self.arows, self.aold, ARCHIVE)" in LIB_OLD and "for n, issue in aproblems]" not in LIB_OLD
assert "anew, aproblems = self._finish(self.arows, self.aold, ARCHIVE)" in LIB_NEW and LIB_NEW.count("for n, issue in aproblems]") == 1
c.fact(library_fixed=1)
HEADFULL = c.fact(head_full=git("rev-parse", "HEAD"))["head_full"]
assert len(HEADFULL) == 40 and HEADFULL.startswith(PREV)
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
APPF = c.automation(f"{PREFIX}-prelock.log")
when = datetime.fromtimestamp((W / "logs" / f"{PREFIX}-prelock.log").stat().st_mtime)
CHECKED, CHECK_DAY = when.strftime("%H:%M"), when.strftime("%d/%m/%Y")
c.fact(checked=CHECKED, check_day=CHECK_DAY)
LOCKFULL = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt")).group(2)
LOCKDAY = re.search(r"started=(\d{4}-\d\d-\d\d)T\d\d:\d\d:\d\d", c.log(f"{PREFIX}-lock.txt")).group(1)
LOCK = c.fact(lock_at=LOCKFULL[:5], lock_full=LOCKFULL)["lock_at"]
PREV_RELEASE = c.fact(prev_release=re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", c.log("AD-56d-release.log")).group(1))["prev_release"]
GAP = c.fact(gap=(seconds(LOCKFULL) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 30, GAP
spec = rows_of(repo / "docs" / "PRODUCT_SPEC_V1.md")
wb = rows_of(repo / "docs" / "AMC-WORK-BREAKDOWN.md")
mi = rows_of(repo / "docs" / "AMC-MASTER-INSTRUCTIONS.md")
status = rows_of(repo / "docs" / "IMPLEMENTATION_STATUS.md")
trace = rows_of(repo / "docs" / "PR9-TRACEABILITY.md")
FCT = c.fact(spec_lines=[97, 38, 139, 154, 174, 247], wb_lines=[53, 11, 31, 106], mi_line=126, status_lines=[3, 89], trace_line=40, schema=27,
             widths=[1440, 820, 390], hours=2, limits=[160, 2000, 40, 14], level=1, http=[404, 409, 422], fields=15, small=list(range(10)),
             labels=[PREFIX, "AD-58b"], code=CODE, hmac="SHA-256", migration_name="001_catalog.sql", module="AGY-03", section=11, half="0,5")
SPEC, WB, MI, ST, TR = FCT["spec_lines"], FCT["wb_lines"], FCT["mi_line"], FCT["status_lines"], FCT["trace_line"]
WID, LIM = FCT["widths"], FCT["limits"]
assert "| AGY-03 | Commercial | proposal, service catalog, báo giá, SOW, order, hợp đồng, phụ lục, điều chỉnh phạm vi, client signoff |" in spec[SPEC[0] - 1]
assert "Agency Owner" in spec[SPEC[1] - 1] and "AIO-07" in spec[SPEC[2] - 1] and spec[SPEC[3] - 1].startswith("| WF-01 ") and spec[SPEC[4] - 1].startswith("| WF-21 ")
assert "/app/services" in spec[SPEC[5] - 1] and "/app/proposals" in spec[SPEC[5] - 1] and "/app/contracts" in spec[SPEC[5] - 1]
assert wb[WB[0] - 1].startswith("| AGY-03 | Commercial | WF-01 |") and "Thay đổi giá hoặc phạm vi SOW. Yêu cầu signoff đúng revision." in wb[WB[0] - 1]
assert wb[WB[1] - 1].startswith("| WF-01 ") and wb[WB[2] - 1].startswith("| WF-21 ") and "ai-commercial-proposal-specialist" in wb[WB[3] - 1]
assert "AGY-03" in mi[MI - 1] and "Thương mại (AGY-03)" in status[ST[0] - 1] and status[ST[1] - 1].startswith("| AGY-03 |") and trace[TR - 1].startswith("| AGY-03 | Commercial | in_progress |"), "the charter moved"
routes = git("grep", "-c", "-E", '@[a-z_]*router\\.(get|post|put|patch|delete)\\("[^"]*(quot|proposal|invoice|order|contract)', "--", "app", check=False)
tables = git("grep", "-i", "-E", 'CREATE TABLE [a-z_."]*(quote|proposal|invoice|order|contract)', "--", "migrations", check=False)
INV = c.fact(routes=len([line for line in routes.split("\n") if line]), tables=len([line for line in tables.split("\n") if line]))["routes"]
TABLES = len([line for line in tables.split("\n") if line])
c.fact(tables=TABLES)
assert (INV, TABLES) == (0, 0), (routes[:200], tables[:200])
commercial = (repo / "app" / "commercial.py").read_text(encoding="utf-8")
sow = rows_of(repo / "migrations" / "commercial" / "001_sow.sql")
OLD = c.fact(old_policies=sum(1 for row in sow if row.startswith("CREATE POLICY")),
             old_operations=len(re.findall(r"^@router\.(get|post|put|patch|delete)\(", commercial, re.M)))
assert (OLD["old_policies"], OLD["old_operations"]) == (7, 5), OLD
# --- counters, schedule, items -----------------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [79, 78, 1, 12, 5, 13], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(8)) == ("9", "10", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
RUN = values[0] + 1
N = c.fact(run=RUN, prev_run=RUN - 1, next_run=RUN + 1, review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), next_review_run=int(sched.group(5)),
           paused_runs=[74, 75, 76, 77, 78, 79, RUN], counters=values)
assert (N["next_review_run"], int(sched.group(8))) == (82, 97), N
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
assert (len(items), tally["DONE"], tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (62, 21, 38, 0, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally, blocked)
WRAPPED = c.fact(wrapped_lines=len((W / "tmp" / "r80-ledger-wrap.txt").read_text(encoding="utf-8").rstrip("\n").split("\n")))["wrapped_lines"]
c.tally_folded()
EN, ST_ = APPF["app"]["enabled"], APPF["app"]["status"]
c.fact(enabled=EN)
assert any(line.startswith("| Bật lại lịch tự động trên trang Automations |") for line in c.rows), "section 10 must still hold the owner's row about the schedule"
one(c.rows, "| Thanh toán: PSP, hóa đơn, thuế |")
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1]
MODEL_OLD = "`$W/tmp/r79.py` cho lượt đóng một hạng mục đã có mã và giao diện (tài liệu module, dòng ma trận, hai sửa đổi phát hiện khi chạy lại phép thử ở lượt đóng, hai fingerprint mới),"
MODEL_NEW = "`$W/tmp/r80.py` cho lượt mở một hạng mục bằng phiếu ngay sau khi hạng mục trước đóng (kèm hai bài học còn nợ, một câu đo đặt lại ở dòng «Sàn test» và bản sửa của `run_close.py` để dòng lưu trữ cũng được kiểm số), " + MODEL_OLD
san = c.rows[c._line("| Sàn test |")]
FLOOR = re.search(r"chạy lại ở lượt \d\d:\d\d ngày \d\d/\d\d/\d{4} trên cây `([0-9a-f]{7})` \(đóng AD-56", san)
FLOOR_CODE = c.fact(floor_code=FLOOR.group(1))["floor_code"]
assert san.count(f"trên cây `{FLOOR_CODE}` (đóng AD-56") == 1 and "trên cây `9fa285f`" not in san, "the chain of «Sàn test» must lack the floor of run 78 before this write"
old_ledger = git("show", f"{PREV_RECORDS}:{LEDGER}").replace("\r\n", "\n").split("\n")
old_san = next(row for row in old_ledger if row.startswith("| Sàn test |"))
LOST = re.search(r"chạy lại ở lượt 23:51 ngày 13/12/2026 trên cây `9fa285f` \(.*?\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)\. So với sàn trước đó \((\d+) đạt, (\d+) bỏ qua\): không đổi số\.", old_san)
assert LOST and (LOST.group(2), LOST.group(3), LOST.group(6), LOST.group(7)) == ("715", "426", "715", "426"), (LOST and LOST.groups())
RESTORED = c.fact(restored=[int(LOST.group(1)), int(LOST.group(2)), int(LOST.group(3)), int(LOST.group(4))], lost_seconds=LOST.group(5))["restored"]
c.fact(lost_seconds=LOST.group(5))
lesson_rows = rows_of(repo / "docs" / "AMC-AUTO-DEV-LESSONS.md")
numbered = [int(row.split(".")[0]) for row in lesson_rows if re.match(r"^\d+\. ", row)]
LESSON_FIRST = c.fact(lesson_last=numbered[-1])["lesson_last"]
assert numbered == list(range(1, LESSON_FIRST + 1)) and LESSON_FIRST == 127, numbered[-3:]
c.fact(new_lessons=[LESSON_FIRST + 1, LESSON_FIRST + 2, LESSON_FIRST + 3], floor78="9fa285f")
assert (W / "logs" / "memory-before-r79").is_dir() and (W / "tmp" / "r79_lessons.py").exists()

# --- the sheet of AD-58 (ledger section 8), written before any code ---------------------------------------------------------------------
assert not any(line.startswith(f"### {CODE} · ") for line in c.rows), "AD-58 already has a sheet"
assert any(line.startswith("### AD-35 ") for line in c.rows), "the sheet of AD-35 must still be in section 8"
SHEET = [
    f"### {CODE} · AGY-03 ngoài tín hiệu nghiệm thu trong sandbox: biểu giá dịch vụ, báo giá, đơn hàng của khách thành SOW; hợp đồng và phụ lục sau",
    "",
    f"Phiếu mở lúc {AT} ngày {DAY}, trước khi viết mã. Khóa lượt lấy với mã `{CODE}`.",
    "",
    "Ưu tiên bậc 3, phần ngoài tín hiệu nghiệm thu của AGY-03; thứ tự của review 8 lần thứ 9 (sau AD-56: AD-58, rồi AD-57, rồi AD-60, rồi AD-59). Phụ thuộc: module thương mại đã có (AD-07: SOW có các bản đánh số, chữ ký của người liên hệ của khách), thành viên với vai nội bộ và vai khách, khách, sự kiện audit, chính sách dòng (`member_role`, `client_scope`). "
    "Rủi ro: tổng tiền và digest tính hai nơi rồi lệch nhau; một báo giá đã gửi bị đổi; đơn hàng của khách lập hai SOW; giữ khóa quá hai giờ khi vừa viết migration vừa viết phép thử; phạm vi mười phần của hạng mục dài hơn số lượt dự kiến.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    f"| 1. Task ID | {CODE}. Mỗi lượt của hạng mục lấy khóa với mã `{CODE}`; nhãn `{PREFIX}`, `AD-58b` chỉ dùng trong tên log và bằng chứng. Lượt {RUN} (`{PREFIX}`) mở hạng mục bằng phiếu này và ghi quyết định thiết kế ở lưu trữ phần B; chưa viết mã. |",
    f"| 2. Background | Module AGY-03 ở `docs/PRODUCT_SPEC_V1.md` dòng {SPEC[0]} liệt kê chín phần: proposal, service catalog, báo giá, SOW, order, hợp đồng, phụ lục, điều chỉnh phạm vi, client signoff. AD-07 (đóng ở mức L3 trong lab; phiếu ở lưu trữ phần E) làm SOW có các bản đánh số, điều chỉnh phạm vi và chữ ký của người liên hệ của khách: giá và phạm vi của một bản là do nhân viên gõ. "
    f"Còn mở: sáu phần kia, cùng hóa đơn, thuế, chữ ký số và thông báo khi có bản mới (dòng của hạng mục ở mục 7). WF-01 (dòng {SPEC[3]}) đi «qualify → discovery → proposal/SOW → commercial signoff → onboarding»; vai `ai-commercial-proposal-specialist` «Soạn SOW và điều kiện → người có thẩm quyền ký» (`docs/AMC-WORK-BREAKDOWN.md` dòng {WB[3]}); sơ đồ màn hình của điều lệ (dòng {SPEC[5]}) có `/app/services`, `/app/proposals`, `/app/contracts`. "
    f"Kiểm kê ở lượt này trên cây `{PREV}`, đo bằng lệnh: {INV} route và {TABLES} bảng dữ liệu về báo giá, đề xuất, đơn hàng, hợp đồng, hóa đơn dưới `app/` và `migrations/`; `app/business_intake.py` là form tiếp nhận người mua, không phải báo giá của agency. Đã có để dùng lại: module thương mại (ba bảng, {OLD["old_policies"]} chính sách dòng, {OLD["old_operations"]} thao tác, phép thử và trang của AD-07), thành viên với vai nội bộ và vai khách, sự kiện audit, khóa chống gửi trùng. |",
    "| 3. Business objective | Chủ agency giữ một biểu giá dịch vụ (tên, mô tả, đơn vị tính, đơn giá, tiền tệ) thay vì giữ trong đầu hay trong bảng tính; nhân viên lập báo giá cho một khách từ các dòng của biểu giá, tổng tiền do máy chủ tính; người liên hệ của khách đọc báo giá đã gửi và đặt hàng (chấp nhận báo giá, kèm số đơn đặt hàng nếu có); một SOW được lập từ báo giá với giá và phạm vi lấy nguyên từ báo giá, rồi đi tiếp đường ký của AD-07. Đổi đơn giá trong biểu giá không làm đổi báo giá đã gửi. "
    "Giá trị mong đợi: rút ngắn đường từ «bảng giá» tới «SOW đã ký», không gõ lại giá và phạm vi, không lệch giữa báo giá và hợp đồng. Ở sandbox chưa có người dùng thật: đây là bằng chứng tích hợp, chưa phải giá trị đã đo. |",
    f"| 4. Canonical references | `docs/PRODUCT_SPEC_V1.md`: dòng {SPEC[0]} (chín phần của AGY-03), dòng {SPEC[1]} (vai Agency Owner: SOW, Finance), dòng {SPEC[2]} (AIO-07: cổng tác dụng phụ theo SOW), dòng {SPEC[3]} (WF-01), dòng {SPEC[4]} (WF-21), dòng {SPEC[5]} (sơ đồ màn hình); `docs/AMC-WORK-BREAKDOWN.md` dòng {WB[0]} (AGY-03), {WB[1]} (WF-01), {WB[2]} (WF-21), {WB[3]} (vai commercial); "
    f"`docs/AMC-MASTER-INSTRUCTIONS.md` dòng {MI} (tài chính và thương mại) và phần E (cô lập tenant và khách, dấu vết audit); `docs/IMPLEMENTATION_STATUS.md` dòng {ST[0]} và {ST[1]}; `docs/PR9-TRACEABILITY.md` dòng {TR}; phiếu AD-07 ở lưu trữ phần E; mục 3, mục 4 và mục 5 của sổ; `app/commercial.py`, `migrations/commercial/001_sow.sql`, `tests/test_commercial.py` (phần đã có của module). |",
    f"| 5. Current baseline commit | `main` tại `{HEADFULL}` (đầu lượt {LOCK} ngày {DAY}); sàn bộ mặc định đo trên cây `{FLOOR_CODE}` (số ở dòng «Sàn test»), bộ đầy đủ có PostgreSQL đo lần cuối trên cây `3f627c5`. |",
    "| 6. Scope | Phần một (làm trước). (1) Biểu giá dịch vụ: mỗi tenant một danh sách dịch vụ (tên, mô tả, đơn vị tính, đơn giá theo đơn vị nhỏ nhất, tiền tệ, đang dùng hay đã ngừng); chỉ nhân viên (từ vai editor) sửa; người liên hệ của khách không đọc biểu giá. "
    "(2) Báo giá (là proposal của điều lệ: một văn bản có lời dẫn và các dòng giá): thuộc đúng một khách của tenant; nhân viên lập từ các dòng của biểu giá, mỗi dòng chép tên, đơn vị và đơn giá của dịch vụ vào báo giá rồi nhân số lượng; tổng do máy chủ tính bằng số nguyên đơn vị nhỏ nhất; trạng thái nháp → đã gửi → khách đặt hàng, khách từ chối, hoặc bên agency rút; đã gửi thì không sửa, muốn đổi thì rút và lập báo giá mới. "
    "(3) Đơn hàng của khách: người liên hệ của khách đặt hàng trên báo giá đã gửi bằng cách nêu digest của báo giá (chấp nhận đúng bản đã đọc), kèm số đơn đặt hàng nếu có; một báo giá chỉ đặt một lần; đặt hàng lập một SOW mới (bản đầu tiên) có giá bằng tổng báo giá và phạm vi gồm lời dẫn cùng các dòng, ghi một dòng đơn hàng trỏ về báo giá và SOW; SOW đó đi tiếp đường ký của AD-07. "
    "(4) Phép thử: chuỗi nghiệm thu, phép thử âm chéo tenant và chéo khách ở API và ở SQL thô, tổng tiền và digest, audit, cổng khởi động, kiểm kê mã định danh. (5) Trang cho đúng người nhận: biểu giá và báo giá cho nhân viên; báo giá đã gửi và nút đặt hàng cho người liên hệ của khách. "
    "(6) Hợp đồng và phụ lục (sau phần một; mỗi phần một lượt có phép thử và trang): hợp đồng là văn bản sinh từ SOW đã ký để in; phụ lục là nội dung đính kèm của một bản, ghép vào phạm vi của bản. (7) Tài liệu của phần. Phần làm của từng lượt ghi ở trường 10 và trường 15. |",
    "| 7. Non-scope | Hóa đơn, thuế, chiết khấu và giảm giá, số tiền bằng chữ, chữ ký số, ký hai phía, nhiều người ký, phê duyệt đơn giá nội bộ, mẫu văn bản pháp lý, lưu trữ hồ sơ pháp lý: chờ quyết định của chủ dự án (mục 10, dòng «Thanh toán: PSP, hóa đơn, thuế»; mục 11, dòng AGY-03), không chặn phần sandbox ở trường 6. Không gửi thư hay thông báo ra ngoài; «thông báo khi có bản mới» chỉ làm dưới dạng chỉ báo trong ứng dụng, sau phần hợp đồng. "
    "Không nối đơn hàng vào việc giao việc (tác vụ, dự án của AGY-04, AGY-05): lập hạng mục riêng khi nối. Không gọi mô hình (vai `ai-commercial-proposal-specialist` cần ngân sách riêng trong phiếu của nó). Không sửa hay xóa một báo giá đã gửi; muốn đổi thì lập báo giá mới. Không đổi số lược đồ, không đụng nguồn đóng băng ở mục 6. |",
    f"| 8. Functional requirements | Một dịch vụ thuộc một tenant: tên dài tối đa {LIM[0]} ký tự, mô tả tối đa {LIM[1]}, đơn vị tính tối đa {LIM[2]}, đơn giá là số nguyên dương theo đơn vị nhỏ nhất (tối đa {LIM[3]} chữ số), tiền tệ ba chữ cái; ngừng một dịch vụ không đổi báo giá đã có. Một báo giá thuộc đúng một khách của tenant; chỉ nhân viên lập, sửa khi còn nháp, gửi và rút; người liên hệ của khách chỉ đọc báo giá đã gửi của khách mình. "
    "Mỗi dòng báo giá có số thứ tự, tên, đơn vị, đơn giá, số lượng nguyên từ 1 trở lên, thành tiền bằng đơn giá nhân số lượng; tổng báo giá bằng tổng các thành tiền và phải vừa giới hạn giá của SOW; từ hai dòng trở lên mới gửi được; digest của báo giá là SHA-256 của (khách, tiêu đề, lời dẫn, tiền tệ, các dòng). Sửa khi còn nháp dựa trên digest đã đọc, lệch thì trả 409. Đặt hàng nêu digest của báo giá đã gửi; lệch digest, báo giá chưa gửi, đã đặt, khách đã từ chối hoặc đã rút thì trả 409 và không ghi gì; gửi lại cùng digest trả về cùng đơn hàng. "
    "SOW lập từ báo giá có tiêu đề và giá lấy từ báo giá, phạm vi là lời dẫn và các dòng. Dịch vụ của tenant khác nêu trong thân không nhận vào báo giá (422). Người của tenant khác và người liên hệ của khách khác không đọc, lập, sửa, gửi, rút hay đặt hàng được (404, như một mã không tồn tại, không ghi gì). Giờ theo đồng hồ của máy chủ. |",
    "| 9. Technical constraints | Bảng mới của phần một nằm trong một dòng migration riêng của phần (`migrations/quotes/`) với bảng phiên bản riêng ở mức 1, cài bởi `migrations/apply.py` và kiểm ở cổng khởi động (`migrations/quotes_contract.py`); hợp đồng của phần AD-07 (bảng phiên bản mức 1 của `migrations/commercial/`) không đổi; số lược đồ 27 giữ nguyên. Bốn bảng (dịch vụ, báo giá, dòng báo giá, đơn hàng) bật và buộc chính sách dòng; vai runtime chỉ nhận `SELECT`, `INSERT` và đúng các cột được cập nhật; bảng dòng và bảng đơn hàng chỉ nhận thêm (trigger). "
    "Mã của phần nằm ở tệp mới (`app/quotes.py`, `app/quote_models.py`) và dùng hàm dựng SOW của `app/commercial.py`, không sửa hợp đồng của phần đã đóng. Trước khi viết mã: mở ghi chú phản hồi về bảng mới («bảng mới: SQLite với PostgreSQL») và về thứ tự tới cùng đối tượng hết hạn sau rollback; đọc chính sách của ba bảng đã có của module; `auto_runtime_lock.py check` rồi `append --reason`, ghi fingerprint runtime TRƯỚC khi chạy `auto_lab.py migrate` của lab; route nhận mã định danh trong thân (`client_id`, `service_item_id`) được ghim ở bảng kiểm kê (`tests/test_body_identifier_inventory.py`) và phép thử kiểm kê chạy riêng; đo bề rộng varchar theo giá trị dài nhất. "
    "Chỉ dùng dữ liệu thử tổng hợp; không in ENVFILE; không ghi bí mật vào log. Chạy nhánh PostgreSQL lab của tệp phép thử mới; bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn. |",
    "| 10. Acceptance criteria | Một phép thử đi hết chuỗi nghiệm thu của phần một, đạt trên SQLite và PostgreSQL lab: chủ agency thêm ba dịch vụ vào biểu giá → nhân viên lập báo giá hai dòng cho một khách, tổng do máy chủ tính → gửi → người liên hệ của khách đọc báo giá (thấy các dòng và tổng, không thấy biểu giá) → nhân viên đổi đơn giá của một dịch vụ → báo giá đã gửi không đổi → khách đặt hàng nêu digest, kèm số đơn đặt hàng → một SOW bản đầu tiên được lập với giá bằng tổng báo giá và phạm vi gồm các dòng → đơn hàng trỏ về báo giá và SOW → khách ký SOW đó (đường của AD-07) → SOW có hiệu lực. "
    "Phép thử âm: người của tenant khác và người liên hệ của khách khác trong cùng tenant không đọc, lập, sửa, gửi, rút, đặt hàng được, ở API (gửi hai lần, không ghi gì, có đối chứng) và ở SQL thô trên PostgreSQL; đặt hàng với digest sai, trên báo giá chưa gửi hay đã rút bị từ chối (409) và không ghi gì; gửi lại cùng digest trả về cùng đơn hàng, không thêm SOW; dịch vụ của tenant khác nêu trong thân không nhận vào báo giá. Mỗi thao tác ghi của nhân viên có một sự kiện audit (có phép thử). Cổng khởi động từ chối dòng migration cài dở (có phép thử). Tổng tiền và digest viết cùng một cách mỗi lần (có phép thử). "
    f"Trang cho đúng người nhận đạt ở {WID[0]} px, {WID[1]} px và {WID[2]} px, sáng và tối, đi hết bằng bàn phím. Ruff đạt; bộ mặc định không dưới sàn; fingerprint mới được ghi. Tài liệu ghi mức L đã đạt và phần chưa làm. Hợp đồng và phụ lục: tiêu chí riêng ghi bổ sung ở cuối trường này khi bắt đầu phần đó. Đóng khi đủ các tiêu chí trên; mức tối đa L3 trong lab. Phần làm của từng lượt ghi thêm ở cuối trường này. |",
    "| 11. Test requirements | `tests/test_quotes.py` (tên tệp chốt ở lượt viết mã): phép thử dùng fixture `api` có hai nhánh, nhánh PostgreSQL lab bỏ qua khi `AMC_TEST_PG` không đặt như các phép thử khác của bộ, nên số bỏ qua của bộ mặc định tăng thêm một cho mỗi hàm dùng fixture này; đo riêng trên lab với `AMC_TEST_PG=1`. Phép thử kiểm kê mã định danh chạy riêng sau khi thêm route. Mỗi nhánh `except` của một đường ghi có phép thử chèn đối thủ (bài học của AD-56). "
    "Trước khi sửa mã ở lượt viết mã: nếu HEAD hay cây sạch khác commit của sàn thì chạy bộ mặc định trước. Ruff trên bốn thư mục `app`, `tests`, `migrations`, `scripts`. Tiến độ theo từng lượt ghi thêm ở cuối trường này. |",
    "| 12. Security requirements | Cô lập tenant và khách ở cả ứng dụng và chính sách dòng; người của tenant khác nhận 404 như một mã không tồn tại; chính sách chèn của dòng báo giá chỉ nhận dòng của báo giá cùng tenant; chính sách chèn của đơn hàng chỉ nhận từ vai khách và chỉ khi báo giá đã gửi; bảng dòng và bảng đơn hàng chỉ nhận thêm (trigger); digest tính từ nội dung đã chuẩn hóa, khách phải nêu digest nên không đặt được bản mình chưa đọc; giá và tổng chỉ do máy chủ tính, trường giá do khách gửi lên bị từ chối (422); "
    "sự kiện audit chỉ ghi cho thao tác của nhân viên; không trường nào nhận bí mật; không ghi bí mật vào log. Lỗi bảo mật nghiêm trọng phát hiện thì ghi ngay ở mục 11, lập hạng mục và ưu tiên trước phần còn lại của hạng mục. |",
    "| 13. Documentation requirements | mục 0, mục 7, mục 8 (phiếu này), mục 11, mục 12 khi áp dụng; lưu trữ phần A (dòng lượt), phần B (quyết định thiết kế), phần C (nguồn), phần D (số đo và fingerprint); khi đóng phần một: dòng AGY-03 ở `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md`, và một tài liệu của phần báo giá theo cấu trúc của `docs/PR16-ONBOARDING.md` (tên tệp chốt ở lượt có tài liệu). |",
    f"| 14. Required evidence | `$W/evidence/{CODE}/`; `$W/logs/{PREFIX}-*` (không kể tệp chứa token); script `$W/tmp/r80_read.py`, `r80_read2.py`, `r80_read3.py` (nguồn và kiểm kê), `r80_anchors.py` (mỏ neo của script ghi sổ), `r80_check.py`, `r80_probe.py`, `r80_probe2.py` (đếm câu của bản xem trước; tìm ra công cụ ghi sổ chưa kiểm dòng lưu trữ), `r80_seed.py` (gieo lỗi để chứng minh phép kiểm đã bắt) và `$W/tmp/r80.py` (phiếu và ghi sổ); `$W/tmp/run_close.py` (bản sửa của lượt này; bản trước ở `$W/evidence/AD-56/run_close-r79.py`); số đo và công cụ của các lượt sau ghi thêm ở cuối trường này. |",
    "| 15. Stop, rollback, handoff | Dừng phần đang làm khi sắp quá hai giờ giữ khóa: commit phần đã xanh, ghi phần dở ở trường này, để IN_PROGRESS. Hoàn nguyên bằng `git checkout`. Chờ chủ dự án, không chặn phần sandbox (đã có dòng ở mục 10 «Thanh toán: PSP, hóa đơn, thuế» và ở mục 11, dòng AGY-03): ai có thẩm quyền ký phía agency; một SOW cần những trường nào để có giá trị pháp lý; thuế, tiền tệ, chiết khấu tính thế nào; chữ ký số dùng nhà cung cấp nào. "
    f"Bàn giao từ lượt mở: lượt {N['next_run']} lấy khóa bằng mã `{CODE}` và viết mã phần một (biểu giá, báo giá, đơn hàng của khách thành SOW) theo quyết định ở lưu trữ phần B: phép thử cháy trước, rồi migration và API; mở ghi chú vận hành về bảng mới trước khi viết mã. Lab cần cài dòng migration mới trước khi chạy nhánh PostgreSQL lab. |",
]
assert len(SHEET) == 23 and SHEET[6] == "| Trường | Nội dung |" and SHEET[22].startswith("| 15. Stop, rollback, handoff |"), (len(SHEET), SHEET[6], SHEET[22][:40])
assert [line[2:line.index(".")].strip() for line in SHEET[8:]] == [str(n) for n in range(1, 16)]
c.add_brief(SHEET + [""])
h = c._line(f"### {CODE} · ")
assert c.rows[h - 1] == "" and c.rows[h + 23] == "" and c.rows[h + 24].startswith("## 9. Milestone hiện tại và tiêu chí"), (c.rows[h - 1][:40], c.rows[h + 25][:40])
assert c.rows[h - 2].startswith("| 15. Stop, rollback, handoff |"), "the new sheet must follow the sheet of AD-35"

# --- archive: journal, decisions, sources ---------------------------------------------------------------------------------
DECISIONS = [
    f"| {DAY} | Báo giá là proposal của điều lệ: một văn bản có lời dẫn và các dòng giá, không lập hai tài liệu (đề xuất và báo giá riêng) | Điều lệ (`docs/PRODUCT_SPEC_V1.md` dòng {SPEC[0]}) liệt kê cả proposal và báo giá, nhưng WF-01 (dòng {SPEC[3]}) chỉ có một bước «proposal/SOW»; hai tài liệu buộc gõ hai lần và dễ lệch nhau | Một đề xuất tự sự kèm một báo giá riêng; một đề xuất không có giá | Một agency muốn gửi tài liệu thuyết trình dài hơn báo giá thì chưa có chỗ; ghi ở phần chưa làm của tài liệu | Vòng tự động (quyết định kỹ thuật và nghiệp vụ trong sandbox, đảo ngược được) |",
    f"| {DAY} | Dòng báo giá chụp tên, đơn vị và đơn giá của dịch vụ lúc lập; biểu giá không có lịch sử giá; ngừng một dịch vụ không đổi báo giá đã có | Báo giá đã gửi là một cam kết về giá; biểu giá đổi không được làm đổi báo giá đã gửi (tiêu chí ở trường 10); lịch sử giá của biểu giá thêm bảng mà chưa có người dùng cần | Dòng báo giá chỉ trỏ mã dịch vụ và lấy giá lúc đọc (giá đổi theo biểu giá); biểu giá có các bản giá theo thời gian (chưa cần cho tín hiệu của phần này) | Khách thấy giá cũ sau khi biểu giá đổi: đúng ý, nhưng nhân viên phải biết điều đó khi lập báo giá mới; ghi ở trang | Vòng tự động |",
    f"| {DAY} | Báo giá đã gửi không sửa; muốn đổi thì bên agency rút báo giá và lập báo giá mới; báo giá không có bản đánh số | Khách phải đọc đúng một báo giá đang mở; các bản đánh số là việc của SOW (AD-07), lặp lại ở báo giá sẽ dựng hai bộ máy giống nhau; báo giá đã rút vẫn đọc được để lại vết | Báo giá có các bản đánh số như SOW; sửa báo giá đã gửi tại chỗ (khách thấy giá đổi dưới mắt) | Một báo giá rút rồi lập mới không cho thấy quan hệ giữa hai bản; nếu cần theo dõi thì thêm sau | Vòng tự động |",
    f"| {DAY} | Đơn hàng của khách: người liên hệ của khách đặt hàng trên báo giá đã gửi bằng cách nêu digest của báo giá, kèm số đơn đặt hàng nếu có; một báo giá chỉ đặt một lần; đặt hàng lập một SOW (bản đầu tiên) và một dòng đơn hàng trỏ về báo giá và SOW | Cùng nguyên tắc với chữ ký của AD-07: người khách xác nhận đúng bản mình đã đọc; dòng đơn hàng là thứ agency cần khi lập hóa đơn sau này; gửi lại cùng digest trả về cùng đơn hàng nên không lập hai SOW | Chỉ đổi trạng thái báo giá thành «đã chấp nhận» (không có số đơn đặt hàng, không có đối tượng để trỏ về); nhân viên lập SOW từ báo giá (khách không có thao tác đặt hàng) | Khách phải làm hai việc (đặt hàng, rồi ký SOW); ở trang cần đặt hai việc đó cạnh nhau; hợp đồng và hóa đơn của đơn hàng vẫn chờ chủ dự án | Vòng tự động |",
    f"| {DAY} | Tiền của phần một: số nguyên theo đơn vị nhỏ nhất, số lượng nguyên, không chiết khấu, không thuế; tổng báo giá phải vừa giới hạn giá của SOW của AD-07 | Thuế và chiết khấu là quyết định của chủ dự án (mục 10, mục 11); số nguyên tính đúng mọi lần; giữ nguyên hợp đồng giá của SOW đã đóng | Số lượng thập phân và chiết khấu theo dòng (cần luật làm tròn chưa có quyết định); lưu tiền bằng số thực | Một số ngành bán theo giờ lẻ (0,5 giờ) chưa báo giá được: ghi ở phần chưa làm, chờ quyết định về đơn vị bán | Vòng tự động cho sandbox; chủ dự án cho thuế và chiết khấu |",
    f"| {DAY} | Bảng mới của phần một nằm ở một dòng migration riêng (`migrations/quotes/`, bảng phiên bản riêng mức 1, hợp đồng `migrations/quotes_contract.py`); mã ở tệp mới `app/quotes.py` và `app/quote_models.py`, dùng hàm dựng SOW của `app/commercial.py` | Hợp đồng của phần AD-07 (bảng phiên bản mức 1 và phép thử cổng khởi động của nó) giữ nguyên; từ lượt mở đến giờ mỗi dòng migration của một phần có bảng phiên bản riêng; thêm cột vào `sow_documents` là sửa một bảng đã đóng | Nâng bảng phiên bản của thương mại lên mức 2 (viết lại hợp đồng đã đóng và phép thử của nó); thêm cột vào `sow_documents` | Hai dòng migration cho một module trong điều lệ: tài liệu của module phải nêu cả hai; cổng khởi động kiểm hai hợp đồng | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |",
    f"| {DAY} | Hợp đồng và phụ lục (phần sau): hợp đồng là văn bản sinh từ SOW đã ký để in, không có giá trị pháp lý ở sandbox; phụ lục là nội dung đính kèm của một bản, ghép vào phạm vi của bản để digest giữ nguyên công thức | Mục 11 (dòng AGY-03) ghi chủ dự án quyết một SOW cần những trường nào để có giá trị pháp lý và ai ký phía agency; công thức digest của bản là nền của chữ ký đã nghiệm thu ở mức L3 trong lab, đổi công thức sẽ làm chữ ký đã ghi không kiểm được | Mở rộng công thức digest cho phụ lục (mất chữ ký của các bản đã có); phụ lục là bảng riêng có digest riêng (một bản có hai chữ ký) | Văn bản in ra có thể bị đọc là hợp đồng có hiệu lực; trang phải ghi rõ «bản in của sandbox, không phải văn bản pháp lý» | Vòng tự động cho sandbox; chủ dự án cho giá trị pháp lý |",
]
for row in reversed(DECISIONS):  # the archive lists the first decision on top
    assert row.count(" | ") == 5 and "{" not in row, row[:60]
    c.decision(row)
SOURCES = [
    f"| {DAY} | Chín phần của AGY-03 và các bước thương mại của workflow | `docs/PRODUCT_SPEC_V1.md` dòng {SPEC[0]}, {SPEC[1]}, {SPEC[2]}, {SPEC[3]}, {SPEC[4]}, {SPEC[5]}; `docs/AMC-WORK-BREAKDOWN.md` dòng {WB[0]}, {WB[1]}, {WB[2]}, {WB[3]}; `docs/AMC-MASTER-INSTRUCTIONS.md` dòng {MI} | Văn bản điều lệ trong repo, do chủ dự án giữ; đọc nguyên văn ở lượt này | AGY-03 gồm chín phần; WF-01 đi từ tiếp nhận tới ký thương mại; vai commercial soạn SOW và điều kiện rồi người có thẩm quyền ký; sơ đồ màn hình có services, proposals, contracts | Phạm vi của AD-58 (trường 6, trường 7); bảy quyết định thiết kế ở phần B |",
    f"| {DAY} | Phần đã có của module thương mại | Phiếu AD-07, «Kết quả» và «Thách thức» ở lưu trữ phần E; `app/commercial.py`, `migrations/commercial/001_sow.sql`, `tests/test_commercial.py`, `tests/browser_commercial.py`; `docs/IMPLEMENTATION_STATUS.md` dòng {ST[0]} và {ST[1]}; `docs/PR9-TRACEABILITY.md` dòng {TR} | Mã và phiếu đã đóng ở mức L3 trong lab trong repo; đọc phần đầu các tệp ở lượt này | SOW có các bản đánh số, digest của bản, chữ ký của người liên hệ của khách; ba bảng, {OLD["old_policies"]} chính sách dòng, {OLD["old_operations"]} thao tác; phần ngoài tín hiệu nghiệm thu còn mở | Đơn hàng của AD-58 lập SOW bằng hàm có sẵn, không sửa hợp đồng đã đóng |",
    f"| {DAY} | Kiểm kê báo giá, đề xuất, đơn hàng, hợp đồng, hóa đơn trong repo | `git grep` theo đường dẫn route dưới `app/` và theo `CREATE TABLE` dưới `migrations/` ở cây `{PREV}` | Đo bằng lệnh trong lượt này (script ghi số vào phiếu) | {INV} route và {TABLES} bảng dữ liệu về các phần đó; `app/business_intake.py` là form tiếp nhận người mua, không phải báo giá của agency | Không có gì để tái dùng ngoài module thương mại; phần một của AD-58 là mã mới |",
]
for row in reversed(SOURCES):  # the charter first
    assert row.count(" | ") == 5 and "{" not in row, row[:60]
    c.source(row)
c.journal(
    f"| {LOCKDAY}, {LOCK} đến {AT} | {CODE} | Mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã: phần ngoài tín hiệu nghiệm thu của AGY-03. Phạm vi phần một: biểu giá dịch vụ, báo giá (là proposal của điều lệ, chụp giá của dịch vụ lúc lập, đã gửi thì không sửa), đơn hàng của khách (nêu digest, lập SOW bản đầu tiên và một dòng đơn hàng); hợp đồng và phụ lục ở phần sau; hóa đơn, thuế, chữ ký số chờ chủ dự án. "
    f"Kiểm kê trên cây `{PREV}`: {INV} route và {TABLES} bảng dữ liệu về báo giá, đề xuất, đơn hàng, hợp đồng, hóa đơn. Nghiên cứu: điều lệ (`docs/PRODUCT_SPEC_V1.md` dòng {SPEC[0]}, {SPEC[3]}; `docs/AMC-WORK-BREAKDOWN.md` dòng {WB[0]}, {WB[3]}), phiếu AD-07 ở lưu trữ phần E, mã của module thương mại (ba bảng, {OLD["old_policies"]} chính sách dòng, {OLD["old_operations"]} thao tác). "
    f"Bảy quyết định thiết kế ở lưu trữ phần B (báo giá là proposal; dòng báo giá chụp giá; đã gửi thì không sửa; đơn hàng nêu digest và lập SOW; tiền nguyên, không thuế, không chiết khấu; dòng migration riêng cho phần, mã ở tệp mới; hợp đồng và phụ lục ghép vào phạm vi). Ba nguồn ở lưu trữ phần C. "
    f"Việc kèm theo của lượt: hai bài học soạn ở lượt đóng AD-56 vào tệp bài học (số {LESSON_FIRST + 1} và {LESSON_FIRST + 2}); câu đo của lượt 78 (cây `9fa285f`: {RESTORED[0]} thu thập, {RESTORED[1]} đạt, {RESTORED[2]} bỏ qua) đặt lại ở dòng «Sàn test» mà lượt 79 đã làm mất. Lỗi của công cụ ghi sổ tìm thấy ở lượt này khi đếm câu của bản xem trước bằng script riêng: `$W/tmp/run_close.py` tính kết quả kiểm của lưu trữ rồi không nối vào danh sách vấn đề, nên bảng lượt, quyết định và nguồn chưa từng được kiểm số và dạng; đã sửa công cụ trước khi ghi (bản trước giữ ở `$W/evidence/AD-56/run_close-r79.py`), các dòng lưu trữ của lượt này qua kiểm lần đầu, bài học thứ ba (số {LESSON_FIRST + 3}); số của dòng lưu trữ các lượt trước chưa kiểm lại. Chưa viết mã, không chạy test (lượt này không đổi mã; sàn vẫn là số đo trên cây `{FLOOR_CODE}`). "
    f"Ứng dụng vẫn báo lịch `enabled` {EN}, `{ST_}` ở đầu lượt, lượt thứ bảy liên tiếp, trong khi lượt tới ({GAP} phút sau khi lượt trước nhả khóa). Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({WRAPPED} dòng có nội dung), phiên làm việc đối chiếu bằng cây sạch ở commit ghi sổ của lượt trước (`{PREV}`) và đọc lại từng dòng mình sửa. "
    f"| commit sổ, lưu trữ của lượt này | không chạy test trong lượt này (không đổi mã); `$W/logs/{PREFIX}-*` (không kể tệp chứa token) | Lượt {N['next_run']}: lấy khóa bằng mã `{CODE}` và viết mã phần một theo quyết định ở phần B (phép thử cháy trước, migration, API) |")

# --- the ledger: sections 7, 11, 0 --------------------------------------------------------------------------------------------------------
i = c._line(f"| {CODE} |")
row58 = c.rows[i]
assert row58.endswith("| OPEN |"), row58[-60:]
trust_text(row58)
stem = row58[:-len("| OPEN |")].rstrip()
assert "AGY-03" in stem and "OPEN" not in stem
c.rows[i] = stem + f". Mở bằng phiếu 15 trường ở mục 8 ở lượt {RUN} ({AT} ngày {DAY}), trước khi viết mã; phần một: biểu giá dịch vụ, báo giá, đơn hàng của khách thành SOW; quyết định thiết kế ở lưu trữ phần B | IN_PROGRESS |"
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 21, 37, 1, 3), (len(items), tally)
c.items(len(items), DONE)
c.fact(open_now=tally["OPEN"], in_progress_now=tally["IN_PROGRESS"], blocked_now=tally["BLOCKED-OWNER"])
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-61): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
c.pipe("| AGY-03 ở sandbox (AD-07, lượt 09:19)", f"AD-58 mở ở lượt {AT} ngày {DAY} cho phần ngoài tín hiệu nghiệm thu: biểu giá dịch vụ, báo giá, đơn hàng thành SOW trước; hợp đồng và phụ lục sau; hóa đơn, thuế, chữ ký số chờ chủ dự án")
c.pipe("| Chờ chủ dự án |", f"Thêm từ lượt {AT} ngày {DAY} (AD-58, phần ngoài tín hiệu nghiệm thu của AGY-03): ai có thẩm quyền ký phía agency; một SOW cần những trường nào để có giá trị pháp lý; thuế, tiền tệ, chiết khấu tính thế nào; chữ ký số dùng nhà cung cấp nào (mục 11, dòng AGY-03; mục 10, dòng «Thanh toán: PSP, hóa đơn, thuế»)")
# --- the ledger: section 0 ---------------------------------------------------------------------------------------------------------------
c.counters(*NEW_COUNTERS, review_note)
L = "| Lịch |"
c.swap(L, "(lần kiểm gần nhất 13/12/2026 lúc 23:58)", f"(lần kiểm gần nhất {CHECK_DAY} lúc {CHECKED})")
c.swap(L, "ở đầu sáu lượt 74, 75, 76, 77, 78 và 79 liên tiếp", f"ở đầu {words(len(N['paused_runs']))} lượt 74, 75, 76, 77, 78, 79 và {RUN} liên tiếp")
c.swap(L, "(lượt này mở lúc 23:58, 6 phút sau khi lượt 78 nhả khóa lúc 23:51:53)", f"(lượt này mở lúc {LOCK}, {GAP} phút sau khi lượt {N['prev_run']} nhả khóa lúc {PREV_RELEASE})")
c.swap(L, "Bảy mươi chín lượt định kỳ có khóa tính đến lượt này; trong đó bảy mươi tám lượt có tiến triển", f"{words(NEW_COUNTERS[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(NEW_COUNTERS[1])} lượt có tiến triển")
c.swap(L, "trong khi cả sáu lượt vẫn được kích hoạt và tới", "trong khi cả bảy lượt vẫn được kích hoạt và tới")
c.replace("| Lượt trước |", (
    f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{CODE}` (IN_PROGRESS), không gọi mô hình. Mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã: phần ngoài tín hiệu nghiệm thu của AGY-03; phần một là biểu giá dịch vụ, báo giá và đơn hàng của khách thành SOW, hợp đồng và phụ lục ở phần sau. "
    f"Kiểm kê trên cây `{PREV}`: {INV} route và {TABLES} bảng dữ liệu về báo giá, đề xuất, đơn hàng, hợp đồng, hóa đơn. Bảy quyết định thiết kế ở lưu trữ phần B, ba nguồn ở phần C. Kèm theo: ba bài học vào tệp bài học (số {LESSON_FIRST + 1}, {LESSON_FIRST + 2} và {LESSON_FIRST + 3}): hai bài của lượt đóng AD-56 còn nợ, một bài của lượt này về công cụ ghi sổ (lớp `Closing` chưa từng kiểm số của dòng lưu trữ; đã sửa công cụ trước khi ghi); câu đo của lượt 78 (cây `9fa285f`: {RESTORED[0]} thu thập, {RESTORED[1]} đạt, {RESTORED[2]} bỏ qua) đặt lại ở dòng «Sàn test» mà lượt 79 đã làm mất. "
    f"Không viết mã, không chạy test trong lượt này (sàn vẫn là số đo trên cây `{FLOOR_CODE}`). Ứng dụng báo lịch `enabled` {EN}, `{ST_}` ở đầu lượt, lượt thứ bảy liên tiếp, trong khi lượt vẫn tới |"))
c.replace("| Hạng mục đang làm |", (
    f"| Hạng mục đang làm | `{CODE}` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DAY}: phiếu ở mục 8, lập trước khi viết mã; việc của hạng mục (biểu giá dịch vụ, báo giá, đơn hàng của khách thành SOW; hợp đồng và phụ lục sau) chưa bắt đầu. "
    f"Quyết định thiết kế ở lưu trữ phần B. Việc kế: lượt {N['next_run']} lấy khóa bằng mã `{CODE}` và viết mã phần một theo phiếu. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"))
VK = "| Việc kế |"
c.swap(VK, "`AD-57`, `AD-58`, `AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của bốn module) còn mở;", "`AD-57`, `AD-59` và `AD-60` (phần ngoài tín hiệu nghiệm thu của ba module) còn mở; `AD-58` đang làm;")
c.swap(VK, "Việc kế: mở `AD-58` bằng phiếu 15 trường ở mục 8 trước khi viết mã, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ 9;",
       f"`AD-58` (phần ngoài tín hiệu nghiệm thu của AGY-03: biểu giá dịch vụ, báo giá, đơn hàng của khách thành SOW; hợp đồng và phụ lục sau) đã mở bằng phiếu ở mục 8 ở lượt {AT} ngày {DAY}, quyết định thiết kế ở lưu trữ phần B. Việc kế: lấy khóa bằng mã `AD-58` và viết mã phần một theo phiếu (phép thử cháy trước, rồi migration và API), rồi AD-57, AD-60, AD-59 theo review 8 lần thứ 9;")
c.swap(VK, MODEL_OLD, MODEL_NEW)
trust_text(san)
LOST_MARK = "Lý do ghi ở trường 11 của phiếu AD-56, nay ở lưu trữ phần E. Trước đó, lượt 23:08 ngày 13/12/2026 trên cây `6818319`"
assert san.count(LOST_MARK) == 1
c.swap("| Sàn test |", LOST_MARK, (
    f"Lý do ghi ở trường 11 của phiếu AD-56, nay ở lưu trữ phần E. Trước đó, lượt 23:51 ngày 13/12/2026 trên cây `9fa285f` (giao diện của AD-56; lượt đó không đổi tệp mã Python dưới `app/` hay `migrations/`): "
    f"{RESTORED[0]} thu thập, {RESTORED[1]} đạt, {RESTORED[2]} bỏ qua, 0 lỗi, 0 xfail, {RESTORED[3]} subtest đạt ({LOST.group(5)} s). So với sàn trước đó ({RESTORED[1]} đạt, {RESTORED[2]} bỏ qua): không đổi số. Trước đó, lượt 23:08 ngày 13/12/2026 trên cây `6818319`"))
c.tail("| Kế tiếp |", "đóng AD-56 ở mức L3 trong lab (`00baf8e`)",
       f"đóng AD-56 ở mức L3 trong lab (`00baf8e`); Lượt {RUN} ({AT}): mở AD-58 bằng phiếu 15 trường ở mục 8 trước khi viết mã, bảy quyết định thiết kế ở lưu trữ phần B, ba bài học vào tệp bài học (hai bài của lượt 79 còn nợ, một bài về công cụ ghi sổ chưa kiểm dòng lưu trữ), câu đo của lượt 78 đặt lại ở dòng «Sàn test», sửa `run_close.py` để dòng lưu trữ được kiểm số, không viết mã")
# --- the checkpoint for the next run -------------------------------------------------------------------------------------------------------
k = c._line("**Checkpoint cho lượt kế")
CP = c.rows[k]
trust_text(CP)
a0, a1 = CP.index("Việc ưu tiên:"), CP.index("Khâu chốt: tệp của hạng mục")
assert CP.startswith("**Checkpoint cho lượt kế (ghi lúc ") and a0 < a1
MIDDLE = (
    f"Việc ưu tiên: lượt {N['next_run']} lấy khóa bằng mã `{CODE}` và viết mã phần một của AD-58 theo phiếu ở mục 8 và bảy quyết định ở lưu trữ phần B. Thứ tự: "
    "(1) TRƯỚC khi viết mã: mở hai ghi chú vận hành của vòng tự động (ghi chú phản hồi «bảng mới: SQLite với PostgreSQL» và ghi chú về thứ tự tới cùng đối tượng hết hạn sau rollback), vì SQLite không bắt được lỗi chỉ hiện trên lab (bề rộng varchar, khóa dòng, chính sách); "
    "(2) phép thử cháy trước: `tests/test_quotes.py` với chuỗi nghiệm thu của trường 10 và phép thử âm chéo tenant, chéo khách, đỏ vì chưa có route; "
    "(3) migration `migrations/quotes/001_catalog.sql`, hợp đồng `migrations/quotes_contract.py`, đăng ký ở `migrations/apply.py` và ở cổng khởi động trong `app/database.py` (nơi kiểm `commercial_installed` và `webhooks_installed`); đọc chính sách của ba bảng của module thương mại rồi chốt chính sách của bốn bảng mới; "
    "`auto_runtime_lock.py check` rồi `append --reason`, ghi fingerprint runtime TRƯỚC khi chạy `auto_lab.py migrate` của lab; "
    "(4) `app/quotes.py` và `app/quote_models.py` (biểu giá, báo giá, đơn hàng lập SOW bằng hàm có sẵn của `app/commercial.py`, audit); route có mã định danh trong thân thì ghim ở `tests/test_body_identifier_inventory.py` và chạy phép thử kiểm kê riêng; "
    "(5) chạy tệp phép thử trên SQLite và với `AMC_TEST_PG=1` trên lab; ruff trên bốn thư mục; bộ mặc định (sàn tăng: ghi lý do ở trường 11); (6) commit tệp của hạng mục trước guard. "
    "Không gọn trong một lượt thì dừng ở trạng thái nhất quán, ghi phần dở ở trường 15 và để IN_PROGRESS. "
    f"Công cụ ghi sổ (`$W/tmp/run_close.py`) từ lượt {RUN} kiểm cả dòng lưu trữ (trước đó kết quả kiểm của lưu trữ không được nối vào danh sách vấn đề): «problems 0» của bản xem trước từ đây nói cho cả sổ, lưu trữ và bài học. Việc cho review quản trị lần thứ {N['next_review_no']}: kiểm lại số của các dòng lưu trữ các lượt trước bằng script, vì chúng chưa từng qua kiểm đó. "
    f"Sau mã của phần một: trang của phần một với hành trình Chromium (lượt {N['next_review_run']} mở bằng review quản trị lần thứ {N['next_review_no']}), rồi hợp đồng và phụ lục; sau AD-58: AD-57, AD-60, AD-59 (review 8 lần thứ {N['review_no']}; đề xuất G-10 chờ chủ dự án); `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. "
    "Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm). "
    f"Bắt đầu bằng: phiếu {CODE} ở mục 8, bảy quyết định mới nhất ở lưu trữ phần B, ba nguồn ở phần C, phiếu của AD-07 ở phần E, `app/commercial.py`, `migrations/commercial/001_sow.sql`. Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
REST = CP[a1:]
OLD_NOTE = f"Lịch: ở đầu sáu lượt 74, 75, 76, 77, 78 và 79 liên tiếp ứng dụng báo `enabled` {EN}, `{ST_}` trong khi cả sáu lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {RUN} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm."
assert REST.count(OLD_NOTE) == 1 and REST.count(MODEL_OLD) == 1, (REST.count(OLD_NOTE), REST.count(MODEL_OLD))
REST = REST.replace(OLD_NOTE, f"Lịch: ở đầu {words(len(N['paused_runs']))} lượt 74, 75, 76, 77, 78, 79 và {RUN} liên tiếp ứng dụng báo `enabled` {EN}, `{ST_}` trong khi cả {words(len(N['paused_runs']))} lượt vẫn được kích hoạt và tới; đã ghi ở dòng «Lịch» và báo chủ dự án ở mỗi lượt. Đầu lượt {N['next_run']} nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới; nếu không có lượt nào tới thì vòng tự động không tự làm gì thêm.").replace(MODEL_OLD, MODEL_NEW)
c.rows[k] = f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** " + MIDDLE + REST
c.lesson("Sắp xếp theo dấu giờ rồi theo mã ngẫu nhiên không giữ được thứ tự tới khi đồng hồ của máy chạy nhích từng bước vài miligiây: hai lần ghi liên tiếp có thể cùng dấu giờ và đổi chỗ (lượt đóng AD-56: hành trình Chromium đỏ một hàm, phép thử hồi quy ghim đồng hồ và mã thì đỏ trên cả hai nhánh). Trước khi khẳng định một thứ tự, đo độ phân giải của đồng hồ trên máy chạy; muốn giữ thứ tự tới thì đóng dấu mỗi dòng ngay sau dòng mới nhất của cùng một phạm vi, và ghim giá trị cần so trong phép thử để lần đỏ tái lập được.")
c.lesson("Sau khi rollback, đối tượng ORM đã hết hạn: đọc thuộc tính của nó là một câu tra mới, trong một giao dịch đã mất các cài đặt theo giao dịch (chứng minh của tên hệ thống, mã điểm nhận), nên trên PostgreSQL có chính sách dòng câu tra đó không trả dòng và máy chủ trả lỗi (nhánh đua của bộ nhận webhook, chỉ lộ ra ở lượt đóng). Đọc vào biến thường mọi giá trị cần dùng sau khi ghi, trước khi ghi; đọc câu trả lời trước khi commit; mỗi nhánh `except` của một đường ghi cần một phép thử chèn đối thủ qua kết nối khác đúng lúc tra trước khi chèn. Phép thử ghim mã cố định sẽ va với dòng còn sót trong cơ sở dữ liệu lab, vốn không được dọn giữa các lần chạy: dùng tiền tố ngẫu nhiên mỗi lần chạy.")
c.lesson("Công cụ ghi sổ của vòng tự động (`$W/tmp/run_close.py`) báo «problems 0» trong khi các dòng lưu trữ (bảng lượt, quyết định, nguồn) chưa từng được kiểm: kết quả kiểm của lưu trữ được tính rồi không nối vào danh sách vấn đề, nên từ khi có công cụ này chỉ dòng sổ và dòng bài học được kiểm số. Lượt 80 tìm ra khi đếm câu của bản xem trước bằng script riêng và thấy một số không có fact vẫn qua. Sau khi thêm một lớp kiểm, thử lớp đó bằng một lỗi gieo cố ý (một số không có fact trong một dòng mới của từng tệp, gieo ở chỗ không nằm sát một số có dạng được phép, vì cùng cửa sổ hai mươi bốn ký tự trước số đang kiểm thì số nào cũng qua) trước khi tin kết quả «0 vấn đề»; kết quả «0 vấn đề» của một công cụ chỉ nói lên được cho những dòng mà công cụ thực sự đọc.")
print(c.write())
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    facts = {"run": RUN, "at": AT, "day": DAY, "item": CODE, "code": None, "prev": PREV, "head_full": HEADFULL, "lock": LOCKFULL, "calls": CALLS, "app": APPF["app"],
             "counters_before": values, "counters_after": NEW_COUNTERS, "review": N, "inventory": {"routes": INV, "tables": TABLES}, "spec_lines": SPEC, "wb_lines": WB,
             "items": {"total": len(items), "done": DONE, "tally": dict(tally)}, "gap": GAP, "prev_release": PREV_RELEASE, "floor_code": FLOOR_CODE,
             "sheet_lines": len(SHEET), "decisions": len(DECISIONS), "sources": len(SOURCES), "wrapped_lines": WRAPPED, "restored": RESTORED, "lessons": [LESSON_FIRST + 1, LESSON_FIRST + 2, LESSON_FIRST + 3], "library_fixed": True}
    (EVIDENCE / "closing-facts-80.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("closing-facts written")
