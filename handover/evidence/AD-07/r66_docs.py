"""Run 66: the two status lines of module AGY-03 in the module docs, each keeping its line endings. The numbers are counted
from the code and the migration of the module.
Usage: r66_docs.py <repo> [--dry]"""
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
DRY = "--dry" in sys.argv[2:]
DAY = sys.argv[3] if DRY else sys.argv[2]
sql = (repo / "migrations" / "commercial" / "001_sow.sql").read_text(encoding="utf-8")
app = (repo / "app" / "commercial.py").read_text(encoding="utf-8")
tables = [name for name in re.findall(r"CREATE TABLE (?:\w+\.)?(\w+)", sql) if not name.endswith("_versions")]
policies = re.findall(r"CREATE POLICY (\w+)", sql)
operations = re.findall(r"^@router\.(?:get|post|put|patch|delete)\(", app, re.M)
assert (len(tables), len(policies), len(operations)) == (3, 7, 5), (tables, len(policies), len(operations))
STATUS, TRACE = repo / "docs" / "IMPLEMENTATION_STATUS.md", repo / "docs" / "PR9-TRACEABILITY.md"
PARAGRAPH = (f"**Thương mại (AGY-03) · sandbox, vòng tự động nội bộ ngày {DAY}.** Một bản phạm vi công việc (SOW) có các bản đánh số: đổi giá hoặc phạm vi tạo ra bản mới; "
             "người liên hệ của khách ký bằng số bản và digest của bản đó, và chỉ ký được bản hiện tại, nên khi có thay đổi thì chữ ký của bản cũ hết hiệu lực. "
             f"Đã có dữ liệu ({len(tables)} bảng, {len(policies)} chính sách dòng), API ({len(operations)} thao tác) và phép thử đạt trên SQLite và trên PostgreSQL lab trong máy phát triển; "
             "chưa có giao diện, chưa chạy trên CI, chưa nghiệm thu, mức tối đa L3 trong lab. Phần chưa làm: giao diện; proposal, service catalog, báo giá, order, hợp đồng, phụ lục, hóa đơn "
             "(ngoài tín hiệu nghiệm thu của module). Chờ chủ dự án: ai là người có thẩm quyền ký phía agency; một SOW cần những trường nào để có giá trị pháp lý; thuế và tiền tệ. "
             "[API](../app/commercial.py) · [Phép thử](../tests/test_commercial.py)")
OLD_HEAD = "**Hỗ trợ và sự cố (SAA-09) · sandbox, vòng tự động nội bộ ngày 13/12/2026; mục `AD-06` đóng ở mức L3 trong lab.**"
OLD_ROW = "| AGY-03 | Commercial | not_started | — | Phê duyệt SOW, giá và hợp đồng | mở |"
NEW_ROW = ("| AGY-03 | Commercial | in_progress | [API](../app/commercial.py) · [phép thử API](../tests/test_commercial.py); chạy cục bộ trên `main` nội bộ ngày "
           + DAY + " , chưa có URL CI | SOW có các bản đánh số, ký đúng bản hiện tại: đã có dữ liệu và API trong sandbox, chưa có giao diện; proposal, báo giá, hợp đồng, hóa đơn còn mở; chưa nghiệm thu | mở |").replace(DAY + " ,", DAY + ",")


def plan(path, change):
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    rows = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    change(rows)
    return path, eol.join(rows).encode("utf-8"), eol


def status_change(rows):
    hits = [n for n, line in enumerate(rows) if line.startswith(OLD_HEAD)]
    assert len(hits) == 1 and rows[hits[0] - 1] == "" and not any(line.startswith("**Thương mại (AGY-03)") for line in rows), hits
    rows[hits[0]:hits[0]] = [PARAGRAPH, ""]


def trace_change(rows):
    hits = [n for n, line in enumerate(rows) if line == OLD_ROW]
    assert len(hits) == 1, hits
    rows[hits[0]] = NEW_ROW


status_plan, trace_plan = plan(STATUS, status_change), plan(TRACE, trace_change)
if DRY:
    print("dry |", len(PARAGRAPH), "chars paragraph |", NEW_ROW[:90])
else:
    for path, data, _ in (status_plan, trace_plan):
        path.write_bytes(data)
    print("written", sorted(path.name for path, _, _ in (status_plan, trace_plan)), "|", len(PARAGRAPH), "chars paragraph")
