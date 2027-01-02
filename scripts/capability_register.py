"""AMC · Sổ năng lực theo từng lượt gọi adapter: 15 mục mỗi lượt gọi và 16 mục hệ thống của phần H. Hạng mục `AD-30`.

Sinh khối có dấu của `docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md`. Chỉ đọc tệp, không gọi mô hình.
  - Lượt gọi: bản phát hành mới nhất của mỗi workflow trong `catalog/*.json`; mỗi skill của nó là một lượt gọi.
  - Giá trị của 15 mục: đọc từ hợp đồng trong bản phát hành. Phép thử của 31 mục: `ITEM_LINKS` của `scripts/acceptance_matrix.py`.
  - Lần chạy: đếm trong các bản ghi dưới `docs/evaluation`, mỗi mã lần chạy tính một lần.
  - Mức: cùng biên nhận và quy tắc với `scripts/journey_map.py`. Vai trò chưa gắn adapter là L0. Nhãn `specification_only` giữ nguyên.

Dùng (từ gốc của repo): python scripts/capability_register.py --check | --write
"""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.acceptance_matrix import ITEM_LINKS, cell, collected_tests, part_h, text_of  # noqa: E402
from scripts.journey_map import outcomes, shown_by, sync  # noqa: E402
from scripts.workflow_matrix import defined  # noqa: E402

DOCUMENT = "docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md"
BEGIN, END = "<!-- BEGIN AMC GENERATED CAPABILITY REGISTER -->", "<!-- END AMC GENERATED CAPABILITY REGISTER -->"
RECORDS = "docs/evaluation"
METRICS = "docs/evaluation/c3-product-v2/METRICS.json"  # series kept only as totals, so the runs that failed are not in recorded()
SERIES = {"study": "Nghiên cứu giữ kín", "recovery": "Khôi phục đơn vị", "smoke": "Chạy thử"}

