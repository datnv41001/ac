"""Run 117 (under the lock): three rows named the RECORDS write time as the time of the sheet amendment; the sheet was amended and
committed before the code (5f73371 at 01:30:20, the item commit at 01:31:41). The three places now read the time of the sheet commit
from Git. Usage: r117_patch5.py <path of tmp/r117.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
eol = "\r\n" if "\r\n" in text else "\n"
text = text.replace("\r\n", "\n")


def swap(old, new, count=1):
    global text
    found = text.count(old)
    assert found == count, (found, count, old[:80])
    text = text.replace(old, new)


swap("SHEET, CODE = SHEET_COMMIT[:7], CODEFULL[:7]\n",
     "SHEET, CODE = SHEET_COMMIT[:7], CODEFULL[:7]\n"
     "# the sheet was amended and committed BEFORE the code: its rows name the time of that commit, not the time of this write\n"
     "SHEET_STAMP = git(repo, \"show\", \"-s\", \"--format=%ci\", SHEET_COMMIT).strip()\n"
     "SHEET_AT = c.fact(sheet_at=SHEET_STAMP[11:16])[\"sheet_at\"]\n"
     "SHEET_DAY = datetime.strptime(SHEET_STAMP[8:10] + \"/\" + SHEET_STAMP[5:7] + \"/\" + SHEET_STAMP[0:4], \"%d/%m/%Y\").strftime(\"%d/%m/%Y\")\n"
     "assert git(repo, \"show\", \"-s\", \"--format=%ct\", SHEET_COMMIT) < git(repo, \"show\", \"-s\", \"--format=%ct\", CODEFULL), \"the sheet commit must be older than the item commit\"\n")
swap("Phiếu được bổ sung trước mã ({AT} ngày {WDAY}): trường 8 có trang phần một", "Phiếu được bổ sung trước mã ({SHEET_AT} ngày {SHEET_DAY}): trường 8 có trang phần một")
swap("trường 8, trường 11 ở lượt {AT} ngày {WDAY} (trang phần một)", "trường 8, trường 11 ở lượt {SHEET_AT} ngày {SHEET_DAY} (trang phần một)")
swap("bổ sung trang phần một ở lượt {AT} ngày {WDAY}", "bổ sung trang phần một ở lượt {SHEET_AT} ngày {SHEET_DAY}")
compile(text, str(path), "exec")
path.write_bytes(text.replace("\n", eol).encode("utf-8"))
print("r117.py patched: the sheet time is read from the sheet commit; compiles")
