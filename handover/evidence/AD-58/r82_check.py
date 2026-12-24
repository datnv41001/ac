"""Run 82: count the phrases of the preview by script (a lint of zero problems is not proof): every row that the run writes must be there once and carry
its measured phrases once; the phrases of the previous run must be gone; the numbers claimed must match the files on disk.
Usage: r82_check.py <repo> <W> [--file <preview>] [--where]"""
import json
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
path = Path(sys.argv[sys.argv.index("--file") + 1]) if "--file" in sys.argv else W / "tmp" / "r82_preview.txt"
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


# --- ledger rows (22 lines), each once, each with its measured phrases --------------------------------------------------------------------
report(len(L) == 22, f"ledger has 22 new lines: {len(L)}")
row = one("| Milestone |")
for phrase in ("lần thứ 10 viết ở lượt ", " ngày 14/12/2026, lần thứ 9 ở lượt 21:42 ngày 13/12/2026, lần thứ 8 ở lượt 09:19 ngày 13/12/2026 và lần thứ 7 ở lượt 23:07 ngày 12/12/2026 (lưu trữ phần A)."):
    once(row, phrase, "Milestone")
row = one("| Lab |")
for phrase in ("Đo ở lượt ", " ngày 14/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27; sáu dòng migration của support desk, thương mại, thanh toán, PR & Influence, bộ nhận webhook và báo giá, mỗi dòng ở mức 1, đọc bằng lệnh từ các bảng phiên bản của lab)"):
    once(row, phrase, "Lab")
row = one("| Chờ chủ dự án |")
for phrase in ("bốn đề xuất chờ duyệt ở lưu trữ phần G: G-7", "và G-10 (một hạng mục về chất lượng đầu ra của các vai AI trước AD-58, AD-57, AD-60, AD-59; đề xuất ở lượt 74, ghi vào dòng này ở lượt 82)."):
    once(row, phrase, "Chờ chủ dự án")
row = one("| Hạng mục đang làm |")
for phrase in ("mã phần một ở `4b4d231`, phép thử chèn đối thủ và hai sửa đổi ở `32daaa7`", "7 hàm phép thử đã có", "lượt 83 lấy khóa bằng mã `AD-58` và làm trang của phần một theo phiếu", "`AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |"):
    once(row, phrase, "Hạng mục đang làm")
row = one("| Việc kế |")
for phrase in ("đã có mã phần một ở `4b4d231` (lượt 01:58 ngày 14/12/2026) và từ lượt ", "phép thử chèn đối thủ cho từng nhánh bắt lỗi với hai sửa đổi ở `32daaa7`; 7 hàm phép thử đạt trên SQLite và PostgreSQL lab, 6 đột biến bị bắt.",
               "Review quản trị lần thứ 10 viết ở đầu lượt 82 (sau tám lượt có tiến triển, không lượt nào thất bại hay không có khóa ở giữa), lần thứ 11 mở ở đầu lượt 90", "lần rà 32 kế tiếp ở đầu lượt 97.",
               "`$W/tmp/r82.py`", "`$W/tmp/r81.py` cho lượt viết mã của một hạng mục đã mở khi phiếu được bổ sung trước mã ở cùng lượt",
               "Việc kế: trang của phần một của `AD-58` (hành trình Chromium), rồi tài liệu của phần, hợp đồng và phụ lục, đóng ở mức L3 trong lab, rồi AD-57, AD-60, AD-59 theo review 8 lần thứ 10; đề xuất G-10 chờ chủ dự án; `AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi. |"):
    once(row, phrase, "Việc kế")
