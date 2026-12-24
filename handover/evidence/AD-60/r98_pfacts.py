import json, sys
from pathlib import Path
F = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
print({k: F[k] for k in ("held_minutes", "clock_at_write", "stall_minutes", "arrivals", "run", "kind", "reviews_moved_to", "head")})
L = Path(sys.argv[2]).read_text(encoding="utf-8").split("\n")
r = next(l for l in L if l.startswith("| Lượt trước |"))
i = r.index("khi tiếp tục")
print(r[i:i + 90])
