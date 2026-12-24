"""Run 55, the matrix: two table rows (row 3: the three `distribution.*` fields of the storyboard-edition route; the `visit_id` of the
Landing form with an unknown id) and three paragraphs at the end of the section «Dòng thêm bởi AD-05». Every number comes from the test
logs, the mutation logs and trace, or the blocker row of the ledger.
Usage: r55_matrix.py <repo> <commit> [--write]"""
import json
import re
import sys
from pathlib import Path

repo, code = Path(sys.argv[1]), sys.argv[2]
WRITE = "--write" in sys.argv
RUN = 55
W = Path(__file__).resolve().parent.parent
LOGS = W / "logs"


def summary(name):
    text = (LOGS / name).read_text(encoding="utf-8", errors="replace")
    line = [line for line in text.splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", line)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped|errors?)", line)}
    return {"seconds": float(re.search(r"in ([\d.]+)s", line).group(1)), "passed": 0, "failed": 0, "skipped": 0, **counts}


def d(value):
    return f"{value:.2f}".replace(".", ",")


lab, sqlite = summary("AD-05aj-lab.log"), summary("AD-05aj-sqlite.log")
first, second, third = summary("AD-05aj-lab-try1.log"), summary("AD-05aj-lab-try2.log"), summary("AD-05aj-lab-try3.log")
file_mut = summary("AD-05aj-mutation-storyboard-check.log")
probe, probe1, probe2 = (summary(name) for name in ("AD-05aj-mutation-storyboard-memory-3.log", "AD-05aj-mutation-storyboard-memory.log", "AD-05aj-mutation-storyboard-memory-2.log"))
assert (lab["passed"], sqlite["passed"], sqlite["skipped"], first["failed"], second["failed"], third["passed"]) == (3, 0, 3, 1, 1, 1), (lab, sqlite, first, second, third)
assert (file_mut["failed"], probe["failed"], probe1["failed"], probe1["passed"], probe2["failed"]) == (1, 1, 1, 1, 1), (file_mut, probe, probe1, probe2)
RED = "assert [412, 404, 404, 404, 404, 404] == [404, 404, 404, 404, 404, 404]"
for name, needle in (("AD-05aj-mutation-storyboard-check.out", "reverted: True"),
                     ("AD-05aj-mutation-storyboard-check.log", "Storyboard release differs from the installed capability"),
                     ("AD-05aj-mutation-storyboard-memory-3.log", RED), ("AD-05aj-mutation-storyboard-memory-3.log", "Distribution does not cite the baseline revision under review"),
                     ("AD-05aj-mutation-storyboard-memory-2.log", "object has no attribute 'value'"), ("AD-05aj-mutation-storyboard-memory.log", "1 failed, 1 passed")):
    assert needle in (LOGS / name).read_text(encoding="utf-8", errors="replace"), (name, needle)
