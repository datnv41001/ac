"""Run 129 (main session, read-only on the application's records): which model-io files exist now, how many model requests each one
holds, and which role of tmp/r129m-roles.json it belongs to (role names are printed, ids are not).
Usage: r129m_rolloutlook.py <Z as posix> <roles json>"""
import json
import sys
from pathlib import Path

Z, ROLES = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
BY_ID = {value[1]: role for role, value in ROLES.items()}
for path in sorted((Z / "rollout").glob("model-io-*.jsonl")):
    role = "main session" if path.name.startswith("model-io-sess_75dbaddb") else BY_ID.get(path.name[len("model-io-sess_subagent_"):-len(".jsonl")], "another agent")
    events, first, last, tokens = 0, None, None, 0
    for raw in path.read_bytes().decode("utf-8", errors="replace").split("\n"):
        if not raw.strip():
            continue
        try:
            event = json.loads(raw)
        except ValueError:
            continue
        if event.get("type") == "model_io":
            events += 1
            stamp = event.get("at") or event.get("time") or event.get("timestamp")
            first = first or stamp
            last = stamp
            tokens += ((event.get("response") or {}).get("usage") or {}).get("totalTokens") or 0
    print(f"{path.stat().st_size:>10} bytes | {events:>4} model requests | tokens {tokens:>9} | first {str(first)[:19]} | last {str(last)[:19]} | {role}")
