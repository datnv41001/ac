"""Run 132 (main session): generator of per-run copies — a tool of run 131 becomes the tool of run 132 by NAME SUBSTITUTION
only (sentinels keep the steps from chaining); everything else stays byte for byte. A generated copy still carries the ANCHORS
of run 131 (hashes, trees, times, counters, folder names, roles, file lists): compare it with its model with tmp/r132m_gencmp.py
and list every «MORE THAN NAMES» difference before using it; correct only by exact match.
Substitutions (in this order): r131m_ -> r132m_ ; r131_ -> r132_ ; r131 -> r132 ; q131 -> q132 ; R131 -> R132 ; r130m_ -> r131m_ ;
r130 -> r131 ; AD-61b -> AD-61c ; AD-61a -> AD-61b ; whole numbers 131 -> 132 and 130 -> 131 (digit boundaries).
Usage: r132m_gen.py <model> <target> [--force]      (refuses to overwrite an existing target without --force)"""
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
    (re.compile(r"r131m_"), "\x01A\x01", "r132m_"), (re.compile(r"r131_"), "\x01B\x01", "r132_"), (re.compile(r"r131"), "\x01C\x01", "r132"),
    (re.compile(r"q131"), "\x01L\x01", "q132"), (re.compile(r"R131"), "\x01D\x01", "R132"), (re.compile(r"r130m_"), "\x01E\x01", "r131m_"),
    (re.compile(r"r130"), "\x01F\x01", "r131"), (re.compile(r"AD-61b"), "\x01G\x01", "AD-61c"), (re.compile(r"AD-61a"), "\x01H\x01", "AD-61b"),
    (re.compile(r"(?<!\d)131(?!\d)"), "\x01J\x01", "132"), (re.compile(r"(?<!\d)130(?!\d)"), "\x01K\x01", "131"),
]
for pattern, sentinel, new in steps:
    text = pattern.sub(sentinel, text)
for sentinel, new in ((s, n) for _, s, n in steps):
    text = text.replace(sentinel, new)
assert not re.search(r"\x01", text) and "AD-61a" not in text and not re.search(r"(?<!\d)130(?!\d)", text), "leftover"
target.write_text(text, encoding="utf-8", newline="\n")
print(f"generated {target.name} from {model.name} ({len(text)} chars)")
