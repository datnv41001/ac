"""Ledger lines that differ from the version read in full (commit f1d52ce), each with the run whose close changed it,
by comparing three committed versions; plus the archive lines added since then."""
import subprocess, sys
repo = sys.argv[1]

def rows(commit, name):
    out = subprocess.run(["git", "-C", repo, "show", f"{commit}:{name}"], capture_output=True, text=True, encoding="utf-8").stdout
    return out.replace("\r\n", "\n").split("\n")

def key(line, name):
    if not line.startswith("|"):
        return line[:30]
    if name.endswith("ARCHIVE.md"):
        return line[:44]
    return "|".join(line.split("|")[:2]) + "|"

read, middle, now = rows("f1d52ce", "docs/AMC-AUTO-DEV-LEDGER.md"), rows("a89e30f", "docs/AMC-AUTO-DEV-LEDGER.md"), rows("cd08d28", "docs/AMC-AUTO-DEV-LEDGER.md")
assert len(read) == len(middle) == len(now), (len(read), len(middle), len(now))
changed = [(key(a, "L"), "39" if a != b else "", "40" if b != c else "") for a, b, c in zip(read, middle, now) if a != c]
print("ledger lines:", len(now), "| unchanged since the full read:", len(now) - len(changed), "| changed:", len(changed))
sections, current = {}, "(head)"
for line in now:
    if line.startswith("## "):
        current = line[:26]
    sections.setdefault(current, []).append(line)
section_of = {id(line): name for name, lines in sections.items() for line in lines}
for k, r39, r40 in changed:
    owner = next((name for name, lines in sections.items() if any(line.startswith(k[:20]) and line[:len(k)] == k for line in lines)), "?")
    print(f"   {'39' if r39 else '  '} {'40' if r40 else '  '} | {owner} | {k[:40]}")
a_read, a_now = rows("f1d52ce", "docs/AMC-AUTO-DEV-ARCHIVE.md"), rows("cd08d28", "docs/AMC-AUTO-DEV-ARCHIVE.md")
added = [line for line in a_now if line not in set(a_read)]
removed = sum(1 for line in a_read if line.strip() and line not in set(a_now))
print("archive: lines", len(a_read), "->", len(a_now), "| added", len(added), "| removed", removed)
for line in added:
    print("   ", line[:150])
others = subprocess.run(["git", "-C", repo, "diff", "--name-only", "f1d52ce", "cd08d28"], capture_output=True, text=True).stdout.split()
print("files changed since the full read:", others)
