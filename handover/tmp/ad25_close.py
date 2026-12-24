"""Close AD-25 in the ledger and archive: record the ninth scheduled run.

Usage: ad25_close.py <repo> <W> <code commit short> <AT> [--dry]
Run after the code commit: the working tree then holds only the AD-25 brief patch in the ledger.
"""

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO, W, CODE, AT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
DRY = "--dry" in sys.argv[5:]
LOGS, EVIDENCE = W / "logs", W / "evidence" / "AD-25"
OPENING = "5f4ccd4"
M1_RUN = "run9-2026-12-11T1922"
CODE_FILES = sorted(["scripts/strategy_stability.py", "tests/browser_strategy_model_return.py", "tests/browser_strategy_stability.py",
                     "tests/test_strategy_stability.py"])


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, check=True, encoding="utf-8").stdout


def log(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


def load(name):
    with open(REPO / name, newline="") as handle:
        return handle.read()


def head_lines(name):
    return set(git("show", f"HEAD:{name}").splitlines())


def save(name, text):
    old = head_lines(name)
    for line in text.splitlines():
        assert not line.startswith("|") or line.endswith("|"), line[:80]
        # A lower-case placeholder left on a new or changed line means a literal lost its f prefix.
        if line not in old:
            assert not re.search(r"\{[a-z_]+\}", line), line[:120]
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


def edit_cells(rows, prefix, count, **changes):
    i = row_index(rows, prefix)
    cells = rows[i].rstrip("\r").strip("|").split("|")
    assert len(cells) == count, (prefix, len(cells))
    for key, value in changes.items():
        cells[int(key[1:]) - 1] = f" {value} "  # keys are 1-based cell numbers
    rows[i] = "|" + "|".join(cells) + "|"


def num(value):
    return f"{int(value):,}".replace(",", " ")


def seconds(value):
    return value.replace(".", ",")


def summary_of(text):
    line = next(candidate.strip().strip("= ").strip() for candidate in reversed(text.split("\n"))
                if re.search(r"\d+ passed|\d+ failed", candidate) and re.search(r" in [\d.]+s", candidate))
    return line, re.search(r" in ([\d.]+s)", line).group(1)


# --- facts ------------------------------------------------------------------------------------
assert git("rev-parse", "HEAD").strip().startswith(CODE) and git("rev-parse", "HEAD~1").strip().startswith(OPENING)
assert sorted(git("show", "--name-only", "--format=", "HEAD").split()) == CODE_FILES, git("show", "--name-only", "--format=", "HEAD")
assert [line[3:].strip() for line in git("status", "--short").splitlines()] == ["docs/AMC-AUTO-DEV-LEDGER.md"]
assert "All checks passed!" in log("AD-25-ruff.log")
auto = log("AD-25-automation-check.log")
assert auto.count("IDENTICAL") == 1 and "DIFFERENT" not in auto and "status: paused" in auto
paused = re.search(r"enabled: (\d) \| status: (\w+)", auto).groups()

default = log("AD-25-default.log")
first = default.split("\n")[0]
assert f"tree {OPENING[:7]} uncommitted=5" in first, first  # measured on the tree that became the code commit
floor, floor_secs = summary_of(default)
assert int(re.search(r"pytest exit=(\d+)", default).group(1)) == 0
d_passed, d_skipped = int(re.search(r"(\d+) passed", floor).group(1)), int(re.search(r"(\d+) skipped", floor).group(1))
found = re.search(r"(\d+) subtests passed", floor)
d_subtests = int(found.group(1)) if found else 0
assert d_passed >= 618 and d_skipped == 335 and " failed" not in floor and " xfail" not in floor, floor
floor_result = f"{num(d_passed + d_skipped)} phép thử thu thập, {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail, {num(d_subtests)} subtest đạt ({seconds(floor_secs)} s)"

journeys = {name: summary_of(log(f"AD-25-{name}.log")) for name in ("journey-1", "journey-2", "m1-journey")}
assert all(int(re.search(r"(\d+) passed", line).group(1)) == 1 and "failed" not in line for line, _ in journeys.values())
assert all(f"pytest exit=0" in log(f"AD-25-{name}.log") for name in journeys)

summary = json.loads((EVIDENCE / "summary.json").read_text(encoding="utf-8"))
runs = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(EVIDENCE.glob("run-*.json"), key=lambda item: int(item.stem.split("-")[1]))]
assert summary["runs"] == len(runs) == 5 and summary["completed"] == 5 and summary["attempts"] == 15 and summary["failed_attempts"] == 0
review, agreement, latency = summary["review"], summary["agreement"], summary["latency_s"]
assert review["needs_edit"] == 5 and review["quality_issues"] == 5 and review["quality_issue_reasons"] == {"repetition": 5}
assert review["findings_by_outcome"] == {"editorial": 20, "unresolved": 30, "verified": 35}
modelled = sorted(name for name in agreement["distinct_values"] if name.split(".", 1)[1] not in ("source_ids",))
staff_written = sorted({f"{group}.{field}" for run in runs for group, fields in run["studio"]["groups"].items() for field in fields
                        if f"{group}.{field}" not in run["editorial_fields"]})
