"""Run 109: every varchar column of the outcome table (migrations/influence/006_outcomes.sql and the columns that
007_withdrawal.sql adds) next to the longest value the code can write.
Usage (cwd = repo): python r109_widths.py <path to 006_outcomes.sql> <path to 007_withdrawal.sql>"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())

from app import influence_execution as execution

base, step = (Path(name).read_text(encoding="utf-8") for name in sys.argv[1:3])
columns = {}
head = re.search(r"CREATE TABLE public\.influence_outcomes \(", base)
assert head, "the base migration must create the outcome table"
for line in base[head.start():].splitlines():
    m = re.match(r"\s*(\w+) varchar\((\d+)\)", line)
    if m:
        columns[m[1]] = int(m[2])
added = []
for line in step.splitlines():
    m = re.match(r"\s*ADD COLUMN (\w+) varchar\((\d+)\)", line)
    if m:
        columns[m[1]] = int(m[2])
        added.append(m[1])
assert added == ["withdraw_reason", "withdrawn_by"], added


def limit(model, field):
    for meta in model.model_fields[field].metadata:
        if hasattr(meta, "max_length"):
            return meta.max_length
    return None


check = re.search(r"ADD CONSTRAINT influence_outcomes_status CHECK \(status IN \(([^)]*)\)\)", step).group(1)
STATES = tuple(re.findall(r"'(\w+)'", check))
assert STATES == ("declared", "reconciled", "withdrawn"), STATES
assert "ADD CONSTRAINT influence_outcomes_withdraw_reason" in step and "BETWEEN 1 AND 240" in step and limit(execution.WithdrawOutcome, "reason") == 240
assert limit(execution.WithdrawOutcome, "reason") == int(re.search(r"withdraw_reason varchar\((\d+)\)", step).group(1))


def longest(column):
    """The longest value the application writes, by the request models and the vocabularies of the outcome table."""
    if column == "status":
        return max(map(len, STATES)), "status vocabulary of version 7"
    if column in ("post_address", "source", "request_key"):
        return limit(execution.OutcomeBody, column), f"OutcomeBody max_length of {column}"
    if column == "withdraw_reason":
        return limit(execution.WithdrawOutcome, "reason"), "WithdrawOutcome max_length of reason (trimmed first)"
    if column in ("id", "tenant_id", "brief_id", "prospect_id", "draft_id", "author_id", "reconciled_by", "withdrawn_by"):
        return 36, "uuid"
    if column == "request_digest":
        return 64, "sha256 hex"
    if column == "receipt_digest":
        return len("ab" * 32), "ReconcileOutcome pattern: 64 hex digits"
    return None, "no rule found"


bad = 0
print(f"varchar columns of influence_outcomes: {len(columns)} (added by version 7: {', '.join(added)})")
for column, width in columns.items():
    value, rule = longest(column)
    ok = value is not None and value <= width
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} | influence_outcomes.{column:16s} | width {width:3d} | longest written {value!s:4s} | {rule}")
print(f"BAD widths: {bad}")
sys.exit(1 if bad else 0)
