"""Run 126 (main session): the SAA-05 lines of the two status documents at their true level — three lines change, each by
exact spans that must occur exactly once (asserted before anything is written): IMPLEMENTATION_STATUS.md (the paragraph
of SAA-05 and the row of the acceptance table) and PR9-TRACEABILITY.md (the row of SAA-05). The number of lines and the
shape of the two table rows stay; the line endings of the working tree (CRLF) are kept. Idempotent: a second run finds
the new spans and changes nothing.
Usage: r126m_status_patch.py <repo>"""
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
IMPL, PR9 = "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"
LINKS = ("[API](../app/billing.py) · [API hóa đơn](../app/billing_invoicing.py) · [API phần hai](../app/billing_balance.py) · "
         "[API phần ba](../app/billing_payments.py) · ")
PATCH = {
    IMPL: [
        ("**Thanh toán và thuê bao (SAA-05) · sandbox, vòng tự động nội bộ ngày 13/12/2026; mục `AD-08` đóng ở mức L3 trong lab.**",
         "**Thanh toán và thuê bao (SAA-05) · sandbox, vòng tự động nội bộ ngày 13/12/2026 (mục `AD-08`) và từ 16/12/2026 đến 17/12/2026 (mục `AD-59`); mục `AD-08` đóng ở mức L3 trong lab, mục `AD-59` đang làm, chưa đóng.**"),
        ("Phần chưa làm, cần hạng mục riêng: nhà cung cấp thanh toán, hóa đơn, thuế, hoàn tiền, tính tiền theo tỷ lệ, nhắc nợ, dùng thử và tín dụng, "
         "bảng điều khiển gói của người vận hành; cổng cấp việc mới là một đơn vị của module, chưa nối vào đường điều phối thật.",
         "Phần sandbox của mục `AD-59` (đang làm, chưa đóng ở mức L3 trong lab): giá giả định của ba gói sandbox (đơn vị tiền nhỏ, nhãn «giá giả định của sandbox»), "
         "hóa đơn mỗi kỳ với tỷ lệ thuế theo phần nghìn do tenant tự nhập (phát hành ghi thuế đang hiệu lực, vô hiệu có lý do), xem trước tính tiền theo tỷ lệ chỉ tính không ghi, "
         "dùng thử 0 đến 30 ngày không mở hóa đơn, sổ tín dụng chỉ thêm; cổng thanh toán giả định chạy trong tiến trình (không mạng, không bí mật), thanh toán có khóa yêu cầu, "
         "hoàn tiền có ghi chú của quyết định, nhắc nợ theo lịch ba lần thử rồi `past_due`, `unpaid`; phép thử trên SQLite và PostgreSQL lab, đột biến nhánh `except` của ba phần "
         "đều bị bắt trên lab (10/10, 17/17, 36/36), bốn hành trình Chromium. Chưa làm: trang hiện ghi chú của quyết định hoàn tiền; lần chạy lại toàn bộ hành trình và bộ PostgreSQL "
         "đầy đủ cho lần đóng. Chưa có trong sandbox: nhà cung cấp thanh toán thật, hóa đơn điện tử theo luật, thuế theo thị trường, gửi thư hay thông báo nhắc nợ, bảng điều khiển "
         "gói của người vận hành; cổng cấp việc mới là một đơn vị của module, chưa nối vào đường điều phối thật."),
        ("Chờ chủ dự án: đổi gói có hiệu lực khi nào và tính tiền theo tỷ lệ thế nào khi có nhà cung cấp thanh toán; đường điều phối nào phải qua cổng cấp việc và tenant chưa có "
         "thuê bao hiểu thế nào; hạn mức và giá của các gói thật.",
         "Chờ chủ dự án: đổi gói có hiệu lực khi nào và tính tiền theo tỷ lệ thế nào khi có nhà cung cấp thanh toán; đường điều phối nào phải qua cổng cấp việc và tenant chưa có "
         "thuê bao hiểu thế nào; hạn mức, giá, tiền tệ và chính sách hoàn tiền của các gói thật; thuế theo thị trường; phạm vi bảng điều khiển `/operator/*`; «từ chối phải có ghi chú»."),
        ("[API](../app/billing.py) · [Phép thử API](../tests/test_billing.py) · [Hành trình Chromium](../tests/browser_billing.py)",
         LINKS + "[Phép thử API](../tests/test_billing.py) · [phép thử hóa đơn](../tests/test_billing_invoicing.py) · [phép thử phần hai](../tests/test_billing_balance.py) · "
         "[phép thử phần ba](../tests/test_billing_payments.py) · [Hành trình Chromium](../tests/browser_billing.py) · [tài liệu vận hành](BILLING-OPERATIONS.md)"),
        ("mới có phần trong sandbox (thuê bao theo kỳ và cổng cấp việc của SAA-05 ở mục `AD-08`, sự cố và điều kiện khôi phục của SAA-09 ở mục `AD-06`, "
         "trung tâm trợ giúp, phiếu hỗ trợ và cờ tính năng ở mục `AD-57`), chưa nghiệm thu.",
         "mới có phần trong sandbox (thuê bao theo kỳ và cổng cấp việc của SAA-05 ở mục `AD-08`, giá giả định, hóa đơn, tín dụng, cổng thanh toán giả định, hoàn tiền và nhắc nợ "
         "của SAA-05 ở mục `AD-59` (đang làm, chưa đóng), sự cố và điều kiện khôi phục của SAA-09 ở mục `AD-06`, trung tâm trợ giúp, phiếu hỗ trợ và cờ tính năng ở mục `AD-57`), chưa nghiệm thu."),
    ],
    PR9: [
        ("[API](../app/billing.py) · [phép thử API](../tests/test_billing.py) · [hành trình Chromium](../tests/browser_billing.py); chạy cục bộ trên `main` nội bộ ngày 13/12/2026, chưa có URL CI",
         LINKS + "[phép thử API](../tests/test_billing.py) · [phép thử hóa đơn](../tests/test_billing_invoicing.py) · [phép thử phần hai](../tests/test_billing_balance.py) · "
         "[phép thử phần ba](../tests/test_billing_payments.py) · [hành trình Chromium](../tests/browser_billing.py) · [tài liệu vận hành](BILLING-OPERATIONS.md); "
         "chạy cục bộ trên `main` nội bộ ngày 13/12/2026 (`AD-08`) và từ 16/12/2026 đến 17/12/2026 (`AD-59`), chưa có URL CI"),
        ("chưa nghiệm thu; PSP, hóa đơn, thuế, hoàn tiền, tính tiền theo tỷ lệ, nhắc nợ và nối cổng cấp việc vào đường điều phối thật còn mở ở hạng mục riêng; "
         "chờ chủ dự án: đổi gói có hiệu lực khi nào, đường điều phối nào phải qua cổng và tenant chưa có thuê bao hiểu thế nào, hạn mức và giá của các gói thật",
         "chưa nghiệm thu; phần sandbox còn lại ở mục `AD-59` (đang làm, chưa đóng): giá giả định và hóa đơn với tỷ lệ thuế của tenant, xem trước tính tiền theo tỷ lệ, dùng thử, "
         "tín dụng, cổng thanh toán giả định với hoàn tiền và nhắc nợ (phép thử trên SQLite và PostgreSQL lab, bốn hành trình Chromium); nhà cung cấp thanh toán thật, hóa đơn điện tử, "
         "thuế theo thị trường và nối cổng cấp việc vào đường điều phối thật còn mở; chờ chủ dự án: đổi gói có hiệu lực khi nào, đường điều phối nào phải qua cổng và tenant chưa có "
         "thuê bao hiểu thế nào, hạn mức, giá, tiền tệ và chính sách hoàn tiền của các gói thật, «từ chối phải có ghi chú»"),
    ],
}
EXPECTED_LINES = {IMPL: [7, 85], PR9: [33]}


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


