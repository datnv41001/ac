"""Record the seventh scheduled run in the ledger and the archive: the full PostgreSQL run exposed a regression of migration 027,
fixed in the same run (AD-43); three historical-code tests stay red (AD-44); M1 is not closed.

Usage: m1_docs.py <W> <AT> [--dry] [--logs <stub dir>]
Run after the code commit (HEAD = code commit, HEAD~1 = f9edeb2) and only when the working tree holds the ledger alone.
"""

import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path

W, AT = Path(sys.argv[1]), sys.argv[2]
DRY = "--dry" in sys.argv[3:]
LOGS = Path(sys.argv[sys.argv.index("--logs") + 1]) if "--logs" in sys.argv[3:] else W / "logs"
REPO = W / "main"
WORDS = {4: "bốn", 5: "năm", 6: "sáu", 7: "bảy", 8: "tám", 9: "chín", 10: "mười"}
BEFORE = "f9edeb25"
PRODUCTIVE = 7
CODE_FILES = sorted(["migrations/027_review_plan_context.sql", "migrations/registry-runtime.lock.json", "tests/test_review_lifecycle.py"])
HISTORICAL = sorted([
    "tests/test_business_authority_paths.py::test_compatible_business_writers_share_authority_and_revision[postgres]",
    "tests/test_production_studios.py::test_predecessor_can_still_serve_approved_v1",
    "tests/test_production_studios.py::test_restricted_production[False]",
])
NEW_TEST = "tests/test_review_lifecycle.py::test_shared_record_without_plan_block_passes_the_plan_policy"
REASON = ("Accept JSON null as no plan block in review_plan_context: the ORM binds None as JSON null and the minus operator "
          "raised on that scalar, so sharing a document without a commission returned 500")


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True, encoding="utf-8").stdout


