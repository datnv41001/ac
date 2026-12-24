"""Run 116: prove the two additions to the closing library (cell count of an inserted archive row; the schedule check of «Lịch»)
on both sides: the committed state of run 115 must give no schedule problem and accept a six-cell row; each deliberate fault must
be reported. Works in memory only (Closing in dry mode writes nothing).
Usage: r116_libcheck.py <repo at 462654e> <W>"""
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
import run_close  # noqa: E402
from run_close import Closing, words_to_number  # noqa: E402

out, red = [], 0


def check(name, ok):
    global red
    out.append(f"{'RED ' if not ok else 'ok  '}{name}")
    red += not ok


NUMBERS = {"không": 0, "mười": 10, "mười lăm": 15, "hai mươi": 20, "hai mươi mốt": 21, "hai mươi bảy": 27, "một trăm": 100, "một trăm lẻ năm": 105, "một trăm lăm": 105,
           "một trăm mười ba": 113, "một trăm mười lăm": 115, "một trăm hai mươi ba": 123, "hai trăm linh chín": 209}
check(f"words_to_number on {len(NUMBERS)} forms", all(words_to_number(k) == v for k, v in NUMBERS.items()) and words_to_number("một trăm xyz") is None)
c = Closing(repo, W, True, "r116lib")
check("committed state after run 115: no schedule problem", c._schedule_problems() == [])
ROW = "| 2026-12-15, 23:14 đến 23:15 | AD-59 | x | y | z | w |"
c.journal(ROW)
check("a six-cell journal row is accepted and sits on top", c.arows[c._table("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |", lambda s: s == "|---|---|---|---|---|---|") + 2] == ROW)
BAD = "| 2026-12-15, 23:14 đến 23:15 | AD-59 | x | y | z |"
for name, bad in (("a five-cell journal row is refused", BAD), ("a five-cell journal row with a trailing space is refused", BAD + " ")):
    try:
        c.journal(bad)
        check(name, False)
    except AssertionError as error:
        check(name, "6 columns" in str(error))
try:
    c.decision("| 15/12/2026 | a | b | c | d |")
    check("a five-cell decision row is refused", False)
except AssertionError:
    check("a five-cell decision row is refused", True)
c.measure("| a | b |")
check("a two-cell measurement row is accepted", c.arows[c._table("| Bộ test | Kết quả |", lambda s: s.startswith("|---")) + 2] == "| a | b |")


def with_lich(old, new):
    d = Closing(repo, W, True, "r116lib")
    i = d._line("| Lịch |")
    assert d.rows[i].count(old) == 1, (old, d.rows[i].count(old))
    d.rows[i] = d.rows[i].replace(old, new)
    return d._schedule_problems()


check("fault: next review at 122 is reported", any("opens the next review at run 122" in p for p in with_lich("lần thứ 15 mở ở đầu lượt 123 ", "lần thứ 15 mở ở đầu lượt 122 ")))
check("fault: totals in words off by one are reported", any("totals in words" in p for p in with_lich("Một trăm mười lăm lượt định kỳ có khóa", "Một trăm mười bốn lượt định kỳ có khóa")))
check("fault: the two latest runs off by one are reported", any("two latest" in p for p in with_lich("ở đầu lượt 114 và lượt 115 (lượt 115 mở lúc 23:14, 52 phút sau khi lượt 114 nhả khóa", "ở đầu lượt 113 và lượt 115 (lượt 115 mở lúc 23:14, 52 phút sau khi lượt 113 nhả khóa")))
check("fault: the note of the review counter naming another time is reported", any("note of the review counter" in p for p in with_lich("review 8 gần nhất ở đầu lượt 23:15 ngày", "review 8 gần nhất ở đầu lượt 23:14 ngày")))
out.append(f"RESULT: library check {len(out) - red} ok, {red} red")
print("\n".join(out))
sys.exit(1 if red else 0)
