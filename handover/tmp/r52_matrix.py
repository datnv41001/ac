"""Run 52, the matrix: one table row for the SQL-level acceptance test of the plan policy (row 9) and three paragraphs at the end of the
section «Dòng thêm bởi AD-05». Every number comes from the four pytest logs and the mutation report.
Usage: r52_matrix.py <repo> <commit> <at HH:MM> [--write]"""
import re
import sys
from pathlib import Path

repo, code, at = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
WRITE = "--write" in sys.argv
RUN = 52
W = Path(__file__).resolve().parent.parent
LOGS = W / "logs"
TEST = "tests/test_review_plan_context_policy.py"
NAME = "test_insert_policy_accepts_the_block_of_the_commission_of_a_run_of_this_document"


def summary(name):
    text = (LOGS / name).read_text(encoding="utf-8", errors="replace")
    line = [line for line in text.splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", line)}
    return {"seconds": float(re.search(r"in ([\d.]+)s", line).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    return f"{value:.2f}".replace(".", ",")


sqlite, lab = summary("AD-05ag-sqlite.log"), summary("AD-05ag-postgres.log")
red, green = summary("AD-05ag-mutation-digest-2-mutated.log"), summary("AD-05ag-mutation-digest-2-restored.log")
report = (LOGS / "AD-05ag-mutation-digest-2.log").read_text(encoding="utf-8")
assert (sqlite["skipped"], sqlite["passed"]) == (2, 0) and (lab["passed"], lab["skipped"]) == (2, 0), (sqlite, lab)
assert (red["failed"], red["passed"]) == (1, 0) and (green["passed"], green["failed"]) == (1, 0), (red, green)
assert "('another digest', 'None')" in report and "('another digest', \"'42501'\")" in report, report
assert "definition restored equal: True" in report and "MUTATION red as expected | restored run green" in report, report
assert f"def {NAME}(" in (repo / TEST).read_text(encoding="utf-8"), NAME
path = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
raw = path.read_bytes()
assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n")
L = raw.decode("utf-8").split("\r\n")
anchor = [n for n, line in enumerate(L) if line.startswith("| 51 | `4821b76` | 8 | `tests/test_error_response_hygiene.py::test_static_mount_answers_a_missing_file_without_a_traceback`")]
assert len(anchor) == 1, anchor
after = anchor[0] + 1
assert L[after] == "" and L[after + 1].startswith("Phép đối chứng của lượt 26"), (L[after][:40], L[after + 1][:40])
ROW = (
    f"| {RUN} | `{code}` | 9 | `{TEST}::{NAME}` | không áp dụng | đạt | "
    "Bản chép qua SQL thô của một bản chia sẻ lên tài liệu có run được tạo từ kế hoạch đã duyệt: được chấp nhận khi khối kế hoạch đúng là commission của run "
    "(đọc lại qua API thấy đủ sáu trường), bị từ chối với SQLSTATE 42501 và không để lại dòng nào khi lệch một trong năm trường bị ràng buộc (mã kế hoạch, phiên bản, digest, kết quả mục tiêu, thời hạn); "
    "cùng khối đó bị từ chối khi tài liệu chưa có run như vậy |"
)
PARAGRAPHS = [
    f"Kiểm đột biến trên cơ sở dữ liệu lab, đã hoàn nguyên (1 lần chạy: {red['failed']} phép thử đỏ đúng chỗ): bỏ phép so digest khỏi chính sách `review_plan_context` (chạy lại migration 027 đã bỏ đúng một dòng) "
    f"thì phép thử của lượt {RUN} đỏ ở đúng cặp «digest khác» ({d(red['seconds'])} s: khối đó được chấp nhận thay vì 42501), bốn cặp khác vẫn bị từ chối; khôi phục bằng cách chạy lại tệp migration 027: "
    f"định nghĩa giống hệt bản trước khi đổi (so sánh `pg_policies`), phép thử xanh lại ({d(green['seconds'])} s). Lần chạy đầu của công cụ đột biến cho cùng kết quả đỏ và xanh, nhưng script lỗi ở dòng in báo cáo cuối "
    "(sau khi đã hoàn nguyên); log `AD-05ag-mutation-digest.log` giữ lại, không tính là bằng chứng riêng.",
    "Phạm vi và giới hạn của lượt 52: hàng run do phép thử ghi (lệnh chèn ORM của đường xếp việc, rồi lệnh cập nhật gắn tài liệu vào run trong phiên của một editor có phạm vi worker), không phải bằng đường xếp việc thật: "
    "chính sách chèn run buộc run ở trạng thái chờ và chưa có tài liệu; đường xếp việc có commission cần kế hoạch đã duyệt, bản phát hành registry đã xuất bản và một worker, và mới chỉ có trong các hành trình AD-02 "
    "(cần mô hình, không thuộc bộ mặc định). Đo trong lượt này: fixture `commission_lab` của `tests/strategy_runtime_fixtures.py` tạo run không có commission (`plan_context` trả `None`) và ở workspace nội bộ, nơi ứng dụng "
    "trả 409 khi chia sẻ («Internal Marketing drafts require independent QA and cannot be shared through the client portal»), nên không dùng được cho nhánh này. Phép thử của lượt 26 chỉ từ chối khối khi tài liệu đích "
    "không có run nào, tức năm phép so với commission của run chưa từng được thực thi trước lượt 52. `objective` của khối vẫn chỉ được kiểm là chuỗi, không so với kế hoạch đã duyệt (hai khoản nợ này ghi ở mục 11 của sổ).",
    f"Dòng 9 sau lượt {RUN}: «có» cho cả hai nhánh ở cấp SQL (khối sai bị từ chối từ lượt 26; khối đúng được chấp nhận và năm trường bị ràng buộc từ lượt {RUN}, `{code}`).",
]
end = [n for n, line in enumerate(L) if line == "## Kiểm lại"]
assert len(end) == 1 and L[end[0] - 1] == "" and L[end[0] - 2].startswith("Dòng 8 sau lượt 51"), end
assert ROW.count("|") == 8 and ROW.endswith("|") and "||" not in ROW, ROW[:60]
new = L[:after] + [ROW] + L[after:end[0] - 1] + [PARAGRAPHS[0], "", PARAGRAPHS[1], "", PARAGRAPHS[2]] + L[end[0] - 1:]
assert len(new) == len(L) + 1 + 5
if WRITE:
    path.write_bytes("\r\n".join(new).encode("utf-8"))
    print("matrix written: 1 table row after line", after, "| 3 paragraphs before «## Kiểm lại» | lines", len(new) - 1)
else:
    print("\n\n".join([ROW] + PARAGRAPHS))
    print("--- dry run: nothing written | lines now", len(L) - 1, "after", len(new) - 1)
