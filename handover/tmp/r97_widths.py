"""Run 97: every varchar column of migrations/influence/006_outcomes.sql next to the longest value the code can write.
Usage (cwd = repo): python r97_widths.py <path to the migration>"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())

from app import influence_execution as execution

sql = Path(sys.argv[1]).read_text(encoding="utf-8")
tables, current = {}, None
for line in sql.splitlines():
    head = re.match(r"CREATE TABLE public\.(\w+) \(", line)
    if head:
        current = head.group(1)
        tables[current] = []
    m = re.match(r"\s*(\w+) varchar\((\d+)\)", line)
    if m and current:
        tables[current].append((m[1], int(m[2])))


def limit(model, field):
    for meta in model.model_fields[field].metadata:
        if hasattr(meta, "max_length"):
            return meta.max_length
    return None


STATES = ("declared", "reconciled")
assert all(f"'{word}'" in sql for word in STATES) and "status IN ('declared','reconciled')" in sql


def longest(table, column):
    """The longest value the application writes, by the request models and the vocabularies of the outcome table."""
    if column == "status":
        return max(map(len, STATES)), "status vocabulary"
    if column in ("post_address", "source", "request_key"):
        return limit(execution.OutcomeBody, column), f"OutcomeBody max_length of {column}"
    if column in ("id", "tenant_id", "brief_id", "prospect_id", "draft_id", "author_id", "reconciled_by"):
        return 36, "uuid"
    if column == "request_digest":
        return 64, "sha256 hex"
    if column == "receipt_digest":
        return len("ab" * 32), "ReconcileOutcome pattern: 64 hex digits"
    return None, "no rule found"


bad = 0
print(f"varchar columns: {sum(len(cols) for cols in tables.values())} in {len(tables)} tables")
for table, cols in tables.items():
    for column, width in cols:
        value, rule = longest(table, column)
        ok = value is not None and value <= width
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} | {table}.{column:16s} | width {width:3d} | longest written {value!s:4s} | {rule}")
print(f"BAD widths: {bad}")
sys.exit(1 if bad else 0)
