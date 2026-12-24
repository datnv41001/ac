"""Run 81: count the phrases of the preview by script (a lint of zero problems is not proof): every row that the run writes must be there once and carry
its measured phrases once; the phrases of the previous run must be gone; the totals the sheet claims must be what the test asserts.
Usage: r81_check.py <repo> <W> [--file <preview>] [--where]"""
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
path = Path(sys.argv[sys.argv.index("--file") + 1]) if "--file" in sys.argv else W / "tmp" / "r81_preview.txt"
text = path.read_text(encoding="utf-8")
first, last = text.index("\nLEDGER\n"), text.index("\nPROBLEMS\n")
body = text[first:last]
ledger, archive = body.split("\nARCHIVE\n")
arows_text, lessons = archive.split("\nLESSONS\n")
L = [line for line in ledger.split("\n") if line.strip()]
A = [line for line in arows_text.split("\n") if line.strip()]
N = [line for line in lessons.split("\n") if line.strip()]
bad = 0


def report(ok, label):
    global bad
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} {label}")


def one(prefix):
    hits = [line for line in L if line.startswith(prefix)]
    report(len(hits) == 1, f"one new line starting {prefix!r}: {len(hits)}")
    return hits[0] if hits else ""


def once(line, phrase, label=""):
    got = line.count(phrase)
    report(got == 1, f"{label or 'row'} carries once {phrase[:70]!r}: {got}")


# --- ledger rows, each once, each with its measured phrases -------------------------------------------------------------------------------
row = one("| Hạng mục đang làm |")
for phrase in ("mã phần một ở `4b4d231`", "lượt 82 mở bằng review quản trị lần thứ 10", "`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"):
    once(row, phrase, "Hạng mục đang làm")
row = one("| Việc kế |")
for phrase in ("đã có mã phần một ở `4b4d231`", "`$W/tmp/r81.py` cho lượt viết mã của một hạng mục đã mở khi phiếu được bổ sung trước mã ở cùng lượt", "Việc kế: phần còn lại của `AD-58`",
              "theo review 8 lần thứ 9; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. |", "`$W/tmp/r80.py` cho lượt mở một hạng mục bằng phiếu ngay sau khi hạng mục trước đóng"):
    once(row, phrase, "Việc kế")
row = one("| Lượt trước |")
for phrase in ("2026-12-14, 01:26 đến", "`AD-58` (IN_PROGRESS), không gọi mô hình", "commit `4b4d231`", "SQLite 4 đạt, 4 bỏ qua; PostgreSQL lab 8 đạt, 0 bỏ qua ở lần chạy thứ ba", "1153 thu thập, 720 đạt, 433 bỏ qua, 0 lỗi, 43 subtest đạt (374,54 s)",
              "sàn tăng 4 đạt và 4 bỏ qua (lý do ở dòng «Sàn test»)", "fingerprint `b3a7888b6d9c` ghi", "lượt thứ tám liên tiếp, trong khi lượt vẫn tới |"):
    once(row, phrase, "Lượt trước")
row = one("| Lịch |")
for phrase in ("(lần kiểm gần nhất 14/12/2026 lúc 01:26)", "ở đầu tám lượt 74, 75, 76, 77, 78, 79, 80 và 81 liên tiếp", "(lượt này mở lúc 01:26, 12 phút sau khi lượt 80 nhả khóa lúc 01:13:26)",
              "Tám mươi mốt lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi lượt có tiến triển", "trong khi cả tám lượt vẫn được kích hoạt và tới", "lần thứ 10 mở ở đầu lượt 82", "lần kế ở đầu lượt 97 |"):
    once(row, phrase, "Lịch")
row = one("| Sàn test |")
for phrase in ("Mặc định (SQLite): chạy lại ở lượt ", " ngày 14/12/2026 trên cây `4b4d231` (thêm tệp phép thử của AD-58, `tests/test_quotes.py`: 5 hàm, 8 phép thử thu thập, 4 đạt, 4 bỏ qua;",
              "1153 phép thử thu thập, 720 đạt, 433 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (374,54 s). So với sàn trước đó (716 đạt, 429 bỏ qua): thêm 4 đạt và 4 bỏ qua, đều do tệp phép thử mới",
              "Lý do ghi ở trường 11 của phiếu AD-58 ở mục 8. Trước đó, lượt 00:36 ngày 14/12/2026 trên cây `00baf8e` (đóng AD-56:", "1145 phép thử thu thập, 716 đạt, 429 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (369,15 s). So với sàn trước đó (715 đạt, 426 bỏ qua)"):
    once(row, phrase, "Sàn test")
