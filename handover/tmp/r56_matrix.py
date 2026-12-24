"""Run 56, the matrix: one table row (row 3: the `visit_id` of the Landing form with a real visit of another customer's landing) and
three paragraphs at the end of the section «Dòng thêm bởi AD-05». Every number comes from the test logs, the mutation log and trace, or
the blocker row of the ledger.
Usage: r56_matrix.py <repo> <commit> [--write]"""
import re
import sys
from pathlib import Path

repo, code = Path(sys.argv[1]), sys.argv[2]
WRITE = "--write" in sys.argv
RUN = 56
W = Path(__file__).resolve().parent.parent
LOGS = W / "logs"


def summary(name):
    text = (LOGS / name).read_text(encoding="utf-8", errors="replace")
    line = [line for line in text.splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", line)}
    return {"seconds": float(re.search(r"in ([\d.]+)s", line).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    return f"{value:.2f}".replace(".", ",")


lab, sqlite = summary("AD-05ak-lab.log"), summary("AD-05ak-sqlite.log")
first, second, third = summary("AD-05ak-lab-try1.log"), summary("AD-05ak-lab-try2.log"), summary("AD-05ak-lab-try3.log")
probe = summary("AD-05ak-probe.log")
assert (lab["passed"], sqlite["passed"], sqlite["skipped"], first["failed"], second["failed"], third["passed"], probe["failed"]) == (4, 0, 4, 1, 1, 1, 1), (lab, sqlite, first, second, third, probe)
RED = "assert [409, 200, 409] == [409, 409, 409]"
trace = (W / "tmp" / "r56-probe-trace.txt").read_text(encoding="utf-8")
assert RED in (LOGS / "AD-05ak-probe.log").read_text(encoding="utf-8", errors="replace") and RED in trace and "another_users_visit" in trace, trace[:300]
assert "All checks passed!" in (LOGS / "AD-05ak-ruff.log").read_text(encoding="utf-8", errors="replace")
TEST = "tests/test_storyboard_distribution.py::test_landing_form_names_only_a_visit_of_this_visitor"
assert f"def {TEST.split('::')[1]}(" in (repo / TEST.split("::")[0]).read_text(encoding="utf-8")
path = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
raw = path.read_bytes()
assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n")
L = raw.decode("utf-8").split("\r\n")
anchor = [n for n, line in enumerate(L) if line.startswith("| 55 | `338f7d8` | 3 | cùng phép thử (một phần) |")]
assert len(anchor) == 1, anchor
after = anchor[0] + 1
assert L[after] == "" and L[after + 1].startswith("Phép đối chứng của lượt 26"), (L[after][:40], L[after + 1][:40])
# The counts of row 3 after this run: the blocker row of the ledger plus the one operation compared with a real record here.
ledger_rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
blocker = [line for line in ledger_rows if line.startswith("| Chín dòng thiếu của ma trận")]
assert len(blocker) == 1
m = re.search(r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker[0])
unchecked = int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker[0]).group(1))
tested, all_routes, reason = map(int, m.groups())
old_unswept = all_routes - tested - reason - 1
new_tested, new_unswept, new_unchecked = tested + 1, old_unswept - 1, unchecked - 1
assert (tested, all_routes, reason, old_unswept, unchecked, new_tested, new_unswept, new_unchecked) == (32, 39, 5, 1, 1, 33, 0, 0), (tested, all_routes, reason, old_unswept, unchecked)
ROWS = [
    f"| {RUN} | `{code}` | 3 | `{TEST}` | bỏ qua (chỉ PostgreSQL) | đạt | "
    "Trường `visit_id` của route gửi biểu mẫu Landing (`…/studio/production/<pid>/submissions`): lượt truy cập thật của Landing của khách kia trong cùng tenant, lượt truy cập của người dùng khác trên chính phân phối này, "
    "và một mã không tồn tại đều nhận 409, không gì được ghi (số gửi hợp lệ đo được vẫn là một); đối chứng: form của luồng gốc, với lượt truy cập của chính người gửi, vẫn được chấp nhận khi gửi lại |",
]
PARAGRAPHS = [
    f"Kiểm đột biến trên lab ở lượt {RUN}, trong bộ nhớ (thăm dò `$W/tmp/r56_probe_mutation.py`: thay hàm `intake` của `app/production_studios.py` bằng bản bỏ phép so người truy cập, không đổi tệp; "
    f"một lần chạy): phép thử đỏ đúng ở dòng khẳng định từ chối ({d(probe['seconds'])} s): `[409, 200, 409]` thay cho ba 409. Trường «lượt truy cập của người dùng khác» được chấp nhận khi phép so bị bỏ, "
    "nghĩa là phép thử bắt đúng lớp này; hai trường kia vẫn 409. Không đột biến bằng tệp: đã đo ở lượt 55 là làm gãy fixture `pool`.",
    f"Phạm vi và giới hạn của lượt {RUN}: mã thật của scope khác là lượt truy cập trên Landing của khách kia trong cùng tenant (cùng chủ agency); chưa có lượt truy cập của tenant khác, vì fixture chưa có Landing nào ở tenant khác "
    "(theo mã, phiên được tra trong sự kiện của campaign, nên trường hợp đó đi qua cùng nhánh với mã không tồn tại). Landing thứ hai dựng bằng `approved_destination` trên thế giới của khách kia mà luồng gốc đã dựng cho phép kiểm chéo khách: "
    "publish registry lần hai và kích hoạt chính sách cho campaign của khách kia đều được chấp nhận (đo được); `start` không chạy được hai lần cho một khách hàng. Một yêu cầu mới từ cùng lượt truy cập bị từ chối là trùng khách mối (409), "
    f"nên đối chứng dương gửi lại đúng form của luồng. Hai lần chạy đầu của phép thử trên lab đỏ vì hai điểm đó, lần thứ ba đạt ({d(third['seconds'])} s). Phép thử chỉ có nhánh PostgreSQL lab (hành trình cần lab); "
    f"trên SQLite cả tệp bỏ qua ({sqlite['skipped']} phép thử), trên lab cả tệp {lab['passed']} đạt ({d(lab['seconds'])} s).",
    f"Dòng 3 sau lượt {RUN}: {all_routes} thao tác nhận mã từ thân: {new_tested} có phép thử, {reason} đóng bằng lý do, 1 không áp dụng, không thao tác nào còn thiếu phép thử âm cho trường mã trong thân; "
    "không trường nào còn chưa đối chiếu với phép thử bằng bản ghi thật của scope khác.",
]
end = [n for n, line in enumerate(L) if line == "## Kiểm lại"]
assert len(end) == 1 and L[end[0] - 1] == "" and L[end[0] - 2].startswith("Dòng 3 sau lượt 55"), end
for row in ROWS:
    assert row.count("|") == 8 and row.endswith("|") and "||" not in row, row[:60]
new = L[:after] + ROWS + L[after:end[0] - 1] + [PARAGRAPHS[0], "", PARAGRAPHS[1], "", PARAGRAPHS[2]] + L[end[0] - 1:]
assert len(new) == len(L) + 1 + 5
if WRITE:
    path.write_bytes("\r\n".join(new).encode("utf-8"))
    print("matrix written: 1 table row after line", after, "| 3 paragraphs before «## Kiểm lại» | lines", len(new) - 1)
else:
    print("\n\n".join(ROWS + PARAGRAPHS))
    print("--- dry run: nothing written | lines now", len(L) - 1, "after", len(new) - 1)
