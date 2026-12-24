"""Run 73, read-only: what the evidence says about two claims of the stage report — raw-SQL negative tests per module (in the test
files) and the audit mutation per module (sentences of the four closed sheets in archive part E that mention it).
Usage: r73_peek4.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out_lines = []
for name in ("support_desk", "commercial", "billing", "influence"):
    text = (repo / "tests" / f"test_{name}.py").read_text(encoding="utf-8")
    funcs = re.findall(r"^def (test_\w+)", text, flags=re.M)
    sql_funcs = [f for f in funcs if re.search(r"sql|raw|policy|rlp|rls|row_level", f)]
    out_lines.append(f"tests/test_{name}.py: {len(funcs)} test functions; text( calls {len(re.findall(r'text\(', text))}; names about SQL/policy: {sql_funcs}")
    out_lines.append(f"  all names: {funcs}")
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
heads = [(n, line) for n, line in enumerate(archive, start=1) if line.startswith("### AD-")]
for code in ("AD-06", "AD-07", "AD-08", "AD-09"):
    start = next(n for n, line in heads if line.startswith(f"### {code} · "))
    end = next(n for n in range(start + 1, len(archive)) if archive[n].startswith(("### ", "## ")))
    block = "\n".join(archive[start:end])
    sentences = [s.strip() for s in re.split(r"(?<=[.;])\s+", block) if "đột biến" in s or "tắt ghi" in s]
    out_lines.append(f"##### {code}: {len(sentences)} sentences with «đột biến» or «tắt ghi»")
    out_lines += [s[:500] for s in sentences[:12]]
    kq = next((n for n in range(start, end) if archive[n].startswith("**Kết quả")), None)
    out_lines.append(f"Kết quả line {kq + 1 if kq is not None else None}: {archive[kq][:900] if kq is not None else ''}")
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