# Mục của phần H → trường trong hợp đồng của lượt gọi. «release.» là trường chung của bản phát hành; «journal» là nhật ký do máy chủ ghi.
FIELDS = {
    "vai trò": ("role_id",), "mục tiêu": ("objective",), "phạm vi trách nhiệm": ("forbidden_actions",), "công cụ được phép": ("tools",),
    "dữ liệu được phép truy cập": ("release.knowledge_projection",), "đầu vào": ("inputs",), "đầu ra": ("outputs", "output_schema"),
    "tiêu chí chất lượng": ("success_criteria", "qa_policy"), "giới hạn ngân sách": ("node_cap",), "điều kiện thực thi": ("predecessors", "approval"),
    "điều kiện dừng": ("max_attempts", "timeout_seconds"), "xử lý lỗi": ("fallback",), "lịch sử": ("journal",),
    "quy tắc phối hợp": ("predecessors", "release.required"), "chuyển giao nhiệm vụ": ("owner", "fallback"),
}
W03, W13, W08, W06 = "WF-03/research-strategy-draft", "WF-13/landing-seo-draft", "WF-08/video-storyboard", "WF-06/product-use-guide"
H03 = ("strategy_runtime_handoff::runtime_edits_qualified_decisions_and_recipient",)
H13 = ("c3_internal_worker::postgres_internal_task_to_editable_draft",)
H08 = ("storyboard_brief::content_checkpoint_handoff_and_current_qa",)
H06 = ("product_guide_production::recipient_commissions_exactly_one_guide_and_edits_for_independent_qa",)
METHOD = "c3_skill_library::each_versioned_skill_executes_its_own_output_contract"
# (workflow, skill) → đầu ra, người nhận, phép thử. Đọc thân phép thử trước khi ghi vào đây.
CALLS = {
    (W03, "director"): ("Hai câu giao việc", "Lượt research và strategy", H03),
    (W03, "research"): ("Vấn đề của người mua, phân khúc, câu hỏi và bằng chứng cần tìm", "Lượt strategy, rồi biên tập viên", H03 + (METHOD,)),
    (W03, "strategy"): ("Định vị, lý do, kênh, giả thuyết và cách đo", "Biên tập viên sửa, người duyệt khác ký", H03 + (METHOD,)),
    (W13, "director"): ("Hai câu giao việc", "Lượt content và seo", H13 + ("c3_skill_library::role_prompts_and_seven_asset_boundary",)),
    (W13, "content"): ("Tiêu đề, lợi ích, giá trị, lời kêu gọi", "Lượt seo, rồi biên tập viên", H13 + (METHOD,)),
    (W13, "seo"): ("Ý định tìm kiếm, tiêu đề trang, mô tả", "Biên tập viên sửa, người duyệt khác ký", H13 + (METHOD,)),
    (W08, "director"): ("Phân việc theo yêu cầu đã ký", "Lượt content", H08),
    (W08, "content"): ("Lời thoại và chỉ dẫn quay theo nguồn", "Lượt storyboard",
                       H08 + ("storyboard_brief::corrupt_handoff_stops_after_one_verified_attempt",)),
    (W08, "storyboard"): ("Bảng cảnh, phụ đề, phần yêu cầu đã đáp ứng", "Người dựng sửa, người duyệt khác ký",
                          H08 + ("storyboard_brief::same_rfq_different_brief_and_tampered_predecessor",)),
    (W06, "director"): ("Giao đúng một việc cho content", "Lượt content",
                        H06 + ("product_guide_runtime::director_routes_to_one_bound_specialist_without_inference",)),
    (W06, "content"): ("Chọn một trong hai tiêu đề và hai cách trình bày", "Biên tập viên sửa, người duyệt khác ký",
                       H06 + ("product_guide_runtime::content_reply_cannot_replace_source_or_inject_copy",)),
}
STUDY = "docs/evaluation/c3-product-v2/RESULTS.md"
# So với mốc tất định: kết quả đã ghi, tệp chứa nó và các con số phải có trong tệp đó; rồi điều chưa biết.
COMPARED = {
    W03: ("Chung với WF-13. Trên 8 brief có cả hai bản, 46/73 trường khác bản tất định. Lỗi cấu trúc tăng từ 0 lên 11. Hai agent chấm mù: 0/8 bản của mô hình "
          "và 2/8 bản tất định dùng được ngay. Lần đo sau: 24/24 bản phải sửa.",
          {STUDY: ("46/73", "0 → 11", "0/8", "2/8"), "docs/AMC-AI-CAPABILITY-BENCHMARK-RESULTS.md": ("24/24",)},
          "Mô hình đang ghim chưa hơn mốc tất định. Cần người làm Marketing chấm và một mô hình mạnh hơn."),
    W13: ("Cùng phép so sánh ở dòng WF-03.", {STUDY: ("46/73", "0 → 11", "0/8", "2/8")}, "Như WF-03."),
    W08: ("Không áp dụng: lượt gọi là quy tắc cố định, không có mô hình để so.", {}, "Cần người dựng chấm bảng cảnh."),
    W06: ("Đã dựng sáu trang trên hai ca với câu trả lời đặt sẵn. Mặc định đáp ứng cả hai ca; một câu trả lời đúng hợp đồng vẫn thiếu đánh số mà brief yêu cầu.",
          {"docs/evaluation/guide-qualification/quality/results.json": ('"model_invocations": 0',)},
          "Chưa có lượt gọi mô hình thật. Cần được phép chạy và người đọc thử."),
}


def nodes(links):
    return ["tests/test_" + link.replace("::", ".py::test_") for link in links]


def releases():
    """workflow id → its newest release in the catalog."""
    newest = {}
    for path in sorted((ROOT / "catalog").glob("*.json")):
        made = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(made, dict) and "contracts" in made and made["workflow_version"] > newest.get(made["workflow_id"], {"workflow_version": 0})["workflow_version"]:
            newest[made["workflow_id"]] = made
    return newest


def check_links():
    """Every call of the newest releases is described, nothing else is, and each test, item and quoted figure really exists."""
    newest, tests = releases(), defined(collected_tests())
    real = {(flow, skill) for flow, made in newest.items() for skill in made["contracts"]}
    problems = [f"{flow} {skill}: one entry per call of the newest release" for flow, skill in sorted(real ^ set(CALLS))]
    problems += [f"{call}: {node} is not a collected test" for call, (_, _, links) in CALLS.items() for node in nodes(links) if node not in tests]
    problems += [f"{call}: say the output, the receiver and a test" for call, entry in CALLS.items() if not all(entry)]
    items = [item for kind, item in part_h() if kind == "invocation"]
    problems += [f"part H: «{item}» needs its contract field" for item in sorted(set(items) ^ set(FIELDS))]
    problems += [f"part H: «{item}» has no read link" for key in part_h() if key not in ITEM_LINKS for item in key[1:]]
    problems += [f"{flow}: one comparison per workflow" for flow in sorted(set(newest) ^ set(COMPARED))]
    problems += [f"{flow}: {name} does not say {figure}" for flow, (_, files, _) in COMPARED.items() for name, figures in files.items()
                 for figure in figures if not (ROOT / name).is_file() or figure not in text_of(name)]
    if problems:
        raise ValueError("capability links:\n  " + "\n  ".join(problems))


