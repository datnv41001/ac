"""Run 102: the lint of the dry run refused the seconds of the three single-test runs (comma form, not registered facts). They are
registered as three facts. Every substitution is counted. Usage: r102_patch_close4.py <r102.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
assert chr(13) not in text


def sub(old, new):
    global text
    assert text.count(old) == 1, (text.count(old), old[:80])
    text = text.replace(old, new)


sub("SOL = c.fact(solo_runs=len(SOLO), solo_passed=sum(int(SOLO[n][1]) for n in SOLO))\n",
    "SOL = c.fact(solo_runs=len(SOLO), solo_passed=sum(int(SOLO[n][1]) for n in SOLO))\n"
    "SSECS = c.fact(s1=SOLO['1'][4].replace('.', ','), s2=SOLO['2'][4].replace('.', ','), s3=SOLO['3'][4].replace('.', ','))\n")
sub("({SOLO['1'][4].replace('.', ',')} s, {SOLO['2'][4].replace('.', ',')} s, {SOLO['3'][4].replace('.', ',')} s)",
    "({SSECS['s1']} s, {SSECS['s2']} s, {SSECS['s3']} s)")
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("closing script patched: seconds of the single runs are facts")
