import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8")
for old, new in (
    ('LOST = "test_a_database_failure_of_another_kind_is_not_a_refusal_on_"\n',
     'LOST = "test_a_database_failure_of_another_kind_is_not_a_refusal_"\nLOST_RATE, LOST_ISSUE, LOST_VOID = LOST + "on_a_rate", LOST + "on_an_issue", LOST + "on_a_void"\n'),
    ('LOST + "rate", [],', 'LOST_RATE, [],'), ('LOST + "issue", [],', 'LOST_ISSUE, [],'), ('LOST + "void", [],', 'LOST_VOID, [],'),
    ('("race", RACE, []), ("lost-issue", LOST + "issue", [])', '("race", RACE, []), ("lost-issue", LOST_ISSUE, [])'),
    ('{"name": "add_tax_rate", "old": "db.rollback()", "new": "db.rollback()"}', '{"name": "add_tax_rate", "old": "created = True", "new": "created = True"}'),
):
    assert text.count(old) == 1, (text.count(old), old[:50])
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("driver patched: test names with their articles; the control's text stands once in add_tax_rate")
