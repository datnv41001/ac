"""Final read-back: line count, the four labels by prefix, the frontmatter text and its parse if PyYAML is available."""
import sys
from pathlib import Path
folder = Path(sys.argv[1])
note = (folder / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
index = (folder / "MEMORY.md").read_text(encoding="utf-8")
lines = note.split("\n")
at = [i for i, r in enumerate(lines) if r.startswith("- Next run order written in the ledger after run 43: run 44 (lock item `AD-05`) starts directly with AD-05")]
assert len(at) == 1
labels = [r.split(":")[0][:60] for r in lines[at[0] - 4: at[0] + 1]]
for label in labels:
    print("  ", label)
assert [r.startswith(p) for r, p in zip(lines[at[0] - 4: at[0] + 1], ("- Next run order written in the ledger after run 42:", "- SUPERSEDED after run 43", "- Forty-third scheduled run", "- DEFECT OF MINE, corrected in the same turn (`b911835`", "- Next run order written in the ledger after run 43: run 44"))] == [True] * 5
assert len(lines) == 179 + 6, len(lines)
print("note lines", len(lines), "(was 179; +2 for the state bullet, +4 for the run-43 record)")
front = note.split("---")[1]
try:
    import yaml
    data = yaml.safe_load(front)
    print("frontmatter parsed with PyYAML:", sorted(data), "| description chars", len(data["description"]))
    print("description tail:", data["description"][-170:])
except ImportError:
    print("PyYAML not installed; frontmatter text:"); print(front.strip())
print("index lines:", len(index.split("\n")), "| chars", len(index))
