"""Run 93: every varchar column of migrations/influence/002_execution.sql next to the longest value the code can write.
Usage (cwd = repo): python r93_widths.py <path to the migration>"""
import os
import re
import sys
import typing
from pathlib import Path

sys.path.insert(0, os.getcwd())

from app import influence_execution as execution
from app.influence_execution_models import FINAL, KINDS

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


def longest(table, column):
    """The longest value the application writes, by the request models and the vocabularies of the module."""
    models = [execution.Content, execution.Add, execution.Edit, execution.Decide, execution.Outcome]
    for model in models:
        if column in model.model_fields:
            field = model.model_fields[column]
            # A closed vocabulary is as long as its longest word; a fixed pattern is as long as its repetition count.
            words = [word for word in typing.get_args(field.annotation) if isinstance(word, str)]
            if words:
                return max(map(len, words)), f"{model.__name__} literal"
            for meta in field.metadata:
                pattern = getattr(meta, "pattern", None)
                if pattern:
                    return int(re.search(r"\{(\d+)\}", pattern).group(1)), f"{model.__name__} pattern"
            return limit(model, column), model.__name__
    if column == "kind":
        return max(map(len, KINDS)), "KINDS"
    if column == "status":
        return len("shortlisted"), "status vocabulary"
    if column == "outcome":
        return max(map(len, (*FINAL, "contacted"))), "outcome vocabulary"
    if column == "decision":
        return len("rejected"), "decision vocabulary"
    if column in ("id", "tenant_id", "brief_id", "prospect_id", "author_id", "outcome_by", "decider_id"):
        return 36, "uuid"
    if column in ("request_digest", "content_digest", "digest"):
        return 64, "sha256 hex"
    if column == "reason":
        return limit(execution.Decide, "reason"), "Decide"
    if column == "request_key":
        return limit(execution.Add, "request_key"), "Add"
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
