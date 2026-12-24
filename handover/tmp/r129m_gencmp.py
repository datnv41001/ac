"""Run 129 (main session, read-only): a generated copy of a tool of run 128 must differ from its model ONLY by the names of the run.
Every difference is listed; the tool exits 0 only when the generated file equals the model after the NAME substitutions
(r128 -> r129, run 128 -> run 129, AD-59n -> AD-59o, agent-128 -> agent-129, 128 -> 129 inside file names of the run).
Usage: r129m_gencmp.py <model file> <generated file>"""
import re
import sys
from pathlib import Path

model, generated = (Path(p).read_text(encoding="utf-8") for p in sys.argv[1:3])


def rename(text):
    text = text.replace("AD-59n", "AD-59o").replace("r128", "r129").replace("R128", "R129")
    text = re.sub(r"\b128\b", "129", text)  # the run number in prose and in file names (labels-128, token-scan-128, spotcheck-128 …)
    text = text.replace("run-128", "run-129").replace("agent 128", "agent 129")
    return text


expected = rename(model)
if expected == generated:
    print("IDENTICAL after the name substitutions:", sys.argv[2])
else:
    import difflib
    for line in difflib.unified_diff(expected.split("\n"), generated.split("\n"), "model (names changed)", "generated", lineterm="", n=0):
        print(line[:220])
    sys.exit(1)
