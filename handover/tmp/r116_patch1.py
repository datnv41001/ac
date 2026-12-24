"""Run 116, reviewer's patch of the records script r116.py and of its message script r116_messages.py (applied after the records
agent finished): (1) the lab read-back of the migrate (row security forced on the three new tables, the four SECURITY DEFINER
functions, the versions of the billing line) becomes a fact and a clause of the measurement row; (2) the usage of the three
agents (reader, code, records) and the lines the reader read become facts and a sentence of «Lượt trước»; (3) the three repairs of
r116_fixes.py (dedupe of the checkpoint, the stale M3 sentence of section 9, the erratum row for review 14) are called after the
checkpoint is composed; (4) the message of the records commit names the repairs and the agents. Every anchor must occur once.
Usage: r116_patch1.py <W>"""
import sys
from pathlib import Path

T = Path(sys.argv[1]) / "tmp"


def patch(name, pairs):
    path = T / name
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        assert text.count(old) == 1, (name, text.count(old), old[:80])
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: {len(pairs)} edits applied")


patch("r116.py", [
    ('FUNCS_PG = sum(1 for line in SQL.split("\\n") if line.startswith("CREATE FUNCTION"))',
     'FUNCS_PG = sum(1 for line in SQL.split("\\n") if line.startswith("CREATE FUNCTION"))\n'
     'DEFINERS = sum(1 for line in SQL.split("\\n") if "SECURITY DEFINER" in line)'),
    ('assert TABLES == 3 and RLS == 3, (TABLES, RLS)',
     'assert TABLES == 3 and RLS == 3 and DEFINERS == 4, (TABLES, RLS, DEFINERS)'),
    ('c.fact(sqlite_seconds=SV["seconds"].replace(".", ","), lab_seconds=LV["seconds"].replace(".", ","))',
     'c.fact(sqlite_seconds=SV["seconds"].replace(".", ","), lab_seconds=LV["seconds"].replace(".", ","))\n'
     '# --- the read-back of the lab after the migrate: metadata only, by r116_labversions.py (the SQLite arm can show none of it) ------\n'
     'RB = c.log(f"{PREFIX}-lab-versions.log")\n'
     'RB_FORCED = sum(1 for line in RB.split("\\n") if "row security enabled True, forced True" in line)\n'
     'RB_DEF = sum(1 for line in RB.split("\\n") if "security definer True" in line)\n'
     'assert RB_FORCED == TABLES and RB_DEF == DEFINERS and "billing versions: [(1,), (2,)]" in RB, (RB_FORCED, RB_DEF, RB[-300:])\n'
     'c.fact(rb_forced=RB_FORCED, rb_definer=RB_DEF)'),
    ("f\"SQLite: {SV['passed']} đạt, {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; fingerprint runtime `{FP}` ghi lúc {APPEND} trước khi migrate lab |\")",
     "f\"SQLite: {SV['passed']} đạt, {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s); PostgreSQL lab (`AMC_TEST_PG=1`, env nạp trong subshell): {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; fingerprint runtime `{FP}` ghi lúc {APPEND} trước khi migrate lab; lab đọc lại sau migrate (chỉ siêu dữ liệu): ba bảng mới bật và ép chính sách dòng, bốn hàm `SECURITY DEFINER`, phiên bản dòng thanh toán `[1, 2]` |\")"),
    ('c.replace("| Lượt trước |", (\n    f"| Lượt trước | Lượt định kỳ {LOCKDAY}',
     '# --- the three agents of this run (their usage files are copied by the main session the moment each one finishes) ---------------------\n'
     'def agent(name):\n'
     '    meta = json.loads((W / "tmp" / name).read_text(encoding="utf-8"))\n'
     '    assert meta["status"] == "completed", (name, meta["status"])\n'
     '    return meta\n'
     '\n'
     '\n'
     'READER, CODER, RECORDER = agent("r116-agent-meta.json"), agent("r116-code-agent-meta.json"), agent("r116-records-agent-meta.json")\n'
     'AG = c.fact(read_lines=len((W / "tmp" / "r116-ledger-w.txt").read_text(encoding="utf-8").splitlines()), reader=READER["totalTokens"], reader_tools=READER["totalToolUseCount"],\n'
     '             coder=CODER["totalTokens"], coder_tools=CODER["totalToolUseCount"], recorder=RECORDER["totalTokens"], recorder_tools=RECORDER["totalToolUseCount"], review_longest=78)\n'
     'assert AG["read_lines"] == 501, AG["read_lines"]\n'
     'AGENTS_TEXT = (f"Sổ đọc trọn bởi một tác tử chỉ đọc ({AG[\'read_lines\']} dòng bọc; {AG[\'reader\']} token và {AG[\'reader_tools\']} lần dùng công cụ); "\n'
     '                f"mã phần một và script ghi sổ do hai tác tử viết trên bản sao chứa không phải repo thật ({AG[\'coder\']} token và {AG[\'coder_tools\']} lần dùng công cụ cho mã; "\n'
     '                f"{AG[\'recorder\']} token và {AG[\'recorder_tools\']} lần dùng công cụ cho script ghi sổ), phiên chính đọc diff, yêu cầu sáu sửa đổi ở migration và route rồi mới chép vào repo thật. "\n'
     '                f"Sáu nhận xét của bản đọc kiểm bằng lệnh: ba đúng và sửa ở lượt này (các câu đứng hai lần trong khối checkpoint, một câu cũ của mục 9 về M3, câu «dài nhất 78 (lượt 109)» của review 14 "\n'
     '                f"thiếu việc lượt 113 cùng giữ {AG[\'review_longest\']} phút: dòng đính chính ở lưu trữ); ba đã biết hoặc thuộc kết quả đã khóa nên không sửa (cách gọi «10 brief đóng băng» trong phiếu đã đóng của AD-34, "\n'
     '                f"AD-52 ghi `OPEN` trong khi chờ chủ dự án, dòng rủi ro của route gán việc ở mục 11). ")\n'
     'c.replace("| Lượt trước | (\n    f"| Lượt trước | Lượt định kỳ {LOCKDAY}'),
    ('+ f"Phiếu được bổ sung trước mã ({AT} ngày {DAY}): hai đường tỷ lệ thuế vào trường 8. Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |"))',
     '+ f"Phiếu được bổ sung trước mã ({AT} ngày {DAY}): hai đường tỷ lệ thuế vào trường 8. " + AGENTS_TEXT + f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt |"))'),
    ('(LISTEND, LISTEND + f" Lượt {RUN} bổ sung hai đường tỷ lệ thuế vào trường 8 của phiếu trước khi viết mã, và viết mã phần một ở `{CODE}`."),',
     '(LISTEND, LISTEND + f" Lượt {RUN} bổ sung hai đường tỷ lệ thuế vào trường 8 của phiếu trước khi viết mã, và viết mã phần một ở `{CODE}`. Lượt {RUN} cũng viết một lần các câu đứng hai lần trong khối checkpoint (bỏ số mồ côi của «Quy tắc giữ nguyên»), sửa câu «Sau M2: M3» của mục 9 theo hai dòng ngay dưới nó và ghi dòng đính chính review 8 lần thứ 14 (lượt 113 cùng giữ khóa 78 phút với lượt 109; xem đầu bảng nhật ký)."),'),
    ('FACTS = {"run": RUN, "at": AT, "day": DAY,',
     '# --- the three repairs the full read of the ledger asked for (tmp/r116-ledger-read.txt), after the checkpoint is composed -----------\n'
     'import r116_fixes  # noqa: E402  (from <W>/tmp: the copy of the workspace in a rehearsal)\n'
     '\n'
     'FIXES = r116_fixes.dedupe_checkpoint(c)\n'
     'r116_fixes.repair_m3(c)\n'
     'r116_fixes.erratum_review14(c, W / "evidence" / "AD-60" / "review14-facts.json", datetime.now().strftime("%Y-%m-%d"), AT)\n'
     'FACTS = {"run": RUN, "at": AT, "day": DAY, "fixes": FIXES, "agents": AG, "readback": {"forced": RB_FORCED, "definer": RB_DEF},'),
])
patch("r116_messages.py", [
    ('        f"Facts in $W/evidence/AD-59/closing-facts-116.json; logs $W/logs/AD-59b-* (the token-bearing files excluded).\\n"',
     '        f"Lab read-back after the migrate: {F[\'readback\'][\'forced\']} tables with row security forced, {F[\'readback\'][\'definer\']} SECURITY DEFINER functions. "\n'
     '        f"Repairs asked by the full read of the ledger: {F[\'fixes\'][\'dupes_removed\']} clauses that stood twice in the checkpoint written once, one stale sentence of section 9 repaired, "\n'
     '        f"one erratum row above the journal (review 14 named run 109 alone as the longest hold; run 113 tied it at 78 minutes). "\n'
     '        f"Agents on scratch copies (tokens, tool uses): reader {A[\'reader\']}/{A[\'reader_tools\']}, code {A[\'coder\']}/{A[\'coder_tools\']}, records {A[\'recorder\']}/{A[\'recorder_tools\']}; "\n'
     '        f"the main session reviewed every change by command before the real repository was touched. "\n'
     '        f"Facts in $W/evidence/AD-59/closing-facts-116.json; logs $W/logs/AD-59b-* (the token-bearing files excluded).\\n"'),
    ('I, C, T, FP = F["items"], F["counters_after"], F["tests"], F["fingerprint"]',
     'I, C, T, FP = F["items"], F["counters_after"], F["tests"], F["fingerprint"]\nA = F["agents"]'),
    ('F["gap"], FP["appended"], F["grown"]["10"], F["grown"]["11"], C[0],',
     'F["gap"], FP["appended"], F["grown"]["10"], F["grown"]["11"], F["fixes"]["dupes_removed"], A["reader"], A["coder"], A["recorder"], F["readback"]["forced"], F["readback"]["definer"], C[0],'),
])
print("patch applied")