assert len(staff_written) == 6 and all(run["editorial_fields"] == runs[0]["editorial_fields"] for run in runs)
assert all(run["studio"]["groups"]["strategy"]["positioning"] == run["brief"]["objective"] == run["studio"]["groups"]["measurement"]["test_hypothesis"] for run in runs)
assert all(run["studio"]["groups"]["research"]["research_question"] == run["attempts"][0]["raw_output"]["primary_assignment"] for run in runs)
order = log("AD-25-fact-order.log").splitlines()
assert len(order) == 5 and "description" in order[0].split("facts=")[1].split("),")[0] and "price" in order[1].split("facts=")[1].split("),")[0]
first_fact = ["mô tả" if "description" in line.split("facts=")[1][:30] else "giá" for line in order]
groups = {fact: [str(i + 1) for i, value in enumerate(first_fact) if value == fact] for fact in ("mô tả", "giá")}
chain = re.search(r"counts: (\{.*\})", log("AD-25-chain-run9.log")).group(1)
assert chain == "{'verified': 13, 'missing': 3, 'mismatch': 0}"
m1 = json.loads((W / "evidence" / "AD-02" / M1_RUN / "after-run.json").read_text(encoding="utf-8"))
edited = json.loads((W / "evidence" / "AD-02" / M1_RUN / "edited.json").read_text(encoding="utf-8"))
m1_in, m1_out = sum(a["input_tokens"] for a in m1["attempts"]), sum(a["output_tokens"] for a in m1["attempts"])
assert len(m1["attempts"]) == 3 and len(edited["replaced"]) == 6
before, after = int(log("AD-25-model-before.txt").strip()), int(log("AD-25-model-after.txt").strip())
assert (before, after) == (33, 51)  # eighteen calls: fifteen measured, three for the M1 journey re-run
tokens_in, tokens_out = summary["tokens"]["in"] + m1_in, summary["tokens"]["out"] + m1_out
call = latency["per_call"]
per_run_tokens = sorted({(row["in"], row["out"]) for row in summary["tokens"]["per_run"]})
token_range = " và ".join(f"{num(a)} vào, {num(b)} ra" for a, b in per_run_tokens)
model_note = f"Mô hình ghim: {after - before} lần gọi (15 cho năm lần đo, 3 cho một lần chạy lại hành trình M1), {num(tokens_in)} token vào, {num(tokens_out)} token ra; số khối `prompt eval time` trong nhật ký container mô hình trước và sau lượt là {before} và {after}"
cost_note = f"Lượt 18:57 (AD-25): sáu run, {model_note[0].lower()}{model_note[1:]}."

# --- ledger -----------------------------------------------------------------------------------
ledger = load("docs/AMC-AUTO-DEV-LEDGER.md")
eol = eol_of(ledger)
rows = ledger.split(eol)
start, end = row_index(rows, "### AD-25 · Đo độ ổn định của WF-03"), row_index(rows, "### Chưa có phiếu đang mở")
brief = rows[start:end]
assert brief[2].startswith("Ưu tiên bậc 4") and len([line for line in brief if line.startswith("| ")]) == 16
del rows[start:end]
replace_row(rows, "Không có phiếu nào khác đang mở ngoài phiếu AD-25 ở trên.",
    "Không có phiếu đang mở. AD-02, AD-03, AD-25, AD-43, phiếu của lượt 14:39 và phiếu chốt M1 đã đóng; phiếu của chúng ở lưu trữ phần E. Lượt kế lập phiếu 15 trường cho AD-34 trước khi làm.")
