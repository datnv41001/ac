"""Run 123, read-only: is the report of run 122 reproducible that $W/tmp/r116.py and $W/tmp/r109.py «carry the same description
sentence»? Compares the description sentences of both files (the docstring at the top, sentence by sentence) and every long line
of one file with the lines of the other; prose-like identical lines are listed. Read-only on the two tool files.
Usage: r123m_tocmp.py <r116.py> <r109.py>"""
import re
import sys


def doc(path):
    text = open(path, encoding="utf-8").read()
    found = re.match(r'\s*"""(.*?)"""', text, re.S)
    return found.group(1).replace("\n", " ") if found else ""


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.;])\s+", text) if len(s.strip()) > 25]


def lines(path):
    return [l.strip() for l in open(path, encoding="utf-8").read().split("\n")]


a, b = doc(sys.argv[1]), doc(sys.argv[2])
sa, sb = sentences(a), set(sentences(b))
common_doc = [s for s in sa if s in sb]
la, lb = lines(sys.argv[1]), set(lines(sys.argv[2]))
common_lines = [l for l in la if l in lb and len(l) > 25]
prose = [l for l in common_lines if re.search(r"\b(the|a|an|of|is|are|returns?|when|with)\b", l) and not re.match(r"^(def |class |from |import |return |assert |if |for |[A-Za-z_]+ = |#|\"|'|\{|\(|\[)", l)]
print(f"description sentences of {sys.argv[1].split('/')[-1]}: {len(sa)} | identical in {sys.argv[2].split('/')[-1]}: {len(common_doc)}")
print(f"identical long lines (over 25 characters): {len(common_lines)} | prose-like among them: {len(prose)}")
for s in common_doc:
    print("  docstring sentence:", s[:200])
for l in prose:
    print("  prose-like line:", l[:200])
print("RESULT:", "REPRODUCED" if (common_doc or prose) else "NOT REPRODUCED — no identical description sentence, the identical lines are code")