row = one("| Lượt trước |")
for phrase in ("2026-12-14, 02:11 đến ", "`AD-58` (IN_PROGRESS), không gọi mô hình", "Review quản trị lần thứ 10 viết ở đầu lượt", "221 phút giữ khóa; kiểm lại 80 con số test của lưu trữ và của sổ bằng script, 0 sai",
               "hai sửa đổi tối thiểu (`32daaa7`)", "`tests/test_quotes.py` với 7 hàm: SQLite 6 đạt, 6 bỏ qua; PostgreSQL lab 12 đạt; 6 đột biến, 6 bị bắt.",
               "1157 thu thập, 722 đạt, 435 bỏ qua, 0 lỗi, 43 subtest đạt (374,97 s); sàn tăng 2 đạt và 2 bỏ qua.", "fingerprint `2c5a2fe24b9a` ghi.", "lượt thứ chín liên tiếp, trong khi lượt vẫn tới |"):
    once(row, phrase, "Lượt trước")
row = one("| Lịch |")
for phrase in ("(lần kiểm gần nhất 14/12/2026 lúc 02:11)", "ở đầu chín lượt 74, 75, 76, 77, 78, 79, 80, 81 và 82 liên tiếp", "(lượt này mở lúc 02:11, 11 phút sau khi lượt 81 nhả khóa lúc 02:00:25)",
               "Tám mươi hai lượt định kỳ có khóa tính đến lượt này; trong đó tám mươi mốt lượt có tiến triển", "trong khi cả chín lượt vẫn được kích hoạt và tới",
               "ngày 14/12/2026 (lần thứ 10), lần thứ 11 mở ở đầu lượt 90", "lần kế ở đầu lượt 97 |"):
    once(row, phrase, "Lịch")
row = one("| Sàn test |")
for phrase in ("Mặc định (SQLite): chạy lại ở lượt ", " ngày 14/12/2026 trên cây `32daaa7` (thêm hai hàm phép thử của AD-58 trong `tests/test_quotes.py`: 7 hàm, 12 phép thử thu thập, 6 đạt, 6 bỏ qua;",
               "1157 phép thử thu thập, 722 đạt, 435 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (374,97 s). So với sàn trước đó (720 đạt, 433 bỏ qua): thêm 2 đạt và 2 bỏ qua",
               "Lý do ghi ở trường 11 của phiếu AD-58 ở mục 8. Trước đó, lượt 01:58 ngày 14/12/2026 trên cây `4b4d231` (", "1153 phép thử thu thập, 720 đạt, 433 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (374,54 s)."):
    once(row, phrase, "Sàn test")
row = one("| Fingerprint runtime |")
for phrase in ("fingerprint mới nhất `2c5a2fe24b9a` ghi ở lượt 02:22 ngày 14/12/2026 sau khi sửa lượt ghi đầu của báo giá của AD-58",
               "199 fingerprint trong tệp khóa; trước đó fingerprint `b3a7888b6d9c` ghi ở lượt 01:40 ngày 14/12/2026",
               "198 fingerprint trong tệp khóa lúc đó;", "197 fingerprint trong tệp khóa lúc đó;"):
    once(row, phrase, "Fingerprint runtime")
for prefix, value, pattern in (
        ("Lượt đã lấy khóa, tính dồn", "82", r"^\| Lượt đã lấy khóa, tính dồn \| 82 \| Không \|$"),
        ("Trong đó có tiến triển", "81", r"^\| Trong đó có tiến triển \| 81 \| Không \|$"),
        ("Lượt có tiến triển từ review 8 gần nhất", "0", r"^\| Lượt có tiến triển từ review 8 gần nhất \| 0 \| Sau review quản trị lần thứ 10; review gần nhất ở đầu lượt \d\d:\d\d ngày 14/12/2026 \|$"),
        ("Lượt có tiến triển từ lần rà 32 gần nhất", "16", r"^\| Lượt có tiến triển từ lần rà 32 gần nhất \| 16 \| Chỉ sau một lần rà 32; review 8 không đổi số này \|$")):
    hits = [line for line in L if line.startswith(f"| {prefix} |")]
    report(len(hits) == 1 and bool(re.match(pattern, hits[0])), f"counter row {prefix!r} == {value}")
