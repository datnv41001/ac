# r123m_agentmeta.py — run 123 (main session): copy the metadata.json of this run's subagents (usage: tokens, tool uses)
# into tmp under run names, found by the description given at launch. Never prints ids. Read-only on the agents directory.
# Usage: r123m_agentmeta.py <agents dir of the session> <tmp dir>
import json, shutil, sys
from pathlib import Path
root, tmp = Path(sys.argv[1]), Path(sys.argv[2])
wanted = {"Full read of the AMC ledger": "r123-reader-agent-meta.json", "Page of part three AD-59": "r123-page-agent-meta.json",
          "Closing tools run 123": "r123-records-agent-meta.json"}
seen = {}
for meta in sorted(root.glob("agent_*/metadata.json"), key=lambda p: p.stat().st_mtime, reverse=True):
    try:
        d = json.loads(meta.read_text(encoding="utf-8"))
    except Exception as exc:  # a file still being written
        print("unreadable metadata skipped:", type(exc).__name__)
        continue
    desc = d.get("description", "")
    for key, name in wanted.items():
        if desc == key and name not in seen:
            shutil.copy2(meta, tmp / name)
            seen[name] = d.get("createdAt", "?")
for name in wanted.values():
    print(name, "->", "copied (created " + seen[name] + ")" if name in seen else "NOT FOUND")
