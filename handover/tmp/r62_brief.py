"""Run 62, step A: open the sheet of AD-55 in section 8 of the ledger before the work starts (the full PostgreSQL suite is run on a
clean committed tree, so the sheet is written and committed first). The sheet is moved to archive part E by r62.py.
Usage: r62_brief.py <repo> <W> [--write]"""
import json
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing  # noqa: E402

WRITE = "--write" in sys.argv[3:]
c = Closing(repo, W, not WRITE, "r62b")
AT = c.clock()["at"]
H = c.head()
assert H["head"] == "8de27a6" and H["backup"] == H["head"], H
FLOOR = c.rows[c._line("| Sàn test |")]
code = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", FLOOR)
assert code, FLOOR[:200]
c.fact(floor_at=code.group(1), floor_day=code.group(2), floor_code=code.group(3), floor=[int(code.group(k)) for k in (4, 5, 6, 7)])
pg = re.search(r"lượt (\d\d:\d\d) trên cây mã `([0-9a-f]{7,40})` \((\d+) đạt, (\d+) lỗi thuộc AD-44, (\d+) bỏ qua\)", FLOOR)
assert pg, FLOOR[:600]
day = re.search(r"^\| (\d{4})-(\d\d)-(\d\d), 15:53 đến", "\n".join(c.arows), flags=re.M)
assert day, "the journal row of the 15:53 full run"
M3 = json.loads((W / "evidence" / "M3" / "closing-facts.json").read_text(encoding="utf-8"))
F = c.fact(pg_at=pg.group(1), pg_code=pg.group(2), pg_passed=int(pg.group(3)), pg_failed=int(pg.group(4)), pg_skipped=int(pg.group(5)),
           pg_day="/".join((day.group(3), day.group(2), day.group(1))), tests_added=M3["criterion5"]["tests_added"], commits_app=M3["git"]["commits_app"],
           opened_run=61, run=62, rank=4, zero=0, names=("AMC_TEST_PG=1", "AD-55a"))
