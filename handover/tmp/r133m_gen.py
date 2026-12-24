"""Run 133 (main session): generator of per-run copies — a tool of run 132 becomes the tool of run 133 by NAME SUBSTITUTION
only (sentinels keep the steps from chaining); everything else stays byte for byte. A generated copy still carries the ANCHORS
of run 132 (hashes, trees, times, counters, folder names, roles, file lists, the texts of part two): compare it with its model
with tmp/r133m_gencmp.py and re-anchor by exact-match patches (tmp/r133m_fix*.py) before use; correct only by exact match.
Substitutions (in this order): r132m_ -> r133m_ ; r132_ -> r133_ ; r132 -> r133 ; q132 -> q133 ; R132 -> R133 ; r131m_ -> r132m_ ;
r131 -> r132 ; AD-61c -> AD-61d ; AD-61b -> AD-61c ; whole numbers 132 -> 133 and 131 -> 132 (digit boundaries).
Usage: r133m_gen.py <model> <target> [--force]      (refuses to overwrite an existing target without --force)"""
import re
import sys
from pathlib import Path

T = Path(__file__).resolve().parent
model, target = T / sys.argv[1], T / sys.argv[2]
assert model.is_file() and model != target, model.name
if target.exists() and "--force" not in sys.argv[3:]:
    sys.exit(f"REFUSED: {target.name} exists (use --force)")
text = model.read_text(encoding="utf-8")
steps = [
    (re.compile(r"r132m_"), "\x01A\x01", "r133m_"), (re.compile(r"r132_"), "\x01B\x01", "r133_"), (re.compile(r"r132"), "\x01C\x01", "r133"),
    (re.compile(r"q132"), "\x01L\x01", "q133"), (re.compile(r"R132"), "\x01D\x01", "R133"), (re.compile(r"r131m_"), "\x01E\x01", "r132m_"),
    (re.compile(r"r131"), "\x01F\x01", "r132"), (re.compile(r"AD-61c"), "\x01G\x01", "AD-61d"), (re.compile(r"AD-61b"), "\x01H\x01", "AD-61c"),
    (re.compile(r"(?<!\d)132(?!\d)"), "\x01J\x01", "133"), (re.compile(r"(?<!\d)131(?!\d)"), "\x01K\x01", "132"),
]
for pattern, sentinel, new in steps:
    text = pattern.sub(sentinel, text)
for sentinel, new in ((s, n) for _, s, n in steps):
    text = text.replace(sentinel, new)
assert not re.search(r"\x01", text) and "AD-61b" not in text and not re.search(r"(?<!\d)131(?!\d)", text), "leftover"
target.write_text(text, encoding="utf-8", newline="\n")
print(f"generated {target.name} from {model.name} ({len(text)} chars)")
