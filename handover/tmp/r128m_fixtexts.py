"""Run 128 (main session), 04:53, after reading the whole rehearsal preview (attempt 36, journeys red as in run 113): three fixes of
the texts, as EXACT replacements with asserted counts:
 (1) row «Kiểm thử»: the swap dropped the older chain of the previous measurements (the 01:08 measurement of 13/12 and the final
     period) — the whole chain after «; lần trước: » is now carried verbatim behind «trước đó: »;
 (2) the journal row carried the reader's sentence bare («… công cụ Ứng dụng báo lịch …»): it gets its lead-in and its period;
     the reader's tokens are grouped with spaces like the character count;
 (3) the «Đo lại ở lượt 128» sentences (row «Sàn test» and the AD-38 row of section 11) name the passed/skipped/failed journeys
     like the run-113 sentence does.
Usage: r128m_fixtexts.py <tmp dir>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
p = T / "r128.py"
raw = p.read_bytes().decode("utf-8")
eol = "\r\n" if "\r\n" in raw else "\n"
text = raw.replace("\r\n", "\n")
PAIRS = [
    # (2) the reader's tokens grouped like the character count
    ("READ_TEXT = f\"đọc đủ {READ['read_lines']} dòng của sổ ở `{PREV}`, {READ_CH} ký tự; {READ['reader_tokens']} token, ",
     "READ_TK = f\"{READ['reader_tokens']:,}\".replace(\",\", \" \")\n"
     "READ_TEXT = f\"đọc đủ {READ['read_lines']} dòng của sổ ở `{PREV}`, {READ_CH} ký tự; {READ_TK} token, ", 1),
    # (2) the journal row: lead-in and period around the reader's sentence
    ("Bộ mặc định không chạy lại (cây mã bằng cây của sàn `{FLOOR_TREE}`). {READ_TEXT} \"",
     "Bộ mặc định không chạy lại (cây mã bằng cây của sàn `{FLOOR_TREE}`). Bản đọc trọn sổ của lượt {RUN} chạy trước khi lấy khóa ({READ_TEXT}). \"", 1),
    # (1) «Kiểm thử»: carry the whole older chain
    ("     f\"lần trước: {PREV_LABEL} ({PP} đạt, {PF} lỗi thuộc AD-44, {PS} bỏ qua); trước đó: {OLD_LANTRUOC}\")",
     "     f\"lần trước: {PREV_LABEL} ({PP} đạt, {PF} lỗi thuộc AD-44, {PS} bỏ qua); trước đó: {_after}\")  # the whole older chain, verbatim, with its final period", 1),
    ("OLD_LANTRUOC = _after.split(\"; trước đó: \", 1)[0]  # the 14:29 segment, kept verbatim\n", "", 1),
    # (3) the journeys named with their counts, one sentence for both rows
    ("KT = \"| Kiểm thử |\"\nfor old, new in (\n",
     "KT = \"| Kiểm thử |\"\nJMEAS = (f\"{J['runnable_files']} tệp thu thập được {J['journey_collected']} phép thử ({L['jl_passed']} đạt, {L['jl_skipped']} bỏ qua, {jl_failed_text}) \"\n"
     "        f\"và {J['server_files']} tệp cần máy chủ đang chạy (`AMC_BROWSER_TEST_URL` lúc import)\")\ntrust_text(JMEAS)\nfor old, new in (\n", 1),
    ("nên chưa chạy. Đo lại ở lượt {RUN} trên nhánh lab: {J['browser_files']} tệp `tests/browser_*.py`, trong đó {J['runnable_files']} tệp thu thập được \"\n"
     "         f\"{J['journey_collected']} phép thử và {J['server_files']} tệp cần máy chủ đang chạy (`AMC_BROWSER_TEST_URL` lúc import); {L['jl_skipped']} phép thử bỏ qua trên nhánh lab.\")):",
     "nên chưa chạy. Đo lại ở lượt {RUN} trên nhánh lab: {J['browser_files']} tệp `tests/browser_*.py`, trong đó {JMEAS}.\")):", 1),
    ("Đo lại ở lượt {RUN}: {J['browser_files']} tệp `tests/browser_*.py`, trong đó {J['runnable_files']} tệp thu thập được {J['journey_collected']} phép thử và \"\n"
     "     f\"{J['server_files']} tệp cần máy chủ đang chạy (`AMC_BROWSER_TEST_URL` lúc import); {L['jl_skipped']} phép thử bỏ qua trên nhánh lab.\")",
     "Đo lại ở lượt {RUN}: {J['browser_files']} tệp `tests/browser_*.py`, trong đó {JMEAS}.\")", 1),
]
for old, new, count in PAIRS:
    assert text.count(old) == count, (old[:80], text.count(old), count)
    text = text.replace(old, new)
p.write_bytes(text.replace("\n", eol).encode("utf-8"))
print("r128.py:", len(PAIRS), "replacement(s) written")
