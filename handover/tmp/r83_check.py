"""Run 83: count the phrases of the preview by script (zero lint problems is not proof).
Usage: r83_check.py <repo> <W> [--file <preview>] [--where]"""
import json
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
path = Path(sys.argv[sys.argv.index("--file") + 1]) if "--file" in sys.argv else W / "tmp" / "r83_preview.txt"
text = path.read_text(encoding="utf-8")
first, last = text.index("\nLEDGER\n"), text.index("\nPROBLEMS\n")
body = text[first:last]
ledger, archive = body.split("\nARCHIVE\n")
arows_text, lessons = archive.split("\nLESSONS\n")
L = [line for line in ledger.split("\n") if line.strip() and line.strip() != "LEDGER"]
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


# --- 17 ledger lines ---
report(len(L) == 17, f"ledger has 17 new lines: {len(L)}")
row = one("| Hạng mục đang làm |")
for phrase in ("mã phần một ở `4b4d231`, phép thử chèn đối thủ và hai sửa đổi ở `32daaa7`, trang phần một ở `46a3240`",
               "trang `#/quotes` với hành trình Chromium đã có", "lượt 84 lấy khóa bằng mã `AD-58` viết tài liệu phần một và sửa lọc báo giá rút chưa gửi",
               "`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"):
    once(row, phrase, "Hạng mục đang làm")
row = one("| Việc kế |")
for phrase in ("đã có mã phần một ở `4b4d231`, phép thử chèn đối thủ và hai sửa đổi ở `32daaa7` (7 hàm đạt, 6 đột biến bị bắt)",
               "trang phần một `#/quotes` ở `46a3240` với hành trình Chromium đạt ở ba độ rộng, sáng và tối.",
               "Việc kế: tài liệu phần một của `AD-58` và sửa lọc báo giá nháp rút chưa gửi, rồi hợp đồng và phụ lục, đóng ở mức L3 trong lab, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ 10; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. |"):
    once(row, phrase, "Việc kế")
row = one("| Lượt trước |")
for phrase in ("2026-12-14, 02:49 đến ", "`AD-58` (IN_PROGRESS), không gọi mô hình. Trang phần một `#/quotes` (`46a3240`)",
               "Hành trình Chromium (`tests/browser_quotes.py` + `tests/browser_commercial.py`): 3 đạt (20,17 s), 18 ảnh ở 1440/820/390 px sáng/tối, 276 mẫu chữ, tương phản thấp nhất 6.923",
               "Bộ mặc định trên `46a3240`: 1157 thu thập, 722 đạt, 435 bỏ qua, 0 lỗi, 43 subtest đạt", "lượt thứ mười liên tiếp, trong khi lượt vẫn tới |"):
    once(row, phrase, "Lượt trước")
row = one("| Lịch |")
for phrase in ("(lần kiểm gần nhất 14/12/2026 lúc 02:46)", "ở đầu mười lượt 74, 75, 76, 77, 78, 79, 80, 81, 82 và 83 liên tiếp",
               "(lượt này mở lúc 02:49, 8 phút sau khi lượt 82 nhả khóa lúc 02:41:09)",
               "Tám mươi ba lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi hai lượt có tiến triển",
               "trong khi cả mười lượt vẫn được kích hoạt và tới", "lần thứ 11 mở ở đầu lượt 90", "lần kế ở đầu lượt 97 |"):
    once(row, phrase, "Lịch")
row = one("| Sàn test |")
for phrase in ("Mặc định (SQLite): chạy lại ở lượt ", " ngày 14/12/2026 trên cây `46a3240` (trang phần một của AD-58: bảy tệp dưới `app/static` và tệp hành trình `tests/browser_quotes.py`",
               "1157 phép thử thu thập, 722 đạt, 435 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (363,64 s)", "So với sàn trước đó (722 đạt, 435 bỏ qua): không đổi số.",
               "Trước đó, lượt 02:40 ngày 14/12/2026 trên cây `32daaa7` ("):
    once(row, phrase, "Sàn test")
for prefix, value, pattern in (
        ("Lượt đã lấy khóa, tính dồn", "83", r"^\| Lượt đã lấy khóa, tính dồn \| 83 \| Không \|$"),
        ("Trong đó có tiến triển", "82", r"^\| Trong đó có tiến triển \| 82 \| Không \|$"),
        ("Lượt có tiến triển từ review 8 gần nhất", "1", r"^\| Lượt có tiến triển từ review 8 gần nhất \| 1 \| Sau review quản trị lần thứ 10; review gần nhất ở đầu lượt 02:40 ngày 14/12/2026 \|$"),
        ("Lượt có tiến triển từ lần rà 32 gần nhất", "17", r"^\| Lượt có tiến triển từ lần rà 32 gần nhất \| 17 \| Chỉ sau một lần rà 32; review 8 không đổi số này \|$")):
    hits = [line for line in L if line.startswith(f"| {prefix} |")]
    report(len(hits) == 1 and bool(re.match(pattern, hits[0])), f"counter row {prefix!r} == {value}")
