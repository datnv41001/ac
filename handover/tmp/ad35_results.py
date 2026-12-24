"""Write the benchmark results document from the evidence files, so no number is copied by hand.

Usage: ad35_results.py <evidence folder> <out document>
"""

import json
import sys
from collections import Counter
from pathlib import Path

folder, out, replay_folder = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
load = lambda path: json.loads(path.read_text(encoding="utf-8"))  # noqa: E731
bench = load(folder / "benchmark.json")
gate = load(folder / "gate.json")
replay, rebuilt = load(replay_folder / "summary.json"), load(replay_folder / "bodies" / "rebuilt.json")
replay_checks, requests, states = rebuilt["checks"], replay["requests"], replay["blocks"]
assert replay["calls"] == 30 and replay["failed"] == 0 and len(replay_checks) == 72 and all(check["rebuilt_digest_matches"] for check in replay_checks)
seller, strategy, agency = requests["seller-01-research-1"], requests["v2-05-strategy-1"], requests["agency-01-research-1"]
assert seller["warm_and_cold_differ"] and strategy["warm_and_cold_differ"] and not agency["warm_and_cold_differ"]
assert states["F-cold-again"]["returns"] == 1 and states["F-cold-again"]["cached_tokens"] == [0] * 4 and seller["cold_calls"] == 10 and seller["warm_calls"] == 9
cache_age = (replay_folder.parent.parent / "logs" / "AD-48-block-A.log").stat().st_mtime - (folder / "run-seller-01-3.json").stat().st_mtime
assert cache_age > 1800, cache_age  # the prompt was last used by the benchmark more than half an hour before it came back cached

# --- the second measurement (22:15): the gate briefs with the server's prompt cache off, and the key-order test ------------------------
cold_folder = folder / "cold"
cold_gate, comparison = load(cold_folder / "gate.json"), load(cold_folder / "comparison.json")
order = comparison["field_order"]["key_order_test"]
GATE_BRIEFS = ("seller-01", "materials-01", "agency-01")
assert gate["passed"] is False and cold_gate["passed"] is True and tuple(comparison["briefs"]) == GATE_BRIEFS
cold_calls = comparison["totals"]["cold"]["attempts"]
tests = {call["key"]: call for call in order["calls"] if call.get("content")}
places = {f"journey cold run {number}" for number in (1, 2, 3)} | {"journey default run 1"}
assert sorted(tests) == ["seller-01-research-1", "seller-01-strategy-1"] and all(
    call["cached_tokens"] == 0 and call["prompt_n"] == call["prompt_tokens"] and set(call["known_places_of_this_return"]) == places for call in tests.values())
lost = order["call_without_a_kept_answer"]
assert cold_calls + len(tests) + bool(lost) == 30  # the budget written in the brief before the calls: 27 for the gate and 3 spare
checked = comparison["field_order"]["journey_returns_checked"]
assert checked == comparison["field_order"]["equal_to_the_application_property_order"] == bench["attempts"] + comparison["cold_calls_all"]
returns_of = lambda keys, state: sorted({entry["return"] for entry in order["known_returns"] if entry["key"] in keys and entry["state"] == state})  # noqa: E731
research_returns = {"application, cache off": [tests["seller-01-research-1"]["return"]],
                    "application, benchmark runs 2 and 3": returns_of(("seller-01-research-2", "seller-01-research-3"), "default"),
                    "rebuilt, cache off": comparison["cross_session_cold_returns"]["research"]["replay_returns"],
                    "rebuilt, cache on": returns_of(("seller-01-research-1",), "cache on")}
assert list(research_returns.values()) == [["177950fa56ec"], ["a48a33bb7df1"], ["c7a6b64f6837"], ["ea76da7e2e23"]], research_returns
assert len({digest for values in research_returns.values() for digest in values}) == replay["distinct_returns_seen_for_seller_01_research"]
assert comparison["cross_session_cold_returns"]["director"]["same"]
property_order = order["property_order_as_the_application_sends_it"]["research"]
other_order = comparison["field_order"]["rebuilt_bodies_with_another_property_order"]
first_run = comparison["cold_against_first_default_run"]
differs_from_first = [name.split(":") for name, part in first_run.items() if not part["same_return"]]
# --- the third measurement (23:01): the five frozen briefs with the cache off, so all eight measured briefs have both states ------------
frozen, frozen_total, all_total = comparison["frozen_briefs"], comparison["frozen_totals"], comparison["all_totals"]
FROZEN_BRIEFS = ("v2-01", "v2-03", "v2-05", "v2-07", "v2-09")
MEASURED = GATE_BRIEFS + FROZEN_BRIEFS
assert tuple(frozen) == FROZEN_BRIEFS and frozen_total["cold"]["attempts"] == 45 == frozen_total["cold"]["completed"] * 3 and frozen_total["cold"]["failed_attempts"] == 0
assert all_total["cold"]["attempts"] == comparison["cold_calls_all"] == 72 == all_total["cold"]["completed"] * 3 and all_total["default"]["attempts"] == bench["attempts"]
assert all_total["cold"]["briefs_with_one_input_version"] == all_total["cold"]["briefs_with_identical_returns"] == len(MEASURED)
assert all(part["same_request"] for part in first_run.values()) and len(first_run) == len(MEASURED) * 3
assert differs_from_first == [["materials-01", "strategy"], ["agency-01", "strategy"], ["v2-03", "strategy"], ["v2-07", "strategy"]], differs_from_first
cold_bench = load(cold_folder / "benchmark.json")
assert (cold_bench["briefs"], cold_bench["runs"], cold_bench["attempts"], cold_bench["needs_edit"], cold_bench["briefs_with_identical_returns"]) == (8, 24, 72, 24, 8), cold_bench
one_input_two_returns = [key for key in MEASURED if comparison["briefs"].get(key, comparison["frozen_briefs"].get(key))["default"]["one_input_version"]
                         and not comparison["briefs"].get(key, comparison["frozen_briefs"].get(key))["default"]["identical_returns"]]
assert one_input_two_returns == ["v2-01", "v2-03", "v2-05"], one_input_two_returns


def span_seconds(values):
    """A range of seconds with decimal commas, or the single value. Named apart from the token span used by the brief rows."""
    low, high = f"{min(values):.2f}".replace(".", ","), f"{max(values):.2f}".replace(".", ",")
    return low if low == high else f"{low} đến {high}"


def state(block):
    part = states[block]
    return f"{part['calls']} lượt, {part['returns']} đầu ra, {span_seconds(part['seconds'])} giây"