replace_row(rows, "| Milestone |",
    f"| Milestone | M1 đã chốt ở L3 trong lab. M2 · năng lực AI đang làm: `AD-25` đóng ở L3 ở lượt 18:57 (năm lần chạy WF-03 trên cùng một nội dung brief). Kế tiếp `AD-34` → `AD-46` → `AD-35` → `AD-36` (mục 9) |")
replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | Không có hạng mục `IN_PROGRESS`. AD-25 đóng ở lượt 18:57 (DONE, L3 trong lab): năm lần chạy WF-03 trên cùng một nội dung brief, mọi lần trả về đầu được giữ. "
    f"5/5 run hoàn thành, 0 lần gọi lỗi; 5/5 bản phải sửa trước khi ký (một lỗi lặp trường và sáu câu bằng chứng chờ giải quyết ở mỗi bản); cả sáu trường do mô hình viết đều "
    f"khác đề xuất tất định của Studio ở cả năm lần. Có dụng cụ đo lặp lại được: `tests/browser_strategy_stability.py` và `scripts/strategy_stability.py` |")
replace_row(rows, "| Việc kế |",
    "| Việc kế | AD-34: kiểm kê tài sản đánh giá AI có sẵn (`docs/evaluation`, `tests/evaluation`, sổ năng lực) rồi lập bảng 21 tiêu chí ↔ dụng cụ có sẵn ↔ phần phải xây; lập phiếu 15 trường trước khi làm; "
    "không gọi mô hình khi phiếu chưa ghi ngân sách. Sau AD-34: AD-46 (quyết định thứ tự dữ kiện, kèm phép thử) rồi AD-35. Kế thừa: AD-44 (chạy lại ba phép thử trên một cơ sở dữ liệu trống ở lược đồ 27); "
    "phép thử âm ở cấp SQL cho chính sách (AD-04, AD-05); `tests/check_*` với lược đồ 27 (AD-41); thứ tự nâng cấp (AD-45). Lưu ý vận hành: ứng dụng đang báo lịch tạm dừng (dòng «Lịch»); lượt kế chỉ diễn ra khi chủ dự án bật lại |")
replace_row(rows, "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 18:57 đến {AT}: review quản trị sau 8 lượt (lưu trữ phần A); đóng AD-25 ở L3. Năm lần chạy WF-03: {summary['completed']}/5 hoàn thành, {summary['attempts']} lần gọi, 0 lỗi; "
    f"{num(summary['tokens']['in'])} token vào, {num(summary['tokens']['out'])} token ra; mỗi run {token_range}; độ trễ một lần gọi {seconds(str(call['min']))} đến {seconds(str(call['max']))} giây "
    f"(trung bình {seconds(str(call['mean']))}), cả run {seconds(str(latency['per_run']['min']))} đến {seconds(str(latency['per_run']['max']))} giây; 5/5 bản phải sửa. Đầu vào của nút research và strategy có hai phiên bản "
    f"(lượt {', '.join(groups['mô tả'])} đặt dữ kiện mô tả trước; lượt {', '.join(groups['giá'])} đặt giá trước) vì mã sản phẩm sắp dữ kiện theo mã hiệu revision (AD-46). Ba lần gọi còn lại của trần: chạy lại hành trình M1 có mô hình, đạt. "
    f"Commit mã `{CODE}`, cộng commit ghi sổ. {model_note} |")
replace_row(rows, "| Lịch |",
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 11/12/2026 lúc 19:25). Ứng dụng báo lịch đang tạm dừng (`enabled` {paused[0]}, trạng thái `{paused[1]}`), lần kiểm 16:02 còn chạy; vòng tự động không tự tạm dừng và không có công cụ bật lại. "
    f"Chủ dự án cần bật lại ở trang Automations nếu chưa có chủ ý. Chín lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 kế tiếp sau tám lượt có tiến triển nữa |")
