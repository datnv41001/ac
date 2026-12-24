"""Run 69: the lines of module SAA-05 in the two module docs, each keeping its line endings. The default mode writes the lines of a
module that has its page (before the six criteria are checked); `--close` replaces them by the lines of a module closed at L3 in the
lab, and the row that still calls SAA-05 a specification. Both modes build their lines from the same functions, so `--close` first
checks that the file holds exactly what the default mode wrote. The counts come from the code and the migration of the module, the
screens from the journey's observations, the acceptance signal from the work breakdown and the day from the clock.
The default mode also repairs one line of module AGY-03 written by run 67: a sentence about the decisions waiting for the owner
stood twice, and the evidence began after a semicolon with a capital letter.
Usage: r69_docs.py <repo> <journey observations json> [--dry] [--close]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

repo = Path(sys.argv[1])
DRY, CLOSE = "--dry" in sys.argv[3:], "--close" in sys.argv[3:]
obs = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
DAY = datetime.now().strftime("%d/%m/%Y")
sql = (repo / "migrations" / "billing" / "001_subscription.sql").read_text(encoding="utf-8")
app = (repo / "app" / "billing.py").read_text(encoding="utf-8")
assert (repo / "app" / "static" / "billing-desk.js").exists() and (repo / "tests" / "browser_billing.py").exists()
tables = [name for name in re.findall(r"CREATE TABLE (?:\w+\.)?(\w+)", sql) if not name.endswith("_versions")]
policies = re.findall(r"CREATE POLICY (\w+)", sql)
operations = re.findall(r"^@router\.(?:get|post|put|patch|delete)\(", app, re.M)
assert (len(tables), len(policies), len(operations)) == (4, 9, 6), (tables, len(policies), len(operations))
stages = sorted({reading["stage"] for reading in obs["readings"]})
widths = sorted({reading["viewport"][0] for reading in obs["readings"]})
themes = sorted({reading["theme"] for reading in obs["readings"]})
assert (len(obs["readings"]), stages, widths, themes) == (36, ["canceled", "changed", "empty", "ended", "granted", "subscribed"], [390, 820, 1440], ["dark", "light"]), (
    len(obs["readings"]), stages, widths, themes)
W0, W1, W2 = sorted(widths, reverse=True)
breakdown = (repo / "docs" / "AMC-WORK-BREAKDOWN.md").read_text(encoding="utf-8")
SIGNAL = re.search(r"\| SAA-05 \| Subscription & Billing \| WF-24 \| Đặc tả \| ([^.]+\.) ([^.]+\.) \|", breakdown)
assert SIGNAL and SIGNAL.group(0).count("|") == 6, "the SAA-05 row of the work breakdown"
signal = SIGNAL.group(1) + " " + SIGNAL.group(2)
SCREEN = f"hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím"
HEAD_OPEN = f"**Thanh toán và thuê bao (SAA-05) · sandbox, vòng tự động nội bộ ngày {DAY}.**"
HEAD_CLOSED = f"**Thanh toán và thuê bao (SAA-05) · sandbox, vòng tự động nội bộ ngày {DAY}; mục `AD-08` đóng ở mức L3 trong lab.**"
WHAT = ("Một agency có một thuê bao chia thành các kỳ đánh số; đổi gói có hiệu lực từ kỳ kế (không tính tiền theo tỷ lệ vì chưa có nhà cung cấp thanh toán); "
        "hủy giữ quyền dùng đến hết kỳ hiện tại; trước khi cấp việc, sổ các kỳ được đối chiếu với đồng hồ (đóng kỳ đã hết hạn, mở kỳ mới theo gói đang có hiệu lực, "
        "kết thúc thuê bao đã hủy) và lượt cấp được tính vào kỳ hiện tại; gửi lại một yêu cầu không tính hai lần. "
        f"Đã có dữ liệu ({len(tables)} bảng, {len(policies)} chính sách dòng), API ({len(operations)} thao tác) và trang trong workspace cho nhân viên "
        f"(chủ tenant và admin đăng ký, đổi gói, hủy; nhân viên từ vai editor cấp việc; người liên hệ của khách không có gì ở trang này; {SCREEN}); ")
EVIDENCE_OPEN = ("phép thử API đạt trên SQLite và trên PostgreSQL lab, hành trình duyệt đạt trên máy phát triển; chưa chạy trên CI, chưa nghiệm thu, chưa rà sáu tiêu chí "
                 "của giai đoạn nên hạng mục AD-08 còn mở, mức tối đa L3 trong lab. Phần chưa làm: rà sáu tiêu chí rồi đóng hạng mục; "
                 "nhà cung cấp thanh toán, hóa đơn, thuế, hoàn tiền, tính tiền theo tỷ lệ, nhắc nợ; nối cổng cấp việc vào đường điều phối thật (ngoài tín hiệu nghiệm thu của module). "
                 "Chờ chủ dự án: đổi gói có hiệu lực khi nào; đường điều phối nào phải qua cổng cấp việc và tenant chưa có thuê bao hiểu thế nào; hạn mức và giá của các gói thật. ")
EVIDENCE_CLOSED = ("Bằng chứng ở mức L3 trong lab (tích hợp đã xác minh trong lab, chưa nghiệm thu nghiệp vụ): phép thử đi hết tín hiệu nghiệm thu «" + signal + "» và phép thử âm liên tenant, "
                   "liên khách đạt trên SQLite và trên PostgreSQL lab trong máy phát triển; một sự kiện audit cho mỗi thao tác ghi của nhân viên (có phép thử, đỏ khi tắt ghi audit); "
                   "hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím: chủ tenant đăng ký và đổi gói, nhân viên cấp việc trước và sau khi hủy, trang từ chối thao tác trên "
                   "bản đã cũ và hiện thuê bao đã kết thúc khi kỳ hết hạn; người liên hệ của khách không có gì ở trang này. Chưa chạy trên CI. "
                   "Phần chưa làm, cần hạng mục riêng: nhà cung cấp thanh toán, hóa đơn, thuế, hoàn tiền, tính tiền theo tỷ lệ, nhắc nợ, dùng thử và tín dụng, bảng điều khiển gói của "
                   "người vận hành; cổng cấp việc mới là một đơn vị của module, chưa nối vào đường điều phối thật. "
                   "Chờ chủ dự án: đổi gói có hiệu lực khi nào và tính tiền theo tỷ lệ thế nào khi có nhà cung cấp thanh toán; đường điều phối nào phải qua cổng cấp việc và tenant chưa có "
                   "thuê bao hiểu thế nào; hạn mức và giá của các gói thật. ")
LINKS = "[API](../app/billing.py) · [Phép thử API](../tests/test_billing.py) · [Hành trình Chromium](../tests/browser_billing.py)"
ROW_OLD_HEAD = "| SAA-05 | Subscription & Billing | not_started | — | Hóa đơn, gia hạn, hoàn tiền và đối soát PSP | mở |"
ROW_CLOSED_HEAD = ("| SAA-05 | Subscription & Billing | in_progress | [API](../app/billing.py) · [phép thử API](../tests/test_billing.py) · [hành trình Chromium](../tests/browser_billing.py); "
                   f"chạy cục bộ trên `main` nội bộ ngày {DAY}, chưa có URL CI | ")
OUTSIDE = "PSP, hóa đơn, thuế, hoàn tiền, tính tiền theo tỷ lệ, nhắc nợ và nối cổng cấp việc vào đường điều phối thật"
WAITING = ("chờ chủ dự án: đổi gói có hiệu lực khi nào, đường điều phối nào phải qua cổng và tenant chưa có thuê bao hiểu thế nào, hạn mức và giá của các gói thật")
STATUS_ROW_OLD = ("| SAA-05, SAA-09 | Đặc tả | Chưa có hồ sơ nghiệm thu hệ thuê bao/PSP cho SAA-05 hoặc dịch vụ help desk/ticket/SLA cho SAA-09. "
                  "[Đặc tả][prd] · [Truy vết lịch sử][trace] |")
STATUS_ROW_CLOSED = ("| SAA-05, SAA-09 | Đặc tả; phần trong sandbox ở mức L3 trong lab | Chưa có hồ sơ nghiệm thu hệ thuê bao/PSP cho SAA-05 hoặc dịch vụ help desk/ticket/SLA cho SAA-09; "
                     "mới có phần trong sandbox (thuê bao theo kỳ và cổng cấp việc của SAA-05 ở mục `AD-08`, sự cố và điều kiện khôi phục của SAA-09 ở mục `AD-06`), chưa nghiệm thu. "
                     "[Đặc tả][prd] · [Truy vết lịch sử][trace] |")


def paragraph(closed):
    # The evidence of a closed module is a sentence of its own; the open variant goes on after a semicolon.
    what = WHAT[:-2] + ". " if closed else WHAT
    return (HEAD_CLOSED if closed else HEAD_OPEN) + " " + what + (EVIDENCE_CLOSED if closed else EVIDENCE_OPEN) + LINKS


def trace_row(closed):
    scope = ("Thuê bao theo kỳ, đổi gói từ kỳ kế, hủy giữ quyền đến hết kỳ, cổng cấp việc có đối chiếu theo kỳ: đã có dữ liệu, API và giao diện trong sandbox "
             f"(trang thuê bao cho nhân viên: chủ tenant và admin đăng ký, đổi gói, hủy; nhân viên từ vai editor cấp việc; {SCREEN}); chưa rà sáu tiêu chí của giai đoạn và chưa đóng hạng mục; "
             f"{OUTSIDE} còn mở; chưa nghiệm thu | mở |") if not closed else (
        "Thuê bao theo kỳ, đổi gói từ kỳ kế, hủy giữ quyền đến hết kỳ, cổng cấp việc có đối chiếu theo kỳ: có trong sandbox ở mức L3 trong lab: "
        f"mục `AD-08` đóng ngày {DAY} (phép thử đi hết tín hiệu nghiệm thu, phép thử âm liên tenant và liên khách, một sự kiện audit cho mỗi thao tác ghi của nhân viên, giao diện kiểm ở "
        f"{W0} px, {W1} px và {W2} px, sáng và tối, bằng bàn phím); chưa nghiệm thu; {OUTSIDE} còn mở ở hạng mục riêng; {WAITING} | mở |")
    return ROW_CLOSED_HEAD + scope


STATUS, TRACE = repo / "docs" / "IMPLEMENTATION_STATUS.md", repo / "docs" / "PR9-TRACEABILITY.md"
AGY_SEMI = "; Bằng chứng ở mức L3 trong lab (tích hợp"
AGY_DUPLICATE = "Chờ chủ dự án: ai là người có thẩm quyền ký phía agency; một SOW cần những trường nào để có giá trị pháp lý; thuế và tiền tệ. "


def plan(path, change):
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    rows = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    change(rows)
    return path, eol.join(rows).encode("utf-8"), eol


def status_change(rows):
    if CLOSE:
        hits = [n for n, line in enumerate(rows) if line.startswith("**Thanh toán và thuê bao (SAA-05) ·")]
        assert len(hits) == 1 and rows[hits[0]] == paragraph(False), hits
        rows[hits[0]] = paragraph(True)
        old = [n for n, line in enumerate(rows) if line == STATUS_ROW_OLD]
        assert len(old) == 1, old
        rows[old[0]] = STATUS_ROW_CLOSED
        return
    support = [n for n, line in enumerate(rows) if line.startswith("**Hỗ trợ và sự cố (SAA-09) ·")]
    assert len(support) == 1 and rows[support[0] + 1] == "" and not any(line.startswith("**Thanh toán và thuê bao (SAA-05) ·") for line in rows), support
    rows[support[0] + 1:support[0] + 1] = ["", paragraph(False)]
    # The line of AGY-03: one sentence stood twice, and the evidence began after a semicolon.
    agy = [n for n, line in enumerate(rows) if line.startswith("**Thương mại (AGY-03) ·")]
    assert len(agy) == 1, agy
    line = rows[agy[0]]
    assert line.count(AGY_DUPLICATE) == 2 and line.count(AGY_DUPLICATE + AGY_DUPLICATE) == 1 and line.count(AGY_SEMI) == 1, (line.count(AGY_DUPLICATE), line.count(AGY_SEMI))
    rows[agy[0]] = line.replace(AGY_SEMI, ". Bằng chứng ở mức L3 trong lab (tích hợp").replace(AGY_DUPLICATE + AGY_DUPLICATE, AGY_DUPLICATE)


def trace_change(rows):
    hits = [n for n, line in enumerate(rows) if line.startswith("| SAA-05 | Subscription & Billing |")]
    assert len(hits) == 1, hits
    if CLOSE:
        assert rows[hits[0]] == trace_row(False), rows[hits[0]][:120]
    else:
        assert rows[hits[0]] == ROW_OLD_HEAD, rows[hits[0]]
    rows[hits[0]] = trace_row(CLOSE)


status_plan, trace_plan = plan(STATUS, status_change), plan(TRACE, trace_change)
status_after = status_plan[1].decode("utf-8").replace("\r\n", "\n").split("\n")
trace_after = trace_plan[1].decode("utf-8").replace("\r\n", "\n").split("\n")
out = Path(sys.argv[2]).parent
preview = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else ""
if preview:
    lines = [f"IMPLEMENTATION_STATUS.md: {len(STATUS.read_bytes())} -> {len(status_plan[1])} bytes; PR9-TRACEABILITY.md: {len(TRACE.read_bytes())} -> {len(trace_plan[1])} bytes", ""]
    for title, rows, start in (("IMPLEMENTATION_STATUS.md", status_after, ("**Thanh toán và thuê bao (SAA-05) ·", "**Thương mại (AGY-03) ·", "| SAA-05, SAA-09 |")),
                               ("PR9-TRACEABILITY.md", trace_after, ("| SAA-05 | Subscription & Billing |",))):
        for prefix in start:
            for line in rows:
                if line.startswith(prefix):
                    lines += [f"=== {title}: {prefix} ==="] + [line[k:k + 900] for k in range(0, len(line), 900)] + [""]
    Path(preview).write_text("\n".join(lines) + "\n", encoding="utf-8")
if DRY:
    print("dry |", "close" if CLOSE else "open", "|", len(paragraph(CLOSE)), "chars paragraph |", len(trace_row(CLOSE)), "chars row | signal:", signal)
else:
    for path, data, _ in (status_plan, trace_plan):
        path.write_bytes(data)
    print("written", "close" if CLOSE else "open", sorted(path.name for path, _, _ in (status_plan, trace_plan)), "|", len(paragraph(CLOSE)), "chars paragraph |", len(trace_row(CLOSE)), "chars row")
