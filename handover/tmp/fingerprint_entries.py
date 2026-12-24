"""List the per-file hashes that feed source_fingerprint() for a checkout. Read-only."""

import hashlib
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
approval = root / "migrations" / "registry-runtime.lock.json"
paths = [root / "requirements.txt", root / "requirements-registry.txt"]
for name in ("app", "migrations", "catalog"):
    for path in (root / name).rglob("*"):
        relative = path.relative_to(root)
        if "__pycache__" in relative.parts or relative.parts[:2] == ("app", "static") or path == approval:
            continue
        if path.is_file():
            paths.append(path)
entries = {}
for path in paths:
    content = path.read_bytes()
    if path.suffix in {".py", ".sql", ".json", ".txt"}:
        content = content.replace(b"\r\n", b"\n")
    entries[path.relative_to(root).as_posix()] = hashlib.sha256(content).hexdigest()
sys.stdout.reconfigure(encoding="utf-8")
for name, digest in sorted(entries.items()):
    print(digest, name)
