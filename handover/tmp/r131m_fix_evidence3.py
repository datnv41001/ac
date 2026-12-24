"""Run 131 (main session, post-release): fifth repair of tmp/r131_evidence.py — its final print still said «0 hits outside the known
lock copies» while old findings are listed now; the print names the three numbers of the scan.
Usage: r131m_fix_evidence3.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131_evidence.py"
t = path.read_text(encoding="utf-8")
OLD = '''token scan: {scanned} files read, 0 hits outside the known lock copies")'''
NEW = '''secret scan of this tool: {scanned} files read, 0 hits in files of this run, {len(old_hits)} old finding(s) listed for the owner")'''
assert t.count(OLD) == 1, t.count(OLD)
t = t.replace(OLD, NEW)
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"r131_evidence.py repaired: final print; {len(t.splitlines())} lines")
