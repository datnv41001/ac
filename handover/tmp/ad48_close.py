"""Record the fourteenth scheduled run in the ledger and archive. AD-48 closes; AD-35 stays IN_PROGRESS with its next step; AD-50 is added for the owner.

Usage: ad48_close.py <repo> <W> <HEAD short> <AT> [--dry]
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
LOGS, EVIDENCE, BENCH = W / "logs", W / "evidence" / "AD-48", W / "evidence" / "AD-35"
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"
OPENING, TOOL = "61f40a8", "f95707a"
RESULTS, TEST, TOOL_PATH = "docs/AMC-AI-CAPABILITY-BENCHMARK-RESULTS.md", "tests/test_model_replay.py", "scripts/model_replay.py"


def log(name):
    return (LOGS / name).read_text(encoding="utf-8", errors="replace")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


# --- facts ------------------------------------------------------------------------------------
assert git(REPO, "rev-parse", "HEAD").strip().startswith(CODE) and not git(REPO, "status", "--short").strip()
history = git(REPO, "rev-list", "--reverse", "fed4ae1..HEAD").splitlines()
files = {line[:7]: sorted(git(REPO, "show", "--name-only", "--format=", line).split()) for line in history}
assert list(files) == [OPENING, TOOL, CODE], list(files)
assert files[OPENING] == [LEDGER] and files[TOOL] == sorted([TOOL_PATH, TEST]) and files[CODE] == [RESULTS]
assert not git(REPO, "diff", "--name-only", "fed4ae1", "HEAD", "--", "app", "migrations").strip()
assert "All checks passed!" in log("AD-48-ruff.log")
red = re.search(r"^1 error in [\d.]+s$", log("AD-48-red.log"), re.M).group(0)
green, _ = summary_of(log("AD-48-green.log"))
assert green.startswith("12 passed"), green
default = log("AD-48-default.log")
assert f"tree {TOOL} uncommitted=0" in default.split("\n")[0], default.split("\n")[0]
floor, floor_secs = summary_of(default)
assert int(re.search(r"pytest exit=(\d+)", default).group(1)) == 0
d_passed, d_skipped = int(re.search(r"(\d+) passed", floor).group(1)), int(re.search(r"(\d+) skipped", floor).group(1))
d_subtests = int(re.search(r"(\d+) subtests passed", floor).group(1))
assert (d_passed, d_skipped, d_subtests) == (633, 337, 43) and " failed" not in floor and " xfail" not in floor, floor  # 628 + 5 new, no new skip
floor_result = (f"{num(d_passed + d_skipped)} phép thử thu thập, {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail, {num(d_subtests)} subtest đạt "
                f"({floor_secs.replace('.', ',')} s)")
latency = read_json(EVIDENCE / "latency-analysis.json")["facts"]
assert (latency["calls"], latency["groups"], latency["groups_with_several_returns"]) == (72, 27, 8)
assert (latency["first_differs_in"], latency["later_calls_agree_in"], latency["first_slower_in"], latency["groups_with_three_calls"]) == (8, 8, 7, 6), latency
rebuilt = read_json(EVIDENCE / "bodies" / "rebuilt.json")
assert len(rebuilt["checks"]) == 72 and all(check["rebuilt_digest_matches"] for check in rebuilt["checks"])
replay = read_json(EVIDENCE / "summary.json")
assert (replay["calls"], replay["returned"], replay["failed"]) == (30, 30, 0)  # the budget of the brief is thirty calls
states, requests = replay["blocks"], replay["requests"]
seller, strategy, agency = requests["seller-01-research-1"], requests["v2-05-strategy-1"], requests["agency-01-research-1"]
assert seller["warm_and_cold_differ"] and strategy["warm_and_cold_differ"] and not agency["warm_and_cold_differ"]
assert (seller["warm_calls"], seller["cold_calls"]) == (9, 10) and seller["prompt_tokens"] == 888
assert states["A-verbatim"]["cached_tokens"] == [887] * 6 and states["A-verbatim"]["prompt_n"] == [1] * 6
assert states["B-no-cache"]["prompt_n"] == [888] * 6 and states["F-cold-again"]["prompt_n"] == [888] * 4
assert replay["distinct_returns_seen_for_seller_01_research"] == 4
assert not any(request["replay_return_equals_benchmark_run"][key] for request in (seller, strategy, agency) for key in request["replay_return_equals_benchmark_run"])
assert requests["seller-01-director-1"]["replay_return_equals_benchmark_run"] == {"C-interleaved #1": [1, 2, 3]}
age = round(((LOGS / "AD-48-block-A.log").stat().st_mtime - (BENCH / "run-seller-01-3.json").stat().st_mtime) / 60)
assert age >= 40, age
before, after = log("AD-48-model-before.txt").strip(), log("AD-48-model-after.txt").strip()
calls = int(after) - int(before)
assert calls == replay["calls"] == 30 and (before, after) == ("132", "162")
tokens_in, tokens_out = num(replay["total_tokens_in"]), num(replay["total_tokens_out"])
assert (tokens_in, tokens_out) == ("26 410", "3 295")
auto = log("AD-48-automation-check.log")
assert auto.count("IDENTICAL") == 1 and "DIFFERENT" not in auto
app_state = re.search(r"enabled: (\d) \| status: (\w+)", auto).groups()
checked = datetime.fromtimestamp((LOGS / "AD-48-automation-check.log").stat().st_mtime).strftime("%H:%M")
tally = (LOGS / "run-tally.log").read_text(encoding="utf-8").splitlines()
assert len(tally) == int((LOGS / "run-tally.folded").read_text(encoding="utf-8").strip()), (len(tally),)
assert "## 8. Vì sao cùng một đầu vào cho nhiều đầu ra (đo thẳng ở AD-48)" in (REPO / RESULTS).read_text(encoding="utf-8")


def span(values):
    low, high = f"{min(values):.2f}".replace(".", ","), f"{max(values):.2f}".replace(".", ",")
    return low if low == high else f"{low} đến {high}"


def state_text(part):
    return f"{part['calls']} lượt, {part['returns']} đầu ra, {span(part['seconds'])} s"


# --- ledger -----------------------------------------------------------------------------------
text = load(REPO, LEDGER)
eol = eol_of(text)
rows = text.split(eol)
i = one(rows, "| Milestone |")
old_tail = "`AD-35` đang làm: đã đo 8 brief, còn hai brief không vào được quy trình và câu cổng chưa đạt ở vai strategy. Kế tiếp `AD-48` → đóng `AD-35` → `AD-36` (mục 9)"
assert old_tail in rows[i]
rows[i] = rows[i].replace(old_tail, f"`AD-48` đóng ở lượt 21:45 (đầu ra của mô hình đổi theo trạng thái bộ nhớ đệm prompt của máy chủ). `AD-35` đang làm: đã đo 8 brief; còn đo lại cổng ở trạng thái tắt bộ nhớ đệm "
                                    "và hai brief chờ quyết định AD-49. Kế tiếp `AD-35` (đo cổng ở trạng thái tắt bộ nhớ đệm) → `AD-36` (mục 9)")
replace_row(rows, "| Hạng mục đang làm |",
    f"| Hạng mục đang làm | `AD-35` (IN_PROGRESS, mở lúc 20:56): benchmark WF-03 trên 10 brief, mỗi brief ba lần. Đã đo 8 brief; báo cáo `{RESULTS}` có thêm mục 8 về AD-48 (commit `{CODE}`). "
    f"Lượt 21:45 làm và đóng `AD-48`. Bước kế của AD-35, không phụ thuộc chủ dự án: đo lại cổng ở trạng thái tắt bộ nhớ đệm prompt (tối đa 30 lượt gọi, đã ghi ở phiếu). Chờ chủ dự án: AD-49 (hai brief bị từ chối ở bước nhập) và AD-50 |")
i = one(rows, "| Việc kế |")
assert rows[i].startswith("| Việc kế | AD-48:") and "Kế thừa:" in rows[i]
rows[i] = ("| Việc kế | AD-35 tiếp tục: đo cổng ở trạng thái máy chủ có kiểm soát. Đầu lượt cập nhật phiếu ở mục 8 rồi mới gọi mô hình. (1) Hành trình đo `tests/browser_strategy_benchmark.py` thêm biến thể gửi yêu cầu với "
           "`cache_prompt: false` (dùng `send` của `scripts/model_replay.py`, giữ `seed: 42`) và ghi số token máy chủ dùng lại, số token phải tính lại của mỗi lượt ở cả hai trạng thái; phép thử thuần cho phần ghi. (2) Chạy lại ba brief WF-03 "
           f"của cổng (`seller-01`, `materials-01`, `agency-01`) ở trạng thái tắt bộ nhớ đệm, mỗi brief ba lần (27 lượt gọi, ngân sách tối đa 30): kiểm mỗi vai một phiên bản đầu vào, nhãn F theo thứ tự brief và số đầu ra khác nhau của mỗi vai; "
           "so với số đã có ở trạng thái mặc định (cổng chưa đạt ở vai strategy). (3) Ghi thêm vào báo cáo qua script sinh. Hai quyết định chờ chủ dự án: AD-49 (10/25 brief holdout không vào được quy trình) và AD-50 (có bắt máy chủ không dùng "
           "bộ nhớ đệm prompt ở lần chạy nghiệm thu không). Sau AD-35: AD-36. " + rows[i][rows[i].index("Kế thừa:"):])
i = one(rows, "| Chờ chủ dự án |")
assert rows[i].endswith("sửa bộ đề hay nới hợp đồng dữ kiện |")
rows[i] = rows[i][:-len(" |")].rstrip() + (f". Thêm từ lượt 21:45 (AD-50): có đưa `cache_prompt: false` vào cổng nối cho nhà cung cấp địa phương ở lần chạy nghiệm thu không; đổi `app/workforce_gateway.py` là tệp đóng băng. "
                                         f"Lợi: cùng một yêu cầu cho cùng một đầu ra bất kể lịch sử máy chủ. Giá: mỗi lượt gọi chậm hơn khoảng hai giây (đo ở AD-48) |")
replace_row(rows, "| Lượt trước |",
    f"| Lượt trước | Lượt định kỳ 2026-12-11, 21:45 đến {AT}: AD-48 mở và đóng ở mức L3 trong lab. Phân tích không gọi mô hình: xếp {latency['calls']} lượt gọi đã lưu của AD-35 theo thứ tự máy chủ nhận prompt; "
    f"{latency['groups']} nhóm cùng một prompt, trong đó {latency['groups_with_several_returns']} nhóm cho nhiều đầu ra; lần đầu cho bản khác với mọi lần sau ở {latency['first_differs_in']}/8 nhóm, các lần sau trùng nhau ở "
    f"{latency['later_calls_agree_in']}/8, lần đầu chậm hơn mọi lần sau ở {latency['first_slower_in']}/8. Dựng lại đủ 72 thân yêu cầu (kể cả schema) và khớp digest đã lưu. Máy chủ: `llama.cpp` bản `b12648-44d50873`, chạy CPU, một slot, "
    f"không cờ hạt giống hay sampler, không mở endpoint đọc thiết lập mặc định. Công cụ `{TOOL_PATH}` (phần tóm tắt thuần có phép thử `{TEST}`; phần mạng chỉ gửi qua loopback). Đo thẳng {calls} lượt gọi (đúng hạn mức 30 của phiếu), 0 lỗi: "
    f"{tokens_in} token vào, {tokens_out} token ra. Kết quả: máy chủ giữ kết quả tính toán prompt trong bộ nhớ đệm tồn tại lâu hơn yêu cầu (lượt đầu gửi lại một prompt đã dùng {age} phút trước: dùng lại 887 trên 888 token); trong một trạng thái "
    f"máy chủ tất định (dùng lại: {seller['warm_calls']}/{seller['warm_calls']}; tắt bộ nhớ đệm: {seller['cold_calls']}/{seller['cold_calls']}, kể cả 4 lượt sau các prompt khác); dùng lại và tắt bộ nhớ đệm cho hai đầu ra khác nhau ở 2/3 yêu cầu "
    f"được gửi lại; đầu ra của lượt benchmark không trùng cả hai trạng thái ở cả 3 yêu cầu; cùng một yêu cầu `seller-01` research đã cho {replay['distinct_returns_seen_for_seller_01_research']} đầu ra khác nhau. Chưa đo: cơ chế số học; trạng thái "
    f"máy chủ của các lượt gọi trong lượt benchmark (hành trình chưa ghi số token dùng lại). Quyết định cách benchmark báo độ ổn định ở lưu trữ phần B; báo cáo AD-35 thêm mục 8. Thêm AD-50 (chờ chủ dự án). Đổi cách chia hạn mức so với phiếu, đã ghi: "
    f"hai thân cuối mỗi thân 2 + 2 lượt thay vì 3 + 3, và 4 lượt cuối gửi lại thân đầu ở trạng thái tắt bộ nhớ đệm sau các prompt khác. Phép thử mới: `{red}` khi chưa có công cụ, `{green}` khi có; ruff sạch. Bộ mặc định trên cây đúng bằng commit "
    f"`{TOOL}` (commit sau đó `{CODE}` chỉ sửa một tài liệu): {floor_result}. Không đổi `app/` hay `migrations/`; fingerprint vẫn `APPROVED`. Lịch: ứng dụng vẫn báo tạm dừng nhưng lượt này vẫn được kích hoạt và làm việc tới nơi. "
    f"Công cụ `{TOOL}`, tài liệu `{CODE}`, phiếu `{OPENING}`, cộng commit ghi sổ |")
replace_row(rows, "| Lịch |",
    f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 11/12/2026 lúc {checked}). Ứng dụng vẫn báo `enabled` {app_state[0]}, trạng thái `{app_state[1]}` (từ 19:25), nhưng lượt định kỳ 21:45 vẫn được kích hoạt và làm việc tới nơi; "
    "vòng tự động không tự tạm dừng. Chủ dự án nên kiểm tra trên trang Automations vì trạng thái hiển thị chưa khớp với thực tế. Mười bốn lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 kế tiếp sau hai lượt có tiến triển nữa |")
i = one(rows, "| Sàn test |")
row = rows[i]
a, b = row.index("Cùng bộ có nhánh PostgreSQL"), row.index("Bộ PostgreSQL đầy đủ chưa chạy lại")
middle = row[a:b].rstrip()
assert "AMC-TEST-SKIP-INVENTORY.md" in middle and middle.endswith("."), middle[-60:]
rows[i] = ("| Sàn test | " + f"Mặc định (SQLite), đo ở lượt 21:45 trên cây đúng bằng commit `{TOOL}` (commit sau đó `{CODE}` chỉ sửa một tài liệu): {floor_result}. "
           f"So với sàn cũ (628 đạt, 337 bỏ qua): thêm năm phép thử của `{TEST}`; số bỏ qua không đổi. " + middle +
           " Bộ PostgreSQL đầy đủ chưa chạy lại sau khi đổi ba tệp `app/` của AD-46, nên số đo của lượt 15:53 chưa phản ánh thay đổi này; từ đó đến lượt 21:45 không lượt nào đổi tệp dưới `app/` hay `migrations/` "
           "(fingerprint vẫn `APPROVED`). Fixture `tests/campaign_planner_fixtures.py` nhận thêm tham số `fact_list` và đọc kênh, địa bàn, ngôn ngữ của case; đường gọi cũ cho cùng đầu vào (kiểm bằng script, `$W/logs/AD-35-fixture-compat.log`); "
           "13 tệp phép thử của bộ mặc định gọi fixture này và đạt trên SQLite; các hành trình `browser_*` cũ không thuộc bộ mặc định nên chưa chạy lại với fixture đã đổi |")
replace_row(rows, "| Lượt đã lấy khóa, tính dồn |", "| Lượt đã lấy khóa, tính dồn | 14 | Không |")
replace_row(rows, "| Trong đó có tiến triển |", "| Trong đó có tiến triển | 14 | Không |")
replace_row(rows, "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ review 8 gần nhất | 6 | Sau một lần review 8; review gần nhất ở đầu lượt 18:57 ngày 11/12/2026 |")
replace_row(rows, "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất | 14 | Chỉ sau một lần rà 32; review 8 không đổi số này |")
i = one(rows, "**Checkpoint cho lượt kế (ghi lúc ")
lessons = rows[i][rows[i].index("Bài học cần giữ:"):rows[i].index("Điều kiện cần kiểm đầu lượt:")]
assert lessons.startswith("Bài học cần giữ: (1)") and "(19) cổng nhiều điều kiện" in lessons
rows[i] = (f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày 11/12/2026).** Việc ưu tiên: AD-35 tiếp tục theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-35`. Bắt đầu bằng: đọc mục 8 của `{RESULTS}`, dòng AD-35, AD-49 và AD-50 ở mục 7, "
    "phiếu AD-35 ở mục 8, `$W/evidence/AD-48/summary.json`; cập nhật phiếu trước khi gọi mô hình (ngân sách mới tối đa 30 lượt gọi đã ghi ở trường 9). Việc của lượt: hành trình đo thêm biến thể gửi yêu cầu với `cache_prompt: false` "
    "(`scripts/model_replay.py` có `send` và `replay`; hàm `infer` của `app/workforce_gateway.py` không sửa vì là tệp đóng băng), ghi số token máy chủ dùng lại ở mỗi lượt; rồi chạy lại ba brief holdout của cổng ở trạng thái đó, mỗi brief ba lần. "
    "Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27; máy chủ mô hình giữ bộ nhớ đệm prompt, trạng thái mặc định của một lượt gọi phụ thuộc lịch sử máy chủ. "
    + lessons.rstrip(" .") + f"; (20) cùng một yêu cầu có thể cho nhiều đầu ra vì máy chủ dùng lại kết quả tính toán prompt đã lưu: khi đo độ ổn định, ghi số token máy chủ dùng lại ở mỗi lượt và báo theo trạng thái có tên; "
    "(21) biến thể nhỏ nhất để thử nhân quả là một cờ của chính yêu cầu (`cache_prompt: false`), không cần đổi container; (22) khi đối chiếu đầu ra của hai phép đo, so từng trường để thấy các bản khác nhau ở đâu; "
    "(23) tệp bằng chứng của phép đo nên ghi cả thời điểm từng lượt gọi (công cụ AD-48 chưa ghi; lấy từ thời điểm sửa của log). "
    "Điều kiện cần kiểm đầu lượt: `backup\\HEAD.txt` bằng `git rev-parse HEAD`. Điều kiện vận hành: đối chiếu dòng «Lịch» với thực tế; nếu ứng dụng báo tạm dừng mà không có lượt nào tới thì báo chủ dự án, không tự tạo lịch mới.")
replace_row(rows, "| AD-48 |",
    "| AD-48 | 5 · Mô hình ghim không tất định: cùng một thân yêu cầu cho hai đầu ra khác nhau ở 8 cặp vai × brief trên 6/8 brief (đo ở AD-35, 72 lượt gọi); vai director không đổi. Đã đo thẳng ở lượt 21:45 (30 lượt gọi): đầu ra phụ thuộc trạng thái "
    "bộ nhớ đệm prompt của máy chủ, không phụ thuộc lấy mẫu | Bảng: thân yêu cầu → số đầu ra khác nhau khi lặp lại và khi tắt bộ nhớ đệm; nguyên nhân nêu bằng bằng chứng đọc được (cấu hình container, nhật ký, thân yêu cầu); một câu quyết định cách "
    "benchmark báo độ ổn định của mô hình; công cụ đo đi kèm; không đổi container, không tải trọng số khác. Kết quả: đạt ở lượt 21:45, mức L3 trong lab. Đã đạt: 72 thân yêu cầu dựng lại khớp digest; bảng bảy khối đo; bằng chứng máy chủ dùng lại 887 trên "
    f"888 token của một prompt đã dùng {age} phút trước; dùng lại và tắt bộ nhớ đệm cho hai đầu ra khác nhau ở 2/3 yêu cầu, mỗi trạng thái tất định ({seller['warm_calls']}/{seller['warm_calls']} và {seller['cold_calls']}/{seller['cold_calls']}); "
    f"quyết định cách báo ở lưu trữ phần B; công cụ `{TOOL_PATH}` và phép thử `{TEST}`. Chưa đo: cơ chế số học; trạng thái máy chủ của các lượt gọi trong lượt benchmark. Việc còn lại thuộc AD-50 (chờ chủ dự án) và AD-35 (đo cổng ở trạng thái tắt bộ nhớ đệm) | DONE |")
insert_after(rows, "| AD-49 |", [
    "| AD-50 | 5 · Đề xuất từ AD-48: cổng nối yêu cầu máy chủ mô hình không dùng bộ nhớ đệm prompt (`cache_prompt: false`) ở lần chạy nghiệm thu, để cùng một yêu cầu cho cùng một đầu ra bất kể lịch sử máy chủ. "
    "`app/workforce_gateway.py` là tệp đóng băng ở mục 6 | Chủ dự án quyết: có đưa `cache_prompt: false` vào `infer()` cho nhà cung cấp địa phương không. Lợi: kết quả tái lập được để đối chiếu và nghiệm thu. Giá: mỗi lượt gọi chậm hơn khoảng hai giây "
    f"(research {span(states['A-verbatim']['seconds'])} s so với {span(states['B-no-cache']['seconds'])} s; strategy {span(states['D-strategy-verbatim']['seconds'])} s so với {span(states['D-strategy-no-cache']['seconds'])} s, đo ở AD-48). "
    "Nếu duyệt: sửa qua quy trình `auto_runtime_lock.py`, phép thử đỏ trước xanh sau, ghi fingerprint | BLOCKED-OWNER |",
])
i = one(rows, "| AD-35 |")
assert rows[i].endswith("câu cổng chưa đạt ở vai strategy (AD-48) | IN_PROGRESS |")
rows[i] = rows[i][:-len(" | IN_PROGRESS |")] + (f". Lượt 21:45 (AD-48) cho biết đầu ra đổi theo trạng thái bộ nhớ đệm prompt của máy chủ. Bước kế: đo lại cổng ở trạng thái tắt bộ nhớ đệm (tối đa 30 lượt gọi); hai brief còn lại chờ AD-49 | IN_PROGRESS |")
i = one(rows, "**Phụ thuộc.**")
assert rows[i].endswith("đóng AD-35 cần AD-48 và quyết định của chủ dự án ở AD-49.")
rows[i] = rows[i].rstrip() + " AD-50 là quyết định của chủ dự án về tệp đóng băng; AD-35 đo lại cổng ở trạng thái tắt bộ nhớ đệm không phụ thuộc AD-50."
# --- section 8: the AD-48 brief closes and moves to the archive; the AD-35 brief records its next step and its new budget
brief_start = one(rows, "### AD-48 · Mô hình ghim không tất định: cùng một đầu vào cho nhiều đầu ra")
brief_end = one(rows, "## 9. Milestone hiện tại và tiêu chí")
closed_brief = rows[brief_start:brief_end]
while closed_brief and not closed_brief[-1].strip():
    closed_brief.pop()
assert len(closed_brief) == 21 and closed_brief[0].startswith("### AD-48") and closed_brief[-1].startswith("| 15. Stop, rollback, handoff |"), len(closed_brief)
del rows[brief_start:brief_end]
for index, line in enumerate(closed_brief):
    if line.startswith("| 9. Technical constraints |"):
        closed_brief[index] = line.rstrip(" |") + (f" Đã dùng {calls} lượt gọi, đúng hạn mức, chia khác phiếu: thân research 6 nguyên văn + 6 tắt bộ nhớ đệm; xen kẽ 6; thân strategy 2 + 2; thân research thứ hai 2 + 2; 4 lượt cuối gửi lại thân research đầu ở trạng thái tắt bộ nhớ đệm sau các prompt khác. |")
    elif line.startswith("| 10. Acceptance criteria |"):
        closed_brief[index] = line.rstrip(" |") + " Kết quả ở lượt 21:45: đạt cả tiêu chí. |"
    elif line.startswith("| 14. Required evidence |"):
        closed_brief[index] = line.rstrip(" |") + " `$W/logs/AD-48-red.log`, `AD-48-green.log`, `AD-48-ruff.log`, `AD-48-bodies.log`, `AD-48-latency-analysis.log`, `AD-48-block-A.log`, `AD-48-block-B.log`, `AD-48-block-C.log`, `AD-48-blocks-DEF.log`, `AD-48-summary.log`, `AD-48-default.log`. |"
brief_start = one(rows, "### AD-35 · Benchmark WF-03 với model trình diễn")
brief_end = one(rows, "## 9. Milestone hiện tại và tiêu chí")
for index in range(brief_start, brief_end):
    line = rows[index]
    if line.startswith("| 6. Scope |"):
        rows[index] = line.rstrip(" |") + f" Thêm ở lượt 21:45, sau AD-48: đo cổng ở trạng thái tắt bộ nhớ đệm prompt của máy chủ; hành trình đo ghi số token máy chủ dùng lại ở mỗi lượt. |"
    elif line.startswith("| 9. Technical constraints |"):
        rows[index] = line.rstrip(" |") + (f" Ngân sách thêm cho bước kế, ghi trước khi gọi mô hình (lượt 21:45): tối đa {30} lượt gọi (ba brief holdout của cổng × ba lần × ba lượt = 27, cộng 3 dự phòng), tất cả ở trạng thái tắt bộ nhớ đệm; "
                                            "không dùng 24 lượt còn lại của hạn mức cũ cho việc khác. Đã dùng của hạn mức này: 0. |")
    elif line.startswith("| 10. Acceptance criteria |"):
        rows[index] = line.rstrip(" |") + (f" Sau AD-48 (lượt 21:45): đã biết vì sao câu cổng chưa đạt ở trạng thái mặc định (đầu ra đổi theo trạng thái bộ nhớ đệm của máy chủ). Chưa đạt, chưa đổi: hai tiêu chí kể trên. "
                                            "Bước kế: đo lại cổng ở trạng thái tắt bộ nhớ đệm và báo cả hai trạng thái. |")
    elif line.startswith("| 15. Stop, rollback, handoff |"):
        rows[index] = line.rstrip(" |") + " Bàn giao từ AD-48 (lượt 21:45): đo cổng ở trạng thái tắt bộ nhớ đệm; hai quyết định chờ chủ dự án là AD-49 và AD-50. |"
i = one(rows, "- AD-35: điểm của model trình diễn")
old_tail = "Chưa đóng: hai brief holdout bị từ chối ở bước nhập (AD-49), cổng chưa đạt ở vai strategy (AD-48)."
assert rows[i].endswith(old_tail)
rows[i] = rows[i][:-len(old_tail)] + (f"Chưa đóng: hai brief holdout bị từ chối ở bước nhập (AD-49). Về cổng: AD-48 (lượt 21:45) cho biết cùng một đầu vào cho nhiều đầu ra vì máy chủ dùng lại kết quả tính toán prompt đã lưu; câu cổng «cả ba vai một phiên bản đầu vào» "
                                      "chưa đạt ở trạng thái mặc định, sẽ đo lại ở trạng thái tắt bộ nhớ đệm. Đã có: mục 8 của báo cáo với bằng chứng của AD-48.")
i = one(rows, "**M2 · Năng lực AI: đo thật và quyết định model.**")
old_order = "`AD-35` (đang làm; kèm `AD-48` và `AD-49`) → `AD-36`."
assert old_order in rows[i]
rows[i] = rows[i].replace(old_order, "`AD-35` (đang làm; `AD-48` đã đóng ở lượt 21:45; `AD-49` và `AD-50` chờ chủ dự án) → `AD-36`.")
i = one(rows, "Đã có bằng chứng: plan v1 → brief → manifest")
old_tail = "Chưa có: số của hai nhóm người `service` và `inhouse` ở bộ holdout (AD-49); kết luận về tính không tất định của mô hình (AD-48); điểm của người làm Marketing."
assert rows[i].endswith(old_tail)
rows[i] = rows[i][:-len(old_tail)] + (f"Đo thẳng trên máy chủ mô hình (AD-48, lượt 21:45, `$W/evidence/AD-48/summary.json`): đầu ra của mô hình đổi theo trạng thái bộ nhớ đệm prompt của máy chủ. Chưa có: số của hai nhóm người `service` và `inhouse` "
                                      "ở bộ holdout (AD-49); cổng ở trạng thái tắt bộ nhớ đệm (bước kế của AD-35); điểm của người làm Marketing.")
edit_cells(rows, "| Mô hình ghim không tất định:", 4,
           c4=f"Đã truy ở AD-48 (lượt 21:45): cùng một yêu cầu, máy chủ dùng lại kết quả tính toán prompt đã lưu thì cho đầu ra này, phải tính lại thì cho đầu ra kia; trong một trạng thái thì tất định. Còn mở: hành trình đo chưa ghi trạng thái máy chủ của mỗi lượt; "
              "cơ chế số học chưa đo; việc bắt máy chủ không dùng bộ nhớ đệm ở lần chạy nghiệm thu chờ chủ dự án (AD-50)")
replace_row(rows, "| Hạng mục của vòng tự động |", "| Hạng mục của vòng tự động | 51 hạng mục (AD-00 đến AD-50): DONE 11, OPEN 37, IN_PROGRESS 1 (AD-35), BLOCKED 2 (AD-49, AD-50; chờ chủ dự án) |")
i = one(rows, "| Kiểm thử |")
row = rows[i]
a = row.index("Cùng bộ có nhánh PostgreSQL")
assert row.startswith("| Kiểm thử | Mặc định 965 phép thử trên SQLite: 628 đạt, 337 bỏ qua, 0 lỗi, 0 xfail. ")
rows[i] = "| Kiểm thử | " + f"Mặc định {num(d_passed + d_skipped)} phép thử trên SQLite: {num(d_passed)} đạt, {num(d_skipped)} bỏ qua, 0 lỗi, 0 xfail. " + row[a:]
i = one(rows, "| Chất lượng đầu ra |")
body = rows[i].rstrip()
assert body.endswith("lỗi điển hình là chép câu có sẵn. Chưa có người chấm. |"), body[-70:]
rows[i] = body[:-1].rstrip().rstrip(".") + (f". Cùng một yêu cầu đã cho tới {replay['distinct_returns_seen_for_seller_01_research']} đầu ra khác nhau tuỳ trạng thái bộ nhớ đệm của máy chủ (AD-48, lượt 21:45); các bản khác nhau ở chỗ có dấu chấm hay không và ở cách đặt câu, "
                                           "nên so sánh các lần chạy phải tính trạng thái máy chủ. Chưa có người chấm. |")
i = one(rows, "| Chi phí AI |")
base = rows[i].rstrip()
assert base.endswith("số khối `prompt eval time` trước và sau lượt là 60 và 132. Phí nhà cung cấp 0 |")
rows[i] = base[:-len("Phí nhà cung cấp 0 |")].rstrip() + (f" Lượt 21:45 (AD-48): {calls} lượt gọi gửi thẳng tới máy chủ mô hình ghim qua loopback, {tokens_in} token vào, {tokens_out} token ra; "
                                                         f"số khối `prompt eval time` trước và sau lượt là {before} và {after}. Phí nhà cung cấp 0 |")
replace_row(rows, "| Kế tiếp |",
            "| Kế tiếp | AD-35 (đo cổng ở trạng thái tắt bộ nhớ đệm prompt; tối đa 30 lượt gọi), rồi AD-36. Chờ chủ dự án: AD-49 và AD-50. Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")
for line in rows:  # the dry run does not reach save(), so the row shape is checked here
    assert not line.startswith("|") or line.endswith("|"), line[:90]
assert sum(1 for line in rows if re.match(r"^\| (AD-[0-9A-Z]+) \|.*\| (DONE|OPEN|IN_PROGRESS|BLOCKED-\w+|DROPPED) \|$", line)) == 51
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
    f"| 2026-12-11, 21:45 đến {AT} | AD-48 | Đóng AD-48 ở L3; hạng mục nghiên cứu, dành trọn lượt. Phân tích không gọi mô hình: xếp 72 lượt gọi đã lưu của AD-35 theo thứ tự máy chủ nhận prompt; 8 nhóm cùng một prompt cho nhiều đầu ra; "
    f"lần đầu cho bản khác với mọi lần sau ở 8/8, các lần sau trùng nhau ở 8/8, lần đầu chậm hơn mọi lần sau ở {latency['first_slower_in']}/8. Dựng lại 72 thân yêu cầu và khớp digest đã lưu. Máy chủ: `llama.cpp` bản `b12648-44d50873`, CPU, một slot, "
    f"`-c 8192 -np 1`. Công cụ `{TOOL_PATH}`. Đo thẳng {calls} lượt gọi (hạn mức 30), 0 lỗi: máy chủ giữ kết quả tính toán prompt trong bộ nhớ đệm lâu hơn yêu cầu (lượt đầu gửi lại một prompt đã dùng {age} phút trước: dùng lại 887 trên 888 token); "
    f"trong một trạng thái tất định (dùng lại {seller['warm_calls']}/{seller['warm_calls']}; tắt bộ nhớ đệm {seller['cold_calls']}/{seller['cold_calls']}); hai trạng thái cho hai đầu ra khác nhau ở 2/3 yêu cầu; đầu ra của lượt benchmark không trùng cả hai trạng thái ở cả 3 yêu cầu. "
    "Chưa đo: cơ chế số học; trạng thái máy chủ của các lượt gọi trong lượt benchmark. Quyết định cách benchmark báo độ ổn định ở phần B; báo cáo AD-35 thêm mục 8. Thêm AD-50 (chờ chủ dự án). Đổi cách chia hạn mức so với phiếu (ghi ở phiếu phần E); "
    "tệp bằng chứng của phép đo không ghi thời điểm từng lượt gọi. Không đổi `app/` hay `migrations/`, không đổi container, trọng số; fingerprint vẫn APPROVED. | "
    f"Công cụ `{TOOL}`; tài liệu `{CODE}`; phiếu `{OPENING}`; phần ghi sổ ở commit của dòng này | "
    f"ruff sạch (`$W/logs/AD-48-ruff.log`). Phép thử mới: `{red}` khi chưa có công cụ, `{green}` khi có (`$W/logs/AD-48-red.log`, `AD-48-green.log`). Dựng lại thân yêu cầu: 72/72 khớp digest (`$W/logs/AD-48-bodies.log`). Phân tích độ trễ: `$W/logs/AD-48-latency-analysis.log`. "
    f"Bảy khối đo (`$W/logs/AD-48-block-A.log`, `AD-48-block-B.log`, `AD-48-block-C.log`, `AD-48-blocks-DEF.log`, `AD-48-summary.log`); bằng chứng `$W/evidence/AD-48/` (`latency-analysis.json`, `bodies/rebuilt.json`, `replay.json`, `summary.json`). "
    f"Bộ mặc định `{floor}`, mã thoát 0 (`$W/logs/AD-48-default.log`) | AD-35 (đo cổng ở trạng thái tắt bộ nhớ đệm prompt), rồi AD-36; chờ chủ dự án: AD-49, AD-50 |")]
header_b = one(rows, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |")
assert rows[header_b + 1] == "|---|---|---|---|---|---|"
rows[header_b + 2:header_b + 2] = [
    "| 2026-12-11 | Cách benchmark báo độ ổn định của mô hình: đo và báo theo trạng thái máy chủ có tên, lấy trạng thái tắt bộ nhớ đệm prompt (`cache_prompt: false`) làm mốc, mỗi lượt gọi ghi số token máy chủ dùng lại; "
    "cổng «một phiên bản đầu vào ở mỗi vai» chỉ là cổng về đầu vào; số lần trả về khác nhau của các lần chạy ở trạng thái mặc định không dùng để kết luận về mô hình | "
    f"Đo thẳng cho thấy cùng một yêu cầu (nhiệt độ 0, hạt giống 42) cho đầu ra này khi máy chủ dùng lại kết quả tính toán prompt đã lưu và đầu ra kia khi phải tính lại; trong một trạng thái máy chủ tất định ({seller['warm_calls']}/{seller['warm_calls']} và "
    f"{seller['cold_calls']}/{seller['cold_calls']}); trạng thái mặc định của một lượt gọi phụ thuộc lịch sử máy chủ mà hành trình không ghi | Coi sự đổi khác là tính năng của mô hình (sai: yêu cầu không đổi mà đầu ra đổi theo trạng thái máy chủ); "
    "chỉ báo «mô hình không tất định» (không chỉ ra cách đo lại); chỉnh hạt giống hay nhiệt độ (đã bằng 0 và cố định, không phải nguyên nhân); đổi tham số khởi tạo container (chưa cần, và thuộc chủ dự án) | "
    "Phép đo gửi lại ba yêu cầu trong một phiên; đầu ra của lượt benchmark không trùng cả hai trạng thái đã kiểm soát nên máy chủ còn trạng thái khác; cơ chế số học chưa đo; việc bắt máy chủ không dùng bộ nhớ đệm trong ứng dụng là quyết định phát hành (AD-50) | "
    "Vòng tự động, lượt 21:45; chủ dự án có thể bác |",
]
header_c = one(rows, "| Ngày | Chủ đề | Nguồn | Độ tin cậy | Điều rút ra | Áp dụng |")
assert rows[header_c + 1].startswith("|---")
rows[header_c + 2:header_c + 2] = [
    "| 2026-12-11 | Vì sao cùng một yêu cầu cho nhiều đầu ra trên máy chủ mô hình ghim | Máy chủ thật trong lab: image `ghcr.io/ggml-org/llama.cpp:server` bản `b12648-44d50873`, lệnh khởi tạo và nhật ký đọc bằng `docker inspect`, `docker logs`; "
    "`app/workforce_gateway.py` (`infer`), `app/c3_skill_library.py` (`request`); dữ liệu `timings` và `usage` do chính máy chủ trả cho từng yêu cầu | Cao cho máy chủ này: đo trực tiếp, lặp lại được; không suy ra cho máy chủ hoặc trọng số khác | "
    "Máy chủ dùng lại kết quả tính toán prompt đã lưu giữa các yêu cầu; dùng lại hay tính lại cho hai đầu ra khác nhau ở 2/3 yêu cầu; trong một trạng thái thì tất định | AD-48, AD-35, AD-50 |",
]
header_d = one(rows, "| Bộ test | Kết quả |")
assert rows[header_d + 1] == "|---|---|"
rows[header_d + 2:header_d + 2] = [
    f"| 72 lượt gọi đã lưu của AD-35 xếp theo thứ tự máy chủ nhận prompt, chỉ đọc (`$W/evidence/AD-48/latency-analysis.json`) | {latency['groups']} nhóm cùng một prompt; 8 nhóm cho nhiều đầu ra; lần đầu cho bản khác với mọi lần sau ở 8/8; các lần sau trùng nhau ở 8/8; "
    f"lần đầu chậm hơn mọi lần sau ở {latency['first_slower_in']}/8; 6 nhóm có ba lần gọi |",
    f"| Gửi thẳng ba yêu cầu đã lưu tới máy chủ mô hình ghim, 30 lượt gọi (`$W/evidence/AD-48/summary.json`) | `seller-01` research ({num(seller['prompt_tokens'])} token): dùng lại bộ nhớ đệm {state_text(states['A-verbatim'])}, thêm 3 lượt xen kẽ, cùng một đầu ra; "
    f"tắt bộ nhớ đệm {state_text(states['B-no-cache'])}, thêm {state_text(states['F-cold-again'])} sau các prompt khác, cùng một đầu ra; hai trạng thái khác nhau ở {', '.join(seller['fields_that_differ'])}. "
    f"`v2-05` strategy ({num(strategy['prompt_tokens'])} token): dùng lại {state_text(states['D-strategy-verbatim'])}; tắt {state_text(states['D-strategy-no-cache'])}; khác nhau ở {', '.join(strategy['fields_that_differ'])}. "
    f"`agency-01` research ({num(agency['prompt_tokens'])} token): dùng lại {state_text(states['E-research2-verbatim'])}; tắt {state_text(states['E-research2-no-cache'])}; trùng nhau. Director: 3 lượt, trùng lượt benchmark. "
    f"Tổng {tokens_in} token vào, {tokens_out} token ra |",
    f"| Bộ mặc định (SQLite) trên cây đúng bằng commit `{TOOL}` (commit `{CODE}` sau đó chỉ sửa tài liệu) | {floor_result}; `{floor}`; mã thoát 0. Log `$W/logs/AD-48-default.log` |",
]
insert_before(rows, "## F. Kiểm chứng lịch tự động", closed_brief[0:2] + [
    f"Đóng ở lượt định kỳ 21:45 ngày 11/12/2026. Mức đạt: L3, đo trực tiếp trên máy chủ mô hình của phòng lab bằng {calls} lượt gọi; không đổi container, trọng số hay mã dưới `app/`.",
    "",
] + closed_brief[2:] + [
    "",
    "**Kết quả.** " + (f"Cùng một yêu cầu (nhiệt độ 0, hạt giống 42, digest bằng nhau) cho nhiều đầu ra vì máy chủ dùng lại kết quả tính toán prompt đã lưu giữa các yêu cầu: lượt đầu của phép đo gửi lại một prompt đã dùng {age} phút trước và máy chủ báo dùng lại "
                       f"887 trên 888 token. Dùng lại bộ nhớ đệm cho một đầu ra ({seller['warm_calls']}/{seller['warm_calls']}), tắt bộ nhớ đệm cho một đầu ra khác ({seller['cold_calls']}/{seller['cold_calls']}, kể cả bốn lượt sau khi máy chủ đã xử lý các prompt khác). "
                       "Hiện tượng xảy ra ở hai trong ba yêu cầu được gửi lại. Đầu ra của lượt benchmark không trùng cả hai trạng thái ở cả ba yêu cầu, nên máy chủ còn trạng thái khác hai trạng thái đã kiểm soát; hành trình đo chưa ghi số token dùng lại nên không tra được. "
                       "Cơ chế số học chưa đo."),
    "",
    "**Thách thức dành cho người phản biện.** (1) Phép đo gửi lại ba yêu cầu, mỗi trạng thái tối đa mười lượt, trong một phiên; có đủ để nói «trong một trạng thái thì tất định»? "
    "(2) «Bộ nhớ đệm là nguyên nhân» dựa vào một cờ của yêu cầu (`cache_prompt: false`): máy chủ báo số token phải tính lại đổi từ 1 lên 888, nhưng không có dữ liệu bên trong máy chủ về hai đường tính toán. "
    "(3) Đầu ra của lượt benchmark không trùng trạng thái nào đã kiểm soát; «dùng lại một phần prefix chung» là suy đoán. (4) Việc đổi cách chia hạn mức so với phiếu được quyết trong lúc đo; số lượt vẫn trong hạn mức. "
    "(5) Công cụ không ghi thời điểm của từng lượt gọi vào tệp bằng chứng. (6) Đề xuất AD-50 (bắt máy chủ không dùng bộ nhớ đệm ở lần chạy nghiệm thu) đổi một tệp đóng băng; vòng tự động không tự làm. (7) AD-48 do chính vòng tự động đóng, không có người duyệt riêng.",
    "",
])
if not DRY:
    save(REPO, ARCHIVE, eol.join(rows))
preview += [line for line in rows if line not in set(archive.split(eol))]
(Path(__file__).resolve().parent / "ad48_close_preview.txt").write_text("\n".join(preview), encoding="utf-8")
print("dry run complete" if DRY else "written", "| preview lines:", len(preview), "| red:", red, "| green:", green, "| calls:", calls, "| floor:", floor, "| latency:", {k: v for k, v in latency.items() if k != "varying_groups"}, "| app", app_state)