keys = sorted(path.stem[len("summary-"):] for path in folder.glob("summary-*.json"))
summaries = {key: load(folder / f"summary-{key}.json") for key in keys}
runs = {key: [load(path) for path in sorted(folder.glob(f"run-{key}-*.json"))] for key in keys}
admitted = [key for key in keys if summaries[key]["attempts"]]
refused = [key for key in keys if not summaries[key]["attempts"]]
assert len(admitted) == bench["briefs"] == 8 and len(refused) == 2 and bench["attempts"] == 72 and bench["failed_attempts"] == 0, (admitted, refused)
SETS = {key: ("đóng băng" if key.startswith("v2-") else "holdout") for key in keys}
SKILLS = {"c3_skills_director": "director", "c3_skills_research": "research", "c3_skills_strategy": "strategy"}


def num(value):
    return f"{value:,}".replace(",", " ")


def seconds(value):
    return "—" if value is None else f"{value:.2f}".replace(".", ",")


def decimal(value):
    return f"{value:.1f}".replace(".", ",")


def one_input_version_of(state):
    return sum(comparison["briefs"][key][state]["one_input_version"] for key in GATE_BRIEFS)


def roles(part, count):
    """Input versions, or number of returns, of one brief's three roles as director / research / strategy."""
    values = part["input_versions"] if count == "input_versions" else [part["returns_per_role"][skill] for skill in ("director", "research", "strategy")]
    return " / ".join(str(value) for value in values)


# --- facts read again from the run files -------------------------------------------------------------------------
outputs = {(key, skill, attempt["input_digest"]): set() for key in admitted for skill in SKILLS for run in runs[key] for attempt in run["attempts"] if attempt["skill"] == skill}
for key in admitted:
    for run in runs[key]:
        for attempt in run["attempts"]:
            outputs[(key, attempt["skill"], attempt["input_digest"])].add(json.dumps(attempt.get("raw_output"), sort_keys=True, ensure_ascii=False))
varied = sorted({(key, SKILLS[skill]) for (key, skill, _), values in outputs.items() if len(values) > 1})
briefs_varied = sorted({key for key, _ in varied})
distinct_for_one_input = sorted({len(values) for (_, _, _), values in outputs.items() if len(values) > 1})
assert distinct_for_one_input == [2], distinct_for_one_input  # the text says how many returns one input gives
overall = {}
for key in admitted:
    for run in runs[key]:
        for attempt in run["attempts"]:
            overall.setdefault((key, attempt["skill"]), set()).add(json.dumps(attempt.get("raw_output"), sort_keys=True, ensure_ascii=False))
three = sorted(f"`{key}` ({SKILLS[skill]})" for (key, skill), values in overall.items() if len(values) == 3)  # several inputs, several returns
director_outputs = set().union(*(values for (key, skill, _), values in outputs.items() if skill == "c3_skills_director"))
findings = Counter(f"{finding['field']}:{finding['outcome']}" for key in admitted for run in runs[key] for finding in run.get("findings") or [])
issues = Counter(f"{issue['group']}.{issue['field']}" for key in admitted for run in runs[key] for issue in (run.get("studio") or {}).get("quality_issues") or [])
equal = Counter(field for key in admitted for run in runs[key] for field in run.get("editorial_fields") or [])
staff = {run["staff_fields"] for key in admitted for run in runs[key]}
preview, fact_copies = Counter(), Counter()  # model values seen in the customer preview: place names, or the brief's own description copied as it is
for key in admitted:
    for run in runs[key]:
        wording = run["projection"][0]["wording"].rstrip(".")
        for value in run.get("model_values_in_preview") or []:
            (fact_copies if value.rstrip(".") == wording else preview)[value] += 1
assert all(len(value) <= 12 for value in preview), dict(preview)  # the rest are place names only
q = lambda key, skill, field: next(a for a in runs[key][0]["attempts"] if a["skill"] == skill)["raw_output"][field]  # noqa: E731
director_field = lambda field: sorted({a["raw_output"][field] for key in admitted for run in runs[key] for a in run["attempts"] if a["skill"] == "c3_skills_director"})  # noqa: E731
tokens, latency, review = bench["tokens"], bench["latency_s"], bench
unresolved = bench["findings_by_outcome"].get("unresolved", 0)