row = one("| Fingerprint runtime |")
for phrase in ("fingerprint mới nhất `b3a7888b6d9c` ghi ở lượt 01:40 ngày 14/12/2026 khi thêm module báo giá của AD-58", "198 fingerprint trong tệp khóa; trước đó fingerprint `d7e34236fe71` ghi ở lượt 00:21 ngày 14/12/2026",
              "197 fingerprint trong tệp khóa lúc đó;", "195 fingerprint trong tệp khóa;", "193 fingerprint trong tệp khóa lúc đó;"):
    once(row, phrase, "Fingerprint runtime")
NOTES = {"Lượt đã lấy khóa, tính dồn": "Không", "Trong đó có tiến triển": "Không", "Lượt có tiến triển từ review 8 gần nhất": "Sau review quản trị lần thứ 9; review gần nhất ở đầu lượt 21:42 ngày 13/12/2026",
         "Lượt có tiến triển từ lần rà 32 gần nhất": "Chỉ sau một lần rà 32; review 8 không đổi số này"}
for prefix, value in (("Lượt đã lấy khóa, tính dồn", "81"), ("Trong đó có tiến triển", "80"), ("Lượt có tiến triển từ review 8 gần nhất", "7"), ("Lượt có tiến triển từ lần rà 32 gần nhất", "15")):
    report([line for line in L if line.startswith(f"| {prefix} |")] == [f"| {prefix} | {value} | {NOTES[prefix]} |"], f"counter row {prefix!r} == {value}")
report(not any(line.startswith(("| Trong đó thất bại", "| Lượt BUSY")) for line in L), "the failed and no-lock counters are not new lines")
row = next((line for line in L if line.startswith("**Checkpoint cho lượt kế")), "")
report(bool(row) and sum(line.startswith("**Checkpoint") for line in L) == 1, "one new checkpoint line")
for phrase in ("(ghi lúc ", " ngày 14/12/2026).** Việc ưu tiên: lượt 82 mở bằng review quản trị lần thứ 10 (mẫu: `$W/tmp/r66.py` và `$W/tmp/r74.py`", "mã phần một ở `4b4d231`) và làm phần còn lại của phần một",
              "(1) trang của phần một cho đúng người nhận ở `app/static`", "(4) rà từng tiêu chí của trường 10", "Sau AD-58: AD-57, AD-60, AD-59 (review 8 lần thứ 9; đề xuất G-10 chờ chủ dự án)",
              "Việc dang: không có mã dở; cây sạch sau commit ghi sổ. Khâu chốt:", "`$W/tmp/r81.py` cho lượt viết mã", "`$W/tmp/r80.py` cho lượt mở một hạng mục",
              "của PR & Influence ở mức 1, của bộ nhận webhook ở mức 1 và của báo giá ở mức 1; ghi fingerprint runtime của cây trước khi chạy `migrate`",
              "Lịch: ở đầu tám lượt 74, 75, 76, 77, 78, 79, 80 và 81 liên tiếp ứng dụng báo `enabled` 0, `paused` trong khi cả tám lượt", "Đầu lượt 82 nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới"):
    once(row, phrase, "checkpoint")
