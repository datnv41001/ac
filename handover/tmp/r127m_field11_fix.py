"""Run 127 (main session): the ONE repair the records agent's report asks for before the lock — the note of field 11 (key field11_note of
tmp/r127-texts.json) drops the clause «; không đổi tệp Python nên không chạy lại nhóm phép thử phần ba» (the limit stays in the ledger
through the limits of the «Lượt trước» row: key luottruoc_limits), so that the WHOLE growth of field 11 in this run (the sheet's
amendment + the note) stays within the review-12 cap of 500 characters. Raw text replace (the file keeps its formatting); refuses any
other count; idempotent. Then MEASURES the filled note with the real-shaped values and prints the arithmetic of the cap.
Usage: r127m_field11_fix.py <W>"""
import json
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
path = W / "tmp" / "r127-texts.json"
data = path.read_bytes()
CLAUSE = "; không đổi tệp Python nên không chạy lại nhóm phép thử phần ba"
if data.count(CLAUSE.encode("utf-8")) == 0 and json.loads(data.decode("utf-8"))["field11_note"].endswith("(sàn giữ số)."):
    print("already shortened")
else:
    assert data.count(CLAUSE.encode("utf-8")) == 1, data.count(CLAUSE.encode("utf-8"))
    texts = json.loads(data.decode("utf-8"))
    note = texts["field11_note"]
    assert note.count(CLAUSE) == 1 and "không đổi tệp Python" not in texts["luottruoc_limits"].replace("không đổi tệp Python nên nhóm phép thử phần ba không chạy lại ở lượt này", "")
    path.write_bytes(data.replace(CLAUSE.encode("utf-8"), b""))
    print("clause removed: one occurrence; bytes", len(data), "->", len(path.read_bytes()))
texts = json.loads(path.read_bytes().decode("utf-8"))
note = texts["field11_note"]
print("field11_note now:", note)
# the growth of field 11 in the WHOLE run = the sheet's amendment (measured by the sheet tool on its commit) + this note filled
SHEET = json.loads((W / "tmp" / "r127-page" / "texts.json").read_text(encoding="utf-8"))["field11"]
sheet_growth = 1 + len(SHEET.replace("{SHEET_TIME}", "02:45 ngày 18/12/2026"))  # the separator + the amendment as the sheet tool appends it
filled = (note.replace("{RUN}", "127").replace("{JGREEN}", "5 đạt, 75,17 s").replace("{CODE}", "abcdef1")
          .replace("{FLOORTXT}", "1319 thu thập (798 đạt, 521 bỏ qua, 43 subtest)"))
assert "{" not in filled, filled
print(f"note filled with real-shaped values: {len(filled)} chars | sheet amendment (with a 20-char time): {sheet_growth} | whole run: {sheet_growth + len(filled)} of the cap 500")
print("the limit is still in the «Lượt trước» row:", "không đổi tệp Python nên nhóm phép thử phần ba không chạy lại ở lượt này" in texts["luottruoc_limits"])
