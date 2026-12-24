"""Run 54, the matrix: four table rows that reconcile the last six operations of row 3 with the tests the repository already has, and
three paragraphs at the end of the section «Dòng thêm bởi AD-05». Every number comes from the reconciliation file, the logs of this run,
the test and handler files, or the blocker row of the ledger.
Usage: r54_matrix.py <repo> <reconciliation json> <commit read> [--write]"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

repo, reconciliation, code = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
WRITE = "--write" in sys.argv
RUN = 54
data = json.loads(reconciliation.read_text(encoding="utf-8"))
assert data["read_at_commit"] == code, data["read_at_commit"]
LOGS = next(parent for parent in reconciliation.parents if (parent / "logs").is_dir()) / "logs"
PROD_LOG, BOARD_LOG, PROD_LAB_LOG = "AD-05ai-existing-sqlite.log", "AD-05ai-existing-lab.log", "AD-05ai-existing-production-lab.log"
assert list(data["runs_of_this_run"]) == [PROD_LOG, BOARD_LOG, PROD_LAB_LOG], list(data["runs_of_this_run"])


def lines(name):
    return (repo / name).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def summary(name):
    """The last pytest summary line of one log, as the reconciliation file quotes it."""
    text = (LOGS / name).read_text(encoding="utf-8", errors="replace")
    line = [piece for piece in text.splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", piece)][-1]
    assert line.strip() == data["runs_of_this_run"][name], (name, line.strip())
    first = text.split("\n")[0]
    assert not first.startswith("tree ") or first == f"tree {code} uncommitted=0", (name, first)  # the lab run of the storyboard file has no tree line
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped)", line)}
    return {"seconds": float(re.search(r"in ([\d.]+)s", line).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    return f"{value:.2f}".replace(".", ",")


sqlite, lab, prod_lab = summary(PROD_LOG), summary(BOARD_LOG), summary(PROD_LAB_LOG)
assert (sqlite["passed"], sqlite["skipped"], sqlite["failed"], lab["passed"], prod_lab["passed"], prod_lab["failed"]) == (4, 3, 0, 2, 5, 2), (sqlite, lab, prod_lab)
prod_text = (LOGS / PROD_LAB_LOG).read_text(encoding="utf-8", errors="replace")
assert prod_text.count("RuntimeError: Apply the PostgreSQL schema migrations before starting the API") == 2 and prod_text.count("tests\\intake_previous_api.py:45: in previous_api") == 2
assert "test_restricted_production[False]" in prod_text and "test_predecessor_can_still_serve_approved_v1" in prod_text
assert "model calls after: 0" in (LOGS / "AD-05ai-model-after.txt").read_text(encoding="utf-8") and "model calls before: 0" in (LOGS / "AD-05ai-model-before.txt").read_text(encoding="utf-8")

OPS = data["operations"]
status = Counter(o["status"] for o in OPS)
assert status == {"no_identifier_in_body": 3, "covered_by_existing_test": 1, "open": 2}, status
assert [o["body_identifier_fields"] for o in OPS] == [[], [], ["request_id"], ["request_id", "visit_id"], ["expected_run_id", "request_id", "storyboard_document_id"],
                                                      ["distribution.distribution_id", "distribution.landing_did", "distribution.landing_pid"]], [o["body_identifier_fields"] for o in OPS]
WANT = [("== 404", "== 404"), ("== 409", "== 412"), ("== 409",), ("== 404", "== 409"), (", 404)", ", 404)", '"expected_run_id": foreign["id"]'),
        ('"distribution": {"landing_did"', "== 404")]
for operation, needles in zip(OPS, WANT):
    texts = [check[1]["text"] for check in operation["checks"]]  # each check is a pair: its label, then the line found
    assert len(texts) == len(needles) and all(needle in text for needle, text in zip(needles, texts)), (operation["operation"], texts)
fake = data["pool_fixture_answers_with"]
assert fake["call_model"]["calls_a_server"] is False and fake["call_model"]["file"] == "tests/test_workforce.py" and fake["pool_worker"]["file"] == "tests/pool_lab.py"
# The three things the rows say about the code, read from the files at this commit.
app = lines("app/production_studios.py")
model = lambda name: app[next(n for n, line in enumerate(app) if line.startswith(f"class {name}(")) + 1].strip()  # noqa: E731
assert (model("Visit"), model("Submit")) == ("request_id: UUID", "visit_id: Hash")
assert sum('"lp:" + digest(canonical([*scope_key, str(body.request_id)]))' in line for line in app) == 1
production = lines("tests/test_production_studios.py")
scoped = next(n for n, line in enumerate(production) if line.startswith("def test_scoped_production("))
assert production[scoped - 1].startswith("@pytest.mark.parametrize(\"case\"") and production[scoped - 2] == '@pytest.mark.parametrize("api", ["sqlite"], indirect=True)'
board = lines("tests/test_storyboard_distribution.py")
connected = next(n for n, line in enumerate(board) if line.startswith("def test_connected_distribution("))
assert board[connected - 1].startswith('@pytest.mark.parametrize("release", [1, 2], ids=["legacy", "content-handoff"])'), board[connected - 1]
assert [board[n].strip() for n in (147, 148, 149, 158)] == ['reject("other_customer", put(root, body, lab.cases[1][2]), 404)', 'reject("foreign_tenant", put(root, body, lab.y), 404)',
                                                           "if release == 2:", 'reject("agency_owner_cross_client_source", put(root, body | {']
assert board[160].strip().endswith("404)")
PROD, BOARD = "tests/test_production_studios.py::test_scoped_production", "tests/test_storyboard_distribution.py::test_connected_distribution"
# The counts of row 3 after this run: the blocker row of the ledger plus what the reconciliation found.
ledger_rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
blocker = [line for line in ledger_rows if line.startswith("| Chín dòng thiếu của ma trận")]
assert len(blocker) == 1
m = re.search(r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker[0])
unchecked = int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker[0]).group(1))
tested, all_routes, reason = map(int, m.groups())
no_id, covered, opened = status["no_identifier_in_body"], status["covered_by_existing_test"], status["open"]
visit_fields = sum(1 for o in OPS if o["status"] == "open" for field in o["open_fields"] if not field.startswith("distribution."))
new_tested, new_reason, new_unchecked, new_unswept = tested + covered, reason + no_id, unchecked + visit_fields, all_routes - tested - covered - reason - no_id - 1
assert (tested, all_routes, reason, unchecked, new_tested, new_reason, new_unchecked, new_unswept, visit_fields) == (30, 39, 2, 3, 31, 5, 4, 2, 1), (tested, all_routes, reason, unchecked)
assert new_unswept == opened and all_routes - tested - reason - 1 == 6

path = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
raw = path.read_bytes()
assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n")
L = raw.decode("utf-8").split("\r\n")
anchor = [n for n, line in enumerate(L) if line.startswith("| 53 | `3ccffe8` | 1 |")]
assert len(anchor) == 1, anchor
after = anchor[0] + 1
assert L[after] == "" and L[after + 1].startswith("Phép đối chứng của lượt 26"), (L[after][:40], L[after + 1][:40])
LAB = f"trên lab tệp chạy {prod_lab['passed']} đạt, {prod_lab['failed']} lỗi thuộc AD-44 ({d(prod_lab['seconds'])} s)"
ROWS = [
    f"| {RUN} | `{code}` (đọc tại) | 3 | `{PROD}` (phép thử có sẵn trong bộ mặc định, không phải phép thử mới) | đạt | chưa đo riêng cho thao tác này; {LAB} | "
    "Đóng bằng lý do cho câu hỏi của dòng 3: ba thao tác sản xuất studio (tạo gói, duyệt gói, ghi lượt truy cập) không có trường nào trong thân chọn bản ghi ở scope khác "
    "(theo kiểm kê ba; thân ghi lượt truy cập chỉ có `request_id` do máy khách chọn, và khóa ghi suy từ scope cùng với `request_id`). Phép thử có sẵn kiểm trên SQLite: "
    "tenant khác nhận 404 ở danh sách gói và ở tệp dưới đường dẫn ghi tên tenant của họ; người tạo không tự duyệt được (409); digest sai nhận 412; lượt truy cập trước khi có duyệt độc lập nhận 409. "
    f"Chạy lại tệp ở lượt {RUN}: SQLite {sqlite['passed']} đạt, {sqlite['skipped']} bỏ qua ({d(sqlite['seconds'])} s) |",
    f"| {RUN} | `{code}` (đọc tại) | 3 | `{PROD}` (một phần) | đạt | như trên | "
    "Gửi biểu mẫu Landing: trong cùng tenant, khách khác nhận 404 và người quyết định thứ hai nhận 409. Còn thiếu: chưa có phép thử gửi `visit_id` của một gói Landing khác hoặc của tenant khác trong thân |",
    f"| {RUN} | `{code}` (đọc tại) | 3 | `{BOARD}` (phép thử có sẵn, fixture `pool` với mô hình giả) | không chạy riêng ở lượt này (chỉ đo trên lab) | đạt | "
    f"Thân của route gắn tài liệu storyboard vào gói Landing (`expected_run_id`, `storyboard_document_id`): khách khác trong tenant nhận 404, người của tenant khác nhận 404; ở phát hành 2, chủ agency gửi run storyboard và tài liệu storyboard của khách kia trong thân thì nhận 404. "
    f"Chạy lại trên lab ở lượt {RUN}: {lab['passed']} đạt ({d(lab['seconds'])} s), container mô hình không chạy |",
    f"| {RUN} | `{code}` (đọc tại) | 3 | chưa có phép thử âm (thân hợp lệ ở `tests/test_storyboard_distribution.py`; từ chối theo vai trò ở `tests/test_video_storyboard.py`) | — | — | "
    "Ba trường `distribution.distribution_id`, `distribution.landing_did`, `distribution.landing_pid` của route sửa storyboard mới chỉ được gửi với Landing và phân phối của chính run "
    "(một khối trong phép thử có sẵn); chưa có phép thử gửi Landing hoặc phân phối của scope khác |",
]
PARAGRAPHS = [
    f"Đối chiếu sáu thao tác còn lại của dòng 3 ở lượt {RUN} bằng script `$W/tmp/r54_reconcile.py` (kết quả ở `$W/evidence/AD-05/row3-studio-reconciliation.json`, đọc tại commit `{code}`): "
    "sáu thao tác mà sổ ghi là chưa có phép thử được so với các phép thử có sẵn trong repo; trường mã trong thân lấy từ kiểm kê ba, mỗi dòng khẳng định được tìm bằng script kèm số dòng. "
    "Kết quả: ba thao tác sản xuất studio (tạo gói, duyệt gói, ghi lượt truy cập) không có trường nào trong thân chọn bản ghi ở scope khác, đóng bằng lý do; "
    "một thao tác (gắn tài liệu storyboard vào gói Landing) đã có phép thử âm có sẵn; hai thao tác còn thiếu: trường `visit_id` ở route gửi biểu mẫu Landing và ba trường `distribution.*` ở route sửa storyboard. "
    f"Lượt này không viết phép thử mới và không đổi mã; gọi mô hình trước {0} và sau {0} (container mô hình không chạy).",
    f"Phát hiện của lượt {RUN}, sửa một giả định có từ lượt 50: fixture `pool` của `tests/test_registry.py` không cần mô hình. `Worker.complete` của `tests/pool_lab.py` gọi `call_model`, hàm này ở `tests/test_workforce.py` là mô hình giả "
    "(dựng đầu ra từ schema; script kiểm thân hàm và không thấy lời gọi mạng). Vì thế các phép thử dùng `pool` chạy trên lab PostgreSQL khi container mô hình không chạy: "
    f"`tests/test_storyboard_distribution.py` {lab['passed']} đạt ({d(lab['seconds'])} s). Trên lab, `tests/test_production_studios.py` {LAB}; hai lỗi là `test_restricted_production[False]` và "
    "`test_predecessor_can_still_serve_approved_v1`, cùng đổ về `tests/intake_previous_api.py` khi mã của revision lịch sử từ chối khởi động ở lược đồ 27 (AD-44), không phải lỗi mới của lượt này.",
    f"Dòng 3 sau lượt {RUN}: {all_routes} thao tác nhận mã từ thân: {new_tested} có phép thử (thêm một phép thử có sẵn được ghi nhận ở lượt này), {new_reason} đóng bằng lý do (thêm {no_id} thao tác sản xuất studio không có trường chọn bản ghi ở scope khác trong thân), "
    f"1 không áp dụng, {new_unswept} chưa có phép thử âm cho trường mã trong thân (gửi biểu mẫu Landing, sửa storyboard); {new_unchecked} trường chưa từng đối chiếu với phép thử (`visit_id`, ba trường `distribution.*`). "
    "Hai thao tác còn lại viết được trên lab với fixture `pool`, không cần ngân sách mô hình.",
]
end = [n for n, line in enumerate(L) if line == "## Kiểm lại"]
assert len(end) == 1 and L[end[0] - 1] == "" and L[end[0] - 2].startswith("Dòng 2 sau lượt 53"), end
for row in ROWS:
    assert row.count("|") == 8 and row.endswith("|") and "||" not in row, row[:60]
new = L[:after] + ROWS + L[after:end[0] - 1] + [PARAGRAPHS[0], "", PARAGRAPHS[1], "", PARAGRAPHS[2]] + L[end[0] - 1:]
assert len(new) == len(L) + 4 + 5
if WRITE:
    path.write_bytes("\r\n".join(new).encode("utf-8"))
    print("matrix written: 4 table rows after line", after, "| 3 paragraphs before «## Kiểm lại» | lines", len(new) - 1)
else:
    print("\n\n".join(ROWS + PARAGRAPHS))
    print("--- dry run: nothing written | lines now", len(L) - 1, "after", len(new) - 1)
