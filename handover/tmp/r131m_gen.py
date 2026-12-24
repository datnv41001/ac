"""Run 131 (main session): generator of per-run copies — a tool of run 130 (final, after its exact-match fixes) becomes the tool of
run 131 by NAME SUBSTITUTION only (sentinels keep the steps from chaining); everything else stays byte for byte. A generated copy
still carries the ANCHORS of run 130 (hashes, trees, times, counters, folder names, roles): compare it with its model with
tmp/r130m_gencmp.py and list every «MORE THAN NAMES» difference before using it; correct only by exact match.
Substitutions (in this order): r130m_ -> r131m_ ; r130_ -> r131_ ; r130 -> r131 ; R130 -> R131 ; r129m_ -> r130m_ ;
r129 -> r130 ; AD-61a -> AD-61b ; AD-59o -> AD-61a ; AD-59 -> AD-61 ; whole numbers 130 -> 131 and 129 -> 130 (digit boundaries).
Usage: r131m_gen.py <model> <target> [--force]      (refuses to overwrite an existing target without --force)"""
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
    (re.compile(r"r130m_"), "\x01A\x01", "r131m_"), (re.compile(r"r130_"), "\x01B\x01", "r131_"), (re.compile(r"r130"), "\x01C\x01", "r131"),
    (re.compile(r"R130"), "\x01D\x01", "R131"), (re.compile(r"r129m_"), "\x01E\x01", "r130m_"), (re.compile(r"r129"), "\x01F\x01", "r130"),
    (re.compile(r"AD-61a"), "\x01G\x01", "AD-61b"), (re.compile(r"AD-59o"), "\x01H\x01", "AD-61a"), (re.compile(r"AD-59"), "\x01I\x01", "AD-61"),
    (re.compile(r"(?<!\d)130(?!\d)"), "\x01J\x01", "131"), (re.compile(r"(?<!\d)129(?!\d)"), "\x01K\x01", "130"),
]
for pattern, sentinel, new in steps:
    text = pattern.sub(sentinel, text)
for sentinel, new in ((s, n) for _, s, n in steps):
    text = text.replace(sentinel, new)
assert not re.search(r"\x01", text) and "AD-59" not in text and not re.search(r"(?<!\d)129(?!\d)", text), "leftover"
target.write_text(text, encoding="utf-8", newline="\n")
print(f"generated {target.name} from {model.name} ({len(text)} chars)")
