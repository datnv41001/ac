import re, sys
from pathlib import Path
rows = (Path(sys.argv[1]) / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").splitlines()
san = next(r for r in rows if r.startswith("| Sàn test |"))
Path(sys.argv[2]).write_text(san[:900] + chr(10) + "---" + chr(10) + chr(10).join(m.group(0) for m in re.finditer("trên cây `[0-9a-f]{7}`", san)), encoding="utf-8")
print(len(san))