head = [
    "# AMC AI Capability Benchmark · kết quả lượt đo WF-03 (AD-35)",
    "",
    "Ngày 11/12/2026. Mức L3: đo trong phòng lab bằng máy, trên model trình diễn Qwen2.5-0.5B đã ghim (`scripts/fetch_workforce_model.py`); không có điểm của người làm Marketing. "
    "Mọi số dưới đây do script đọc từ `$W/evidence/AD-35/benchmark.json`, các tệp tóm tắt trong cùng thư mục, `$W/evidence/AD-48/summary.json`, `$W/evidence/AD-35/cold/comparison.json` và `$W/evidence/AD-35/cold/benchmark.json`; không số nào chép tay. Thiết kế ở "
    "`docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md`.",
    "",
    "## 1. Kết luận",
    "",
    f"1. Về kỹ thuật model làm trọn việc: {bench['completed']}/{bench['runs']} lần chạy tạo được bản đầu; {bench['attempts']} lượt gọi, {bench['failed_attempts']} lượt lỗi.",
    f"2. Không bản đầu nào dùng được ngay: {bench['needs_edit']}/{bench['completed']} bản phải sửa trước khi ký (theo rà soát của sản phẩm).",
    f"3. Lỗi điển hình là chép lại câu có sẵn: {sum(issues.values())} lỗi lặp, rơi vào {len(issues)} trường; trong {sorted(staff)[0]} trường nhân viên của bản đầu, năm trường trùng với đề xuất tất định của Studio ở mọi lần chạy, "
    f"sáu trường kia hầu như không bao giờ trùng.",
    f"4. Chi phí thấp và ổn định: mỗi brief khoảng {num(round(tokens['per_run']['in']['mean']))} token vào, {round(tokens['per_run']['out']['mean'])} token ra, "
    f"{seconds(latency['per_run']['mean'])} giây trên máy lab.",
    f"5. Đầu vào đã tái lập được (AD-46), nhưng ở trạng thái mặc định của máy chủ cùng một đầu vào cho {distinct_for_one_input[0]} bản trả về ({len(varied)} cặp vai × brief trên {len(briefs_varied)}/{len(admitted)} brief). "
    "Đo thẳng ở AD-48 (mục 8): sự đổi khác đến từ việc máy chủ mô hình dùng lại kết quả tính toán prompt đã lưu hay tính lại, không từ lấy mẫu.",
    f"6. Ở trạng thái tham chiếu (tắt bộ nhớ đệm prompt) cổng của AD-46 đạt trên {len(GATE_BRIEFS)} brief holdout đo được: mỗi vai một phiên bản đầu vào và mô hình trả về y hệt ở cả ba lần; "
    f"ở trạng thái mặc định cổng không đạt ({one_input_version_of('default')}/{len(GATE_BRIEFS)} brief có một phiên bản đầu vào ở cả ba vai). Cả {len(MEASURED)} brief đo được ở trạng thái tham chiếu: "
    f"{all_total['cold']['briefs_with_one_input_version']}/{len(MEASURED)} brief một phiên bản đầu vào ở cả ba vai và {all_total['cold']['briefs_with_identical_returns']}/{len(MEASURED)} brief mô hình trả về y hệt "
    f"(trạng thái mặc định: {all_total['default']['briefs_with_one_input_version']}/{len(MEASURED)} và {all_total['default']['briefs_with_identical_returns']}/{len(MEASURED)}); "
    f"{all_total['cold']['needs_edit']}/{all_total['cold']['completed']} bản đầu phải sửa ở cả hai trạng thái. Bảng ở mục 4.",
    f"7. {len(refused)}/{len([key for key in keys if SETS[key] == 'holdout'])} brief holdout chọn đo không vào được quy trình: đơn giá dùng đơn vị bán «service», mà sản phẩm đòi đơn vị bán chính xác.",
    "",
    "## 2. Cách đo",
    "",
    "- Bộ brief: 5 brief WF-03 của bộ đóng băng `tests/evaluation/c3/qualification-v2.json` và 5 brief WF-03 của bộ holdout `tests/evaluation/c3/holdout-v1.json` (brief đầu tiên của mỗi nhóm người).",
    "- Mỗi brief chạy ba lần, mỗi lần một bản sao riêng của brief dựng qua API nghiệp vụ như hành trình kế hoạch đã duyệt; giữ mọi lần trả về đầu, không chạy lại để lấy kết quả đẹp hơn.",
    "- Đường chạy: director → research → strategy trên model ghim qua loopback; sau đó đọc bản đầu và trang Studio của sản phẩm.",
    "- Công cụ: hành trình đo `tests/browser_strategy_benchmark.py`; bộ chuyển brief `tests/holdout_brief.py` (phép thử `tests/test_holdout_brief.py`); "
    "`scripts/strategy_stability.py` (`summarise` cho mỗi brief, `aggregate` cho cả bộ).",
    f"- Trạng thái máy chủ: lượt 20:56 đo ở trạng thái mặc định; hành trình khi đó không ghi số token máy chủ dùng lại. Mục 3 đến 6 là số của lượt đó. "
    "Lượt 22:15 đo lại ba brief holdout của cổng, mỗi brief ba lần, ở trạng thái tắt bộ nhớ đệm prompt: hành trình tự gửi yêu cầu (cùng thân yêu cầu, thêm `cache_prompt: false`) "
    "và ghi trạng thái máy chủ của mỗi lượt (`$W/evidence/AD-35/cold/`); số ở bảng cuối mục 4 và ở mục 8. "
    f"Lượt 23:01 đo năm brief đóng băng ở cùng trạng thái, mỗi brief ba lần ({frozen_total['cold']['attempts']} lượt gọi), vào cùng thư mục.",
    f"- {bench['attempts']} lượt gọi mô hình ở trạng thái mặc định, trong hạn mức 96 lượt của phiếu AD-35. Lượt 22:15 dùng {cold_calls} lượt cho cổng ở trạng thái tắt bộ nhớ đệm, "
    f"{len(tests)} lượt cho phép kiểm ở mục 8 và {int(bool(lost))} lượt bị lỗi công cụ sau khi máy chủ đã trả lời (mục 7): đúng hạn mức 30 lượt ghi ở phiếu trước khi gọi. "
    f"Lượt 23:01 dùng {frozen_total['cold']['attempts']} lượt cho năm brief đóng băng ở trạng thái đó, trong hạn mức 48 lượt ghi ở phiếu trước khi gọi.",
    "",
    "## 3. Số theo tiêu chí của phần H",
    "",
    "| Tiêu chí | Số đo | Cách đọc |",
    "|---|---|---|",
    f"| 20 · tỷ lệ hoàn thành công việc | {bench['completed']}/{bench['runs']} lần chạy có bản đầu; {bench['attempts']} lượt gọi, {bench['failed_attempts']} lỗi | «Có bản đầu» nghĩa là run dừng ở trạng thái chờ QA với một tài liệu; chưa ký, chưa QA, chưa chia sẻ |",
    f"| 19 · chất lượng đầu ra (phần máy) | {bench['needs_edit']}/{bench['completed']} bản đầu phải sửa; {sum(issues.values())} lỗi lặp; kết quả rà soát: "
    f"verified {bench['findings_by_outcome'].get('verified', 0)}, editorial {bench['findings_by_outcome'].get('editorial', 0)}, unresolved {unresolved}, "
    f"needs_correction {bench['findings_by_outcome'].get('needs_correction', 0)}, contradiction {bench['findings_by_outcome'].get('contradiction', 0)} | Chỉ là rà soát của sản phẩm; chưa có điểm của người |",
    f"| 21 · chi phí và độ trễ | mỗi brief {num(tokens['per_run']['in']['min'])} đến {num(tokens['per_run']['in']['max'])} token vào, {num(tokens['per_run']['out']['min'])} đến {num(tokens['per_run']['out']['max'])} token ra; "
    f"mỗi lượt gọi {seconds(latency['per_call']['min'])} đến {seconds(latency['per_call']['max'])} giây (trung bình {seconds(latency['per_call']['mean'])}); mỗi lần chạy "
    f"{seconds(latency['per_run']['min'])} đến {seconds(latency['per_run']['max'])} giây | Phí nhà cung cấp 0; chưa có thời gian của người |",
    f"| 5 · nghiên cứu thông tin (phần máy) | {unresolved} câu chưa kiểm được trên {bench['completed']} bản đầu ({decimal(unresolved / bench['completed'])} câu mỗi bản) | Vai không duyệt web; đo là việc dùng nguồn được cấp |",
    f"| 13 · phối hợp giữa các vai (tín hiệu thô) | {bench['briefs_with_one_input_version']}/{len(admitted)} brief có một phiên bản đầu vào ở cả ba vai; "
    f"{bench['briefs_with_identical_returns']}/{len(admitted)} brief có mô hình trả về y hệt | Sự khác nhau của đầu vào strategy đến từ đầu ra của vai trước, không từ dữ liệu. "
    f"Ở trạng thái tắt bộ nhớ đệm thì {one_input_version_of('cold')}/{len(GATE_BRIEFS)} brief của cổng và {all_total['cold']['briefs_with_identical_returns']}/{len(MEASURED)} brief đo được có một phiên bản đầu vào ở cả ba vai và mô hình trả về y hệt (bảng cuối mục 4) |",
    f"| So với baseline tất định của Studio | {bench['fields_equal_to_studio_suggestion']} trường trùng đề xuất của Studio trên {bench['completed']} lần chạy "
    f"({decimal(bench['fields_equal_to_studio_suggestion'] / bench['completed'])} trong {sorted(staff)[0]} trường nhân viên mỗi lần) | Năm trường trùng ở mọi lần chạy; phần còn lại của bản đầu nằm ở sáu trường kia, "
    "nơi toàn bộ lỗi lặp và câu chưa giải quyết tập trung |",
    "| Chưa đo | 7 và 12 để trống theo thiết kế; các tiêu chí cần người chấm | Không ghi 0 cho cái chưa đo |",
    "",
    "## 4. Mỗi brief một dòng",
    "",
    "| Brief | Bộ | Nhóm người | Lần chạy | Bản đầu | Đầu vào (director / research / strategy) | Trả về y hệt | Phải sửa | Token vào / ra mỗi lần | Giây mỗi lần |",
    "|---|---|---|---|---|---|---|---|---|---|",
]
for key in admitted:
    s, case = summaries[key], runs[key][0]["case"]
    versions = " / ".join(str(s["agreement"]["input_versions"][skill]) for skill in SKILLS)
    tokens_in = sorted(entry["in"] for entry in s["tokens"]["per_run"])
    tokens_out = sorted(entry["out"] for entry in s["tokens"]["per_run"])
    span = lambda values: f"{num(values[0])}" if values[0] == values[-1] else f"{num(values[0])} đến {num(values[-1])}"  # noqa: E731
    head.append(f"| `{key}` | {SETS[key]} | {case['persona']} | {s['runs']} | {s['completed']} | {versions} | {'có' if s['agreement']['identical_returns'] else 'không'} | "
                f"{s['review']['needs_edit']}/{s['completed']} | {span(tokens_in)} / {span(tokens_out)} | {seconds(s['latency_s']['per_run']['min'])} đến {seconds(s['latency_s']['per_run']['max'])} |")
