"""Run 60, the matrix: two table rows (row 7 on the registry-bound path; the reverse direction of row 2) and three paragraphs at the
end of the section «Dòng thêm bởi AD-05». Every number comes from the test logs, the probe logs and traces, or is read from the files.
Usage: r60_matrix.py <repo> <commit of the row 7 test> <commit of the reverse test> <W> [--write]"""
import re
import sys
from pathlib import Path

repo, code, code2, W = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
WRITE = "--write" in sys.argv
RUN = 60
PREFIX = "AD-05ao"
LOGS = W / "logs"


def read(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


def summary(name):
    line = [line for line in read(name).splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", line)}
    return {"seconds": float(re.search(r"in ([\d.]+)s", line).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    return f"{value:.2f}".replace(".", ",")


reg_sqlite, reg_lab = summary(f"{PREFIX}-sqlite.log"), summary(f"{PREFIX}-lab.log")
rev_sqlite, rev_lab = summary(f"{PREFIX}-clarification-sqlite.log"), summary(f"{PREFIX}-clarification-lab.log")
assert (reg_sqlite["passed"], reg_sqlite["skipped"], reg_sqlite["failed"], reg_lab["passed"], rev_sqlite["passed"], rev_sqlite["skipped"], rev_lab["passed"]) == (5, 11, 0, 16, 1, 1, 2), (reg_sqlite, reg_lab, rev_sqlite, rev_lab)
assert "All checks passed!" in read(f"{PREFIX}-ruff.log")
RED = {"tools": ("('.tools[0].type', 'str')", "module app.registry_adapters.node_request"),
       "system": ("('.knowledge.sources.S1.excerpt'", "module app.registry_adapters.node_request"),
       "regression": ("assert ('ok' == 'invalid_contract_output'", "module app.workforce_gateway.validate_output")}
seconds = {}
for case, (red, swapped) in RED.items():
    log, trace = read(f"{PREFIX}-probe-{case}.log"), (W / "tmp" / f"{PREFIX}-probe-trace-{case}.txt").read_text(encoding="utf-8")
    assert "1 failed" in log and trace.startswith("RED\nswapped: " + swapped) and red in trace, (case, trace[:200])
    seconds[case] = summary(f"{PREFIX}-probe-{case}.log")["seconds"]
system_log = read(f"{PREFIX}-probe-system.log")
assert re.search(r"^E\s+''$", system_log, re.M), "the set of differing paths did not contain a leaf outside the knowledge"  # pytest prints the extra path '' of the set comparison
GREEN = {"postgres": ("role-gate-lab", "404: missing:34 <- __init__:14 <- writer:208"),
         "sqlite": ("role-gate-sqlite", "404: require_tenant:98 <- __init__:64 <- store:184 <- approve_unit:284")}
for variant, (log, frame) in GREEN.items():
    trace = (W / "tmp" / f"{PREFIX}-probe-trace-role-gate-{variant}.txt").read_text(encoding="utf-8")
    assert trace.startswith("stayed green\nswapped: type Workspace.__init__") and frame in trace, (variant, trace[:300])
    seconds["gate_" + variant] = summary(f"{PREFIX}-probe-{log}.log")["seconds"]
assert "2 failed" in read(f"{PREFIX}-probe-role-gate-lab.log") and "1 failed, 1 skipped" in read(f"{PREFIX}-probe-role-gate-sqlite.log")
assert '"arguments": ["api"]' in (W / "tmp" / f"{PREFIX}-mutation-role-gate.json").read_text(encoding="utf-8")
assert '"arguments"' in (W / "tmp" / "probe_mutate.py").read_text(encoding="utf-8")
tries = len([p for p in LOGS.glob(f"{PREFIX}-lab-try*.log")])
assert tries == 2, tries
TEST_A = "tests/test_registry.py::test_instruction_in_a_research_page_stays_inside_the_source_on_a_registry_bound_run"
TEST_B = "tests/test_c3_clarification.py::test_the_other_clients_reviewer_cannot_approve_the_unit_correction"
for test in (TEST_A, TEST_B):
    path, name = test.split("::")
    assert f"def {name}(" in (repo / path).read_text(encoding="utf-8"), test
for case in ("tools", "system"):
    assert f'"test": "{TEST_A}"' in (W / "tmp" / f"{PREFIX}-mutation-{case}.json").read_text(encoding="utf-8"), case
assert f'"test": "{TEST_B}"' in (W / "tmp" / f"{PREFIX}-mutation-role-gate.json").read_text(encoding="utf-8")

path = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
raw = path.read_bytes()
assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n")
L = raw.decode("utf-8").split("\r\n")
anchor = [n for n, line in enumerate(L) if line.startswith("| 59 | `7b1010d` | 4 | `tests/test_registry.py::test_a_foreign_source_in_a_registry_bound_reply_is_refused` |")]
assert len(anchor) == 1, anchor
after = anchor[0] + 1
assert L[after] == "" and L[after + 1].startswith("Phép đối chứng của lượt 26"), (L[after][:40], L[after + 1][:40])
ROWS = [
    f"| {RUN} | `{code}` | 7 | `{TEST_A}` | bỏ qua (chỉ PostgreSQL) | đạt | Đường có registry binding (DAG): hai run giống hệt nhau, một với nguồn sạch, một với đoạn trích nguồn có lời dẫn của bên thứ ba; "
    "ba yêu cầu gửi cho mô hình (đạo diễn, nội dung, SEO) giống nhau từng lá về đường dẫn và kiểu, chữ chỉ khác ở `knowledge.sources.S1.excerpt` trong kiến thức đi kèm; "
    "cả hai run tới chờ QA, không tài sản nào được duyệt; vai trò, quyền duyệt và dòng chiến dịch của tenant không đổi |",
    f"| {RUN} | `{code2}` | 2 | `{TEST_B}` | đạt | đạt | Chiều ngược của duyệt đơn giá (`clarifications/approve`): người duyệt của khách kia trong cùng tenant, có quyền bình luận và quyết định, "
    "gửi quyết định hợp lệ của nhân viên lên đề xuất của khách này thì nhận 404, đề xuất vẫn là bản nháp; đối chứng: nhân viên gửi đúng quyết định đó thì được chấp nhận |",
]
PARAGRAPHS = [
    f"Kiểm đột biến ở lượt {RUN}, trong bộ nhớ, bằng công cụ dùng chung `$W/tmp/probe_mutate.py`: (a) dòng 7 trên đường có registry binding, thêm trường `tools` vào yêu cầu của chuyên viên khi đoạn trích nguồn chứa lời dẫn "
    f"(sửa `node_request` của `app/registry_adapters.py` ở dòng cuối): phép thử đỏ đúng dòng so từng lá ({d(seconds['tools'])} s: lá `.tools[0].type` xuất hiện ở run có lời dẫn); "
    f"(b) cùng hàm, chép đoạn trích có lời dẫn vào thông điệp hệ thống: phép thử đỏ đúng dòng «chỉ đổi ở đoạn trích nguồn» ({d(seconds['system'])} s). "
    "(c) chiều ngược của duyệt đơn giá: nới cổng vai nhân viên của workspace (hai dòng kề nhau trong `Workspace.__init__` của `app/business_workspace.py`: chỉ yêu cầu vai `viewer` khi ghi và cho `client_viewer` vào bộ vai được ghi) "
    f"thì phép thử vẫn xanh trên SQLite ({d(seconds['gate_sqlite'])} s) và trên PostgreSQL lab ({d(seconds['gate_postgres'])} s): 404 tới từ hàm dựng của `Store` (`require_tenant`) ở SQLite và từ câu tra `Client` của đường dẫn ở PostgreSQL, ghi «lớp khác giữ». "
    f"Hai tệp dưới `app/` không bị sửa. Công cụ mở rộng ở lượt này: khóa `arguments` cho fixture tham số hóa (`api`), mỗi biến thể chạy một lần; kiểm lại bằng mẫu của lượt 59 vẫn đỏ đúng dòng ({d(seconds['regression'])} s).",
    f"Vấp của lượt {RUN}: phép thử dòng 7 chạy trên lab {tries} lần trước khi đạt. Lần đầu hai danh sách lá rỗng nên phép so từng lá đạt một cách rỗng và chỉ vế `changed and` của phép thử cổ điển bắt được: "
    "`Lab.drain()` lần đầu của một lab mới không điều phối gì, vì hàm `eligible_routes` của lược đồ chỉ coi một tuyến là ứng viên khi worker của nó thăm dò (`take()`) trong vòng mười giây; phép thử nay thăm dò trước khi drain và khẳng định đã ghi đủ ba yêu cầu (`planner`, `content`, `seo`). "
    "Hai lần chạy tạm để tìm nguyên nhân (không thuộc repo); một lần phép thử tạm gãy vì psycopg không đọc được dấu thời gian `-infinity`. "
    f"Phép thử dòng 7 chỉ có nhánh PostgreSQL lab (fixture `pool`, mô hình giả): trên SQLite cả tệp {reg_sqlite['skipped']} phép thử bỏ qua, trên lab cả tệp {reg_lab['passed']} đạt ({d(reg_lab['seconds'])} s); "
    f"phép thử chiều ngược dùng fixture `api`: SQLite {rev_sqlite['passed']} đạt, {rev_sqlite['skipped']} bỏ qua ({d(rev_sqlite['seconds'])} s), trên lab {rev_lab['passed']} đạt ({d(rev_lab['seconds'])} s). "
    "Đột biến (c) chạy lại hai lần vì lỗi ở phía người viết: chuỗi `old` thụt lề tám dấu cách trong khi sau `dedent` còn bốn, rồi công cụ chưa nhận fixture `api` tham số hóa.",
    f"Dòng 7 và dòng 2 sau lượt {RUN}: dòng 7 «có» cho đường workforce cổ điển (lượt 28) và cho đường có registry binding (lượt {RUN}); dòng 2 có phép thử cho cả hai chiều của duyệt đơn giá (người duyệt của chính khách đó từ lượt 57, người duyệt của khách kia từ lượt {RUN}) "
    "và cho các đường duyệt khác từ các lượt trước. Sau lượt này chín dòng thiếu của ma trận đều có phép thử hoặc lý do: dòng 5 chờ bộ nhận webhook đầu tiên, trường hợp tenant tạm ngưng của dòng 6 chờ AD-52. "
    "Chưa đo: ở PostgreSQL câu tra `Client` không thấy khách kia, nhiều khả năng do chính sách dòng (RLS); lượt này chưa đối chiếu `pg_policies`.",
]
end = [n for n, line in enumerate(L) if line == "## Kiểm lại"]
assert len(end) == 1 and L[end[0] - 1] == "" and L[end[0] - 2].startswith("Dòng 4 sau lượt 59"), end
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
