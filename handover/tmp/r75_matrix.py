"""Run 75, AD-19: add the section «Dòng thêm bởi AD-19» to docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md right before «## Kiểm lại».
The file keeps its CRLF line endings; every line that was there stays byte for byte in front of the new section. Each row names one
negative test of one of the four sandbox modules, the commit that introduced the test (read from Git, never typed), the mandatory row
it proves, its result on SQLite and on the lab (read from the two logs of this run) and what it checks. Nothing is written when a
fact is missing. Usage: r75_matrix.py <repo> <W> [--dry]"""
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
MATRIX = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
RUN = "75"
ROWS = [  # (mandatory row, test file, test function, what the test checks; taken from the test's own docstring and assertions)
    ("1 và 2", "test_support_desk.py", "test_only_this_tenant_and_this_client_see_or_change_an_incident",
     "Chủ của tenant khác và người liên hệ của khách khác đọc, đổi người phụ trách, xác nhận, giải quyết, xác nhận điều kiện và báo sự cố đều nhận 404, danh sách rỗng; nhân viên nêu thương hiệu của khách khác cho khách mình nhận 404; ngoài API, câu lệnh SQL thô báo sự cố của người ngoài nhận sqlstate 42501, của người liên hệ của đúng khách đó thì được"),
    ("1 và 2", "test_commercial.py", "test_only_this_tenant_and_this_client_see_change_or_sign_a_statement_of_work",
     "Chủ của tenant khác và người liên hệ của khách khác đọc, lập bản, ký đều nhận 404, danh sách rỗng; người chỉ xem và người liên hệ không lập được hợp đồng; chữ ký làm bản có hiệu lực, ký lại lần hai trả đúng thời điểm cũ; đổi giá hoặc phạm vi rồi chữ ký cũ hết giá trị và ký lại nhận 409; ngoài API, chữ ký SQL thô của người ngoài nhận sqlstate 42501"),
    ("1 và 2", "test_billing.py", "test_only_staff_of_this_tenant_read_change_cancel_or_grant_work",
     "Chủ của tenant khác và người liên hệ của khách (cả hai khách) đọc, đổi gói, hủy, cấp việc đều nhận 404; người chỉ xem không cấp được việc; biên tập viên không quyết được gói (SQL thô nhận 42501); câu lệnh UPDATE của người ngoài chạm 0 dòng"),
    ("1 và 2", "test_influence.py", "test_only_staff_write_and_only_the_contact_of_this_client_reads_and_approves",
     "Chủ của tenant khác và người liên hệ của khách khác đọc, ghi, duyệt đều nhận 404; thương hiệu của khách khác trong thân yêu cầu đọc là không tìm thấy; người chỉ xem không ghi được; không nhân viên nào duyệt; ngoài API các câu lệnh SQL thô của người ngoài nhận 42501 và UPDATE chạm 0 dòng"),
    ("3", "test_commercial.py", "test_a_client_of_another_tenant_named_in_the_body_cannot_receive_a_statement_of_work",
     "Thân yêu cầu lập hợp đồng nêu `client_id` của tenant khác: nhận 404 ở cả hai chiều và không ghi gì; khóa ngoại ghép (tenant, khách) lặp lại quy tắc ở cơ sở dữ liệu"),
    ("5 (phần gửi lại)", "test_billing.py", "test_every_staff_write_leaves_one_audit_event_and_a_replay_leaves_none",
     "Gửi lại cùng nội dung trả về đúng thuê bao cũ và đúng lần cấp việc cũ, không sinh sự kiện audit mới; yêu cầu bị từ chối không sinh sự kiện; cấp việc sau khi hủy nhận 403 (bốn module không có webhook; phần webhook là AD-56)"),
    ("5 (phần gửi lại)", "test_influence.py", "test_every_staff_write_leaves_one_audit_event_and_a_client_approval_leaves_none",
     "Gửi lại cùng một brief trả về đúng brief cũ, duyệt lại trả về đúng nội dung đã có, không sinh sự kiện audit mới; yêu cầu bị từ chối và lần duyệt của khách không sinh sự kiện"),
    ("6", "test_billing.py", "test_a_plan_change_and_a_cancellation_reconcile_the_entitlement_before_work_is_granted",
     "Hết hạn mức của kỳ thì không cấp thêm việc; đổi gói và hủy được đối chiếu với kỳ đang giữ trước khi cấp việc (trạng thái tenant tạm ngưng chưa có: AD-52)"),
    ("6", "test_commercial.py", "test_a_price_or_scope_change_forces_a_new_signoff_of_the_current_revision",
     "Duyệt hết giá trị: bản đánh số mới làm chữ ký của bản trước không còn giá trị, hợp đồng không còn có hiệu lực cho tới khi bản hiện tại được ký"),
    ("6", "test_influence.py", "test_the_client_approves_rights_claims_and_statements_before_the_brief_is_handed_over",
     "Duyệt theo số bản và digest đang hiện tại; một bản mới làm lần duyệt trước thôi được tính; sau khi bàn giao brief không đổi"),
]


