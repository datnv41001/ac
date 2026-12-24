"""Run 130 (main session): generate a tool of run 130 from its run-129 model by NAME SUBSTITUTION only — never copy a tool by hand
(run 129: a hand copy carried a mistyped line). The substitutions, in this order (each later step sees the output of the earlier ones):
  1. «AD-59o» (the label of run 129) -> sentinel A          2. «AD-59n» (the label of run 128) -> sentinel B
  3. «AD-59» (the item of runs 128/129, its evidence folder) -> «AD-61» (the item of run 130)
  4. sentinel B -> «AD-59o»                                   5. sentinel A -> «AD-61a» (the label of run 130)
  6. a whole number 129 -> sentinel C, a whole number 128 -> 129, sentinel C -> 130 (run numbers, file names, counters in prose)
Nothing else changes. After the substitution the generator refuses a text that still holds «AD-59n», «r129», a whole number 128 or a
sentinel. Tools that need more than names (a path that must keep the PREVIOUS item's folder, a set of roles, a commit hash) are
corrected afterwards by an exact-match fix script that asserts every replacement is found exactly once.
Usage: r130m_gen.py <model file> <target file> [--force]      (both in the folder of this tool)"""
import re
import sys
from pathlib import Path

model, target = Path(sys.argv[1]), Path(sys.argv[2])
force = len(sys.argv) > 3 and sys.argv[3] == "--force"
assert model.parent == target.parent and model.is_file() and model.name != target.name, (model, target)
A, B, C = "\x01A\x01", "\x01B\x01", "\x01C\x01"
text = model.read_text(encoding="utf-8")
assert A not in text and B not in text and C not in text
counts = [
    ("AD-59o -> sentinel A", len(text.split("AD-59o")) - 1),
]
text = text.replace("AD-59o", A)
counts.append(("AD-59n -> sentinel B", len(text.split("AD-59n")) - 1))
text = text.replace("AD-59n", B)
counts.append(("AD-59 -> AD-61", len(text.split("AD-59")) - 1))
text = text.replace("AD-59", "AD-61")
counts.append(("sentinel B -> AD-59o", len(text.split(B)) - 1))
text = text.replace(B, "AD-59o")
counts.append(("sentinel A -> AD-61a", len(text.split(A)) - 1))
text = text.replace(A, "AD-61a")
counts.append(("r129 -> r130", len(text.split("r129")) - 1))
text = text.replace("r129", "r130")
assert "AD-59n" not in text and "r129" not in text and A not in text and B not in text, f"the name of run 129 is left in {target.name}"
text, n = re.subn(r"(?<!\d)129(?!\d)", C, text)
counts.append(("whole number 129 -> sentinel C", n))
text, n = re.subn(r"(?<!\d)128(?!\d)", "129", text)
counts.append(("whole number 128 -> 129", n))
text, n = re.subn(C, "130", text)
counts.append(("sentinel C -> 130", n))
for gone in ("AD-59n", A, B, C):  # «r129m» may stand in a «Model: tmp/r129m_…» docstring line: step 6 renames the model of run 129 correctly
    assert gone not in text, f"«{gone}» is left in {target.name}"
assert not re.search(r"(?<!\d)128(?!\d)", text), f"a whole number 128 is left in {target.name}"
if target.exists() and not force:
    assert target.read_text(encoding="utf-8") == text, f"{target.name} exists with another content: read the difference, then use --force"
target.write_text(text, encoding="utf-8", newline="\n")
print(f"generated {target.name} from {model.name} ({len(text.splitlines())} lines): " + ", ".join(f"{name} x{count}" for name, count in counts))