def value(made, contract, field):
    """The value of one contract field, or None when the contract does not state it. An empty list is an answer: nothing is allowed or awaited."""
    if field == "journal":
        return "nhật ký lượt gọi"
    return made.get(field.removeprefix("release.")) if field.startswith("release.") else contract.get(field)


def records():
    """Every JSON record under docs/evaluation, as (path, value)."""
    for path in sorted((ROOT / RECORDS).rglob("*.json*")):
        text = gzip.decompress(path.read_bytes()).decode("utf-8") if path.suffix == ".gz" else path.read_text(encoding="utf-8-sig")
        try:
            yield path, [json.loads(line) for line in text.splitlines() if line.strip()] if ".jsonl" in path.name else json.loads(text)
        except json.JSONDecodeError:
            continue


def runs_in(found):
    """(run id, workflow@version, [(skill, outcome, tokens in, tokens out)]) of each run written inside one record."""
    if isinstance(found, list):
        for entry in found:
            yield from runs_in(entry)
    elif isinstance(found, dict):
        journal, registry = found.get("journal") or found.get("worker_journal"), found.get("registry")
        release = registry.get("workflow") if isinstance(registry, dict) else found.get("release") or found.get("workflow")
        run = found.get("run_id") or found.get("run")
        if isinstance(journal, list) and isinstance(run, str) and release:
            yield run, release, [(j["skill"], j["outcome"], j["input_tokens"] or 0, j["output_tokens"] or 0) for j in journal if "skill" in j]
        elif found.get("columns", [])[:4] == ["step", "attempt", "status", "outcome"] and run:  # the ledger kept of the product guide
            yield run, W06 + "@1", [(("director", "content")[r[0]], *r[3:6]) for r in found["rows"]]
        else:
            for entry in found.values():
                yield from runs_in(entry)


def recorded():
    """(workflow@version, skill) → counts over all records; a run written in two files counts once."""
    seen, total = set(), {}
    for _, found in records():
        for run, release, journal in runs_in(found):
            if run in seen:
                continue
            seen.add(run)
            for skill, outcome, given, made in journal:
                row = total.setdefault((release, skill), Counter())
                row.update(calls=1, good=int(outcome == "ok"), given=given, made=made)
    return total


def calls():
    """One dict per real adapter call: what its contract says, what was recorded and the level its tests have earned."""
    check_links()
    results, counted, out = outcomes(), recorded(), []
    for flow, made in sorted(releases().items()):
        for skill in sorted(made["contracts"], key=lambda s: [s for f, s in CALLS if f == flow].index(s)):
            contract, (output, receiver, links) = made["contracts"][skill], CALLS[flow, skill]
            items = {item: {field: value(made, contract, field) for field in fields} for item, fields in FIELDS.items()}
            out.append({"release": f"{flow}@{made['workflow_version']}", "workflow": flow, "skill": skill, "adapter": contract["adapter"], "role": contract["role_id"],
                        "model": contract["node_cap"] > 0, "output": output, "receiver": receiver, "items": items, "tests": nodes(links),
                        "runs": counted.get((f"{flow}@{made['workflow_version']}", skill), Counter()), "level": shown_by(nodes(links), results)})
    return out


def roles():
    """role id of the catalog → {"adapters", "tests", "level", "note"}; a role without an adapter stays at L0."""
    made = calls()
    out = {}
    for role in json.loads(text_of("catalog/agent_roles.json")):
        own = [call for call in made if call["role"] == role["id"]]
        out[role["id"]] = {"adapters": [call["adapter"] for call in own], "tests": sorted({node for call in own for node in call["tests"]}),
                           "level": min((call["level"] for call in own), default="L0"),
                           "note": "; ".join(f"{call['release']}: {call['output']}" for call in own) or "Chưa gắn adapter"}
    return out


def said(found):
    return "chưa ghi" if found is None else ", ".join(found) or "không có" if isinstance(found, list) else str(found)


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(cell(str(c)) for c in row) + " |" for row in rows), ""]