def results(name):
    body = (W / "logs" / name).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n")
    assert any(line.startswith("pytest exit=0") for line in body), f"{name} has not ended with exit 0"
    found = {}
    for line in body:
        hit = re.match(r"^(tests/[\w/]+\.py)::(test_\w+)(?:\[[^\]]*\])? (PASSED|SKIPPED|FAILED|ERROR)", line)  # each test has a [sqlite] and a [postgres] variant
        if hit:
            found.setdefault(f"{hit.group(1)}::{hit.group(2)}", set()).add(hit.group(3))
    return found


SQLITE, PG = results("AD-19c-four-sqlite.log"), results("AD-19c-four-pg.log")
raw = MATRIX.read_bytes()
assert raw.count(b"\r\n") == raw.count(b"\n") and raw.endswith(b"\r\n"), "the matrix must be CRLF with a final line ending"
lines = raw.decode("utf-8").split("\r\n")
assert not any(line.startswith("## Dòng thêm bởi AD-19") for line in lines), "the section is already there"
at = lines.index("## Kiểm lại")
assert lines[at - 1] == "" and any(line.startswith("Trạng thái sau AD-05") for line in lines[:at]), lines[at - 2][:60]
table = ["| Lượt ghi dòng | Commit của phép thử | Dòng yêu cầu | Phép thử | SQLite | PostgreSQL lab | Điều được kiểm |", "|---|---|---|---|---|---|---|"]
for line_no, file, function, checked in ROWS:
    commits = subprocess.run(["git", "-C", str(repo), "log", "--format=%h", "-S", f"def {function}(", "--", f"tests/{file}"],
                             capture_output=True, text=True, encoding="utf-8", check=True).stdout.split()
    assert commits and re.fullmatch(r"[0-9a-f]{7}", commits[-1]), (file, function, commits)
    key = f"tests/{file}::{function}"
    assert key in SQLITE and key in PG, (key, SQLITE.get(key), PG.get(key))
    assert SQLITE[key] <= {"PASSED", "SKIPPED"} and PG[key] <= {"PASSED", "SKIPPED"} and "PASSED" in PG[key], (key, SQLITE[key], PG[key])
    sqlite = "đạt" if "PASSED" in SQLITE[key] else "bỏ qua"
    assert " | " not in checked
    table.append(f"| {RUN} | `{commits[-1]}` | {line_no} | `{key}` | {sqlite} | đạt | {checked} |")
section = [
    "## Dòng thêm bởi AD-19", "",
    "Phần này chỉ thêm dòng cho bốn module của giai đoạn 3 (hỗ trợ sự cố, thương mại, thanh toán, PR & Influence) trong sandbox, không sửa các dòng ở trên. "
    f"Mỗi dòng dẫn tới một phép thử âm có thật; commit là commit đưa phép thử vào repo (đọc từ Git); kết quả đo ở lượt {RUN} ngày 13/12/2026 trên cây có cùng mã của bốn module với lượt mở và lượt giao diện "
    "(`$W/logs/AD-19c-four-sqlite.log` và `$W/logs/AD-19c-four-pg.log` với `AMC_TEST_PG=1`). Phép thử `tests/test_threat_model_stage3.py` đọc mục này ở mỗi lần chạy bộ mặc định: thiếu mục, dẫn tới phép thử không có, "
    "hoặc thiếu một trong bốn dòng yêu cầu thì đỏ. Phần còn thiếu của các dòng 3, 4, 6, 8 và phần webhook của dòng 5 ghi ở `AMC-THREAT-MODEL-STAGE3.md` mục 7 (T-01, T-03, T-06, T-07, T-09 và các hạng mục AD-52, AD-56, AD-59, AD-60).", "",
] + table + [""]
new = lines[:at] + section + lines[at:]
out = "\r\n".join(new).encode("utf-8")
assert out.startswith("\r\n".join(lines[:at]).encode("utf-8") + b"\r\n") and out.count(b"\r\n") == out.count(b"\n")
print(f"rows {len(table) - 2} | lines {len(lines)} -> {len(new)} | bytes {len(raw)} -> {len(out)} | sqlite outcomes {sorted({o for s in SQLITE.values() for o in s})} of {len(SQLITE)} tests | lab outcomes {sorted({o for s in PG.values() for o in s})} of {len(PG)} tests")
print("\n".join(f"{row.split(' | ')[2]:<18} {row.split(' | ')[1]} {row.split(' | ')[3][:96]} | {row.split(' | ')[4]} | {row.split(' | ')[5]}" for row in table[2:]))
if not DRY:
    MATRIX.write_bytes(out)
    print("written")
