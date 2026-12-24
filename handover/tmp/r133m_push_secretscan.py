"""Secret scan of a git range and of the tracked tree before a push (read-only). Prints file:line (cut) for every hit of the
patterns below, separately for the lines ADDED in the range and for the whole tracked tree at HEAD; nothing is changed.
Usage: r133m_push_secretscan.py <repo> <base rev> <head rev> <out file>"""
import re
import subprocess
import sys
from pathlib import Path

repo, base, head, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True).stdout


PATTERNS = [
    ("lock token", re.compile(r"\btoken=[A-Za-z0-9_\-]{12,}")),
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("github token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}")),
    ("aws key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("api key", re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}|\bxox[abpr]-[A-Za-z0-9\-]{10,}|\bAIza[0-9A-Za-z_\-]{30,}")),
    ("bearer", re.compile(r"\bBearer [A-Za-z0-9._\-]{24,}")),
    ("dsn with password", re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp)://[^/\s:@\"']+:[^@\s\"'/]+@")),
    ("password assignment", re.compile(r"(?i)\b(?:password|passwd|pwd)\b\s*[:=]\s*[\"'][^\"'\s]{4,}[\"']")),
    ("secret assignment", re.compile(r"(?i)\b(?:secret|api[_-]?key|access[_-]?key|client[_-]?secret|private[_-]?key)\b\s*[:=]\s*[\"'][A-Za-z0-9_\-./+=]{16,}[\"']")),
    ("env style secret", re.compile(r"\b[A-Z][A-Z0-9_]*(?:TOKEN|SECRET|PASSWORD|API_KEY)[A-Z0-9_]*\s*=\s*[^\s\"'#$]{8,}")),
]
W = []
added = git("diff", "--unified=0", base, head).decode("utf-8", "replace").split("\n")
path, line_no, hits = None, 0, []
plus = re.compile(r"^\+\+\+ b/(.*)$")
hunk = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
for line in added:
    m = plus.match(line)
    if m:
        path = m.group(1)
        continue
    m = hunk.match(line)
    if m:
        line_no = int(m.group(1))
        continue
    if line.startswith("+") and path:
        for name, pattern in PATTERNS:
            if pattern.search(line[1:]):
                hits.append((name, path, line_no, line[1:]))
        line_no += 1
    elif line.startswith(" "):
        line_no += 1
W.append(f"ADDED LINES {base}..{head}: {len(hits)} hits")
for name, p, n, text in hits[:120]:
    W.append(f"  [{name}] {p}:{n}: {text.strip()[:170]}")
names = sorted(set(re.sub(r"/[^/]+$", "", h[1]).split("/")[0] for h in hits))
W.append("  top-level folders of the hits: " + ", ".join(names))
files = [f for f in git("ls-files").decode("utf-8", "replace").split("\n") if f and not f.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".woff", ".woff2", ".ttf", ".mp4", ".pdf", ".zip"))]
tree_hits = []
for f in files:
    try:
        body = (repo / f).read_bytes().decode("utf-8", "replace")
    except OSError:
        continue
    if "\x00" in body[:4000]:
        continue
    for n, line in enumerate(body.split("\n"), 1):
        for name, pattern in PATTERNS:
            if pattern.search(line):
                tree_hits.append((name, f, n, line))
W.append(f"TRACKED TREE at {head} ({len(files)} text files scanned): {len(tree_hits)} hits")
by = {}
for name, f, n, line in tree_hits:
    by.setdefault(name, []).append((f, n, line))
for name, items in by.items():
    W.append(f"  == {name}: {len(items)} hits in {len(set(i[0] for i in items))} files")
    for f, n, line in items[:25]:
        W.append(f"     {f}:{n}: {line.strip()[:150]}")
out.write_text("\n".join(W) + "\n", encoding="utf-8", newline="\n")
print(f"{out.name}: added lines {len(hits)} hits; tracked tree {len(tree_hits)} hits")
