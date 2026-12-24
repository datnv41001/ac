"""Run 127 (main session, read-only): prints the anchors the records brief names, from the REAL ledger at HEAD of main and from the
inputs in tmp — so that the brief quotes the real spans and not a summary's memory. Prints heads/tails only, never cut -c."""
import json
import subprocess
import sys
from pathlib import Path

W = Path(sys.argv[1])
repo = W / "main"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n")


print("HEAD", git("rev-parse", "--short", "HEAD").strip(), "| dirty lines:", len(git("status", "--porcelain").splitlines()))
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lines = ledger.split("\n")
print("ledger lines", len(lines), "chars", len(ledger))


def at(n):
    return lines[n - 1]


def ends(text, label, head=0, tail=0):
    print(f"--- {label}: {len(text)} chars")
    if head:
        print("  HEAD:", text[:head])
    if tail:
        print("  TAIL:", text[-tail:])


ends(at(232), "L232 (sheet heading)", head=240)
for n, name in ((245, "field 6"), (247, "field 8"), (249, "field 10"), (250, "field 11"), (252, "field 13"), (253, "field 14"), (254, "field 15")):
    ends(at(n), f"L{n} {name}", head=90, tail=330)

f10 = at(249)
for needle in ("Tiến độ lượt 126 (01:04 ngày 18/12/2026, tài liệu ở `2d778ea`)", "Chưa làm: một lượt trang hiện ghi chú của quyết định, lượt đóng hạng mục."):
    print("field 10 has", repr(needle), needle in f10)
f15 = at(254)
print("field 15 has handover 126:", "Bàn giao từ lượt 126: lượt 127 là một lượt trang" in f15)
f11 = at(250)
print("field 11 has run-126 note marker:", "lượt 126" in f11, "| occurrences:", f11.count("lượt 126"))

for needle in ("Sàn test", "Mặc định (SQLite): chạy lại ở lượt 23:26 ngày 17/12/2026 trên cây sạch `13eddc9`", "Việc ưu tiên:",
               "Lượt 126 viết tài liệu", "Lượt trước", "Chỉ báo, chưa sửa (", "(câu chữ, số đếm). ", "Bản đọc vẫn báo, chưa sửa:",
               "lượt thứ năm liên tiếp", "Fingerprint runtime", "Bộ đầy đủ có PostgreSQL", "Hạng mục đang làm", "Việc kế", "Kế tiếp",
               "Một trăm hai mươi sáu", "Một trăm hai mươi tư"):
    hits = [i + 1 for i, line in enumerate(lines) if needle in line]
    print(f"needle {needle!r}: lines {hits[:12]}{' …' if len(hits) > 12 else ''} (total {len(hits)})")

for needle in ("Việc ưu tiên:", "Lượt 126 viết tài liệu"):
    for i, line in enumerate(lines):
        j = line.find(needle)
        if j >= 0 and (needle != "Việc ưu tiên:" or i > 60):
            print(f"--- L{i + 1} around {needle!r}:")
            print("  ", line[max(0, j - 60): j + 330].replace("\r", ""))
            break

for i, line in enumerate(lines):
    j = line.find("Mặc định (SQLite): chạy lại ở lượt 23:26 ngày 17/12/2026")
    if j >= 0:
        print(f"--- L{i + 1} floor head:", line[j: j + 300])
        break
for i, line in enumerate(lines):
    j = line.find("| Lượt trước |")
    if j >= 0:
        print(f"--- L{i + 1} Lượt trước row head:", line[j: j + 420])
        k = line.find("Chỉ báo, chưa sửa (")
        print("    Chỉ báo at offset", k, ":", line[k: k + 200] if k >= 0 else None)
        k2 = line.find("(câu chữ, số đếm). ")
        print("    end of the carried block at", k2, ":", line[k2 - 80: k2 + 260] if k2 >= 0 else None)
        k3 = line.find("Bản đọc vẫn báo, chưa sửa:")
        print("    Bản đọc at", k3, ":", line[k3: k3 + 420] if k3 >= 0 else None)
        print("    row ends:", line[-200:])
        break

texts = json.loads((W / "tmp" / "r127-texts.json").read_text(encoding="utf-8"))
print("--- r127-texts.json keys:", sorted(texts))
for key in sorted(texts):
    if key.startswith("_") or "note" in key.lower():
        print("   ", key, "=", str(texts[key])[:600])
page = json.loads((W / "tmp" / "r127-page" / "texts.json").read_text(encoding="utf-8"))
print("--- r127-page/texts.json keys:", sorted(page), {k: len(str(v)) for k, v in page.items()})
usage = json.loads((W / "tmp" / "r127m-usage-agents.json").read_text(encoding="utf-8"))
print("--- usage keys:", sorted(usage))
for role in sorted(usage):
    print("   ", role, json.dumps(usage[role], ensure_ascii=False)[:300])
read = (W / "tmp" / "agent-127-read.txt").read_text(encoding="utf-8", errors="replace")
print("--- reader report lines:")
for line in read.split("\n"):
    if any(s in line for s in ("LINES READ", "No owner request", "content chars", "chars excluding")):
        print("   ", line.strip()[:400])
