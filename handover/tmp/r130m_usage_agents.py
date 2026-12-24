"""Run 130 (main session): writes the agents json of the usage tool (ids stay in this file and in the json, never printed) and, for an
agent whose model-io file exists NOW, stores the sums per request measured from it (the application keeps only its three newest files:
the sums are kept here before the file is rotated away — with four agents in this run the first file is rotated away as soon as the
fourth starts) and the application's own count of the agent's tool uses. Read-only on the application's records. Run it right after
every agent completes, and once more before the usage evidence is written. The roles are read from tmp/r130m-roles.json (role ->
[description, agent id]) so that the records role can be added without editing this file.
Model: tmp/r129m_usage_agents.py.
Usage: r130m_usage_agents.py <Z as posix> <agents json out>"""
import hashlib
import json
import sys
from pathlib import Path

Z, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SESSION = "sess_75dbaddb-edee-4e0e-99f3-390fddebf949"
ROLES = {role: tuple(value) for role, value in json.loads((OUT.parent / "r130m-roles.json").read_text(encoding="utf-8")).items()}
assert "reader" in ROLES, list(ROLES)
old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
KEYS = ("inputTokens", "outputTokens", "totalTokens", "cacheReadTokens")
agents = {}
for role, (description, agent) in ROLES.items():
    meta_path = Z / "agents" / SESSION / agent / "metadata.json"
    assert meta_path.exists(), role
    meta = json.loads(meta_path.read_bytes().decode("utf-8"))
    assert meta["description"] == description, (role, meta["description"])
    rollout = Z / "rollout" / f"model-io-sess_subagent_{agent}.jsonl"
    spec = {"rollout": str(rollout) if rollout.exists() else None, "meta": str(meta_path)}
    if rollout.exists():
        sums, count = [0, 0, 0, 0], 0
        for raw in rollout.read_bytes().decode("utf-8", errors="replace").split("\n"):
            if raw.strip():
                event = json.loads(raw)
                if event.get("type") == "model_io":
                    usage = (event.get("response") or {}).get("usage") or {}
                    sums = [a + (usage.get(k) or 0) for a, k in zip(sums, KEYS)]
                    count += 1
        spec["per_request"] = {"requests": count, "input": sums[0], "output": sums[1], "cache_read": sums[3], "tokens": sums[2]}
        spec["rollout_sha256"] = hashlib.sha256(rollout.read_bytes()).hexdigest()
    elif old.get(role, {}).get("per_request"):
        spec["per_request"] = old[role]["per_request"]  # kept from an earlier run of this tool, before the file was rotated away
    if meta.get("status") == "completed":
        # the application's own count of the agent's TOOL USES: a different number from the model requests of per_request
        spec["tool_uses"] = meta["totalToolUseCount"]
        spec["meta_total_tokens"] = meta["totalTokens"]
    else:
        spec["tool_uses"] = old.get(role, {}).get("tool_uses")
    agents[role] = spec
    print(role, "| status:", meta.get("status"), "| per-request file:", "present" if rollout.exists() else "absent",
          "| sums kept:", "yes" if spec.get("per_request") else "no", "| tool uses:", spec["tool_uses"])
OUT.write_text(json.dumps(agents, indent=1) + "\n", encoding="utf-8", newline="\n")
print("written", OUT.name)
