import re, sys
from pathlib import Path
repo = Path(sys.argv[1])
VERB = re.compile(r"(?<![\w.])(post|get|put|patch|delete)\(|\.(post|get|put|patch|delete)\(")
for tail in ("company-objectives", "catalog/items", "knowledge/revisions"):
    needle = re.compile(r"(?<![\w-])" + re.escape(tail) + r"(?![/\w-])")
    shown = 0
    for path in sorted((repo / "tests").rglob("*.py")):
        for n, line in enumerate(path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n"), 1):
            if needle.search(line):
                verbs = [m.group(1) or m.group(2) for m in VERB.finditer(line)]
                if shown < 4:
                    print(tail, "|", path.name, n, "| verbs on the line:", verbs, "|", line.strip()[:120])
                shown += 1
    print(tail, "| lines matching:", shown)