replace_row(rows, "| Sàn test |",
    f"| Sàn test | Mặc định (SQLite), đo ở lượt 18:57 trên cây đúng bằng commit mã `{CODE}`: {floor_result}. So với sàn cũ (614 đạt, 335 bỏ qua): thêm bốn phép thử của hàm tóm tắt, không có phép thử nào bỏ qua thêm. "
    "Cùng bộ có nhánh PostgreSQL (`AMC_TEST_PG=1`), lược đồ 27: số đo gần nhất là của lượt 15:53 trên cây mã `00813faf` (944 đạt, 3 lỗi thuộc AD-44, 2 bỏ qua); lượt này không chạy lại vì mã sản phẩm không đổi. "
    "Phép thử hành trình `browser_*.py` không thuộc bộ mặc định (AD-38); trong lượt này chạy đích danh với lab và mô hình: `tests/browser_strategy_stability.py` "
    f"(`{journeys['journey-1'][0]}` cho lượt 1 đến 3, `{journeys['journey-2'][0]}` cho lượt 4 và 5) và `tests/browser_strategy_qa_share.py` (`{journeys['m1-journey'][0]}`). Phân loại phép thử bỏ qua ở [`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md) |")
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 9 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 9 | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 1 | Sau một lần review 8; review gần nhất ở đầu lượt 18:57 ngày 11/12/2026 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 9 | Chỉ sau một lần rà 32; review 8 không đổi số này |")
replace_row(rows, "**Checkpoint cho lượt kế (ghi lúc 18:50 ngày 11/12/2026).**",
    f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: AD-34 theo dòng «Việc kế». Bắt đầu bằng: đọc phần H của Master Instructions và kiểm kê `docs/evaluation`, `tests/evaluation`, "
    "`docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md` trước khi tạo mới; viết bảng 21 tiêu chí ↔ dụng cụ có sẵn ↔ phần phải xây; nguồn vào lưu trữ phần C. AD-34 là hạng mục nghiên cứu có phiếu: dành trọn lượt, không gọi mô hình nếu chưa ghi ngân sách. "
    "Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27. Bài học cần giữ: (1) bộ mặc định không thấy chính sách PostgreSQL; (2) cột JSON của ORM nhận `None` thành JSON null; "
    "(3) một phép thử chạy mã cũ có thể đỏ vì nhiều lớp; (4) không kết thúc lượt khi còn việc nợ; (5) script ghi sổ tự kiểm chỗ giữ còn sót trên dòng mới hoặc dòng đã đổi so với HEAD; (6) khi đo độ ổn định, băm cả phần đầu vào: "
    "ở đây hai phiên bản đầu vào dẫn tới một nguyên nhân ở mã (`sorted(claims)`). Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: xem dòng «Lịch»; nếu ứng dụng vẫn báo tạm dừng thì báo chủ dự án, không tự tạo lịch mới.")
replace_row(rows, "| AD-25 |",
    f"| AD-25 | 1 · Đo độ ổn định của WF-03 trên cùng một nội dung brief: năm lần chạy, giữ mọi lần trả về đầu. 5/5 run hoàn thành, 0 lần gọi lỗi, 15 lần gọi; 5/5 bản phải sửa trước khi ký; cả sáu trường do mô hình viết đều khác đề xuất tất định ở cả năm lần. "
    "Dụng cụ: `tests/browser_strategy_stability.py`, `scripts/strategy_stability.py` | Tỉ lệ hoàn thành, token, độ trễ, tỉ lệ bản phải sửa; không kết luận ổn định từ một lần | DONE |")
