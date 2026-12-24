"""Run 132 (main session): second debug copy of the spot check — prints the exact expected string of the checkpoint notes
check and where its parts stand in the checkpoint row (read-only for the repo; writes only r132m-debug-spotcopy2.py).
Usage: r132m_spot_debug2.py <repo> <W>"""
import subprocess
import sys
from pathlib import Path

T = Path(__file__).resolve().parent
src = (T / "r132_spotcheck.py").read_text(encoding="utf-8")
B = '    check("the checkpoint: the notes of this run stand once; «Bắt đầu bằng» names r132.py and the part; r78.py once",\n'
assert src.count(B) == 1
src = src.replace(B, '''    _exp = f"Lượt {RUN} " + ("thêm phép thử của phần hai `AD-61` ở `{CODE}`" if HI else "không thêm được phép thử nào của phần hai `AD-61`")
    print("DBG2 expected:", repr(_exp), "| count", cp.count(_exp), "| len(cp)", len(cp), "| is CP_LINE", cp is CP_LINE, "| count 'Lượt 132 '", cp.count("Lượt 132 "), "| count 'thêm phép thử của phần hai'", cp.count("thêm phép thử của phần hai"), "| count 'ở `d90678d`'", cp.count("ở `d90678d`"), "| RUN", repr(RUN), "| CODE", repr(CODE))
    k = cp.find("thêm phép thử của phần hai"); print("DBG2 around:", repr(cp[k - 14:k + 50]))
''' + B)
dst = T / "r132m-debug-spotcopy2.py"
dst.write_text(src, encoding="utf-8", newline="\n")
compile(src, str(dst), "exec")
r = subprocess.run([sys.executable, "-X", "utf8", str(dst), sys.argv[1], sys.argv[2]], capture_output=True, encoding="utf-8")
print("\n".join(line for line in r.stdout.split("\n") if line.startswith(("DBG", "RED"))), "| exit", r.returncode)
print(r.stderr[-600:])