assert (F["pg_passed"], F["pg_failed"], F["pg_skipped"], F["commits_app"]) == (944, 3, 2, 1) and F["tests_added"] > 0, F
SHEET = [
    "### AD-55 · Chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên cây sau M3",
    "",
    f"Phiếu mở lúc {AT} ngày 13/12/2026, trước khi chạy. Khóa lượt lấy với mã `AD-55`.",
    "",
    f"Ưu tiên bậc {F['rank']}: số đo của bộ đầy đủ đã cũ nên ảnh hưởng nhiều hạng mục; mở ở lượt {F['opened_run']} khi chốt M3. Rủi ro: giữ khóa quá hai giờ; vết lỗi dài in giá trị của fixture; lỗi mới bị gộp vào ba lỗi đã biết của AD-44.",
    "",
    "| Trường | Nội dung |",
    "|---|---|",
    "| 1. Task ID | AD-55. Không mở hạng mục AD khác cho việc chạy lại; lỗi mới sinh ra hạng mục riêng. |",
    f"| 2. Background | Bộ đầy đủ có nhánh PostgreSQL lần cuối chạy ở lượt {F['pg_at']} ngày {F['pg_day']} trên cây `{F['pg_code']}`: {F['pg_passed']} đạt, {F['pg_failed']} lỗi thuộc AD-44, {F['pg_skipped']} bỏ qua. Từ trước M3 tới HEAD số hàm phép thử trong `tests/` thêm {F['tests_added']} (gồm cả phép thử của hạng mục khác) và có {F['commits_app']} commit đổi tệp dưới `app/` (`8b83601`, kèm tệp khóa runtime); các phép thử chỉ có nhánh lab đến nay chạy riêng từng tệp. Số đo cũ chưa phản ánh cây hiện có. |",
    "| 3. Business objective | Chủ dự án và người tiếp quản có số đo hiện tại của toàn bộ phép thử trên hai nhánh cơ sở dữ liệu của cây sau M3; lỗi chỉ hiện trên PostgreSQL được biết và có hạng mục thay vì nằm vài lượt. |",
    "| 4. Canonical references | Mục 2 và mục 5 của sổ (lệnh nạp môi trường lab, chạy bộ mặc định); mục 0 dòng «Sàn test»; mục 12 dòng «Kiểm thử»; lưu trữ phần D; `docs/AMC-TEST-SKIP-INVENTORY.md`; `docs/AMC-AUTO-DEV-LESSONS.md`. |",
    f"| 5. Current baseline commit | `main` tại `{H['head']}` (commit ghi sổ của lượt {F['opened_run']}); sàn gần nhất đo trên cây `{code.group(3)}`. |",
    "| 6. Scope | (1) mở phiếu rồi commit; (2) chạy toàn bộ bộ mặc định với `AMC_TEST_PG=1` trên lược đồ 27 của lab, trên cây sạch đã commit, một lần, giữ log; (3) ghi số đạt, lỗi, bỏ qua, xfail, thời gian và commit đo vào mục 0, dòng «Kiểm thử» và lưu trữ phần D; (4) xếp mỗi lỗi: ba lỗi đã biết của AD-44 nêu nguyên nhân, lỗi khác ghi ở mục 11 kèm mức độ và mở hạng mục khi cần; (5) bằng chứng ở `$W/evidence/AD-55/`. |",
    "| 7. Non-scope | Không đổi mã dưới `app/`, `migrations/`, `catalog/`; không sửa phép thử trong lượt này; không gọi mô hình; không chạy hành trình `browser_*.py` (AD-38); không đối chiếu `tests/check_*` (AD-41). |",
    "| 8. Functional requirements | Mỗi số lấy bằng script từ dòng tổng kết của pytest; mỗi lỗi được xếp theo phép thử và nguyên nhân; không chạy lại để lấy xanh. |",
    "| 9. Technical constraints | Nạp tệp môi trường của lab trong ngoặc đơn rồi `export AMC_TEST_PG=1 PYTHONPATH=.`; không in ENVFILE; dùng `--tb=short` để vết lỗi không in giá trị của fixture; chạy ở chế độ nền và giữ khóa dưới hai giờ; token của khóa không ghi. |",
    "| 10. Acceptance criteria | Số đo của bộ đầy đủ ghi ở mục 0 và phần D kèm commit, thời gian và bằng chứng; ba lỗi của AD-44 nêu kèm nguyên nhân; mọi lỗi khác có hạng mục ở mục 7 hoặc dòng ở mục 11 kèm mức độ. |",
    "| 11. Test requirements | Không có phép thử mới. Chính lượt này là lần đo: bộ mặc định có nhánh PostgreSQL đầy đủ, một lần, trên cây đã commit. |",
    "| 12. Security requirements | Dữ liệu thử tổng hợp của lab; không in ENVFILE, DSN, token; log lỗi dùng `--tb=short`; không ghi bí mật vào sổ, tài liệu hay commit. |",
    "| 13. Documentation requirements | Mục 0 (dòng mới «Bộ đầy đủ có PostgreSQL»; dòng «Sàn test» nếu số bỏ qua đổi), mục 7 (AD-55), mục 11 và mục 12 khi có lỗi mới; lưu trữ phần A (dòng lượt), phần D (dòng số đo). |",
    "| 14. Required evidence | `$W/evidence/AD-55/` (dòng tổng kết đã lọc, phân loại lỗi, danh sách phép thử chậm nhất); `$W/logs/AD-55a-*`; script `$W/tmp/r62.py`. |",
    "| 15. Stop, rollback, handoff | Hết thời gian mà bộ còn chạy thì giữ trạng thái nhất quán: ghi «đang chạy» ở mục 0, để IN_PROGRESS và bàn giao lượt kế đọc log. Hoàn nguyên bằng `git checkout`. Bàn giao cho AD-06. |",
    "",
]
assert all(line.startswith("|") is False or line.endswith("|") for line in SHEET)
assert not any(line.startswith("### AD-55 ·") for line in c.rows), "a sheet of AD-55 already exists"
c.before("## 9. Milestone hiện tại và tiêu chí", SHEET)
start = c._line("### AD-55 ·")
assert c.rows[start - 1] == "" and c.rows[start + len(SHEET) - 1] == "" and c.rows[start + len(SHEET)].startswith("## 9."), (c.rows[start - 1][:30], c.rows[start + len(SHEET)][:30])
print(c.write())