for key in refused:
    error = next(part["error"] for part in bench["not_admitted"] if part["id"] == key)
    refusal = json.loads(error[error.index("{"):])["detail"]
    head.append(f"| `{key}` | {SETS[key]} | {runs[key][0]['case']['persona']} | 0 | — | — | — | — | 0 | — |")
head += [
    "",
    f"Hai brief bị từ chối: `{refused[0]}` và `{refused[1]}`. Sản phẩm trả lời: «{refusal}». Trong holdout, cả 10 brief WF-03 của hai nhóm người "
    "`service` và `inhouse` dùng đơn vị bán này, nên không brief nào trong hai nhóm vào được quy trình. Đây là kết quả về bộ đề và hợp đồng dữ kiện, không phải về model.",
    "",
    "**Cổng của AD-46 trên ba brief holdout, ở hai trạng thái của máy chủ mô hình.** Lượt 22:15 chạy lại ba brief này, mỗi brief ba lần, ở trạng thái tắt bộ nhớ đệm prompt. "
    "Số do script đọc từ `$W/evidence/AD-35/gate.json`, `$W/evidence/AD-35/cold/gate.json` và `$W/evidence/AD-35/cold/comparison.json`.",
    "",
    "| Brief | Đầu vào (director / research / strategy), trạng thái mặc định | Trả về y hệt | Đầu vào (director / research / strategy), tắt bộ nhớ đệm | Trả về y hệt | Nhãn F theo thứ tự brief (mặc định / tắt bộ nhớ đệm) |",
    "|---|---|---|---|---|---|",
]
for key in GATE_BRIEFS:
    default, cold, labels = comparison["briefs"][key]["default"], comparison["briefs"][key]["cold"], comparison["briefs"][key]["facts_numbered_as_listed"]
    head.append(f"| `{key}` | {roles(default, 'input_versions')} | {'có' if default['identical_returns'] else 'không'} | {roles(cold, 'input_versions')} | "
                f"{'có' if cold['identical_returns'] else 'không'} | {'có' if labels['default'] else 'không'} / {'có' if labels['cold'] else 'không'} |")
