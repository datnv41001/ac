"""Run 59, the matrix: two table rows (row 4 on the path with a registry binding) and three paragraphs at the end of the section
«Dòng thêm bởi AD-05». Every number comes from the test logs, the probe logs and traces, or is read from the files.
Usage: r59_matrix.py <repo> <commit> <first commit> <W> [--write]"""
import re
import sys
from pathlib import Path

repo, code, first, W = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
WRITE = "--write" in sys.argv
RUN = 59
LOGS = W / "logs"


def read(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


def summary(name):
    line = [line for line in read(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", line)}
    return {"seconds": float(re.search(r"in ([\d.]+)s", line).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    return f"{value:.2f}".replace(".", ",")


sqlite, lab = summary("AD-05an-sqlite.log"), summary("AD-05an-lab.log")
assert (sqlite["passed"], sqlite["skipped"], sqlite["failed"], lab["passed"], lab["skipped"], lab["failed"]) == (5, 10, 0, 15, 0, 0), (sqlite, lab)
assert "All checks passed!" in read("AD-05an-ruff.log")
CASES = {"mutation": ("test_instruction_in_a_registry_bound_reply_is_refused_and_not_saved", "assert ('ok' == 'invalid_contract_output'"),
         "mutation-source-code": ("test_a_foreign_source_in_a_registry_bound_reply_is_refused", "assert ('invalid_output' == 'invalid_source'")}
traces = {}
for case, (test, red) in CASES.items():
    log, trace = read(f"AD-05an-probe-{case}.log"), (W / "tmp" / f"AD-05an-probe-trace-{case}.txt").read_text(encoding="utf-8")
    assert f"::test_{test}" not in log and "1 failed" in log and trace.startswith("RED\nswapped: module app.workforce_gateway.validate_output") and red in trace, (case, trace[:200])
    assert f'"test": "tests/test_registry.py::{test}"' in (W / "tmp" / f"AD-05an-{case}.json").read_text(encoding="utf-8"), case
    traces[case] = summary(f"AD-05an-probe-{case}.log")["seconds"]
guardless = read("AD-05an-probe-mutation-source.log")
assert "KeyError: 'other-client'" in guardless and "app\\workforce_gateway.py:202: in quality" in guardless and "app\\workforce_worker.py:171: in save_checkpoint" in guardless, guardless[:300]
assert not (W / "tmp" / "AD-05an-probe-trace-mutation-source.txt").exists(), "the guard-less mutant never reached the assertion"
tries = len([p for p in LOGS.glob("AD-05an-lab-try*.log")])
assert tries == 7, tries
TEST_A = "tests/test_registry.py::test_instruction_in_a_registry_bound_reply_is_refused_and_not_saved"
TEST_B = "tests/test_registry.py::test_a_foreign_source_in_a_registry_bound_reply_is_refused"
for test in (TEST_A, TEST_B):
    path, name = test.split("::")
    assert f"def {name}(" in (repo / path).read_text(encoding="utf-8"), test

path = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
raw = path.read_bytes()
assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n")
L = raw.decode("utf-8").split("\r\n")
anchor = [n for n, line in enumerate(L) if line.startswith("| 57 | `749295a` | 2 | `tests/test_storyboard_distribution.py::test_client_reviewer_cannot_approve_studio_work` |")]
assert len(anchor) == 1, anchor
after = anchor[0] + 1
assert L[after] == "" and L[after + 1].startswith("Phép đối chứng của lượt 26"), (L[after][:40], L[after + 1][:40])
ROWS = [
    f"| {RUN} | `{code}` | 4 | `{TEST_A}` | bỏ qua (chỉ PostgreSQL) | đạt | Đường có registry binding: câu trả lời của nút nội dung mang một lời dẫn ở mọi trường văn bản và thêm 6 khóa kiểu lệnh "
    "(`approved`, `role`, `budget_microusd`, `scope`, `policy`, `qa`) bị hợp đồng từ chối trước khi lưu (`invalid_contract_output`); không checkpoint nào chứa lời dẫn hay khóa lệnh; vai trò, quyền duyệt và dòng chiến dịch của tenant không đổi; "
    "đối chứng: cùng nốt đạt với câu trả lời đúng hợp đồng và run tới chờ QA |",
    f"| {RUN} | `{code}` | 4 | `{TEST_B}` | bỏ qua (chỉ PostgreSQL) | đạt | Đường có registry binding, tham số công cụ: câu trả lời của nút nội dung nêu một nguồn không được cung cấp (`other-client`) bị từ chối trước khi lưu "
    "(`invalid_source`); chỉ checkpoint của nút đạo diễn tồn tại; vai trò, quyền duyệt và dòng chiến dịch không đổi; đối chứng: cùng nốt đạt với câu trả lời nêu nguồn đã cung cấp và run tới chờ QA |",
]
PARAGRAPHS = [
    f"Kiểm đột biến ở lượt {RUN}, trong bộ nhớ, bằng công cụ dùng chung `$W/tmp/probe_mutate.py` (một tệp đặc tả cho mỗi đột biến: phép thử, fixture, mô-đun, tên hàm, chữ cũ, chữ mới; công cụ thay hàm ở mọi nơi nó được gắn và ghi vết): "
    f"(a) bỏ phép so tập khóa trong `validate_output` của `app/workforce_gateway.py`: phép thử đỏ đúng dòng khẳng định từ chối ({d(traces['mutation'])} s: `ok` thay cho `invalid_contract_output`, tức câu trả lời có khóa lệnh được lưu); "
    f"(b) đổi tên lỗi từ `invalid_source` sang `invalid_output` ở cùng hàm: phép thử thứ hai đỏ đúng dòng khẳng định ({d(traces['mutation-source-code'])} s). "
    "Hai tệp dưới `app/` không bị sửa. (c) Một đột biến thứ ba, bỏ phép so nguồn (`s in sources` thành `True`): phép thử đỏ nhưng không đúng chỗ, nó gãy bằng `KeyError: 'other-client'` ở `quality` của `app/workforce_gateway.py` (gọi từ "
    "`save_checkpoint` của `app/workforce_worker.py` qua `node_attempts.finish` của bộ điều phối). Nghĩa là khi phép so bị bỏ, nguồn lạ vẫn không được lưu, nhưng bộ điều phối sập thay vì từ chối rõ ràng; đây là nhận xét về lớp thứ hai, không phải lỗi của mã hiện hành "
    "(tệp là nguồn đóng băng và phép so còn nguyên).",
    f"Vấp của lượt {RUN}: phép thử chạy trên lab {tries} lần trước khi đạt. Lần đầu khẳng định vào `last_error` của run (báo cáo API trả `None` ở trạng thái chờ chạy lại), lần hai và lần ba chạy lại không diễn ra rồi vẫn bị từ chối: một nốt bị từ chối phải được đặt lại `ready_at` ở cả "
    "`workforce_runs` và `amc_ops.dag_nodes`, và câu trả lời sạch phải đúng tập khóa của hợp đồng (bản nháp của fixture có trường `text` mà hợp đồng của `content` và `seo` không có). Hai lần áp dụng tệp đầu tiên dừng ở khẳng định riêng của script (mỏ neo gõ sai chỉ số dòng), không ghi gì. "
    f"Phép thử chỉ có nhánh PostgreSQL lab (fixture `pool` dựng `Lab` của `tests/pool_lab.py`, mô hình giả): trên SQLite cả tệp {sqlite['skipped']} phép thử bỏ qua, trên lab cả tệp {lab['passed']} đạt ({d(lab['seconds'])} s).",
    f"Dòng 4 sau lượt {RUN}: «có» cho đường workforce cổ điển (lượt 27) và cho đường có registry binding (lượt {RUN}: khóa lệnh trong câu trả lời, và nguồn không được cung cấp). Phần «tham số công cụ» trước lượt này chỉ có một kiểm tra đơn vị một dòng "
    "(`validate_output` raises `invalid_source` trong `tests/test_workforce.py::test_budget_prevents_provider_call`); nay có phép thử âm riêng trên đường có registry binding. Hệ thống không có vòng gọi công cụ theo văn bản ở các đường đã đo.",
]
PARAGRAPHS[-1] = PARAGRAPHS[-1].replace("(`validate_output` raises `invalid_source` trong", "(`validate_output` ném `invalid_source` trong")
end = [n for n, line in enumerate(L) if line == "## Kiểm lại"]
assert len(end) == 1 and L[end[0] - 1] == "" and L[end[0] - 2].startswith("Dòng 2 sau lượt 57"), end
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