report(not any(line.startswith(("| Trong đó thất bại", "| Lượt BUSY")) for line in L), "the failed and no-lock counters are not new lines")
row = next((line for line in L if line.startswith("**Checkpoint cho lượt kế")), "")
report(bool(row) and sum(line.startswith("**Checkpoint") for line in L) == 1, "one new checkpoint line")
for phrase in ("(ghi lúc ", " ngày 14/12/2026).** Việc ưu tiên: lượt 83 lấy khóa bằng mã `AD-58` (đang IN_PROGRESS; mã phần một ở `4b4d231`, phép thử chèn đối thủ và hai sửa đổi ở `32daaa7`)",
               "mẫu: `$W/tmp/r78.py`", "với hành trình Chromium (trong phép thử duyệt phải import fixture `client` của `tests/browser_c3_content_gate.py`", "1440 px, 820 px và 390 px",
               "Quy định của review lần thứ 10 từ lượt này: mỗi lượt thêm tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11",
               "Sau AD-58: AD-57, AD-60, AD-59 (review 8 lần thứ 10; đề xuất G-10 chờ chủ dự án)",
               "`$W/tmp/r82.py`", "Lịch: ở đầu chín lượt 74, 75, 76, 77, 78, 79, 80, 81 và 82 liên tiếp ứng dụng báo `enabled` 0, `paused` trong khi cả chín lượt",
               "Đầu lượt 83 nếu vẫn báo như vậy thì ghi lại và báo, không tự tạo lịch mới"):
    once(row, phrase, "checkpoint")
report(row.count("**Checkpoint") == 1 and row.endswith("không tự làm gì thêm."), "checkpoint keeps one heading and ends with the schedule sentence")
row = next((line for line in L if line.startswith("| AD-58 | 3 · ")), "")
report(row.endswith("| IN_PROGRESS |") and "lượt 82: phép thử chèn đối thủ cho từng nhánh bắt lỗi và hai sửa đổi (`32daaa7`);" in row, "section 7 row of AD-58 stays IN_PROGRESS and names run 82")
FIELDS = {re.match(r"^\| (\d+)\. ", line).group(1): line for line in L if re.match(r"^\| \d+\. ", line)}
report(sorted(FIELDS, key=int) == ["9", "10", "11", "14", "15"], f"the grown sheet fields are 9, 10, 11, 14, 15: {sorted(FIELDS, key=int)}")
for number, phrases in (
        ("9", ("Sửa ở lượt 82: câu «mỗi trigger của PostgreSQL có bản giữ tương ứng trong SQLite» của lượt 81 chưa chính xác.", "luật «báo giá đã đóng không bị đổi lại».", "giờ gửi và giờ đóng bắt buộc. |")),
        ("10", ("tiêu chí mới đạt trên SQLite và PostgreSQL lab; 6 đột biến bị bắt.", "cả hai đã sửa ở `32daaa7`.", "Chưa làm: trang của phần một với hành trình duyệt, tài liệu của phần, hợp đồng và phụ lục, phần đóng. |")),
        ("11", ("Kết quả lượt 82: tệp có 7 hàm, 12 phép thử thu thập; SQLite 6 đạt, 6 bỏ qua (ba lần chạy); PostgreSQL lab 12 đạt ở lần đầu; 6 đột biến, 6 bị bắt; bộ mặc định 1157 thu thập (722 đạt, 435 bỏ qua). Phần còn nợ của lượt 81 đã xong. |",)),
        ("14", ("Thêm lượt 82:", "`$W/evidence/AD-58/review10-facts.json`", "`review10-archive-recheck.txt`", "`AD-58c-mutation-summary.log`, `AD-58c-default.log`", "`r82_mutate.py`, `r82.py`. |")),
        ("15", ("Bàn giao từ lượt 82: lượt 83 lấy khóa bằng mã `AD-58` và làm trang của phần một với hành trình Chromium ở 1440 px, 820 px và 390 px", "import fixture `client` của `tests/browser_c3_content_gate.py`", "rồi đóng ở mức L3 trong lab. |"))):
    for phrase in phrases:
        once(FIELDS.get(number, ""), phrase, f"field {number}")
