"""Run 76, read-only: what opening AD-56 (the first webhook receiver in the sandbox) needs from the spec, the code, the migrations,
the tests, the archive and the Master Instructions. Capped so that the output stays readable.
Usage: r76_rows.py <repo> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out_lines = []


def show(label, line, width=1100):
    out_lines.append(f"{label} | {len(line)} chars | " + line[:width])


# 1. the charter's text about webhooks
spec = (repo / "docs" / "PRODUCT_SPEC_V1.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
hits = [n for n, line in enumerate(spec) if re.search(r"webhook", line, re.I)]
out_lines.append(f"##### PRODUCT_SPEC_V1.md: {len(spec)} lines, {len(hits)} lines name webhook")
shown = set()
for n in hits[:8]:
    for k in range(max(0, n - 1), min(len(spec), n + 2)):
        if k not in shown:
            shown.add(k)
            show(f"spec line {k + 1}", spec[k], 700)
# 2. where the code, the migrations, the tests and the docs name webhooks
counted = subprocess.run(["git", "-C", str(repo), "grep", "-c", "-i", "-l", "", "--", "app", "migrations", "tests"], capture_output=True, text=True).stdout if False else ""
for folder in ("app", "migrations", "tests", "scripts"):
    found = subprocess.run(["git", "-C", str(repo), "grep", "-c", "-i", "webhook", "--", folder], capture_output=True, text=True, encoding="utf-8").stdout.strip().split("\n")
    out_lines.append(f"##### '{folder}': files naming webhook: {len([f for f in found if f])}")
    for line in found[:14]:
        name, _, count = line.rpartition(":")
        path = repo / name
        if path.suffix == ".py" or path.suffix == ".sql":
            text = path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
            for n, item in enumerate(text):
                if re.search(r"webhook", item, re.I):
                    show(f"   {name}:{n + 1} x{count}", item.strip(), 230)
                    break
docs = subprocess.run(["git", "-C", str(repo), "grep", "-c", "-i", "webhook", "--", "docs"], capture_output=True, text=True, encoding="utf-8").stdout.strip().split("\n")
out_lines.append(f"##### 'docs': files naming webhook: {len([x for x in docs if x])}: " + " | ".join(x.replace("docs/", "") for x in docs[:40]))
# 3. the context settings the database layer knows
settings = subprocess.run(["git", "-C", str(repo), "grep", "-h", "-o", "-E", "current_setting\\('[a-z_.]+'", "--", "migrations"], capture_output=True, text=True, encoding="utf-8").stdout.split()
out_lines.append("##### context settings read in migrations: " + " | ".join(sorted({s.replace("current_setting('", "") for s in settings})))
funcs = subprocess.run(["git", "-C", str(repo), "grep", "-h", "-o", "-E", "FUNCTION amc_acl\\.[a-z_]+", "--", "migrations"], capture_output=True, text=True, encoding="utf-8").stdout.split()
out_lines.append("##### amc_acl functions: " + " | ".join(sorted({f.replace("FUNCTION ", "") for f in funcs if "trigger" not in f.lower()})[:60]))
# 4. where the request context is set and checked
for needle in ("def set_context", "def require_tenant", "def current_user", "def verify_access", "def staff"):
    found = subprocess.run(["git", "-C", str(repo), "grep", "-n", "-E", needle, "--", "app"], capture_output=True, text=True, encoding="utf-8").stdout.strip().split("\n")
    out_lines.append(f"##### {needle}: {found}")
for file in sorted({line.split(":")[0] for line in subprocess.run(["git", "-C", str(repo), "grep", "-l", "-E", "def set_context", "--", "app"], capture_output=True, text=True, encoding="utf-8").stdout.split()}):
    text = (repo / file).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    n = next(k for k, line in enumerate(text) if re.search(r"def set_context", line))
    for k in range(n, min(len(text), n + 45)):
        show(f"   {file}:{k + 1}", text[k], 200)
# 5. the startup gate of a module, as the test of the latest module reads it
test = (repo / "tests" / "test_influence.py").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
n = next(k for k, line in enumerate(test) if "def test_startup_refuses_a_partial_influence_line" in line)
out_lines.append("##### tests/test_influence.py::test_startup_refuses_a_partial_influence_line")
for k in range(n, min(len(test), n + 22)):
    show(f"   test line {k + 1}", test[k], 220)
# 6. one table of the latest module in its migration: columns, keys, policies
sql = (repo / "migrations" / "influence" / "001_briefs.sql").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
n = next(k for k, line in enumerate(sql) if re.search(r"CREATE TABLE.*influence_briefs", line))
out_lines.append(f"##### migrations/influence/001_briefs.sql ({len(sql)} lines): the brief table from line {n + 1}")
for k in range(n, min(len(sql), n + 62)):
    show(f"   sql line {k + 1}", sql[k], 230)
# 7. the sheet of AD-09 in archive part E (a module with code): the fields a new sheet mirrors
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
h = next(n for n, line in enumerate(A) if line.startswith("### AD-09 "))
e = next(n for n in range(h + 1, len(A)) if A[n].startswith("### AD-19 "))
out_lines.append(f"##### archive part E: the sheet of AD-09, lines {h + 1} to {e}")
for n in range(h, min(h + 8, e)):
    show(f"E line {n + 1}", A[n], 900)
for n in range(h, e):
    if A[n].startswith(("| 5. ", "| 6. ", "| 8. ", "| 9. ", "| 10. ", "| 11. ", "| 14. ", "| 15. ")):
        show(f"E line {n + 1}", A[n], 2300)
# 8. the Master Instructions: headings and lines about webhooks or external inputs
mi = (repo / "docs" / "AMC-MASTER-INSTRUCTIONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out_lines.append(f"##### Master Instructions: {len(mi)} lines")
for n, line in enumerate(mi):
    if line.startswith("## "):
        out_lines.append(f"mi line {n + 1} | " + line[:120])
for n, line in enumerate(mi):
    if re.search(r"webhook|external input|đầu vào từ bên ngoài|chữ ký", line, re.I):
        show(f"mi line {n + 1}", line, 520)
# 9. the ledger: section 6 (frozen sources) and the milestone lines of section 9
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
s6 = next(n for n, line in enumerate(L) if line.startswith("## 6."))
s7 = next(n for n, line in enumerate(L) if line.startswith("## 7."))
out_lines.append(f"##### ledger section 6 (frozen sources), lines {s6 + 1} to {s7}")
for n in range(s6, s7):
    if L[n].strip():
        show(f"ledger line {n + 1}", L[n], 700)
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
