"""Fourth read for AD-34: exact sentences and small facts the design quotes. Read-only. Usage: ad34_verify4.py <repo> <ad25 summary.json> <out>"""
import json, re, sys
from collections import Counter
from pathlib import Path
repo, ad25, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
lines = []
def say(fact):
    lines.append(fact); print(fact[:1400])
def read(name):
    return (repo / name).read_text(encoding="utf-8")
for name, needle in (("docs/evaluation/C3-QUALITY-RESULTS.md", "0/10"), ("docs/evaluation/c3-product-v2/RESULTS.md", "0/8"), ("docs/evaluation/c3-product-v2/RESULTS.md", "2/8"),
                     ("docs/evaluation/kpi-integrity/RESULTS.md", "19/19"), ("docs/evaluation/buyer-journey-v1/RESULTS.md", "10/10"), ("docs/evaluation/buyer-journey-v1/RESULTS.md", "120/120")):
    for number, line in enumerate(read(name).splitlines(), 1):
        if needle in line:
            say(f"{name}:{number} [{needle}]: {line.strip()[:420]}")
            break
say("== unsupported_example used by (files naming it)")
say(", ".join(sorted(str(p.relative_to(repo)).replace("\\", "/") for base in ("tests/evaluation", "scripts", "app") for p in (repo / base).rglob("*.py")
                    if "unsupported_example" in p.read_text(encoding="utf-8", errors="replace"))) or "none")
summary = json.loads(ad25.read_text(encoding="utf-8"))
review = summary["review"]
say(f"AD-25 fields_equal_to_studio_suggestion = {review['fields_equal_to_studio_suggestion']}")
say(f"AD-25 staff_fields = {review['staff_fields']}")
say(f"AD-25 needs_edit_rate = {review['needs_edit_rate']}; runs_with_open_findings = {review['runs_with_open_findings']}; quality_issue_reasons = {review['quality_issue_reasons']}")
say("== summarize_qualification.py: 'persona' hits = %d; 'group' hits = %d" % (read("tests/evaluation/c3/summarize_qualification.py").count("persona"), read("tests/evaluation/c3/summarize_qualification.py").count("group")))
say("== files that look like human ratings or pilot forms")
say(", ".join(sorted(str(p.relative_to(repo)).replace("\\", "/") for base in ("docs/evaluation", "tests/evaluation") for p in (repo / base).rglob("*")
                    if p.is_file() and re.search(r"rating|pilot|danh-gia|danh_gia|phieu", p.name, flags=re.I)))[:1500] or "none")
gold = json.loads(read("tests/evaluation/department/handoff-v2/gold.json"))
say(f"handoff-v2/gold.json: type {type(gold).__name__}; " + (f"len {len(gold)}; first keys {sorted(gold)[:6]}" if isinstance(gold, dict) else f"len {len(gold)}; first {json.dumps(gold[0], ensure_ascii=False)[:260]}"))
if isinstance(gold, dict):
    values = [v for v in gold.values() if isinstance(v, (str, int))]
    say(f"handoff-v2/gold.json scalar labels: {dict(Counter(map(str, values)))}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