report(row.count("**Checkpoint") == 1 and row.startswith("**Checkpoint cho lượt kế (ghi lúc ") and row.endswith("không tự làm gì thêm."), "checkpoint keeps one heading and ends with the schedule sentence")
row = next((line for line in L if line.startswith("| AD-58 | 3 · ")), "")
report(row.endswith("| IN_PROGRESS |") and "Mã phần một ở `4b4d231` (lượt 81, " in row, "section 7 row of AD-58 stays IN_PROGRESS and names the code")
FIELDS = {re.match(r"^\| (\d+)\. ", line).group(1): line for line in L if re.match(r"^\| \d+\. ", line)}
report(sorted(FIELDS, key=int) == ["9", "10", "11", "14", "15"], f"the grown sheet fields are 9, 10, 11, 14, 15: {sorted(FIELDS, key=int)}")
for number, phrases in (
        ("9", ("Chốt ở lượt 81: bốn bảng (`service_items`, `quotes`, `quote_lines`, `orders`)", "trigger `quote_step` trên bảng báo giá là trọng tài của chuyển trạng thái", "đơn hàng được chèn trước khi báo giá chuyển sang đã đặt hàng", "(`GUARDS` của `app/quote_models.py`). |")),
        ("10", ("Tiến độ lượt ", "(tổng 13.500.000 do máy chủ tính)", "phiên bản dòng 2, tổng 18.500.000", "giá 185000.00", "(42501)", "(55000)", "cổng khởi động đạt trên PostgreSQL lab", "Chưa làm: trang của phần một với hành trình duyệt, tài liệu của phần, hợp đồng và phụ lục, phần đóng. |")),
        ("11", ("Kết quả lượt 81: `tests/test_quotes.py` có 5 hàm, 8 phép thử thu thập; SQLite 4 đạt, 4 bỏ qua; PostgreSQL lab 8 đạt, 0 bỏ qua ở lần chạy thứ ba", "SQLite 5 đạt, 5 bỏ qua; lab 10 đạt", "1 đạt, hai mục ghim mới", "0 cột quá hẹp", "1153 phép thử thu thập trên SQLite (720 đạt, 433 bỏ qua, 0 lỗi). |")),
        ("14", ("Thêm lượt 81:", "`AD-58b-default.log`", "`r81_anchors2.py`, `r81_facts.py`, `r81.py`. |")),
        ("15", ("Bàn giao từ lượt 81: mã ở `4b4d231`; lượt 82 mở bằng review quản trị lần thứ 10", "1440 px, 820 px và 390 px", "rà tiêu chí và đóng ở mức L3 trong lab. |"))):
    for phrase in phrases:
        once(FIELDS.get(number, ""), phrase, f"field {number}")
for line in FIELDS.values():
    report(line.rstrip().endswith(" |") and "  " not in line, f"field line closes with a pipe and has no double space: {line[:14]}")
row = one("| Kiểm thử |")
for phrase in ("Mặc định 1153 phép thử trên SQLite: 720 đạt, 433 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt ", ", cây `4b4d231`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-58 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19 và AD-56 ở lưu trữ phần E).",
              "Số của lượt 15:53 ngày 11/12/2026: 972 phép thử, 635 đạt, 337 bỏ qua."):
    once(row, phrase, "Kiểm thử")
row = one("| Kế tiếp |")
report(bool(re.search(r"; Lượt 81 \(\d\d:\d\d\): mã phần một của AD-58 \(`4b4d231`\): biểu giá dịch vụ, báo giá có dòng chụp giá theo phiên bản, đơn hàng của khách theo digest, thao tác lập SOW từ đơn hàng; 5 hàm phép thử đạt trên SQLite và PostgreSQL lab \|$", row)),
       "Kế tiếp ends with the sentence of run 81")
report(row.count("Lượt 80 (01:12): mở AD-58 bằng phiếu 15 trường ở mục 8 trước khi viết mã") == 1, "Kế tiếp keeps the sentence of run 80")
# --- archive: one journal row, one decision, two measures; one lesson ---------------------------------------------------------------------
journal = [line for line in A if line.startswith("| 2026-12-14, 01:26 đến ")]
decisions = [line for line in A if line.startswith("| 14/12/2026 | ") and "SOW của một đơn hàng do nhân viên lập" in line]
measures = [line for line in A if line.startswith("| `tests/test_quotes.py` trên PostgreSQL lab") or line.startswith("| Bộ mặc định trên SQLite, cây `4b4d231`")]
report(len(A) == 4 and len(journal) == 1 and len(decisions) == 1 and len(measures) == 2, f"archive: 4 lines = 1 journal + 1 decision + 2 measures ({len(journal)}, {len(decisions)}, {len(measures)})")
for line, cells in ((journal[0] if journal else "", 6), (decisions[0] if decisions else "", 6), (measures[0] if measures else "", 2), (measures[1] if len(measures) > 1 else "", 2)):
    report(bool(line) and line.count(" | ") == cells - 1 and line.endswith(" |") and " | |" not in line, f"row has {cells} cells: {line[:60]}")
for phrase in ("phép thử cháy trước khi có mã: 1 lỗi thu thập", "phiếu được bổ sung ở trường 6, trường 8 và trường 10", "`migrations/quotes/001_catalog.sql`", "/api/tenants/<tenant_id>/commercial", "SQLite 4 đạt, 4 bỏ qua; PostgreSQL lab 8 đạt, 0 bỏ qua ở lần chạy thứ ba",
              "phép thử kiểm kê 1 đạt với hai mục ghim mới", "fingerprint ghi một lần trước khi migrate của lab (`b3a7888b6d9c`)", "lượt thứ tám liên tiếp", "(12 phút sau khi lượt trước nhả khóa)", "dòng bọc, không kể dòng trống",
              "| `4b4d231` (mã, migration, phép thử, hai mục ghim của bảng kiểm kê) và commit sổ của lượt này |", "1153 thu thập (720 đạt, 433 bỏ qua, 0 lỗi, 43 subtest) trên cây `4b4d231`", "| Lượt 82: review quản trị lần thứ 10 ở đầu lượt"):
    once(journal[0] if journal else "", phrase, "journal")