at = row_index(rows, "| AD-45 |") + 1
rows[at:at] = [
    "| AD-46 | 5 · Thứ tự dữ kiện trong snapshot đã duyệt theo mã hiệu revision (`sorted(claims)` ở `app/business_knowledge.py`), không theo thứ tự trong brief; cùng một nội dung brief cho hai cách đánh số F1, F2 và hai đầu vào mô hình khác nhau. "
    "Đo ở AD-25: lượt 1 và 3 đặt dữ kiện mô tả trước, lượt 2, 4 và 5 đặt giá trước; đầu ra của năm trường đổi theo | Có quyết định về thứ tự dữ kiện (theo brief hay theo mã hiệu) kèm phép thử; nếu đổi thứ tự thì đo lại trên bộ holdout trước khi ghi nhận | OPEN |",
]
i = row_index(rows, "**Phụ thuộc.**")
rows[i] = rows[i] + " AD-46 nên quyết trước AD-35, vì benchmark cần đầu vào tái lập được."
i = row_index(rows, "- AD-25: ít nhất ba lượt chạy WF-03 trên cùng một brief;")
rows[i] = rows[i] + f" Đạt ở lượt định kỳ 18:57 ngày 11/12/2026, mức L3 trong lab: năm lần chạy, 5/5 hoàn thành, 5/5 bản phải sửa; dụng cụ đo và số liệu ở lưu trữ phần D và E (`$W/evidence/AD-25`)."
replace_row(rows, "Đã có bằng chứng: plan v1 → brief → manifest → phiếu xếp việc → run",
    "Đã có bằng chứng: plan v1 → brief → manifest → phiếu xếp việc → run (`tests/browser_strategy_provenance.py`); worker pool thực thi run trên mô hình ghim, ba checkpoint, tài liệu `submitted` (`tests/browser_strategy_model_return.py`); sửa bản, ký độc lập, duyệt QA, bản cho khách, chia sẻ, trang nhận của khách mang khối kế hoạch v1 (`tests/browser_strategy_qa_share.py`; chạy lại trên chính sách đã sửa ở lượt 18:57, bằng chứng `$W/evidence/AD-02/" + M1_RUN + "`); chuỗi từ bản người nhận về kế hoạch được kiểm bằng công cụ (`scripts/provenance_chain.py`, 13 mắt xích khớp; `docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md`); báo cáo chốt milestone và đối chiếu điều lệ (lưu trữ phần A); đo độ ổn định năm lần chạy (`$W/evidence/AD-25/summary.json`). Chưa có: bảng tiêu chí và benchmark (AD-34, AD-35).")
edit_cells(rows, "| Quan sát ở AD-01: `test_hypothesis` của Strategy lặp nguyên văn mục tiêu của kế hoạch", 4,
           c4="Mở. Đo lại ở AD-25, năm lần chạy, 19:10 đến 19:14 ngày 11/12/2026: `test_hypothesis` lặp mục tiêu 5/5; `research_question` lặp `primary_assignment` của Director 5/5; cả sáu trường do mô hình viết khác đề xuất tất định 5/5")
edit_cells(rows, "| Model trình diễn Qwen2.5-0.5B cho đầu ra chưa đủ chất lượng nghề nghiệp", 4,
           c4="Mở. Đo ở AD-25: 5/5 bản trả về đầu phải sửa; 0 chữ của mô hình lọt vào bản cho khách")
at = row_index(rows, "| Lược đồ 27 cần dừng bản cũ trước khi migrate:")
rows[at + 1:at + 1] = [
    "| Cùng một nội dung brief cho hai đầu vào mô hình: dữ kiện trong snapshot được sắp theo mã hiệu revision (`sorted(claims)` ở `app/business_knowledge.py`), nên nhãn F1, F2 và đầu ra của năm trường đổi giữa các lần chạy (đo ở AD-25) | Tài liệu của cùng một brief đã duyệt không tái lập được; so sánh các lần chạy hoặc các model bị nhiễu bởi thứ tự không có nghĩa nghiệp vụ | Vòng tự động (AD-46) | Mở |",
]
replace_row(rows, "| Hạng mục của vòng tự động |",
    "| Hạng mục của vòng tự động | 47 hạng mục (AD-00 đến AD-46): DONE 7, OPEN 40, IN_PROGRESS 0, BLOCKED 0 |")
replace_row(rows, "| Kiểm thử |",
    f"| Kiểm thử | Mặc định {num(d_passed + d_skipped)} phép thử trên SQLite: {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail. Cùng bộ có nhánh PostgreSQL, lược đồ 27 (lượt 15:53, cây mã `00813faf`): 944 đạt, 3 lỗi thuộc AD-44, 2 bỏ qua. Cả 335 phép bỏ qua cần PostgreSQL. "
    "Phân loại ở [`AMC-TEST-SKIP-INVENTORY.md`](AMC-TEST-SKIP-INVENTORY.md). Phép thử hành trình `browser_*.py` không thuộc bộ mặc định (AD-38) |")
