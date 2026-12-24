"""Read-only: the spots of the run-64 preview that the lint does not see. Usage: r64_spotcheck.py <preview> <out>"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
lines = text.split("\n")
checks = {
    "two backticks left": text.count("``"),
    "space before semicolon": text.count(" ; lượt"),
    "doubled bracket": text.count("run_close.py` ((mẫu"),
    "stale tail on the AD-06 row": sum("còn giao diện, phép thử cổng khởi động và tài liệu" in line for line in lines if line.startswith("| AD-06 |")),
    "awkward lesson phrase": text.count("ai đã ghi kết nối"),
    "dict repr": text.count("{'"),
    "models once in Việc kế": sum(line.count("(mẫu: `$W/tmp/r64.py`") for line in lines if line.startswith("| Việc kế |")),
}
print(checks)
assert not any(value for key, value in checks.items() if key != "models once in Việc kế") and checks["models once in Việc kế"] == 1, checks
out = []
for line in lines:
    if line.startswith("| AD-06 |"):
        out += ["AD-06 row tail: " + line[-330:]]
    if line.startswith("98. "):
        out += ["lesson 98: " + line]
    if line.startswith("**Checkpoint cho lượt kế"):
        at = line.index("Khâu chốt")
        out += ["checkpoint head: " + line[:150], "checkpoint models: " + line[at:at + 330]]
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("spots written:", len(out))
