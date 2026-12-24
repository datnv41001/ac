"""Run 74, read-only: what the threat model still needs from the repo — the template section of docs/PR16-ONBOARDING.md, the shape
of the negative-test matrix (its head and its last rows, with the line ending it uses), whether the four page scripts write HTML
or text, and the citations of the eight mandatory rows. Wrapped at 900.
Usage: r74_shape.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out_lines = []


def wrap(label, line, width=900):
    return [f"{label} | {len(line)} chars"] + [line[k:k + width] for k in range(0, len(line), width)]


onboard = (repo / "docs" / "PR16-ONBOARDING.md").read_bytes()
out_lines.append(f"PR16-ONBOARDING.md: {onboard.count(bytes([13, 10]))} CRLF, {onboard.count(bytes([10]))} LF")
lines = onboard.decode("utf-8").replace("\r\n", "\n").split("\n")
a = next(n for n, line in enumerate(lines) if line.startswith("## Threat model"))
b = next(n for n in range(a + 1, len(lines)) if lines[n].startswith("## "))
for line in lines[a:b]:
    if line.strip():
        out_lines += wrap(f"onboard line {lines.index(line) + 1}", line)
raw = (repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_bytes()
out_lines.append(f"MATRIX: {raw.count(bytes([13, 10]))} CRLF, {raw.count(bytes([10]))} LF, {len(raw)} bytes")
m = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
out_lines.append(f"matrix lines: {len(m)}")
for n, line in enumerate(m[:14], start=1):
    if line.strip():
        out_lines += wrap(f"matrix line {n}", line)
heads = [(n + 1, line) for n, line in enumerate(m) if line.startswith("#")]
out_lines.append("matrix headings: " + " | ".join(f"{n}: {line[:70]}" for n, line in heads))
rows = [(n + 1, line) for n, line in enumerate(m) if line.startswith("| ") and "tests/" in line]
out_lines.append(f"matrix rows citing a test: {len(rows)}")
for n, line in rows[:3] + rows[-6:]:
    out_lines += wrap(f"matrix line {n}", line)
out_lines.append("matrix lines naming a test file of the four modules: " + str([n + 1 for n, line in enumerate(m) if re.search(r"test_(support_desk|commercial|billing|influence)\.py", line)]))
blockers = (repo / "docs" / "SECURITY_AND_GA_BLOCKERS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
for n, line in enumerate(blockers):
    if re.search(r"^\s*[\d |]+\.?\s*\|?\s*\*\*|Mandatory negative|^## |threat model|Threat model", line) and line.strip():
        out_lines += wrap(f"blockers line {n + 1}", line)
for name in ("support", "commercial", "billing", "influence"):
    for path in sorted((repo / "app" / "static").glob(f"{name}*desk*.js")):
        js = path.read_text(encoding="utf-8")
        out_lines.append(f"{path.name}: innerHTML {len(re.findall(r'innerHTML', js))} | textContent {len(re.findall(r'textContent', js))} | insertAdjacentHTML {len(re.findall(r'insertAdjacentHTML', js))} | outerHTML {len(re.findall(r'outerHTML', js))}")
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
