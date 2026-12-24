"""Probe (read-only) of the real repo at HEAD for the rows run 132 changes; run with PY -X utf8."""
import json, re, subprocess, sys
from pathlib import Path
W = Path(r"C:\Users\PC\Documents\Codex\2026-11-23\o\outputs\AMC-STRATEGY-PROVENANCE-01")
REPO = W / "main"
OUT = W / "tmp" / "r132-rec-probe"
def git(*a):
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, check=True, encoding="utf-8").stdout
head = git("rev-parse", "HEAD").strip()
print("HEAD", head)
led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
arc = git("show", "HEAD:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n")
matb = subprocess.run(["git", "-C", str(REPO), "show", "HEAD:docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"], capture_output=True, check=True).stdout; mat = matb.decode("utf-8")
(OUT / "ledger.txt").write_text(led, encoding="utf-8", newline="\n")
(OUT / "archive.txt").write_text(arc, encoding="utf-8", newline="\n")
(OUT / "matrix.txt").write_text(mat.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
print("ledger CRLF?", b"\r\n" in git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").encode()[:2000] if False else "see raw")
L = led.split("\n")
def row(prefix):
    f = [x for x in L if x.startswith(prefix)]
    print(f"{prefix!r}: {len(f)}")
    return f[0] if f else ""
miles = row("| Milestone |")
m = re.search(r"Review quản trị sau tám lượt có tiến triển: lần thứ 15[^.]*\(lưu trữ phần A\)\.", miles)
print("MS review list:", (m.group(0)[:400] + "...") if m else "REGEX MISS")
open(OUT / "milestone-review-list.txt", "w", encoding="utf-8", newline="\n").write(m.group(0) if m else "MISS")
vk = row("| Việc kế |")
m2 = re.search(r"Review quản trị lần thứ 15 viết ở đầu lượt 123[^;]*; lần rà 32 lần thứ ba ở đầu lượt 99, lần kế ở đầu lượt 132 \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt; sửa ở lượt 115\)\.", vk)
print("VK review clause:", "OK" if m2 else "MISS")
open(OUT / "viec-ke-review-clause.txt", "w", encoding="utf-8", newline="\n").write(m2.group(0) if m2 else "MISS")
cp = row("**Checkpoint cho lượt kế")
m3 = re.search(r"Lần review 8 kế \(lần thứ 16\) ở đầu lượt 132, lần rà 32 kế \(lần thứ tư\) ở đầu lượt 132 \(mỗi lượt thất bại hoặc không có khóa dời thêm một lượt\)\.", cp)
print("CP next-review sentence:", "OK" if m3 else "MISS")
open(OUT / "checkpoint-next.txt", "w", encoding="utf-8", newline="\n").write(m3.group(0) if m3 else "MISS")
# ra32 paragraphs in section 9
ra = [x for x in L if x.startswith("**Rà 32")]
print("ra32 blocks:", len(ra), [x[:40] for x in ra])
# matrix
ML = mat.replace("\r\n", "\n").split("\n")
sec = [i for i, x in enumerate(ML) if x.startswith("## Dòng thêm bởi AD-19")]
print("matrix section at", sec)
i0 = sec[0]
for x in ML[i0:i0+6]: print("  ", x[:150])
# last row of the section and what follows
j = i0 + 1
while j < len(ML) and not ML[j].startswith("## "):
    if ML[j].startswith("|"): last_row = j
    j += 1
print("last matrix row of section:", ML[last_row][:131])
print("after section:", ML[last_row+1:last_row+4])
raw = matb
print("matrix CRLF ok:", raw.count(b"\r\n") == raw.count(b"\n"))
print("matrix rows in section:", sum(1 for x in ML[i0+1:j] if x.startswith("| ")))
# logs
tally = (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines()
folded = (W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip()
print("tally lines", len(tally), "folded", folded, "delta", len(tally) - int(folded))
print("tally tail:", tally[-2:])
lock = (W / "logs" / "AD-61b-lock.txt").read_text(encoding="utf-8")
print("AD-61b-lock head:", [x for x in lock.splitlines() if not x.startswith("token")][:3])
rel = (W / "logs" / "AD-61b-release.log").read_text(encoding="utf-8")
print("AD-61b-release:", [x for x in rel.splitlines() if "nhả khóa" in x])
print("labels-131:", (W / "evidence" / "AD-61" / "labels-131.txt").read_text(encoding="utf-8"))
# tests clone state
TC = W / "tmp" / "r132-clone"
print("tests clone exists:", TC.exists())
for name in ("r132-doc-ready.txt", "r132-item-files.txt", "r132-matrix-row.txt", "r132-texts.json", "q132_mutate.py", "r132_review_facts.py", "r132_ra32_facts.py", "r132_verify.py"):
    p = W / "tmp" / name
    print(f"  tmp/{name}: {'yes' if p.exists() else 'no'}")
