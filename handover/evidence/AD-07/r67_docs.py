"""Run 67: the two status lines of module AGY-03 in the module docs say that the page exists, each keeping its line endings.
The numbers are counted from the code and the migration of the module; the measurements come from the journey's observations.
Usage: r67_docs.py <repo> <journey observations json> [--dry]"""
import json
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
DRY = "--dry" in sys.argv[2:]
obs = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
sql = (repo / "migrations" / "commercial" / "001_sow.sql").read_text(encoding="utf-8")
app = (repo / "app" / "commercial.py").read_text(encoding="utf-8")
assert (repo / "app" / "static" / "commercial-desk.js").exists() and (repo / "tests" / "browser_commercial.py").exists()
tables = [name for name in re.findall(r"CREATE TABLE (?:\w+\.)?(\w+)", sql) if not name.endswith("_versions")]
policies = re.findall(r"CREATE POLICY (\w+)", sql)
operations = re.findall(r"^@router\.(?:get|post|put|patch|delete)\(", app, re.M)
assert (len(tables), len(policies), len(operations)) == (3, 7, 5), (tables, len(policies), len(operations))
stages = sorted({reading["stage"] for reading in obs["readings"]})
widths = sorted({reading["viewport"][0] for reading in obs["readings"]})
themes = sorted({reading["theme"] for reading in obs["readings"]})
assert (len(obs["readings"]), stages, widths, themes) == (24, ["revised", "signed", "unsigned", "written"], [390, 820, 1440], ["dark", "light"]), (len(obs["readings"]), stages, widths, themes)
W0, W1, W2 = sorted(widths, reverse=True)
STATUS, TRACE = repo / "docs" / "IMPLEMENTATION_STATUS.md", repo / "docs" / "PR9-TRACEABILITY.md"
PARAGRAPH = (f"**Thương mại (AGY-03) · sandbox, vòng tự động nội bộ ngày 13/12/2026.** Một bản phạm vi công việc (SOW) có các bản đánh số: đổi giá hoặc phạm vi tạo ra bản mới; "
             "người liên hệ của khách ký bằng số bản và digest của bản đó, và chỉ ký được bản hiện tại, nên khi có thay đổi thì chữ ký của bản cũ hết hiệu lực. "
             f"Đã có dữ liệu ({len(tables)} bảng, {len(policies)} chính sách dòng), API ({len(operations)} thao tác) và trang trong workspace (nhân viên lập hợp đồng và lập bản mới; "
             f"người liên hệ của khách đọc bản hiện tại và ký; hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím); phép thử API đạt trên SQLite và trên "
             "PostgreSQL lab, hành trình duyệt đạt trên máy phát triển; chưa chạy trên CI, chưa nghiệm thu, chưa rà sáu tiêu chí của giai đoạn nên hạng mục AD-07 còn mở, mức tối đa L3 trong lab. "
             "Phần chưa làm: rà sáu tiêu chí rồi đóng hạng mục; proposal, service catalog, báo giá, order, hợp đồng, phụ lục, hóa đơn (ngoài tín hiệu nghiệm thu của module). "
             "Chờ chủ dự án: ai là người có thẩm quyền ký phía agency; một SOW cần những trường nào để có giá trị pháp lý; thuế và tiền tệ. "
             "[API](../app/commercial.py) · [Phép thử API](../tests/test_commercial.py) · [Hành trình duyệt](../tests/browser_commercial.py)")
OLD_HEAD = "**Thương mại (AGY-03) · sandbox, vòng tự động nội bộ ngày 13/12/2026.**"
NEW_ROW = ("| AGY-03 | Commercial | in_progress | [API](../app/commercial.py) · [phép thử API](../tests/test_commercial.py) · [hành trình duyệt](../tests/browser_commercial.py); "
           "chạy cục bộ trên `main` nội bộ ngày 13/12/2026, chưa có URL CI | SOW có các bản đánh số, ký đúng bản hiện tại: đã có dữ liệu, API và giao diện trong sandbox (trang SOW cho nhân viên "
           f"và cho người liên hệ của khách, hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím); chưa rà sáu tiêu chí của giai đoạn và chưa đóng hạng mục; "
           "proposal, báo giá, hợp đồng, hóa đơn còn mở; chưa nghiệm thu | mở |")


def plan(path, change):
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    rows = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    change(rows)
    return path, eol.join(rows).encode("utf-8"), eol


def status_change(rows):
    hits = [n for n, line in enumerate(rows) if line.startswith(OLD_HEAD)]
    assert len(hits) == 1 and "chưa có giao diện" in rows[hits[0]] and rows[hits[0]].endswith("[Phép thử](../tests/test_commercial.py)"), hits
    rows[hits[0]] = PARAGRAPH


def trace_change(rows):
    hits = [n for n, line in enumerate(rows) if line.startswith("| AGY-03 | Commercial | in_progress |")]
    assert len(hits) == 1 and "chưa có giao diện" in rows[hits[0]], hits
    rows[hits[0]] = NEW_ROW


status_plan, trace_plan = plan(STATUS, status_change), plan(TRACE, trace_change)
if DRY:
    print("dry |", len(PARAGRAPH), "chars paragraph |", NEW_ROW[:80])
else:
    for path, data, _ in (status_plan, trace_plan):
        path.write_bytes(data)
    print("written", sorted(path.name for path, _, _ in (status_plan, trace_plan)), "|", len(PARAGRAPH), "chars paragraph |", len(NEW_ROW), "chars row")
