"""Run 127 (main session): rehearses the usage-evidence tool and the id assertions of the evidence tool on a temporary W (no lock, no
lab): the temporary W holds a copy of evidence/AD-59/labels-126.txt (the lower bound of the run's turns) and an agents json with
the roles that are COMPLETED (a running agent is left out here). Prints the key=value lines of the rehearsal output.
Usage: r127m_usage_reh.py <Z as posix> <temp W>"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

Z, WS = Path(sys.argv[1]), Path(sys.argv[2])
W = Path(__file__).resolve().parent.parent
PY = sys.executable
SESSION = "sess_75dbaddb-edee-4e0e-99f3-390fddebf949"
(WS / "evidence" / "AD-59").mkdir(parents=True, exist_ok=True)
shutil.copyfile(W / "evidence" / "AD-59" / "labels-126.txt", WS / "evidence" / "AD-59" / "labels-126.txt")
agents = json.loads((W / "tmp" / "r127m-usage-agents.json").read_text(encoding="utf-8"))
done = {}
for role, spec in agents.items():
    status = json.loads(Path(spec["meta"]).read_bytes().decode("utf-8")).get("status")
    print(role, "status", status, "| per-request file:", "present" if spec.get("rollout") and Path(spec["rollout"]).exists() else "absent")
    if status == "completed":
        done[role] = spec
assert done, "no completed agent to rehearse with"
(WS / "agents.json").write_text(json.dumps(done, indent=1), encoding="utf-8", newline="\n")
log = Z / "log" / "zcode-2026-12-18.jsonl"
assert log.exists(), log
code = subprocess.run([PY, "-X", "utf8", str(W / "tmp" / "r127m_usage_evidence.py"), str(log), SESSION, str(WS), str(WS / "agents.json")],
                      capture_output=True, text=True, encoding="utf-8")
print("exit", code.returncode)
print(code.stdout[-3500:])
print(code.stderr[-2500:])
assert code.returncode == 0, "the usage tool failed"
target = WS / "evidence" / "AD-59" / "agents-usage-127.txt"
text = target.read_text(encoding="utf-8")
for role in done:
    assert role in text
print("--- the words part:")
print(text.split("\n\n", 1)[1])
