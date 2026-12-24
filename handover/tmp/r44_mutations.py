"""Mutation specs of run 44 for tests/test_workspace_identifier_scope.py: one file per code change (both mutation tools take one change a file);
each `old` must occur exactly once after its anchor. Usage: r44_mutations.py <repo> <out folder>"""
import json, sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
RECEIPT = {"file": "app/c3_clarification.py", "after": "def approve(", "old": "receipt = s.get(m.KnowledgeCommand, body.proposal)", "new": "receipt = s.db.get(m.KnowledgeCommand, body.proposal)"}
CLAIM = {"file": "app/c3_clarification.py", "after": "def commercial_rows(", "old": "claim = s.get(m.KnowledgeRevision, claim_id)", "new": "claim = s.db.get(m.KnowledgeRevision, claim_id)"}
OFFER = {"file": "app/c3_clarification.py", "after": "def commercial_rows(", "old": "offer = s.get(m.KnowledgeRevision, a[\"offer\"])", "new": "offer = s.db.get(m.KnowledgeRevision, a[\"offer\"])"}
LOOP = {"file": "app/c3_clarification.py", "after": "def approve(", "old": "row = s.get(m.KnowledgeRevision, receipt.result[kind])", "new": "row = s.db.get(m.KnowledgeRevision, receipt.result[kind])"}
RUNS = {
    "pin": [{"file": "app/brief_knowledge.py", "after": "def pin(", "old": "store.db.scalar(selectable(store).where(KnowledgeRevision.id == key", "new": "store.db.scalar(store.db.query(KnowledgeRevision).where(KnowledgeRevision.id == key"}],
    "approve-one-layer": [RECEIPT],
    "approve-three-layers": [RECEIPT, CLAIM, LOOP],
    "approve-four-layers": [RECEIPT, CLAIM, OFFER, LOOP],
    "mandate": [{"file": "app/knowledge_authority.py", "after": "def change_state(", "old": "mandate = store.get(m.KnowledgeRevision, command.qualification_revision)", "new": "mandate = store.db.get(m.KnowledgeRevision, command.qualification_revision)"}],
    "grant": [{"file": "app/campaign_role_desk.py", "after": "def set_grant(", "old": 'member=db.get(Membership,{"tenant_id":tenant_id,"user_id":body.subject})', "new": "member=db.scalar(select(Membership).filter_by(user_id=body.subject).limit(1))"}],
}
for run, changes in RUNS.items():
    names = []
    for number, spec in enumerate(changes):
        text = (repo / spec["file"]).read_text(encoding="utf-8")
        head = text.index(spec["after"])
        assert text.count(spec["old"]) == 1 and text[head:].count(spec["old"]) == 1 and spec["new"] not in text[head:], (run, spec["file"], text.count(spec["old"]))
        compile(text.replace(spec["old"], spec["new"]), spec["file"], "exec")  # a mutation must compile, or the red is not evidence
        name = f"r44-mutation-{run}.json" if len(changes) == 1 else f"r44-mutation-{run}-{number + 1}.json"
        (out / name).write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
        names.append(name)
    print(run, "->", names)
