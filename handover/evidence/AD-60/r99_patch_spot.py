"""Run 99: corrections of the spot check itself after printing the facts behind its failures: the ledger writes dd/mm/yyyy while the
labels file holds an ISO date; the bullet AD-04 (not AD-05) follows the third ra-32 block; the second decision row sits above the first;
the journal table is above the review notes; the lessons at the records commit of run 90 are 139 (typed 137); the old floor row already
held one corrected reference of AD-58; the facts file has CRLF line endings, so bytes are compared with bytes.
Usage: r99_patch_spot.py <r99_spotcheck.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), n, old[:70])
    s = s.replace(old, new)


sub('AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]',
    'AT, STARTED, RELEASE, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["RELEASE"], LABELS["DAY"]\nVDAY = f"{DAY[8:10]}/{DAY[5:7]}/{DAY[0:4]}"  # the ledger writes dd/mm/yyyy')
sub("ngày {DAY}", "ngày {VDAY}", s.count("ngày {DAY}"))
sub("(lần kiểm gần nhất {DAY} lúc", "(lần kiểm gần nhất {VDAY} lúc")
sub('and L[i + 2].startswith("**M3 chốt lúc 01:00 ngày 13/12/2026")', 'and L[i + 2].startswith("- AD-04:")')
sub("rebuilt = A[:r] + A[r + 13:d + 2] + A[d + 4:t + 2] + A[t + 3:]", "rebuilt = A[:t + 2] + A[t + 3:r] + A[r + 13:d + 2] + A[d + 4:]")
sub('A[d + 2].startswith("| 14/12/2026 | Trang `#/influence` của `AD-60` dựng theo một bảng màn hình ↔ route ↔ vai lập trước cho 29 route của năm phần")',
    'A[d + 3].startswith("| 14/12/2026 | Trang `#/influence` của `AD-60` dựng theo một bảng màn hình ↔ route ↔ vai lập trước cho 29 route của năm phần")')
sub('A[d + 3].startswith("| 14/12/2026 | Lộ trình giữ thứ tự sau lần rà 32 lần thứ ba', 'A[d + 2].startswith("| 14/12/2026 | Lộ trình giữ thứ tự sau lần rà 32 lần thứ ba')
sub("(F[\"model_runs\"], F[\"next_review_run\"], F[\"next_r32\"], F[\"lessons\"]) == (40, 107, 131, [101, 137, 146])",
    "(F[\"model_runs\"], F[\"next_review_run\"], F[\"next_r32\"], F[\"lessons\"]) == (40, 107, 131, [101, 139, 146])")
sub('and san.count("phiếu AD-58, nay ở lưu trữ phần E") == 4 and san.count("phiếu AD-60 ở mục 8") == 5',
    'and san.count("phiếu AD-58, nay ở lưu trữ phần E") == osan.count("phiếu AD-58, nay ở lưu trữ phần E") + 4 == 5 and san.count("phiếu AD-60 ở mục 8") == 5')
sub('facts.encode("utf-8") == (EVIDENCE / "review-facts-98.txt").read_bytes()',
    '(W / "tmp" / "r98-review-facts.txt").read_bytes() == (EVIDENCE / "review-facts-98.txt").read_bytes()')
p.write_text(s, encoding="utf-8")
print("spot check patched; ISO dates left:", s.count("ngày {DAY}"), "| Vietnamese dates:", s.count("ngày {VDAY}"))
