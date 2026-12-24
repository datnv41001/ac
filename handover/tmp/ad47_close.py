"""Close AD-47 in the ledger and archive: record the tenth scheduled run.

Usage: ad47_close.py <repo> <W> <code commit short> <opening commit short> <AT> [--dry]
Run after the code commit; the tree is then clean.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import append_to_row, edit_cells, eol_of, git, insert_after, insert_before, load, num, one, replace_row, save, summary_of  # noqa: E402

REPO, W, CODE, OPENING, AT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
DRY = "--dry" in sys.argv[6:]
LOGS = W / "logs"
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"


def log(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


# --- facts ------------------------------------------------------------------------------------
assert git(REPO, "rev-parse", "HEAD").strip().startswith(CODE) and git(REPO, "rev-parse", "HEAD~1").strip().startswith(OPENING)
assert sorted(git(REPO, "show", "--name-only", "--format=", "HEAD").split()) == ["scripts/auto_lab.py", "tests/test_auto_lab.py"]
assert not git(REPO, "status", "--short").strip()
assert "All checks passed!" in log("AD-47-ruff.log")
red, red_secs = summary_of(log("AD-47-red.log"))
green, green_secs = summary_of(log("AD-47-green.log"))
assert red.startswith("2 failed, 1 passed") and green.startswith("3 passed")
default = log("AD-47-default.log")
assert f"tree {OPENING} uncommitted=2" in default.split("\n")[0], default.split("\n")[0]  # measured on the tree that became the code commit
floor, floor_secs = summary_of(default)
assert int(re.search(r"pytest exit=(\d+)", default).group(1)) == 0
d_passed, d_skipped = int(re.search(r"(\d+) passed", floor).group(1)), int(re.search(r"(\d+) skipped", floor).group(1))
found = re.search(r"(\d+) subtests passed", floor)
d_subtests = int(found.group(1)) if found else 0
assert d_passed >= 621 and d_skipped == 335 and " failed" not in floor and " xfail" not in floor, floor
floor_result = (f"{num(d_passed + d_skipped)} phép thử thu thập, {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail, {num(d_subtests)} subtest đạt "
                f"({floor_secs.replace('.', ',')} s)")
repro = log("AD-47-repro.log")
assert repro.count("exit 0;") == 2 and "decoy listed: True" in repro and "mode -X utf8" in repro
probe = log("AD-47-encoding-probe.log")
assert "IBM437" in probe and "utf-8" in probe
auto = log("AD-47-automation-check.log")
assert auto.count("IDENTICAL") == 1 and "DIFFERENT" not in auto
app_state = re.search(r"enabled: (\d) \| status: (\w+)", auto).groups()
before, after = log("AD-47-model-before.txt").strip(), log("AD-47-model-after.txt").strip()
assert before == after == "51"  # no model call in this run

# --- ledger -----------------------------------------------------------------------------------
text = load(REPO, LEDGER)
eol = eol_of(text)
rows = text.split(eol)
start, end = one(rows, "### AD-47 · `auto_lab.py run-status`"), one(rows, "## 9. Milestone hiện tại và tiêu chí")
brief = [line for line in rows[start:end] if line.strip()]
assert brief[1].startswith("Ưu tiên bậc 5") and len([line for line in brief if line.startswith("| ")]) == 16
del rows[start:end]
insert_before(rows, "## 9. Milestone hiện tại và tiêu chí", [
    "### Chưa có phiếu đang mở", "",
    "Không có phiếu đang mở. AD-02, AD-03, AD-25, AD-43, AD-47, phiếu của lượt 14:39 và phiếu chốt M1 đã đóng; phiếu của chúng ở lưu trữ phần E. Lượt kế lập phiếu 15 trường cho AD-34 trước khi làm.", "",
])
replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | Không có hạng mục `IN_PROGRESS`. AD-47 đóng ở lượt 19:40 (DONE, L3): `auto_lab.py run-status` không còn sập khi đầu ra PowerShell có byte ngoài ASCII; phần liệt kê tiến trình "
    "hiện đúng chữ tiếng Việt; có phép thử trong bộ mặc định. Lượt này không gọi mô hình và không đổi mã sản phẩm |")
i = one(rows, "| Việc kế |")
rows[i] = rows[i].replace("AD-47 trước (nhỏ, khoảng mười phút): làm cho `auto_lab.py run-status` không sập dưới chế độ UTF-8 của Python, có phép thử, chạy bộ mặc định; rồi AD-34:", "AD-34:")
assert rows[i].startswith("| Việc kế | AD-34:")
rows[i] = rows[i].replace(" Lưu ý vận hành: ứng dụng đang báo lịch tạm dừng (dòng «Lịch»); lượt kế chỉ diễn ra khi chủ dự án bật lại", "")
replace_row(rows, "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 19:40 đến {AT}: đóng AD-47. Đo: PowerShell mặc định ghi đầu ra bị chuyển hướng theo IBM437; đặt UTF-8 thì ra UTF-8 đúng. Sửa `processes()` của `scripts/auto_lab.py`: "
    f"yêu cầu UTF-8 từ PowerShell, giải mã byte với thay thế ký tự lỗi, trả rỗng khi lệnh lỗi hoặc thiếu PowerShell. Phép thử mới `{red}` với mã cũ (`$W/logs/AD-47-red.log`), `{green}` với mã mới; tái hiện thật với "
    f"một tiến trình mang chữ tiếng Việt: `run-status` thoát 0 ở cả hai chế độ. Bộ mặc định trên cây đúng bằng commit mã `{CODE}`: {floor_result}. Không gọi mô hình (số khối `prompt eval time` trước và sau lượt đều là {before}). "
    "Lịch: ứng dụng vẫn báo tạm dừng nhưng lượt này vẫn được kích hoạt và làm việc tới nơi. Commit mã `{CODE}`, cộng commit ghi sổ |".replace("{CODE}", CODE))
replace_row(rows, "| Lịch |",
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 11/12/2026 lúc 19:45). Ứng dụng vẫn báo `enabled` {app_state[0]}, trạng thái `{app_state[1]}` (từ 19:25), "
    "nhưng lượt định kỳ 19:40 vẫn được kích hoạt và làm việc tới nơi; vòng tự động không tự tạm dừng. Chủ dự án nên kiểm tra trên trang Automations vì trạng thái hiển thị chưa khớp với thực tế. "
    "Mười lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 kế tiếp sau sáu lượt có tiến triển nữa |")
replace_row(rows, "| Sàn test |",
    f"| Sàn test | Mặc định (SQLite), đo ở lượt 19:40 trên cây đúng bằng commit mã `{CODE}`: {floor_result}. So với sàn cũ (618 đạt, 335 bỏ qua): thêm ba phép thử của công cụ lab, không có phép thử nào bỏ qua thêm. "
    "Cùng bộ có nhánh PostgreSQL (`AMC_TEST_PG=1`), lược đồ 27: số đo gần nhất là của lượt 15:53 trên cây mã `00813faf` (944 đạt, 3 lỗi thuộc AD-44, 2 bỏ qua); hai lượt gần đây không chạy lại vì mã sản phẩm không đổi. "
    "Phép thử hành trình `browser_*.py` không thuộc bộ mặc định (AD-38). Phân loại phép thử bỏ qua ở [`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md) |")
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 10 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 10 | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 2 | Sau một lần review 8; review gần nhất ở đầu lượt 18:57 ngày 11/12/2026 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 10 | Chỉ sau một lần rà 32; review 8 không đổi số này |")
replace_row(rows, "**Checkpoint cho lượt kế (ghi lúc ",
    f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: AD-34 theo dòng «Việc kế». Bắt đầu bằng: đọc phần H của Master Instructions và kiểm kê `docs/evaluation`, `tests/evaluation`, "
    "`docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md` trước khi tạo mới; viết bảng 21 tiêu chí ↔ dụng cụ có sẵn ↔ phần phải xây; nguồn vào lưu trữ phần C. AD-34 là hạng mục nghiên cứu có phiếu: dành trọn lượt, "
    "không gọi mô hình nếu chưa ghi ngân sách. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27. Bài học cần giữ: (1) bộ mặc định không thấy chính sách PostgreSQL; "
    "(2) cột JSON của ORM nhận `None` thành JSON null; (3) một phép thử chạy mã cũ có thể đỏ vì nhiều lớp; (4) không kết thúc lượt khi còn việc nợ; (5) script ghi sổ dùng thư viện chung `..\\tmp\\run_docs_lib.py`: "
    "hàm thay dòng tự từ chối khi mất ô đầu, hàm lấy số giây không kèm đơn vị; (6) khi đo độ ổn định, băm cả phần đầu vào; (7) công cụ gọi PowerShell nên đọc byte rồi tự giải mã, không dùng `text=True`; "
    "(8) không dùng `stash` hay `reset` để kiểm lại RED: RED được ghi ở log riêng ngay khi viết phép thử. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. "
    "Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
replace_row(rows, "| AD-47 |",
    "| AD-47 | 5 · `auto_lab.py run-status` sập (mã thoát 1) khi được gọi với `-X utf8` trong lúc một tiến trình Python được liệt kê có ký tự không phải ASCII trên dòng lệnh. Đã sửa ở lượt 19:40: PowerShell được đặt ghi UTF-8, "
    "công cụ đọc byte và giải mã UTF-8 với thay thế ký tự lỗi, trả rỗng khi lệnh lỗi hoặc thiếu PowerShell; `tests/test_auto_lab.py` thuộc bộ mặc định | Hàm liệt kê tiến trình của công cụ có phép thử với dữ liệu mẫu; "
    "`run-status` in được dòng khóa trong mọi trường hợp; bộ mặc định không giảm | DONE |")
edit_cells(rows, "| `auto_lab.py run-status` sập (mã thoát 1) dưới chế độ UTF-8", 4,
           c4="Đã xử lý ở AD-47 (lượt 19:40): phép thử với byte mẫu đỏ với mã cũ, xanh với mã mới; tái hiện thật thoát mã 0 ở cả hai chế độ")
replace_row(rows, "| Hạng mục của vòng tự động |", "| Hạng mục của vòng tự động | 48 hạng mục (AD-00 đến AD-47): DONE 8, OPEN 40, IN_PROGRESS 0, BLOCKED 0 |")
replace_row(rows, "| Kiểm thử |",
    f"| Kiểm thử | Mặc định {num(d_passed + d_skipped)} phép thử trên SQLite: {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail. Cùng bộ có nhánh PostgreSQL, lược đồ 27 (lượt 15:53, cây mã `00813faf`): 944 đạt, 3 lỗi thuộc AD-44, 2 bỏ qua. "
    "Cả 335 phép bỏ qua cần PostgreSQL. Phân loại ở [`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md). Phép thử hành trình `browser_*.py` không thuộc bộ mặc định (AD-38) |")
replace_row(rows, "| Kế tiếp |", "| Kế tiếp | AD-34: kiểm kê tài sản đánh giá AI có sẵn, bảng 21 tiêu chí ↔ dụng cụ có sẵn ↔ phần phải xây; lập phiếu trước khi làm. Rồi AD-46 rồi AD-35. Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")
if not DRY:
    save(REPO, LEDGER, eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load(REPO, ARCHIVE)
eol = eol_of(archive)
rows = archive.split(eol)
header = one(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 19:40 đến {AT} | AD-47 | Đóng AD-47 ở L3. Đo bảng mã: PowerShell mặc định ghi `IBM437`, đặt UTF-8 thì ra UTF-8 đúng. Sửa `processes()` của `scripts/auto_lab.py`: yêu cầu UTF-8 từ PowerShell, "
    f"đọc byte và giải mã UTF-8 với thay thế ký tự lỗi, trả rỗng khi lệnh lỗi hoặc thiếu PowerShell. Tái hiện thật: thoát mã 0 ở cả hai chế độ. Không gọi mô hình, không đổi mã sản phẩm, không đổi nguồn đóng băng, fingerprint không đổi. "
    f"Ghi nhận trung thực: một lần dùng `git stash` rồi `pop` ngay trong lúc kiểm lại phép thử; cây nguyên vẹn, không commit nào ảnh hưởng; đã ghi thành bài học ở checkpoint. | Mã `{CODE}` (hai tệp: công cụ lab và phép thử của nó); "
    f"phiếu `{OPENING}`; phần ghi sổ ở commit của dòng này | ruff sạch (`$W/logs/AD-47-ruff.log`). Phép thử mới: `{red}` với mã cũ, `{green}` với mã mới (`$W/logs/AD-47-red.log`, `AD-47-green.log`). Bộ mặc định trên cây đúng bằng commit mã: "
    f"`{floor}`, mã thoát 0 (`$W/logs/AD-47-default.log`). Tái hiện: `$W/evidence/AD-47/repro.txt`, `$W/logs/AD-47-repro.log`. Đo bảng mã: `$W/logs/AD-47-encoding-probe.log`. Không gọi mô hình (số khối `prompt eval time` trước và sau lượt đều là {before}) | "
    "AD-34 (kiểm kê tài sản đánh giá, bảng 21 tiêu chí; lập phiếu), rồi AD-46, rồi AD-35 |")]
header_b = one(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header_b + 1] == "|---|---|---|---|---|---|"
rows[header_b + 2:header_b + 2] = [
    "| 2026-12-11 | Sửa `run-status` theo hướng yêu cầu PowerShell ghi UTF-8 rồi công cụ tự giải mã byte, thay vì giữ `text=True` | Đo trên máy này: mặc định PowerShell ghi IBM437, chữ Việt thành `?` và byte 0xFA làm Python ở chế độ UTF-8 lỗi luồng đọc; "
    "với UTF-8 thì chữ còn nguyên và không còn gì để giải mã sai | Giải mã theo bảng mã OEM (mất chữ Việt); bọc trong `try` và bỏ qua lỗi (vẫn mất chữ); gọi `run-status` không kèm `-X utf8` (tránh được nhưng lỗi vẫn nằm trong công cụ) | "
    "Chỉ đo trên Windows PowerShell của máy này; các lệnh `subprocess` khác của công cụ vẫn dùng `text=True` với Git và Docker, đầu ra của chúng là ASCII | Vòng tự động, lượt 19:40; chủ dự án có thể bác |",
]
header_d = one(rows, "| Bộ test | Kết quả |")
assert rows[header_d + 1] == "|---|---|"
rows[header_d + 2:header_d + 2] = [
    f"| Bảng mã của đầu ra PowerShell bị chuyển hướng, đo ở lượt 19:40 (`$W/logs/AD-47-encoding-probe.log`) | Mặc định: `IBM437`, byte 0xFA cho dấu «·», chữ Việt thành `?`. Với `[Console]::OutputEncoding=[Text.Encoding]::UTF8` đặt đầu lệnh: UTF-8 đúng, chữ Việt còn nguyên, mã thoát 0 |",
    f"| `tests/test_auto_lab.py` với mã cũ và với mã sửa | Mã cũ: `{red}` ({red_secs.replace('.', ',')} s). Mã sửa: `{green}` ({green_secs.replace('.', ',')} s) |",
    f"| Bộ mặc định (SQLite) trên cây đúng bằng commit mã `{CODE}` | {floor_result}; `{floor}`; mã thoát 0. Log `$W/logs/AD-47-default.log` |",
]
part_f = one(rows, "## F. Kiểm chứng lịch tự động")
brief_text = brief[:]
for index, line in enumerate(brief_text):
    if line.startswith("| 6. Scope |"):
        brief_text[index] = line.rstrip(" |") + " Đã xong đủ. |"
    elif line.startswith("| 10. Acceptance criteria |"):
        brief_text[index] = line.rstrip(" |") + " Kết quả: đạt. |"
    elif line.startswith("| 14. Required evidence |"):
        brief_text[index] = line.rstrip(" |") + " `$W/logs/AD-47-red.log`, `AD-47-green.log`, `AD-47-repro.log`, `AD-47-encoding-probe.log`, `AD-47-default.log`; `$W/evidence/AD-47/repro.txt`. |"
insert_before(rows, "## F. Kiểm chứng lịch tự động", [
    brief_text[0], "", f"Đóng ở lượt định kỳ 19:40 ngày 11/12/2026. Mức đạt: L3 trong phòng lab; là công cụ của vòng tự động, không phải chức năng sản phẩm.", "", *brief_text[1:], "",
    "**Thách thức dành cho người phản biện.** (1) Chỉ đo trên Windows PowerShell của máy này; PowerShell 7 mặc định đã ghi UTF-8 nên cách sửa vẫn đúng nhưng chưa đo. "
    "(2) Phần liệt kê tiến trình là gợi ý đọc, không phải bằng chứng một lượt còn chạy; dòng lệnh của tiến trình khác có thể lộ trên màn hình nếu ai đó đưa bí mật lên dòng lệnh. "
    "(3) Các lệnh `subprocess` khác của công cụ lab vẫn dùng `text=True`; với Git và Docker đầu ra là ASCII nên chưa thấy lỗi, nhưng chưa có phép thử. (4) Phép thử dùng byte mẫu và một tiến trình giả; tình huống thật được tái hiện bằng tay một lần. "
    "(5) Trong lúc kiểm lại phép thử tôi dùng `git stash` rồi `pop` ngay; cây nguyên vẹn nhưng đó là lệnh không nằm trong quy trình, đã ghi thành bài học.", "",
])
if not DRY:
    save(REPO, ARCHIVE, eol.join(rows))
print("dry run complete" if DRY else "written", "| red:", red, "| green:", green, "| floor:", floor, "| model blocks", before, after)
