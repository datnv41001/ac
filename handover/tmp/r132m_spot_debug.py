"""Run 132 (main session): WHY are three spot checks red on the rehearsal workspace? Builds a debug COPY of the spot check
(r132m-debug-spotcopy.py, under tmp) that prints every sub-condition of the three checks right BEFORE each of them, runs it
on the given repo and workspace. The spot check itself is not touched by this tool.
Usage: r132m_spot_debug.py <repo> <W>"""
import subprocess
import sys
from pathlib import Path

T = Path(__file__).resolve().parent
src = (T / "r132_spotcheck.py").read_text(encoding="utf-8")

A = '        check("«Hạng mục đang làm»: both parts with their commits, the plan moved to part three",\n'
assert src.count(A) == 1
src = src.replace(A, '''        print("DBG hd1", f"phần hai có phép thử ở `{CODE}` từ lượt {AT} ngày {WDAY}" in hd, "| hd2 lower", "phần một có phép thử ở `45abeb3` từ lượt 16:46 ngày 18/12/2026" in hd, "| hd2 cap", "Phần một có phép thử ở `45abeb3` từ lượt 16:46 ngày 18/12/2026" in hd, "| hd3", f"Việc kế: lượt {NEXT} viết phần ba của `AD-61` (thân phản hồi lỗi của route bốn module) theo phiếu." in hd, "| count 45abeb3", hd.count("45abeb3"))
''' + A)
B = '    check("the checkpoint: the notes of this run stand once; «Bắt đầu bằng» names r132.py and the part; r78.py once",\n'
assert src.count(B) == 1
src = src.replace(B, '''    print("DBG cp1", cp.count(f"Lượt {RUN} " + ("thêm phép thử của phần hai `AD-61` ở `{CODE}`" if HI else "không thêm được phép thử nào của phần hai `AD-61`")), "| cp2", "Bắt đầu bằng: phiếu `AD-61` ở mục 8 (trường 8, 10 và 11 của phần " + ("ba" if HI else "hai") + "), `$W/tmp/r132.py` (lượt chỉ có phép thử và đột biến của một phần của hạng mục, không review ở đầu lượt" in cp, "| cp3", cp.count(MODEL132), "| cp4", cp.count("r78.py"), "| HI", HI)
    i = cp.index("Bắt đầu bằng:"); print("DBG begin:", cp[i:i + 300])
''' + B)
C = '        check("the sheet: field 10 names the two matrix rows with their label; field 11 says where the tests stand",\n'
assert src.count(C) == 1
src = src.replace(C, '''        print("DBG f10a", f"{facts['item']['matrix_rows']} dòng ma trận «{REQUIREMENT}» kèm lượt và commit" in f10, "| f10a words", "hai dòng ma trận «8 (T-06, phần hai)» kèm lượt và commit" in f10, "| f11a", "phép thử đọc ma trận chỉ nhận bốn tệp module" in f11, "| f11b", f"sàn mới {facts['item']['floor']['collected']} ({facts['item']['floor']['passed']} đạt, {facts['item']['floor']['skipped']} bỏ qua)" in f11)
        i = f10.rfind("hai dòng"); print("DBG f10:", f10[max(0, i - 220):i + 160])
        j = f11.rfind("ma trận"); print("DBG f11:", f11[max(0, j - 220):j + 320])
''' + C)
dst = T / "r132m-debug-spotcopy.py"
dst.write_text(src, encoding="utf-8", newline="\n")
compile(src, str(dst), "exec")
r = subprocess.run([sys.executable, "-X", "utf8", str(dst), sys.argv[1], sys.argv[2]], capture_output=True, encoding="utf-8")
print("\n".join(line for line in r.stdout.split("\n") if line.startswith(("DBG", "RED"))), "| exit", r.returncode)
print(r.stderr[-600:])
