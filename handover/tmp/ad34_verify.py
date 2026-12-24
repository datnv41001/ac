"""Verify the facts of the inventory report that the AD-34 design will cite. Read-only.

Usage: ad34_verify.py <repo> <out file>
Every line prints a fact with where it was read, so the design document cites only what was checked here.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []


def say(fact):
    lines.append(fact)


def read(name):
    return (repo / name).read_text(encoding="utf-8")


paths = [
    "tests/evaluation/c3/holdout-v1.json", "tests/evaluation/c3/qualification-v2.json", "tests/evaluation/c3/cases.json", "tests/evaluation/c3/SCORING.md",
    "tests/evaluation/c3/qualification.py", "tests/evaluation/c3/internal_qualification.py", "tests/evaluation/c3/run_comparison.py",
    "tests/evaluation/c3/review_packet.py", "tests/evaluation/c3/score_review.py", "tests/evaluation/c3/summarize_qualification.py",
    "tests/evaluation/c3/compare_repeats.py", "tests/evaluation/c3/product_qualification_summary.py", "tests/evaluation/c3/structured_fact_audit.py",
    "tests/evaluation/c3/stronger_role.py", "tests/evaluation/c3/build_practitioner_pilot.py", "tests/evaluation/c3/compare_practitioner_pilot.py",
    "tests/evaluation/c3/verify_receipts.py", "tests/evaluation/research_instruction_budget.py", "tests/evaluation/rs01_study.py", "tests/evaluation/rs02_replay.py",
    "tests/evaluation/department/handoff_baseline.py", "tests/evaluation/department/handoff_comparison.py", "tests/evaluation/department/handoff_blind_read.py",
    "tests/evaluation/department/handoff_score.py", "tests/evaluation/department/run.py", "tests/evaluation/department/score.py",
    "tests/evaluation/department/semantic-v1/SPECIALIST-RUBRIC.md", "tests/evaluation/kpi_integrity/holdout.json",
    "app/c3_studio.py", "app/c3_skill_library.py", "app/commercial_meaning.py", "app/c3_content_evidence.py", "scripts/strategy_study.py",
    "scripts/strategy_stability.py", "docs/evaluation/C3-HOLDOUT-AND-PILOT.md", "docs/evaluation/C3-PRACTITIONER-KIT.md", "docs/evaluation/C3-PRODUCT-QUALIFICATION.md",
    "docs/evaluation/C3-QUALITY-RESULTS.md", "docs/evaluation/C3-LOCAL-RESOURCES.md", "docs/evaluation/C3_STRONGER_ROLE.md", "docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md",
    "docs/evaluation/RFQ-WORK-UNITS.md", "docs/evaluation/c3-product-v2/RESULTS.md", "docs/evaluation/c3-product-v2/AI-DESK-REVIEW.md", "docs/evaluation/kpi-integrity/RESULTS.md",
    "docs/evaluation/buyer-journey-v1/RESULTS.md", "docs/evaluation/department-study/RESULTS.md", "docs/evaluation/knowledge-handoff/RESULTS.md", "docs/evaluation/rs01/README.md",
    "docs/evaluation/rs02/README.md", "docs/evaluation/content-handoff/README.md", ".github/workflows/ci.yml",
]
missing = [name for name in paths if not (repo / name).exists()]
say(f"paths checked: {len(paths)}; missing: {missing}")

holdout = json.loads(read("tests/evaluation/c3/holdout-v1.json"))
cases = holdout["cases"]
say(f"holdout-v1: key cases = {len(cases)}; personas = {dict(Counter(c['persona'] for c in cases))}; workflows = {dict(Counter(c['workflow'] for c in cases))}; "
    f"fields of the first case = {len(cases[0])} = {sorted(cases[0])}")
say(f"holdout-v1: briefs with empty facts/gaps/hypotheses = facts {sum(1 for c in cases if not c.get('facts'))}, gaps {sum(1 for c in cases if not c.get('gaps'))}, "
    f"hypotheses {sum(1 for c in cases if not c.get('hypotheses'))}; top-level keys = {sorted(holdout)}")
frozen = json.loads(read("tests/evaluation/c3/qualification-v2.json"))
say(f"qualification-v2: top-level keys = {sorted(frozen)}; size of the first list value = {next((len(v) for v in frozen.values() if isinstance(v, list)), None)}")
scoring = [line for line in read("tests/evaluation/c3/SCORING.md").splitlines() if re.match(r"^\d+\.", line)]
say("SCORING.md numbered items: " + " | ".join(line.strip()[:70] for line in scoring))
holdout_doc = read("docs/evaluation/C3-HOLDOUT-AND-PILOT.md").splitlines()
say("C3-HOLDOUT-AND-PILOT.md lines 3, 25-34: " + " | ".join(line.strip()[:110] for line in [holdout_doc[2], *holdout_doc[24:34]]))
rubric = next((line.strip() for line in read("tests/evaluation/c3/build_practitioner_pilot.py").splitlines() if line.startswith("RUBRIC")), "")
say("practitioner RUBRIC: " + rubric[:160])
for name, needles in (
    ("docs/evaluation/C3-QUALITY-RESULTS.md", ("0/10", "NO-GO")),
    ("docs/evaluation/c3-product-v2/RESULTS.md", ("0/8", "2/8")),
    ("docs/evaluation/kpi-integrity/RESULTS.md", ("19/19",)),
    ("docs/evaluation/buyer-journey-v1/RESULTS.md", ("10/10", "120/120")),
    ("docs/evaluation/rs02/README.md", ("17/48", "24/48")),
):
    text = read(name)
    say(f"{name}: " + " | ".join(f"'{needle}' x{text.count(needle)}" for needle in needles))
register = read("docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md").splitlines()
table_rows = [line for line in register if line.startswith("| ") and not line.startswith(("| Năng lực", "| Workflow", "|---"))]
say(f"register: table rows = {len(table_rows)}; rows naming WF- = {sum(1 for line in table_rows if 'WF-' in line)}; '37 vai trò' present = {'37 vai trò' in read('docs/evaluation/DEPARTMENT-CAPABILITY-REGISTER.md')}")
ci = read(".github/workflows/ci.yml").splitlines()
say("ci.yml: " + " | ".join(f"{i + 1}: {line.strip()[:90]}" for i, line in enumerate(ci) if re.search(r"qualification\.py|internal_qualification|strategy_study|stronger_role", line)))
for name, pattern in (
    ("tests/evaluation/c3/internal_qualification.py", r"model_calls"),
    ("tests/evaluation/c3/summarize_qualification.py", r"[Nn]o model"),
    ("tests/evaluation/c3/compare_repeats.py", r"[Nn]o model"),
    ("tests/evaluation/research_instruction_budget.py", r"No generation"),
    ("tests/evaluation/department/handoff_blind_read.py", r"[Rr]eader"),
):
    text = read(name)
    hits = [m.group(0) for m in re.finditer(pattern, text)]
    say(f"{name}: '{pattern}' hits = {len(hits)}")
tests = sorted(p.name for p in (repo / "tests").glob("test_*.py") if re.search(r"evaluation|strategy_study|structured_fact_audit|qualification|handoff_(baseline|score|comparison)|advisory_(study|score)", p.read_text(encoding="utf-8", errors="replace")))
say(f"tests/test_*.py naming evaluation tooling: {len(tests)}; first ten: {tests[:10]}")
say("kpi holdout: " + json.dumps({key: (len(value) if isinstance(value, list) else value) for key, value in json.loads(read('tests/evaluation/kpi_integrity/holdout.json')).items()})[:300])
say("OBSERVED in app/commercial_meaning.py: " + " | ".join(line.strip()[:120] for line in read("app/commercial_meaning.py").splitlines() if "OBSERVED" in line)[:400])
say("skill rubric packs: PACKS keys in app/c3_skill_library.py = " + str(re.findall(r'^\s*"(\w+)":\s*\[', read("app/c3_skill_library.py"), flags=re.M)[:12]))
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(line[:900] for line in lines))
