"""Run 132: the tools and inputs the LOCK-PHASE scripts call (read by command from the scripts, two levels deep) -> the list for R132_TOOLS."""
import re, sys
from pathlib import Path
T = Path(sys.argv[1])
FIRST = ["r132m_lock.sh", "r132_a.sh", "r132_item.sh", "r132_lab.sh", "r132_mutate.sh", "r132_default.sh", "r132m_wait.sh", "r132_c.sh", "r132m_release.sh"]
NAME = re.compile(r"(?<![A-Za-z0-9_./\-])((?:r\d+[a-z0-9_]*|q132[a-z0-9_]*|run_[a-z0-9_]+|auto_[a-z0-9_]+)\.(?:py|sh)|r132[a-z0-9_-]*\.(?:json|txt)|agent-132-read\.txt)")
seen, order, level = set(), [], list(FIRST)
while level:
    nxt = []
    for name in level:
        if name in seen:
            continue
        seen.add(name)
        p = T / name
        if not p.exists():
            order.append((name, "MISSING"))
            continue
        order.append((name, "ok"))
        txt = p.read_text(encoding="utf-8", errors="replace")
        for m in NAME.finditer(txt):
            ref = m.group(1)
            if ref not in seen and (T / ref).exists():
                nxt.append(ref)
    level = nxt
for name, st in order:
    print(st, name)
print("TOOLS=\"" + " ".join(n for n, s in order if s == "ok") + "\"")