def render():
    made, results, labels = calls(), outcomes(), Counter(role["status"] for role in json.loads(text_of("catalog/agent_roles.json")))
    bound = sum(1 for role in roles().values() if role["adapters"])
    words = {"L1": "chưa có biên nhận đạt", "L2": "đạt", "L3": "đạt, có PostgreSQL"}

    def run(call):
        n = call["runs"]
        if not n:
            return "Chưa có lần chạy ghi lại. Cần chạy và lưu biên nhận của bản này."
        fixed = " Câu trả lời đặt sẵn, không phải mô hình." if call["workflow"] == W06 and call["model"] else ""
        return f"{n['calls']} lượt, {n['good']} đạt hợp đồng" + (f"; {n['given']} token vào, {n['made']} ra" if n["given"] else "; 0 token") + "." + fixed

    out = [f"Có {len(made)} lượt gọi adapter ở {len({c['release'] for c in made})} bản phát hành mới nhất. {bound} trong {sum(labels.values())} vai trò có adapter. "
           + "Nhãn trong catalog: " + ", ".join(f"`{name}` {n}" for name, n in labels.items()) + ".", "", "#### Từng lượt gọi", ""]
    out += table(("Bản phát hành", "Adapter · vai trò", "Cách chạy", "Đầu ra", "Người nhận", "Lần chạy đã ghi", "Mức"),
                 [(c["release"], f"`{c['adapter']}` · `{c['role']}`", "mô hình trong máy" if c["model"] else "quy tắc cố định", c["output"], c["receiver"], run(c), c["level"])
                  for c in made])
    series = json.loads(text_of(METRICS))["qualification"]
    out += [f"Ba đợt chạy của WF-03 và WF-13 chỉ lưu số tổng trong `{METRICS}`. Chúng không nằm trong cột trên, kể cả các lần hỏng:", ""]
    out += table(("Đợt", "Ca", "Có bản nháp", "Hỏng", "Lượt gọi"), [(name, series[k]["assigned"], series[k]["drafts"], series[k]["states"].get("failed", 0),
                                                                    series[k]["observed_treatment_usage"]["attempts"]) for k, name in SERIES.items()])
    out += ["#### 15 mục của mỗi lượt gọi", ""]
    rows = []
    for item, fields in FIELDS.items():
        full = sum(all(v is not None for v in c["items"][item].values()) for c in made)
        tests = ITEM_LINKS["invocation", item]["tests"]
        rows.append((item, ", ".join(f"`{f}`" for f in fields), f"{full}/{len(made)}", f"{len(tests)}, ví dụ {tests[0]}", words[shown_by(tests, results)]))
    out += table(("Mục", "Nơi ghi", "Lượt gọi có ghi", "Phép thử", "Kết quả"), rows)
    out += table(("Bản phát hành", "Adapter", "Mục tiêu", "Không được làm", "Công cụ", "Chờ lượt", "Trần chi, micro USD", "Dừng sau", "Khi hỏng giao cho"),
                 [(c["release"], f"`{c['adapter']}`", said(c["items"]["mục tiêu"]["objective"]), said(c["items"]["phạm vi trách nhiệm"]["forbidden_actions"]),
                   said(c["items"]["công cụ được phép"]["tools"]), said(c["items"]["điều kiện thực thi"]["predecessors"]), c["items"]["giới hạn ngân sách"]["node_cap"],
                   f"{c['items']['điều kiện dừng']['max_attempts']} lần hoặc {c['items']['điều kiện dừng']['timeout_seconds']} giây", said(c["items"]["xử lý lỗi"]["fallback"]))
                  for c in made])
    out += ["#### 16 mục hệ thống", ""]
    out += table(("Mục", "Phép thử", "Kết quả"), [(item, f"{len(tests)}, ví dụ {tests[0]}", words[shown_by(tests, results)])
                                                   for kind, item in part_h() if kind == "hệ thống" for tests in [ITEM_LINKS[kind, item]["tests"]]])
    out += ["#### So với mốc tất định", ""]
    out += table(("Workflow", "Kết quả đã ghi", "Nguồn", "Còn thiếu"),
                 [(flow, text, ", ".join(files) or "không có", missing) for flow, (text, files, missing) in COMPARED.items()])
    out += ["#### Phép thử của từng lượt gọi", ""]
    out += table(("Bản phát hành", "Adapter", "Phép thử", "Kết quả"), [(c["release"], f"`{c['adapter']}`", node, words[shown_by([node], results)]) for c in made for node in c["tests"]])
    return out[:-1]


def main(argv):
    done = sync(argv, DOCUMENT, BEGIN, END, render)
    if done is None:
        print(__doc__)
    return 2 if done is None else done


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
