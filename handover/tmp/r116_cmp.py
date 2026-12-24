"""Run 116: compare the real preview of the records with the preview of the rehearsal that was read span by span, after masking
the values that may legitimately differ (hashes, times, dates, numbers, the rehearsal's own words), so that only a difference of
shape or wording has to be read. Prints how many lines differ; writes them (masked, rehearsal first) to <out>.
Usage: r116_cmp.py <rehearsal preview> <real preview> <out>"""
import re
import sys
from pathlib import Path


def load(path):
    return Path(path).read_text(encoding="utf-8").split("\n")


def mask(line):
    line = re.sub(r"[0-9a-f]{7,64}", "<hash>", line)
    line = re.sub(r"\d{4}-\d\d-\d\d", "<date>", line)
    line = re.sub(r"\b\d{1,2}/\d{1,2}/\d{4}\b", "<date>", line)
    line = re.sub(r"\d\d:\d\d(:\d\d)?", "<time>", line)
    line = re.sub(r"\d+(?:[.,]\d+)?", "<n>", line)
    return line


a, b = load(sys.argv[1]), load(sys.argv[2])
heads_a = [line for line in a if line.startswith(("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"))]
heads_b = [line for line in b if line.startswith(("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"))]
assert heads_a == heads_b == ["LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"], (heads_a, heads_b)
assert len(a) == len(b), (len(a), len(b))
out, differ = [], 0
for n, (x, y) in enumerate(zip(a, b), start=1):
    if mask(x) != mask(y):
        differ += 1
        out.append(f"##### line {n} differs (masked): rehearsal then real")
        out.append("REH: " + mask(x)[:1400])
        out.append("REAL: " + mask(y)[:1400])
Path(sys.argv[3]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(f"preview lines {len(a)}; lines whose masked text differs from the rehearsal: {differ}")
