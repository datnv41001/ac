"""Record the thirteenth scheduled run in the ledger and archive. AD-46 closes on the signal of section 7; AD-35 stays IN_PROGRESS.

Usage: ad35_close.py <repo> <W> <HEAD short> <AT> [--dry]
Run after the last commit of the run; the tree is then clean.
"""

import json
import re
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import append_to_row, edit_cells, eol_of, git, insert_after, insert_before, load, num, one, replace_row, save, summary_of  # noqa: E402

REPO, W, CODE, AT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
DRY = "--dry" in sys.argv[5:]
LOGS, EVIDENCE = W / "logs", W / "evidence" / "AD-35"
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"
OPENING, TOOL, DESIGN, REPORT = "e885e3f", "1fee24d", "77461e5", "fc94f9b"
SKILLS = {"c3_skills_director": "director", "c3_skills_research": "research", "c3_skills_strategy": "strategy"}
GATE = ("seller-01", "materials-01", "agency-01")
NEW_TEST = "tests/test_holdout_brief.py"
RESULTS = "docs/AMC-AI-CAPABILITY-BENCHMARK-RESULTS.md"


def log(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def seconds(value):
    return f"{value:.2f}".replace(".", ",")


# --- facts ------------------------------------------------------------------------------------
assert git(REPO, "rev-parse", "HEAD").strip().startswith(CODE) and not git(REPO, "status", "--short").strip()
history = git(REPO, "rev-list", "--reverse", "b2c3d6e..HEAD").splitlines()
files = {line[:7]: sorted(git(REPO, "show", "--name-only", "--format=", line).split()) for line in history}
assert list(files) == [OPENING, "a149a0d", "e4d3f3b", TOOL, DESIGN, REPORT, CODE], list(files)
assert files[OPENING] == [LEDGER] and files[DESIGN] == ["docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md"] and files[CODE] == [RESULTS]
assert files[REPORT] == [RESULTS], files[REPORT]
assert files[TOOL] == ["tests/browser_strategy_benchmark.py"] and files["e4d3f3b"] == ["tests/browser_strategy_benchmark.py"]
assert files["a149a0d"] == sorted(["scripts/strategy_stability.py", "tests/browser_strategy_benchmark.py", "tests/campaign_planner_fixtures.py",
                                   "tests/holdout_brief.py", NEW_TEST])
assert not git(REPO, "diff", "--name-only", "b2c3d6e", "HEAD", "--", "app", "migrations").strip()  # no runtime fingerprint needed
assert "All checks passed!" in log("AD-35-ruff.log")
red = re.search(r"^1 error in [\d.]+s$", log("AD-35-red.log"), re.M).group(0)
green, green_secs = summary_of(log("AD-35-green.log"))
assert green.startswith("7 passed")
smoke1, smoke2 = (summary_of(log(name))[0] for name in ("AD-35-smoke-1-tooling-error.log", "AD-35-smoke-2.log"))
gate1, gate2, gate3 = (summary_of(log(f"AD-35-gate-{n}.log"))[0] for n in (1, 2, 3))
frozen, frozen_secs = summary_of(log("AD-35-frozen.log"))
assert smoke1.startswith("1 failed") and smoke2.startswith("1 passed") and gate1.startswith("1 failed") and gate2.startswith("1 failed")
assert gate3.startswith("1 passed") and frozen.startswith("1 passed"), (smoke1, smoke2, gate1, gate2, gate3, frozen)
default = log("AD-35-default.log")
assert f"tree {DESIGN} uncommitted=0" in default.split("\n")[0], default.split("\n")[0]
floor, floor_secs = summary_of(default)
assert int(re.search(r"pytest exit=(\d+)", default).group(1)) == 0
d_passed, d_skipped = int(re.search(r"(\d+) passed", floor).group(1)), int(re.search(r"(\d+) skipped", floor).group(1))
d_subtests = int(re.search(r"(\d+) subtests passed", floor).group(1))
assert (d_passed, d_skipped, d_subtests) == (628, 337, 43) and " failed" not in floor and " xfail" not in floor, floor  # 625 + 3 new, no new skip
floor_result = (f"{num(d_passed + d_skipped)} phép thử thu thập, {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail, {num(d_subtests)} subtest đạt "
                f"({floor_secs.replace('.', ',')} s)")
assert "AD-34 design document: OK" in log("AD-35-design-check.log") and "90" in log("AD-35-design-check.log")
compat = log("AD-35-fixture-compat.log")
assert "check exit=0" in compat and "RESULT: APPROVED" in compat and "app/ and migrations/ files changed since b2c3d6e: 0" in compat

bench, gate = read_json(EVIDENCE / "benchmark.json"), read_json(EVIDENCE / "gate.json")
keys = sorted(path.stem[len("summary-"):] for path in EVIDENCE.glob("summary-*.json"))
summaries = {key: read_json(EVIDENCE / f"summary-{key}.json") for key in keys}
runs = {key: [read_json(path) for path in sorted(EVIDENCE.glob(f"run-{key}-*.json"))] for key in keys}
admitted = [key for key in keys if summaries[key]["attempts"]]
refused = [key for key in keys if not summaries[key]["attempts"]]
assert len(keys) == 10 and len(admitted) == bench["briefs"] == 8 and refused == ["inhouse-01", "service-01"], (keys, admitted, refused)
assert bench["runs"] == bench["completed"] == 24 and bench["attempts"] == 72 and bench["failed_attempts"] == 0
assert bench["needs_edit"] == 24 and bench["quality_issue_reasons"] == {"repetition": 38}
assert bench["findings_by_outcome"] == {"contradiction": 9, "editorial": 99, "needs_correction": 16, "unresolved": 118, "verified": 168}
assert bench["briefs_with_one_input_version"] == 5 and bench["briefs_with_identical_returns"] == 2
assert bench["fields_equal_to_studio_suggestion"] == 123 and bench["model_values_in_preview"] == 16
assert (bench["tokens"]["in"], bench["tokens"]["out"]) == (60131, 8075)
assert gate["passed"] is False and tuple(sorted(gate["briefs"])) == tuple(sorted(GATE))
assert all(gate["briefs"][key]["facts_numbered_as_listed"] and gate["briefs"][key]["runs"] == 3 for key in GATE)
assert {key: gate["briefs"][key]["one_input_version"] for key in GATE} == {"seller-01": False, "materials-01": True, "agency-01": False}
versions = {key: "/".join(str(summaries[key]["agreement"]["input_versions"][skill]) for skill in SKILLS) for key in admitted}
assert versions == {"agency-01": "1/1/2", "materials-01": "1/1/1", "seller-01": "1/1/2", "v2-01": "1/1/1", "v2-03": "1/1/1", "v2-05": "1/1/1",
                    "v2-07": "1/1/2", "v2-09": "1/1/1"}, versions
outputs = {}
for key in admitted:
    for run in runs[key]:
        for attempt in run["attempts"]:
            outputs.setdefault((key, attempt["skill"], attempt["input_digest"]), set()).add(json.dumps(attempt.get("raw_output"), sort_keys=True, ensure_ascii=False))
varied = sorted({(key, SKILLS[skill]) for (key, skill, _), values in outputs.items() if len(values) > 1})
briefs_varied = sorted({key for key, _ in varied})
assert len(varied) == 8 and briefs_varied == ["agency-01", "seller-01", "v2-01", "v2-03", "v2-05", "v2-07"], (varied, briefs_varied)
assert {skill for _, skill in varied} == {"research", "strategy"} and all(len(values) == 2 for (_, _, _), values in outputs.items() if len(values) > 1)
director = [values for (_, skill, _), values in outputs.items() if skill == "c3_skills_director"]
assert len(director) == 8 and len(set().union(*director)) == 1 and all(len(values) == 1 for values in director)  # one input and one pair of sentences per brief
issues = {}
for key in admitted:
    for run in runs[key]:
        for issue in run.get("studio", {}).get("quality_issues", []):
            issues[issue["field"]] = issues.get(issue["field"], 0) + 1
assert issues == {"test_hypothesis": 20, "rationale": 17, "positioning": 1}, issues
tooling = read_json(EVIDENCE / "tooling-error-1-run-seller-01-1.json")
assert tooling["attempts"] == [] and tooling["error"].startswith("TypeError")
refusal = [json.loads(runs[key][0]["error"][runs[key][0]["error"].index("{"):])["detail"] for key in refused]
assert refusal == ["Approve a price or applicability revision with an exact selling unit, such as machine or participant"] * 2, refusal
holdout = read_json(REPO / "tests" / "evaluation" / "c3" / "holdout-v1.json")["cases"]
wf03 = [case for case in holdout if case["workflow"] == "WF-03"]
service = [case for case in wf03 if case["facts"][1]["price"].get("unit") == "service"]
assert len(wf03) == 25 and len(service) == 10 and sorted({case["persona"] for case in service}) == ["inhouse", "service"]
before, after = log("AD-35-model-before.txt").strip(), log("AD-35-model-after.txt").strip()
calls = int(after) - int(before)
assert calls == bench["attempts"] == 72 and int(before) == 60 and int(after) == 132  # the budget of the brief is ninety-six calls
auto = log("AD-35-automation-check.log")
assert auto.count("IDENTICAL") == 1 and "DIFFERENT" not in auto
app_state = re.search(r"enabled: (\d) \| status: (\w+)", auto).groups()
checked = datetime.fromtimestamp((LOGS / "AD-35-automation-check.log").stat().st_mtime).strftime("%H:%M")
tally = (LOGS / "run-tally.log").read_text(encoding="utf-8").splitlines()
folded = int((LOGS / "run-tally.folded").read_text(encoding="utf-8").strip())
assert len(tally) == folded, (len(tally), folded)
tokens, latency = bench["tokens"], bench["latency_s"]
per_run = tokens["per_run"]
per_call = latency["per_call"]
assert num(tokens["in"]) == "60 131" and num(tokens["out"]) == "8 075"

# --- ledger -----------------------------------------------------------------------------------
text = load(REPO, LEDGER)
eol = eol_of(text)
rows = text.split(eol)
i = one(rows, "| Milestone |")
old_tail = "`AD-46` đã quyết và sửa ở lượt 20:26 (đánh số theo thứ tự liệt kê; còn cổng đo trên bộ holdout). Kế tiếp `AD-35` → `AD-36` (mục 9)"
assert old_tail in rows[i]
rows[i] = rows[i].replace(old_tail, f"`AD-46` đóng ở lượt 20:56 (đánh số theo thứ tự liệt kê; đo lại trên ba brief holdout). `AD-35` đang làm: đã đo 8 brief, "
                                    "còn hai brief không vào được quy trình và câu cổng chưa đạt ở vai strategy. Kế tiếp `AD-48` → đóng `AD-35` → `AD-36` (mục 9)")
replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | `AD-35` (IN_PROGRESS, mở lúc 20:56): benchmark WF-03 trên 10 brief (5 brief đóng băng, 5 brief holdout), mỗi brief ba lần. Đã đo 8 brief × ba lần "
    f"({calls} lượt gọi trong hạn mức 96 của phiếu); báo cáo `{RESULTS}` (commit `{REPORT}`, sửa một con số ở `{CODE}`). Còn nợ để đóng: hai brief holdout `service-01` và `inhouse-01` không vào được "
    f"quy trình (AD-49, chờ chủ dự án); câu cổng của `AD-46` («cả ba vai một phiên bản đầu vào») chưa đạt ở vai strategy vì mô hình không tất định (AD-48) |")
