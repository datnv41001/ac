"""Fixes after reading the first dry-run preview of run 44: the cumulative count of routes closed by reason, and a repeated clause in brief field 6."""
import ast, sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
pairs = [
    ('"routes_tested": C["routes_tested"], "routes_reasoned": C["routes_reasoned"],',
     '"routes_tested": C["routes_tested"], "routes_reasoned": C["routes_reasoned"], "reasoned_after": P["routes_reasoned"] + C["routes_reasoned"],'),
    ('"Dòng 3 sau lượt {T[run]}: {X[swept_after]} thao tác có phép thử, {X[routes_reasoned]} thao tác đóng bằng lý do,',
     '"Dòng 3 sau lượt {T[run]}: {X[swept_after]} thao tác có phép thử, {X[reasoned_after]} thao tác đóng bằng lý do,'),
    ('"Tiến độ lượt {at}: dòng 3 có {X[swept_after]} thao tác có phép thử và {X[routes_reasoned]} thao tác đóng bằng lý do;',
     '"Tiến độ lượt {at}: dòng 3 có {X[swept_after]} thao tác có phép thử và {X[reasoned_after]} thao tác đóng bằng lý do;'),
    ('thao tác nhận mã từ thân, {X[routes_reasoned]} thao tác đóng bằng lý do (`knowledge/revisions`',
     'thao tác nhận mã từ thân, {X[reasoned_after]} thao tác đóng bằng lý do (`knowledge/revisions`'),
    ('WORK = ("nhóm không gian làm việc của dòng 3 ({X[group_routes]} route): ba route có phép thử âm trong `{TEST}` (`{C[code]}`)"\n        " — {X[group_fields]} trường mã xếp theo cách tra trong handler: {X[tested]} trường có phép thử, {X[reasoned]} trường ghi lý do")',
     'WORK_HEAD = "nhóm không gian làm việc của dòng 3 ({X[group_routes]} route): ba route có phép thử âm trong `{TEST}` (`{C[code]}`)"\nWORK = WORK_HEAD + " — {X[group_fields]} trường mã xếp theo cách tra trong handler: {X[tested]} trường có phép thử, {X[reasoned]} trường ghi lý do"'),
    ('"6. Scope": ("Lượt {at} ngày {T[today]}: " + WORK + " — {X[tested]} trường mã có phép thử, {X[reasoned]} trường ghi lý do ở ma trận. " + sentence(CLOSED) + ". "',
     '"6. Scope": ("Lượt {at} ngày {T[today]}: " + WORK_HEAD + " — {X[group_fields]} trường mã xếp theo cách tra trong handler: {X[tested]} trường có phép thử, {X[reasoned]} trường ghi lý do ở ma trận. " + sentence(CLOSED) + ". "'),
]
for old, new in pairs:
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
lines = text.split("\n")
hits = [i for i, row in enumerate(lines) if row.startswith("out.write_text(json.dumps(spec")]
assert len(hits) == 1, hits
guards = [
    'assert "{X[routes_reasoned]} thao tác đóng bằng lý do" not in json.dumps(spec, ensure_ascii=False), "the count of routes closed by reason is cumulative"',
    'assert (X["swept_after"], X["reasoned_after"], X["not_applied"], X["partial_routes"], X["unswept_after"]) == (28, 2, 1, 1, 7), X',
]
lines[hits[0]:hits[0]] = guards
text = "\n".join(lines)
ast.parse(text)
path.write_text(text, encoding="utf-8", newline="")
print("fixed", len(pairs), "+ guards")
