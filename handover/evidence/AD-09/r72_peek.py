"""Run 72, read-only: the tail of the «Kế tiếp» row of the closing preview and the joints of the docs paragraph, written as ASCII with
the Vietnamese letters kept, for the Read tool. The needles live in this file because they hold Vietnamese letters.
Usage: r72_peek.py <closing preview> <docs preview> <out>"""
import re
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
ke = next(line for line in rows if line.startswith("| Kế tiếp |"))
docs = Path(sys.argv[2]).read_text(encoding="utf-8").split("\n")
para = next(line for line in docs if line.startswith("**Brief truyền thông và quyền duyệt"))
out = ["KẾ TIẾP TAIL (last 520 chars): …" + ke[-520:], ""]
for m in re.finditer(r"bằng bàn phím\)", para):
    out.append("PARAGRAPH JOINT: …" + para[m.start() - 16:m.end() + 60] + "…")
out += ["", "PARAGRAPH HEAD: " + para[:230], "", "PARAGRAPH END: …" + para[-330:], ""]
status = [line for line in docs if line.startswith("=== ")]
out += ["PREVIEW HEADINGS:"] + status
Path(sys.argv[3]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "lines")
