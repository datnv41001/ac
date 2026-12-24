"""Run 57, the matrix: two table rows (row 2: the four approval paths with a client reviewer) and three paragraphs at the end of the
section «Dòng thêm bởi AD-05». Every number comes from the test logs, the probe traces, the policy log or is read from the files.
Usage: r57_matrix.py <repo> <commit> [--write]"""
import re
import sys
from pathlib import Path

repo, code = Path(sys.argv[1]), sys.argv[2]
WRITE = "--write" in sys.argv
RUN = 57
W = Path(__file__).resolve().parent.parent
LOGS = W / "logs"


def read(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


def summary(name):
    line = [line for line in read(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", line)}
    return {"seconds": float(re.search(r"in ([\d.]+)s", line).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    return f"{value:.2f}".replace(".", ",")


sqlite, lab = summary("AD-05al-sqlite-files.log"), summary("AD-05al-lab-files.log")
first_lab = summary("AD-05al-lab-try1.log")
probe_a, probe_b = summary("AD-05al-probe-a-3.log"), summary("AD-05al-probe-5.log")
mutation = read("AD-05al-mutation-clarification-role.out")
mutation_seconds = float(re.search(r"1 passed, 1 skipped in ([\d.]+)s", mutation).group(1))
assert (sqlite["passed"], sqlite["skipped"], sqlite["failed"], lab["passed"], lab["skipped"], lab["failed"]) == (36, 28, 0, 64, 0, 0), (sqlite, lab)
assert (first_lab["passed"], first_lab["failed"]) == (3, 0) and (probe_a["failed"], probe_b["failed"]) == (1, 1), (first_lab, probe_a, probe_b)
assert "reverted: True" in mutation, mutation[:200]
assert "All checks passed!" in read("AD-05al-ruff.log")

trace_b = (W / "tmp" / "r57-probe-trace-5.txt").read_text(encoding="utf-8")
assert trace_b.startswith("holders swapped: 2\n"), trace_b[:80]
holders = int(re.match(r"holders swapped: (\d+)", trace_b).group(1))


def refused(after):
    """How many 404s were raised with the given chain of functions (from the raise outwards)."""
    found = re.findall(r"^(\d+) x (.+)$", trace_b, flags=re.M)
    hits = [int(count) for count, chain in found if chain.startswith(after)]
    assert len(hits) == 1, (after, hits)
    return hits[0]


groups = refused("not_found:53 <- working_copy:70 <- scoped:46 <- review_asset:")
package = refused("require_tenant:98 <- scoped:45 <- scope:")
distribution = refused("require_tenant:98 <- current:")
total_404 = int(re.search(r"404 raised: (\d+)", trace_b).group(1))
assert "the test stayed green" in read("AD-05al-probe-5.log") and "the test stayed green" in read("AD-05al-probe-a-3.log")
trace_a = (W / "tmp" / "r57-probe-a-trace.txt").read_text(encoding="utf-8")
assert re.fullmatch(r"missing:\d+ <- __init__:\d+ <- writer:\d+ <- run:\d+ <- _bootstrap_inner:\d+ <- _bootstrap:\d+", trace_a), trace_a
policies = read("AD-05al-policies.log")
assert "rls enabled, forced: (True, True)" in policies and "policies: 4" in policies
staff_read = [line for line in policies.splitlines() if line.startswith("staff_read | SELECT | PERMISSIVE")]
assert len(staff_read) == 1 and "ARRAY['viewer'::text, 'editor'::text, 'admin'::text, 'owner'::text]" in staff_read[0] and "client_viewer" not in staff_read[0], staff_read

TEST_A = "tests/test_c3_clarification.py::test_client_reviewer_cannot_approve_the_unit_correction"
TEST_B = "tests/test_storyboard_distribution.py::test_client_reviewer_cannot_approve_studio_work"
for test in (TEST_A, TEST_B):
    path, name = test.split("::")
    assert f"def {name}(" in (repo / path).read_text(encoding="utf-8"), test

path = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
raw = path.read_bytes()
assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n")
L = raw.decode("utf-8").split("\r\n")
anchor = [n for n, line in enumerate(L) if line.startswith("| 56 | `b41a1d6` | 3 | `tests/test_storyboard_distribution.py::test_landing_form_names_only_a_visit_of_this_visitor` |")]
assert len(anchor) == 1, anchor
after = anchor[0] + 1
assert L[after] == "" and L[after + 1].startswith("Phép đối chứng của lượt 26"), (L[after][:40], L[after + 1][:40])
ROWS = [
    f"| {RUN} | `{code}` | 2 | `{TEST_A}` | đạt | đạt | Người duyệt của khách (có quyền bình luận và quyết định) của chính khách này gửi quyết định hợp lệ của nhân viên lên đề xuất làm rõ đơn giá "
    "(`clarifications/approve`): nhận 404 và đề xuất vẫn là bản nháp; đối chứng: nhân viên duyệt thương mại gửi đúng quyết định đó thì được chấp nhận, gửi lần nữa trả cùng kết quả |",
    f"| {RUN} | `{code}` | 2 | `{TEST_B}` | bỏ qua (chỉ PostgreSQL) | đạt | Hai người duyệt của khách (có quyền quyết định; một của khách này, một của khách kia trong cùng tenant) gửi quyết định hợp lệ của nhân viên lên "
    f"ba đường: duyệt nhóm Studio (`…/studio/approvals`, {groups} yêu cầu trong hai luồng), duyệt gói sản xuất studio (`…/approve`, {package} yêu cầu), duyệt phân phối storyboard (`…/approve`, {distribution} yêu cầu lên phân phối của khách thứ nhất): "
    "tất cả trả 404; đối chứng: các quyết định của nhân viên ngay sau đó được chấp nhận (riêng duyệt phân phối do nhân viên QA trong phép thử) |",
]
# The first log of each probe carries no number in its name (AD-05al-probe.log, AD-05al-probe-a.log).
PROBE_B_RUNS = int((W / "logs" / "AD-05al-probe.log").exists()) + len([n for n in range(2, 9) if (W / "logs" / f"AD-05al-probe-{n}.log").exists()])
PROBE_A_RUNS = int((W / "logs" / "AD-05al-probe-a.log").exists()) + len([n for n in range(2, 9) if (W / "logs" / f"AD-05al-probe-a-{n}.log").exists()])
assert (PROBE_B_RUNS, PROBE_A_RUNS) == (5, 3), (PROBE_B_RUNS, PROBE_A_RUNS)
PARAGRAPHS = [
    f"Kiểm đột biến ở lượt {RUN}: cả hai đột biến hẹp còn xanh, đã truy vết rồi ghi «lớp khác giữ», không bỏ thêm lớp. (a) Duyệt đơn giá, trên SQLite, bằng tệp (`$W/tmp/code_mutate.py`, hoàn nguyên sau chạy: "
    f"hạ vai ghi của `Workspace.__init__` ở `app/business_workspace.py` từ «editor» xuống «viewer»; {d(mutation_seconds)} s): phép thử vẫn đạt. Thăm dò trong bộ nhớ với cùng thay đổi (`$W/tmp/r57_probe_mutation_a.py`, {d(probe_a['seconds'])} s) "
    "ghi khung chương trình của mỗi lỗi 404: người duyệt của khách bị từ chối ngay dòng kế tiếp của hàm khởi tạo, ở phép so với bộ vai trò nhân viên (`owner`, `admin`, `editor`, `viewer`; `client_viewer` không có trong bộ), "
    "đi qua `writer` — đó là lớp giữ. (b) Duyệt nhóm Studio, trên lab, trong bộ nhớ (`$W/tmp/r57_probe_mutation.py`: thay hàm `review_asset` của `app/c3_studio_routes.py` bằng bản gọi `scoped` với vai «viewer», "
    f"gán vào cả {holders} `dependant` của route và khẳng định đã gán; {d(probe_b['seconds'])} s): phép thử vẫn đạt. Khung chương trình cho thấy {groups} yêu cầu duyệt nhóm của người duyệt của khách đều 404 ở `working_copy` "
    "(`app/delivery.py`: câu tra `deliverables` có `FOR UPDATE` không thấy dòng), chưa tới lớp kho tri thức. Đọc `pg_policies` trên lab (`$W/tmp/r57_policies.py`): bảng `deliverables` bật RLS bắt buộc; chính sách đọc cho vai runtime "
    "chỉ có `staff_read` (viewer, editor, admin, owner), nên `client_viewer` không thấy dòng — lớp giữ là chính sách hàng của cơ sở dữ liệu. Phép thử chứng minh sự từ chối; đột biến chứng minh có lớp thứ hai giữ.",
    f"Vấp của lượt {RUN}: thăm dò (b) chạy {PROBE_B_RUNS} lần: lần một dừng ở khẳng định riêng của thăm dò (mỏ neo gõ sai `tenant` thay cho `tenant_id`), lần hai xanh nhưng chưa khẳng định hàm đã đổi thật nằm ở `dependant` mà route đọc, "
    "lần ba dừng ở kiểm tra riêng của thăm dò (`not` áp lên một generator luôn cho False), lần bốn xanh với hai `dependant` đã đổi, lần năm là lần ghi (xanh, có khung chương trình). "
    f"Thăm dò (a) chạy {PROBE_A_RUNS} lần: lần một thiếu fixture `client` của `tests/conftest.py` (tệp thăm dò nằm ngoài repo), lần hai `IndentationError` (mã nguồn của một phương thức thì thụt lề, phải `textwrap.dedent`), lần ba là lần ghi. "
    "Lời giải thích đầu của (b) bằng cách đọc mã (tưởng lớp giữ là `Workspace` của kho tri thức ở dòng `c3_boundaries.checked`) sai; khung chương trình sửa lại.",
    f"Dòng 2 sau lượt {RUN}: «có» cho đường bản ghi chia sẻ (lượt 29), bốn đường duyệt khác (lượt 53, `3ccffe8`) và bốn đường duyệt còn lại (lượt {RUN}, `{code}`); không đường nào của dòng 2 còn ghi «cần run thật». "
    f"Phạm vi của bốn đường mới: ba đường Studio đo cả hai chiều — người duyệt của khách này và của khách kia trong cùng tenant gửi lên đối tượng của cả hai khách ({package} yêu cầu duyệt gói sản xuất và {groups} yêu cầu duyệt nhóm, mỗi đường trong hai luồng), "
    f"riêng duyệt phân phối storyboard chỉ có một đối tượng ({distribution} yêu cầu lên phân phối của khách thứ nhất); duyệt đơn giá đo một chiều — người duyệt của chính khách đó gửi lên đề xuất của khách đó; chiều ngược (người duyệt của khách kia gửi lên đề xuất của khách này) chưa đo. "
    "Đột biến chỉ làm ở hai đường (duyệt đơn giá, duyệt nhóm Studio); duyệt gói sản xuất studio và duyệt phân phối storyboard chưa có đột biến riêng.",
]
assert (groups, package, distribution, total_404) == (24, 4, 2, 35), (groups, package, distribution, total_404)
end = [n for n, line in enumerate(L) if line == "## Kiểm lại"]
assert len(end) == 1 and L[end[0] - 1] == "" and L[end[0] - 2].startswith("Dòng 3 sau lượt 56"), end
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
