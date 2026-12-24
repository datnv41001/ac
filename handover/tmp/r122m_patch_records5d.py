# r122m_patch_records5d.py — run 122 (main session): the lab-row check of the spot check reads the row from the (possibly seeded)
# text `led_lines`, not the row captured before the seeds were planted (seed 9 could not go red: rehearsal 13).
# Idempotent. Usage: r122m_patch_records5d.py
import pathlib

T = pathlib.Path(__file__).resolve().parent
p = T / "r122_spotcheck.py"
text = p.read_text(encoding="utf-8")
start_marker = 'check("the lab row of the ledger names level 4'
end_marker = 'check("section 11 gains the two risk rows of this run'
if "patch 5d: read from the seeded text" in text:
    print("patch 5d: already applied")
else:
    i, j = text.index(start_marker), text.index(end_marker)
    block = text[i:j]
    assert block.count(" in LAB_LINE") == 6, block.count(" in LAB_LINE")
    block = block.replace(" in LAB_LINE", ' in row(led_lines, "| Lab |")')  # patch 5d: read from the seeded text
    block = block.replace('LB_, ST_ = facts["lab"], facts["stop"]\n', "")
    text = text[:i] + block + text[j:]
    compile(text, "r122_spotcheck.py", "exec")
    p.write_text(text, encoding="utf-8", newline="\n")
    print("patch 5d applied to r122_spotcheck.py:", text.count(' in row(led_lines, "| Lab |")'), "conditions read the seeded row")