i = row_index(rows, "| Chất lượng đầu ra |")
rows[i] = rows[i].rstrip("\r")[:-1].rstrip() + f" Đo trên năm lần chạy của AD-25 (2026-12-11): 5/5 bản trả về đầu phải sửa; mỗi bản một lỗi lặp trường và sáu câu bằng chứng chờ giải quyết; 5/11 trường của bản nội bộ đã đúng bằng đề xuất tất định, 6/6 trường do mô hình viết thì khác. |"
i = row_index(rows, "| Chi phí AI |")
rows[i] = rows[i].rstrip("\r")[:-1].rstrip() + f" {cost_note} |"
replace_row(rows, "| Kế tiếp |",
    "AD-34: kiểm kê tài sản đánh giá AI có sẵn, bảng 21 tiêu chí ↔ dụng cụ có sẵn ↔ phần phải xây; lập phiếu trước khi làm. Rồi AD-46 rồi AD-35. Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5")
status, codes = Counter(), []
for line in rows:
    found = re.match(r"^\| (AD-[0-9A-Z]+) \|", line)
    if found:
        codes.append(found.group(1))
        status[line.rstrip("\r").strip("|").split("|")[-1].strip()] += 1
assert len(codes) == len(set(codes)) == 47 and status["DONE"] == 7 and status["IN_PROGRESS"] == 0, (len(codes), status)
save("docs/AMC-AUTO-DEV-LEDGER.md", eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load("docs/AMC-AUTO-DEV-ARCHIVE.md")
eol = eol_of(archive)
rows = archive.split(eol)
header = row_index(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 18:57 đến {AT} | AD-25 | Review quản trị sau 8 lượt (khối «Review quản trị» ngay dưới bảng này). Đóng AD-25 ở L3: năm lần chạy WF-03 trên cùng một nội dung brief, giữ mọi lần trả về đầu; "
    f"{summary['completed']}/5 hoàn thành, {summary['attempts']} lần gọi, 0 lỗi; {num(summary['tokens']['in'])} token vào, {num(summary['tokens']['out'])} ra; độ trễ một lần gọi {seconds(str(call['min']))} đến {seconds(str(call['max']))} giây; 5/5 bản phải sửa. "
    f"Đầu vào của nút research và strategy có hai phiên bản do thứ tự dữ kiện theo mã hiệu revision (AD-46, tìm ra bằng đọc mã và một truy vấn chỉ đọc, không tốn lần gọi mô hình). Ba lần gọi còn lại: chạy lại hành trình M1 có mô hình, đạt. "
    f"Thêm hạng mục AD-46. Không sửa mã sản phẩm, không đổi nguồn đóng băng, fingerprint không đổi. | Mã `{CODE}` (bốn tệp: hàm tóm tắt, phép thử của nó trong bộ mặc định, phép thử hành trình đo, hàm `drive` ghi thêm digest và thời gian). "
    f"Review và phiếu: `{OPENING[:8]}`; phần ghi sổ ở commit của dòng này | ruff sạch (`$W/logs/AD-25-ruff.log`). Bộ mặc định trên cây đúng bằng commit mã: `{floor}`, mã thoát 0 (`$W/logs/AD-25-default.log`). "
    f"Hành trình với lab và mô hình: `{journeys['journey-1'][0]}`, `{journeys['journey-2'][0]}`, `{journeys['m1-journey'][0]}`. Đọc lại chuỗi truy nguồn của lần chạy lại M1: 13 khớp, 3 thiếu, 0 lệch (`$W/evidence/AD-25/chain-run9.json`). "
    f"Bằng chứng: `$W/evidence/AD-25/` (`run-1.json` đến `run-5.json`, `summary.json`), `$W/evidence/AD-02/{M1_RUN}`. {model_note}. | AD-34 (kiểm kê tài sản đánh giá, bảng 21 tiêu chí; lập phiếu), rồi AD-46, rồi AD-35 |")]
