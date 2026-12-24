"""Evidence of a full pytest run without the bulk: the header lines, the header and the location and error lines of every failure
section, the summary, the exit code and the slowest durations; anything that looks like a DSN, a token or a long hex value is
redacted before writing.
Usage: r62_lines.py <log> <out>"""
import re
import sys
from pathlib import Path

log, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = log.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n")
HEAD = re.compile(r"^_{3,} (.+?) _{3,}$")
LOCATION = re.compile(r"^(tests[\\/][^:\s]+\.py):(\d+): ")
SUMMARY = re.compile(r"^=+ .*(passed|failed|error).* =+$")
PLAIN = re.compile(r"^\d+ (failed|passed|error).* in [\d.]+s")  # in quiet mode the last line has no bars
keep, slow = [], False
for n, line in enumerate(lines):
    if n < 2 or line.startswith(("started ", "ended ")) or re.fullmatch(r"pytest exit=\d+", line) or SUMMARY.match(line) or PLAIN.match(line):
        keep.append(line)
    if HEAD.match(line):
        keep.append(line)
        for later in lines[n + 1:n + 600]:
            if HEAD.match(later) or SUMMARY.match(later):
                break
            if LOCATION.match(later) or later.startswith("E   "):
                keep.append(later[:300])
    if "slowest" in line and "durations" in line:
        slow = True
        keep.append(line)
    elif slow and re.match(r"^\s*\d+(\.\d+)?s\s+(call|setup|teardown)\s+", line):
        keep.append(line)
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|[0-9a-f]{32,}|token=[^\s]+")
text = "\n".join(SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line) for line in keep) + "\n"
assert not SECRET.search(text), "a secret-like value survived the redaction"
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept of {len(lines)}")