for line in FIELDS.values():
    report(line.rstrip().endswith(" |") and "  " not in line, f"field line closes with a pipe and has no double space: {line[:14]}")
row = one("| Kiểm thử |")
for phrase in ("Mặc định 1157 phép thử trên SQLite: 722 đạt, 435 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (lượt ", ", cây `32daaa7`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test»",
               "Số của lượt 15:53 ngày 11/12/2026: 972 phép thử, 635 đạt, 337 bỏ qua."):
    once(row, phrase, "Kiểm thử")
row = one("| Kế tiếp |")
report(bool(re.search(r"; Lượt 82 \(\d\d:\d\d\): review quản trị lần thứ 10, kiểm lại số của lưu trữ bằng script \(0 sai\), phép thử chèn đối thủ cho từng nhánh bắt lỗi của báo giá với hai sửa đổi \(`32daaa7`\), ba dòng lỗi thời của mục 0 sửa lại \|$", row)),
       "Kế tiếp ends with the sentence of run 82")
report(row.count("Lượt 81 (01:58): mã phần một của AD-58 (`4b4d231`)") == 1, "Kế tiếp keeps the sentence of run 81")
# --- archive: 12 review lines + 1 journal + 1 decision + 2 measures = 16; 2 lessons -------------------------------------------------------
review_head = [line for line in A if line.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 10)")]
review_scope = [line for line in A if line.startswith("Phạm vi: tám lượt định kỳ có tiến triển, từ lượt 74")]
review_points = [line for line in A if re.match(r"^(?:[1-9]|10)\. \*\*", line)]
journal = [line for line in A if line.startswith("| 2026-12-14, 02:11 đến ")]
decisions = [line for line in A if line.startswith("| 14/12/2026 | Từ lượt 83:")]
measures = [line for line in A if line.startswith("| `tests/test_quotes.py` trên PostgreSQL lab") or line.startswith("| Bộ mặc định trên SQLite, cây `32daaa7`")]
report(len(A) == 16 and len(review_head) == 1 and len(review_scope) == 1 and len(review_points) == 10 and len(journal) == 1 and len(decisions) == 1 and len(measures) == 2,
       f"archive: 16 lines = 12 review + 1 journal + 1 decision + 2 measures ({len(A)}, {len(review_points)}, {len(journal)}, {len(decisions)}, {len(measures)})")
for line, cells in ((journal[0] if journal else "", 6), (decisions[0] if decisions else "", 6), (measures[0] if measures else "", 2), (measures[1] if len(measures) > 1 else "", 2)):
    report(bool(line) and line.count(" | ") == cells - 1 and line.endswith(" |") and " | |" not in line, f"row has {cells} cells: {line[:60]}")
for phrase in ("Review quản trị lần thứ 10 ở đầu lượt", "tám lượt giữ khóa 221 phút", "kiểm lại 80 con số test của lưu trữ và của sổ bằng script, 69 trong các dòng ghi trước lượt 80, 0 sai",
               "ba dòng lỗi thời của mục 0 sửa lại: «Milestone», «Lab», «Chờ chủ dự án»", "Hai sửa đổi tối thiểu ở `32daaa7`", "`tests/test_quotes.py` với 7 hàm, 12 phép thử thu thập: SQLite 6 đạt, 6 bỏ qua",
               "PostgreSQL lab 12 đạt ở lần chạy đầu; 6 đột biến, 6 bị bắt.", "1157 thu thập, 722 đạt, 435 bỏ qua, 0 lỗi, 43 subtest đạt (374,97 s); sàn tăng 2 đạt và 2 bỏ qua",
               "fingerprint `2c5a2fe24b9a` ghi trước khi migrate của lab", "lượt thứ chín liên tiếp", "(11 phút sau khi lượt trước nhả khóa)", "411 dòng bọc, không kể dòng trống",
               "| `32daaa7` (phép thử, hai sửa đổi, tệp khóa runtime) và commit sổ của lượt này |"):
    once(journal[0] if journal else "", phrase, "journal")
