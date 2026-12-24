"""Open AD-47 in the ledger: status, brief and the current-item row. Usage: ad47_open.py <repo> <AT>"""

import re
import subprocess
import sys
from pathlib import Path

REPO, AT = Path(sys.argv[1]), sys.argv[2]
LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, check=True, encoding="utf-8").stdout


def one(rows, prefix):
    found = [i for i, line in enumerate(rows) if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def replace_row(rows, prefix, new):
    assert new.startswith(prefix), "a replacement row must keep its first cell"
    rows[one(rows, prefix)] = new


with open(REPO / LEDGER, newline="") as handle:
    text = handle.read()
eol = "\r\n" if "\r\n" in text else "\n"
old = set(git("show", f"HEAD:{LEDGER}").splitlines())
rows = text.split(eol)
replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | `AD-47` (IN_PROGRESS, mở lúc {AT}): làm cho `auto_lab.py run-status` không sập khi đầu ra của PowerShell không phải ASCII. Đã đo: PowerShell ghi đầu ra bị chuyển hướng theo bảng mã IBM437 "
    "trừ khi được đặt UTF-8; Python ở chế độ UTF-8 giải mã byte 0xFA lỗi |")
i = one(rows, "| AD-47 |")
cells = rows[i].rstrip("\r").strip("|").split("|")
assert len(cells) == 4 and cells[3].strip() == "OPEN"
cells[3] = " IN_PROGRESS "
rows[i] = "|" + "|".join(cells) + "|"
brief = [
    "### AD-47 · `auto_lab.py run-status` không sập khi đầu ra PowerShell không phải ASCII",
    "",
    "Ưu tiên bậc 5, công cụ của khóa lượt. Không phụ thuộc hạng mục khác. Rủi ro: sửa sai cách giải mã làm mất chữ trong phần liệt kê tiến trình (chỉ là gợi ý đọc, không phải bằng chứng chạy hay không).",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    "| 1. Task ID | AD-47. Khóa lượt lấy với mã `AD-47`. |",
    "| 2. Background | Khi nhả khóa của lượt AD-25, `run-status` trả mã thoát 1: script phụ trợ được gọi với `-X utf8` và dòng lệnh của nó có chữ tiếng Việt. `processes()` gọi PowerShell với `text=True`, Python giải mã bằng UTF-8, "
    "gặp byte 0xFA của bảng mã IBM437 thì lỗi ở luồng đọc, rồi `.strip()` gọi trên `None`. Đo ở lượt này: PowerShell mặc định ghi `IBM437` (chữ Việt thành `?`); khi đặt `[Console]::OutputEncoding` là UTF-8 ngay đầu lệnh thì đầu ra là UTF-8 đúng, chữ Việt còn nguyên. |",
    "| 3. Business objective | Lịch và người tiếp quản gọi `run-status` ở bước đầu và bước cuối của mỗi lượt; công cụ phải luôn in được dòng khóa, bất kể chữ trên dòng lệnh của tiến trình nào hay chế độ giải mã của Python. |",
    "| 4. Canonical references | Mục 5 bước 2 và 10 của sổ; `scripts/auto_lab.py` (`processes`, `run_status`); log lỗi `$W/logs/AD-25-run-status-defect.log`; phép đo bảng mã ở lưu trữ phần D. |",
    f"| 5. Current baseline commit | `main` tại `{git('rev-parse', 'HEAD').strip()}` (đầu lượt 19:40 ngày 11/12/2026). |",
    "| 6. Scope | Sửa `processes()`: yêu cầu UTF-8 từ PowerShell ngay đầu lệnh, đọc byte rồi giải mã UTF-8 với thay thế ký tự lỗi, trả chuỗi rỗng khi lệnh lỗi hoặc không có PowerShell. Thêm `tests/test_auto_lab.py` vào bộ mặc định với byte mẫu. Tái hiện tình huống thật trước và sau khi sửa. |",
    "| 7. Non-scope | Không đổi ngữ nghĩa khóa, `run-begin`, `run-end`, `run-revoke`; không đổi chữ lệnh ở mục 5 của sổ; không thêm quyền; không đụng công cụ khác. |",
    "| 8. Functional requirements | `run-status` thoát mã 0 và in dòng khóa khi một tiến trình Python được liệt kê có chữ không phải ASCII trên dòng lệnh, gọi có và không có `-X utf8`; phần liệt kê hiện được chữ đúng. |",
    "| 9. Technical constraints | Chỉ `scripts/` và `tests/` (không thuộc fingerprint, không đóng băng). Không gọi mô hình. Bộ mặc định không dưới sàn 618 đạt, 335 bỏ qua. |",
    "| 10. Acceptance criteria | Phép thử mới đỏ với mã cũ, xanh với mã mới; tái hiện thật: có tiến trình Python mang chữ tiếng Việt và tên thư mục trên dòng lệnh, gọi `run-status` với `-X utf8` thoát mã 0; bộ mặc định không giảm. |",
    "| 11. Test requirements | `ruff`; `tests/test_auto_lab.py` trong bộ mặc định; bộ mặc định trên cây cuối. |",
    "| 12. Security requirements | Phần liệt kê in dòng lệnh của tiến trình (đã cắt 240 ký tự) như trước; nhắc trong sổ: không đưa bí mật lên dòng lệnh. Không in ENVFILE. |",
    "| 13. Documentation requirements | Mục 0, 7, 8, 11, 12 của sổ; một dòng lưu trữ phần A; quyết định ở phần B; số đo ở phần D; phiếu sang phần E. |",
    "| 14. Required evidence | `$W/logs/AD-47-*`; `$W/evidence/AD-47/`; phép đo bảng mã `$W/tmp/ad47_probe.py`. |",
    "| 15. Stop, rollback, handoff | Dừng khi cách sửa cần công cụ hay quyền khác. Hoàn nguyên bằng `git checkout`. Xong thì chuyển sang AD-34. |",
    "",
]
at = one(rows, "### Chưa có phiếu đang mở")
del rows[at:at + 3]
rows[at:at] = brief
text = eol.join(rows)
for line in text.splitlines():
    if line not in old:
        assert not re.search(r"\{[a-z_]+\}", line), line[:100]
with open(REPO / LEDGER, "w", newline="") as handle:
    handle.write(text)
print("AD-47 opened")
