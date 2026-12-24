# r122m_patch_records6.py — run 122 (main session): the schedule sentence of the checkpoint.
# The parenthetical «(sau chuỗi N lượt A..B báo tạm dừng)» of the old sentence describes the OLDER state (`active` again
# after the series); when the application's state changes twice in a row the new sentence left it dangling behind the
# MIDDLE state («`paused` ở đầu lượt 121 (sau chuỗi 15 lượt 74..88 báo tạm dừng)», found by reading the real preview under
# the lock). The new sentence keeps the older clause inside the parenthetical. Format preserved: the next run's CP_B regex
# still matches «trước đó `<status>` (ở đầu lượt N) (sau chuỗi».
# Idempotent (the text carries its own marker comment). Usage: r122m_patch_records6.py
import pathlib

T = pathlib.Path(__file__).resolve().parent
p = T / "r122.py"
text = p.read_text(encoding="utf-8")
if "patch 6:" in text:
    print("patch 6: already applied")
    raise SystemExit(0)

INSERT = r'''# patch 6: the parenthetical of the old sentence describes the OLDER state (`active` again after the series), so when the
# application's state changes twice in a row the new sentence keeps that clause inside the parenthetical.
LICHCP_TAIL = re.match(r" (\d+ lượt \d+\.\.\d+ báo tạm dừng\))", cp[CP_B.end():]) if CP_B else None
assert LICHCP_TAIL, cp[CP_B.end():CP_B.end() + 80]
'''
OLD_A = "LICHCP = CP_A.group(0)\n"
NEW_A = OLD_A + INSERT
OLD_B = ('              (f"Lịch: ứng dụng báo `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN}, trước đó `{PREV_STATUS}` {PAIR_BEFORE} (sau chuỗi" if CP_B else\n')
NEW_B = ('              (f"Lịch: ứng dụng báo `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN}, trước đó `{PREV_STATUS}` {PAIR_BEFORE} (sau chuỗi "\n'
         '               f"{LICHCP_TAIL.group(1)[:-1]}, rồi `{CP_B.group(4)}` {CP_B.group(5)})" if CP_B else\n')
OLD_C = ('               f"Lịch: ứng dụng báo `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN}, trước đó `{PREV_STATUS}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi"))\n')
NEW_C = (OLD_C +
         'LICHCP_OLD = LICHCP + (LICHCP_TAIL.group(0) if (CP_B and not SAME) else "")  # patch 6: the replaced span ends with the parenthetical\n')
OLD_D = "        (LICHCP, LICHCP_NEW),\n"
NEW_D = "        (LICHCP_OLD, LICHCP_NEW),\n"
for old in (OLD_A, OLD_B, OLD_C, OLD_D):
    assert text.count(old) == 1, (text.count(old), old[:80])
new = text.replace(OLD_A, NEW_A).replace(OLD_B, NEW_B).replace(OLD_C, NEW_C).replace(OLD_D, NEW_D)
assert "patch 6:" in new and new.count("patch 6:") == 2, new.count("patch 6:")
compile(new, "r122.py", "exec")
p.write_text(new, encoding="utf-8", newline="\n")
print("patch 6 applied to r122.py:", len(text), "->", len(new), "chars")