row = next((line for line in L if line.startswith("**Checkpoint cho lượt kế")), "")
report(bool(row) and sum(line.startswith("**Checkpoint") for line in L) == 1, "one new checkpoint line")
for phrase in ("Việc ưu tiên: lượt 84 lấy khóa bằng mã `AD-58` (đang IN_PROGRESS; mã `4b4d231`, phép thử chèn đối thủ và hai sửa đổi `32daaa7`, trang phần một `46a3240`)",
               "(1) sửa lọc hiển thị cho `client_viewer` để báo giá nháp bị rút trước khi gửi (`sent_at` trống) không lộ cho khách",
               "(2) tài liệu phần một (ví dụ `docs/COMMERCIAL-QUOTES.md`) theo cấu trúc `docs/PR16-ONBOARDING.md`",
               "Giữ quy định review lần thứ 10: tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11 mỗi lượt",
               "Lịch: ở đầu mười lượt 74, 75, 76, 77, 78, 79, 80, 81, 82 và 83 liên tiếp ứng dụng báo `enabled` 0, `paused` trong khi cả mười lượt",
               "Đầu lượt 84 nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới"):
    once(row, phrase, "checkpoint")
row = next((line for line in L if line.startswith("| AD-58 | 3 · ")), "")
report(row.endswith("| IN_PROGRESS |") and "lượt 83: trang phần một `#/quotes` và hành trình Chromium (`46a3240`);" in row, "section 7 row of AD-58 names run 83")
FIELDS = {re.match(r"^\| (\d+)\. ", line).group(1): line for line in L if re.match(r"^\| \d+\. ", line)}
report(sorted(FIELDS, key=int) == ["10", "11", "14", "15"], f"the grown sheet fields are 10, 11, 14, 15: {sorted(FIELDS, key=int)}")
for number, phrases in (
        ("10", ("trang phần một (`#/quotes`, `46a3240`) đạt ở 1440 px, 820 px và 390 px, sáng và tối, bằng bàn phím trên Chromium",
                "Phát hiện khi xem ảnh 390 px: báo giá nháp bị rút trước khi gửi (`sent_at` trống) vẫn hiện với khách",
                "Chưa làm: tài liệu phần một, hợp đồng và phụ lục, sửa lọc báo giá rút chưa gửi, phần đóng. |")),
        ("11", ("Kết quả lượt 83: `tests/browser_quotes.py` (2 hàm) + `tests/browser_commercial.py` (1 hàm) đạt 3/3 trên cây `46a3240`", "khóa runtime `APPROVED` (không fingerprint mới). |")),
        ("14", ("Thêm lượt 83: `$W/evidence/AD-58/browser-committed/` (18 ảnh và `browser-observations.json`)", "`AD-58d-journeys-committed.log`", "công cụ `$W/tmp/r83.py`. |")),
        ("15", ("Bàn giao từ lượt 83: trang phần một ở `46a3240`; lượt 84 lấy khóa bằng mã `AD-58`", "đóng ở mức L3 trong lab. |"))):
    for phrase in phrases:
        once(FIELDS.get(number, ""), phrase, f"field {number}")
row = one("| Kiểm thử |")
for phrase in ("Mặc định 1157 phép thử trên SQLite: 722 đạt, 435 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt ", ", cây `46a3240`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test»"):
    once(row, phrase, "Kiểm thử")
row = one("| Kế tiếp |")
report(bool(re.search(r"; Lượt 83 \(\d\d:\d\d\): trang phần một `#/quotes` của AD-58 \(`46a3240`\): biểu giá, báo giá, đặt hàng theo digest, lập SOW từ đơn hàng; hành trình Chromium 3 đạt ở ba độ rộng, sáng và tối, bằng bàn phím \|$", row)),
       "Kế tiếp ends with run 83")
# --- archive: 4 lines (1 journal + 1 decision + 2 measures); 1 lesson ---
journal = [line for line in A if line.startswith("| 2026-12-14, 02:49 đến ")]
decisions = [line for line in A if line.startswith("| 14/12/2026 | Trang biểu giá và báo giá phần một")]
measures = [line for line in A if line.startswith("| `tests/browser_quotes.py` trên Chromium") or line.startswith("| Bộ mặc định trên SQLite, cây `46a3240`")]
report(len(A) == 4 and len(journal) == 1 and len(decisions) == 1 and len(measures) == 2, f"archive: 4 lines = 1 journal + 1 decision + 2 measures ({len(A)})")
for line, cells in ((journal[0] if journal else "", 6), (decisions[0] if decisions else "", 6), (measures[0] if measures else "", 2), (measures[1] if len(measures) > 1 else "", 2)):
    report(bool(line) and line.count(" | ") == cells - 1 and line.endswith(" |") and " | |" not in line, f"row has {cells} cells: {line[:60]}")
report(len(N) == 1 and N[0].startswith("134. ") and N[0].endswith("Lượt 83."), f"one lesson line 134: {[line[:12] for line in N]}")
# --- match files on disk ---
obs = json.loads((W / "evidence" / "AD-58" / "browser-committed" / "browser-observations.json").read_text(encoding="utf-8"))
report(obs["browser"] in body and str(obs["steps"]["order_to_sow_ms"]) in body and len(obs["readings"]) == 18, "browser observations match preview")
# --- phrases of run 82 must be gone ---
GONE = ("ở đầu chín lượt 74", "trong khi cả chín lượt vẫn được kích hoạt", "Tám mươi hai lượt định kỳ", "tám mươi mốt lượt có tiến triển",
        "Đầu lượt 83 nếu vẫn báo như vậy", "Việc kế: trang của phần một của `AD-58` (hành trình Chromium)",
        "| Lượt đã lấy khóa, tính dồn | 82 |", "| Trong đó có tiến triển | 81 |",
        "| Lượt có tiến triển từ review 8 gần nhất | 0 |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 16 |")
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
sys.exit(0 if bad == 0 else 1)
