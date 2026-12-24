"""Seventh proofreading pass of r63.py: the floor facts are registered outside N, so the assertion reads them from the row match.
Usage: r63_fix7.py <path of r63.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
OLD = """assert (N["old_collected"], N["old_passed"], N["old_skipped"], N["old_subtests"], N["floor_code"], N["floor_day"]) == (1097, 694, 403, 43, "41a79b9"), N"""
NEW = """assert (N["old_collected"], N["old_passed"], N["old_skipped"], N["old_subtests"], old.group(3), old.group(2)) == (1097, 694, 403, 43, "41a79b9", "13/12/2026"), N"""
assert text.count(OLD) == 1, text.count(OLD)
path.write_text(text.replace(OLD, NEW), encoding="utf-8", newline="\n")
print("applied")