header_b = row_index(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header_b + 1] == "|---|---|---|---|---|---|"
rows[header_b + 2:header_b + 2] = [
    f"| 2026-12-11 | Đóng AD-25 ở L3 với kết quả «5/5 hoàn thành, 5/5 phải sửa» và coi đó là kết quả đo, không phải lỗi của phép đo | Tiêu chí của hạng mục là có số đo trên ít nhất ba lần chạy và giữ mọi lần trả về đầu; "
    "năm lần chạy đã cho đủ các số: tỉ lệ hoàn thành, token, độ trễ, tỉ lệ bản phải sửa | Chạy thêm để tìm lần trả về đẹp hơn (cấm bởi phiếu); hoặc để AD-25 mở tới khi có model mạnh hơn (là việc của AD-35, AD-36) | "
    "Đọc «5/5 hoàn thành» thành «đầu ra dùng được»; mẫu năm lần, một fixture, model trình diễn | Vòng tự động, lượt 18:57; chủ dự án có thể bác |",
    f"| 2026-12-11 | Dùng đúng ba lần gọi còn lại của trần 18 để chạy lại một lần hành trình M1 có mô hình (`tests/browser_strategy_qa_share.py`), sau khi ghi việc đó vào phiếu | Hàm `drive` dùng chung đã đổi và chưa được chạy lại trên hành trình M1; "
    "báo cáo M1 còn nợ «hành trình có mô hình chưa chạy lại trên chính sách đã sửa ở AD-43»; một lần chạy bịt được cả hai | Để dành ba lần gọi (không có việc khác cần); hoặc gọi thêm ngoài trần (cấm) | "
    "`tests/browser_strategy_model_return.py` của AD-01 cũng dùng `drive` nhưng không được chạy lại trong lượt này | Vòng tự động, lượt 18:57; chủ dự án có thể bác |",
    "| 2026-12-11 | Ghi phát hiện «dữ kiện sắp theo mã hiệu revision» thành hạng mục AD-46, không sửa trong lượt AD-25 | Sửa thứ tự dữ kiện là đổi đầu vào của mọi lần gọi mô hình: phiếu AD-25 cấm đổi đầu vào, kết quả đã khóa so sánh theo đầu vào cũ, và cần đo lại trên bộ holdout | "
    "Sửa ngay `sorted(claims)` trong lượt này; hoặc bỏ qua vì không ảnh hưởng tới tính đúng của một tài liệu đơn lẻ | Đến khi quyết định, cùng một brief đã duyệt vẫn cho hai tài liệu khác nhau; benchmark ở AD-35 sẽ nhiễu nếu chưa xử lý | Vòng tự động (AD-46); chủ dự án có thể bác |",
]
header_d = row_index(rows, "| Bộ test | Kết quả |")
assert rows[header_d + 1] == "|---|---|"
rows[header_d + 2:header_d + 2] = [
    f"| Bộ mặc định (SQLite) trên cây đúng bằng commit mã `{CODE}` của AD-25 | {floor_result}; `{floor}`; mã thoát 0. Log `$W/logs/AD-25-default.log` |",
    f"| Năm lần chạy WF-03 trên cùng một nội dung brief (kế hoạch Hà Nội v1 của fixture), model trình diễn ghim, `temperature` 0, mô hình đã nóng (`$W/evidence/AD-25/summary.json`) | Hoàn thành 5/5 run, 15 lần gọi, 0 lần lỗi. Token: {token_range} mỗi run; cả năm run {num(summary['tokens']['in'])} vào, {num(summary['tokens']['out'])} ra. "
    f"Độ trễ một lần gọi: nhỏ nhất {seconds(str(call['min']))} s, trung bình {seconds(str(call['mean']))} s, lớn nhất {seconds(str(call['max']))} s; cả run kể cả dựng fixture {seconds(str(latency['per_run']['min']))} đến {seconds(str(latency['per_run']['max']))} s. "
    f"Bản phải sửa theo rà soát của sản phẩm: 5/5; lỗi lặp trường `measurement.test_hypothesis` 5/5; câu bằng chứng: {review['findings_by_outcome']['verified']} đã xác minh, {review['findings_by_outcome']['editorial']} đúng bằng đề xuất, {review['findings_by_outcome']['unresolved']} chờ giải quyết (6 mỗi bản). "
    f"Trường bản nội bộ: {len(runs[0]['editorial_fields'])}/11 đúng bằng đề xuất tất định của Studio ở cả năm lần; 6/6 trường do mô hình viết thì khác. Chữ của mô hình trong bản cho khách: 0. Đầu vào: nút director 1 phiên bản; nút research và strategy 2 phiên bản (lượt {', '.join(groups['mô tả'])} đặt dữ kiện mô tả trước; lượt {', '.join(groups['giá'])} đặt giá trước). "
    f"Đầu ra: {len(agreement['same_in_every_run'])}/14 trường giống hệt nhau ở cả năm lần; 5 trường có đúng 2 phiên bản, mỗi phiên bản gắn với một phiên bản đầu vào. Digest tài liệu: 2 giá trị (`{runs[0]['document']['digest'][:12]}` ở lượt {', '.join(groups['mô tả'])}; `{runs[1]['document']['digest'][:12]}` ở lượt {', '.join(groups['giá'])}) |",
    f"| Một lần chạy lại hành trình M1 có mô hình trên chính sách đã sửa ở AD-43 (`$W/evidence/AD-02/{M1_RUN}`) | `{journeys['m1-journey'][0]}`; ba lần gọi, {num(m1_in)} token vào, {num(m1_out)} ra; bi tập thay sáu trường; chuỗi truy nguồn 13 khớp, 3 thiếu, 0 lệch |",
]
part_f = row_index(rows, "## F. Kiểm chứng lịch tự động")
brief_text = brief[:]
for index, line in enumerate(brief_text):
    if line.startswith("| 6. Scope |"):
        brief_text[index] = line.rstrip(" |") + " Đã xong cả phần chạy lại hành trình M1. |"
    elif line.startswith("| 10. Acceptance criteria |"):
        brief_text[index] = line.rstrip(" |") + " Kết quả: đạt; năm lần chạy; hai phiên bản đầu vào được giải thích bằng thứ tự dữ kiện (AD-46). |"
    elif line.startswith("| 14. Required evidence |"):
        brief_text[index] = line.rstrip(" |") + f" Thêm `$W/logs/AD-25-default.log`, `AD-25-fact-order.log`, `AD-25-chain-run9.log`; `$W/evidence/AD-25/chain-run9.json`; `$W/evidence/AD-02/{M1_RUN}`. |"