for phrase in ("`sow_add` và `sow_revision_add`", "khóa yêu cầu `order:`", "trigger của cơ sở dữ liệu là trọng tài", "bảng nối thứ năm", "| Vòng tự động |"):
    once(decisions[0] if decisions else "", phrase, "decision")
lab = next((line for line in measures if line.startswith("| `tests/test_quotes.py`")), "")
default = next((line for line in measures if line.startswith("| Bộ mặc định")), "")
for phrase in ("8 đạt, 0 bỏ qua, 0 lỗi (16.23 s theo pytest) ở lần chạy thứ ba", "lần thứ nhất: 2 lỗi, 6 đạt ở nhánh postgres", "lần thứ hai: 2 lỗi, 6 đạt", "4 đạt, 4 bỏ qua ở lần thứ tư và thứ sáu", "thoát mã 4", "lần thứ ba: 1 lỗi, 3 đạt", "Lần cháy trước khi có mã trên cây `dd78d98`: 1 lỗi thu thập |"):
    once(lab, phrase, "measure lab")
for phrase in ("1153 thu thập, 720 đạt, 433 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (374,54 s)", "Sàn tăng 4 đạt và 4 bỏ qua", "(5 hàm, 8 phép thử thu thập: ba hàm dùng fixture `api` cho ba đạt và ba bỏ qua, một hàm thuần cho một đạt, một hàm chỉ có ý nghĩa trên lab cho một bỏ qua)",
              "(198 fingerprint trong tệp khóa), ghi sau fingerprint `d7e34236fe71` của lượt 80", "lab 10 đạt, 0 lỗi |"):
    once(default, phrase, "measure default")
report(len(N) == 1 and N[0].startswith("131. "), f"one lesson line numbered 131: {[line[:12] for line in N]}")
report(bool(N) and N[0].endswith("trong khi SQLite vẫn xanh. Lượt 81."), "lesson 131 ends with its run")
# --- what the sheet claims must be what the test asserts -----------------------------------------------------------------------------------
test = (repo / "tests" / "test_quotes.py").read_text(encoding="utf-8")
report("13500000" in test and "18500000" in test and '"185000.00"' in test and "PO-2026-042" in test, "the totals, the price and the PO reference are in tests/test_quotes.py")
lock = (repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8")
import json  # noqa: E402

keys = list(json.loads(lock)["fingerprints"])
report(keys[-1].startswith("b3a7888b6d9c") and len(keys) == 198 and keys[-2].startswith("d7e34236fe71"), "fingerprint claims match the lock file")
# --- the phrases of the previous state must be gone -----------------------------------------------------------------------------------------
GONE = ("ở đầu bảy lượt 74", "cả bảy lượt", "Tám mươi lượt định kỳ", "bảy mươi chín lượt có tiến triển", "Đầu lượt 81 nếu vẫn báo như vậy", "197 fingerprint trong tệp khóa;",
        "Việc kế: lấy khóa bằng mã `AD-58` và viết mã phần một theo phiếu", "đã mở bằng phiếu ở mục 8 ở lượt 01:12 ngày 14/12/2026, quyết định thiết kế ở lưu trữ phần B. Việc kế", "việc của hạng mục (biểu giá dịch vụ",
        "chưa bắt đầu", "fingerprint mới nhất `d7e34236fe71` ghi ở lượt 00:21 ngày 14/12/2026 sau khi", "nay ở lưu trữ phần E). Số của lượt 15:53", "| Lượt đã lấy khóa, tính dồn | 80 |", "| Trong đó có tiến triển | 79 |", "của PR & Influence ở mức 1 và của bộ nhận webhook ở mức 1; ghi fingerprint")
for phrase in GONE:
    report(body.count(phrase) == 0, f"gone: {phrase[:80]!r} ({body.count(phrase)})")
if "--where" in sys.argv:
    for phrase in GONE:
        offset = 0
        while body.find(phrase, offset) >= 0:
            at = body.find(phrase, offset)
            print(f"   at line {body.count(chr(10), 0, at) + 1}: …{body[max(0, at - 60):at + len(phrase) + 40]}…".replace("\n", " "))
            offset = at + 1
print("BAD checks:", bad)