trace = (W / "tmp" / "r55-probe-trace-3.txt").read_text(encoding="utf-8")
assert RED in trace and "At index 0 diff: 412 != 404" in trace, trace[:300]
TEST = "tests/test_storyboard_distribution.py::test_storyboard_edition_names_only_its_own_distribution"
assert f"def {TEST.split('::')[1]}(" in (repo / TEST.split("::")[0]).read_text(encoding="utf-8")
path = repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
raw = path.read_bytes()
assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n")
L = raw.decode("utf-8").split("\r\n")
anchor = [n for n, line in enumerate(L) if line.startswith("| 54 | `05dc4a7` (đọc tại) | 3 | chưa có phép thử âm")]
assert len(anchor) == 1, anchor
after = anchor[0] + 1
assert L[after] == "" and L[after + 1].startswith("Phép đối chứng của lượt 26"), (L[after][:40], L[after + 1][:40])
# The counts of row 3 after this run: the blocker row of the ledger plus what this run compared with a test.
ledger_rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
blocker = [line for line in ledger_rows if line.startswith("| Chín dòng thiếu của ma trận")]
assert len(blocker) == 1
m = re.search(r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker[0])
unchecked = int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker[0]).group(1))
tested, all_routes, reason = map(int, m.groups())
old_unswept = all_routes - tested - reason - 1
reconciled = json.loads((W / "evidence" / "AD-05" / "row3-studio-reconciliation.json").read_text(encoding="utf-8"))
opened = [o for o in reconciled["operations"] if o["status"] == "open"]
left = [o for o in opened if not all(field.startswith("distribution.") for field in o["open_fields"])]
assert len(opened) == 2 and len(left) == 1 and left[0]["open_fields"] == ["visit_id"], [o["open_fields"] for o in opened]
new_tested, new_unswept, new_unchecked = tested + 1, old_unswept - 1, sum(len(o["open_fields"]) for o in left)
assert (tested, all_routes, reason, old_unswept, unchecked, new_tested, new_unswept, new_unchecked) == (31, 39, 5, 2, 4, 32, 1, 1), (tested, all_routes, reason, old_unswept, unchecked)
ROWS = [
    f"| {RUN} | `{code}` | 3 | `{TEST}` | bỏ qua (chỉ PostgreSQL) | đạt | "
    "Ba trường `distribution.distribution_id`, `distribution.landing_did`, `distribution.landing_pid` của route sửa storyboard (`workforce/runs/<rid>/storyboard-edition`): "
    "storyboard của khách kia trong cùng tenant (cùng chủ agency) gửi Landing và phân phối của run này thì nhận 404; storyboard của chính run gửi mã tài liệu của scope khác, hoặc mã gói Landing, "
    "mã phân phối không tồn tại (đúng dạng mã thật) thì nhận 404; người của tenant khác và người của khách kia gửi khối đúng của run này thì nhận 404; "
    "đối chứng: khối của chính run vẫn được chấp nhận với số revision đúng trước mọi lần từ chối, nên không lần từ chối nào ghi vết |",
    f"| {RUN} | `{code}` | 3 | cùng phép thử (một phần) | bỏ qua (chỉ PostgreSQL) | đạt | "
    "Gửi biểu mẫu Landing của phân phối (`…/studio/production/<pid>/submissions`) với `visit_id` không tồn tại: nhận 409, không ghi. "
    "Còn thiếu: chưa gửi `visit_id` thật của một gói Landing của khách khác hoặc của tenant khác |",
]
PARAGRAPHS = [
    f"Kiểm đột biến trên lab ở lượt {RUN}. Đột biến bằng tệp (`app/workforce.py`: bỏ lệnh 404 khi phân phối không thuộc storyboard của route) không dùng được: phép thử đỏ sai chỗ sau {d(file_mut['seconds'])} s "
    "(«Storyboard release differs from the installed capability»), vì mọi thay đổi dưới `app/` đổi fingerprint runtime và fixture `pool` gãy trước yêu cầu đầu tiên; tệp đã hoàn nguyên, cây về trạng thái cũ. "
    f"Đột biến trong bộ nhớ (thăm dò `$W/tmp/r55_probe_mutation.py`: thay hàm mà route gọi, không đổi tệp; ba lần chạy, hai lần đầu lỗi của thăm dò) thì phép thử đỏ đúng ở dòng khẳng định từ chối ({d(probe['seconds'])} s): "
    "`[412, 404, 404, 404, 404, 404]` thay cho sáu 404; trường «storyboard của khách kia» nhận 412 «Distribution does not cite the baseline revision under review», tức lớp kế tiếp vẫn từ chối và không gì được ghi, "
    f"năm trường kia vẫn 404. Lần chạy đầu của thăm dò cũng thu thập chính phép thử trong tiến trình thăm dò: 1 đạt và 1 lỗi của thăm dò ({d(probe1['seconds'])} s). Hai lần chạy đầu của phép thử trên lab đỏ vì gửi mã không tồn tại sai dạng "
    f"(422 của phép duyệt thân yêu cầu; lần thứ hai chạy trước khi bản sửa được áp dụng), lần thứ ba đạt ({d(third['seconds'])} s).",
    f"Phạm vi và giới hạn của lượt {RUN}: route sửa storyboard đo với khối của một run thật của khách kia trong cùng tenant (cùng chủ agency), mã tài liệu thật của scope khác, và hai mã không tồn tại đúng dạng; "
    "chưa đo khối của tenant khác, vì fixture chưa có Landing và phân phối nào ở tenant khác. `visit_id` của route gửi biểu mẫu Landing mới đo với mã không tồn tại (409); theo mã, phiên được tra trong sự kiện của campaign "
    "(`operations.entries(store, run.campaign_id)` trong `intake` của `app/production_studios.py`), nên mã thật của campaign khác chưa được gửi. Phép thử chỉ có nhánh PostgreSQL lab (hành trình cần lab); "
    f"trên SQLite cả tệp bỏ qua ({sqlite['skipped']} phép thử), trên lab cả tệp {lab['passed']} đạt ({d(lab['seconds'])} s). Phép thử có sẵn `test_connected_distribution` không đổi hành vi: hàm dựng thế giới nhận thêm tham số `handles` tuỳ chọn.",
    f"Dòng 3 sau lượt {RUN}: {all_routes} thao tác nhận mã từ thân: {new_tested} có phép thử (thêm route sửa storyboard), {reason} đóng bằng lý do, 1 không áp dụng, "
    f"{new_unswept} chưa có phép thử âm đủ cho trường mã trong thân (gửi biểu mẫu Landing: `visit_id` mới đo với mã không tồn tại, chưa đo với bản ghi thật của scope khác); "
    f"{new_unchecked} trường chưa từng đối chiếu với phép thử bằng bản ghi thật của scope khác (`visit_id`).",
]
end = [n for n, line in enumerate(L) if line == "## Kiểm lại"]
assert len(end) == 1 and L[end[0] - 1] == "" and L[end[0] - 2].startswith("Dòng 3 sau lượt 54"), end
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
