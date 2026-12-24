"""Run 95: every varchar column of migrations/influence/004_agreements.sql next to the longest value the code can write.
Usage (cwd = repo): python r95_widths.py <path to the migration>"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())

from app import influence_execution as execution
from app.influence_execution_models import AGREEMENT_GUARDS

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


def pattern(model, field):
    return next(meta.pattern for meta in model.model_fields[field].metadata if hasattr(meta, "pattern"))


CONTRACTS = ("drafted", "sent_outside", "signed")
assert all(f"'{word}'" in sql for word in CONTRACTS) and all(f"'{word}'" in AGREEMENT_GUARDS[5] for word in CONTRACTS)
assert execution.CONTRACT_STEPS == {("drafted", "sent_outside"), ("sent_outside", "signed")}
# A digest is 64 lowercase hex characters; a currency is three capital letters.
assert execution.HEX == r"^[0-9a-f]{64}$" and pattern(execution.LineBody, "consent_digest") == execution.HEX
assert pattern(execution.LineBody, "fee_currency") == "^[A-Z]{3}$"


def longest(table, column):
    """The longest value the application writes, by the request models and the vocabularies of the agreement tables."""
    if column == "contract":
        return max(map(len, CONTRACTS)), "contract vocabulary"
    if column in ("consent_form", "fee_unit", "fee_amount"):
        return limit(execution.LineBody, column), "LineBody max_length"
    if column == "fee_currency":
        return 3, "pattern ^[A-Z]{3}$"
    if column == "request_key":
        return limit(execution.AddLine, column), "AddLine"
    if column in ("id", "tenant_id", "brief_id", "prospect_id", "agreement_id", "author_id", "approver_id"):
        return 36, "uuid"
    if column in ("request_digest", "digest", "consent_digest"):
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