default_total, cold_total = comparison["totals"]["default"], comparison["totals"]["cold"]
views = comparison["briefs"]
varied_states = [key for key in GATE_BRIEFS if not views[key]["default"]["identical_returns"]]
head += [
    "",
    f"Đọc bảng: câu cổng của phiếu («ba brief holdout đều cho một phiên bản đầu vào ở cả ba vai và F1 là dữ kiện mô tả, F2 là dữ kiện giá») đạt ở trạng thái tắt bộ nhớ đệm "
    f"({one_input_version_of('cold')}/{len(GATE_BRIEFS)} brief) và không đạt ở trạng thái mặc định ({one_input_version_of('default')}/{len(GATE_BRIEFS)} brief). "
    "Câu cổng giữ nguyên, không viết lại; báo cáo nêu cả hai trạng thái.",
    f"Ở trạng thái mặc định, strategy nhận hai phiên bản đầu vào ở {', '.join(f'`{key}`' for key in varied_states)} vì research cho hai đầu ra khác nhau cho cùng một đầu vào. "
    "Số đầu ra theo vai (director / research / strategy) ở trạng thái mặc định: "
    + "; ".join(f"`{key}` {roles(views[key]['default'], 'returns')}" for key in varied_states)
    + f". Ở trạng thái tắt bộ nhớ đệm mỗi vai cho một đầu ra ở cả {len(GATE_BRIEFS)} brief.",
    f"Chi phí của cùng chín lần chạy: trạng thái mặc định {num(default_total['tokens_in'])} token vào, {num(default_total['tokens_out'])} token ra, mỗi lượt gọi "
    f"{seconds(default_total['seconds_per_call']['min'])} đến {seconds(default_total['seconds_per_call']['max'])} giây (trung bình {seconds(default_total['seconds_per_call']['mean'])}); "
    f"trạng thái tắt bộ nhớ đệm {num(cold_total['tokens_in'])} token vào, {num(cold_total['tokens_out'])} token ra, mỗi lượt gọi "
    f"{seconds(cold_total['seconds_per_call']['min'])} đến {seconds(cold_total['seconds_per_call']['max'])} giây (trung bình {seconds(cold_total['seconds_per_call']['mean'])}). "
    f"Máy chủ báo dùng lại 0 token và tính lại toàn bộ prompt ở cả {cold_calls} lượt của trạng thái tắt bộ nhớ đệm.",
    f"Chất lượng đầu ra cũng đổi theo trạng thái: cùng ba brief, {cold_total['needs_edit']}/{cold_total['completed']} bản đầu phải sửa ở cả hai trạng thái, nhưng lỗi lặp ở ba trường là "
    f"{default_total['repeated_issues']} lỗi ở trạng thái mặc định và {cold_total['repeated_issues']} lỗi ở trạng thái tắt bộ nhớ đệm; kết quả rà dẫn chứng: mâu thuẫn "
    f"{default_total['findings_by_outcome'].get('contradiction', 0)} so với {cold_total['findings_by_outcome'].get('contradiction', 0)}, chưa giải quyết "
    f"{default_total['findings_by_outcome'].get('unresolved', 0)} so với {cold_total['findings_by_outcome'].get('unresolved', 0)}. Vì vậy số của mục 3 và mục 4 không đọc thành số của model nói chung.",
    "",
    "**Năm brief đóng băng ở hai trạng thái, và cả tám brief cộng lại.** Năm brief đóng băng được đo ở trạng thái tắt bộ nhớ đệm prompt ở lượt 23:01, mỗi brief ba lần. "
    "Số do script đọc từ `$W/evidence/AD-35/cold/comparison.json`.",
    "",
    "| Brief | Đầu vào (director / research / strategy), trạng thái mặc định | Trả về y hệt | Đầu vào (director / research / strategy), tắt bộ nhớ đệm | Trả về y hệt | Phải sửa (mặc định / tắt bộ nhớ đệm) |",
    "|---|---|---|---|---|---|",
]
frozen_views = comparison["frozen_briefs"]
for key in FROZEN_BRIEFS:
    default, cold = frozen_views[key]["default"], frozen_views[key]["cold"]
    head.append(f"| `{key}` | {roles(default, 'input_versions')} | {'có' if default['identical_returns'] else 'không'} | {roles(cold, 'input_versions')} | "
                f"{'có' if cold['identical_returns'] else 'không'} | {default['needs_edit']}/{default['completed']} / {cold['needs_edit']}/{cold['completed']} |")