for phrase in ("tối đa 700 ký tự ở trường 10 và 500 ký tự ở trường 11", "Phiếu của AD-56 sau khi đóng dài 20051 ký tự (trường tiêu chí 5395)", "Vòng tự động theo ủy quyền của review; chủ dự án có thể bác |"):
    once(decisions[0] if decisions else "", phrase, "decision")
lab = next((line for line in measures if line.startswith("| `tests/test_quotes.py`")), "")
default = next((line for line in measures if line.startswith("| Bộ mặc định")), "")
for phrase in ("12 đạt, 0 bỏ qua, 0 lỗi (24.09 s theo pytest) ở lần chạy đầu.", "6 đạt, 6 bỏ qua ở lần thứ ba", "lần thứ nhất: 1 lỗi, 5 đạt", "lần thứ hai: 1 lỗi, 5 đạt",
               "6 (5 nhánh bắt lỗi của một đường ghi bị vô hiệu, 1 guard SQLite bị tắt), 6 trên 6 làm phép thử đỏ"):
    once(lab, phrase, "measure lab")
for phrase in ("1157 thu thập, 722 đạt, 435 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt (374,97 s).", "Sàn tăng 2 đạt và 2 bỏ qua",
               "Fingerprint runtime mới `2c5a2fe24b9a` (199 fingerprint trong tệp khóa), ghi sau fingerprint `b3a7888b6d9c` của lượt 81"):
    once(default, phrase, "measure default")
report(len(N) == 2 and N[0].startswith("132. ") and N[1].startswith("133. "), f"two lesson lines numbered 132 and 133: {[line[:12] for line in N]}")
report(len(N) == 2 and N[0].endswith("Lượt 82.") and N[1].endswith("Lượt 82."), "lessons 132 and 133 end with their run")
report(len(N) == 2 and "giữ «báo giá đã đóng không bị đổi lại» nhưng" in N[1] and "Khi viết «mỗi trigger có bản phản chiếu»" in N[1], "lesson 133 spaces guillemets cleanly")
# --- match files on disk -------------------------------------------------------------------------------------------------------------------
lock = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
keys = list(lock["fingerprints"])
report(keys[-1].startswith("2c5a2fe24b9a") and len(keys) == 199 and keys[-2].startswith("b3a7888b6d9c"), "fingerprint claims match the lock file")
recheck = (W / "evidence" / "AD-58" / "review10-archive-recheck.txt").read_text(encoding="utf-8")
report("counts checked: 80 | add up and found in a log: 80 | not verified: 0" in recheck and "rows written before run 80: 69 checked, 69 verified" in recheck, "recheck claims match review10-archive-recheck.txt")
# --- phrases of the previous state (and fixed typos) must be gone --------------------------------------------------------------------------
GONE = ("ở đầu tám lượt 74", "trong khi cả tám lượt vẫn được kích hoạt", "Tám mươi mốt lượt định kỳ", "tám mươi lượt có tiến triển",
        "Đầu lượt 82 nếu vẫn báo như vậy", "198 fingerprint trong tệp khóa;", "lần thứ 10 mở ở đầu lượt 82",
        "ba đề xuất chờ duyệt ở lưu trữ phần G", "Đo ở lượt 12:04 ngày 13/12/2026: `amc-auto-pg`",
        "lần thứ 8 viết ở lượt 09:19 ngày 13/12/2026, lần thứ 7", "Việc kế: phần còn lại của `AD-58`",
        "| Lượt đã lấy khóa, tính dồn | 81 |", "| Trong đó có tiến triển | 80 |",
        "| Lượt có tiến triển từ review 8 gần nhất | 7 |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 15 |",
        "giữ«báo giá", "6 nhánh bắt lỗi")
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
