# r122m_sqlbalance.py — run 122 (main session, read-only, no lab): mechanical checks of the PL/pgSQL of migration 004 before
# its first execution. Per function, with comments and string literals removed: IF .. END IF, LOOP .. END LOOP and
# BEGIN .. END must balance (a keyword inside END IF / END LOOP is not a new block; the function may end with «END $$;»,
# the style of 003 that ran on the lab), parentheses must balance; every SECURITY DEFINER function must pin search_path;
# no declared variable may carry the name of a column of the four new tables (ambiguity lesson of run 116).
# Usage: r122m_sqlbalance.py <clone>
import pathlib
import re
import sys

C = pathlib.Path(sys.argv[1])
SQL = (C / "migrations/billing/004_payments.sql").read_text(encoding="utf-8")
HEAD = re.compile(r"CREATE (?:OR REPLACE )?FUNCTION\s+(amc_acl\.(\w+))\s*\((.*?)\)\s*RETURNS\s+([^$]*?)\$\$(.*?)\$\$", re.S | re.I)


def clean(body):
    body = re.sub(r"--[^\n]*", " ", body)
    return re.sub(r"'(?:[^']|'')*'", "''", body)


columns = set()
for m in re.finditer(r"CREATE TABLE\s+(?:IF NOT EXISTS\s+)?(?:\w+\.)?(\w+)\s*\((.*?)\n\);", SQL, re.S | re.I):
    for line in m.group(2).split("\n"):
        mm = re.match(r"\s*(\w+)\s+(?:varchar|text|integer|bigint|boolean|timestamptz|numeric|jsonb|smallint|date)\b", line, re.I)
        if mm and mm.group(1).lower() not in ("constraint", "primary", "unique", "check", "foreign"):
            columns.add(mm.group(1).lower())
print(f"tables parsed: {len(re.findall(r'CREATE TABLE', SQL, re.I))} | columns of the new tables: {len(columns)}")
problems, rows = [], []
rows.append(f"{'function':32} {'IF':>3} {'END':>3} {'LOOP':>4} {'END':>3} {'BEG':>3} {'END':>3} {'()':>3} {'\"':>3} definer path names_like_columns")
for m in HEAD.finditer(SQL):
    name, tail, body = m.group(2), m.group(4), clean(m.group(5))
    n_endif = len(re.findall(r"\bEND IF\b", body, re.I))
    n_if = len(re.findall(r"\bIF\b", body, re.I)) - n_endif
    n_endloop = len(re.findall(r"\bEND LOOP\b", body, re.I))
    n_loop = len(re.findall(r"\bLOOP\b", body, re.I)) - n_endloop
    n_begin = len(re.findall(r"\bBEGIN\b", body, re.I))
    n_end = len(re.findall(r"\bEND\b(?!\s+(?:IF|LOOP|CASE)\b)", body, re.I)) - len(re.findall(r"\bCASE\b", body, re.I))  # a SQL CASE expression ends with a plain END
    n_case = len(re.findall(r"\bCASE\b", body, re.I)) - len(re.findall(r"\bEND CASE\b", body, re.I))
    paren = body.count("(") - body.count(")")
    quote = body.count("'") % 2
    definer = "SECURITY DEFINER" in tail.upper()
    path = "search_path" in tail
    head_part = re.split(r"\bBEGIN\b", body, maxsplit=1, flags=re.I)[0]
    declared = []
    for decl in re.findall(r"\bDECLARE\b(.*?)(?=\bBEGIN\b|$)", head_part, re.S | re.I):
        declared += [d.strip().split()[0] for d in decl.split(";") if d.strip()]
    clash = sorted(d for d in declared if d.lower() in columns)
    bad = (n_if != n_endif) or (n_loop != n_endloop) or (n_begin != n_end) or paren != 0 or quote != 0 or (definer and not path) or bool(clash)
    if bad:
        problems.append(name)
    rows.append(f"{name:32} {n_if:3} {n_endif:3} {n_loop:4} {n_endloop:3} {n_begin:3} {n_end:3}  {paren:3} {quote:3} {n_case:4} {'DEF' if definer else '   '} {'path' if path else '----'} {clash if clash else ''}")
print("\n".join(rows))
print(f"functions parsed: {len(HEAD.findall(SQL))} | problems: {len(problems)} {problems}")
print("calls inside the SQL:", {f: len(re.findall(rf"\b{f}\(", SQL)) for f in ("billing_covered", "billing_reconcile")})
print("RLS enable/force:", len(re.findall(r"ENABLE ROW LEVEL SECURITY", SQL, re.I)), len(re.findall(r"FORCE ROW LEVEL SECURITY", SQL, re.I)),
      "| policies:", len(re.findall(r"CREATE POLICY", SQL, re.I)), "| triggers:", len(re.findall(r"CREATE TRIGGER", SQL, re.I)),
      "| dollar quotes:", SQL.count("$$"), "(even)" if SQL.count("$$") % 2 == 0 else "(ODD)")
sys.exit(1 if problems else 0)
