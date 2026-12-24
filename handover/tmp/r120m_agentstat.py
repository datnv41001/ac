import json, sys
from pathlib import Path
base = Path(r"C:\Users\PC\.zcode\cli\agents\sess_75dbaddb-edee-4e0e-99f3-390fddebf949")
for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    if not line.strip():
        continue
    name, agent = line.split()[0], line.split()[1]
    path = base / agent / "metadata.json"
    if not path.exists():
        print(f"{name}: no metadata yet"); continue
    meta = json.loads(path.read_text(encoding="utf-8"))
    print(f"{name}: status={meta.get('status')} completed={bool(meta.get('completedAt'))} tokens={meta.get('totalTokens')} tools={meta.get('totalToolUseCount')}")
