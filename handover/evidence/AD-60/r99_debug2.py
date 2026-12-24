"""Run 99, read-only: print the facts behind the three archive lines of the spot check that failed.
Usage: r99_debug2.py <repo> <W>"""
import json
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
F = json.loads((E / "closing-facts-99.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-99.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
AT, DAY = LABELS["AT"], LABELS["DAY"]
VDAY = f"{DAY[8:10]}/{DAY[5:7]}/{DAY[0:4]}"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
OA = git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\r\n", "\n").split("\n")
print("len A:", len(A), "len OA:", len(OA), "delta:", len(A) - len(OA), "| CR in committed blob:", git("show", "HEAD~1:docs/AMC-AUTO-DEV-ARCHIVE.md").count("\r"))
t = next(n for n, line in enumerate(A) if line.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
r = next(n for n, line in enumerate(A) if line.startswith("**Review quản trị"))
d = next(n for n, line in enumerate(A) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
print("t, r, d:", t, r, d, "| A[r+12]:", repr(A[r + 12]), "| A[r+13]:", A[r + 13][:90])
print("A[r+13] startswith review 11:", A[r + 13].startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 11)"))
REVIEW = A[r:r + 12]
print("REVIEW[0]:", REVIEW[0][:200])
print("REVIEW[1] start:", REVIEW[1][:150])
print("numbered:", [line[:3] for line in REVIEW[2:]])
FL, W8 = F["floors"], F["windows"]["w8"]
print("p2 time:", f"Bảy lượt trước lượt này giữ khóa {W8['total']} phút (7,2 giờ): trung bình {W8['mean']}" in REVIEW[3], "| 156/20:", "156 phút cho tám lượt (review lần thứ 11), trung bình 20" in REVIEW[3])
print("p1 floor:", f"từ {FL['rec8'][1]} phép thử thu thập ({FL['rec8'][2]} đạt, {FL['rec8'][3]} bỏ qua) ở commit ghi sổ của lượt 90 lên {FL['now'][1]}" in REVIEW[2],
      "| grow:", f"thêm {FL['grow8'][0]} đạt và {FL['grow8'][1]} bỏ qua" in REVIEW[2], "| FL:", FL)
print("p3 run 97:", "lượt 97 thiếu một route đọc một kết quả cho tới khi phép thử hành trình bắt" in REVIEW[4], "| 26 đột biến:", "26 đột biến" in "\n".join(REVIEW),
      "| p10 next:", f"lần thứ 13 mở ở đầu lượt 107, lần rà 32 lần thứ tư ở đầu lượt 131" in REVIEW[11])
rebuilt = A[:t + 2] + A[t + 3:r] + A[r + 13:d + 2] + A[d + 4:]
print("rebuilt == OA:", rebuilt == OA, "| len rebuilt:", len(rebuilt))
if rebuilt != OA:
    at = next((n for n, (a, b) in enumerate(zip(rebuilt, OA)) if a != b), min(len(rebuilt), len(OA)))
    print("   first difference at", at, "| rebuilt:", repr(rebuilt[at][:160]) if at < len(rebuilt) else None, "| OA:", repr(OA[at][:160]) if at < len(OA) else None)
for n in (d, d + 1, d + 2, d + 3, d + 4, d + 5):
    print(f"   A[{n}]:", A[n][:150])
od = next(n for n, line in enumerate(OA) if line.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
print("   OA[od+2]:", OA[od + 2][:150])
print("A[d+2] cells:", A[d + 2].count(" | "), "| A[d+3] cells:", A[d + 3].count(" | "), "| 7 hạng mục:", "đóng 7 hạng mục ở mức L3 trong lab" in A[d + 2], "| in A[d+3]:", "đóng 7 hạng mục ở mức L3 trong lab" in A[d + 3])
