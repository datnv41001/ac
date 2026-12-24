"""Run 111: print the ledger passages the reader named (by characters) and count the holdout file, for checking each remark by command."""
import json, re, subprocess, sys
from pathlib import Path
W, repo, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
lines = (W / "tmp" / "r111-ledger-w.txt").read_text(encoding="utf-8").split("\n")
out = []
for n, needle, b, a in ((454, "trang đọc cả năm phần đã có mã", 260, 160), (430, "Hành trình trình duyệt hỏng", 120, 120), (456, "tác tử chỉ đọc đọc sổ ở nền", 160, 80), (343, "bộ holdout 50 brief", 200, 160), (233, "10/25 brief WF-03", 160, 120), (438, "10/25 brief WF-03", 160, 120)):
    line = lines[n - 1] if n - 1 < len(lines) else ""
    i = line.find(needle)
    out.append(f"LINE {n} [{lines[n - 1][:24] if n - 1 < len(lines) else '?'}] found={i >= 0}: " + (line[max(0, i - b):i + len(needle) + a] if i >= 0 else ""))
h = json.loads((repo / "tests" / "evaluation" / "c3" / "holdout-v1.json").read_text(encoding="utf-8"))
out.append(f"HOLDOUT type {type(h).__name__} keys {list(h)[:6] if isinstance(h, dict) else len(h)}")
items = h if isinstance(h, list) else next((v for v in h.values() if isinstance(v, list)), [])
out.append(f"HOLDOUT items {len(items)} | sample keys {sorted(items[0])[:8] if items and isinstance(items[0], dict) else None}")
wf = [str(x.get("workflow") or x.get("workflow_id") or x.get("wf") or "") for x in items] if items and isinstance(items[0], dict) else []
out.append(f"HOLDOUT WF-03 briefs {sum(1 for v in wf if 'WF-03' in v)}")
for commit in ("df777db", "76d8a81", "e7340ee"):
    led = subprocess.run(["git", "-C", str(repo), "show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout
    r32 = [l for l in led.replace("\r\n", "\n").split("\n") if l.startswith("| Lượt có tiến triển từ lần rà 32 gần nhất |")]
    out.append(f"{commit}: {r32[0] if r32 else None}")
OUT.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("written", len(out))
