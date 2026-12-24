"""The rest of the read-back: the four new bullets sit right after the run-42 order bullet, the frontmatter parses, the counts."""
import sys
from pathlib import Path
folder = Path(sys.argv[1])
note = (folder / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
index = (folder / "MEMORY.md").read_text(encoding="utf-8")
lines = note.split("\n")
at = [i for i, r in enumerate(lines) if r.startswith("- Next run order written in the ledger after run 43: run 44 (lock item `AD-05`) starts directly with AD-05")]
assert len(at) == 1
block = lines[at[0] - 4: at[0] + 1]
print("five lines from the run-42 order bullet to the run-43 order bullet:")
for row in block:
    print("  ", len(row), row[:95])
assert block[0].startswith("- Next run order written in the ledger after run 42: run 43 (lock item `AD-05`) starts directly with AD-05")
assert [r[:22] for r in block[1:4]] == ["- SUPERSEDED after run", "- Forty-third schedul", "- DEFECT OF MINE, corr"]
assert len(lines) == 179 + 2 + 4, len(lines)
front = note.split("---")[1]
try:
    import yaml
    data = yaml.safe_load(front)
    print("frontmatter parsed with PyYAML:", sorted(data), "| description chars", len(data["description"]))
    print("description tail:", data["description"][-190:])
except ImportError:
    print("PyYAML not installed; frontmatter text:"); print(front.strip())
print("index lines:", len(index.split("\n")), "| chars", len(index))