rows[part_f:part_f] = [
    brief_text[0],
    "",
    f"Đóng ở lượt định kỳ 18:57 ngày 11/12/2026. Mức đạt: L3 trong phòng lab; là phép đo trên model trình diễn, không phải nghiệm thu nghiệp vụ.",
    "",
    *brief_text[1:],
    "",
    "**Thách thức dành cho người phản biện.** (1) Mẫu năm lần, một fixture, một ngành, model trình diễn 0.5B: không nói gì về model mạnh hơn hay ngành khác. (2) «Cùng một brief» nghĩa là cùng nội dung; sản phẩm gắn một run với một brief nên mỗi lần chạy dựng một bản sao, và hai bản sao cho hai phiên bản đầu vào (AD-46). "
    "(3) «Bản phải sửa» do chính sản phẩm đo (lỗi chất lượng, câu bằng chứng chờ giải quyết); «đúng bằng đề xuất tất định» là phép so chữ, không phải đánh giá của người làm marketing. (4) Thời gian đo trên mô hình đã nóng; lần gọi đầu tiên trong ngày ở AD-01 mất khoảng 20 giây. "
    "(5) Thời gian một lần chạy kể cả dựng fixture; thời gian một lần gọi kể cả bước báo cáo kết quả về worker. (6) Phép thử hành trình là dụng cụ đo: xanh nghĩa là phép đo lành lạnh, không nghĩa là đầu ra dùng được. "
    "(7) Hàm `drive` dùng chung đã đổi; chỉ `tests/browser_strategy_qa_share.py` được chạy lại; `tests/browser_strategy_model_return.py` của AD-01 chưa chạy lại vì hết trần lần gọi. (8) Một phiên, một mô hình, tự đo tự viết; chưa có reviewer độc lập.",
    "",
]
save("docs/AMC-AUTO-DEV-ARCHIVE.md", eol.join(rows))
print("dry run complete" if DRY else "written", "| floor:", floor, "| journeys:", [line for line, _ in journeys.values()], "| items", len(codes), dict(status),
      "| groups", groups, "| tokens", tokens_in, tokens_out)
