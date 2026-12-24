"""Mutation specs of run 46 for tests/test_marketing_selection_scope.py: one file per code change (both mutation tools take one change
a file); each `old` must occur exactly once inside its anchored function and the changed file must compile.
Usage: r46_mutations.py <repo> <out folder>"""
import json, sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
SPECS = {
    "select-row": {"file": "app/c3_projection.py", "after": "def materialize(", "old": "row = s.get(m.KnowledgeRevision, id_)", "new": "row = s.db.get(m.KnowledgeRevision, id_)"},
    "claims-resolved": {"file": "app/business_knowledge.py", "after": "def resolved(", "old": "record = s.get(m.KnowledgeRevision, rid)", "new": "record = s.db.get(m.KnowledgeRevision, rid)"},
    "target-brief": {"file": "app/knowledge_target.py", "after": "def describe(", "old": "brief = db.scalar(select(WorkforceBrief).filter_by(tenant_id=t, client_id=c, brand_id=b, campaign_id=k, id=i))", "new": "brief = db.scalar(select(WorkforceBrief).filter_by(campaign_id=k, id=i))"},
    "target-campaign": {"file": "app/knowledge_target.py", "after": "def describe(", "old": "campaign = db.scalar(select(Campaign).filter_by(tenant_id=t, brand_id=b, id=k))", "new": "campaign = db.scalar(select(Campaign).filter_by(id=k))"},
    "target-member": {"file": "app/knowledge_target.py", "after": "def describe(", "old": "member = db.get(Membership, (t, brief.recipient_id))", "new": "member = db.get(Membership, (brief.tenant_id, brief.recipient_id))"},
    "target-tenant": {"file": "app/knowledge_target.py", "after": "def describe(", "old": "tenant = db.get(Tenant,t)", "new": "tenant = db.get(Tenant,brief.tenant_id)"},
}
for name, spec in SPECS.items():
    text = (repo / spec["file"]).read_text(encoding="utf-8")
    start = text.index(spec["after"])
    marks = [found for found in (text.find(mark, start + 1) for mark in ("\ndef ", "\nasync def ", "\n@app.", "\nclass ", "\n@dataclass")) if found != -1]
    end = min(marks) if marks else len(text)  # the last function of a module ends with the file
    assert text[start:end].count(spec["old"]) == 1 and spec["new"] not in text, (name, spec["file"], text[start:end].count(spec["old"]))
    compile(text.replace(spec["old"], spec["new"]), spec["file"], "exec")  # a mutation must compile, or the red is not evidence
    (out / f"r46-mutation-{name}.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
    print(name, "->", f"r46-mutation-{name}.json")
