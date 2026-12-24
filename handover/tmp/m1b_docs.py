"""Close milestone M1: record the eighth scheduled run in the ledger, the archive, the roadmap and the handoff.

Usage: m1b_docs.py <W> <AT> [--dry] [--logs <stub dir>]
Run when the working tree holds only this run's brief in the ledger and HEAD is still f81be09 (no code commit in this run).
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
BEFORE = "f81be093"
FLOOR = "00813faf"
PRODUCTIVE = 8
HISTORICAL = sorted([
    "tests/test_business_authority_paths.py::test_compatible_business_writers_share_authority_and_revision[postgres]",
    "tests/test_production_studios.py::test_predecessor_can_still_serve_approved_v1",
    "tests/test_production_studios.py::test_restricted_production[False]",
])
GUARD = "Apply the PostgreSQL schema migrations before starting the API"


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


def broken_of(name):
    cases = ET.parse(LOGS / name).getroot().iter("testcase")
    return sorted(f"{case.get('classname', '').replace('.', '/')}.py::{case.get('name')}" for case in cases
                  if case.find("failure") is not None or case.find("error") is not None)


# --- facts ------------------------------------------------------------------------------------
head = git("rev-parse", "HEAD").strip()
assert head.startswith(BEFORE), head
assert [line[3:].strip() for line in git("status", "--short").splitlines()] == ["docs/AMC-AUTO-DEV-LEDGER.md"], "the tree holds more than this run's brief"
assert not git("diff", "--stat", FLOOR, "HEAD", "--", "app", "migrations", "scripts", "tests", "catalog").strip(), "code differs from the measured floor"
auto = log("M1b-automation-check.log")
assert auto.count("IDENTICAL") == 1 and "DIFFERENT" not in auto
checked = stamp(LOGS / "M1b-automation-check.log")
assert "All checks passed!" in log("M1b-ruff.log")

pg = log("M1b-pg-full.log")
first = pg.split("\n")[0]
assert f"main@{BEFORE[:7]}" in first and f"code of {FLOOR[:7]}" in first, first
pg_start = re.search(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)", first).group(1)[11:]
full, full_secs = summary_of(pg)
full_end = re.search(r"suite end (\d\d:\d\d:\d\d)", pg).group(1)
full_exit = int(re.search(r"pytest exit=(\d+)", pg).group(1))
f_passed, f_failed, f_skipped, f_subtests = count(full, "passed"), count(full, "failed"), count(full, "skipped"), count(full, "subtests passed")
broken = broken_of("M1b-pg-full.xml")
assert broken == HISTORICAL and f_failed == 3 and full_exit == 1, (broken, f_failed, full_exit)  # only the three historical-code tests may fail
assert f_skipped == 2 and f_subtests == 43 and f_passed >= 940, full
full_result = f"{num(f_passed)} đạt, {num(f_failed)} lỗi, {num(f_skipped)} bỏ qua, {num(f_subtests)} subtest đạt ({seconds(full_secs)} s; {pg_start} đến {full_end})"

red, red_secs = summary_of(log("M1b-ad44-red.log"))
widened, widened_secs = summary_of(log("M1b-ad44-after-widening.log"))
assert count(red, "failed") == 3 and count(widened, "failed") == 3, (red, widened)
assert log("M1b-ad44-red.log").count(GUARD) >= 3 and GUARD not in log("M1b-ad44-after-widening.log")
after = log("M1b-ad44-after-widening.log")
assert "intake_contract" in after and "KeyError: 'sqlstate'" in after

chain = json.loads(re.search(r"counts: (\{.*\})", log("M1b-chain-after-pg.log")).group(1).replace("'", '"'))
assert chain == {"verified": 13, "missing": 3, "mismatch": 0} and (LOGS / "M1b-chain-after-pg.exit").read_text().strip() == "chain exit=0", chain
generations_before = int((LOGS / "M1b-model-generations-before.txt").read_text().strip())
generations = int((LOGS / "M1b-model-generations-after.txt").read_text().strip())
assert generations_before == generations, (generations_before, generations)
model_note = f"Không gọi mô hình; số khối `prompt eval time` trong nhật ký container mô hình trước và sau lượt đều là {generations}"

old_archive = load("docs/AMC-AUTO-DEV-ARCHIVE.md")
all_rows = re.findall(r"^\| (\d{4}-\d\d-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d)[^\n]*?\| (AD-\d+|AD-33|AD-00|M1) \|", old_archive, flags=re.M)
assert len(all_rows) == 10, len(all_rows)
minutes = lambda b, c, e, f: (int(e) - int(b)) * 60 + int(f) - int(c)
milestone_minutes = sum(minutes(b, c, e, f) for _, b, c, e, f, item in all_rows if item in ("AD-01", "AD-02", "AD-03"))
ledger_minutes = sum(minutes(b, c, e, f) for _, b, c, e, f, _ in all_rows)
first_closure = next(minutes(b, c, e, f) for _, b, c, e, f, item in all_rows if item == "M1")
assert milestone_minutes == 140, milestone_minutes
cost_row = next(line for line in load("docs/AMC-AUTO-DEV-LEDGER.md").split("\n") if line.startswith("| Chi phí AI |"))
usage = re.findall(r"(\d{1,3}(?: \d{3})*) (?:token )?vào, (\d+) (?:token )?ra", cost_row)
assert len(usage) == 6, usage
tokens_in = sum(int(a.replace(" ", "")) for a, _ in usage)
tokens_out = sum(int(b) for _, b in usage)
number = {"một": 1, "hai": 2, "ba": 3, "sáu": 6, "chín": 9}
calls = 0
for segment in cost_row.split("Lượt AD-")[1:]:
    if not re.search(r"(\S+) run", segment):
        continue
    stated = number[re.search(r"(\S+) lần gọi", segment).group(1)]
    outer = re.search(r"gọi mô hình (\S+) lần", segment)
    calls += number[outer.group(1)] * stated if outer else stated  # the first entry counts calls per run, the others totals
assert calls == generations, (calls, generations)  # the model container's log agrees with the ledger

roles = json.loads((REPO / "catalog" / "agent_roles.json").read_text(encoding="utf-8"))
workflows = json.loads((REPO / "catalog" / "workflows.json").read_text(encoding="utf-8"))
modules = re.findall(r"^\| ((?:SAA|MKT|AGY|AIO)-\d+) \|", (REPO / "docs" / "AMC-WORK-BREAKDOWN.md").read_text(encoding="utf-8"), flags=re.M)
assert len(roles) == 37 and len(workflows) == 24 and len(modules) == len(set(modules)) == 49
assert all(row["status"] == "specification_only" for row in roles + workflows)
families = ", ".join(f"{family} {total}" for family, total in sorted(Counter(code.split("-")[0] for code in modules).items()))
for source, headline in (("docs/evaluation/c3-product-v2/RESULTS.md", "0/8 bản Qwen 0.5B"), ("docs/evaluation/C3-QUALITY-RESULTS.md", "0/10 có thể nhận dùng ngay")):
    assert headline in (REPO / source).read_text(encoding="utf-8"), headline
blockers = (REPO / "docs" / "SECURITY_AND_GA_BLOCKERS.md").read_text(encoding="utf-8")
assert all(key in blockers for key in ("R71-01", "R60-03", "R64-02", "R70-01"))
master = (REPO / "docs" / "AMC-MASTER-INSTRUCTIONS.md").read_text(encoding="utf-8")
assert "Số đã xác minh hiện là 0" in master

tally, folded_path = W / "logs" / "run-tally.log", W / "logs" / "run-tally.folded"
folded = int(folded_path.read_text().strip()) if folded_path.exists() else 0
tally_lines = [line for line in tally.read_text().split("\n") if line.strip()] if tally.exists() else []
unfolded = [line for line in tally_lines[folded:] if " BUSY " in line or " BLOCKED " in line]
busy_total = 4 + len(unfolded)
# The session ended its turn while the suite ran in the background and was continued only at 18:41:56.
IDLE, IDLE_MINUTES = "16:35 đến 18:42", "127"
stalls = [(line[11:19], line.split()[1]) for line in unfolded]
assert all(kind == "BLOCKED" for _, kind in stalls), stalls  # the one late fire, described below
busy_note = ""
if stalls:
    noted = ", ".join(f"{at_} ({kind})" for at_, kind in stalls)
    busy_note = (f"Lượt định kỳ đến lúc {noted} gặp khóa của chính lượt này đã quá hai giờ (phiên đứng yên {IDLE}): ghi một dòng BLOCKED và cộng vào bộ đếm, "
                 "không gọi run-revoke; lượt này tự kết thúc bằng token của mình. ")
busy_kinds = f"bốn BUSY, {WORDS.get(len(stalls), len(stalls))} BLOCKED" if stalls else "bốn BUSY"

# --- ledger -----------------------------------------------------------------------------------
ledger = load("docs/AMC-AUTO-DEV-LEDGER.md")
eol = eol_of(ledger)
rows = ledger.split(eol)

replace_row(rows, "| Milestone |",
    f"| Milestone | M1 đã chốt ở L3 trong lab lúc {AT} ngày 11/12/2026 (báo cáo tám câu ở lưu trữ phần A). Việc còn lại của luồng M1: AD-39, AD-40, AD-42, AD-44, AD-45. Hiện tại "
    "M2 · năng lực AI: `AD-25` → `AD-34` → `AD-35` → `AD-36` (mục 9) |")
replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | Không có hạng mục `IN_PROGRESS`. Lượt này chốt M1 ở L3: bộ mặc định có nhánh PostgreSQL đầy đủ trên cây có sửa AD-43 cho {full_result}; ba phép thử còn "
    "lỗi là phép thử chạy mã của revision lịch sử (AD-44, còn mở). AD-45 mới ghi hệ quả triển khai của lược đồ 27 |")
replace_row(rows, "| Việc kế |",
    f"| Việc kế | Lượt kế là lượt đầu sau lượt có tiến triển thứ 8 nên bắt đầu bằng review quản trị theo mục 5, ghi kết luận vào lưu trữ phần A rồi đặt lại bộ đếm «từ review 8». "
    "Sau review: AD-25, lập phiếu 15 trường ở mục 8 và ghi ngân sách mô hình vào phiếu trước khi gọi; đo độ ổn định của WF-03 trên cùng một brief (ít nhất ba lượt chạy, giữ first "
    "return); tỉ lệ hoàn thành, token, độ trễ, tỉ lệ bản phải sửa, so với đề xuất tất định của Studio. Kế thừa: AD-44 (chạy lại ba phép thử với bản sao đã nới cổng trên một cơ sở dữ "
    "liệu trống ở lược đồ 27 để tách nguyên nhân môi trường khỏi mã); phép thử âm ở cấp SQL cho chính sách (AD-04, AD-05); `tests/check_*` với lược đồ 27 (AD-41) |")
replace_row(rows, "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 15:53 đến {AT}: chốt M1 ở L3. Bộ PostgreSQL đầy đủ trên cây có sửa AD-43: {full_result}; ba phép thử còn lỗi là AD-44. Thử nới cổng lược "
    f"đồ trong bản sao giải nén của mã cũ: mã cũ khởi động được nhưng ba phép thử vẫn lỗi vì hai khác biệt chưa giải thích, nên hoàn nguyên và ghi lại. Viết báo cáo tám câu ở lưu trữ "
    f"phần A; thêm AD-45. Không đổi mã; mọi thay đổi nằm trong commit ghi sổ của lượt này, HEAD trước lượt `{BEFORE[:8]}`. Bộ test xong lúc {full_end}, nhưng phiên kết thúc lượt khi nó "
    f"còn chạy nền và chỉ được tiếp tục lúc 18:42, nên khóa bị giữ quá hai giờ. {model_note} |")
replace_row(rows, "| Lịch |",
    f"| Lịch | Đang bật (lần kiểm gần nhất 11/12/2026 lúc {checked}: lời gọi vẫn trùng khít với bản sao). Ba lượt định kỳ đầu có tiến triển đã điền đủ ba cột và kết luận ở lưu trữ "
    f"phần F; {WORDS[PRODUCTIVE]} lượt có tiến triển tính đến lượt này; {WORDS.get(busy_total, busy_total)} lượt không có khóa ({busy_kinds}); lượt kế bắt đầu bằng review 8 |")
replace_row(rows, "| Sàn test |",
    f"| Sàn test | Mặc định (SQLite), đo ở lượt 14:39 trên cây mã đúng bằng commit `{FLOOR}`, không chạy lại trong lượt này vì không đổi mã: 949 phép thử thu thập, 614 đạt, 335 bỏ qua, "
    f"0 lỗi, 0 xfail, 43 subtest đạt (389,77 s). Cùng bộ, có nhánh PostgreSQL (`AMC_TEST_PG=1`), lược đồ 27, trên cùng cây mã, đo ở lượt này: {full_result}; ba phép thử lỗi là AD-44. "
    "Bộ mặc định chỉ thu thập tệp theo mẫu `test_*.py`; phép thử hành trình như `tests/browser_strategy_qa_share.py` phải chạy đích danh với lab (AD-38). Phân loại phép thử bỏ qua ở "
    "[`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md) |")
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", f"| Lượt đã lấy khóa, tính dồn | {PRODUCTIVE} | Không |")
replace_row(rows, "| Trong đó có tiến triển |", f"| Trong đó có tiến triển | {PRODUCTIVE} | Không |")
replace_row(rows, "| Lượt BUSY hoặc BLOCKED: không có khóa |", f"| Lượt BUSY hoặc BLOCKED: không có khóa | {busy_total} | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", f"| Lượt có tiến triển từ review 8 gần nhất | {PRODUCTIVE} | Sau một lần review 8 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", f"| Lượt có tiến triển từ lần rà 32 gần nhất | {PRODUCTIVE} | Chỉ sau một lần rà 32; review 8 không đổi số này |")
replace_row(rows, "**Checkpoint cho lượt kế (ghi lúc 15:48 ngày 11/12/2026).**",
    f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: review quản trị đầu lượt, theo đoạn «Review quản trị» ở mục 5: công việc đã tạo giá trị gì; bao nhiêu thời "
    "gian đã dùng; vấn đề nào lặp lại; có đang làm quá phức tạp không; có đang đào sâu một trường hợp không; chức năng quan trọng nào đang bị bỏ; test nào chỉ chứng minh fixture; có thể "
    "đơn giản hóa không; có cần chuyển trọng tâm không. Viết kết luận vào lưu trữ phần A, rồi đặt lại bộ đếm «lượt có tiến triển từ review 8». Sau đó lập phiếu cho AD-25. Không có thao "
    "tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27. Giữ bài học của lượt 14:39: sau khi đổi migration hoặc chính sách, "
    "chạy nhánh PostgreSQL của vùng bị ảnh hưởng trước khi đóng hạng mục; cột JSON của ORM nhận `None` thành JSON null; phép thử chạy mã của revision lịch sử chỉ chạy trên lược đồ mà "
    "revision đó nhận. Bài học của lượt 15:53: một phép thử chạy mã cũ có thể đỏ vì nhiều lớp; nới một lớp rồi thấy lớp khác thì dừng, ghi lại, chứ không commit phép thử nửa vời. "
    f"Và không kết thúc lượt khi còn việc nợ: phiên dừng khi bộ test còn chạy nền, khóa bị quá hai giờ và lượt định kỳ 18:41 chỉ được báo BLOCKED. Khi có việc chạy nền, chờ nó trong "
    "vòng lặp có giới hạn tới khi xong rồi mới làm bước tiếp. "
    "Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Việc review và lập phiếu không cần mô hình; AD-25 cần ngân sách mô hình trong phiếu trước khi gọi.")

edit_cells(rows, "| AD-44 |", 4,
           c2="5 · Ba phép thử chạy mã của revision lịch sử không chạy trên lược đồ 27: mã cũ từ chối khởi động ở cổng lược đồ. Lượt 15:53 thử nới cổng trong bản sao giải nén: mã cũ "
              "khởi động được, nhưng ba phép thử vẫn lỗi vì hai khác biệt chưa giải thích (plan do mã cũ tạo ra có `intake_contract`; lần ghi landing của mã cũ không bị từ chối bằng "
              "`55000`). Bước kế: chạy lại với bản sao đã nới cổng trên một cơ sở dữ liệu trống ở lược đồ 27 để tách nguyên nhân môi trường khỏi mã",
           c3="Mỗi phép thử đạt trên PostgreSQL và nêu rõ cách xử lý cổng lược đồ của mã lịch sử; bộ PostgreSQL đầy đủ không còn lỗi")
at = row_index(rows, "| AD-44 |") + 1
rows[at:at] = [
    "| AD-45 | 2 · Hệ quả triển khai của lược đồ 27: mã hiện tại chỉ nhận đúng lược đồ 27, các bản trước đó nhận tới 26, nên một lần nâng cấp phải dừng bản cũ trước khi migrate; "
    "thời lược đồ 26 mã khi đó nhận cả 25 lẫn 26 nên nâng cấp lần lượt được | Tài liệu triển khai nêu đúng thứ tự và lý do; nếu chọn hỗ trợ cả 26 và 27 trong thời gian chuyển thì có "
    "phép thử khởi động và chia sẻ trên cả hai lược đồ | OPEN |",
]
i = row_index(rows, "**Phụ thuộc.**")
rows[i] = rows[i] + " AD-45 nên được quyết trước khi chuẩn bị phát hành (AD-24)."
i = row_index(rows, "**Backlog động.**")
rows[i:i] = [
    "**Ghi chú khi chốt M1 (11/12/2026).** AD-04 đưa chính sách chèn `review_plan_context` của PostgreSQL vào ma trận phép thử âm ở cấp SQL (khối sai digest, thiếu trường, thừa khóa); "
    "AD-05 viết phép thử đó. AD-39, AD-40, AD-42 là việc còn thiếu của luồng truy nguồn và bàn giao; AD-41 là nợ kiểm tra nâng cấp; AD-43 và AD-44 sinh ra từ lần chạy bộ PostgreSQL đầy "
    "đủ đầu tiên sau lược đồ 27; AD-45 sinh ra khi tìm cách sửa AD-44.",
    "",
]
status, codes = Counter(), []
for line in rows:
    found = re.match(r"^\| (AD-[0-9A-Z]+) \|", line)
    if found:
        codes.append(found.group(1))
        status[cells_of(line)[-1].strip()] += 1
assert len(codes) == len(set(codes)) == 46 and status["DONE"] == 6, (len(codes), status)

start = row_index(rows, "### M1 · Chốt milestone M1 (lần hai)")
end = row_index(rows, "### Chưa có phiếu đang mở")
brief = rows[start:end]
rows[start:end] = []
replace_row(rows, "Không có phiếu đang mở. AD-02, AD-03, AD-43 và phiếu của lượt 14:39 đã đóng;",
    "Không có phiếu đang mở. AD-02, AD-03, AD-43, phiếu của lượt 14:39 và phiếu chốt M1 đã đóng; phiếu của chúng ở lưu trữ phần E. Lượt kế bắt đầu bằng review quản trị, rồi lập phiếu "
    "15 trường cho AD-25 trước khi gọi mô hình.")
replace_row(rows, "**M1 chưa chốt (ghi lúc ",
    f"**M1 chốt lúc {AT} ngày 11/12/2026 ở mức L3 trong phòng lab.** Ba hạng mục đạt tín hiệu; báo cáo tám câu ở lưu trữ phần A. Trong lúc chốt đã lộ và sửa một hồi quy của chính AD-02 "
    "(AD-43, lượt 14:39). Việc còn lại của luồng: AD-39, AD-40, AD-42; ba phép thử chạy mã của revision lịch sử còn đỏ trên lược đồ 27 (AD-44); hệ quả triển khai của lược đồ 27 (AD-45). "
    "Từ lúc chốt, việc hiện tại là M2, bắt đầu bằng review quản trị rồi AD-25.")

edit_cells(rows, "| Ba phép thử chạy mã của revision lịch sử không khởi động được trên lược đồ 27", 4,
           c4="Mở. Lượt 15:53 thử nới cổng lược đồ trong bản sao giải nén: hết lỗi khởi động, nhưng ba phép thử vẫn lỗi vì hai khác biệt chưa giải thích (AD-44)")
edit_cells(rows, "| Từ lược đồ 27, cổng khởi động và công cụ migration chỉ nhận đúng lược đồ 27", 4,
           c3="Vòng tự động (AD-44, AD-41, AD-45; trước khi kết thúc giai đoạn)",
           c4=f"Bộ PostgreSQL đầy đủ trên cây có sửa AD-43, đo ở lượt 15:53: {full_result}; ba phép thử còn lại là AD-44. `tests/check_*` còn nợ (AD-41); thứ tự nâng cấp là AD-45")
edit_cells(rows, "| Đóng M1 dễ bị đọc thành", 4,
           c4="Đã ghi ở báo cáo M1, Roadmap và Handoff; Business-accepted Marketing Work Units = 0")
i = row_index(rows, "| Chưa có lượt định kỳ nào làm việc tới nơi;")
rows[i:i] = [
    "| Lược đồ 27 cần dừng bản cũ trước khi migrate: mã hiện tại chỉ nhận đúng 27, mã trước đó nhận tới 26. Thời lược đồ 26, mã khi đó nhận cả 25 lẫn 26 nên nâng cấp lần lượt được | Một "
    "lần triển khai nâng cấp làm sai thứ tự sẽ để lại bản cũ không khởi động được, hoặc bản mới từ chối khởi động | Vòng tự động (AD-45); chủ dự án quyết nếu cần giữ khả năng nâng cấp lần "
    "lượt | Mở |",
]
replace_row(rows, "| Giai đoạn |", "| Giai đoạn | 3 · Sản phẩm marketing lõi (luồng Mộc; M1 đã chốt ở L3; hiện tại M2 năng lực AI) |")
replace_row(rows, "| Hạng mục của vòng tự động |",
    f"| Hạng mục của vòng tự động | {len(codes)} hạng mục ({codes[0]} đến {codes[-1]}): DONE {status['DONE']}, OPEN {status['OPEN']}, IN_PROGRESS 0, BLOCKED 0 |")
replace_row(rows, "| Kiểm thử |",
    f"| Kiểm thử | Mặc định 949 phép thử trên SQLite: 614 đạt, 335 bỏ qua, 0 lỗi, 0 xfail. Cùng bộ có nhánh PostgreSQL, lược đồ 27, trên cây có sửa AD-43: {full_result}; ba phép thử lỗi là "
    "AD-44. Cả 335 phép bỏ qua cần PostgreSQL. Phân loại ở [`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md). Phép thử hành trình `browser_*.py` không thuộc bộ mặc định (AD-38) |")
replace_row(rows, "| Hành trình end-to-end |",
    "| Hành trình end-to-end | Một luồng đã chạy tới trang người nhận thử nghiệm ở L3 (chiếu 13:44 ngày 11/12/2026) và được kiểm lại bằng công cụ chuỗi truy nguồn; khách chưa duyệt, trạng "
    "thái run chưa khép. Bản đồ mười hành trình: AD-31 |")
replace_row(rows, "| Giá trị đang tạo |",
    "| Giá trị đang tạo | Kiểm chứng được, trong lab, chuỗi truy nguồn và bàn giao của một tài liệu Strategy tới người nhận thử nghiệm, kiểm lại được bằng một câu lệnh; năng lực AI và giá "
    "trị cho doanh nghiệp ngoài lab chưa chứng minh |")
at = row_index(rows, "| Chi phí AI |")
assert rows[at].endswith(" |") and "15:53" not in rows[at]
rows[at] = rows[at][:-2] + f" Lượt 15:53: {model_note}. |"
replace_row(rows, "| Kế tiếp |",
    "| Kế tiếp | Review quản trị đầu lượt kế (lượt thứ 8 đã dùng hết bộ đếm), ghi kết luận vào lưu trữ phần A; rồi AD-25: đo độ ổn định của WF-03 trên cùng một brief, lập phiếu và ghi ngân "
    "sách mô hình trước khi gọi. Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")
save("docs/AMC-AUTO-DEV-LEDGER.md", eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = old_archive
eol = eol_of(archive)
rows = archive.split(eol)
header = row_index(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
report = [
    f"**Báo cáo đóng milestone M1 · chốt lúc {AT} ngày 11/12/2026 · mức L3 trong phòng lab, chưa nghiệm thu nghiệp vụ (L4).**",
    "",
    "Phạm vi đo: một tài liệu Strategy của fixture Hà Nội, từ kế hoạch đã duyệt v1 tới trang người nhận thử nghiệm. Mỗi câu dẫn bằng chứng hoặc ghi «chưa đo». Toàn bộ do một mô hình, một "
    "phiên tạo và tự kiểm; chưa có reviewer độc lập.",
    "",
    "**1. Người dùng nào được hưởng lợi?** Trong lab: nhân viên agency (bi tập, người ký độc lập, người duyệt QA đều là tài khoản thử nghiệm của tenant) và một người nhận thử nghiệm phía "
    "khách. Chưa có người dùng thật; chưa đo được ai ngoài lab hưởng lợi. Nguồn: `tests/browser_strategy_qa_share.py`; lưu trữ phần E, phiếu AD-02.",
    "",
    "**2. Họ có thể giao công việc gì cho AMC?** Một việc, đã chạy thật trong lab: từ một kế hoạch campaign đã duyệt (v1, 14 ngày), tạo tài liệu Strategy bằng một lượt chạy WF-03 trên mô "
    "hình ghim; rồi sửa bản, ký độc lập theo năm nhóm, duyệt QA, dựng bản cho khách, chia sẻ; người nhận mở được trang và thấy mục tiêu, kết quả cần đạt và thời hạn của kế hoạch. Nguồn: lưu "
    f"trữ phần E (AD-01, AD-02); `docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md`. Điều lệ đếm được trong repo: {len(modules)} module ({families}), {len(roles)} vai trò và {len(workflows)} workflow, "
    "tất cả `specification_only`. Bằng chứng của M1 đứng ở ba nhóm nghiệp vụ của phần F (nghiên cứu thị trường với WF-03; vận hành phòng marketing và agency: deliverable và bàn giao; tài "
    "khoản và phân quyền: quyền người nhận) và ở hành trình 9 của phần G («thuê AMC thực hiện một công việc marketing»). Bản đồ đủ 18 nhóm và 10 hành trình là việc của AD-10, AD-12, AD-31.",
    "",
    "**3. AMC thực hiện công việc đó như thế nào?** Chuỗi đã kiểm bằng id và digest thật: bản người nhận → tài liệu đã QA → quyết định QA (năm chữ ký) → lượt tạo (ba checkpoint, ba lần gọi "
    f"mô hình, trọng số đã ghim) → biên nhận xếp việc → commission → kế hoạch v1 đã duyệt: {chain['verified']} mắt xích khớp, {chain['mismatch']} lệch, đọc lại sau mỗi lần chạy bộ test lớn "
    "(`scripts/provenance_chain.py`). Phần nội dung: mô hình viết sáu trường cho ba nhóm nội bộ; bi tập thay cả sáu bằng đề xuất tất định của Studio trước khi QA; bản cho khách vì vậy không "
    "có chữ nào của mô hình.",
    "",
    "**4. Đầu ra có sử dụng được không?** Về kỹ thuật: có. Bản đúng digest đã QA; tải lại vẫn mở đúng; 1440, 820 và 390 px; sáng và tối; đi được bằng bàn phím. Về nghiệp vụ: chưa đo. Chưa có "
    "khách thật đọc; văn phong bản cho khách vẫn như báo cáo nội bộ; thước đo của lộ trình «một đầu ra đúng revision mà doanh nghiệp thực sự sử dụng và người có thẩm quyền tiếp nhận» vẫn "
    "bằng 0 (`docs/AMC-MASTER-INSTRUCTIONS.md` phần B). Chất lượng phần mô hình viết đã đo trong repo bằng AI: 0/8 bản của model trình diễn dùng được ngay trên tám brief khi hai agent "
    "chuyên môn chấm mù (bản tất định 2/8), và 0/10 trên mười brief đại diện theo AI đánh giá (`docs/evaluation/c3-product-v2/RESULTS.md`, `docs/evaluation/C3-QUALITY-RESULTS.md`); "
    "chưa có phiếu chấm của người làm marketing.",
    "",
    "**5. Có cần con người làm lại không?** Có, ở bước nội dung: cả sáu trường do mô hình viết đều bị thay. Chưa đo thời gian một bi tập thật cần để sửa. Các bước ký, QA và chia sẻ trong "
    "hành trình do kịch bản phép thử điều khiển tài khoản thử nghiệm, không phải người thật.",
    "",
    f"**6. Điều gì chưa được chứng minh?** (a) Năng lực AI: {len(roles)} vai trò vẫn `specification_only`; chưa đo ổn định (AD-25), chưa có benchmark (AD-34, AD-35). (b) Giá trị với người dùng "
    "thật và đa ngành: một fixture, một ngành (AD-31). (c) Quyền của người nhận: không mở được nội dung kế hoạch, không bình luận và duyệt được theo mặc định (AD-40, AD-42). (d) Trạng thái "
    "run sau chia sẻ và màn bàn giao nội bộ (AD-39). (e) Chính sách chèn khối kế hoạch chưa có phép thử âm ở cấp SQL (AD-04, AD-05). (f) Kiểm tra nâng cấp và phục hồi với lược đồ 27 (AD-41). "
    "(g) Chi phí và thời gian toàn hành trình (AD-32); pilot nghiệp vụ (XD-03). (h) Tương thích khi nâng cấp lên lược đồ 27: ba phép thử chạy mã của revision cũ còn đỏ. Nguyên nhân trực tiếp "
    "là mã cũ từ chối lược đồ 27 ở cổng lược đồ; nới cổng trong bản sao giải nén thì còn hai khác biệt chưa giải thích (AD-44). Hệ quả biết được: một lần nâng cấp phải dừng bản cũ trước "
    f"khi migrate (AD-45). Số đo của lượt này: bộ mặc định có nhánh PostgreSQL, lược đồ 27, trên cây có sửa AD-43: {full_result}.",
    "",
    f"**7. Chi phí thực hiện là bao nhiêu?** Phí nhà cung cấp mô hình: 0 (mô hình ghim chạy qua loopback). Mô hình: {calls} lần gọi tính đến lúc chốt, khớp số khối sinh trong nhật ký "
    f"container mô hình; token đã ghi {num(tokens_in)} vào, {num(tokens_out)} ra (thiếu số của một run lúc 12:57). Thời gian phát triển: sáu lượt định kỳ có tiến triển của ba hạng mục M1 cộng "
    f"lại {milestone_minutes} phút; hai lượt chốt M1: lượt 14:39 mất {first_closure} phút, lượt này từ 15:53 tới {AT}, trong đó khoảng {IDLE_MINUTES} phút ({IDLE}) phiên đứng yên, "
    f"không làm việc; mười lượt có ghi giờ trước lượt này cộng lại {ledger_minutes} phút. Các "
    "số này là giờ ghi ở lưu trữ phần A, không phải giờ làm việc của người. Chi phí token của phiên AI điều hành: chưa đo.",
    "",
    "**8. Còn thiếu gì để khách hàng thực sự sử dụng?** (a) Triển khai production: cổng phát hành vẫn NO-GO, các mục R71-01, R60-03, R64-02, R70-01 còn mở (`docs/SECURITY_AND_GA_BLOCKERS.md`); "
    "chưa có quyền triển khai (XD-03 đến XD-05 ở mục 10). (b) Người dùng thật và pilot nghiệp vụ (L4); hồ sơ người nghiệm thu chưa kiểm kê (AD-32). (c) Phần việc của AI còn phải làm lại bởi "
    "người (AD-25, AD-34 đến AD-36; XD-02). (d) Vòng khách duyệt chưa chạy (AD-42). (e) Bảo mật bắt buộc (AD-04, AD-05) và bốn module sandbox (AD-06 đến AD-09). (f) Sao lưu ngoài ổ đĩa và đẩy "
    "`main` lên GitHub (XD-01; chủ dự án). (g) Giám sát, vận hành, giấy phép (AD-14 đến AD-19). (h) Quy trình nâng cấp lên lược đồ 27 chưa viết (AD-45).",
    "",
    "**Kết luận.** M1 đạt ở L3 trong phạm vi một fixture: chuỗi truy nguồn và bàn giao chạy được và kiểm lại được bằng một câu lệnh. Trong lúc chốt đã lộ và sửa một hồi quy của chính migration "
    "của milestone (AD-43). Sản phẩm chưa chứng minh năng lực AI hay giá trị với người dùng thật. Trọng tâm kế tiếp là M2, bắt đầu bằng review quản trị rồi AD-25.",
    "",
    f"**Thách thức dành cho người phản biện ở mức milestone.** (1) Một mô hình, một phiên; chưa có reviewer độc lập. (2) Một fixture, một ngành. (3) «Chốt» nghĩa là ba hạng mục đạt tín hiệu ở "
    "L3, không phải khách hàng đã nhận bàn giao. (4) Ký, QA và chia sẻ do kịch bản phép thử điều khiển. (5) Bản giao cho khách không có chữ nào của mô hình. (6) Số phút là giờ ghi sổ. "
    f"(7) Bộ PostgreSQL đầy đủ trên cây cuối vẫn còn {num(f_failed)} phép thử đỏ (AD-44). (8) Hồi quy của chính migration này tồn tại trên `main` hơn 100 phút vì lượt 13:13 không chạy nhánh "
    "PostgreSQL. (9) Bộ PostgreSQL đầy đủ chạy trên cơ sở dữ liệu lab có sẵn dữ liệu hành trình, không phải cơ sở dữ liệu trống như CI. (10) Lượt này đóng M1 và chuyển sang đo mô hình trong "
    f"khi văn phong bản cho khách vẫn chưa sửa. (11) Lượt này giữ khóa gần ba giờ, trong đó khoảng {IDLE_MINUTES} phút phiên không làm việc; lượt định kỳ 18:41 vì thế chỉ được báo BLOCKED.",
    "",
]
rows[header:header] = report
header += len(report)
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 15:53 đến {AT} (khi ghi sổ; trong đó {IDLE} phiên đứng yên) | M1 | Chốt M1 ở L3; báo cáo tám câu ngay trên dòng này. Lập phiếu trước khi làm. AD-44: chạy lại ba phép thử (đỏ, `{red}`); thêm helper nới "
    f"cổng lược đồ trong bản sao giải nén của mã cũ, chạy lại (`{widened}`): hết lỗi khởi động nhưng lộ hai khác biệt chưa giải thích, nên hoàn nguyên thay đổi, lưu bản nháp ở "
    f"`$W/tmp/m1b-ad44-attempt.diff`. Thêm AD-45 (thứ tự nâng cấp lên lược đồ 27). Không đổi mã, không gọi mô hình, không đổi nguồn đóng băng, fingerprint không đổi. {busy_note}"
    f"Đọc lại chuỗi truy nguồn sau bộ test: {chain['verified']} khớp, {chain['missing']} thiếu, {chain['mismatch']} lệch. | Không có commit mã; HEAD trước lượt `{BEFORE[:8]}`, mọi thay đổi "
    f"nằm trong commit ghi sổ của dòng này | ruff sạch (`$W/logs/M1b-ruff.log`). Bộ mặc định có nhánh PostgreSQL trên cây mã của `{FLOOR[:8]}`, lược đồ 27: `{full}`, mã thoát {full_exit} "
    f"(`$W/logs/M1b-pg-full.log`). {model_note}. | Review quản trị, rồi AD-25 (lập phiếu, ghi ngân sách mô hình) |")]
header = row_index(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [
    f"| 2026-12-11 | Lượt định kỳ 18:41 gặp khóa của chính lượt 15:53 đã quá hai giờ: ghi một dòng BLOCKED theo quy tắc, rồi chính lượt giữ khóa kết thúc nốt việc của mình trong cùng lượt gọi "
    f"và nhả khóa bằng token của mình; không gọi run-revoke | Khóa do chính phiên này giữ; việc dở chỉ còn ghi sổ, sao lưu, nhả khóa; chờ xác nhận thu hồi thì lượt 15:53 không bao giờ tự kết "
    f"thúc và mọi lượt kế tiếp đều BLOCKED. Nguyên nhân gốc: phiên kết thúc lượt khi bộ test còn chạy nền (đứng yên {IDLE}) | Chỉ báo BLOCKED rồi không làm gì, chờ chủ dự án xác nhận thu "
    "hồi; hoặc gọi run-revoke (cấm) | Đây là xử lý cho một lỗi vận hành của chính phiên, không phải tiền lệ cho khóa của phiên khác hay của người khác; số phút của "
    "lượt này bị phình ra vì thời gian đứng yên | Vòng tự động, lượt 15:53; chủ dự án có thể bác |",
    f"| 2026-12-11 | Chốt M1 ở L3 khi bộ PostgreSQL đầy đủ trên cây cuối còn đúng ba phép thử đỏ (AD-44), và ghi hệ quả thứ tự nâng cấp thành AD-45 | Ba hạng mục của M1 đạt tín hiệu; chuỗi "
    f"truy nguồn kiểm lại được; bộ PostgreSQL đầy đủ đã chạy trên cây có sửa và chỉ còn lỗi đã biết, có nguyên nhân trực tiếp và hạng mục; việc còn thiếu đã ghi thành AD-39 đến AD-45; điều "
    f"lệ không đổi ({len(modules)}/{len(roles)}/{len(workflows)}) | Giữ M1 mở tới khi xong AD-44 và AD-45; hoặc đánh dấu ba phép thử đó là bỏ qua để bộ test xanh | Báo cáo M1 dễ bị đọc thành "
    "năng lực AI đã chứng minh; tương thích khi nâng cấp và thứ tự nâng cấp chưa được chứng minh; hành trình có mô hình chưa chạy lại trên chính sách đã sửa | Vòng tự động, lượt 15:53; chủ "
    "dự án có thể bác |",
    "| 2026-12-11 | Hoàn nguyên thay đổi thử nghiệm cho AD-44 (helper nới cổng lược đồ của bản sao mã cũ), không commit | Nới cổng làm mã cũ khởi động được nhưng ba phép thử vẫn lỗi vì hai "
    "khác biệt chưa giải thích; commit một nửa sửa sẽ để lại phép thử đỏ không rõ nghĩa và một helper chưa chứng minh được giá trị | Giữ helper trong cây và đánh dấu ba phép thử là đang "
    "sửa; hoặc nới tiếp các xác luận để test xanh | Nguyên nhân hai khác biệt chưa biết là môi trường (dữ liệu lab, release đã phát hành) hay mã; có thể là mất tương thích thật | Vòng tự "
    "động, lượt 15:53; chủ dự án có thể bác |",
]
header = row_index(rows, "| Bộ test | Kết quả |")
assert rows[header + 1] == "|---|---|"
rows[header + 2:header + 2] = [
    f"| Mặc định có nhánh PostgreSQL (`AMC_TEST_PG=1`) trên lược đồ 27, cơ sở dữ liệu lab; cây mã của commit `{FLOOR[:8]}` (HEAD `{BEFORE[:8]}`), sau khi sửa chính sách ở AD-43 | "
    f"{full_result}; `{full}`; mã thoát {full_exit}. Ba phép thử lỗi là AD-44. Log `$W/logs/M1b-pg-full.log`, `$W/logs/M1b-pg-full.xml` |",
    f"| Ba phép thử của AD-44 trên PostgreSQL lab, cây không đổi | Trước khi thử: `{red}` ({seconds(red_secs)} s), cả ba báo `{GUARD}`. Với bản sao mã cũ đã nới cổng lược đồ: `{widened}` "
    f"({seconds(widened_secs)} s), hết lỗi khởi động, còn hai khác biệt chưa giải thích. Log `$W/logs/M1b-ad44-red.log`, `$W/logs/M1b-ad44-after-widening.log` |",
]
part_f = row_index(rows, "## F. Kiểm chứng lịch tự động")
brief_text = brief[:]
replace_row(brief_text, "| 6. Scope |",
    f"| 6. Scope | Đã xong: (2) bộ mặc định có nhánh PostgreSQL đầy đủ trên cây cuối: {full_result}; (3) báo cáo tám câu ở phần A; (4) AD-45; (5) cập nhật sổ. Chưa xong: (1) AD-44, thử "
    "rồi hoàn nguyên, ghi lại hai khác biệt mới |")
replace_row(brief_text, "| 10. Acceptance criteria |",
    f"| 10. Acceptance criteria | M1: đạt theo hai đoạn ở mục 9, báo cáo tám câu ở phần A; việc còn thiếu có hạng mục (AD-39 đến AD-45). AD-44: chưa đạt, ba phép thử vẫn đỏ trên lược đồ 27 |")
replace_row(brief_text, "| 14. Required evidence |",
    "| 14. Required evidence | `$W/logs/M1b-pg-full.log` và `M1b-pg-full.xml`; `$W/logs/M1b-ad44-red.log`, `M1b-ad44-after-widening.log`; `$W/tmp/m1b-ad44-attempt.diff`; "
    "`$W/evidence/M1/chain-*.json`; `close-receipt.txt`. |")
rows[part_f:part_f] = [
    brief_text[0],
    "",
    f"Đóng ở lượt định kỳ 15:53 ngày 11/12/2026. Mức đạt: M1 chốt ở L3 trong phòng lab; không phải nghiệm thu nghiệp vụ. AD-44 còn mở. Không có commit mã. Khóa được giữ tới {AT} vì phiên đứng yên {IDLE}.",
    "",
    *brief_text[1:],
    "",
    f"**Thách thức dành cho người phản biện.** (1) M1 được chốt khi bộ PostgreSQL đầy đủ vẫn còn {num(f_failed)} phép thử đỏ; chúng có nguyên nhân trực tiếp và hạng mục, nhưng có nghĩa là "
    "khả năng nâng cấp lên lược đồ 27 chưa được chứng minh. (2) Báo cáo tám câu do chính phiên làm việc tự viết, tự kiểm. (3) «Chưa đo» ở câu 4 nghĩa là chưa có khách thật đọc, không phải "
    "đầu ra tốt. (4) Hành trình có mô hình chưa chạy lại trên chính sách đã sửa ở AD-43. (5) Thử nghiệm AD-44 được hoàn nguyên nên trong repo không còn dấu vết; bằng chứng chỉ ở log và bản "
    "nháp ngoài repo. (6) Bộ PostgreSQL đầy đủ chạy trên cơ sở dữ liệu lab có sẵn dữ liệu hành trình. (7) Một dòng mốc «M1 đã chốt» thêm vào Roadmap và Handoff; đọc thành PASS_DEV là đọc sai.",
    "",
]
save("docs/AMC-AUTO-DEV-ARCHIVE.md", eol.join(rows))

# --- roadmap and handoff ----------------------------------------------------------------------
milestone_line = (f"**11/12/2026 · Milestone M1 chốt ở L3 trong lab, chưa PASS_DEV.** Ba hạng mục AD-01, AD-02, AD-03 đạt tín hiệu; báo cáo tám câu ở "
                  "[lưu trữ phần A](docs/AMC-AUTO-DEV-ARCHIVE.md). Trong lúc chốt đã lộ và sửa một hồi quy chia sẻ trên PostgreSQL (AD-43). Việc còn lại: "
                  "AD-39, AD-40, AD-42, AD-44, AD-45; năng lực AI chưa chứng minh; Business-accepted Marketing Work Units = 0.")
for name, anchor in (("docs/AMC-ROADMAP.md", "**11/12/2026 · Đã chạy trong lab tới L3, chưa PASS_DEV.**"),
                     ("HANDOFF.md", "**11/12/2026 · Truy nguồn tài liệu Strategy Hà Nội: đã chạy trong lab tới L3, chưa PASS_DEV.**")):
    text = load(name)
    eol = eol_of(text)
    assert text.count(anchor) == 1, name
    # The roadmap lives in docs/ next to the archive, so there the sibling is linked without the folder prefix.
    line = milestone_line.replace("(docs/AMC-AUTO-DEV-ARCHIVE.md)", "(AMC-AUTO-DEV-ARCHIVE.md)") if name.startswith("docs/") else milestone_line
    text = text.replace(anchor, line + eol + eol + anchor)
    save(name, text)
if not DRY:
    folded_path.write_text(f"{folded + len(unfolded)}\n")
print("dry run complete" if DRY else "written", "| full:", full, "| red:", red, "| widened:", widened, "| items", len(codes), dict(status),
      "| minutes", milestone_minutes, first_closure, ledger_minutes, "| busy", busy_total, stalls)
