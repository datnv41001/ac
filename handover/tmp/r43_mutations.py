"""The mutation specs of run 43: each removes the scope of one lookup that a body identifier goes through."""
import json, sys
from pathlib import Path
out = Path(sys.argv[1])
specs = {
    "preferred": ("app/knowledge_authority.py", "def change_state(", "preferred = store.get(m.KnowledgeRevision, command.preferred_revision)", "preferred = store.db.get(m.KnowledgeRevision, command.preferred_revision)"),
    "claims-resolved": ("app/business_knowledge.py", "def resolved(", "record = s.get(m.KnowledgeRevision, rid)", "record = s.db.get(m.KnowledgeRevision, rid)"),
    "claims-walker": ("app/knowledge_authority.py", "def scoped_references(", "target = store.get(m.KnowledgeRevision, value)", "target = store.db.get(m.KnowledgeRevision, value)"),
    "target": ("app/knowledge_target.py", "def describe(", "brief = db.scalar(select(WorkforceBrief).filter_by(tenant_id=t, client_id=c, brand_id=b, campaign_id=k, id=i))", "brief = db.scalar(select(WorkforceBrief).filter_by(campaign_id=k, id=i))"),
    "draft": ("app/claim_desk.py", "def save_draft(", "src = s.get(m.KnowledgeRevision, body.source_revision)", "src = s.db.get(m.KnowledgeRevision, body.source_revision)"),
    "objective": ("app/company_objectives.py", "def revise(", "latest = s.db.scalar(rows(s.tenant, s.client).filter_by(subject=subject, sequence=0).order_by(Row.revision.desc()).limit(1))", "latest = s.db.scalar(select(Row).filter_by(subject=subject, sequence=0).order_by(Row.revision.desc()).limit(1))"),
}
for name, (file, after, old, new) in specs.items():
    source = (Path(sys.argv[2]) / file).read_text(encoding="utf-8", newline="").read() if False else open(Path(sys.argv[2]) / file, encoding="utf-8", newline="").read()
    anchor = source.index(after) if after != "-" else 0
    assert source.count(old) == 1 and source.index(old) > anchor, (name, source.count(old))
    (out / f"r43-mutation-{name}.json").write_text(json.dumps({"file": file, "after": after, "old": old, "new": new}), encoding="utf-8")
    print("spec", name, "| old occurs once after the anchor")
