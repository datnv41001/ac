"""Run 129 (main session): generate tmp/r129m_own_setup.py from the records agent's FINAL tmp/r129_rehearse_setup.py by NAME
SUBSTITUTION only, so that the own rehearsal uses one temporary workspace: the workspace r129-agent-w -> r129m-own-w and the
placeholder document clone r129-rec-docclone -> a folder INSIDE that workspace (docclone-placeholder). The own rehearsal passes
the REAL documents of tmp/r129-clone as SRC, so the placeholder clone is built but never used. Nothing is typed by hand: the two
assignment lines must be found exactly once each; any other difference from the model is impossible by construction.
Usage: r129m_gen_own.py <model r129_rehearse_setup.py> <target r129m_own_setup.py> [--force]"""
import sys
from pathlib import Path

model, target = Path(sys.argv[1]), Path(sys.argv[2])
force = len(sys.argv) > 3 and sys.argv[3] == "--force"
assert model.name == "r129_rehearse_setup.py" and target.name == "r129m_own_setup.py", (model.name, target.name)
assert "r129m-own-w" not in model.name and model.parent == target.parent, (model, target)
text = model.read_text(encoding="utf-8")
ASSIGN = [('WS = W / "tmp" / "r129-agent-w"', 'WS = W / "tmp" / "r129m-own-w"'),
          ('DCLONE = W / "tmp" / "r129-rec-docclone"', 'DCLONE = W / "tmp" / "r129m-own-w" / "docclone-placeholder"')]
for old, new in ASSIGN:
    assert text.count(old) == 1, (old, text.count(old))
    text = text.replace(old, new)
NAMES = [("r129-agent-w", "r129m-own-w"), ("r129-rec-docclone", "r129m-own-w/docclone-placeholder")]
counts = []
for old, new in NAMES:
    counts.append((old, text.count(old)))
    text = text.replace(old, new)
assert "r129-agent-w" not in text and "r129-rec-docclone" not in text, "an old name is left"
text = "# GENERATED FILE — do not edit: tmp/r129m_gen_own.py regenerates it from the records agent's setup tool (name substitution only).\n" + text
if target.exists() and not force:
    assert target.read_text(encoding="utf-8") == text, "the target differs from what the model generates now: read the model's change, then use --force"
target.write_text(text, encoding="utf-8", newline="\n")
print(f"generated {target.name}: {len(text.splitlines())} lines from {model.name}; other occurrences replaced: " + ", ".join(f"{o} x{n}" for o, n in counts))
