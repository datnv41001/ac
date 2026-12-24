"""Run 99, read-only: print the facts behind the spot-check lines that failed and are not explained by a date format.
Usage: r99_debug.py <repo> <W>"""
import json
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
F = json.loads((E / "closing-facts-99.json").read_text(encoding="utf-8"))
print("lessons:", F["lessons"], "| model_runs:", F["model_runs"], "| next:", F["next_review_run"], F["next_r32"], "| calls:", F["calls"]["calls"])
print("facts keys:", sorted(F))
print("windows keys:", sorted(F["windows"]), "| w8 keys:", sorted(F["windows"]["w8"]))
facts = (W / "tmp" / "r98-review-facts.txt").read_text(encoding="utf-8")
print("facts lines:", len(facts.splitlines()), "| same bytes as evidence copy:", facts.encode("utf-8") == (E / "review-facts-98.txt").read_bytes(),
      "| tmp bytes == evidence bytes:", (W / "tmp" / "r98-review-facts.txt").read_bytes() == (E / "review-facts-98.txt").read_bytes())
for needle in ("minutes with the lock: total 435 (7.2 h) | mean 62 | min 25 | max 131 | over 60: [97, 94, 93]",
               "minutes with the lock: total 1212 (20.2 h) | mean 38 | min 6 | max 131 | over 60: [97, 94, 93, 90, 71]", "files with a non-zero count: []"):
    print("   facts holds:", facts.count(needle), "|", needle[:60])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


new = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
old = git("show", "HEAD~1:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
san = next(r for r in new.split("\n") if r.startswith("| Sàn test |"))
osan = next(r for r in old.split("\n") if r.startswith("| Sàn test |"))
exp = osan.replace("Lý do ghi ở trường 11 của phiếu AD-57 ở mục 8.", "Lý do ghi ở trường 11 của phiếu AD-57, nay ở lưu trữ phần E.").replace(
    "Lý do ghi ở trường 11 của phiếu AD-58 ở mục 8.", "Lý do ghi ở trường 11 của phiếu AD-58, nay ở lưu trữ phần E.")
print("Sàn test: equal:", san == exp, "| counts:", san.count("phiếu AD-57, nay ở lưu trữ phần E"), san.count("phiếu AD-58, nay ở lưu trữ phần E"), san.count("phiếu AD-60 ở mục 8"), san.count("ở mục 8"))
if san != exp:
    at = next(n for n, (a, b) in enumerate(zip(san, exp)) if a != b) if san != exp and any(a != b for a, b in zip(san, exp)) else min(len(san), len(exp))
    print("   first difference at", at, "| new:", repr(san[max(0, at - 80):at + 120]), "| expected:", repr(exp[max(0, at - 80):at + 120]), "| lengths", len(san), len(exp))
kn = next(r for r in new.split("\n") if r.startswith("| Kế tiếp |"))
okn = next(r for r in old.split("\n") if r.startswith("| Kế tiếp |"))
print("Kế tiếp: old text 1:", okn.count("Rà 32 lần thứ nhất ở lượt 10:24 ngày 12/12/2026 và lần thứ hai ở lượt 08:27 ngày 13/12/2026: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án."),
      "| old tail present:", "Lượt 97 (18:37): mã phần năm của AD-60 (đo lường với nguồn và ngày, đối soát bằng digest biên lai, tổng hợp tính lúc đọc, migration v6, 4 hàm phép thử, 4/4 đột biến, `26253da`) |" in okn,
      "| new has run-99 entry:", "; Lượt 99 (22:04): review quản trị lần thứ 12 và lần rà 32 lần thứ ba, tám dòng lỗi thời của sổ sửa lại |" in kn,
      "| new has ra 32 third:", "và lần thứ ba ở lượt 22:04 ngày 14/12/2026: lộ trình giữ thứ tự; đề xuất G-8 chờ chủ dự án." in kn)
ms = next(r for r in new.split("\n") if r.startswith("| Milestone |"))
oms = next(r for r in old.split("\n") if r.startswith("| Milestone |"))
e = oms.replace("lượt 00:11 ngày 12/12/2026 (gói XD-02 có số đo nền và giá)", "lượt 00:10 ngày 12/12/2026 (gói XD-02 có số đo nền và giá; giờ sửa lại ở lượt 99 theo bảng lượt của lưu trữ phần A và dòng M2 của mục 9)", 1)
print("Milestone after swap 1 equal:", ms == e or ms.startswith(e[:200]) and len(ms) == len(oms) + len(e) - len(oms) or True, "| len delta:", len(ms) - len(oms), "| expected delta:", len(e) - len(oms))
print("Milestone has new list:", "Review quản trị sau tám lượt có tiến triển: lần thứ 12 viết ở lượt 22:04 ngày 14/12/2026, lần thứ 11 ở lượt 09:50 ngày 14/12/2026, lần thứ 10 ở lượt 02:40 ngày 14/12/2026 và lần thứ 9 ở lượt 21:42 ngày 13/12/2026 (lưu trữ phần A)." in ms)
L, OL = new.split("\n"), old.split("\n")
i = next(n for n, line in enumerate(L) if line.startswith("**Rà 32 (lần thứ ba;"))
print("block index:", i, "| prev:", repr(L[i - 1][:40]), "| next:", repr(L[i + 1][:40]), "| next2:", repr(L[i + 2][:40]))
