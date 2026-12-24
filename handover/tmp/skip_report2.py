"""Second cut of the skip records: call-phase skips, families, and a keyword grouping by file name."""
import collections, json, re, sys
from pathlib import Path

records = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
print("CALL-PHASE SKIPS")
for r in records:
    if r["when"] == "call":
        print("  ", r["nodeid"][:150], "|", r["reason"][:80])
families = [
    ("A", ["Set AMC_TEST_PG=1"]),
    ("B", ["PostgreSQL registry", "synthetic PostgreSQL roles", "authentic PostgreSQL roles", "disposable PostgreSQL roles", "PostgreSQL publisher", "registry and PostgreSQL grants"]),
    ("C", ["requires PostgreSQL", "requires disposable PostgreSQL", "Requires a disposable PostgreSQL"]),
    ("D", ["separate real worker", "pool lease", "isolated PostgreSQL dispatcher", "row policies", "scoped PostgreSQL dispatcher"]),
]
tally = collections.Counter()
for r in records:
    for name, needles in families:
        if any(n in r["reason"] for n in needles):
            tally[name] += 1
            break
    else:
        tally["unmapped"] += 1
print("FAMILIES", dict(tally), "total", sum(tally.values()))
areas = [
    ("danh tính, phiên, quota, cô lập tenant", r"identity|isolation|quota|device_session|recipient|session"),
    ("phân quyền, nguồn tri thức, GRAnts", r"knowledge|permission|authority|business_(knowledge|workspace|authority)|registry|fingerprint|role_qa|claim_desk|rfq_desk"),
    ("worker, hàng đợi, lease, điều phối", r"pool|lease|dispatch|workforce|node|diamond|wait_diagnostics|adapter_rollout|department_dispatch|c3_internal|c3_races|c3_authority|c3_task|c3_content|c3_skill|c3_operational|dynamic_execution|guide_dispatcher"),
    ("nội dung, chiến dịch, nghiệp vụ marketing", r"c3_clarification|storyboard|video|research|review_lifecycle|content|strategy|campaign|product_guide|measurement|company|onboarding|revision|marketing_catalog|production_studios|delivery|optimization|client_assets|studio|rfq_material|rs02|sales_journey|brief_knowledge|channel_editions|projection"),
]
area_count = collections.Counter()
unmatched = []
for r in records:
    name = Path(r["file"]).name
    for label, pattern in areas:
        if re.search(pattern, name):
            area_count[label] += 1
            break
    else:
        unmatched.append(name)
print("AREAS (by file name, first match wins)")
for label, _ in areas:
    print(f"  {area_count[label]:4d}  {label}")
print("  unmatched:", collections.Counter(unmatched))
