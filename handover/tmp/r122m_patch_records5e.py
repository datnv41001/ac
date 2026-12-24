# r122m_patch_records5e.py — run 122 (main session): r122_evidence.py has no variable LB (the label is written in full there):
# the scratch-arm copies of patch 5 used it (NameError in rehearsal 14). Idempotent.
# Usage: r122m_patch_records5e.py
import pathlib

T = pathlib.Path(__file__).resolve().parent
for name in ("r122_evidence.py", "r122m_patch_records5.py"):
    p = T / name
    text = p.read_text(encoding="utf-8")
    new = text.replace('REHDIR.glob(f"{LB}-scratch-*")', 'REHDIR.glob("AD-59h-scratch-*")')
    new = new.replace('path.name.replace(f"{LB}-scratch-", "")', 'path.name.replace("AD-59h-scratch-", "")')
    new = new.replace("path.name.replace(f'{LB}-scratch-', '')", "path.name.replace('AD-59h-scratch-', '')")
    if new != text:
        if name == "r122_evidence.py":
            compile(new, name, "exec")
        p.write_text(new, encoding="utf-8", newline="\n")
        print("patch 5e applied to", name)
    else:
        print("patch 5e: nothing to change in", name)
