"""Run 129 (main session): writes a copy of a tool of run 128 with ONLY the names of the run changed (the same substitutions as
tmp/r129m_gencmp.py checks). Never hand-copies a line. Refuses to overwrite a different existing file unless --force.
Usage: r129m_gen.py <model file> <target file> [--force]"""
import re
import sys
from pathlib import Path


def rename(text):
    text = text.replace("AD-59n", "AD-59o").replace("r128", "r129").replace("R128", "R129")
    text = re.sub(r"\b128\b", "129", text)
    return text.replace("run-128", "run-129").replace("agent 128", "agent 129")


model, target = Path(sys.argv[1]), Path(sys.argv[2])
out = rename(model.read_text(encoding="utf-8"))
if target.exists() and target.read_text(encoding="utf-8") != out:
    assert "--force" in sys.argv[3:], f"{target.name} exists with another content (use --force to replace it by the generated copy)"
target.write_text(out, encoding="utf-8", newline="\n")
print("generated", target.name, "from", model.name, "|", len(out.split("\n")) - 1, "lines")
