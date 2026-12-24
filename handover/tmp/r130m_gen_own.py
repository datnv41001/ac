"""Run 130 (main session): generate tmp/r130m_own_setup.py from the records agent's FINAL tmp/r130_rehearse_setup.py by NAME
SUBSTITUTION only, so that the own rehearsal uses one temporary workspace of its own: the workspace r130-w -> r130m-own-w.
Nothing is typed by hand: the assignment line must be found exactly once; every other difference from the model is impossible
by construction (the tool refuses a model that changed since the main session read it in full: pass the sha256 the main session
recorded, or --force after re-reading).
Model: tmp/r129m_gen_own.py.
Usage: r130m_gen_own.py <model r130_rehearse_setup.py> <target r130m_own_setup.py> [--force] [--sha <64 hex of the model as read>]"""
import hashlib
import sys
from pathlib import Path

model, target = Path(sys.argv[1]), Path(sys.argv[2])
force = "--force" in sys.argv[3:]
shas = [sys.argv[n + 1] for n, arg in enumerate(sys.argv) if arg == "--sha"]
assert model.name == "r130_rehearse_setup.py" and target.name == "r130m_own_setup.py", (model.name, target.name)
assert model.parent == target.parent, (model, target)
data = model.read_bytes()
digest = hashlib.sha256(data).hexdigest()
if shas:
    assert shas[0] == digest, ("the model changed since the main session read it in full", digest, shas[0])
text = data.decode("utf-8")
OLD = 'WS = W / "tmp" / "r130-w"'
NEW = 'WS = W / "tmp" / "r130m-own-w"'
assert text.count(OLD) == 1, ("the workspace assignment must stand exactly once", text.count(OLD))
assert "r130m-own-w" not in text
text = text.replace(OLD, NEW)
count = text.count("r130-w")
text = text.replace("r130-w", "r130m-own-w")
assert "r130-w" not in text, "the old workspace name is left"
text = "# GENERATED FILE — do not edit: tmp/r130m_gen_own.py regenerates it from the records agent's setup tool (name substitution only).\n" + text
if target.exists() and not force:
    assert target.read_text(encoding="utf-8") == text, "the target differs from what the model generates now: read the model's change, then use --force"
target.write_text(text, encoding="utf-8", newline="\n")
print(f"generated {target.name}: {len(text.splitlines())} lines from {model.name} (sha256 {digest}); other occurrences of the old workspace name replaced: {count}")
