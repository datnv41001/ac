"""For the names the hash list holds but the evidence folder does not: where the file is and whether it still matches."""
import hashlib, sys
from pathlib import Path
w, evidence = Path(sys.argv[1]), Path(sys.argv[2])
listed = {line.partition(" *")[2]: line.partition(" *")[0] for line in (evidence / "tools-sha256.txt").read_text(encoding="utf-8").splitlines() if line}
for name in sys.argv[3:]:
    places = sorted({p for p in list(w.glob("evidence/**/" + name)) + list((w / "tmp").glob(name))})
    for place in places:
        value = hashlib.sha256(place.read_bytes()).hexdigest()
        print(name, "|", place.relative_to(w).as_posix(), "|", "MATCHES the list" if value == listed[name] else "differs from the list")
    if not places:
        print(name, "| not found under evidence or tmp")
