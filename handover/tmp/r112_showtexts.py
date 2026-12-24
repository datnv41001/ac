"""Run 112: print the composed new texts of the status patch (the patch tool runs in its dry mode; nothing is written to the repository).
Usage: r112_showtexts.py <repo> <W> <out>"""
import contextlib
import io
import runpy
import sys
from pathlib import Path

repo, W, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
sys.argv = ["r112_patch_status.py", repo, W]
with contextlib.redirect_stdout(io.StringIO()):
    d = runpy.run_path(str(Path(__file__).with_name("r112_patch_status.py")))
lines = []
for name in ("NEW_HEAD", "NEW_LEFT", "NEW_LINKS", "NEW_ROW", "NEW_PR_LINKS", "NEW_PR_TEXT"):
    lines.append(f"##### {name} [{len(d[name])}]")
    lines.append(d[name])
lines.append(f"##### facts: KILLED {d['KILLED']} | FIRST_DRAFT {d['FIRST_DRAFT']} | LAB {d['LAB']} | audit calls {len(d['AUDIT_CALLS'])} | lab text: {d['lab']} | mut text: {d['mut']}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"written {out.name}")
