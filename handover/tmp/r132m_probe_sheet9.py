"""Run 132 (main session): READ-ONLY — fields 9, 12, 13 of the sheet AD-61 and the design decision of AD-61 in archive part B."""
import subprocess
from pathlib import Path
W = Path(__file__).resolve().parent.parent
def show(path):
    return subprocess.run(["git", "-C", str(W / "main"), "show", "HEAD:" + path], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
rows = show("docs/AMC-AUTO-DEV-LEDGER.md")
start = next(i for i, x in enumerate(rows) if x.startswith("### AD-61 · "))
end = next(i for i in range(start + 1, len(rows)) if rows[i].startswith(("### ", "## ")))
out = []
for i in range(start, end):
    if rows[i].startswith(("| 9. ", "| 12. ", "| 13. ")):
        out.append(f"[{len(rows[i])}] {rows[i]}")
ar = show("docs/AMC-AUTO-DEV-ARCHIVE.md")
out.append("--- archive rows naming AD-61 outside the journal/part D (first 12):")
n = 0
for i, r in enumerate(ar):
    if "AD-61" in r and not r.startswith("| 2026-12-18") and "Phép thử và đột biến" not in r:
        out.append(f"L{i + 1} [{len(r)}]: {r[:1500]}")
        n += 1
        if n >= 12:
            break
out.append("--- threat model rows that name AD-61:")
for i, r in enumerate(show("docs/AMC-THREAT-MODEL-STAGE3.md")):
    if "AD-61" in r:
        out.append(f"L{i + 1} [{len(r)}]: {r[:700]}")
Path(W / "tmp" / "r132m-probe-sheet9.out").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("written", len(out))