all_default, all_cold = all_total["default"], all_total["cold"]
review_counts = lambda total: {name: total["findings_by_outcome"].get(name, 0) for name in ("verified", "editorial", "unresolved", "needs_correction", "contradiction")}  # noqa: E731
head += [
    "",
    f"Cả {len(MEASURED)} brief, mỗi trạng thái {all_cold['runs']} lần chạy và {all_cold['attempts']} lượt gọi, 0 lượt lỗi: trạng thái mặc định có {all_default['briefs_with_one_input_version']}/{len(MEASURED)} brief một phiên bản đầu vào ở cả ba vai và "
    f"{all_default['briefs_with_identical_returns']}/{len(MEASURED)} brief mô hình trả về y hệt; trạng thái tắt bộ nhớ đệm có {all_cold['briefs_with_one_input_version']}/{len(MEASURED)} và "
    f"{all_cold['briefs_with_identical_returns']}/{len(MEASURED)}. Máy chủ báo dùng lại 0 token ở cả {all_cold['attempts']} lượt của trạng thái tắt bộ nhớ đệm.",
    f"Chất lượng: {all_default['needs_edit']}/{all_default['completed']} bản đầu phải sửa ở trạng thái mặc định và {all_cold['needs_edit']}/{all_cold['completed']} ở trạng thái tắt bộ nhớ đệm; lỗi lặp ở ba trường "
    f"{all_default['repeated_issues']} so với {all_cold['repeated_issues']}. Kết quả rà dẫn chứng (mặc định / tắt bộ nhớ đệm): verified {review_counts(all_default)['verified']} / {review_counts(all_cold)['verified']}, "
    f"editorial {review_counts(all_default)['editorial']} / {review_counts(all_cold)['editorial']}, chưa giải quyết {review_counts(all_default)['unresolved']} / {review_counts(all_cold)['unresolved']}, "
    f"needs_correction {review_counts(all_default)['needs_correction']} / {review_counts(all_cold)['needs_correction']}, mâu thuẫn {review_counts(all_default)['contradiction']} / {review_counts(all_cold)['contradiction']}.",
    f"Chi phí (mặc định / tắt bộ nhớ đệm): {num(all_default['tokens_in'])} / {num(all_cold['tokens_in'])} token vào, {num(all_default['tokens_out'])} / {num(all_cold['tokens_out'])} token ra; mỗi lượt gọi trung bình "
    f"{seconds(all_default['seconds_per_call']['mean'])} / {seconds(all_cold['seconds_per_call']['mean'])} giây; mỗi lần chạy trung bình {seconds(all_default['seconds_per_run']['mean'])} / {seconds(all_cold['seconds_per_run']['mean'])} giây.",
    f"Số của trạng thái tắt bộ nhớ đệm cho cả tám brief nằm ở `$W/evidence/AD-35/cold/benchmark.json`: {cold_bench['briefs']} brief, {cold_bench['runs']} lần chạy, {cold_bench['needs_edit']} bản phải sửa, "
    f"{cold_bench['briefs_with_identical_returns']} brief trả về y hệt.",
    f"So với lần chạy 1 của trạng thái mặc định (cùng digest yêu cầu): ba lần chạy tắt bộ nhớ đệm cho cùng đầu ra ở {len(first_run) - len(differs_from_first)} trên {len(first_run)} cặp brief × vai; "
    f"khác ở {', '.join(f'`{key}` (vai {role})' for key, role in differs_from_first)}. Lần chạy 1 của trạng thái mặc định vì thế không dùng được làm mốc cho trạng thái tắt bộ nhớ đệm; "
    "chỉ phép đo có kiểm soát mới là mốc.",
    "",
    "## 5. Lỗi điển hình có trích dẫn",
    "",
    f"- Chép một câu giả thuyết vào nhiều trường. `v2-05`, ở cả ba lần chạy: `research.buyer_problem`, `strategy.rationale` và `measurement.test_hypothesis` đều là «{q('v2-05', 'c3_skills_research', 'buyer_problem')}»",
    f"- Chép câu có sẵn của hệ thống. `v2-05`, lần 1: `research.research_question` là «{q('v2-05', 'c3_skills_research', 'research_question')}», "
    f"`evidence_needed` là «{q('v2-05', 'c3_skills_research', 'evidence_needed')}» — hai câu nằm sẵn trong `gaps` của manifest (`app/c3_projection.py`).",
    f"- Chép tên KPI vào vị thế. `v2-05`, lần 1: `strategy.positioning` là «{q('v2-05', 'c3_skills_strategy', 'positioning')}».",
    f"- Ghi tên các khóa thay cho nội dung. `seller-01`, lần 1: `measurement.measurement_method` là «{q('seller-01', 'c3_skills_strategy', 'measurement_method')[:90]}…».",
    f"- Chép dữ kiện làm vị thế, thêm dấu hỏi làm câu hỏi nghiên cứu. `agency-01`, lần 1: `strategy.positioning` là «{q('agency-01', 'c3_skills_strategy', 'positioning')}»; "
    f"`research.research_question` là «{q('agency-01', 'c3_skills_research', 'research_question')}».",
    f"- Director cho cùng một cặp câu ở mọi lần chạy của cả {len(admitted)} brief: «{director_field('primary_assignment')[0]}» và «{director_field('secondary_assignment')[0]}»; không đề cập gì tới brief.",
    f"- Trường bị gắn nhãn mâu thuẫn: `research.research_question` {findings['studio.research.research_question:contradiction']} lần, `strategy.positioning` "
    f"{findings['studio.strategy.positioning:contradiction']} lần, `strategy.rationale` {findings['studio.strategy.rationale:contradiction']} lần.",
    f"- Trường chưa ai giải quyết ở mọi lần chạy: `research.buyer_problem` {findings['studio.research.buyer_problem:unresolved']}/{bench['completed']}, `strategy.rationale` "
    f"{findings['studio.strategy.rationale:unresolved']}/{bench['completed']}, `measurement.test_hypothesis` {findings['studio.measurement.test_hypothesis:unresolved']}/{bench['completed']}.",
    "",
    "## 6. So với baseline tất định",
    "",
    "Studio có sẵn một đề xuất tất định cho từng trường nhân viên. Trường của bản đầu mà đã trùng đề xuất đó thì qua được rà soát mà không cần sửa.",
    "",
    f"- Trùng ở mọi lần chạy ({bench['completed']}/{bench['completed']}): " + ", ".join(f"`{field}`" for field, count in sorted(equal.items()) if count == bench["completed"]) + ".",
    f"- `measurement.measurement_method` trùng {equal['measurement.measurement_method']}/{bench['completed']} lần.",
    "- Sáu trường còn lại (`research.buyer_problem`, `research.research_question`, `strategy.positioning`, `strategy.rationale`, `measurement.test_hypothesis`, và `measurement.measurement_method` ở các lần còn lại) "
    "hầu như không trùng: đây là nơi toàn bộ lỗi lặp và câu chưa giải quyết nằm.",
    "",
    "## 7. Giới hạn",
    "",
    f"- Một model, một máy lab, ba lần mỗi brief; {len(admitted)} brief có số đo, {len(refused)} brief không vào được quy trình.",
    f"- Hành trình đo của lượt 20:56 (mục 3 đến 6) không ghi số token máy chủ đã dùng lại ở mỗi lượt gọi, nên không biết mỗi lượt ở trạng thái máy chủ nào. Phép đo cho thấy đầu ra và cả số chất lượng phụ thuộc trạng thái đó (bảng cuối mục 4). "
    f"Ở {', '.join(three)}, vai nhận hai phiên bản đầu vào nên ba lần chạy cho ba đầu ra khác nhau.",
    f"- Trạng thái tắt bộ nhớ đệm đo trong hai phiên: ba brief của cổng ở lượt 22:15 ({cold_calls} lượt gọi) và năm brief đóng băng ở lượt 23:01 ({frozen_total['cold']['attempts']} lượt gọi). "
    "Mục 3 và mục 6 vẫn là số của trạng thái mặc định; số của trạng thái tham chiếu cho cả tám brief ở cuối mục 4.",
    f"- Một trong 30 lượt gọi của lượt 22:15 bị lỗi công cụ sau khi máy chủ đã trả lời nên văn bản đầu ra không được lưu; chỉ còn nhật ký máy chủ "
    f"({num(lost['prompt_tokens_evaluated'][0])} token prompt phải tính, {lost['tokens_generated'][0]} token sinh ra; `$W/evidence/AD-35/cold/call-28-server-log.txt`). "
    "Lượt đó định đối chứng phép đo AD-48 (cùng thân, thứ tự khai báo, tắt bộ nhớ đệm); đối chứng đó vì thế chưa đo lại ở lượt này.",
    "- Chất lượng chỉ được rà soát bằng máy của sản phẩm; chưa có người chấm, nên không có điểm cho các tiêu chí cần người.",
    f"- Phép đếm «giá trị của mô hình xuất hiện trong bản cho khách» ra {sum(preview.values()) + sum(fact_copies.values())} lần: {sum(preview.values())} lần là tên địa bàn ({len(preview)} tên: {', '.join(sorted(preview))}) và "
    f"{sum(fact_copies.values())} lần chép nguyên văn dữ kiện mô tả của brief{'' if len(fact_copies) == 1 else ' (có và không có dấu chấm cuối, theo brief)'}. "
    "Phép đếm không phân biệt được chữ mô hình tự viết với chữ chép từ brief, nên con số này không dùng làm bằng chứng.",
    "- Năm brief holdout không có trường hành động mua; hành động được suy ra từ tên kênh theo bảng trong `tests/holdout_brief.py`.",
    "- Trạng thái dừng là chờ QA; hành trình ký, QA và chia sẻ không nằm trong lượt đo này.",
    "",
    "## 8. Vì sao cùng một đầu vào cho nhiều đầu ra (đo thẳng ở AD-48 và ở lượt 22:15)",
    "",
    f"Số ở mục này do script đọc từ `$W/evidence/AD-48/summary.json`: {replay['calls']} lượt gọi gửi thẳng tới máy chủ mô hình ghim qua loopback, trong hạn mức 30 của phiếu AD-48. "
    f"Phép đo gửi lại thân yêu cầu dựng lại từ dữ kiện đã lưu: {len(replay_checks)} thân dựng lại được và khớp digest chuẩn đã lưu. Digest chuẩn không phân biệt thứ tự khóa; ở "
    f"{other_order} trên {len(replay_checks)} thân, thứ tự các thuộc tính trong schema khác thứ tự ứng dụng gửi (cuối mục này). Mọi yêu cầu có nhiệt độ 0 và hạt giống 42 do cổng nối thêm.",
    "",
    f"- Cùng một thân yêu cầu thì trạng thái của máy chủ quyết định đầu ra. Máy chủ (`llama.cpp` bản `b12648-44d50873`, chạy CPU, một slot) giữ kết quả tính toán prompt trong một bộ nhớ đệm tồn tại lâu hơn yêu cầu: "
    f"lượt đầu tiên của phép đo gửi lại một prompt đã dùng cách đó {round(cache_age / 60)} phút và máy chủ báo dùng lại {states['A-verbatim']['cached_tokens'][0]} trên {seller['prompt_tokens']} token. "
    "Xen một prompt khác (vai director của cùng brief) vào giữa không đổi kết quả.",
    "- Tắt bộ nhớ đệm cho từng yêu cầu (`cache_prompt: false`) thì máy chủ tính lại toàn bộ prompt, và cùng một yêu cầu cho một đầu ra khác ở hai trong ba yêu cầu được gửi lại.",
    "",
    "| Yêu cầu được gửi lại | Dùng lại bộ nhớ đệm | Tắt bộ nhớ đệm | Đầu ra có đổi giữa hai trạng thái | Trường đổi |",
    "|---|---|---|---|---|",
    f"| `seller-01`, vai research, {num(seller['prompt_tokens'])} token | {state('A-verbatim')}, thêm {states['C-interleaved']['calls'] // 2} lượt xen kẽ cho cùng đầu ra | {state('B-no-cache')}, thêm {state('F-cold-again')} sau khi máy chủ đã xử lý các prompt khác | có | "
    + ", ".join(f"`{field}`" for field in seller["fields_that_differ"]) + " |",
    f"| `v2-05`, vai strategy, {num(strategy['prompt_tokens'])} token | {state('D-strategy-verbatim')} | {state('D-strategy-no-cache')} | có | "
    + ", ".join(f"`{field}`" for field in strategy["fields_that_differ"]) + " |",
    f"| `agency-01`, vai research, {num(agency['prompt_tokens'])} token | {state('E-research2-verbatim')} | {state('E-research2-no-cache')} | không | — |",
    "",
    f"- Trong một trạng thái, máy chủ tất định: dùng lại bộ nhớ đệm cho cùng một đầu ra ở {seller['warm_calls']} lượt; tắt bộ nhớ đệm cho cùng một đầu ra ở {seller['cold_calls']} lượt, kể cả {states['F-cold-again']['calls']} lượt lặp lại sau khi máy chủ đã xử lý các prompt khác.",
    f"- Vai director chỉ chọn trong danh sách có sẵn nên không đổi: {states['C-interleaved']['calls'] // 2} lượt gửi lại cho đúng kết quả của lượt benchmark.",
    f"- Đầu ra của lượt benchmark không trùng với cả hai trạng thái này ở cả ba yêu cầu. Nguyên nhân đo ở lượt 22:15, ở cuối mục này: phép đo AD-48 gửi một thân được tuần tự khác. "
    "Hành trình đo của lượt benchmark không ghi số token máy chủ đã dùng lại ở mỗi lượt, nên không tra được trạng thái của các lượt đó.",
    "- Chưa đo: cơ chế số học khiến dùng lại và tính lại cho kết quả khác nhau. Hợp lý là khác biệt dấu phẩy động giữa hai đường tính toán lật một điểm gần hòa ở những trường tự do "
    "(các bản khác nhau ở chỗ có dấu chấm hay không, «có thể cần», «cần», «không biết»); đây là suy giải, chưa có số logit.",
    f"- Phí nhà cung cấp 0; {num(replay['total_tokens_in'])} token vào, {num(replay['total_tokens_out'])} token ra cho {replay['calls']} lượt gọi. Tắt bộ nhớ đệm làm mỗi lượt chậm hơn: "
    f"research {span_seconds(states['A-verbatim']['seconds'])} giây so với {span_seconds(states['B-no-cache']['seconds'])} giây; strategy {span_seconds(states['D-strategy-verbatim']['seconds'])} giây so với {span_seconds(states['D-strategy-no-cache']['seconds'])} giây.",
    "- Quyết định cho benchmark: độ ổn định của mô hình được đo và báo theo trạng thái máy chủ có tên, lấy trạng thái tắt bộ nhớ đệm làm mốc, và mỗi lượt gọi phải ghi số token máy chủ dùng lại; "
    "cổng «một phiên bản đầu vào ở mỗi vai» chỉ là cổng về đầu vào. Công cụ: `scripts/model_replay.py`.",
    "",
    "**Vì sao phép đo trực tiếp không cho lại đầu ra của benchmark (đo ở lượt 22:15).**",
    "",
    f"Máy chủ buộc đầu ra liệt kê các thuộc tính theo đúng thứ tự chúng xuất hiện trong schema của yêu cầu, và đổi thứ tự thì đầu ra đổi. Quan sát: cả {checked} đầu ra của hành trình ở hai trạng thái "
    "liệt kê trường theo thứ tự ứng dụng gửi. Ứng dụng đọc thân yêu cầu từ PostgreSQL (kiểu `jsonb`, sắp khóa theo độ dài rồi theo byte) nên với research gửi "
    f"{'`, `'.join(property_order)}; phép đo AD-48 gửi thân dựng lại giữ thứ tự khai báo của gói kỹ năng, khác ở {other_order} trên {len(replay_checks)} thân "
    "(toàn bộ thân research và strategy; thân director trùng thứ tự nên trùng cả đầu ra). Số do script đọc từ `$W/evidence/AD-35/cold/key-order-test.json`.",
    "",
    "| Yêu cầu `seller-01`, tắt bộ nhớ đệm | Thứ tự thuộc tính khi gửi | Đầu ra | Xuất hiện ở |",
    "|---|---|---|---|",
    f"| research | khai báo (phép đo AD-48) | `{research_returns['rebuilt, cache off'][0]}` | {seller['cold_calls']} lượt của phép đo AD-48; không gửi lại ở lượt 22:15 (mục 7) |",
    f"| research | của ứng dụng (1 lượt, lượt 22:15) | `{tests['seller-01-research-1']['return']}` | ba lần chạy tắt bộ nhớ đệm của hành trình và lần chạy 1 của benchmark |",
    f"| strategy | của ứng dụng (1 lượt, lượt 22:15) | `{tests['seller-01-strategy-1']['return']}` | ba lần chạy tắt bộ nhớ đệm của hành trình và lần chạy 1 của benchmark |",
    "",
    f"Hai lượt kiểm tra gửi bằng cùng hàm `send` của phép đo, chỉ khác thứ tự khóa; máy chủ báo dùng lại 0 token. Vậy câu «cùng yêu cầu `seller-01` research đã cho "
    f"{replay['distinct_returns_seen_for_seller_01_research']} đầu ra khác nhau» của AD-48 đọc đúng thế này: bốn đầu ra tính theo digest chuẩn, nhưng hai trong bốn là trả lời của một thân được tuần tự khác. "
    f"Tách ra: thân của ứng dụng cho `{research_returns['application, cache off'][0]}` khi tắt bộ nhớ đệm và `{research_returns['application, benchmark runs 2 and 3'][0]}` ở hai lần chạy sau của benchmark "
    f"(trạng thái máy chủ của chúng không được ghi); thân dựng lại cho `{research_returns['rebuilt, cache off'][0]}` khi tắt bộ nhớ đệm và `{research_returns['rebuilt, cache on'][0]}` khi dùng lại.",
    "- Hệ quả cho cách đo: digest chuẩn của yêu cầu không cho biết hai thân có được gửi giống nhau không, mà thứ tự thuộc tính đổi đầu ra. Trong đường ứng dụng thứ tự này cố định "
    "(do cách nơi lưu trữ sắp khóa) nên các lần chạy của benchmark so được với nhau; một công cụ đo ngoài ứng dụng phải gửi đúng thứ tự của ứng dụng mới so được với các lần chạy. Ghi ở AD-51 (mục 9).",
    "",
    "## 9. Việc sinh ra từ lượt đo",
    "",
    "- AD-48: đã đo thẳng ở lượt 21:45; kết quả ở mục 8.",
    "- AD-49: 10/25 brief WF-03 của holdout không vào được quy trình vì đơn vị bán «service». Cần chủ dự án quyết: sửa bộ đề hay nới hợp đồng dữ kiện.",
    "- AD-50: có bắt máy chủ không dùng bộ nhớ đệm prompt ở lần chạy nghiệm thu không. Lợi: cùng một yêu cầu cho cùng một đầu ra bất kể lịch sử máy chủ. Giá: mỗi lượt gọi chậm hơn khoảng hai giây. "
    "Đổi `app/workforce_gateway.py` là tệp đóng băng nên thuộc chủ dự án quyết.",
    f"- AD-51: thứ tự các thuộc tính trong schema của yêu cầu đổi đầu ra của mô hình (mục 8), mà ứng dụng đang nhận thứ tự đó từ cách PostgreSQL sắp khóa, không từ một quyết định trong mã. "
    "Cần: hành trình đo ghi thứ tự trường của mỗi đầu ra và so với thứ tự trong yêu cầu; công cụ gửi lại gửi đúng thứ tự của ứng dụng; chủ dự án quyết có ghim thứ tự này tường minh ở nơi dựng schema hay không.",
    "",
    "## 10. Thách thức dành cho người phản biện",
    "",
    "1. Tám brief thay vì mười có thể hiện thiếu hai nhóm người ở phần holdout. Có nên dừng kết luận ở «ba nhóm người có brief chạy được»?",
    "2. Mỗi brief chỉ ba lần chạy, và đầu ra đổi theo trạng thái máy chủ. Có đủ để nói «24/24 bản phải sửa» cho model, hay chỉ cho 24 lần chạy này?",
    "3. «Phải sửa» lấy theo rà soát của sản phẩm. Nếu rà soát bắt sai thì tỉ lệ này sai theo; chưa ai đối chiếu bằng mắt.",
    "4. Hành động mua của brief holdout do tôi suy ra từ tên kênh. Nếu suy ra khác thì đầu vào của mô hình khác.",
    "5. Đơn vị bán «service» bị từ chối là hạn chế đúng của hợp đồng dữ kiện hay là bộ đề cũ không khớp quy trình mới? Câu trả lời quyết định sửa gì.",
    "6. Hạt giống và nhiệt độ 0 không đủ cho kết quả tái lập được. Có nên bắt máy chủ không dùng bộ nhớ đệm prompt trong mọi lần chạy nghiệm thu (AD-50), chấp nhận mỗi lượt chậm hơn khoảng hai giây?",
    "7. Phép đo trực tiếp gửi lại ba yêu cầu, mỗi trạng thái tối đa mười lượt, trong một phiên. Có đủ để nói «trong một trạng thái thì tất định»?",
    "8. Phép đo AD-48 so các đầu ra với một thân được tuần tự khác (mục 8), và đối chứng cho thân theo thứ tự khai báo chưa gửi lại được ở lượt 22:15. "
    "Phép đo cũng không ghi thời điểm của từng lượt gọi vào tệp bằng chứng (lấy từ thời điểm sửa của log). Có nên làm công cụ đó ghi đúng thứ tự và thời điểm trước khi dùng lại?",
    "9. Đầu ra của mô hình phụ thuộc thứ tự thuộc tính trong schema của yêu cầu, mà ứng dụng đang nhận thứ tự đó từ cách PostgreSQL sắp khóa. Nếu đổi nơi lưu trữ hoặc cách tuần tự thì đầu ra đổi mà không ai đổi trọng số hay lời dẫn. "
    "Có nên ghim thứ tự này tường minh (AD-51), và cổng «một phiên bản đầu vào» có phải kể cả thứ tự gửi không?",
    "10. Cổng chỉ đạt ở trạng thái tắt bộ nhớ đệm prompt, mà ứng dụng chạy ở trạng thái mặc định và AD-50 chưa quyết. «Đầu vào tái lập được» có được tính là đã chứng minh cho lần chạy thật của sản phẩm không?",
    f"11. Ở trạng thái mặc định, {len(one_input_two_returns)} brief đóng băng ({', '.join(f'`{key}`' for key in one_input_two_returns)}) có đúng một phiên bản đầu vào ở cả ba vai mà strategy vẫn cho hai đầu ra khác nhau trong ba lần chạy. "
    "Sản phẩm chạy ở trạng thái này, nên một lần chạy bất kỳ cho một trong nhiều tài liệu khả thi. Tài liệu đến tay người nhận có nên ghi điều đó không?",
    "",
]
out.write_text("\n".join(head), encoding="utf-8")
print("written", out, "| briefs", len(admitted), "| varied briefs", briefs_varied, "| varied pairs", varied, "| director outputs", len(director_outputs), "| issues", dict(issues), "| equal", dict(equal))
