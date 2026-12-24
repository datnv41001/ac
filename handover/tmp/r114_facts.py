"""Run 114: collect by command what the closing script needs. (1) the facts file of run 113 (keys and short values); (2) the keys of the
facts files of the earlier runs of AD-60; (3) names a reader of AD-59 would start from; (4) the checkpoint from «(4) quy tắc» to
«Bắt đầu bằng:»; (5) every place of the ledger that calls AD-60 open or in progress.
usage: r114_facts.py <repo> <W> <out>"""
import json
import subprocess
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
L = []


def short(value, depth=0):
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {short(v, depth + 1)}" for k, v in list(value.items())[:14]) + (", …" if len(value) > 14 else "") + "}"
    if isinstance(value, list):
        return f"[{len(value)}: " + ", ".join(short(v, depth + 1) for v in value[:4]) + (", …" if len(value) > 4 else "") + "]"
    text = repr(value)
    return text if len(text) <= 90 else text[:87] + "…"


L.append("##### (1) closing-facts-113.json")
F113 = json.loads((W / "evidence" / "AD-60" / "closing-facts-113.json").read_text(encoding="utf-8"))
for key, value in F113.items():
    L.append(f"{key} = {short(value)}")
L.append("##### (2) facts files of the earlier runs of AD-60: keys")
for path in sorted((W / "evidence" / "AD-60").glob("closing-facts-*.json"), key=lambda p: int(p.stem.split("-")[-1])):
    doc = json.loads(path.read_text(encoding="utf-8"))
    L.append(f"{path.name}: keys {sorted(doc)}")
L.append("##### (3) names for AD-59 (SAA-05)")
for pattern in ("app/billing*.py", "app/static/billing*", "tests/*billing*", "tests/*payment*", "tests/browser_billing*", "docs/*BILL*", "docs/*PAY*", "docs/*SAA*", "docs/PRODUCT_SPEC_V1.md", "migrations/billing*"):
    L.append(f"{pattern}: {sorted(p.name for p in repo.glob(pattern))}")
led = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
spec = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/PRODUCT_SPEC_V1.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
L.append(f"PRODUCT_SPEC_V1.md lines naming SAA-05: {[n + 1 for n, line in enumerate(spec) if 'SAA-05' in line][:12]} | headings: {[line[:70] for line in spec if 'SAA-05' in line and line.startswith('#')][:4]}")
L.append("##### (4) checkpoint from «(4) quy tắc» to «Khâu chốt: tệp của hạng mục»")
cp = next(line for line in led if line.startswith("**Checkpoint cho lượt kế"))
i, j = cp.find(" (4) quy tắc"), cp.find("Khâu chốt: tệp của hạng mục")
assert 0 < i < j, (i, j)
L.append(f"checkpoint len {len(cp)} | (4) at {i} | Khâu chốt at {j} | after Khâu chốt: {len(cp) - j} chars")
L.append(cp[i:j])
L.append("##### (4b) checkpoint after «Khâu chốt» (first 1500 chars)")
L.append(cp[j:j + 1500])
L.append("##### (5) places calling AD-60 open or in progress (line prefix, then each context)")
WHOLE = ("| Hạng mục đang làm |", "| Lượt trước |")
for n, line in enumerate(led):
    if not line.strip() or line.startswith(WHOLE) or line.startswith("### AD-60 · ") or (232 <= n + 1 <= 256 and line.startswith("| ")):
        continue
    for needle in ("IN_PROGRESS", "đang làm", "còn đóng", "chưa đóng", "đang đóng", "chưa chạy lại"):
        start = 0
        while True:
            k = line.find(needle, start)
            if k < 0:
                break
            L.append(f"line {n + 1} [{line[:30]}] {needle}: …{line[max(0, k - 110):k + len(needle) + 130]}…")
            start = k + len(needle)
out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
print(len(L), "lines written")