i = one(rows, "| Việc kế |")
assert rows[i].startswith("| Việc kế | AD-35:") and "Kế thừa:" in rows[i]
rows[i] = ("| Việc kế | AD-48: lập phiếu 15 trường có ngân sách mô hình (đề xuất tối đa 30 lượt gọi). Đo thẳng trên máy chủ mô hình ghim qua loopback: lấy đúng thân yêu cầu "
           "đã lưu trong `attempts` của các run ở `$W/evidence/AD-35/` (các cặp vai × brief có nhiều đầu ra và một cặp không đổi), gửi lặp nhiều lần, đếm số đầu ra khác nhau. "
           "Đọc cấu hình của container `amc-auto-model` (`docker inspect`), nhật ký và các tham số sampler trong thân yêu cầu để nêu nguyên nhân bằng bằng chứng; không đổi "
           "container, không tải trọng số khác. Kết luận cách benchmark báo độ ổn định của mô hình và viết thêm vào báo cáo AD-35. Rồi đóng AD-35 khi có kết luận AD-48 và quyết "
           "định của chủ dự án ở AD-49 (10/25 brief WF-03 của holdout không vào được quy trình vì đơn vị bán «service»). Sau AD-35: AD-36. " + rows[i][rows[i].index("Kế thừa:"):])
replace_row(rows, "| Chờ chủ dự án |",
    "| Chờ chủ dự án | Hai gói quyết định XD-01, XD-02 (mục 10); không có đề xuất nào chờ duyệt. Một câu hỏi ở mục 11: người nhận bản chia sẻ có được đọc nội dung kế hoạch không (AD-40). "
    "Một quyết định mới từ lượt 20:56 (AD-49, mục 7 và mục 11): 10/25 brief WF-03 của bộ holdout không vào được quy trình vì đơn giá dùng đơn vị bán «service»; sửa bộ đề hay nới hợp đồng dữ kiện |")
