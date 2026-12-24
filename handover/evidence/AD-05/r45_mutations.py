"""Mutation spec of run 45 for tests/test_workforce_identifier_scope.py: the scoped get of the knowledge snapshot in
`c3_projection.unpack` becomes a get without scope. Each `old` must occur exactly once inside its anchored function.
Usage: r45_mutations.py <repo> <out spec json>"""
import json, sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
SPEC = {"file": "app/c3_projection.py", "after": "def unpack(", "old": "snap = s.get(m.KnowledgeSnapshot, id_)", "new": "snap = s.db.get(m.KnowledgeSnapshot, id_) or missing()"}
text = (repo / SPEC["file"]).read_text(encoding="utf-8")
start = text.index(SPEC["after"])
end = min(found for found in (text.find(mark, start + 1) for mark in ("\ndef ", "\nasync def ", "\n@app.", "\nclass ", "\n@dataclass")) if found != -1)
assert text[start:end].count(SPEC["old"]) == 1 and SPEC["new"] not in text, (SPEC["file"], text[start:end].count(SPEC["old"]))
compile(text.replace(SPEC["old"], SPEC["new"]), SPEC["file"], "exec")  # a mutation must compile, or the red is not evidence
out.write_text(json.dumps(SPEC, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print("snapshot ->", out.name)
