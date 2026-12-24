"""Run 61, step A: open the closing sheet of milestone M3 in section 8 of the ledger, before the closing work starts (the rule is
«lập phiếu trước khi làm»). The sheet is moved to archive part E by r61.py.
Usage: r61_brief.py <repo> <W> [--dry]"""
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing  # noqa: E402

DRY = "--dry" in sys.argv[3:]
c = Closing(repo, W, DRY, "r61b")
AT = c.clock()["at"]
HEAD = c.head()["head"]
assert HEAD == "e0f0b61" and c.head()["backup"] == HEAD, c.head()
FLOOR = c.rows[c._line("| Sàn test |")]
code = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", FLOOR)
assert code, FLOOR[:200]
c.fact(floor_at=code.group(1), floor_day=code.group(2), floor_code=code.group(3), floor=[int(code.group(k)) for k in (4, 5, 6, 7)])
ad04 = c.fact(ad04=("00:22", "12/12/2026"), review=7, limit_runs=3, first_run=59, last_run=60, this_run=61, rank=4, names=("PRODUCT_SPEC_V1", "AD-05ap"))
SHEET = [
    "### M3 · Chốt milestone M3: báo cáo tám câu, đối chiếu điều lệ",
    "",
    f"Lập phiếu lúc {AT} ngày 13/12/2026, trước khi làm. Khóa lượt lấy với mã `AD-05` (AD-05 đóng trong cùng lượt).",
    "",
    "Ưu tiên bậc 4, đóng milestone theo mục 9 và theo quyết định của review quản trị lần thứ 7. Rủi ro: trả lời câu hỏi bằng nhận xét thay vì bằng chứng; đọc «đóng» thành «đã nghiệm thu»; ghi việc còn thiếu chung chung thay vì thành hạng mục có mã.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    "| 1. Task ID | M3 (đóng milestone) và AD-05 (đóng hạng mục). Không mở hạng mục AD mới cho việc đóng. |",
    f"| 2. Background | AD-04 đóng ở mức L2 ở lượt {ad04['ad04'][0]} ngày {ad04['ad04'][1]}. Sau lượt {ad04['last_run']} mọi dòng thiếu của ma trận có phép thử hoặc lý do; review lần thứ {ad04['review']} quyết định AD-05 chấm dứt trong tối đa {ad04['limit_runs']} lượt kể cả báo cáo đóng M3 (lượt {ad04['first_run']} đến lượt {ad04['this_run']}). |",
    "| 3. Business objective | Chủ dự án đọc được một báo cáo chỉ bằng bằng chứng: tám dạng tấn công hoặc sự cố bắt buộc nào đã được bộ phép thử giữ chân, dòng nào chưa và vì sao; backlog phản ánh đúng khoảng trống so với điều lệ. |",
    "| 4. Canonical references | Mục 4 và mục 9 của sổ (hai đoạn «Khi đóng một milestone» và «Báo cáo khi đóng milestone»); `docs/SECURITY_AND_GA_BLOCKERS.md`; `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`; `docs/AMC-MASTER-INSTRUCTIONS.md`; `docs/PRODUCT_SPEC_V1.md`; `docs/AMC-WORK-BREAKDOWN.md`; `catalog/agent_roles.json`; `catalog/workflows.json`; lưu trữ phần A và phần E. |",
    f"| 5. Current baseline commit | `main` tại `{HEAD}` (commit ghi sổ của lượt 60; sàn gần nhất đo trên cây `{c.fact(code3=code.group(3))['code3']}`). |",
    "| 6. Scope | (1) đối chiếu năm tiêu chí của M3 với bằng chứng; (2) đối chiếu điều lệ bằng cách đếm trong repo và đọc các phần liên quan, ghi việc còn thiếu thành hạng mục mới ở mục 7; (3) báo cáo tám câu ở lưu trữ phần A; (4) chuyển phiếu AD-05 sang lưu trữ phần E, đánh DONE kèm thách thức phản biện và mức L; (5) ghi dòng chốt M3 ở mục 9 và cập nhật mục 0, 7, 11, 12 và `docs/AMC-ROADMAP.md`. |",
    "| 7. Non-scope | Không đổi mã dưới `app/`, `migrations/`, `catalog/`; không chạy lại bộ mặc định vì không đổi mã; không gọi mô hình; không tự nghiệm thu; không đổi bộ đếm nghiệm thu; không mở bốn module của giai đoạn kế tiếp (AD-06 đến AD-09); không sửa tiêu chí nghiệm thu. |",
    "| 8. Functional requirements | Mỗi câu trả lời nêu nguồn (tệp, log, commit, script) hoặc ghi «chưa đo»; mọi số lấy bằng script; hạng mục mới có mã, người nhận, tín hiệu xong, lý do. |",
    "| 9. Technical constraints | Chỉ đọc và ghi tài liệu. Token của khóa không ghi vào sổ. Ngân sách mô hình: 0 lượt gọi. Chính sách dòng của lab đọc bằng một truy vấn chỉ đọc. |",
    "| 10. Acceptance criteria | M3: đạt theo năm tiêu chí ở mục 9, báo cáo tám câu ở lưu trữ phần A, việc còn thiếu có hạng mục. AD-05: DONE ở mức L3 trong lab, phiếu ở lưu trữ phần E. |",
    f"| 11. Test requirements | Không có phép thử mới. Bộ mặc định không chạy lại vì không đổi mã; số đo gần nhất là sàn ở mục 0 (lượt {c.fact(at=code.group(1))['at']} ngày {c.fact(day=code.group(2))['day']}, cây `{code.group(3)}`: {code.group(4)} thu thập, {code.group(5)} đạt, {code.group(6)} bỏ qua, 0 lỗi, {code.group(7)} subtest đạt). |",
    "| 12. Security requirements | Không in ENVFILE, DSN, token; chứng cứ trong repo chỉ có tên chính sách, số đếm và mã commit. |",
    "| 13. Documentation requirements | Lưu trữ phần A (báo cáo và dòng lượt), phần B (quyết định cách đọc M3 và hạng mục mới), phần E (phiếu M3 và phiếu AD-05); mục 0, 7, 8, 9, 11, 12 của sổ; một dòng mốc ở `docs/AMC-ROADMAP.md`. |",
    "| 14. Required evidence | `$W/evidence/M3/` (`charter-count.json`, `clients-policies.json`, `closing-facts.json`); `$W/logs/AD-05ap-*`; script `$W/tmp/r61.py`. |",
    "| 15. Stop, rollback, handoff | Dừng khi thiếu bằng chứng cho một tiêu chí: không đóng, ghi lý do ở mục 9 và mục 11. Hoàn nguyên bằng `git checkout`. Bàn giao cho AD-55, rồi AD-06. |",
]
assert all(line.startswith("|") is False or line.endswith("|") for line in SHEET)
c.add_brief(SHEET)
assert c._line("### M3 · Chốt milestone M3") < c._line("## 9. Milestone hiện tại và tiêu chí")
print(c.write())