replace_row(rows, "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 20:56 đến {AT}: AD-35 mở và đo được 8/10 brief; AD-46 đóng. Làm: bộ chuyển brief `tests/holdout_brief.py` (phép thử `{NEW_TEST}`), "
    f"`aggregate()` trong `scripts/strategy_stability.py`, fixture `prepare_inputs` nhận dữ kiện, kênh, địa bàn, ngôn ngữ của case, hành trình đo `tests/browser_strategy_benchmark.py`; "
    f"sửa một câu sai ở mục 4 của tài liệu thiết kế (bộ đóng băng có 5 brief WF-03, không phải 10; commit `{DESIGN}`). Cổng của AD-46 trên ba brief WF-03 của bộ holdout (`seller-01`, "
    f"`materials-01`, `agency-01`), mỗi brief ba lần: nhãn F theo thứ tự brief (mô tả là F1, giá là F2) ở 3/3 brief; director và research mỗi vai một phiên bản đầu vào ở 3/3 brief; "
    f"strategy có hai phiên bản ở 2/3 brief. Truy nguyên: đầu vào như nhau mà mô hình trả về hai đầu ra ({len(varied)} cặp vai × brief trên {len(briefs_varied)}/8 brief; director "
    f"không đổi), nên câu cổng «cả ba vai một phiên bản đầu vào» không đạt ở vai strategy và không thể đạt chỉ bằng sửa thứ tự dữ liệu; ghi thành AD-48. Benchmark: 8 brief × ba lần = "
    f"24 lần chạy, {calls} lượt gọi (trong hạn mức 96 của phiếu), 0 lượt lỗi; 24/24 lần chạy có bản đầu; 24/24 bản đầu phải sửa theo rà soát của sản phẩm; 38 lỗi lặp ở ba trường; "
    f"118 câu chưa giải quyết; {num(tokens['in'])} token vào, {num(tokens['out'])} token ra; mỗi brief khoảng {num(round(per_run['in']['mean']))} token vào, {round(per_run['out']['mean'])} token ra, "
    f"{seconds(latency['per_run']['mean'])} giây. Hai brief holdout `service-01` và `inhouse-01` bị sản phẩm từ chối ở bước nhập vì đơn giá dùng đơn vị bán «service» (cả 10 brief WF-03 "
    f"của hai nhóm người này trong holdout); ghi thành AD-49, chờ chủ dự án. Báo cáo `{RESULTS}` sinh bằng script từ tệp bằng chứng (commit `{REPORT}`; bản đầu viết «hai hoặc ba đầu ra», số đúng là hai, sửa ở `{CODE}`). Phép thử mới: `{red}` khi chưa có bộ chuyển brief (lỗi thu thập), "
    f"`{green}` khi có. Hành trình đo trên PostgreSQL lab với mô hình ghim: `{smoke2}`, `{gate3}`, `{frozen}`; ba lần chạy trước đó dừng vì công cụ đo (một lần lỗi dựng dữ kiện, "
    f"0 lượt gọi, bản lỗi giữ ở `$W/evidence/AD-35/tooling-error-1-run-seller-01-1.json`; hai lần dừng ở việc mà sau đó phải sửa ở công cụ: brief bị từ chối, và hàm cổng thiếu tệp tóm tắt), "
    f"đều đã sửa rồi chạy tiếp; không chạy lại lần nào để lấy kết quả đẹp hơn. Bộ mặc định trên cây đúng bằng commit `{DESIGN}`: {floor_result}. Không đổi `app/` hay `migrations/`; "
    f"fingerprint vẫn `APPROVED`. Lịch: ứng dụng vẫn báo tạm dừng nhưng lượt này vẫn được kích hoạt và làm việc tới nơi. Hai sai sót của chính lượt, đều đã sửa trước khi chốt: script mở hạng mục ghi `IN_PROGRESS` "
    f"sai ô ở dòng AD-35 của mục 7; báo cáo viết «hai hoặc ba đầu ra» trong khi cùng một đầu vào chỉ cho hai đầu ra. Commit phiếu `{OPENING}`, công cụ `a149a0d`, `e4d3f3b`, `{TOOL}`, tài liệu `{DESIGN}`, `{REPORT}`, `{CODE}`, cộng commit ghi sổ |")
replace_row(rows, "| Lịch |",
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 11/12/2026 lúc {checked}). Ứng dụng vẫn báo `enabled` {app_state[0]}, trạng thái `{app_state[1]}` (từ 19:25), "
    "nhưng lượt định kỳ 20:56 vẫn được kích hoạt và làm việc tới nơi; vòng tự động không tự tạm dừng. Chủ dự án nên kiểm tra trên trang Automations vì trạng thái hiển thị chưa khớp với thực tế. "
    "Mười ba lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 kế tiếp sau ba lượt có tiến triển nữa |")
