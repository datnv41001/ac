"""Run 94: every varchar column of migrations/influence/003_drafts.sql next to the longest value the code can write.
Usage (cwd = repo): python r94_widths.py <path to the migration>"""
import os
import re
import sys
import typing
from pathlib import Path

sys.path.insert(0, os.getcwd())

from app import influence_execution as execution
from app.influence_execution_models import DRAFT_GUARDS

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


KINDS = [word for word in typing.get_args(execution.DraftBody.model_fields["kind"].annotation) if isinstance(word, str)]
RESULTS = ("within_scope", "outside_scope")
assert all(f"'{word}'" in sql for word in (*KINDS, *RESULTS)) and all(f"'{word}'" in DRAFT_GUARDS[-3] for word in RESULTS)


def longest(table, column):
    """The longest value the application writes, by the request models and the vocabularies of the draft tables."""
    if column == "kind":
        return max(map(len, KINDS)), "DraftBody literal"
    if column in ("title", "request_key"):
        return limit(execution.AddDraft, column), "AddDraft"
    if column == "result":
        return max(map(len, RESULTS)), "result vocabulary"
    if column in ("id", "tenant_id", "brief_id", "draft_id", "author_id", "checked_by"):
        return 36, "uuid"
    if column in ("request_digest", "digest", "checked_digest"):
        return 64, "sha256 hex"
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
