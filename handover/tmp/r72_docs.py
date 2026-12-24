"""Run 72: the lines of module MKT-14 in the two module docs, each keeping its line endings: the paragraph of a module closed at
L3 in the lab after the page of AD-09, the row that still calls MKT-14 a specification, and the traceability row that says
not_started. The counts come from the code and the migration of the module, the screens from the journey's observations, the
acceptance signal from the work breakdown and the day from the clock.
Usage: r72_docs.py <repo> <journey observations json> [--dry] [--preview <out>]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

repo = Path(sys.argv[1])
DRY = "--dry" in sys.argv[3:]
obs = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
DAY = datetime.now().strftime("%d/%m/%Y")
sql = (repo / "migrations" / "influence" / "001_briefs.sql").read_text(encoding="utf-8")
app = (repo / "app" / "influence.py").read_text(encoding="utf-8")
assert (repo / "app" / "static" / "influence-desk.js").exists() and (repo / "tests" / "browser_influence.py").exists()
tables = [name for name in re.findall(r"CREATE TABLE (?:\w+\.)?(\w+)", sql) if not name.endswith("_versions")]
policies = re.findall(r"CREATE POLICY (\w+)", sql)
operations = re.findall(r"^@router\.(?:get|post|put|patch|delete)\(", app, re.M)
assert (len(tables), len(policies), len(operations)) == (4, 10, 7), (tables, len(policies), len(operations))
stages = sorted({reading["stage"] for reading in obs["readings"]})
widths = sorted({reading["viewport"][0] for reading in obs["readings"]})
themes = sorted({reading["theme"] for reading in obs["readings"]})
assert (len(obs["readings"]), stages, widths, themes) == (24, ["handed", "pending", "revised", "written"], [390, 820, 1440], ["dark", "light"]), (
    len(obs["readings"]), stages, widths, themes)
W0, W1, W2 = sorted(widths, reverse=True)
breakdown = (repo / "docs" / "AMC-WORK-BREAKDOWN.md").read_text(encoding="utf-8")
SIGNAL = re.search(r"\| MKT-14 \| PR & Influence \| WF-15 \| .{1,14} \| ([^.]+\.) \|", breakdown)
assert SIGNAL and SIGNAL.group(0).count("|") == 6, "the MKT-14 row of the work breakdown"
signal = SIGNAL.group(1)
HEAD_CLOSED = f"**Brief truyền thông và quyền duyệt (MKT-14) · sandbox, vòng tự động nội bộ ngày {DAY}; mục `AD-09` đóng ở mức L3 trong lab.**"
SCREEN = f"hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím"
WHAT = ("Một brief truyền thông (PR, KOL, sự kiện) của agency cho một khách gắn ba loại mục: quyền hình ảnh, claim về sản phẩm và phát ngôn KOL; mỗi mục có các bản đánh số. "
        "Nhân viên lập brief, thêm mục và sửa mục (mỗi lần sửa lập một bản mới); người liên hệ của khách đọc từng bản và duyệt bản hiện tại bằng số bản và digest của bản đó, "
        "nên một lần sửa làm lần duyệt trước hết hiệu lực; agency bàn giao brief khi mọi mục đều được duyệt ở bản hiện tại, và sau đó brief không đổi nữa. "
        f"Đã có dữ liệu ({len(tables)} bảng, {len(policies)} chính sách dòng), API ({len(operations)} thao tác) và trang trong workspace "
        f"(nhân viên từ vai editor lập brief, thêm mục, lập bản mới và bàn giao; người liên hệ của khách đọc và duyệt từng mục; {SCREEN}); ")
EVIDENCE_CLOSED = ("Bằng chứng ở mức L3 trong lab (tích hợp đã xác minh trong lab, chưa nghiệm thu nghiệp vụ): phép thử đi hết tín hiệu nghiệm thu «" + signal + "» và phép thử âm liên tenant, "
                   "liên khách (kể cả thương hiệu của khách khác trong thân yêu cầu) đạt trên SQLite và trên PostgreSQL lab trong máy phát triển; "
                   "một sự kiện audit cho mỗi thao tác ghi của nhân viên và không có cho lần duyệt của người liên hệ của khách (có phép thử, đỏ khi tắt ghi audit); "
                   f"hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím: nhân viên lập brief và thêm ba mục, chủ agency lập bản mới, người liên hệ của khách "
                   "không duyệt được bản cũ sau khi agency sửa mục, duyệt các bản hiện tại, chủ agency bàn giao; người liên hệ của khách khác không thấy brief. Chưa chạy trên CI. "
                   "Phần chưa làm, cần hạng mục riêng: nghiên cứu và chọn KOL, media list, thông cáo báo chí, thư liên hệ, mẫu phát ngôn và kiểm «giữ đúng phạm vi», hợp đồng, giá và "
                   "thù lao KOL, hậu cần sự kiện, đo lường; nối lượt «bàn giao» của brief vào đường bàn giao bản giao hay đường điều phối thật. "
                   "Chờ chủ dự án: ai duyệt ở tenant không có người liên hệ của khách và agency có cần một bước duyệt nội bộ không; mẫu phát ngôn và «giữ đúng phạm vi» do ai duyệt; "
                   "biểu mẫu đồng ý quyền hình ảnh theo thị trường. ")
LINKS = "[API](../app/influence.py) · [Phép thử API](../tests/test_influence.py) · [Hành trình Chromium](../tests/browser_influence.py)"
ROW_OLD_HEAD = "| MKT-14 | PR & Influence | not_started | — | Hợp đồng, quyền và kết quả sự kiện | mở |"
ROW_CLOSED_HEAD = ("| MKT-14 | PR & Influence | in_progress | [API](../app/influence.py) · [phép thử API](../tests/test_influence.py) · [hành trình Chromium](../tests/browser_influence.py); "
                   f"chạy cục bộ trên `main` nội bộ ngày {DAY}, chưa có URL CI | ")
OUTSIDE = "nghiên cứu và chọn KOL, media list, thông cáo báo chí, thư liên hệ, mẫu phát ngôn và «giữ đúng phạm vi», hợp đồng, giá và thù lao KOL, hậu cần sự kiện, đo lường và nối lượt bàn giao của brief vào đường bàn giao thật"
WAITING = "chờ chủ dự án: ai duyệt ở tenant in-house, có cần bước duyệt nội bộ không, mẫu phát ngôn và «giữ đúng phạm vi» do ai duyệt"
STATUS_ROW_OLD = "| MKT-14 | Đặc tả | Chưa có run đủ điều kiện cho PR/Influencer/Events. [Đối chiếu từng module][mkt] |"
STATUS_ROW_CLOSED = ("| MKT-14 | Đặc tả; phần trong sandbox ở mức L3 trong lab | Chưa có run đủ điều kiện cho PR/Influencer/Events; mới có phần trong sandbox (brief truyền thông với quyền hình ảnh, "
                     "claim và phát ngôn KOL được người liên hệ của khách duyệt trước khi bàn giao ở mục `AD-09`), chưa nghiệm thu. [Đối chiếu từng module][mkt] |")
TRACE_ROW = (ROW_CLOSED_HEAD + "Brief truyền thông với mục ba loại, bản đánh số của một mục, lần duyệt của người liên hệ theo số bản và digest, lượt bàn giao được giữ: có trong sandbox ở mức L3 trong lab: "
             f"mục `AD-09` đóng ngày {DAY} (phép thử đi hết tín hiệu nghiệm thu, phép thử âm liên tenant, liên khách và thương hiệu của khách khác, một sự kiện audit cho mỗi thao tác ghi của nhân viên, "
             f"giao diện kiểm ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím); chưa nghiệm thu; {OUTSIDE} còn mở ở hạng mục riêng; {WAITING} | mở |")
# The evidence of a closed module is a sentence of its own, so the description ends with a full stop.
PARAGRAPH = HEAD_CLOSED + " " + WHAT[:-2] + ". " + EVIDENCE_CLOSED + LINKS
assert WHAT.endswith("; ")


def plan(path, change):
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    rows = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    change(rows)
    return path, eol.join(rows).encode("utf-8"), eol


def status_change(rows):
    billing = [n for n, line in enumerate(rows) if line.startswith("**Thanh toán và thuê bao (SAA-05) ·")]
    assert len(billing) == 1 and rows[billing[0] + 1] == "" and not any(line.startswith("**Brief truyền thông và quyền duyệt (MKT-14) ·") for line in rows), billing
    rows[billing[0] + 1:billing[0] + 1] = ["", PARAGRAPH]
    old = [n for n, line in enumerate(rows) if line == STATUS_ROW_OLD]
    assert len(old) == 1, old
    rows[old[0]] = STATUS_ROW_CLOSED


def trace_change(rows):
    hits = [n for n, line in enumerate(rows) if line.startswith("| MKT-14 | PR & Influence |")]
    assert len(hits) == 1 and rows[hits[0]] == ROW_OLD_HEAD, hits
    rows[hits[0]] = TRACE_ROW


status_plan, trace_plan = plan(repo / "docs" / "IMPLEMENTATION_STATUS.md", status_change), plan(repo / "docs" / "PR9-TRACEABILITY.md", trace_change)
preview = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else ""
if preview:
    lines = [f"IMPLEMENTATION_STATUS.md: {len(status_plan[0].read_bytes())} -> {len(status_plan[1])} bytes; PR9-TRACEABILITY.md: {len(trace_plan[0].read_bytes())} -> {len(trace_plan[1])} bytes", ""]
    for title, data, prefixes in (("IMPLEMENTATION_STATUS.md", status_plan[1], ("**Brief truyền thông và quyền duyệt (MKT-14) ·", "| MKT-14 |")), ("PR9-TRACEABILITY.md", trace_plan[1], ("| MKT-14 | PR & Influence |",))):
        for line in data.decode("utf-8").replace("\r\n", "\n").split("\n"):
            if line.startswith(prefixes):
                lines += [f"=== {title}: {line[:44]} ==="] + [line[k:k + 900] for k in range(0, len(line), 900)] + [""]
    Path(preview).write_text("\n".join(lines) + "\n", encoding="utf-8")
if DRY:
    print("dry | close |", len(PARAGRAPH), "chars paragraph |", len(TRACE_ROW), "chars row | signal:", signal)
else:
    for path, data, _ in (status_plan, trace_plan):
        path.write_bytes(data)
    print("written close", sorted(path.name for path, _, _ in (status_plan, trace_plan)), "|", len(PARAGRAPH), "chars paragraph |", len(TRACE_ROW), "chars row")
