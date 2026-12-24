"""Run 130 (main session): write the roles file of the run's agents (role -> [description, agent id]); the ids stay in this file and
in the usage json, never in a user-facing text, a report or the evidence. The description is the Agent tool's «description» argument.
Usage: r130m_roles.py write <role> <description> <agent id>    (adds or replaces ONE role; refuses a description that is not 3–80 chars)
       r130m_roles.py show                                        (prints the role names only)"""
import json
import re
import sys
from pathlib import Path

path = Path(__file__).resolve().parent / "r130m-roles.json"
roles = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
mode = sys.argv[1]
if mode == "write":
    role, description, agent = sys.argv[2], sys.argv[3], sys.argv[4]
    assert re.fullmatch(r"[a-z]+", role), role
    assert 3 <= len(description) <= 80 and description == description.strip(), (description, len(description))
    assert re.fullmatch(r"agent_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", agent), "the agent id has not the expected shape"
    assert agent not in [value[1] for value in roles.values()], "every agent has its own id"
    roles[role] = [description, agent]
    path.write_text(json.dumps(roles, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("roles file written:", sorted(roles))
elif mode == "show":
    print("roles:", sorted(roles))
else:
    raise SystemExit("mode write or show")
