"""Third read for AD-34: what each locked result document says about itself, and a few remaining paths. Read-only.

Usage: ad34_verify3.py <repo> <out file>
"""

import json
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []


def say(fact):
    lines.append(fact)
    print(fact[:1200])


def read(name):
    return (repo / name).read_text(encoding="utf-8")


for name in (
    "docs/evaluation/knowledge-handoff/RESULTS.md", "docs/evaluation/department-study/RESULTS.md", "docs/evaluation/content-handoff/README.md",
    "docs/evaluation/rs01/README.md", "docs/evaluation/rs02/README.md", "docs/evaluation/C3-PRODUCT-QUALIFICATION.md", "docs/evaluation/C3-PRACTITIONER-KIT.md",
    "docs/evaluation/C3-LOCAL-RESOURCES.md", "docs/evaluation/C3_STRONGER_ROLE.md", "docs/evaluation/RFQ-WORK-UNITS.md", "docs/evaluation/c3-product-v2/AI-DESK-REVIEW.md",
):
    kept = [line.strip() for line in read(name).splitlines() if line.strip() and not line.strip().startswith(("|[", "|---", "| ---"))][:3]
    say(f"== {name}: " + " // ".join(line[:300] for line in kept))

for name in (
    "tests/test_measurement_integrity.py", "tests/evaluation/c3/pilot-form.json", "tests/evaluation/department/semantic-v1/briefs.json",
    "tests/evaluation/department/advisory_study.py", "tests/evaluation/department/advisory_score.py", "tests/evaluation/department/semantic-v1/stress-inputs.json",
    "tests/evaluation/department/semantic-v1/RESULTS.md", "docs/evaluation/department-semantic/RESULTS.md", "docs/evaluation/C3-PRODUCT-QUALIFICATION-RESULTS.md",
):
    say(f"{'exists' if (repo / name).exists() else 'absent'}: {name}")

say("== department folder")
say(", ".join(sorted(p.name + ("/" if p.is_dir() else "") for p in (repo / "tests/evaluation/department").iterdir())))
say("== docs/evaluation folders")
say(", ".join(sorted(p.name + "/" for p in (repo / "docs/evaluation").iterdir() if p.is_dir())))

say("== WF-13 in product tests and app")
hits = sorted(p.name for p in (repo / "tests").glob("*.py") if "WF-13" in p.read_text(encoding="utf-8", errors="replace"))
say(f"tests/*.py naming WF-13: {len(hits)}: {hits[:20]}")
say(f"app/ files naming WF-13: {sorted(p.name for p in (repo / 'app').glob('*.py') if 'WF-13' in p.read_text(encoding='utf-8', errors='replace'))[:20]}")

say("== strategy skill output fields (app/c3_skill_library.py)")
source = read("app/c3_skill_library.py")
for match in re.finditer(r'"(gaps|hypotheses|evidence_gaps|unknowns|missing|open_questions|risk)[\w_]*"', source):
    pass
say("distinct quoted keys mentioning gaps/limits: " + str(sorted(set(m.group(0) for m in re.finditer(r'"(\w*(?:gap|limit|unknown|missing|risk)\w*)"', source, flags=re.I)))[:30]))

say("== stability summary of AD-25 (keys and the two numbers the design cites)")
summary_path = Path(sys.argv[3])
summary = json.loads(summary_path.read_text(encoding="utf-8"))
say(f"keys = {sorted(summary)}")
say(f"runs = {summary.get('runs')}; completed = {summary.get('completed')}; attempts = {summary.get('attempts')}; failed_attempts = {summary.get('failed_attempts')}")
say(f"tokens = {summary.get('tokens')}; latency_s = {summary.get('latency_s')}")
review = summary.get("review", {})
say(f"review keys = {sorted(review)}; findings_by_outcome = {review.get('findings_by_outcome')}; needs_edit = {review.get('needs_edit')}")
agreement = summary.get("agreement", {})
say(f"agreement keys = {sorted(agreement)}; input_versions = {agreement.get('input_versions')}; identical_returns = {agreement.get('identical_returns')}")

out.write_text("\n".join(lines) + "\n", encoding="utf-8")
