"""Check by script the statements the results document makes about staff fields. Usage: ad35_claims.py <evidence folder> <repo>"""
import json
import sys
from collections import Counter
from pathlib import Path

folder = Path(sys.argv[1])
GROUPS = ("research", "strategy", "measurement")
ALWAYS = {"measurement.measurable_action", "research.evidence", "research.hypothesis", "strategy.channel_choice", "strategy.execution"}
SIX = {"research.buyer_problem", "research.research_question", "strategy.positioning", "strategy.rationale", "measurement.test_hypothesis", "measurement.measurement_method"}

runs = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("run-*.json"))]
done = [run for run in runs if run.get("studio")]
names = {f"{group}.{field}" for run in done for group in GROUPS for field in run["studio"]["groups"][group]}
print("run files", len(runs), "| with a first document", len(done))
print("staff field names", len(names), "| ALWAYS + SIX covers them:", names == ALWAYS | SIX, "| missing:", sorted(names - ALWAYS - SIX), "| extra:", sorted((ALWAYS | SIX) - names))
equal = Counter(field for run in done for field in run["editorial_fields"])
print("never equal to the Studio suggestion:", sorted(names - set(equal)), "| equal counts:", dict(sorted(equal.items())))
def own(name):
    """The document's name of a field: group and field where the saved row has both, else the bare field name."""
    return ".".join(name.split(".")[-2:]) if "studio." in name else name.rsplit(".", 1)[-1]


BARE_SIX = {name.rsplit(".", 1)[-1] for name in SIX}
issues = Counter(own(issue["field"]) for run in done for issue in run["studio"]["quality_issues"])
open_fields = Counter(own(row["field"]) for run in done for row in run["findings"] if row["outcome"] == "unresolved")
contra = Counter(own(row["field"]) for run in done for row in run["findings"] if row["outcome"] == "contradiction")
print("repetition issue fields:", dict(sorted(issues.items())), "| all in SIX:", set(issues) <= BARE_SIX)
print("unresolved fields:", dict(sorted(open_fields.items())), "| all in SIX:", set(open_fields) <= SIX, "| total:", sum(open_fields.values()))
print("contradiction fields:", dict(sorted(contra.items())))


def output(case, number, skill, field):
    """The last output of one skill in one run, or None."""
    run = next(run for run in done if run["case"]["id"] == case and run["number"] == number)
    return next((attempt["raw_output"][field] for attempt in reversed(run["attempts"]) if attempt["skill"] == skill and attempt.get("raw_output")), None)


QUOTES = [
    ("v2-05", 1, "c3_skills_research", "research_question", "Kiểm chứng nhu cầu với khách hàng trong thị trường đã chọn."),
    ("v2-05", 1, "c3_skills_research", "evidence_needed", "Xác minh số liệu nền và kết quả bằng dữ liệu đo thực tế."),
    ("v2-05", 1, "c3_skills_strategy", "positioning", "Yêu cầu đã xác nhận cho KQ-64"),
    ("agency-01", 1, "c3_skills_strategy", "positioning", "Hộp trà AGH-101 có lựa chọn mẫu nắp gập."),
    ("agency-01", 1, "c3_skills_research", "research_question", "Khách có thể cần xác nhận mẫu nắp gập trước khi quyết định?"),
]
for case, number, skill, field, text in QUOTES:
    print("quote", case, number, skill, field, "| exact:", output(case, number, skill, field) == text)
print("quote seller-01 1 measurement_method starts with key list:", (output("seller-01", 1, "c3_skills_strategy", "measurement_method") or "").startswith(
    "moq, tax, unit, currency, tier_max, tier_min, conditions, amount_minor, basis_quantity, co"))
director = Counter(json.dumps(attempt.get("raw_output"), sort_keys=True, ensure_ascii=False) for run in done for attempt in run["attempts"] if "director" in attempt["skill"])
print("director distinct outputs:", len(director), "| skills seen:", sorted({attempt["skill"] for run in done for attempt in run["attempts"]}))
for text in director:
    print("  ", text)
quote = "Người mua có thể cần đối chiếu điều kiện trước khi chọn khung giờ kiểm tra thiết bị."
for run in done:
    raw = {}
    for attempt in run["attempts"]:
        if attempt.get("raw_output"):
            raw[attempt["skill"]] = attempt["raw_output"]
    texts = [json.dumps(value, ensure_ascii=False) for values in raw.values() for value in values.values()]
    if any(quote in text for text in texts):
        fields = sorted(f"{skill}.{key}" for skill, values in raw.items() for key, value in values.items() if isinstance(value, str) and value == quote)
        print("quote found in", run["case"]["id"], "run", run["number"], "| fields:", fields)
preview = sorted({value for run in done for value in run.get("model_values_in_preview") or []})
print("model values in preview:", len(preview), "| values:", preview)
holdout = json.loads((Path(sys.argv[2]) / "tests" / "evaluation" / "c3" / "holdout-v1.json").read_text(encoding="utf-8"))["cases"]
units = Counter((case["persona"], tuple(sorted(term for term, value in case["facts"][1]["price"].items() if value is not None))) for case in holdout if case["workflow"] == "WF-03")
print("holdout WF-03 briefs by persona and price keys:", dict(sorted(units.items())))
units = Counter((case["persona"], case["facts"][1]["price"].get("unit")) for case in holdout if case["workflow"] == "WF-03")
print("holdout WF-03 briefs by persona and price unit:", dict(sorted(units.items())))
print("holdout WF-03 total:", sum(1 for case in holdout if case["workflow"] == "WF-03"), "| personas:", sorted({case["persona"] for case in holdout if case["workflow"] == "WF-03"}))
