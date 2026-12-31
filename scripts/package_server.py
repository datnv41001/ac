"""Export a small, versioned Compose kit from committed files only. No live settings."""
import argparse
import hashlib
import os
from io import BytesIO
from pathlib import Path
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    ".dockerignore", ".env.example", "Dockerfile", "compose.yaml", "requirements.txt",
    "requirements-registry.txt", "scripts/init_env.py", "scripts/start_server.py",
    "scripts/provision_pool.py", "scripts/campaign_execution_lab.py",
    "LICENSE-STATUS.md", "docs/SERVER.md", "app/static/vendor/open-props/LICENSE",
    "app/static/vendor/be-vietnam-pro/OFL.txt",
)
TREES = ("app/", "catalog/", "migrations/")


def git(*args):
    # Keep text checkout settings and local time zones out of the archive bytes.
    return subprocess.check_output(["git", "-c", "core.autocrlf=false", *args],
                                   cwd=ROOT, env=dict(os.environ, TZ="UTC"))


def allowed(name):
    if name in FILES:
        return True
    path = Path(name)
    return (name.startswith(TREES) and "\\" not in name
            and all(not p.startswith(".") and p != "__pycache__" for p in path.parts)
            and path.suffix.lower() in {
                ".py", ".sql", ".json", ".html", ".css", ".js", ".svg", ".woff", ".woff2", ".ttf",
                ".png", ".webp", ".ico", ".txt", ".md", ".map",
            })


def build(folder):
    sha = git("rev-parse", "HEAD").decode().strip()
    # Reject links and submodules even if an archive backend would silently omit them.
    entries = git("ls-tree", "-rz", sha, "--", *FILES, *TREES).rstrip(b"\0").split(b"\0")
    if any(not entry.startswith((b"100644 blob ", b"100755 blob ")) for entry in entries):
        raise ValueError("Only regular files may enter the server kit")
    names = [entry.split(b"\t", 1)[1].decode() for entry in entries]
    unexpected = [name for name in names if not allowed(name)]
    if unexpected or set(FILES) - set(names):
        raise ValueError(f"Review package members before building. Unexpected {unexpected}, missing {sorted(set(FILES)-set(names))}")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"amc-server-{sha[:12]}.zip"
    data = git("archive", "--format=zip", "-9", sha, "--", *FILES, *TREES)
    with ZipFile(BytesIO(data)) as kit:
        files = [f for f in kit.infolist() if not f.is_dir()]
        if (set(names) != {f.filename for f in files} or len(files) != len(names)
                or any((f.external_attr >> 28) == 10 for f in files) or kit.testzip() is not None):
            raise ValueError("Archive verification failed")
    with path.open("xb") as out:
        out.write(data)
    print(f"{sha} · {len(files)} files · {len(data)} bytes")
    print(f"{hashlib.sha256(data).hexdigest()}  {path.name}")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New ZIP in this directory. Existing archives are never overwritten.")
    build(parser.parse_args().output)
