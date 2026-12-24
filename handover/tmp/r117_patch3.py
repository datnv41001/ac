"""Run 117: the total of the red runs of the clone is read from the key new_page_red_runs (the name the input file carries), and the
rehearsal script of the main session writes the same three keys into its temporary workspace.
Usage: r117_patch3.py <tmp folder>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
closing = T / "r117.py"
text = closing.read_bytes().decode("utf-8")
old = 'TESTRED = int(CLONEJ.get("test_side_red_attempts_with_new_page", 0))  # red runs with the NEW page on the clone, caused by the test file\n'
new = 'TESTRED = int(CLONEJ.get("new_page_red_runs", 0))  # red runs with the NEW page on the clone before the green one (both sides)\n'
if "\r\n" in text:
    old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
assert text.count(old) == 1, text.count(old)
text = text.replace(old, new)
compile(text, str(closing), "exec")
closing.write_bytes(text.encode("utf-8"))
print("r117.py: total read from new_page_red_runs")
rehearsal = T / "r117_rehearse_mine.sh"
raw = rehearsal.read_bytes().decode("utf-8")
lines = raw.split("\n")
hits = [n for n, line in enumerate(lines) if line.startswith("printf ") and "r117-journey-clone.json" in line]
assert len(hits) == 1, hits
lines[hits[0]] = 'printf \'{"red": 1, "green": 1, "new_page_red_runs": 7, "new_page_red_test_side": 4, "new_page_red_page_side": 3}\n\' > "$WS/tmp/r117-journey-clone.json"'
rehearsal.write_bytes("\n".join(lines).encode("utf-8"))
print("rehearsal script: printf line rewritten:", lines[hits[0]][:90])
