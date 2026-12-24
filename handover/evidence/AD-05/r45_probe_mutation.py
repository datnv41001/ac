"""Second mutation run of run 45: the same unscoped get, plus a trace line written at the lookup itself (the result of the
unscoped get inside the request session, and the row-level-security flags of the snapshot table). The trace answers WHY the
first run stayed green. Usage: r45_probe_mutation.py <repo> <out spec json> <trace file>"""
import json, sys
from pathlib import Path

repo, out, trace = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]).as_posix()
assert not Path(sys.argv[3]).exists(), "the trace file must not exist before the run"
LINES = [
    "snap = s.db.get(m.KnowledgeSnapshot, id_)",
    "",
    "    def _flags():",
    "        try:",
    "            return s.db.connection().exec_driver_sql(\"select relrowsecurity, relforcerowsecurity from pg_class where relname='knowledge_snapshots'\").fetchone()",
    "        except Exception as exc:",
    "            return repr(exc)[:160]",
    "    open('" + trace + "', 'a', encoding='utf-8').write(\"unscoped get \" + id_[:8] + \" in tenant \" + s.scope[\"tenant_id\"][:8] + \" -> \" + str(snap is not None) + \"; rls \" + str(_flags()) + chr(10))",
    "    snap = snap or missing()",
]
SPEC = {"file": "app/c3_projection.py", "after": "def unpack(", "old": "snap = s.get(m.KnowledgeSnapshot, id_)", "new": "\n".join(LINES)}
text = (repo / SPEC["file"]).read_text(encoding="utf-8")
start = text.index(SPEC["after"])
end = min(found for found in (text.find(mark, start + 1) for mark in ("\ndef ", "\nasync def ", "\n@app.", "\nclass ", "\n@dataclass")) if found != -1)
assert text[start:end].count(SPEC["old"]) == 1 and "knowledge_snapshots" not in text[start:end], (SPEC["file"], text[start:end].count(SPEC["old"]))
compile(text.replace(SPEC["old"], SPEC["new"]), SPEC["file"], "exec")  # a mutation must compile, or the red is not evidence
out.write_text(json.dumps(SPEC, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
print("snapshot-trace ->", out.name, "| trace", trace)