i = one(rows, "| Sàn test |")
row = rows[i]
a, b = row.index("Cùng bộ có nhánh PostgreSQL"), row.index("Bộ PostgreSQL đầy đủ chưa chạy lại")
middle = row[a:b].rstrip()
assert "AMC-TEST-SKIP-INVENTORY.md" in middle and middle.endswith("."), middle[-60:]
rows[i] = ("| Sàn test | " + f"Mặc định (SQLite), đo ở lượt 20:56 trên cây đúng bằng commit `{DESIGN}` (hai commit sau đó `{REPORT}` và `{CODE}` chỉ thêm hoặc sửa một tài liệu): {floor_result}. "
           f"So với sàn cũ (625 đạt, 337 bỏ qua): thêm ba phép thử của `{NEW_TEST}`; số bỏ qua không đổi. " + middle +
           " Bộ PostgreSQL đầy đủ chưa chạy lại sau khi đổi ba tệp `app/` của AD-46, nên số đo của lượt 15:53 chưa phản ánh thay đổi này; lượt 20:56 không đổi tệp nào dưới `app/` hay "
           "`migrations/` (fingerprint vẫn `APPROVED`). Fixture `tests/campaign_planner_fixtures.py` nhận thêm tham số `fact_list` và đọc kênh, địa bàn, ngôn ngữ của case; đường gọi cũ cho "
           f"cùng đầu vào (kiểm bằng script, `$W/logs/AD-35-fixture-compat.log`); 13 tệp phép thử của bộ mặc định gọi fixture này và đạt trên SQLite; các hành trình `browser_*` cũ không "
           "thuộc bộ mặc định nên chưa chạy lại với fixture đã đổi, chỉ hành trình đo mới chạy trên PostgreSQL lab |")
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 13 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 13 | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 5 | Sau một lần review 8; review gần nhất ở đầu lượt 18:57 ngày 11/12/2026 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 13 | Chỉ sau một lần rà 32; review 8 không đổi số này |")
replace_row(rows, "**Checkpoint cho lượt kế (ghi lúc ",
    f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: AD-48 theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-48`. Bắt đầu bằng: đọc `{RESULTS}` (mục 1, 7, 8), "
    "dòng AD-48 và AD-49 ở mục 7, `$W/evidence/AD-35/gate.json` và `$W/logs/AD-35-determinism.log`; lập phiếu 15 trường có ngân sách mô hình. Việc của AD-48 là đo thẳng trên máy chủ mô "
    "hình: thân yêu cầu lấy nguyên từ `attempts` của một run đã lưu (trường `messages` kèm schema và tham số), gửi qua loopback nhiều lần, đếm số đầu ra khác nhau; đọc cấu hình container "
    "`amc-auto-model` và nhật ký; không đổi container, không tải trọng số khác. AD-35 để `IN_PROGRESS`: còn chờ kết luận của AD-48 và quyết định của chủ dự án ở AD-49. Không có thao tác "
    "dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27. Bài học cần giữ: (1) bộ mặc định không thấy chính sách PostgreSQL; "
    "(2) cột JSON của ORM nhận `None` thành JSON null; (3) một phép thử chạy mã cũ có thể đỏ vì nhiều lớp; (4) không kết thúc lượt khi còn việc nợ; (5) script ghi sổ dùng thư viện chung ở ngoài repo; "
    "(6) khi đo độ ổn định, băm cả phần đầu vào; (7) công cụ gọi PowerShell nên đọc byte rồi tự giải mã; (8) không dùng `stash` hay `reset` để kiểm lại RED; (9) số của trợ lý khảo sát phải kiểm lại bằng script; "
    "(10) phép thử về thứ tự không được giả định thứ tự mã hiệu ngẫu nhiên: liệt kê ngược thứ tự sắp để mã cũ lỗi một cách chắc chắn; (11) nối câu vào dòng sổ phải chấm câu trước đó; "
    "(12) interpreter ghim không có `psycopg2`; kết nối PostgreSQL ngoài ứng dụng dùng `psycopg` như `scripts/provenance_chain.py`; (13) script mở hạng mục phải ghi trạng thái vào ô thứ tư của dòng mục 7 "
    "và nên chạy kiểm hình dạng ngay sau commit mở (lượt 20:56 ghi sai ô, chỉ phát hiện khi chốt); (14) phép đo gặp một brief bị sản phẩm từ chối thì ghi brief đó thành kết quả riêng rồi đo tiếp, không dừng cả lượt; "
    "(15) khi liệt kê log của lượt, bỏ tệp `*-run-begin.out` vì nó chứa token; (16) mọi nhận định trong báo cáo («năm trường», «toàn bộ lỗi nằm ở sáu trường») phải kiểm bằng script có chuẩn hoá tên trường, "
    "vì dữ liệu thô có lúc mang tiền tố `studio.`, có lúc chỉ có tên trống; (17) `PYTHONPATH` trên Windows ngăn bằng dấu chấm phẩy, script kiểm fixture đặt ở `$W/tmp` và chạy với `PYTHONPATH` gồm repo và `tests`; "
    "(18) hành trình đo nhận `id` của bản ghi, không nhận cả bản ghi; (19) cổng nhiều điều kiện thì tách điều kiện do dữ liệu khỏi điều kiện do mô hình, và không viết lại cổng cho đạt. "
    "Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
i = one(rows, "| AD-35 |")
assert rows[i].endswith("| IN_PROGRESS | OPEN |"), rows[i][-40:]  # the opening script put the status one cell too early
first = rows[i][:rows[i].index("| IN_PROGRESS | OPEN |")].rstrip()
assert first.endswith("so với baseline tất định")
rows[i] = (first + f". Đã làm ở lượt 20:56: đo 8 brief WF-03 (5 brief đóng băng, 3 brief holdout), mỗi brief ba lần, {calls} lượt gọi; báo cáo `{RESULTS}` | Vòng tự động. "
           "Tín hiệu xong theo phiếu ở mục 8: cổng của AD-46 đạt; 10 brief đủ ba lần chạy được lưu; `benchmark.json` đủ số; báo cáo có trích dẫn lỗi điển hình và so với baseline tất định. "
           "Tiến độ: 8/10 brief có số đo; 24/24 bản đầu phải sửa; còn hai brief bị từ chối ở bước nhập (AD-49) và câu cổng chưa đạt ở vai strategy (AD-48) | IN_PROGRESS |")
replace_row(rows, "| AD-46 |",
    "| AD-46 | 5 · Thứ tự dữ kiện trong snapshot đã duyệt theo mã hiệu revision (`sorted(claims)` ở `app/business_knowledge.py`), không theo thứ tự trong brief; cùng một nội dung brief cho hai cách đánh số "
    "F1, F2 và hai đầu vào mô hình khác nhau. Đã quyết và sửa ở lượt 20:26 (commit `256a424`): manifest mới đánh số theo thứ tự liệt kê và ghi khóa `claim_order`; manifest cũ đọc theo thứ tự mã hiệu như lúc tạo; "
    f"phép thử `tests/test_c3_fact_order.py` thuộc bộ mặc định. Đo lại trên ba brief WF-03 của bộ holdout ở lượt 20:56, mỗi brief ba lần: nhãn F theo thứ tự brief ở 3/3 brief; director và research mỗi vai một phiên bản đầu vào ở 3/3 brief | "
    "Có quyết định về thứ tự dữ liệu kèm phép thử; nếu đổi thứ tự thì đo lại trên bộ holdout trước khi ghi nhận. Kết quả: đạt ở lượt 20:56, mức L3 trong lab. Ghi rõ: đầu vào của vai strategy có hai phiên bản ở 2/3 brief, "
    "không phải do thứ tự dữ liệu (nhãn F và dữ kiện như nhau ở mọi lần) mà do mô hình không tất định (AD-48); câu cổng «cả ba vai một phiên bản đầu vào» của phiếu AD-35 vì thế chưa đạt | DONE |")
insert_after(rows, "| AD-47 |", [
    "| AD-48 | 5 · Mô hình ghim không tất định: cùng một thân yêu cầu cho hai đầu ra khác nhau ở 8 cặp vai × brief trên 6/8 brief (đo ở AD-35, 72 lượt gọi); vai director không đổi. "
    "Đo thẳng trên máy chủ mô hình với đúng một thân yêu cầu đã lưu, lặp nhiều lần; tìm nguyên nhân (tham số khởi tạo của container, hạt giống, tham số sampler trong thân yêu cầu, lô xử lý); "
    "kết luận cách báo trong benchmark | Bảng: thân yêu cầu → số đầu ra khác nhau; nguyên nhân nêu bằng bằng chứng đọc được (cấu hình container, nhật ký, thân yêu cầu); một câu quyết định cách "
    "benchmark báo độ ổn định của mô hình; công cụ đo đi kèm; không đổi container, không tải trọng số khác | OPEN |",
    "| AD-49 | 5 · 10/25 brief WF-03 của bộ holdout `tests/evaluation/c3/holdout-v1.json` (hai nhóm người `service` và `inhouse`) không vào được quy trình: đơn giá dùng đơn vị bán «service», "
    f"sản phẩm trả lời «{refusal[0]}» (đo ở AD-35) | Chủ dự án quyết một trong hai: sửa bộ đề (đổi đơn vị bán của 10 brief, ghi lý do và digest mới) hoặc nới hợp đồng dữ kiện "
    "(nhận đơn vị «service» ở bước nhập). Sau quyết định: phép thử tương ứng và chạy lại phần benchmark còn thiếu | BLOCKED-OWNER |",
])
i = one(rows, "**Phụ thuộc.**")
assert rows[i].endswith("AD-46 nên quyết trước AD-35, vì benchmark cần đầu vào tái lập được.")
rows[i] = rows[i].rstrip() + " AD-48 dùng số đo của AD-35; đóng AD-35 cần AD-48 và quyết định của chủ dự án ở AD-49."
# --- section 8: the AD-46 brief closes and moves to the archive; the AD-35 brief stays and records the progress
brief_start = one(rows, "### AD-46 · Thứ tự dữ kiện trong snapshot đã duyệt")
brief_end = one(rows, "### AD-35 · Benchmark WF-03 với model trình diễn")
closed_brief = rows[brief_start:brief_end]
while closed_brief and not closed_brief[-1].strip():
    closed_brief.pop()
assert len(closed_brief) == 21 and closed_brief[0].startswith("### AD-46") and closed_brief[-1].startswith("| 15. Stop, rollback, handoff |"), len(closed_brief)
del rows[brief_start:brief_end]
for index, line in enumerate(closed_brief):
    if line.startswith("| 10. Acceptance criteria |"):
        closed_brief[index] = line.rstrip(" |") + (" Kết quả ở lượt 20:56: đo lại trên ba brief WF-03 của bộ holdout, mỗi brief ba lần (9 lần chạy): nhãn F theo thứ tự brief, director và research mỗi vai một phiên bản đầu vào ở 3/3 brief; "
                                                   "strategy hai phiên bản ở 2/3 brief do mô hình không tất định (AD-48). Đóng theo tín hiệu của mục 7. |")
    elif line.startswith("| 14. Required evidence |"):
        closed_brief[index] = line.rstrip(" |") + " Thêm: `$W/evidence/AD-35/gate.json`, `benchmark.json` (`$W/logs/AD-35-gate-1.log`, `AD-35-gate-2.log`, `AD-35-gate-3.log`). |"
    elif line.startswith("| 15. Stop, rollback, handoff |"):
        closed_brief[index] = line.rstrip(" |") + " Câu cổng ở phiếu AD-35 («cả ba vai một phiên bản đầu vào») chưa đạt ở vai strategy; chuyển thành AD-48. |"
brief_start = one(rows, "### AD-35 · Benchmark WF-03 với model trình diễn")
brief_end = one(rows, "## 9. Milestone hiện tại và tiêu chí")
for index in range(brief_start, brief_end):
    line = rows[index]
    if line.startswith("| 6. Scope |"):
        rows[index] = line.rstrip(" |") + f" Tiến độ ở lượt 20:56: công cụ đã xong (`a149a0d`, `e4d3f3b`, `{TOOL}`); báo cáo đã có (`{REPORT}`, `{CODE}`); đã sửa câu sai ở tài liệu thiết kế (`{DESIGN}`). Đã đo 8 brief. |"
    elif line.startswith("| 9. Technical constraints |"):
        rows[index] = line.rstrip(" |") + (f" Đã dùng {calls} lượt gọi trên hạn mức 96: 27 cho cổng (ba brief holdout × ba lần) và 45 cho năm brief đóng băng; chín lần chạy của ba brief holdout dùng chung cho cổng và benchmark. "
                                            "Còn 24 lượt trong hạn mức không dùng (18 lượt dành cho hai brief bị từ chối, 6 lượt dự phòng). |")
    elif line.startswith("| 10. Acceptance criteria |"):
        rows[index] = line.rstrip(" |") + (" Tiến độ ở lượt 20:56: đạt bốn tiêu chí (`benchmark.json` đủ số; báo cáo có trích dẫn lỗi điển hình và so với baseline tất định; bộ mặc định trên sàn mới 628 đạt; không vượt ngân sách). "
                                            "Chưa đạt hai tiêu chí: cổng AD-46 theo câu chữ («một phiên bản đầu vào ở cả ba vai»: strategy có hai phiên bản ở 2/3 brief, do mô hình không tất định, không do thứ tự dữ kiện); "
                                            "10 brief đủ ba lần chạy (8/10; hai brief bị từ chối ở bước nhập, AD-49). |")
    elif line.startswith("| 14. Required evidence |"):
        rows[index] = line.rstrip(" |") + (" Thêm: `$W/evidence/AD-35/gate.json`, `benchmark-digest.txt`, `tooling-error-1-run-seller-01-1.json`; `$W/logs/AD-35-red.log`, `AD-35-green.log`, `AD-35-ruff.log`, "
                                            "`AD-35-smoke-1-tooling-error.log`, `AD-35-smoke-2.log`, `AD-35-gate-1.log`, `AD-35-gate-2.log`, `AD-35-gate-3.log`, `AD-35-frozen.log`, `AD-35-determinism.log`, `AD-35-default.log`, "
                                            "`AD-35-design-check.log`, `AD-35-fixture-compat.log`, `AD-35-automation-check.log`, `AD-35-model-before.txt`, `AD-35-model-after.txt`. |")
    elif line.startswith("| 15. Stop, rollback, handoff |"):
        rows[index] = line.rstrip(" |") + " Bàn giao ở lượt 20:56: AD-48 đo nguyên nhân mô hình không tất định; AD-49 chờ chủ dự án quyết về 10 brief bị từ chối. Câu cổng ở trường 8 cần viết lại theo kết luận của AD-48 hoặc được chủ dự án xác nhận. |"
i = one(rows, "- AD-46: thứ tự dữ kiện trong snapshot đã duyệt")
old_tail = "Còn cổng: đo lại trên bộ holdout trước khi ghi số benchmark."
assert rows[i].endswith(old_tail)
rows[i] = rows[i][:-len(old_tail)].rstrip() + (f" Đo lại trên ba brief WF-03 của bộ holdout ở lượt 20:56 (mỗi brief ba lần): nhãn F theo thứ tự brief, director và research mỗi vai một phiên bản đầu vào ở 3/3 brief; "
                                               "đầu vào của strategy có hai phiên bản ở 2/3 brief vì mô hình không tất định (AD-48), không vì thứ tự dữ kiện. Đóng ở lượt 20:56, mức L3 trong lab; ghi rõ câu cổng «cả ba vai một phiên bản đầu vào» chưa đạt.")
i = one(rows, "- AD-35: điểm của model trình diễn")
assert rows[i].endswith("so với baseline tất định.")
rows[i] = rows[i].rstrip() + (f" Tiến độ ở lượt 20:56, mức L3 trong lab: 8 brief WF-03 × ba lần = 24 lần chạy, {calls} lượt gọi; 24/24 có bản đầu, 24/24 bản đầu phải sửa; 38 lỗi lặp ở ba trường; "
                             f"118 câu chưa giải quyết; khoảng {num(round(per_run['in']['mean']))} token vào, {round(per_run['out']['mean'])} token ra, {seconds(latency['per_run']['mean'])} giây mỗi brief; "
                             f"báo cáo `{RESULTS}`. Chưa đóng: hai brief holdout bị từ chối ở bước nhập (AD-49), cổng chưa đạt ở vai strategy (AD-48).")
i = one(rows, "**M2 · Năng lực AI: đo thật và quyết định model.**")
old_order = "`AD-25` → `AD-34` → `AD-46` → `AD-35` → `AD-36`."
assert old_order in rows[i]
rows[i] = rows[i].replace(old_order, "`AD-25` → `AD-34` → `AD-46` → `AD-35` (đang làm; kèm `AD-48` và `AD-49`) → `AD-36`.")
i = one(rows, "Đã có bằng chứng: plan v1 → brief → manifest")
old_tail = "Chưa có: bảng tiêu chí và benchmark (AD-34, AD-35)."
assert rows[i].endswith(old_tail)
rows[i] = rows[i][:-len(old_tail)] + (f"Bảng 21 tiêu chí đã có (AD-34, lượt 19:58); benchmark đã đo 8/10 brief (AD-35, lượt 20:56, `$W/evidence/AD-35/benchmark.json`). Chưa có: số của hai nhóm người `service` và "
                                      "`inhouse` ở bộ holdout (AD-49); kết luận về tính không tất định của mô hình (AD-48); điểm của người làm Marketing.")
edit_cells(rows, "| Cùng một nội dung brief cho hai đầu vào mô hình:", 4,
           c4="Đã xử lý ở AD-46: manifest mới đánh số dữ kiện theo thứ tự liệt kê, manifest cũ đọc theo thứ tự lúc tạo (lượt 20:26). Đo lại trên fixture Hà Nội (lượt 20:26) và trên ba brief WF-03 của bộ holdout "
              "(lượt 20:56, mỗi brief ba lần): nhãn F theo thứ tự brief; đầu vào của director và research một phiên bản ở mọi brief. Phần còn lại của rủi ro (đầu vào của strategy đổi giữa các lần chạy) do mô hình không tất định, ghi ở dòng dưới")
insert_after(rows, "| Cùng một nội dung brief cho hai đầu vào mô hình:", [
    "| Mô hình ghim không tất định: cùng một đầu vào cho hai đầu ra khác nhau ở 8 cặp vai × brief trên 6/8 brief (đo ở AD-35); vai director không đổi | Số đo của benchmark thay đổi giữa các lần chạy; "
    "một brief × ba lần không đủ để nói về model; «đầu vào tái lập được» không kéo theo «đầu ra tái lập được» | Vòng tự động (AD-48); chủ dự án quyết nếu cần đổi tham số của máy chủ mô hình | Mở. Chưa truy nguyên nhân |",
    "| 10/25 brief WF-03 của bộ holdout không vào được quy trình vì đơn giá dùng đơn vị bán «service»; benchmark chỉ có số của 8/10 brief chọn, thiếu hai nhóm người `service` và `inhouse` | Kết luận về model chỉ đúng trên "
    "ba nhóm người có brief chạy được; số của holdout không đủ để nói «trên bộ holdout» | Chủ dự án (sửa bộ đề hay nới hợp đồng dữ kiện, AD-49) | Mở. Chờ quyết định |",
])
replace_row(rows, "| Hạng mục của vòng tự động |", "| Hạng mục của vòng tự động | 50 hạng mục (AD-00 đến AD-49): DONE 10, OPEN 38, IN_PROGRESS 1 (AD-35), BLOCKED 1 (AD-49, chờ chủ dự án) |")
i = one(rows, "| Kiểm thử |")
row = rows[i]
a = row.index("Cùng bộ có nhánh PostgreSQL")
assert row.startswith("| Kiểm thử | Mặc định 962 phép thử trên SQLite: 625 đạt, 337 bỏ qua, 0 lỗi, 0 xfail. ")
rows[i] = "| Kiểm thử | " + f"Mặc định {num(d_passed + d_skipped)} phép thử trên SQLite: {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail. " + row[a:]
i = one(rows, "| Chất lượng đầu ra |")
body = rows[i].rstrip()
assert body.endswith("sửa thứ tự làm đầu ra tái lập được chứ không làm đầu ra tốt hơn |"), body[-80:]
rows[i] = body[:-1].rstrip() + (f". Benchmark WF-03 (AD-35, lượt 20:56, 8 brief × ba lần, `$W/evidence/AD-35/benchmark.json`): 24/24 lần chạy có bản đầu, 24/24 bản đầu phải sửa theo rà soát của sản phẩm; "
                                f"38 lỗi lặp ở ba trường (`strategy.rationale` {issues['rationale']}, `measurement.test_hypothesis` {issues['test_hypothesis']}, `strategy.positioning` {issues['positioning']}); kết quả rà dẫn chứng: "
                                f"verified {bench['findings_by_outcome']['verified']}, editorial {bench['findings_by_outcome']['editorial']}, unresolved {bench['findings_by_outcome']['unresolved']}, "
                                f"needs_correction {bench['findings_by_outcome']['needs_correction']}, contradiction {bench['findings_by_outcome']['contradiction']}; 5/11 trường nhân viên trùng đề xuất tất định của Studio ở mọi lần chạy, "
                                "`measurement.measurement_method` trùng 3/24 lần; lỗi điển hình là chép câu có sẵn. Chưa có người chấm. |")
i = one(rows, "| Chi phí AI |")
base = rows[i].rstrip()
assert base.endswith("Phí nhà cung cấp 0 |")
rows[i] = base[:-len("Phí nhà cung cấp 0 |")].rstrip() + (f" Lượt 20:56 (AD-35): 24 run có mô hình, {calls} lượt gọi trên mô hình ghim, {num(tokens['in'])} token vào, {num(tokens['out'])} token ra; "
                                                         f"số khối `prompt eval time` trước và sau lượt là {before} và {after}. Phí nhà cung cấp 0 |")
replace_row(rows, "| Kế tiếp |",
            "| Kế tiếp | AD-48 (phiếu có ngân sách mô hình; đo thẳng tính không tất định của mô hình ghim), rồi đóng AD-35 (cần AD-48 và quyết định của chủ dự án ở AD-49), rồi AD-36. "
            "Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")
for line in rows:  # the dry run does not reach save(), so the row shape is checked here
    assert not line.startswith("|") or line.endswith("|"), line[:90]
assert sum(1 for line in rows if re.match(r"^\| (AD-[0-9A-Z]+) \|.*\| (DONE|OPEN|IN_PROGRESS|BLOCKED-\w+|DROPPED) \|$", line)) == 50
preview = [f"LEDGER new or changed lines ({sum(1 for line in rows if line not in set(text.split(eol)))})", ""]
preview += [line for line in rows if line not in set(text.split(eol))]
preview += ["", "ARCHIVE new lines", ""]
if not DRY:
    save(REPO, LEDGER, eol.join(rows))

# --- archive ----------------------------------------------------------------------------------
archive = load(REPO, ARCHIVE)
eol = eol_of(archive)
rows = archive.split(eol)
header = one(rows, "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
assert rows[header + 1] == "|---|---|---|---|---|---|"
rows[header + 2:header + 2] = [(
    f"| 2026-12-11, 20:56 đến {AT} | AD-35 | AD-35 mở, đo được 8/10 brief; AD-46 đóng. Công cụ: bộ chuyển brief `tests/holdout_brief.py` (phép thử `{NEW_TEST}`), `aggregate()` trong `scripts/strategy_stability.py`, "
    f"fixture `prepare_inputs` nhận dữ kiện, kênh, địa bàn, ngôn ngữ của case, hành trình đo `tests/browser_strategy_benchmark.py`. Sửa một câu sai ở tài liệu thiết kế (bộ đóng băng có 5 brief WF-03). "
    f"Cổng của AD-46 trên ba brief WF-03 của bộ holdout, mỗi brief ba lần: nhãn F theo thứ tự brief ở 3/3 brief; director và research mỗi vai một phiên bản đầu vào ở 3/3 brief; strategy hai phiên bản ở 2/3 brief, "
    f"vì đầu vào như nhau mà mô hình trả về hai đầu ra ({len(varied)} cặp vai × brief trên {len(briefs_varied)}/8 brief; director không đổi). Benchmark: 8 brief × ba lần = 24 lần chạy, {calls} lượt gọi (hạn mức 96), "
    f"0 lượt lỗi; 24/24 có bản đầu; 24/24 bản đầu phải sửa; 38 lỗi lặp; 118 câu chưa giải quyết; {num(tokens['in'])} token vào, {num(tokens['out'])} token ra. Hai brief holdout bị sản phẩm từ chối ở bước nhập "
    f"(đơn vị bán «service»; 10/25 brief WF-03 của holdout). Báo cáo `{RESULTS}` sinh bằng script. Thêm AD-48 (mô hình không tất định) và AD-49 (chờ chủ dự án). Không đổi `app/` hay `migrations/`, fingerprint vẫn APPROVED. "
    "Sai sót của chính lượt, đều đã sửa trước khi chốt: script mở hạng mục ghi `IN_PROGRESS` sai ô ở dòng AD-35 của mục 7; báo cáo viết «hai hoặc ba đầu ra» trong khi cùng một đầu vào chỉ cho hai đầu ra (sửa ở commit "
    f"`{CODE}`); ba lần chạy đầu của hành trình đo dừng vì công cụ, đều đã sửa rồi chạy tiếp, không chạy lại lần nào để lấy kết quả đẹp hơn. | "
    f"Công cụ `a149a0d`, `e4d3f3b`, `{TOOL}`; tài liệu `{DESIGN}`, `{REPORT}`, `{CODE}`; phiếu `{OPENING}`; phần ghi sổ ở commit của dòng này | "
    f"ruff sạch (`$W/logs/AD-35-ruff.log`). Phép thử mới: `{red}` khi chưa có bộ chuyển brief (lỗi thu thập), `{green}` khi có. Hành trình đo trên PostgreSQL lab với mô hình ghim: `{smoke1}` (lỗi dựng dữ kiện, 0 lượt gọi), `{smoke2}`, `{gate1}`, `{gate2}`, "
    f"`{gate3}`, `{frozen}` (log `$W/logs/AD-35-smoke-*.log`, `AD-35-gate-*.log`, `AD-35-frozen.log`). Cổng: `$W/evidence/AD-35/gate.json`. Benchmark: `$W/evidence/AD-35/benchmark.json`, `benchmark-digest.txt`. "
    f"Bộ mặc định `{floor}`, mã thoát 0 (`$W/logs/AD-35-default.log`). Tài liệu thiết kế sau khi sửa: `AD-34 design document: OK` (`$W/logs/AD-35-design-check.log`). Fixture: đường gọi cũ cho cùng đầu vào, fingerprint APPROVED "
    f"(`$W/logs/AD-35-fixture-compat.log`) | AD-48 (phiếu có ngân sách mô hình; đo thẳng trên máy chủ mô hình), rồi đóng AD-35, rồi AD-36 |")]
header_b = one(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header_b + 1] == "|---|---|---|---|---|---|"
rows[header_b + 2:header_b + 2] = [
    "| 2026-12-11 | Đóng AD-46 theo tín hiệu ở mục 7 (quyết định kèm phép thử; đã đo lại trên bộ holdout: nhãn F theo thứ tự brief, director và research mỗi vai một phiên bản đầu vào), đồng thời ghi rõ câu cổng chặt hơn ở "
    "phiếu AD-35 («cả ba vai một phiên bản đầu vào») chưa đạt ở vai strategy vì mô hình không tất định; phần đó chuyển thành AD-48 | Sự khác nhau của đầu vào strategy không còn do thứ tự dữ kiện: nhãn F và dữ kiện như nhau "
    "ở mọi lần chạy, phần khác nhau nằm ở đầu ra của vai trước; giữ AD-46 mở thì hạng mục treo vô thời hạn vì không thể đạt bằng sửa thứ tự dữ liệu | Giữ AD-46 `IN_PROGRESS` cho tới khi strategy một phiên bản (không đạt được bằng "
    "công việc của AD-46); viết lại câu cổng thành đạt (mất trung thực); đóng cả AD-35 (chưa đủ 10 brief) | `AD-46` đọc là `DONE` dễ bị hiểu là đầu ra đã tái lập được, trong khi vai strategy vẫn hai phiên bản ở 2/3 brief; "
    "`recheck` của manifest cũ mới kiểm ở mức hàm; nguyên nhân mô hình mới là suy luận, chưa đo trực tiếp | Vòng tự động, lượt 20:56; chủ dự án có thể bác |",
    "| 2026-12-11 | Cách đo benchmark WF-03: 5 brief đóng băng và 5 brief holdout, mỗi brief ba lần, giữ mọi lần trả về đầu; brief bị sản phẩm từ chối ở bước nhập được báo riêng, không cộng vào số của mô hình; không có điểm tổng hợp. "
    "Benchmark vẫn được chạy khi cổng của AD-46 chưa đạt ở vai strategy | "
    "Số của mô hình phải tách khỏi lỗi của bộ đề; một brief × ba lần cho thấy mô hình có tái lập được không; điểm tổng hợp sẽ che chỗ chưa đo. Chờ cổng đạt sẽ không làm số đo khác đi: phần chưa đạt nằm ở mô hình "
    "(AD-48), không ở thứ tự dữ kiện, và ngân sách của phiếu cho phép | Chạy mỗi brief một lần (không thấy mô hình đổi giữa các lần); bỏ brief bị từ chối mà "
    "không ghi (mất dấu thiếu hai nhóm người); gán 0 cho brief không vào được (sai: đó không phải lỗi của mô hình); dừng hết việc chờ cổng (treo cả benchmark vì một nguyên nhân ngoài hạng mục cổng) | Mỗi brief chỉ ba lần; hành động mua của brief holdout suy ra từ tên kênh; hai nhóm người `service` và `inhouse` "
    "chưa có số; phép đếm chữ của mô hình trong bản cho khách không phân biệt được chữ chép từ brief; số của benchmark ghi ra khi cổng theo câu chữ chưa đạt | Vòng tự động, lượt 20:56; chủ dự án có thể bác |",
]
header_d = one(rows, "| Bộ test | Kết quả |")
assert rows[header_d + 1] == "|---|---|"
ratio = f"{bench['fields_equal_to_studio_suggestion'] / bench['completed']:.1f}".replace(".", ",")
gate_cells = "; ".join(f"{key}: director {versions[key].split('/')[0]}, research {versions[key].split('/')[1]}, strategy {versions[key].split('/')[2]} phiên bản đầu vào trên 3 lần chạy; "
                      f"trả về y hệt: {'có' if gate['briefs'][key]['identical_returns'] else 'không'}" for key in GATE)
rows[header_d + 2:header_d + 2] = [
    f"| Cổng của AD-46 trên ba brief WF-03 của bộ holdout, mô hình ghim (`$W/evidence/AD-35/gate.json`) | `passed` false. {gate_cells}; nhãn F theo thứ tự brief (mô tả là F1, giá là F2): có ở cả ba brief. "
    f"Cùng một đầu vào, nhiều đầu ra: {len(varied)} cặp vai × brief trên {len(briefs_varied)}/8 brief ({', '.join(f'{key} {skill}' for key, skill in varied)}); director trả về một cặp câu ở mọi lần chạy |",
    f"| Benchmark WF-03, 8 brief × 3 lần chạy (`$W/evidence/AD-35/benchmark.json`) | {bench['runs']} lần chạy, {bench['completed']} hoàn thành (chờ QA với một tài liệu), {bench['attempts']} lượt gọi, {bench['failed_attempts']} lỗi; "
    f"{bench['needs_edit']}/{bench['completed']} bản đầu phải sửa; {sum(issues.values())} lỗi lặp (`strategy.rationale` {issues['rationale']}, `measurement.test_hypothesis` {issues['test_hypothesis']}, `strategy.positioning` {issues['positioning']}); "
    f"dẫn chứng: verified {bench['findings_by_outcome']['verified']}, editorial {bench['findings_by_outcome']['editorial']}, unresolved {bench['findings_by_outcome']['unresolved']}, needs_correction {bench['findings_by_outcome']['needs_correction']}, "
    f"contradiction {bench['findings_by_outcome']['contradiction']}; {bench['fields_equal_to_studio_suggestion']} trường trùng đề xuất của Studio ({ratio} trên 11 trường mỗi lần); "
    f"{bench['model_values_in_preview']} lần giá trị của mô hình xuất hiện trong bản cho khách; {num(tokens['in'])} token vào, {num(tokens['out'])} ra; mỗi lần chạy {num(per_run['in']['min'])} đến {num(per_run['in']['max'])} vào, "
    f"{num(per_run['out']['min'])} đến {num(per_run['out']['max'])} ra; mỗi lượt gọi {seconds(per_call['min'])} đến {seconds(per_call['max'])} s, trung bình {seconds(per_call['mean'])} s; mỗi lần chạy {seconds(latency['per_run']['min'])} đến "
    f"{seconds(latency['per_run']['max'])} s, trung bình {seconds(latency['per_run']['mean'])} s; {bench['briefs_with_one_input_version']}/8 brief một phiên bản đầu vào ở cả ba vai; "
    f"{bench['briefs_with_identical_returns']}/8 brief mô hình trả về y hệt. Hai brief không vào được: `service-01`, `inhouse-01` |",
    f"| Bộ mặc định (SQLite) trên cây đúng bằng commit `{DESIGN}` (hai commit sau đó `{REPORT}`, `{CODE}` chỉ thêm hoặc sửa tài liệu) | {floor_result}; `{floor}`; mã thoát 0. Log `$W/logs/AD-35-default.log` |",
]
insert_before(rows, "## F. Kiểm chứng lịch tự động", closed_brief[0:2] + [
    f"Đóng ở lượt định kỳ 20:56 ngày 11/12/2026, mức L3 trong lab, theo tín hiệu ở mục 7: quyết định kèm phép thử (lượt 20:26) và đo lại trên bộ holdout. Đã đo lại trên ba brief WF-03 của bộ holdout, mỗi brief ba lần: "
    "nhãn F theo thứ tự brief, director và research mỗi vai một phiên bản đầu vào ở 3/3 brief. Đầu vào của strategy có hai phiên bản ở 2/3 brief vì mô hình không tất định (AD-48); câu cổng «cả ba vai một phiên bản đầu vào» "
    "của phiếu AD-35 vì thế chưa đạt.",
    "",
] + closed_brief[2:] + [
    "",
    "**Kết quả.** Mã sửa ở commit `256a424` (lượt 20:26): manifest mới đánh số dữ kiện theo thứ tự liệt kê và ghi khóa `claim_order`; manifest cũ đọc theo thứ tự mã hiệu như lúc tạo; phép thử `tests/test_c3_fact_order.py` "
    f"đỏ với mã cũ, xanh với mã mới, trên SQLite và PostgreSQL lab; 508 manifest cũ trong lab được đọc đúng. Đo lại trên fixture Hà Nội (lượt 20:26): mỗi vai một phiên bản đầu vào. Đo lại trên ba brief WF-03 của bộ holdout "
    f"(lượt 20:56): nhãn F theo thứ tự brief ở 3/3 brief; director và research mỗi vai một phiên bản đầu vào ở 3/3 brief; strategy hai phiên bản ở 2/3 brief, do đầu vào như nhau mà mô hình trả về hai đầu ra "
    f"({len(varied)} cặp vai × brief trên {len(briefs_varied)}/8 brief của benchmark). Đóng ở lượt 20:56.",
    "",
    "**Thách thức dành cho người phản biện.** (1) «Đạt» ở đây nghĩa là nhãn F theo thứ tự brief và hai vai có một phiên bản đầu vào; vai strategy vẫn hai phiên bản ở 2/3 brief. Có nên coi AD-46 là đạt khi một phần của mục tiêu "
    "«cùng đầu vào mô hình ở mọi lần chạy» (trường 3 của phiếu) chưa đạt? (2) Ba brief holdout, mỗi brief ba lần, có đủ để nói thứ tự dữ kiện không còn là nguyên nhân không? (3) `recheck` của manifest cũ mới kiểm ở mức hàm và "
    "508 manifest cũ qua `chain()`; chưa có phép thử đầu cuối. (4) Nguyên nhân ở vai strategy mới là suy luận từ «đầu vào như nhau, đầu ra khác nhau»; chưa đo trực tiếp trên máy chủ mô hình (AD-48). "
    "(5) AD-46 do chính vòng tự động đóng, không có người duyệt riêng.",
    "",
])
if not DRY:
    save(REPO, ARCHIVE, eol.join(rows))
preview += [line for line in rows if line not in set(archive.split(eol))]
(Path(__file__).resolve().parent.parent / "tmp" / "ad35_close_preview.txt").write_text("\n".join(preview), encoding="utf-8")
print("dry run complete" if DRY else "written", "| preview lines:", len(preview), "| red:", red, "| green:", green, "| gate:", gate1, gate2, gate3, "| frozen:", frozen, "| calls:", calls, "| floor:", floor,
      "| varied:", len(varied), "| app", app_state, "| closed brief lines:", len(closed_brief))
