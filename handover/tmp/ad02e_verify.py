"""Verify the recorded ledger and archive: each changed row exactly once, with the expected facts."""
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
def text(name):
    return (repo / "docs" / name).read_text(encoding="utf-8")
def count(doc, needle):
    return sum(line.count(needle) for line in doc.split("\n"))
def lines_starting(doc, prefix):
    return [line for line in doc.split("\n") if line.startswith(prefix)]
ledger, archive = text("AMC-AUTO-DEV-LEDGER.md"), text("AMC-AUTO-DEV-ARCHIVE.md")
head = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
for prefix in ("| Hạng mục đang làm |", "| Việc kế |", "| Lượt trước |", "| Sàn test |", "| AD-02 | 1 · QA", "| Trang nhận của khách không có mục tiêu",
               "| Chính sách chèn `review_plan_context`", "| Hạng mục của vòng tự động |", "| Kế tiếp |", "| Lượt BUSY hoặc BLOCKED: không có khóa |",
               "| Chi phí AI |", "| Kiểm thử |"):
    now = lines_starting(ledger, prefix)
    print(f"{len(now)}x ledger {prefix[:44]!r} | before: {len(lines_starting(head, prefix))}x")
    assert len(now) == 1, prefix
print("AD-02 status cell:", lines_starting(ledger, "| AD-02 | 1 · QA")[0][-60:])
print("brief section in ledger:", "### AD-02 · QA" in ledger, "| placeholder heading:", "### Chưa có phiếu đang mở" in ledger)
print("IN_PROGRESS mentions in section 7:", [line[:12] for line in ledger.split("\n") if line.startswith("| AD-") and line.rstrip().endswith("| IN_PROGRESS |")])
for needle in ("602", "334", "936", "394,90", "5956cab4", "6 917", "787", "29.13"):
    print(f"ledger has {needle!r}:", needle in ledger)
for prefix in ("| 2026-12-11, 13:13 đến", "| 2026-12-11 | Khối kế hoạch được kiểm cả ở cấp cơ sở dữ liệu", "| 2026-12-11 | Ứng dụng và công cụ migration chỉ nhận đúng lược đồ 27",
               "| 4 | trước `", "| 3 | trước `", "| 2 | trước `", "| 1 | trước `", "### AD-02 · QA, chia sẻ đúng tài liệu của lượt chạy", "**Thách thức dành cho người phản biện.** (1) Model là model trình diễn 0.5B"):
    now = lines_starting(archive, prefix)
    print(f"{len(now)}x archive {prefix[:52]!r}")
    assert len(now) == 1, prefix
print("archive has 602 passed:", "602 passed, 334 skipped, 43 subtests passed in 394.90s" in archive, "| BUSY note:", "gặp khóa của lượt này: BUSY" in archive)
print("level line:", [line[:150] for line in archive.split("\n") if line.startswith("Đóng ở lượt định kỳ 13:13")])
print("token leak in docs:", "a3e0717ef21f9137" in ledger or "a3e0717ef21f9137" in archive or "d113f8cfe3a076f8" in ledger or "d113f8cfe3a076f8" in archive)
print("ledger lines:", ledger.count("\n") + 1, "| archive lines:", archive.count("\n") + 1)