for name, spans in PATCH.items():
    path = repo / name
    raw = path.read_bytes()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    before = text.split("\n")
    old_count = [text.count(old) for old, _ in spans]
    new_count = [text.count(new) for _, new in spans]
    if all(n == 1 for n in new_count) and all(o == 0 for o in old_count):
        print(f"{name}: already at its true level ({len(spans)} spans)")
    else:
        assert all(o == 1 for o in old_count) and all(n == 0 for n in new_count), (name, old_count, new_count)
        for old, new in spans:
            assert "|" not in new and "\n" not in new, new[:60]
            text = text.replace(old, new, 1)
        after = text.split("\n")
        changed = [i for i, (a, b) in enumerate(zip(before, after), 1) if a != b]
        assert len(before) == len(after) and changed == EXPECTED_LINES[name], (len(before), len(after), changed)
        path.write_bytes((("\r\n" if crlf else "\n").join(after)).encode("utf-8"))
        print(f"{name}: {len(spans)} spans replaced on lines {changed} ({'CRLF' if crlf else 'LF'} kept)")
    # the shape of the table rows stays: the same number of cells as before, the first cells unchanged
    head_lines = git("show", f"HEAD:{name}").replace("\r\n", "\n").split("\n")
    for number in EXPECTED_LINES[name]:
        cells_now = [c.strip() for c in after[number - 1].strip().strip("|").split("|")]
        cells_head = [c.strip() for c in head_lines[number - 1].strip().strip("|").split("|")]
        if cells_head and cells_head[0] and not after[number - 1].startswith("**"):
            assert len(cells_now) == len(cells_head) and all(cells_now) and cells_now[0] == cells_head[0], (name, number, len(cells_now), len(cells_head))
print("status documents at their true level")
