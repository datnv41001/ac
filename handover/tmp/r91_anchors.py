"""Run 91, read-only: print the anchors r91.py will swap, from the real files (never from a summary).
Usage: r91_anchors.py <repo> <W> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
R = []


def rows(name):
    return (repo / "docs" / name).read_text(encoding="utf-8").split("\n")


ledger, archive = rows("AMC-AUTO-DEV-LEDGER.md"), rows("AMC-AUTO-DEV-ARCHIVE.md")
R.append(f"ledger lines {len(ledger)}; archive lines {len(archive)}")


def line_of(lines, prefix):
    hits = [i for i, row in enumerate(lines) if row.startswith(prefix)]
    R.append(f"[{len(hits)} hit(s)] {prefix}")
    return lines[hits[0]]


# --- the sheet
h = next(i for i, row in enumerate(ledger) if row.startswith("### AD-57 · "))
e = next(i for i in range(h + 1, len(ledger)) if ledger[i].startswith(("### ", "## ")))
sheet = ledger[h:e]
while sheet and sheet[-1] == "":
    sheet.pop()
R.append(f"sheet lines {h}..{e}: kept {len(sheet)}; [6] = {sheet[6]!r}; last = {sheet[-1][:50]!r}; before-blank={ledger[h - 1] == ''}; end-blank={ledger[e - 1] == ''}; next={ledger[e][:40]!r}")
for row in sheet:
    m = re.match(r"^\| (\d+)\. ([^|]+)\|", row)
    if m:
        R.append(f"  field {m.group(1)} ({m.group(2).strip()}): {len(row)} chars; head: {row[:150]}")
R.append("F15 tail: " + sheet[-1][-330:])
R.append("F11 tail: " + next(r for r in sheet if r.startswith("| 11. "))[-330:])
R.append("F10 tail: " + next(r for r in sheet if r.startswith("| 10. "))[-260:])
R.append("F05: " + next(r for r in sheet if r.startswith("| 5. ")))
R.append("F06: " + next(r for r in sheet if r.startswith("| 6. ")))
R.append("F14 tail: " + next(r for r in sheet if r.startswith("| 14. "))[-200:])

# --- archive part E tail
f_idx = next(n for n, line in enumerate(archive) if line.startswith("## F. Kiểm chứng lịch tự động"))
R.append(f"archive F at {f_idx}; [F-1] blank={archive[f_idx - 1] == ''}; [F-2] head={archive[f_idx - 2][:80]!r}; AD-57 heading in archive={[n for n, l in enumerate(archive) if l.startswith('### AD-57 ')]}")
heads = [(n, l[:70]) for n, l in enumerate(archive) if l.startswith("## ")]
R.append("archive h2: " + " | ".join(f"{n}:{t}" for n, t in heads))
j_idx = next(n for n, l in enumerate(archive) if l.startswith("## ") and "A." in l[:8])
R.append("first rows of part A: " + " || ".join(l[:130] for l in archive[j_idx:j_idx + 5] if l.strip()))
d_idx = next(n for n, l in enumerate(archive) if l.startswith("## D."))
R.append("first rows of part D: " + " || ".join(l[:110] for l in archive[d_idx:d_idx + 6] if l.strip()))
b_idx = next(n for n, l in enumerate(archive) if l.startswith("## B."))
last_b = max(n for n in range(b_idx, len(archive)) if archive[n].startswith("| 14/12/2026 |"))
R.append(f"last decision row of part B at {last_b}: {archive[last_b][:200]}")

# --- ledger rows to swap
R.append("S7: " + line_of(ledger, "| AD-57 |"))
R.append("ITEMS: " + line_of(ledger, "| Hạng mục của vòng tự động |"))
m3 = line_of(ledger, "**M3 chốt lúc 01:00 ngày")
R.append("M3 tail: " + m3[-260:])
gd = line_of(ledger, "| Giai đoạn |")
R.append("GIAI DOAN tail: " + gd[-420:])
R.append("LICH: " + line_of(ledger, "| Lịch |"))
R.append("LUOT TRUOC: " + line_of(ledger, "| Lượt trước |"))
R.append("DANG LAM: " + line_of(ledger, "| Hạng mục đang làm |"))
vk = line_of(ledger, "| Việc kế |")
R.append("VIEC KE len " + str(len(vk)))
R.append("VK tail: " + vk[-620:])
R.append("VK models: " + " || ".join(m.group(0) for m in re.finditer(r"`\$W/tmp/r\d+[a-z_]*\.py` cho [^,`]+, ", vk))[:900])
R.append("SAN: " + line_of(ledger, "| Sàn test |")[:420])
kt = line_of(ledger, "| Kiểm thử |")
R.append("KIEM THU head: " + kt[:420])
kn = line_of(ledger, "| Kế tiếp |")
R.append("KE TIEP len " + str(len(kn)) + " tail: " + kn.rstrip()[-330:])
cp = line_of(ledger, "**Checkpoint cho lượt kế")
R.append(f"CHECKPOINT len {len(cp)}; has 'Việc ưu tiên:'={cp.count('Việc ưu tiên:')}; has 'Khâu chốt: tệp của hạng mục'={cp.count('Khâu chốt: tệp của hạng mục')}")
rest = cp[cp.index("Khâu chốt: tệp của hạng mục"):]
R.append("CP REST head: " + rest[:200])
R.append("CP sched: " + " || ".join(re.findall(r"Lịch: [^•]+?không tự tạo lịch mới\.", cp))[:700])
R.append("CP models in REST: " + " || ".join(m.group(0) for m in re.finditer(r"`\$W/tmp/r(?:90|82|86)[a-z_]*\.py` cho [^,`]+", cp))[:600])
s11 = [r for r in ledger if r.startswith("| SAA-09 ở sandbox (AD-06)")]
R.append(f"S11 rows {len(s11)}: cell3 = {[r.split('|')[3].strip() for r in s11]}")
for label in ("| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |", "| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng |", "| Lượt BUSY hoặc BLOCKED: không có khóa |",
              "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lab |", "| Milestone |", "| Fingerprint runtime |"):
    row = line_of(ledger, label)
    R.append(f"{label} -> {row[len(label):][:330]}")
# --- git and logs
log = subprocess.run(["git", "-C", str(repo), "log", "--format=%h", "-S", "### AD-57 · ", "--", "docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True).stdout.split()
R.append(f"opened commits {log}")
for name in ("AD-57e-prelock.log", "AD-57e-lock.txt", "AD-57e-model-before.txt", "AD-57d-release.log", "run-tally.log", "run-tally.folded"):
    p = W / "logs" / name
    text = p.read_text(encoding="utf-8", errors="replace") if p.exists() else "<missing>"
    if name.endswith("lock.txt"):
        text = re.sub(r"(token=)[A-Za-z0-9_.-]+", r"\1<masked>", text)
    R.append(f"log {name}: lines={len(text.strip().splitlines())} | " + " || ".join(l[:160] for l in text.strip().splitlines()[-3:]))
out.write_text("\n".join(R) + "\n", encoding="utf-8")
print(len(R), "anchor lines")
