"""Run 53, the matrix: two table rows (row 2 and row 1) and three paragraphs at the end of the section «Dòng thêm bởi AD-05».
Every number comes from the two test logs, the two mutation logs and the mutation report lines.
Usage: r53_matrix.py <repo> <commit> <at HH:MM> [--write]"""
import re
import sys
from pathlib import Path

repo, code, at = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
WRITE = "--write" in sys.argv
RUN = 53
W = Path(__file__).resolve().parent.parent
LOGS = W / "logs"


def summary(name):
    text = (LOGS / name).read_text(encoding="utf-8", errors="replace")
    line = [line for line in text.splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", line)}
    return {"seconds": float(re.search(r"in ([\d.]+)s", line).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    return f"{value:.2f}".replace(".", ",")


sqlite, lab = summary("AD-05ah-sqlite.log"), summary("AD-05ah-postgres.log")
red, red_first, green = summary("AD-05ah-mutation-action-role-2.log"), summary("AD-05ah-mutation-action-role.log"), summary("AD-05ah-mutation-tenant-gate.log")
assert (sqlite["passed"], sqlite["skipped"], lab["passed"], lab["skipped"]) == (3, 3, 6, 0), (sqlite, lab)
assert (red["failed"], red_first["failed"], green["passed"], green["failed"]) == (1, 1, 1, 0), (red, red_first, green)
for name in ("AD-05ah-mutation-action-role-2.out", "AD-05ah-mutation-tenant-gate.out"):
    report = (LOGS / name).read_text(encoding="utf-8", errors="replace")
    assert "reverted: True" in report, name
assert "('action request', 200)" in (LOGS / "AD-05ah-mutation-action-role-2.out").read_text(encoding="utf-8", errors="replace")
TESTS = ("tests/test_client_reviewer_other_approvals.py::test_client_reviewer_cannot_decide_on_the_other_approval_paths",
         "tests/test_cross_tenant_resource_sweep.py::test_user_of_another_tenant_cannot_write_this_tenants_knowledge_with_a_valid_body")
for name in TESTS:
    assert f"def {name.split('::')[1]}(" in (repo / name.split("::")[0]).read_text(encoding="utf-8"), name
path = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
raw = path.read_bytes()
assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n")
L = raw.decode("utf-8").split("\r\n")
anchor = [n for n, line in enumerate(L) if line.startswith("| 52 | `0b6dd1f` | 9 |")]
assert len(anchor) == 1, anchor
after = anchor[0] + 1
assert L[after] == "" and L[after + 1].startswith("Phép đối chứng của lượt 26"), (L[after][:40], L[after + 1][:40])
ROWS = [
    f"| {RUN} | `{code}` | 2 | `{TESTS[0]}` | đạt | đạt | "
    "Người duyệt của khách thứ nhất trong một tenant agency (có quyền bình luận và quyết định) gửi bốn quyết định lên đối tượng của khách thứ hai trong cùng tenant: "
    "duyệt kế hoạch chiến dịch, quyết định phiên bản tri thức, quyết định mục tiêu công ty, duyệt yêu cầu hành động; cả bốn trả 404 và không gì được ghi (kế hoạch vẫn chờ duyệt, "
    "hai đối tượng không có sự kiện mới, yêu cầu vẫn ở trạng thái đề xuất); đối chứng: chủ tenant quyết định cả bốn đối tượng bằng chính bốn thân yêu cầu đó |",
    f"| {RUN} | `{code}` | 1 | `{TESTS[1]}` | đạt | đạt | "
    "Chủ của một tenant khác gửi bốn lệnh ghi tri thức dưới đường dẫn của tenant này với thân hợp lệ: tạo hai bản sửa đổi (thị trường, sản phẩm), quyết định một phiên bản tri thức, "
    "quyết định một mục tiêu công ty; cả bốn trả 404 và không gì được ghi (danh sách theo loại, sự kiện của hai đối tượng và danh sách mục tiêu đều như cũ); "
    "đối chứng: chủ của tenant này gửi đúng bốn thân đó thì cả bốn được chấp nhận |",
]
PARAGRAPHS = [
    f"Kiểm đột biến trên SQLite, đã hoàn nguyên sau mỗi lần (2 đột biến, 3 lần chạy: 2 lần đỏ đúng chỗ, 1 lần còn xanh): hạ vai trò yêu cầu của route duyệt yêu cầu hành động từ admin xuống viewer "
    f"(`app/main.py`) thì phép thử của dòng 2 đỏ đúng ở cặp «yêu cầu hành động» ({d(red['seconds'])} s: người duyệt của khách duyệt được yêu cầu của khách kia, trả 200 thay cho 404; ba đường kia vẫn 404); "
    f"lần chạy đầu của cùng đột biến này trên bản trước của phép thử cho cùng kết quả ({d(red_first['seconds'])} s), không tính là bằng chứng riêng. Bỏ phép yêu cầu thành viên của kho tri thức "
    f"(`require_tenant` trong hàm dựng `Store` của `app/knowledge_store.py`) thì phép thử của dòng 1 vẫn xanh ({d(green['seconds'])} s): lớp khác giữ, là phép kiểm vai trò thành viên ngay sau đó "
    "trong cùng hàm dựng (người của tenant khác không có vai trò nào ở tenant này). Không bỏ thêm lớp.",
    "Phạm vi của phép thử dòng 2: bốn đường duyệt không cần run thật. Bốn đường duyệt còn lại cần run thật hoặc fixture ủy thác và chưa được thử với người duyệt của khách: duyệt đơn giá "
    "(`clarifications/approve`), duyệt nhóm Studio (`studio/approvals`), duyệt sản phẩm studio, duyệt phân phối storyboard. Ở bốn đường đã thử, mã 404 đến từ vai trò thấp hơn yêu cầu "
    "(`require_tenant` trả 404 có chủ ý để không lộ tenant có tồn tại hay không); người duyệt của khách bị từ chối ở cả khách của chính mình, nên phép thử chứng minh «không đường duyệt nào "
    f"trong bốn đường này mở cho người duyệt của khách», không phải một phép so theo khách. Phạm vi của phép thử dòng 1: bốn lệnh ghi tri thức này; `previews` và `claim-desk/drafts` dưới đường dẫn "
    "của tenant này chưa được gửi bởi người của tenant khác với thân hợp lệ (theo cách đọc mã thì cùng bị từ chối ở hàm dựng `Store`).",
    f"Dòng 2 sau lượt {RUN}: «có» cho đường bản ghi chia sẻ (lượt 29) và cho bốn đường duyệt khác (lượt {RUN}, `{code}`); còn bốn đường duyệt cần run thật. "
    f"Dòng 1 sau lượt {RUN}: «có» cho đọc, ghi và duyệt yêu cầu hành động (lượt 30) và cho ghi tri thức với thân hợp lệ (lượt {RUN}); `previews` và `claim-desk/drafts` bởi người của tenant khác chưa đo.",
]
end = [n for n, line in enumerate(L) if line == "## Kiểm lại"]
assert len(end) == 1 and L[end[0] - 1] == "" and L[end[0] - 2].startswith(f"Dòng 9 sau lượt 52"), end
for row in ROWS:
    assert row.count("|") == 8 and row.endswith("|") and "||" not in row, row[:60]
new = L[:after] + ROWS + L[after:end[0] - 1] + [PARAGRAPHS[0], "", PARAGRAPHS[1], "", PARAGRAPHS[2]] + L[end[0] - 1:]
assert len(new) == len(L) + 2 + 5
if WRITE:
    path.write_bytes("\r\n".join(new).encode("utf-8"))
    print("matrix written: 2 table rows after line", after, "| 3 paragraphs before «## Kiểm lại» | lines", len(new) - 1)
else:
    print("\n\n".join(ROWS + PARAGRAPHS))
    print("--- dry run: nothing written | lines now", len(L) - 1, "after", len(new) - 1)
