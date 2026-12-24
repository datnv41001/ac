# r121m_patch2.py — run 121, main session, patch 2 of the records tools (applied once, marker file).
# Field 11 of the sheet grew 501 characters in rehearsal 3 (cap of review 12: 500 for the whole run).
# The note named the killed count twice ("17 trong 17 đột biến ... đo trên lab ...: 17 bị bắt"); the second
# naming is replaced by the verb of the first clause. No number changes; the spot check does not read
# the removed words in this row (its "bị bắt" literals stand in «Lượt trước», the journal row and the
# rehearsal sentence).
import pathlib, sys

T = pathlib.Path(__file__).resolve().parent
MARK = T / "r121m-patch2.done"
TARGET = T / "r121.py"
OLD = ("FIELD11_REC = (f\"Lượt {RUN}: {KILLED} trong {TOTALM} đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai "
       "({', '.join(FUNCS_OF)}) đo trên lab bằng `q121_mutate.py` \"\n"
       "                   f\"(đổi trong bộ nhớ): {KILLED} bị bắt, {GREEN} phép đối chứng không đổi gì thì xanh; SQLite "
       "{SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; \"")
NEW = ("FIELD11_REC = (f\"Lượt {RUN}: {KILLED} trong {TOTALM} đột biến nhánh `except` và nhánh từ chối của các hàm của phần hai "
       "({', '.join(FUNCS_OF)}) bị bắt trên lab bởi `q121_mutate.py` \"\n"
       "                   f\"(đổi trong bộ nhớ), {GREEN} phép đối chứng không đổi gì thì xanh; SQLite "
       "{SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; \"")

if MARK.exists():
    print("marker present: nothing done")
    sys.exit(0)
raw = TARGET.read_bytes()
crlf = raw.count(b"\r\n")
print("CRLF lines", crlf, "| LF-only lines", raw.count(b"\n") - crlf)
eol = "\r\n" if crlf and crlf == raw.count(b"\n") else "\n"
text = raw.decode("utf-8")
old, new = OLD.replace("\n", eol), NEW.replace("\n", eol)
n = text.count(old)
assert n == 2, n  # the finished branch and the running branch
text = text.replace(old, new)
TARGET.write_bytes(text.encode("utf-8"))
MARK.write_text("patch 2 applied: field 11 note (two branches), anchor count 2\n", encoding="utf-8")
print("patch 2 applied: field 11 note of both branches; anchor count", n, "| EOL", repr(eol))
