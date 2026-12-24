"""Run-19 third patch: strip the list marker of quoted Gemini cells; check every number of the whole XD-02 package against the evidence."""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r19.py"
text = open(path, encoding="utf-8", newline="").read()


def swap(old, new):
    global text
    assert text.count(old) == 1, (old[:60], text.count(old))
    text = text.replace(old, new)


swap("            out.append(x)\n", "            out.append(x[2:] if x.startswith(\"* \") else x)\n")
swap("import re\nimport sys\n", "import re\nimport subprocess\nimport sys\n")
swap('print("package lines", len(new_package), "problems", len(problems))',
     'draft = subprocess.run(["git", "-C", str(REPO), "show", "2cd7959:docs/AMC-DECISION-PACKAGES.md"], capture_output=True, check=True).stdout.decode("utf-8").replace("\\r\\n", "\\n")\n'
     'c.trusted.update(m.group(0).replace(" ", "") for m in run_close.NUMBER.finditer(draft))  # numbers of the owner\'s draft before AD-36 are quoted, not written here\n'
     'xd0 = next(i for i, line in enumerate(rows) if line.startswith("## XD-02 ·"))\n'
     'full = [(n, issue) for n, line in enumerate(rows[xd0:]) for issue in c._check(line)]\n'
     'print("whole package from XD-02: lines", len(rows) - xd0, "problems", len(full))\n'
     'for n, issue in full:\n'
     '    print("  FULL", n, issue)\n'
     'print("package lines", len(new_package), "problems", len(problems))')
swap('    assert not problems, "fix the package lines first"', '    assert not problems and not full, "fix the package lines first"')
open(path, "w", encoding="utf-8", newline="").write(text)
print("patched r19.py")