def log(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


def stamp(path):
    return datetime.fromtimestamp(path.stat().st_mtime).strftime("%H:%M")


def num(value):
    return f"{int(value):,}".replace(",", " ")


def seconds(value):
    return value.replace(".", ",")


def load(name):
    with open(REPO / name, newline="") as handle:
        return handle.read()


def save(name, text):
    for line in text.split("\n"):
        assert not line.startswith("|") or line.rstrip("\r").endswith("|"), line[:80]
        assert DRY or "@@" not in line, line[:80]
    if not DRY:
        with open(REPO / name, "w", newline="") as handle:
            handle.write(text)


def eol_of(text):
    return "\r\n" if "\r\n" in text else "\n"


def row_index(rows, prefix):
    found = [i for i, line in enumerate(rows) if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def replace_row(rows, prefix, new):
    rows[row_index(rows, prefix)] = new


def cells_of(line):
    return line.rstrip("\r").strip().strip("|").split("|")


def edit_cells(rows, prefix, count, **changes):
    i = row_index(rows, prefix)
    cells = cells_of(rows[i])
    assert len(cells) == count, (prefix, len(cells))
    for key, value in changes.items():
        cells[int(key[1:]) - 1] = f" {value} "  # keys are 1-based cell numbers
    rows[i] = "|" + "|".join(cells) + "|"


def summary_of(text):
    line = next(candidate.strip().strip("= ").strip() for candidate in reversed(text.split("\n"))
                if re.search(r"\d+ passed|\d+ failed", candidate) and re.search(r" in [\d.]+s", candidate))
    return line, re.search(r" in ([\d.]+)s", line).group(1)


def count(summary, word):
    found = re.search(rf"(\d+) {word}", summary)
    return int(found.group(1)) if found else 0


# --- facts ------------------------------------------------------------------------------------
code, previous = git("rev-parse", "HEAD").strip(), git("rev-parse", "HEAD~1").strip()
code8 = code[:8]
assert previous.startswith(BEFORE) and not code.startswith(BEFORE), (code, previous)
assert sorted(git("show", "--name-only", "--format=", "HEAD").splitlines()) == CODE_FILES, "the code commit holds other files"
assert [line[3:].strip() for line in git("status", "--short").splitlines()] == ["docs/AMC-AUTO-DEV-LEDGER.md"], "the tree holds more than this run's brief"
assert not git("diff", "--stat", "HEAD", "--", "app", "catalog", "scripts").strip(), "code changed after the commit"
auto = log("M1-automation-check.log")
assert auto.count("IDENTICAL") == 1 and "DIFFERENT" not in auto
checked = stamp(LOGS / "M1-automation-check.log")
assert "All checks passed!" in log("M1-ruff.log")
assert REASON in log("M1-runtime-append.log") and "RESULT: APPROVED" in log("M1-runtime-append.log")
lock_now = json.loads((REPO / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
lock_before = json.loads(git("show", f"{BEFORE}:migrations/registry-runtime.lock.json"))
new_keys = [key for key in lock_now["fingerprints"] if key not in lock_before["fingerprints"]]
assert len(new_keys) == 1 and lock_now["fingerprints"][new_keys[0]]["python"] == "cpython-3.12.16", new_keys
fingerprint = new_keys[0]

pg = log("M1-pg-full.log")
first = pg.split("\n")[0]
assert f"main@{BEFORE[:7]}" in first, first
pg_start = re.search(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)", first).group(1)[11:]
full, full_secs = summary_of(pg)
full_end = re.search(r"suite end (\d\d:\d\d:\d\d)", pg).group(1)
full_exit = int(re.search(r"pytest exit=(\d+)", pg).group(1))
f_passed, f_failed, f_skipped, f_subtests = count(full, "passed"), count(full, "failed"), count(full, "skipped"), count(full, "subtests passed")
assert f_failed == 21 and f_passed == 925 and f_skipped == 2 and f_subtests == 43 and full_exit == 1, full
cases = list(ET.parse(LOGS / "M1-pg-full.xml").getroot().iter("testcase"))
broken = sorted(f"{case.get('classname', '').replace('.', '/')}.py::{case.get('name')}" for case in cases
                if case.find("failure") is not None or case.find("error") is not None)
assert sorted(broken) == sorted(HISTORICAL + sorted(set(broken) - set(HISTORICAL))) and len(broken) == 21, broken
policy_failed = sorted(set(broken) - set(HISTORICAL))
assert len(policy_failed) == 18 and "cannot delete from scalar" in pg, len(policy_failed)
full_result = f"{num(f_passed)} đạt, {num(f_failed)} lỗi, {num(f_skipped)} bỏ qua, {num(f_subtests)} subtest đạt ({seconds(full_secs)} s; {pg_start} đến {full_end})"

targeted = log("M1-hotfix-pg-targeted.log")
targeted_line, targeted_secs = summary_of(targeted)
t_failed, t_passed = count(targeted_line, "failed"), count(targeted_line, "passed")
assert t_failed == 3 and t_passed == 20, targeted_line
assert sorted(line[len("FAILED "):].split(" - ")[0].strip() for line in targeted.split("\n") if line.startswith("FAILED ")) == HISTORICAL
targeted_result = f"{num(t_passed)} đạt, {num(t_failed)} lỗi ({seconds(targeted_secs)} s)"
red, red_secs = summary_of(log("M1-regression-red.log"))
green, green_secs = summary_of(log("M1-regression-green.log"))
assert count(red, "failed") == 1 and "cannot delete from scalar" in log("M1-regression-red.log") and count(green, "passed") == 1

default = log("M1-default-pytest.log")
default_line, default_secs = summary_of(default)
d_passed, d_skipped, d_failed, d_subtests = count(default_line, "passed"), count(default_line, "skipped"), count(default_line, "failed"), count(default_line, "subtests passed")
assert d_passed == 614 and d_skipped == 335 and d_failed == 0 and d_subtests == 43 and "pytest exit=0" in default, default_line
assert "1 skipped" in log("M1-regression-sqlite.log") and "Set AMC_TEST_PG=1" in log("M1-regression-sqlite.log"), "the new PostgreSQL-only test must skip on SQLite"
d_collected = d_passed + d_skipped
default_result = f"{num(d_collected)} phép thử thu thập, {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail, {num(d_subtests)} subtest đạt ({seconds(default_secs)} s)"
regression_minutes = (int(git("show", "-s", "--format=%ct", "HEAD").strip()) - int(git("show", "-s", "--format=%ct", "5956cab").strip())) // 60
roles = json.loads((REPO / "catalog" / "agent_roles.json").read_text(encoding="utf-8"))
workflows = json.loads((REPO / "catalog" / "workflows.json").read_text(encoding="utf-8"))
modules = re.findall(r"^\| ((?:SAA|MKT|AGY|AIO)-\d+) \|", (REPO / "docs" / "AMC-WORK-BREAKDOWN.md").read_text(encoding="utf-8"), flags=re.M)
assert len(roles) == 37 and len(workflows) == 24 and len(modules) == len(set(modules)) == 49
assert all(row["status"] == "specification_only" for row in roles + workflows)

chains = {}
for when in ("before-pg", "after-pg", "after-fix"):
    chains[when] = json.loads(re.search(r"counts: (\{.*\})", log(f"M1-chain-{when}.log")).group(1).replace("'", '"'))
assert all(value == {"verified": 13, "missing": 3, "mismatch": 0} for value in chains.values()), chains
assert (LOGS / "M1-chain-after-pg.exit").read_text().strip() == "chain exit=0"
generations = int((LOGS / "M1-model-generations-after.txt").read_text().strip())
assert generations == 33, generations  # the container's log: no model call during this run

tally, folded_path = W / "logs" / "run-tally.log", W / "logs" / "run-tally.folded"
folded = int(folded_path.read_text().strip()) if folded_path.exists() else 0
tally_lines = [line for line in tally.read_text().split("\n") if line.strip()] if tally.exists() else []
unfolded = [line for line in tally_lines[folded:] if " BUSY " in line or " BLOCKED " in line]
busy_total = 4 + len(unfolded)
busy_times = ", ".join(line[11:19] for line in unfolded)
busy_note = f"Lượt định kỳ đến lúc {busy_times} gặp khóa của lượt này: BUSY, đã cộng vào bộ đếm. " if unfolded else ""
model_note = "Bộ test và phép thử của lượt không làm mô hình ghim sinh lần nào (số khối `prompt eval time` trong nhật ký container mô hình vẫn là 33)"

# --- ledger -----------------------------------------------------------------------------------
ledger = load("docs/AMC-AUTO-DEV-LEDGER.md")
eol = eol_of(ledger)
rows = ledger.split(eol)

replace_row(rows, "| Milestone |",
    "| Milestone | M1 chưa chốt. Ba hạng mục của M1 đã xong ở L3, nhưng bộ PostgreSQL đầy đủ ngày 11/12/2026 lộ hồi quy của chính AD-02 (đã sửa ở AD-43) và ba phép thử chạy mã "
    "của revision lịch sử không chạy trên lược đồ 27 (AD-44). Lượt kế chạy lại bộ PostgreSQL đầy đủ rồi chốt M1; kế tiếp M2 · năng lực AI (mục 9) |")
replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | Không có hạng mục `IN_PROGRESS`. AD-43 đóng ở lượt 14:39 (DONE, L3 trong lab): chính sách `review_plan_context` của migration 027 nhận JSON null là "
    "không có khối kế hoạch. Trước đó mọi lần chia sẻ tài liệu không có khối kế hoạch trả 500 trên PostgreSQL. Phép thử hồi quy đỏ với chính sách cũ, xanh với chính sách mới; "
    "18 phép thử từng lỗi đạt lại. M1 chưa chốt |")
replace_row(rows, "| Việc kế |",
    "| Việc kế | Chốt M1 ở lượt kế, theo thứ tự: (1) chạy ngay đầu lượt, chạy nền, bộ mặc định có nhánh PostgreSQL (`AMC_TEST_PG=1`, khoảng 45 phút) trên cây có sửa AD-43; "
    "(2) trong lúc chờ, xử lý AD-44 (ba phép thử chạy mã của revision lịch sử) nếu chọn được cách không làm yếu phép thử; (3) ghi báo cáo tám câu hỏi (mục 9) vào lưu trữ phần A "
    "chỉ bằng bằng chứng; đối chiếu điều lệ đã dò ở lượt 14:39 (49 module, 37 vai trò, 24 workflow, 18 nhóm nghiệp vụ, 10 hành trình): việc còn thiếu đã ghi thành AD-39 đến AD-44. "
    "Rồi mở AD-25 (lập phiếu, ghi ngân sách mô hình). Lưu ý: lượt kế là lượt có tiến triển thứ 8 nếu thành công; lượt ngay sau nó bắt đầu bằng review quản trị theo mục 5. "
    "Kế thừa: phép thử âm ở cấp SQL cho chính sách (AD-04, AD-05); `tests/check_*` với lược đồ 27 (AD-41) |")
replace_row(rows, "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 14:39 đến {AT}: chạy bộ mặc định có nhánh PostgreSQL đầy đủ lần đầu sau lược đồ 27 ({full_result}); 21 phép thử không đạt: 18 do "
    f"chính sách chèn của migration 027 (hồi quy của AD-02, có trên `main` từ commit `5956cab4`), 3 do phép thử chạy mã của revision lịch sử. Sửa chính sách, thêm phép thử hồi "
    f"quy; chạy lại đích danh 21 phép thử từng lỗi và `tests/test_review_plan_context.py`: {targeted_result}, ba phép thử còn lại thuộc AD-44. M1 chưa chốt. Commit `{code8}`, "
    f"cộng commit ghi sổ của lượt. {model_note} |")
replace_row(rows, "| Lịch |",
    f"| Lịch | Đang bật (lần kiểm gần nhất 11/12/2026 lúc {checked}: lời gọi vẫn trùng khít với bản sao). Ba lượt định kỳ đầu có tiến triển đã điền đủ ba cột và kết luận ở lưu trữ "
    f"phần F; {WORDS[PRODUCTIVE]} lượt có tiến triển tính đến lượt này; {WORDS.get(busy_total, busy_total)} lượt không có khóa; review 8 lượt khi bộ đếm đạt 8 |")
replace_row(rows, "| Chờ chủ dự án |",
    "| Chờ chủ dự án | Hai gói quyết định XD-01, XD-02 (mục 10); không có đề xuất nào chờ duyệt. Một câu hỏi ở mục 11: người nhận bản chia sẻ có được đọc nội dung kế hoạch "
    "không (AD-40) |")
replace_row(rows, "| Sàn test |",
    f"| Sàn test | Mặc định (SQLite), đo trên cây mã đúng bằng commit `{code8}`: {default_result}. So với sàn cũ (614 đạt, 334 bỏ qua): thêm một phép thử chỉ có nhánh PostgreSQL "
    "nên bị bỏ qua trong bộ mặc định; lý do ghi ở phiếu (lỗi chỉ tồn tại ở chính sách của PostgreSQL). Cùng bộ có nhánh PostgreSQL (`AMC_TEST_PG=1`), lược đồ 27: lần đầy đủ trên "
    f"cây trước khi sửa, {full_result}; sau khi sửa, chạy lại đích danh 21 phép thử từng lỗi và `tests/test_review_plan_context.py`: {targeted_result}. Chưa chạy lại toàn bộ sau "
    "khi sửa: việc đầu của lượt kế. Bộ mặc định chỉ thu thập tệp theo mẫu `test_*.py`; phép thử hành trình như `tests/browser_strategy_qa_share.py` phải chạy đích danh với lab "
    "(AD-38). Bộ PostgreSQL đầy đủ lần trước (907 đạt, 2 bỏ qua) đo trên cây `6ebd0e9` trước lược đồ 27. Phân loại phép thử bỏ qua ở [`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md) |")
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", f"| Lượt đã lấy khóa, tính dồn | {PRODUCTIVE} | Không |")
replace_row(rows, "| Trong đó có tiến triển |", f"| Trong đó có tiến triển | {PRODUCTIVE} | Không |")
replace_row(rows, "| Lượt BUSY hoặc BLOCKED: không có khóa |", f"| Lượt BUSY hoặc BLOCKED: không có khóa | {busy_total} | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", f"| Lượt có tiến triển từ review 8 gần nhất | {PRODUCTIVE} | Sau một lần review 8 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", f"| Lượt có tiến triển từ lần rà 32 gần nhất | {PRODUCTIVE} | Chỉ sau một lần rà 32; review 8 không đổi số này |")
replace_row(rows, "**Checkpoint cho lượt kế (ghi lúc 14:33 ngày 11/12/2026).**",
    f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: chốt M1 theo dòng «Việc kế». Bắt đầu bằng lệnh chạy nền: nạp môi trường lab, `export AMC_TEST_PG=1 "
    "PYTHONPATH=.`, `\"$PY\" -m pytest -q -p no:cacheprovider --junitxml=$W/logs/<mã>-pg-full.xml`, log riêng theo lượt; đợi xong rồi mới đọc kết quả, không chạy phép thử nào khác "
    "trên lab trong lúc đó. Trong lúc chờ: AD-44. Sau đó: báo cáo tám câu ở lưu trữ phần A. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container "
    "đang chạy, cơ sở dữ liệu ở lược đồ 27, chính sách `review_plan_context` đã nhận JSON null. Bài học của lượt 14:39, cần giữ: (1) bộ mặc định (SQLite) không thấy chính sách "
    "của PostgreSQL. Sau khi đổi migration hoặc chính sách, chạy nhánh PostgreSQL của vùng bị ảnh hưởng trước khi đóng hạng mục; ở đây là `tests/test_review_lifecycle.py`, "
    "`tests/test_revision_evidence.py`, `tests/test_customer_assets_postgres.py`. (2) Một cột JSON của ORM nhận giá trị `None` thành JSON null chứ không phải SQL NULL "
    "(`none_as_null` mặc định là False ở SQLAlchemy 2.0.58); một chính sách trên cột JSON phải phân biệt hai loại trước khi dùng toán tử JSON. (3) Phép thử chạy mã của một "
    "revision lịch sử chỉ chạy được trên những lược đồ mà revision đó nhận; thêm migration thì phải tính đến các phép thử đó. Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng "
    "`git rev-parse HEAD`. Việc chốt M1 không cần mô hình; AD-25 cần ghi ngân sách mô hình vào phiếu trước khi gọi mô hình.")

at = row_index(rows, "| AD-38 |") + 1
rows[at:at] = [
    "| AD-39 | 1 · Vòng đời run và màn bàn giao sau khi chia sẻ: run chuyển trạng thái khi tài liệu của nó được duyệt và chia sẻ; khối `provenance` của `GET …/content-handoff` "
    "có kế hoạch đã duyệt, biên nhận xếp việc và bản người nhận | Phép thử bộ mặc định: mắt xích `run_state_reflects_result` của công cụ kiểm chuỗi không còn thiếu; khối "
    "`provenance` nêu đủ ba mắt xích | OPEN |",
    "| AD-40 | 2 · Phép thử quyền đọc kế hoạch của người nhận bản chia sẻ: ghi nhận hành vi hiện tại vào bộ mặc định (chỉ thấy sáu trường công khai; kho kế hoạch chỉ nhận bốn vai "
    "trò nội bộ owner, admin, editor, viewer) và đề xuất nếu chủ dự án muốn khác | Phép thử đạt trên SQLite và PostgreSQL; câu hỏi ở mục 11 được chủ dự án trả lời hoặc ghi là "
    "đang chờ | OPEN |",
    "| AD-41 | 2 · Chạy các kiểm tra nâng cấp và phục hồi `tests/check_*.py` với lược đồ 27, trên một cơ sở dữ liệu tạm trong container lab, sau khi đọc kỹ phạm vi `docker exec` của "
    "từng script | Bảng script → kết quả → phạm vi thao tác; không chạm cơ sở dữ liệu chứa bằng chứng; script nào không chạy được thì ghi lý do | OPEN |",
    "| AD-42 | 1 · Khách duyệt hoặc từ chối bản bàn giao: admin cấp quyền qua `PUT …/members/{uid}/review-rights`, khách nhận, bình luận, quyết định; kết quả về agency | Phép thử "
    "hành trình đạt ở 1440 px và 390 px, tải lại vẫn đúng; trạng thái bản ghi đổi đúng | OPEN |",
    f"| AD-43 | 5 · Sửa hồi quy chia sẻ trên PostgreSQL do chính sách `review_plan_context` của migration 027: bản chia sẻ không có khối kế hoạch trả 500, vì ORM ghi JSON null "
    f"và toán tử `-` báo lỗi trên scalar | Phép thử hồi quy `{NEW_TEST.split('::')[1]}` đỏ với chính sách cũ, xanh với chính sách mới; 18 phép thử từng lỗi đạt lại trên "
    f"PostgreSQL lab; fingerprint mới được ghi | DONE |",
    "| AD-44 | 5 · Ba phép thử chạy mã của revision lịch sử không khởi động được trên lược đồ 27, vì cổng lược đồ của revision đó chỉ nhận 25 hoặc 26: "
    "`test_compatible_business_writers_share_authority_and_revision[postgres]`, `test_restricted_production[False]`, `test_predecessor_can_still_serve_approved_v1` | Mỗi phép "
    "thử đạt trên PostgreSQL và nêu rõ cách xử lý cổng lược đồ của mã lịch sử; bộ PostgreSQL đầy đủ không còn lỗi ngoài hạng mục có ghi | OPEN |",
]
i = row_index(rows, "**Phụ thuộc.**")
rows[i] = rows[i] + " AD-41 cần một cơ sở dữ liệu tạm trong container lab, không dùng cơ sở dữ liệu chứa bằng chứng. AD-44 nên xong trước hoặc cùng lượt chốt M1."
i = row_index(rows, "**Backlog động.**")
rows[i:i] = [
    "**Ghi chú khi rà điều lệ cho M1 (11/12/2026).** AD-04 đưa chính sách chèn `review_plan_context` của PostgreSQL vào ma trận phép thử âm ở cấp SQL (khối sai digest, thiếu "
    "trường, thừa khóa); AD-05 viết phép thử đó. AD-39, AD-40, AD-42 là việc còn thiếu của luồng truy nguồn và bàn giao; AD-41 là nợ kiểm tra nâng cấp từ lược đồ 27; AD-43 và "
    "AD-44 sinh ra từ lần chạy bộ PostgreSQL đầy đủ đầu tiên sau lược đồ 27.",
    "",
]
status, codes = Counter(), []
for line in rows:
    found = re.match(r"^\| (AD-[0-9A-Z]+) \|", line)
    if found:
        codes.append(found.group(1))
        status[cells_of(line)[-1].strip()] += 1
assert len(codes) == len(set(codes)) == 45 and status["DONE"] == 6, (len(codes), status)

start = row_index(rows, "### M1 · Chốt milestone M1")
end = row_index(rows, "### Chưa có phiếu đang mở")
brief = rows[start:end]
rows[start:end] = []
replace_row(rows, "AD-02 và AD-03 đã đóng; phiếu của chúng ở lưu trữ phần E.",
    "Không có phiếu đang mở. AD-02, AD-03, AD-43 và phiếu của lượt 14:39 đã đóng; phiếu của chúng ở lưu trữ phần E. Lượt kế lập phiếu cho lượt chốt M1 (lần hai) trước khi làm.")
i = row_index(rows, "- AD-03: Ghi bằng chứng để reviewer đi từ bản người nhận nhìn thấy")
rows[i + 1:i + 1] = [
    f"**M1 chưa chốt (ghi lúc {AT} ngày 11/12/2026).** Bộ mặc định có nhánh PostgreSQL chạy đầy đủ lần đầu sau lược đồ 27 lộ hồi quy của chính AD-02: chia sẻ tài liệu không có khối "
    "kế hoạch trả 500 trên PostgreSQL (có trên `main` từ commit `5956cab4`, sửa ở AD-43); ba phép thử chạy mã của revision lịch sử không khởi động được trên lược đồ 27 (AD-44). "
    "Lượt kế chạy lại bộ PostgreSQL đầy đủ trên cây có sửa, xử lý AD-44 nếu làm được, rồi viết báo cáo tám câu và chốt.",
]
edit_cells(rows, "| Run giữ trạng thái `awaiting_qa` sau khi tài liệu của nó được duyệt và chia sẻ", 4, c3="Vòng tự động (AD-39)")
edit_cells(rows, "| Theo mã, khối `provenance` của màn bàn giao nội bộ", 4, c3="Vòng tự động (AD-39)")
edit_cells(rows, "| Người nhận bản chia sẻ chỉ thấy sáu trường công khai của kế hoạch", 4, c3="Chủ dự án xác nhận có phải chủ ý không; vòng tự động viết phép thử ở AD-40")
edit_cells(rows, "| Người nhận thử nghiệm mặc định không được bình luận", 4, c3="Vòng tự động (AD-42); chủ dự án quyết nếu cần đổi mặc định quyền")
edit_cells(rows, "| Chính sách chèn `review_plan_context` của PostgreSQL", 4,
           c3="Vòng tự động (AD-04, AD-05)",
           c4="Đã sửa một phần ở AD-43 (lượt 14:39): chính sách nhận JSON null là không có khối; phép thử hồi quy đỏ với chính sách cũ, xanh với chính sách mới; 18 phép thử từng lỗi "
              "đạt lại. Còn nợ: chính sách vẫn không bắt buộc phải có khối khi run có commission và không buộc `objective`; chưa có phép thử âm ở cấp SQL cho khối sai")
edit_cells(rows, "| Từ lược đồ 27, cổng khởi động và công cụ migration chỉ nhận đúng lược đồ 27", 4,
           c3="Vòng tự động (AD-44, AD-41; trước khi kết thúc giai đoạn)",
           c4=f"Bộ PostgreSQL đầy đủ chạy lần đầu sau lược đồ 27 ở lượt 14:39: {full_result}. Sau khi sửa chính sách, chạy lại đích danh các phép thử lỗi: {targeted_result}; ba phép "
              "thử còn lại là AD-44. Chưa chạy lại toàn bộ sau khi sửa: việc đầu của lượt kế. `tests/check_*` còn nợ (AD-41)")
i = row_index(rows, "| Chưa có lượt định kỳ nào làm việc tới nơi;")
rows[i:i] = [
    f"| Hồi quy chia sẻ trên PostgreSQL tồn tại trên `main` từ commit `5956cab4` (13:44) tới commit `{code8}`: mọi lần chia sẻ tài liệu không có khối kế hoạch trả 500. Bộ mặc định "
    "(SQLite) xanh suốt vì không có chính sách PostgreSQL; phép thử nhắm tới ở lượt 13:13 chỉ đo hàm `plan_context`; phép thử âm ở cấp SQL cho chính sách bị bỏ trống | Nếu có bản "
    "triển khai PostgreSQL lấy từ cây đó thì khách không nhận được tài liệu tạo tay; niềm tin vào sàn test SQLite bị đặt sai chỗ | Vòng tự động | Đã xử lý ở AD-43. Bài học ở "
    "checkpoint: sau khi đổi migration hay chính sách, chạy nhánh PostgreSQL của vùng bị ảnh hưởng trước khi đóng hạng mục |",
    "| Ba phép thử chạy mã của một revision lịch sử không khởi động được trên lược đồ 27, vì cổng lược đồ của revision đó chỉ nhận 25 hoặc 26 | Bộ PostgreSQL đầy đủ không thể xanh; "
    "phép thử chuyển tiếp không còn kiểm được gì | Vòng tự động (AD-44) | Mở |",
    "| Đóng M1 dễ bị đọc thành «AMC đã làm được việc marketing bằng AI»: M1 chứng minh chuỗi truy nguồn và bàn giao của một tài liệu, còn bản giao cho khách không có chữ nào của "
    "mô hình | Chủ dự án hoặc người tiếp quản ước lượng quá cao năng lực hiện có | Vòng tự động (ghi rõ khi viết báo cáo M1, Roadmap và Handoff) | Mở; Business-accepted Marketing "
    "Work Units = 0 |",
]
replace_row(rows, "| Hạng mục của vòng tự động |",
    f"| Hạng mục của vòng tự động | {len(codes)} hạng mục ({codes[0]} đến {codes[-1]}): DONE {status['DONE']}, OPEN {status['OPEN']}, IN_PROGRESS 0, BLOCKED 0 |")
replace_row(rows, "| Kiểm thử |",
    f"| Kiểm thử | Mặc định {num(d_collected)} phép thử trên SQLite: {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail. Cùng bộ có nhánh PostgreSQL, lược đồ 27: trước khi "
    f"sửa {full_result}; sau khi sửa, chạy đích danh phép thử lỗi: {targeted_result}; chưa chạy lại toàn bộ. Cả {num(d_skipped)} phép bỏ qua cần PostgreSQL. Phân loại ở "
    "[`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md). Phép thử hành trình `browser_*.py` không thuộc bộ mặc định (AD-38) |")
replace_row(rows, "| Hành trình end-to-end |",
    f"| Hành trình end-to-end | Một luồng đã chạy tới trang người nhận thử nghiệm ở L3 (chiếu 13:44 ngày 11/12/2026); khách chưa duyệt, trạng thái run chưa khép. Chia sẻ tài liệu "
    f"không có khối kế hoạch hỏng trên PostgreSQL từ commit `5956cab4` tới `{code8}`. Bản đồ mười hành trình: AD-31 |")
at = row_index(rows, "| Chi phí AI |")
assert rows[at].endswith(" |") and "14:39" not in rows[at]
rows[at] = rows[at][:-2] + " Lượt 14:39: không gọi mô hình; bộ PostgreSQL đầy đủ và các phép thử của lượt không làm mô hình sinh lần nào. |"
replace_row(rows, "| Kế tiếp |",
    "| Kế tiếp | Chốt M1: chạy lại bộ PostgreSQL đầy đủ trên cây có sửa AD-43, xử lý AD-44, viết báo cáo tám câu ở lưu trữ phần A; rồi mở AD-25 (lập phiếu, ghi ngân sách mô hình "
    "trước khi gọi). Kế thừa: AD-39 đến AD-42 theo thứ tự ưu tiên ở mục 5 |")
save("docs/AMC-AUTO-DEV-LEDGER.md", eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load("docs/AMC-AUTO-DEV-ARCHIVE.md")
eol = eol_of(archive)
rows = archive.split(eol)
header = row_index(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 14:39 đến {AT} (khi ghi sổ) | M1 | Chưa chốt được M1. Lập phiếu trước khi làm. Lượt này chạy lần đầu bộ mặc định có nhánh PostgreSQL sau lược đồ 27: {full_result}. "
    f"21 phép thử không đạt, chia hai nhóm: 18 do chính sách `review_plan_context` của migration 027 (ORM ghi `None` thành JSON null, một scalar; `plan IS NULL` sai; toán tử `-` "
    "báo `cannot delete from scalar`; mọi lần chia sẻ tài liệu không có khối kế hoạch trả 500), 3 do phép thử chạy mã của revision lịch sử từ chối lược đồ 27. Sửa trong lượt "
    f"(AD-43): chính sách nhận JSON null; ghi fingerprint `{fingerprint[:12]}…`; thêm phép thử hồi quy. {busy_note}Đối chiếu điều lệ bằng cách đếm trong repo (49 module, 37 vai "
    "trò, 24 workflow, nhãn `specification_only`) và ghi hạng mục AD-39 đến AD-44. Không gọi mô hình, không đổi `app/`, không đổi nguồn đóng băng. Báo cáo tám câu chưa viết. "
    f"| `{code8}`, cộng commit ghi sổ của dòng này | ruff sạch (`$W/logs/M1-ruff.log`). Bộ PostgreSQL đầy đủ: `{full}`, mã thoát {full_exit} (`$W/logs/M1-pg-full.log`). Sau khi sửa, "
    f"chạy đích danh 21 phép thử lỗi và `tests/test_review_plan_context.py`: `{targeted_line}` (`$W/logs/M1-hotfix-pg-targeted.log`). Phép thử hồi quy: đỏ `{red}` với chính sách cũ, "
    f"xanh `{green}` với chính sách mới. Bộ mặc định (SQLite): `{default_line}` (`$W/logs/M1-default-pytest.log`). Chuỗi truy nguồn đọc ba lần (trước, sau bộ test, sau khi sửa) đều "
    f"13 khớp, 3 thiếu, 0 lệch. {model_note}. | Chốt M1 ở lượt kế: chạy lại bộ PostgreSQL đầy đủ, AD-44, báo cáo tám câu |")]
header = row_index(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [
    "| 2026-12-11 | Sửa ngay trong lượt hồi quy của chính sách `review_plan_context` (chỉ sửa tệp migration), ghi thành AD-43; hoãn chốt M1 sang lượt kế | Hồi quy làm hỏng một "
    "đường cốt lõi trên PostgreSQL và do chính vòng tự động tạo ra ở lượt 13:13; sửa được trong phạm vi một tệp, kiểm lại được ngay; M1 không nên chốt trên một bộ PostgreSQL còn đỏ | "
    "(a) Chỉ ghi hồi quy rồi chốt M1 luôn; (b) đổi cả mapping ORM (`none_as_null=True`): sẽ phải chạy lại hành trình có mô hình, vượt ngân sách của phiếu; (c) chạy lại luôn bộ "
    "PostgreSQL đầy đủ sau khi sửa: thêm 45 phút giữ khóa | Sửa bằng chính sách nghĩa là JSON null và SQL NULL đều được nhận là «không có khối»; hành trình có mô hình chưa chạy "
    "lại trên chính sách mới (nhánh này không chạm vào bản có khối); ba phép thử lịch sử vẫn đỏ tới AD-44 | Vòng tự động, lượt 14:39; chủ dự án có thể bác |",
]
header = row_index(rows, "| Lần | Commit | Interpreter | Fingerprint | Lý do |")
assert rows[header + 1] == "|---|---|---|---|---|"
rows[header + 2:header + 2] = [
    f"| 5 | trước `{code8}` (cây chưa commit, được kiểm bởi bộ mặc định tại `{code8}`) | cpython-3.12.16 | `{fingerprint}` | Chính sách `review_plan_context` nhận JSON null là không có khối kế hoạch |",
]
header = row_index(rows, "| Bộ test | Kết quả |")
assert rows[header + 1] == "|---|---|"
rows[header + 2:header + 2] = [
    f"| Mặc định (SQLite) trên cây mã của commit `{code8}` | {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, {num(d_subtests)} subtest đạt; {seconds(default_secs)} s; {num(d_collected)} phép thử "
    f"thu thập. Một phép thử mới chỉ có nhánh PostgreSQL nên bỏ qua ở đây. Log `$W/logs/M1-default-pytest.log` |",
    f"| Mặc định có nhánh PostgreSQL (`AMC_TEST_PG=1`) trên lược đồ 27, cơ sở dữ liệu lab, cây trước khi sửa (HEAD `{BEFORE[:8]}`) | {full_result}; `{full}`; mã thoát {full_exit}. Log "
    "`$W/logs/M1-pg-full.log`, `$W/logs/M1-pg-full.xml` |",
    f"| Sau khi sửa chính sách: 21 phép thử từng lỗi và `tests/test_review_plan_context.py`, PostgreSQL lab | `{targeted_line}`; ba phép thử còn lại là AD-44. Log "
    "`$W/logs/M1-hotfix-pg-targeted.log` |",
    f"| Phép thử hồi quy `{NEW_TEST}` trên PostgreSQL lab | Chính sách cũ (commit `{BEFORE[:8]}`): `{red}`; chính sách mới: `{green}`. Log `$W/logs/M1-regression-red.log`, "
    "`$W/logs/M1-regression-green.log` |",
]
part_f = row_index(rows, "## F. Kiểm chứng lịch tự động")
rows[part_f:part_f] = [
    brief[0],
    "",
    f"Đóng ở lượt định kỳ 14:39 ngày 11/12/2026. Mức đạt của phần đã làm: L3 trong phòng lab; không phải nghiệm thu nghiệp vụ. Hạng mục của lượt: M1 (chưa chốt) và AD-43 (DONE). Commit `{code8}`.",
    "",
    *brief[1:],
    "",
    "**Thách thức dành cho người phản biện.** (1) Hồi quy do chính vòng tự động tạo ra ở lượt 13:13 và tồn tại trên `main` chừng "
    f"{regression_minutes} phút (từ commit `5956cab` đến `{code8}`), vì lượt đó đóng AD-02 mà không chạy nhánh PostgreSQL của vùng bị ảnh hưởng. (2) Sau khi sửa, chưa chạy lại toàn bộ bộ PostgreSQL; chỉ 21 phép thử lỗi và phép thử của chính sách được chạy lại. (3) Hành trình "
    "có mô hình (`tests/browser_strategy_qa_share.py`) chưa chạy lại trên chính sách mới; nhánh này không chạm vào bản có khối, chuỗi truy nguồn đọc lại vẫn 13 khớp, 0 lệch. "
    "(4) Chính sách vẫn không bắt buộc khối kế hoạch phải có mặt khi run có commission; chưa có phép thử âm ở cấp SQL cho khối sai. (5) Ba phép thử chạy mã lịch sử vẫn đỏ; "
    "cách sửa chưa chọn. (6) Bộ PostgreSQL đầy đủ chạy trên cơ sở dữ liệu lab có sẵn dữ liệu hành trình, không phải cơ sở dữ liệu trống như CI. (7) Toàn bộ do một mô hình, một "
    "phiên tự làm và tự kiểm.",
    "",
]
save("docs/AMC-AUTO-DEV-ARCHIVE.md", eol.join(rows))
if not DRY:
    folded_path.write_text(f"{folded + len(unfolded)}\n")
print("dry run complete" if DRY else "written", "| full:", full, "| targeted:", targeted_line, "| default:", default_line, "| items", len(codes), dict(status),
      "| fingerprint", fingerprint[:12], "| busy", busy_total)
