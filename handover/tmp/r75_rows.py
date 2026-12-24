"""Run 75, read-only: what the closing of AD-19 needs from the matrix, the threat model, the tests and the archive.
(1) the line-ending style and the headings of docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md; (2) its mandatory table; (3) the first and
last rows of the section added by AD-05 and the lines around «## Kiểm lại»; (4) tests that read the matrix; (5) the per-endpoint
tables of the threat model (section 5) and its mapping of the eight mandatory rows; (6) the names of the negative tests of the four
modules; (7) the head of the most recently closed sheet in archive part E and the closing rows of section 7 and section 0.
Usage: r75_rows.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2]
                                   )
D = repo / "docs"
out_lines = []


def wrap(label, line, width=1200):
    return [f"{label} | {len(line)} chars"] + [line[k:k + width] for k in range(0, len(line), width)]


raw = (D / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_bytes()
M = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
out_lines.append(f"##### MATRIX: {len(raw)} bytes, CRLF count {raw.count(b'\r\n')}, LF count {raw.count(b'\n')}, {len(M)} lines, ends with newline {raw.endswith(b'\n')}")
for n, line in enumerate(M):
    if line.startswith("#"):
        out_lines.append(f"heading line {n + 1} | " + line)
h = next(n for n, line in enumerate(M) if line.startswith("| Dòng |"))
out_lines.append(f"##### mandatory table from line {h + 1}")
for n in range(h, h + 14):
    if M[n].strip():
        out_lines += wrap(f"line {n + 1}", M[n])
a5 = next(n for n, line in enumerate(M) if line.startswith("## Dòng thêm bởi AD-05"))
k = next(n for n, line in enumerate(M) if line.startswith("## Kiểm lại"))
out_lines.append(f"##### section added by AD-05: lines {a5 + 1} to {k}")
for n in list(range(a5, a5 + 8)) + list(range(k - 3, min(k + 6, len(M)))):
    out_lines += wrap(f"line {n + 1}", M[n])
tests = sorted(p.name for p in (repo / "tests").glob("*.py") if "NEGATIVE-TEST-MATRIX" in p.read_text(encoding="utf-8"))
out_lines.append(f"##### tests that read the matrix: {tests}")
T = (D / "AMC-THREAT-MODEL-STAGE3.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out_lines.append(f"##### threat model: {len(T)} lines")
for n, line in enumerate(T):
    if line.startswith("#"):
        out_lines.append(f"tm line {n + 1} | " + line)
for n, line in enumerate(T):
    if re.match(r"^\| [1-8] \| ", line):
        out_lines += wrap(f"tm line {n + 1}", line)
CITED = {}
for n, line in enumerate(T):
    for file, function in re.findall(r"`(tests/[\w/]+\.py)::(test_\w+)`", line):
        CITED.setdefault(file, []).append(function)
for file, functions in CITED.items():
    out_lines.append(f"cited in {file}: {len(functions)} citations, {len(set(functions))} distinct")
    for function in sorted(set(functions)):
        first = next(n for n, line in enumerate(T) if f"`{file}::{function}`" in line)
        out_lines.append(f"   {function} | first at tm line {first + 1} | " + re.sub(r"\s+", " ", T[first])[:420])
out_lines.append("##### every test function of the four modules")
for file in ("test_support_desk.py", "test_commercial.py", "test_billing.py", "test_influence.py"):
    names = re.findall(r"^(?:async )?def (test_\w+)\(", (repo / "tests" / file).read_text(encoding="utf-8"), re.M)
    out_lines.append(f"{file}: {len(names)} tests")
    for name in names:
        first = next(n for n, line in enumerate(T) if f"`tests/{file}::{name}`" in line) if any(f"`tests/{file}::{name}`" in line for line in T) else None
        out_lines.append(f"   {name}" + (f" | cited, tm line {first + 1}" if first is not None else " | NOT cited"))
A = (D / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
e = next(n for n, line in enumerate(A) if line.startswith("## E."))
out_lines.append(f"##### archive part E from line {e + 1} (head)")
for n in range(e, min(e + 40, len(A))):
    if A[n].strip() and not A[n].startswith("|"):
        out_lines.append(f"archive line {n + 1} | " + A[n][:300])
out_lines.append("##### archive part E: table-row heads and field labels of the first sheet")
shown = 0
for n in range(e, len(A)):
    if A[n].startswith("| ") and shown < 20:
        out_lines.append(f"archive line {n + 1} | {len(A[n])} chars | " + A[n][:200])
        shown += 1
    if A[n].startswith("### ") and n > e + 3:
        break
L = (D / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
for label in ("| Hạng mục của vòng tự động |", "| AD-19 |", "| AD-56 |", "| Trạng thái lịch |", "| Hạng mục đang làm |"):
    for n, line in enumerate(L):
        if line.startswith(label):
            out_lines += wrap(f"ledger line {n + 1}", line, 1500)
s7 = next(n for n, line in enumerate(L) if line.startswith("## 7."))
rows7 = [n for n in range(s7, len(L)) if L[n].startswith("| AD-") or L[n].startswith("| XD-")]
out_lines.append(f"##### section 7: {len(rows7)} item rows, first at line {rows7[0] + 1} ({L[rows7[0]][:12]}), last at line {rows7[-1] + 1} ({L[rows7[-1]][:12]})")
out_lines.append("header: " + next(line for line in L[s7:s7 + 12] if line.startswith("| Mã") or line.startswith("| Hạng mục"))[:200])
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
