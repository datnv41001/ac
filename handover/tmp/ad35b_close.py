"""Record the fifteenth scheduled run in the ledger and archive. AD-35 stays IN_PROGRESS: the gate is met with the server's prompt cache off and not in
the default state; the run corrects its own earlier statement about /props, supplements AD-48, adds AD-51 and writes the next budget into the brief.

Usage: ad35b_close.py <repo> <W> <HEAD short> <AT> [--dry]
Run after the last commit of the run; the tree is then clean.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import edit_cells, eol_of, git, insert_after, insert_before, load, num, one, replace_row, save, summary_of  # noqa: E402

REPO, W, CODE, AT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
DRY = "--dry" in sys.argv[5:]
LOGS, COLD, BENCH = W / "logs", W / "evidence" / "AD-35" / "cold", W / "evidence" / "AD-35"
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"
OPENING, TOOL, LAST = "08cf0ee", "b10ce4e", "fcc7170"
RESULTS = "docs/AMC-AI-CAPABILITY-BENCHMARK-RESULTS.md"
TOOLS = sorted(["scripts/model_replay.py", "tests/test_model_replay.py", "tests/browser_strategy_benchmark.py", "tests/browser_strategy_model_return.py"])


def log(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def clock(values):
    """Lowest, mean and highest seconds with decimal commas."""
    return f"{values['min']:.2f}".replace(".", ","), f"{values['mean']:.2f}".replace(".", ","), f"{values['max']:.2f}".replace(".", ",")


# --- facts ------------------------------------------------------------------------------------
assert git(REPO, "rev-parse", "HEAD").strip().startswith(CODE) and not git(REPO, "status", "--short").strip()
history = git(REPO, "rev-list", "--reverse", f"{LAST}..HEAD").splitlines()
files = {line[:7]: sorted(git(REPO, "show", "--name-only", "--format=", line).split()) for line in history}
assert list(files) == [OPENING, TOOL, CODE], list(files)
assert files[OPENING] == [LEDGER] and files[TOOL] == TOOLS and files[CODE] == [RESULTS]
assert not git(REPO, "diff", "--name-only", LAST, "HEAD", "--", "app", "migrations").strip()
assert "All checks passed!" in log("AD-35b-ruff.log")
red = re.search(r"^1 error in [\d.]+s$", log("AD-35b-red.log"), re.M).group(0)
green, _ = summary_of(log("AD-35b-green.log"))
assert green.startswith("14 passed"), green
gate_log = log("AD-35b-cold-gate.log")
assert f"tree {TOOL} uncommitted=0" in gate_log.split("\n")[0] and "pytest exit=0" in gate_log, gate_log.split("\n")[0]
gate_run, gate_secs = summary_of(gate_log)
assert gate_run.startswith("1 passed in 2"), gate_run
default = log("AD-35b-default.log")
assert f"tree {TOOL} uncommitted=0" in default.split("\n")[0], default.split("\n")[0]
floor, floor_secs = summary_of(default)
assert int(re.search(r"pytest exit=(\d+)", default).group(1)) == 0
d_passed, d_skipped = int(re.search(r"(\d+) passed", floor).group(1)), int(re.search(r"(\d+) skipped", floor).group(1))
d_subtests = int(re.search(r"(\d+) subtests passed", floor).group(1))
assert (d_passed, d_skipped, d_subtests) == (635, 337, 43) and " failed" not in floor and " xfail" not in floor, floor  # 633 + 2 new, no new skip
floor_result = (f"{num(d_passed + d_skipped)} phép thử thu thập, {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail, {num(d_subtests)} subtest đạt "
                f"({floor_secs.replace('.', ',')} s)")
comparison = read_json(COLD / "comparison.json")
GATE = ("seller-01", "materials-01", "agency-01")
assert comparison["gate"]["default"]["passed"] is False and comparison["gate"]["cold"]["passed"] is True and tuple(comparison["briefs"]) == GATE
cold_total, default_total = comparison["totals"]["cold"], comparison["totals"]["default"]
one_default = sum(comparison["briefs"][key]["default"]["one_input_version"] for key in GATE)
same_default = sum(comparison["briefs"][key]["default"]["identical_returns"] for key in GATE)
assert (one_default, same_default) == (1, 1)
assert cold_total["attempts"] == 27 and cold_total["failed_attempts"] == 0 and cold_total["completed"] == cold_total["runs"] == cold_total["needs_edit"] == 9
assert all(comparison["briefs"][key]["cold"]["one_input_version"] and comparison["briefs"][key]["cold"]["identical_returns"] for key in GATE)
assert all(comparison["briefs"][key]["facts_numbered_as_listed"] == {"default": True, "cold": True} for key in GATE)
assert cold_total["needs_edit"] == default_total["needs_edit"] == 9
order = comparison["field_order"]
test = order["key_order_test"]
tests = {call["key"]: call for call in test["calls"] if call.get("content")}
lost = test["call_without_a_kept_answer"]
assert sorted(tests) == ["seller-01-research-1", "seller-01-strategy-1"] and lost and not lost["answer_kept"]
assert order["journey_returns_checked"] == order["equal_to_the_application_property_order"] == 99
assert (order["rebuilt_bodies_with_another_property_order"], order["rebuilt_bodies"]) == (48, 72)
first_run = comparison["cold_against_first_default_run"]
assert [name for name, part in first_run.items() if not part["same_return"]] == ["materials-01:strategy", "agency-01:strategy"]
before, after = log("AD-35b-model-before.txt").strip(), log("AD-35b-model-after.txt").strip()
final = re.search(r"after: (\d+)", log("AD-35b-order-after.txt")).group(1)
assert (before, after, final) == ("162", "189", "192") and int(final) - int(before) == cold_total["attempts"] + len(tests) + 1 == 30  # the budget of this step
tokens_in = cold_total["tokens_in"] + sum(call["prompt_tokens"] for call in tests.values()) + lost["prompt_tokens_evaluated"][0]
tokens_out = cold_total["tokens_out"] + sum(call["output_tokens"] for call in tests.values()) + lost["tokens_generated"][0]
auto = log("AD-35b-automation-check.log")
assert auto.count("IDENTICAL") == 1 and "DIFFERENT" not in auto
app_state = re.search(r"enabled: (\d) \| status: (\w+)", auto).groups()
assert app_state == ("1", "active"), app_state
checked = datetime.fromtimestamp((LOGS / "AD-35b-automation-check.log").stat().st_mtime).strftime("%H:%M")
tally = (LOGS / "run-tally.log").read_text(encoding="utf-8").splitlines()
assert len(tally) == int((LOGS / "run-tally.folded").read_text(encoding="utf-8").strip()), (len(tally),)
props, props2 = log("AD-35b-server-props.log"), log("AD-35b-server-props-2.log")
assert "root /props: 200 | under /v1: 404" in props and all(part in props for part in ('build_info: "b12648-44d50873b"', "total_slots: 1", "min_p: 0.05"))
assert "n_ctx: 8192" in props2 and "seed: 4294967295" in props2 and "repeat_penalty: 1.0" in props2 and "params mentioning cache: {}" in props2
report = (REPO / RESULTS).read_text(encoding="utf-8")
assert "## 8. Vì sao cùng một đầu vào cho nhiều đầu ra (đo thẳng ở AD-48 và ở lượt 22:15)" in report and "**Cổng của AD-46 trên ba brief holdout" in report
cold_low, cold_mean, cold_high = clock(cold_total["seconds_per_call"])
default_low, default_mean, default_high = clock(default_total["seconds_per_call"])
research, strategy = tests["seller-01-research-1"], tests["seller-01-strategy-1"]
key_summary = (f"mỗi vai một phiên bản đầu vào và mô hình trả về y hệt ở {len(GATE)}/{len(GATE)} brief ở trạng thái tắt bộ nhớ đệm prompt "
               f"({one_default}/{len(GATE)} brief ở trạng thái mặc định)")
short_summary = f"mỗi vai một phiên bản đầu vào và mô hình trả về y hệt ở {len(GATE)}/{len(GATE)} brief (trạng thái mặc định: {one_default}/{len(GATE)} brief có một phiên bản đầu vào ở cả ba vai)"


# --- ledger -----------------------------------------------------------------------------------
text = load(REPO, LEDGER)
eol = eol_of(text)
rows = text.split(eol)
i = one(rows, "| Milestone |")
old_tail = "`AD-35` đang làm: đã đo 8 brief; còn đo lại cổng ở trạng thái tắt bộ nhớ đệm và hai brief chờ quyết định AD-49. Kế tiếp `AD-35` (đo cổng ở trạng thái tắt bộ nhớ đệm) → `AD-36` (mục 9)"
assert old_tail in rows[i]
rows[i] = rows[i].replace(old_tail, f"`AD-35` đang làm: đã đo 8 brief ở trạng thái mặc định và ba brief của cổng ở trạng thái tắt bộ nhớ đệm ({short_summary}); còn năm brief đóng băng chưa đo ở trạng thái đó "
                                    "và hai brief chờ quyết định AD-49. Kế tiếp `AD-35` (đo năm brief đóng băng ở trạng thái tắt bộ nhớ đệm) → `AD-36` (mục 9)")
replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | `AD-35` (IN_PROGRESS, mở lúc 20:56; lượt 22:15 đo cổng ở trạng thái tắt bộ nhớ đệm prompt): benchmark WF-03 trên 10 brief, mỗi brief ba lần. Báo cáo `{RESULTS}` (commit `{CODE}`) có bảng cổng ở hai trạng thái (mục 4) "
    f"và nguyên nhân thứ hai của việc cùng một đầu vào cho nhiều đầu ra (mục 8). Việc còn lại của AD-35 không phụ thuộc chủ dự án: đo năm brief đóng băng ở trạng thái tắt bộ nhớ đệm (tối đa 48 lượt gọi, đã ghi ở trường 9 của phiếu). "
    "Chờ chủ dự án: AD-49 (hai brief bị từ chối ở bước nhập), AD-50, AD-51 (phần quyết định) và xác nhận cách đọc câu cổng |")
i = one(rows, "| Việc kế |")
assert rows[i].startswith("| Việc kế | AD-35 tiếp tục:") and "Kế thừa:" in rows[i]
rows[i] = ("| Việc kế | AD-35 tiếp tục: đo năm brief đóng băng (`v2-01`, `v2-03`, `v2-05`, `v2-07`, `v2-09`) ở trạng thái tắt bộ nhớ đệm prompt, để báo cáo có số ở trạng thái tham chiếu cho cả tám brief đo được. "
           "Ngân sách tối đa 48 lượt gọi đã ghi ở trường 9 của phiếu. Đầu lượt cập nhật phiếu ở mục 8 rồi mới gọi mô hình. (1) Kiểm máy chủ còn cùng bản build (`/props` ở gốc máy chủ, không có dưới `/v1`). "
           "(2) Chạy hành trình đo với `AMC_BENCHMARK_CACHE=off`, `AMC_BENCHMARK_CASES` là năm brief đó, `AMC_BENCHMARK_RUNS=1-3`, bằng chứng vào `$W/evidence/AD-35/cold/`; không đặt `AMC_BENCHMARK_GATE` để "
           "`gate.json` của ba brief holdout còn nguyên; phép thử tự kiểm mỗi lượt có `cached_tokens` bằng 0. (3) So với trạng thái mặc định bằng `$W/tmp/ad35b_compare.py` (mở rộng cho tám brief) và ghi thêm vào báo cáo "
           "qua `$W/tmp/ad35_results.py` (sửa script sinh, không sửa tài liệu trực tiếp). Chờ chủ dự án: AD-49 (10/25 brief holdout không vào được quy trình), AD-50, AD-51 và xác nhận cách đọc câu cổng. Sau AD-35: AD-36. "
           + rows[i][rows[i].index("Kế thừa:"):])
replace_row(rows, "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 22:15 đến {AT}: AD-35 tiếp tục ở mức L3 trong lab: đo lại cổng của AD-46 trên ba brief holdout ở trạng thái tắt bộ nhớ đệm prompt của máy chủ. Trước khi gọi: cập nhật phiếu (ngân sách tối đa 30 lượt); "
    f"hành trình đo nhận biến thể tự gửi yêu cầu (thêm `cache_prompt: false`, giữ `seed: 42`) và ghi trạng thái máy chủ của mỗi lượt; phép thử hành trình ở trạng thái đó: `{gate_run}` cho 9 lần chạy. Đo: 27 lượt gọi, 0 lỗi, máy chủ báo dùng lại 0 token ở mọi lượt; "
    f"{num(cold_total['tokens_in'])} token vào, {num(cold_total['tokens_out'])} token ra; mỗi lượt gọi {cold_low} đến {cold_high} giây (trung bình {cold_mean}). Kết quả của cổng: {key_summary}; nhãn F theo thứ tự brief ở 3/3 brief ở cả hai trạng thái. "
    f"Chất lượng cũng đổi theo trạng thái: 9/9 bản phải sửa ở cả hai, lỗi lặp {cold_total['repeated_issues']} ở trạng thái tắt bộ nhớ đệm so với {default_total['repeated_issues']} trên cùng ba brief. "
    f"Phát hiện và đo thêm: máy chủ buộc đầu ra liệt kê các thuộc tính theo thứ tự trong schema của yêu cầu, và đổi thứ tự thì đầu ra đổi. Ứng dụng nhận thứ tự này từ cách PostgreSQL sắp khóa (`jsonb`); 72 thân dựng lại ở AD-48 giữ thứ tự khai báo "
    f"(khác ở {order['rebuilt_bodies_with_another_property_order']}/{order['rebuilt_bodies']} thân), nên phép đo AD-48 đã gửi một thân được tuần tự khác. Hai lượt kiểm (cùng hàm gửi, chỉ khác thứ tự khóa) cho đúng đầu ra của hành trình ở `seller-01` research và strategy. "
    "Một lượt thứ ba định làm đối chứng nhưng script lỗi sau khi máy chủ trả lời nên đầu ra không được lưu; chỉ còn nhật ký máy chủ (888 token phải tính, 101 token sinh ra). Tổng 30 lượt gọi, đúng hạn mức. "
    f"Sửa sai của lượt 21:45: máy chủ có `/props` ở gốc máy chủ (không có dưới `/v1`); câu «không mở endpoint đọc thiết lập mặc định» là sai. Báo cáo (commit `{CODE}`) thêm bảng cổng hai trạng thái ở mục 4 và nguyên nhân thứ hai ở mục 8. "
    f"Thêm AD-51 (mở). Phép thử mới: `{red}` khi chưa có biến thể, `{green}` khi có; ruff sạch. Bộ mặc định trên cây đúng bằng commit `{TOOL}` (commit sau đó `{CODE}` chỉ sửa một tài liệu): {floor_result}. "
    f"Không đổi `app/` hay `migrations/`; fingerprint vẫn `APPROVED`. Lịch: ứng dụng báo `enabled` {app_state[0]}, trạng thái `{app_state[1]}`. Phiếu `{OPENING}`, công cụ `{TOOL}`, tài liệu `{CODE}`, cộng commit ghi sổ |")
replace_row(rows, "| Lịch |",
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 11/12/2026 lúc {checked}). Ứng dụng báo `enabled` {app_state[0]}, trạng thái `{app_state[1]}`; hai lượt trước ứng dụng báo tạm dừng nhưng lượt vẫn tới. Lượt kế kiểm lại cờ này có ổn định không. "
    "Mười lăm lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 kế tiếp sau một lượt có tiến triển nữa |")
i = one(rows, "| Chờ chủ dự án |")
assert rows[i].endswith("mỗi lượt gọi chậm hơn khoảng hai giây (đo ở AD-48) |")
rows[i] = rows[i][:-len(" |")].rstrip() + (f". Thêm từ lượt 22:15: (a) xác nhận cách đọc câu cổng của AD-35: cổng đạt ở trạng thái tắt bộ nhớ đệm prompt và không đạt ở trạng thái mặc định ({one_default}/{len(GATE)} brief); vòng tự động báo cả hai trạng thái, "
                                         "không viết lại câu cổng. (b) AD-51: thứ tự thuộc tính trong schema của yêu cầu đổi đầu ra của mô hình, mà ứng dụng đang nhận thứ tự đó từ cách PostgreSQL sắp khóa; có ghim thứ tự này tường minh ở nơi dựng schema không |")
i = one(rows, "| Sàn test |")
row = rows[i]
a, b = row.index("Cùng bộ có nhánh PostgreSQL"), row.index("Bộ PostgreSQL đầy đủ chưa chạy lại")
middle = row[a:b].rstrip()
assert "AMC-TEST-SKIP-INVENTORY.md" in middle and middle.endswith("."), middle[-60:]
rows[i] = ("| Sàn test | " + f"Mặc định (SQLite), đo ở lượt 22:15 trên cây đúng bằng commit `{TOOL}` (commit sau đó `{CODE}` chỉ sửa một tài liệu): {floor_result}. "
           f"So với sàn cũ (633 đạt, 337 bỏ qua): thêm hai phép thử của `tests/test_model_replay.py`; số bỏ qua không đổi. " + middle +
           " Bộ PostgreSQL đầy đủ chưa chạy lại sau khi đổi ba tệp `app/` của AD-46, nên số đo của lượt 15:53 chưa phản ánh thay đổi này; từ đó đến lượt 22:15 không lượt nào đổi tệp dưới `app/` hay `migrations/` "
           "(fingerprint vẫn `APPROVED`). Fixture `tests/campaign_planner_fixtures.py` nhận thêm tham số `fact_list` và đọc kênh, địa bàn, ngôn ngữ của case; đường gọi cũ cho cùng đầu vào (kiểm bằng script, `$W/logs/AD-35-fixture-compat.log`); "
           "13 tệp phép thử của bộ mặc định gọi fixture này và đạt trên SQLite; các hành trình `browser_*` cũ không thuộc bộ mặc định nên chưa chạy lại với fixture đã đổi. Phép thử hành trình `browser_strategy_benchmark.py` chạy đích danh ở trạng thái tắt bộ nhớ đệm: "
           f"`{gate_run}` (`$W/logs/AD-35b-cold-gate.log`) |")
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 15 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 15 | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 7 | Sau một lần review 8; review gần nhất ở đầu lượt 18:57 ngày 11/12/2026 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 15 | Chỉ sau một lần rà 32; review 8 không đổi số này |")
i = one(rows, "**Checkpoint cho lượt kế (ghi lúc ")
lessons = rows[i][rows[i].index("Bài học cần giữ:"):rows[i].index("Điều kiện cần kiểm đầu lượt:")]
assert lessons.startswith("Bài học cần giữ: (1)") and "(23) tệp bằng chứng của phép đo" in lessons
rows[i] = (f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: AD-35 tiếp tục theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-35`. Bắt đầu bằng: đọc bảng cổng hai trạng thái ở mục 4 và mục 8 của `{RESULTS}`, dòng AD-35, AD-49, AD-50 và AD-51 ở mục 7, "
    "phiếu AD-35 ở mục 8, `$W/evidence/AD-35/cold/comparison.json`; cập nhật phiếu trước khi gọi mô hình (ngân sách mới tối đa 48 lượt gọi đã ghi ở trường 9). Việc của lượt: chạy hành trình đo ở trạng thái tắt bộ nhớ đệm cho năm brief đóng băng, mỗi brief ba lần; "
    "so với trạng thái mặc định; ghi thêm vào báo cáo qua script sinh (sửa script, không sửa tài liệu trực tiếp). Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27; máy chủ mô hình giữ bộ nhớ đệm prompt, "
    "trạng thái mặc định của một lượt gọi phụ thuộc lịch sử máy chủ; máy chủ buộc đầu ra theo thứ tự thuộc tính của schema trong yêu cầu. "
    + lessons.rstrip(" .") + "; (24) trước khi dò một endpoint của máy chủ, xem ứng dụng tự gọi địa chỉ nào: lượt 21:45 dò `/props` dưới `/v1` nên ghi sai là máy chủ không mở endpoint đọc thiết lập mặc định, trong khi `/props` nằm ở gốc máy chủ; "
    "(25) digest chuẩn (sắp xếp khóa) không thấy thứ tự khóa, mà thứ tự thuộc tính trong schema đổi đầu ra của mô hình: một công cụ đo ngoài ứng dụng phải gửi thân yêu cầu đúng thứ tự khóa của ứng dụng (PostgreSQL `jsonb`: khóa ngắn trước, rồi theo byte), nếu không là đo một yêu cầu khác; "
    "(26) mọi câu «ở cả ba brief», «mọi lần» phải kiểm bằng script trước khi viết: lượt này suýt ghi ba lần chạy tắt bộ nhớ đệm trùng lần chạy 1 ở cả ba brief, chỉ đúng ở `seller-01`; "
    "(27) ghi câu trả lời của mỗi lượt gọi mô hình xuống tệp ngay khi nhận, trước mọi phép tính khác: một lượt gọi bị lỗi script sau khi máy chủ trả lời nên mất đầu ra; "
    "(28) khi so đầu ra của hai phép đo, dùng một cách băm cho cả hai và lọc theo thân yêu cầu; (29) chạy script chốt ở chế độ xem trước rồi đọc lại bản xem trước trước khi ghi. "
    "Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
i = one(rows, "| AD-35 |")
old_tail = "Bước kế: đo lại cổng ở trạng thái tắt bộ nhớ đệm (tối đa 30 lượt gọi); hai brief còn lại chờ AD-49 | IN_PROGRESS |"
assert rows[i].endswith(old_tail)
rows[i] = rows[i][:-len(old_tail)].rstrip() + (f" Lượt 22:15: đo lại cổng ở trạng thái tắt bộ nhớ đệm prompt (27 lượt gọi): {short_summary}; câu cổng giữ nguyên, báo cáo nêu cả hai trạng thái. "
                                      "Bước kế: đo năm brief đóng băng ở trạng thái tắt bộ nhớ đệm (tối đa 48 lượt gọi, đã ghi ở phiếu); hai brief còn lại chờ AD-49; cách đọc câu cổng chờ chủ dự án xác nhận | IN_PROGRESS |")
i = one(rows, "| AD-46 |")
assert rows[i].endswith("câu cổng «cả ba vai một phiên bản đầu vào» của phiếu AD-35 vì thế chưa đạt | DONE |")
rows[i] = rows[i][:-len(" | DONE |")] + ". Bổ sung ở lượt 22:15: đo lại ở trạng thái tắt bộ nhớ đệm prompt của máy chủ, cả ba vai một phiên bản đầu vào ở 3/3 brief (báo cáo AD-35, mục 4) | DONE |"
i = one(rows, "| AD-48 |")
assert rows[i].endswith("Việc còn lại thuộc AD-50 (chờ chủ dự án) và AD-35 (đo cổng ở trạng thái tắt bộ nhớ đệm) | DONE |")
rows[i] = rows[i][:-len(" | DONE |")] + (f". Bổ sung và sửa ở lượt 22:15 (AD-35): phép đo gửi lại thân dựng lại với thứ tự thuộc tính của schema khác thứ tự ứng dụng gửi ở {order['rebuilt_bodies_with_another_property_order']}/{order['rebuilt_bodies']} thân "
                                         "(digest chuẩn không thấy khác biệt này), nên đầu ra research và strategy của phép đo là trả lời của một thân được tuần tự khác, không so được với lượt benchmark; thân director trùng thứ tự nên so được. "
                                         "Câu «không mở endpoint đọc thiết lập mặc định» của lượt 21:45 sai: `/props` có ở gốc máy chủ. Kết luận về bộ nhớ đệm giữ nguyên cho đường ứng dụng (ba lần chạy tắt bộ nhớ đệm cho một đầu ra mỗi vai ở 3/3 brief) | DONE |")
insert_after(rows, "| AD-50 |", [
    f"| AD-51 | 5 · Thứ tự các thuộc tính trong schema của yêu cầu đổi đầu ra của mô hình (đo ở AD-35, lượt 22:15): máy chủ buộc đầu ra liệt kê các thuộc tính theo đúng thứ tự trong yêu cầu; cùng một yêu cầu theo digest chuẩn cho hai đầu ra khác nhau khi đổi thứ tự khóa "
    f"(kiểm ở `{research['key']}` và `{strategy['key']}`). Ứng dụng đọc thân yêu cầu từ PostgreSQL `jsonb` nên đang nhận thứ tự này từ cách nơi lưu trữ sắp khóa, không từ một quyết định trong mã; digest chuẩn của benchmark không thấy khác biệt này | "
    "(a) Vòng tự động: hành trình đo ghi thứ tự trường của mỗi đầu ra và so với thứ tự thuộc tính của yêu cầu; công cụ gửi lại gửi đúng thứ tự của ứng dụng hoặc ghi rõ thứ tự đã dùng; phép thử thuần cho phần ghi. "
    "(b) Chủ dự án quyết: có ghim thứ tự thuộc tính tường minh ở nơi dựng schema hay không; nếu chạm tệp đóng băng thì đi qua quy trình `auto_runtime_lock.py` | OPEN |",
])
i = one(rows, "**Phụ thuộc.**")
assert rows[i].endswith("AD-35 đo lại cổng ở trạng thái tắt bộ nhớ đệm không phụ thuộc AD-50.")
rows[i] = rows[i].rstrip() + " AD-51 dùng số đo của AD-35; AD-35 không phụ thuộc AD-51."
# --- section 8: the AD-35 brief records this step and its next budget
brief_start = one(rows, "### AD-35 · Benchmark WF-03 với model trình diễn")
brief_end = one(rows, "## 9. Milestone hiện tại và tiêu chí")
touched = set()
for index in range(brief_start, brief_end):
    line = rows[index]
    if line.startswith("| 6. Scope |"):
        rows[index] = line.rstrip(" |") + (" Kết quả của lượt 22:15: đã đo ba brief của cổng ở trạng thái đó (`$W/evidence/AD-35/cold/gate.json`, `comparison.json`); kiểm thêm thứ tự khóa của thân yêu cầu (`key-order-test.json`). "
                                          "Bước kế: đo năm brief đóng băng ở trạng thái đó. |")
        touched.add(6)
    elif line.startswith("| 9. Technical constraints |"):
        old = "Đã dùng của hạn mức này: 0. Lượt 22:15 dự kiến dùng 27 lượt gọi của hạn mức này: ba brief × ba lần × ba lượt, tất cả ở trạng thái tắt bộ nhớ đệm."
        assert old in line, line[-260:]
        rows[index] = line.replace(old, "Đã dùng của hạn mức này: 30 (27 cho cổng; 2 cho phép kiểm thứ tự khóa ở mục 8 của báo cáo; 1 lượt gọi bị lỗi công cụ sau khi máy chủ trả lời nên đầu ra không được lưu, chỉ còn nhật ký máy chủ).").rstrip(" |") + (
            " Ngân sách cho bước kế tiếp, ghi trước khi gọi mô hình (lượt 22:15): tối đa 48 lượt gọi (năm brief đóng băng × ba lần × ba lượt = 45, cộng 3 dự phòng), tất cả ở trạng thái tắt bộ nhớ đệm prompt; "
            "không dùng 24 lượt còn lại của hạn mức cũ cho việc khác. Đã dùng của hạn mức này: 0. |")
        touched.add(9)
    elif line.startswith("| 10. Acceptance criteria |"):
        rows[index] = line.rstrip(" |") + (f" Lượt 22:15: cổng đo ở trạng thái tắt bộ nhớ đệm prompt đạt ở {len(GATE)}/{len(GATE)} brief (mỗi vai một phiên bản đầu vào, mô hình trả về y hệt, nhãn F theo thứ tự brief); ở trạng thái mặc định không đạt ({one_default}/{len(GATE)}). "
                                          "Câu cổng giữ nguyên, báo cáo nêu cả hai trạng thái. Còn chờ: 10 brief đủ ba lần chạy (AD-49) và xác nhận của chủ dự án về cách đọc câu cổng. |")
        touched.add(10)
    elif line.startswith("| 11. Test requirements |"):
        rows[index] = line.rstrip(" |") + f" Phép thử hành trình `browser_strategy_benchmark.py` chạy đích danh với `AMC_BENCHMARK_CACHE=off`: `{gate_run}` |"
        touched.add(11)
    elif line.startswith("| 14. Required evidence |"):
        rows[index] = line.rstrip(" |") + " Thêm ở lượt 22:15: `$W/evidence/AD-35/cold/comparison.json`, `key-order-test.json`, `call-28-server-log.txt`. |"
        touched.add(14)
    elif line.startswith("| 15. Stop, rollback, handoff |"):
        rows[index] = line.rstrip(" |") + " Bàn giao từ lượt 22:15: đo năm brief đóng băng ở trạng thái tắt bộ nhớ đệm (ngân sách 48 lượt gọi đã ghi ở trường 9); chờ chủ dự án: AD-49, AD-50, AD-51 và xác nhận cách đọc câu cổng. |"
        touched.add(15)
assert touched == {6, 9, 10, 11, 14, 15}, touched
i = one(rows, "- AD-35: điểm của model trình diễn")
old_tail = "chưa đạt ở trạng thái mặc định, sẽ đo lại ở trạng thái tắt bộ nhớ đệm. Đã có: mục 8 của báo cáo với bằng chứng của AD-48."
assert rows[i].endswith(old_tail), rows[i][-200:]
rows[i] = rows[i][:-len(old_tail)] + (f"chưa đạt ở trạng thái mặc định. Đo lại ở lượt 22:15 ở trạng thái tắt bộ nhớ đệm (27 lượt gọi): {short_summary}; cùng ba brief có 9/9 bản đầu phải sửa, {cold_total['repeated_issues']} lỗi lặp "
                                      f"({default_total['repeated_issues']} ở trạng thái mặc định), {num(cold_total['tokens_in'])} token vào, {num(cold_total['tokens_out'])} token ra, mỗi lượt gọi trung bình {cold_mean} giây. "
                                      "Báo cáo có bảng hai trạng thái ở mục 4 và nguyên nhân thứ hai ở mục 8 (thứ tự thuộc tính của schema trong thân yêu cầu; AD-51). Còn: năm brief đóng băng chưa đo ở trạng thái tắt bộ nhớ đệm.")
i = one(rows, "**M2 · Năng lực AI: đo thật và quyết định model.**")
old_order = "`AD-35` (đang làm; `AD-48` đã đóng ở lượt 21:45; `AD-49` và `AD-50` chờ chủ dự án) → `AD-36`."
assert old_order in rows[i]
rows[i] = rows[i].replace(old_order, "`AD-35` (đang làm; `AD-48` đã đóng ở lượt 21:45; `AD-49` và `AD-50` chờ chủ dự án; `AD-51` mở) → `AD-36`.")
i = one(rows, "Đã có bằng chứng: plan v1 → brief → manifest")
old_tail = "Chưa có: số của hai nhóm người `service` và `inhouse` ở bộ holdout (AD-49); cổng ở trạng thái tắt bộ nhớ đệm (bước kế của AD-35); điểm của người làm Marketing."
assert rows[i].endswith(old_tail)
rows[i] = rows[i][:-len(old_tail)] + (f"Cổng của AD-46 ở trạng thái tắt bộ nhớ đệm prompt (AD-35, lượt 22:15, `$W/evidence/AD-35/cold/gate.json`): {short_summary}. "
                                      "Chưa có: số của hai nhóm người `service` và `inhouse` ở bộ holdout (AD-49); số của năm brief đóng băng ở trạng thái tắt bộ nhớ đệm (bước kế của AD-35); điểm của người làm Marketing.")
edit_cells(rows, "| Mô hình ghim không tất định:", 4,
           c4=f"Đã truy ở AD-48 (lượt 21:45) và đo lại ở AD-35 (lượt 22:15): qua đường ứng dụng với `cache_prompt: false`, ba lần chạy cho một đầu ra mỗi vai ở 3/3 brief của cổng; ở trạng thái mặc định {one_default}/3. "
              "Còn mở: ứng dụng chạy ở trạng thái mặc định (AD-50); năm brief đóng băng chưa đo ở trạng thái tắt bộ nhớ đệm; cơ chế số học chưa đo")
insert_after(rows, "| Mô hình ghim không tất định:", [
    f"| Thứ tự thuộc tính trong schema của yêu cầu đổi đầu ra của mô hình; ứng dụng nhận thứ tự đó từ cách PostgreSQL sắp khóa (`jsonb`), digest chuẩn của benchmark không thấy khác biệt này (đo ở AD-35, lượt 22:15: khác ở "
    f"{order['rebuilt_bodies_with_another_property_order']}/{order['rebuilt_bodies']} thân dựng lại) | Đổi nơi lưu trữ hoặc cách tuần tự thân yêu cầu làm đầu ra đổi mà không ai đổi trọng số hay lời dẫn; một công cụ đo ngoài ứng dụng so nhầm nếu gửi thứ tự khác | "
    "Chủ dự án quyết có ghim thứ tự tường minh không (AD-51); vòng tự động làm phần đo | Mở. AD-51 |",
])
replace_row(rows, "| Hạng mục của vòng tự động |", "| Hạng mục của vòng tự động | 52 hạng mục (AD-00 đến AD-51): DONE 11, OPEN 38, IN_PROGRESS 1 (AD-35), BLOCKED 2 (AD-49, AD-50; chờ chủ dự án) |")
i = one(rows, "| Kiểm thử |")
row = rows[i]
a = row.index("Cùng bộ có nhánh PostgreSQL")
assert row.startswith("| Kiểm thử | Mặc định 970 phép thử trên SQLite: 633 đạt, 337 bỏ qua, 0 lỗi, 0 xfail. ")
rows[i] = "| Kiểm thử | " + f"Mặc định {num(d_passed + d_skipped)} phép thử trên SQLite: {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail. " + row[a:]
i = one(rows, "| Chất lượng đầu ra |")
body = rows[i].rstrip()
assert body.endswith("nên so sánh các lần chạy phải tính trạng thái máy chủ. Chưa có người chấm. |"), body[-90:]
cold_findings, default_findings = cold_total["findings_by_outcome"], default_total["findings_by_outcome"]
rows[i] = body[:-len("Chưa có người chấm. |")].rstrip() + (f" Đo ở trạng thái tắt bộ nhớ đệm prompt (AD-35, lượt 22:15, ba brief của cổng × ba lần): {cold_total['needs_edit']}/{cold_total['completed']} bản đầu phải sửa; "
                                           f"{cold_total['repeated_issues']} lỗi lặp ở ba trường ({default_total['repeated_issues']} ở trạng thái mặc định trên cùng ba brief); kết quả rà dẫn chứng: verified {cold_findings['verified']}, "
                                           f"editorial {cold_findings['editorial']}, unresolved {cold_findings['unresolved']}, needs_correction {cold_findings['needs_correction']}, contradiction {cold_findings['contradiction']} "
                                           f"(trạng thái mặc định: contradiction {default_findings['contradiction']}, unresolved {default_findings['unresolved']}). Chưa có người chấm. |")
i = one(rows, "| Chi phí AI |")
base = rows[i].rstrip()
assert base.endswith("số khối `prompt eval time` trước và sau lượt là 132 và 162. Phí nhà cung cấp 0 |")
rows[i] = base[:-len("Phí nhà cung cấp 0 |")].rstrip() + (f" Lượt 22:15 (AD-35): {int(final) - int(before)} lượt gọi trên máy chủ mô hình ghim qua loopback (27 qua hành trình đo ở trạng thái tắt bộ nhớ đệm prompt, 3 gửi thẳng), "
                                                         f"{num(tokens_in)} token vào, {num(tokens_out)} token ra (lượt bị lỗi công cụ chỉ có số của máy chủ); số khối `prompt eval time` trước và sau lượt là {before} và {final}. Phí nhà cung cấp 0 |")
replace_row(rows, "| Kế tiếp |",
            "| Kế tiếp | AD-35 (đo năm brief đóng băng ở trạng thái tắt bộ nhớ đệm prompt; tối đa 48 lượt gọi), rồi AD-36. Chờ chủ dự án: AD-49, AD-50, AD-51 và xác nhận cách đọc câu cổng của AD-35. Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")
for line in rows:  # the dry run does not reach save(), so the row shape is checked here
    assert not line.startswith("|") or line.endswith("|"), line[:90]
assert sum(1 for line in rows if re.match(r"^\| (AD-[0-9A-Z]+) \|.*\| (DONE|OPEN|IN_PROGRESS|BLOCKED-\w+|DROPPED) \|$", line)) == 52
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
    f"| 2026-12-11, 22:15 đến {AT} | AD-35 | Tiếp tục AD-35 ở L3: đo lại cổng của AD-46 trên ba brief holdout ở trạng thái tắt bộ nhớ đệm prompt của máy chủ, mỗi brief ba lần. Trước khi gọi, phiếu ghi ngân sách tối đa 30 lượt; hành trình đo tự gửi yêu cầu "
    f"(thêm `cache_prompt: false`, giữ `seed: 42`) và ghi trạng thái máy chủ của mỗi lượt. {cold_total['attempts']} lượt gọi, 0 lỗi, máy chủ báo dùng lại 0 token ở mọi lượt: {key_summary}; nhãn F theo thứ tự brief ở 3/3 brief ở cả hai trạng thái. "
    f"Token vào/ra {num(cold_total['tokens_in'])}/{num(cold_total['tokens_out'])} so với {num(default_total['tokens_in'])}/{num(default_total['tokens_out'])} ở trạng thái mặc định; mỗi lượt gọi trung bình {cold_mean} giây so với {default_mean}. "
    f"9/9 bản phải sửa ở cả hai trạng thái; lỗi lặp {cold_total['repeated_issues']} so với {default_total['repeated_issues']}. Phát hiện thêm: máy chủ buộc đầu ra theo thứ tự thuộc tính của schema trong yêu cầu; ứng dụng nhận thứ tự này từ PostgreSQL `jsonb`, "
    f"còn {order['rebuilt_bodies_with_another_property_order']}/{order['rebuilt_bodies']} thân dựng lại ở AD-48 có thứ tự khác, nên phép đo AD-48 đã so với một thân được tuần tự khác. Hai lượt kiểm cho đúng đầu ra của hành trình ở `seller-01` research và strategy. "
    "Một lượt gọi thứ ba bị lỗi công cụ sau khi máy chủ trả lời nên mất đầu ra (còn nhật ký máy chủ). Tổng 30 lượt gọi, đúng hạn mức. Sửa sai lượt 21:45: `/props` có ở gốc máy chủ. Báo cáo thêm bảng cổng hai trạng thái (mục 4) và nguyên nhân thứ hai (mục 8). "
    "Thêm AD-51. Ngân sách kế ghi ở phiếu (tối đa 48 lượt). Không đổi `app/` hay `migrations/`, không đổi container, trọng số; fingerprint vẫn APPROVED. | "
    f"Công cụ `{TOOL}`; tài liệu `{CODE}`; phiếu `{OPENING}`; phần ghi sổ ở commit của dòng này | "
    f"ruff sạch (`$W/logs/AD-35b-ruff.log`). Phép thử mới của biến thể: `{red}` khi chưa có, `{green}` khi có (`$W/logs/AD-35b-red.log`, `AD-35b-green.log`). Hành trình đo ở trạng thái tắt bộ nhớ đệm: `{gate_run}` (`$W/logs/AD-35b-cold-gate.log`); "
    f"bằng chứng `$W/evidence/AD-35/cold/` (`run-*.json`, `summary-*.json`, `benchmark.json`, `gate.json`, `comparison.json`, `key-order-test.json`, `call-28-server-log.txt`). So hai trạng thái: `$W/logs/AD-35b-compare.log`. "
    f"Bộ mặc định `{floor}`, mã thoát 0 (`$W/logs/AD-35b-default.log`) | AD-35 (đo năm brief đóng băng ở trạng thái tắt bộ nhớ đệm prompt), rồi AD-36; chờ chủ dự án: AD-49, AD-50, AD-51, cách đọc câu cổng |")]
header_b = one(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header_b + 1] == "|---|---|---|---|---|---|"
rows[header_b + 2:header_b + 2] = [
    "| 2026-12-11 | Cổng của AD-46 được báo ở hai trạng thái máy chủ, câu cổng giữ nguyên: đạt ở trạng thái tắt bộ nhớ đệm prompt (trạng thái tham chiếu), không đạt ở trạng thái mặc định; lần chạy 1 của trạng thái mặc định không dùng làm mốc cho trạng thái tham chiếu | "
    f"Đo lại ba brief holdout, mỗi brief ba lần: tắt bộ nhớ đệm thì mỗi vai một phiên bản đầu vào và một đầu ra ở 3/3 brief; trạng thái mặc định {one_default}/3 brief. Chất lượng cũng đổi theo trạng thái (lỗi lặp {default_total['repeated_issues']} so với {cold_total['repeated_issues']}). "
    "Ở `materials-01` và `agency-01`, đầu ra của strategy ở lần chạy 1 của trạng thái mặc định khác đầu ra ở trạng thái tắt bộ nhớ đệm dù digest yêu cầu như nhau | "
    "Viết lại câu cổng cho khớp một trạng thái (không làm: câu cổng thuộc phiếu và cách đọc thuộc chủ dự án); coi lần chạy 1 của trạng thái mặc định là trạng thái tham chiếu (sai ở hai brief); báo một trạng thái duy nhất (mất thông tin) | "
    "Ứng dụng chạy ở trạng thái mặc định, nên cổng đang đạt ở một trạng thái mà sản phẩm không dùng (AD-50); năm brief đóng băng chưa đo ở trạng thái tham chiếu; cách đọc câu cổng chờ chủ dự án xác nhận | "
    "Vòng tự động, lượt 22:15; chủ dự án có thể bác |",
    "| 2026-12-11 | Bổ sung và sửa ghi nhận của AD-48, AD-48 giữ `DONE`: (a) máy chủ có `/props` ở gốc máy chủ, không có dưới `/v1`; câu «không mở endpoint đọc thiết lập mặc định» của lượt 21:45 sai. (b) Phép đo AD-48 gửi lại thân dựng lại với thứ tự thuộc tính của schema khác thứ tự ứng dụng gửi, "
    f"nên đầu ra research và strategy của phép đo không so được với lượt benchmark; kết luận về bộ nhớ đệm giữ nguyên cho đường ứng dụng. (c) Một công cụ đo ngoài ứng dụng phải gửi thân yêu cầu đúng thứ tự khóa của ứng dụng; digest chuẩn không đủ để nói hai thân giống nhau | "
    f"Đọc lại đầu ra đã lưu: mọi đầu ra của hành trình ({order['journey_returns_checked']}) và của phép đo liệt kê trường theo đúng thứ tự thuộc tính của yêu cầu; hai lượt kiểm chỉ khác thứ tự khóa cho đúng đầu ra của hành trình; ba lần chạy tắt bộ nhớ đệm cho một đầu ra mỗi vai ở 3/3 brief | "
    "Giữ nguyên ghi nhận cũ không sửa (sai về `/props`; «bốn đầu ra cho cùng một yêu cầu» đọc sai vì hai trong bốn thuộc một thân được tuần tự khác); mở lại AD-48 (công cụ và quyết định cách báo vẫn đứng; phần việc thiếu ghi ở AD-51) | "
    "Đối chứng cho thân theo thứ tự khai báo chưa gửi lại được (một lượt gọi mất đầu ra); cơ chế bên trong máy chủ không đo, chỉ đo đầu vào và đầu ra | "
    "Vòng tự động, lượt 22:15; chủ dự án có thể bác việc giữ AD-48 ở `DONE` |",
]
header_c = one(rows, "| Ngày | Chủ đề | Nguồn | Độ tin cậy | Điều rút ra | Áp dụng |")
assert rows[header_c + 1].startswith("|---")
rows[header_c + 2:header_c + 2] = [
    "| 2026-12-11 | `/props` của máy chủ mô hình ghim và thứ tự khóa của thân yêu cầu trong ứng dụng | Máy chủ thật trong lab: `GET /props` ở gốc máy chủ trả 200, dưới `/v1` trả 404 (`$W/logs/AD-35b-server-props.log`, `AD-35b-server-props-2.log`); "
    "`tests/browser_strategy_model_return.py` (`model_facts` gọi `/props` ở gốc); 72 thân dựng lại của AD-48 và 99 đầu ra của hành trình (`$W/evidence/AD-35/cold/comparison.json`); hai lượt kiểm (`$W/evidence/AD-35/cold/key-order-test.json`) | "
    "Cao cho máy chủ này và máy lab này: đọc trực tiếp, lặp lại được; không suy ra cho máy chủ hoặc trọng số khác | "
    "`/props` cho `build_info` `b12648-44d50873`, `total_slots` 1, `n_ctx` 8192, thiết lập mặc định của sampler (hạt giống 4294967295, `min_p` 0,05, `repeat_penalty` 1,0) và không có khóa nào về bộ nhớ đệm; ứng dụng đọc thân yêu cầu từ `jsonb` nên thứ tự thuộc tính trong schema do nơi lưu trữ sắp; "
    "máy chủ buộc đầu ra theo thứ tự ấy, và đổi thứ tự thì đầu ra đổi | AD-48 (sửa ghi nhận), AD-35, AD-51 |",
]
header_d = one(rows, "| Bộ test | Kết quả |")
assert rows[header_d + 1] == "|---|---|"
rows[header_d + 2:header_d + 2] = [
    f"| Cổng của AD-46 trên ba brief holdout ở hai trạng thái máy chủ, chỉ đọc (`$W/evidence/AD-35/cold/comparison.json`) | Trạng thái mặc định: một phiên bản đầu vào ở {one_default}/3 brief, mô hình trả về y hệt ở {same_default}/3 brief. "
    f"Trạng thái tắt bộ nhớ đệm prompt: {cold_total['attempts']} lượt gọi, 0 lỗi, máy chủ báo dùng lại 0 token ở mọi lượt; một phiên bản đầu vào và mô hình trả về y hệt ở 3/3 brief; nhãn F theo thứ tự brief 3/3 ở cả hai trạng thái. "
    f"Token vào/ra: {num(default_total['tokens_in'])}/{num(default_total['tokens_out'])} so với {num(cold_total['tokens_in'])}/{num(cold_total['tokens_out'])}; mỗi lượt gọi {default_low} đến {default_high} giây so với {cold_low} đến {cold_high} giây "
    f"(trung bình {default_mean} so với {cold_mean}). Bản phải sửa 9/9 ở cả hai; lỗi lặp {default_total['repeated_issues']} so với {cold_total['repeated_issues']}; rà dẫn chứng: mâu thuẫn {default_findings['contradiction']} so với {cold_findings['contradiction']}, "
    f"chưa giải quyết {default_findings['unresolved']} so với {cold_findings['unresolved']}. Đầu ra ở trạng thái tắt bộ nhớ đệm trùng lần chạy 1 của trạng thái mặc định ở 7/9 cặp brief × vai (khác ở `materials-01` và `agency-01`, vai strategy) |",
    f"| Thứ tự thuộc tính của schema trong thân yêu cầu, tắt bộ nhớ đệm (`$W/evidence/AD-35/cold/key-order-test.json`) | {order['journey_returns_checked']} đầu ra của hành trình ở hai trạng thái liệt kê trường theo thứ tự ứng dụng gửi; "
    f"{order['rebuilt_bodies_with_another_property_order']}/{order['rebuilt_bodies']} thân dựng lại ở AD-48 có thứ tự khác. `seller-01` research gửi theo thứ tự của ứng dụng: `{research['return']}` (trùng ba lần chạy tắt bộ nhớ đệm của hành trình và lần chạy 1 của benchmark); "
    f"strategy: `{strategy['return']}` (các lần tương tự). Một lượt thứ ba (đối chứng theo thứ tự khai báo) gọi rồi mất đầu ra vì lỗi công cụ; nhật ký máy chủ: {lost['prompt_tokens_evaluated'][0]} token phải tính, {lost['tokens_generated'][0]} token sinh |",
    f"| Bộ mặc định (SQLite) trên cây đúng bằng commit `{TOOL}` (commit `{CODE}` sau đó chỉ sửa tài liệu) | {floor_result}; `{floor}`; mã thoát 0. Log `$W/logs/AD-35b-default.log`. Hành trình đo ở trạng thái tắt bộ nhớ đệm: `{gate_run}` |",
]
start = one(rows, "### AD-48 · Mô hình ghim không tất định: cùng một đầu vào cho nhiều đầu ra")
end = one(rows, "## F. Kiểm chứng lịch tự động")
assert "không mở endpoint" in rows[one(rows[start:end], "| 2. Background |") + start] and end - start == 28, end - start
insert_before(rows, "## F. Kiểm chứng lịch tự động", [
    "**Sửa và bổ sung ở lượt 22:15 ngày 11/12/2026 (AD-35); các dòng trên giữ nguyên.** (1) Trường 2 ghi máy chủ «không mở endpoint đọc thiết lập mặc định»: sai. Máy chủ mở `/props` ở gốc máy chủ, không có dưới `/v1`: bản `b12648-44d50873`, một slot, `n_ctx` 8192, "
    "thiết lập mặc định của sampler, không có khóa nào về bộ nhớ đệm prompt (`$W/logs/AD-35b-server-props.log`). (2) Phép đo «nguyên văn» ở đây là cùng một yêu cầu theo digest chuẩn, không phải cùng một chuỗi byte: 72 thân dựng lại giữ thứ tự khai báo của gói kỹ năng, "
    "trong khi ứng dụng đọc thân yêu cầu từ PostgreSQL `jsonb` nên gửi các thuộc tính của schema theo thứ tự khác ở 48/72 thân (toàn bộ research và strategy). Máy chủ buộc đầu ra theo thứ tự ấy, nên đầu ra của research và strategy ở bảng bảy khối là trả lời của một thân được tuần tự khác "
    f"và không so được với lượt benchmark; các câu «đầu ra của lượt benchmark không trùng cả hai trạng thái ở cả ba yêu cầu» và «bốn đầu ra khác nhau cho cùng một yêu cầu» đọc theo nghĩa đó. Thân director trùng thứ tự nên so được. (3) Kết luận về bộ nhớ đệm giữ nguyên cho đường ứng dụng: ở lượt 22:15, "
    f"{key_summary}; gửi đúng thứ tự của ứng dụng và tắt bộ nhớ đệm cho đúng đầu ra của hành trình ở `seller-01` research (`{research['return']}`) và strategy (`{strategy['return']}`). Phần việc sinh ra ghi ở AD-51.",
    "",
])
if not DRY:
    save(REPO, ARCHIVE, eol.join(rows))
preview += [line for line in rows if line not in set(archive.split(eol))]
(Path(__file__).resolve().parent / "ad35b_close_preview.txt").write_text("\n".join(preview), encoding="utf-8")
print("dry run complete" if DRY else "written", "| preview lines:", len(preview), "| red:", red, "| green:", green, "| gate:", gate_run, "| calls:", int(final) - int(before),
      "| floor:", floor, "| tokens:", num(tokens_in), num(tokens_out), "| app", app_state)
