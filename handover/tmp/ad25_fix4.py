"""Record the run-status defect found while releasing the lock of run 9 as item AD-47.

Usage: ad25_fix4.py <repo> <AT>
"""

import re
import subprocess
import sys
from pathlib import Path

repo, at = Path(sys.argv[1]), sys.argv[2]
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True, encoding="utf-8").stdout


def load(name):
    with open(repo / name, newline="") as handle:
        return handle.read()


def save(name, text):
    old = set(git("show", f"HEAD:{name}").splitlines())
    for line in text.splitlines():
        assert not line.startswith("|") or line.endswith("|"), line[:80]
        if line not in old:
            assert not re.search(r"\{[a-z_]+\}", line), line[:120]
    with open(repo / name, "w", newline="") as handle:
        handle.write(text)


def one(rows, prefix):
    found = [i for i, line in enumerate(rows) if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def replace_once(text, old, new):
    assert text.count(old) == 1, (old[:60], text.count(old))
    return text.replace(old, new)


row = ("| AD-47 | 5 · `auto_lab.py run-status` sập (mã thoát 1) khi được gọi với `-X utf8` trong lúc một tiến trình Python được liệt kê có ký tự không phải ASCII trên dòng lệnh: "
       f"đầu ra của PowerShell được giải mã bằng UTF-8, lỗi ở luồng đọc, rồi `.strip()` được gọi trên `None`. Lệnh ghi ở mục 5 không có `-X utf8` nên không bị. Phát hiện lúc {at} ngày 11/12/2026 khi nhả khóa của lượt AD-25 | "
       "Hàm liệt kê tiến trình của công cụ có phép thử với dữ liệu mẫu; `run-status` in được dòng khóa trong mọi trường hợp; bộ mặc định không giảm | OPEN |")
risk = (f"| `auto_lab.py run-status` sập (mã thoát 1) dưới chế độ UTF-8 của Python khi một tiến trình Python được liệt kê có ký tự không phải ASCII trên dòng lệnh (phát hiện {at} ngày 11/12/2026, tái hiện được, "
        "log `$W/logs/AD-25-run-status-defect.log`) | Script phụ trợ của vòng tự động dừng ở bước đối chiếu và nhả khóa; lượt giữ khóa lâu hơn cần thiết; lệnh ghi ở mục 5 không bị | Vòng tự động (AD-47) | "
        "Mở. Cách tránh tạm: không truyền chữ không phải ASCII trên dòng lệnh của script gọi `run-status`; truyền qua tệp |")

ledger = load(LEDGER)
eol = "\r\n" if "\r\n" in ledger else "\n"
for old, new in (
    ("| Việc kế | AD-34: kiểm kê tài sản", "| Việc kế | AD-47 trước (nhỏ, khoảng mười phút): làm cho `auto_lab.py run-status` không sập dưới chế độ UTF-8 của Python, có phép thử, chạy bộ mặc định; rồi AD-34: kiểm kê tài sản"),
    ("| Kế tiếp | AD-34: kiểm kê tài sản đánh giá AI có sẵn", "| Kế tiếp | AD-47 (sửa nhỏ công cụ `run-status`, có phép thử), rồi AD-34: kiểm kê tài sản đánh giá AI có sẵn"),
    ("| 47 hạng mục (AD-00 đến AD-46): DONE 7, OPEN 40, IN_PROGRESS 0, BLOCKED 0 |", "| 48 hạng mục (AD-00 đến AD-47): DONE 7, OPEN 41, IN_PROGRESS 0, BLOCKED 0 |"),
):
    ledger = replace_once(ledger, old, new)
rows = ledger.split(eol)
rows[one(rows, "| AD-46 |") + 1:one(rows, "| AD-46 |") + 1] = [row]
rows[one(rows, "| Cùng một nội dung brief cho hai đầu vào mô hình") + 1:one(rows, "| Cùng một nội dung brief cho hai đầu vào mô hình") + 1] = [risk]
save(LEDGER, eol.join(rows))

archive = load(ARCHIVE)
eol = "\r\n" if "\r\n" in archive else "\n"
rows = archive.split(eol)
addendum = (f"| 2026-12-11, {at} (ghi thêm sau commit ghi sổ của lượt AD-25) | AD-47 | Khi nhả khóa của lượt AD-25, `auto_lab.py run-status` trả mã thoát 1 vì script phụ trợ được gọi với `-X utf8` và chính dòng lệnh của nó mang chữ tiếng Việt: "
            f"đầu ra PowerShell bị giải mã sai, rồi `.strip()` gọi trên `None`. Lệnh ghi ở mục 5 của sổ không có `-X utf8` nên không bị. Nhả khóa bằng cách truyền tiêu đề qua tệp. Ghi thành AD-47, làm đầu lượt kế. "
            f"| Không có commit mã trong lượt này; ghi ở commit ghi thêm của lượt | Tái hiện được lúc {at}: `$W/logs/AD-25-run-status-defect.log`. Chưa sửa, chưa có phép thử | AD-47, rồi AD-34 |")
at_run = one(rows, "| 2026-12-11, 18:57 đến 19:31 | AD-25 |")
rows[at_run:at_run] = [addendum]
save(ARCHIVE, eol.join(rows))
print("AD-47 recorded in the ledger and the archive")
