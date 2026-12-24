# r122m_sqlcontract.py — run 122 (main session, read-only, no lab): compare the signatures of the amc_acl functions that
# migration 004 defines with the way the Python layer and the tests call them: a call «SELECT amc_acl.f(:a, :b, …)» passes
# its binds by position, so the number of binds must equal the number of parameters and their order must follow the SQL
# order (the SQL names carry the prefix p_); a positional call must give at least the parameters without a default.
# Functions of other migrations are not compared. Usage: r122m_sqlcontract.py <clone>
import pathlib
import re
import sys

C = pathlib.Path(sys.argv[1])
SQL = (C / "migrations/billing/004_payments.sql").read_text(encoding="utf-8")
HEAD = re.compile(r"CREATE (?:OR REPLACE )?FUNCTION\s+(?:amc_acl\.(\w+))\s*\((.*?)\)\s*RETURNS\s+", re.S | re.I)


def split_args(text):
    out, depth, cur, quote = [], 0, "", None
    for ch in text:
        if quote:
            cur += ch
            if ch == quote:
                quote = None
            continue
        if ch in "'\"":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


signatures = {}
for m in HEAD.finditer(SQL):
    pl = split_args(m.group(2))
    signatures[m.group(1)] = ([re.match(r"(\w+)", p).group(1) for p in pl], [bool(re.search(r"\bDEFAULT\b", p, re.I)) for p in pl], pl)
print(f"functions of 004 parsed: {len(signatures)}")
problems, checked = [], 0
CALL = re.compile(r"amc_acl\.(\w+)\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)", re.S)
for folder in ("app", "tests"):
    for path in sorted((C / folder).rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for m in CALL.finditer(text):
            name = m.group(1)
            if name not in signatures:
                continue
            if '"' in m.group(2) or "'" in m.group(2) or "INSERT" in m.group(2).upper():
                continue  # not a call of the function: prose or a literal that merely names it
            names, defaults, pl = signatures[name]
            args = split_args(m.group(2))
            where = f"{path.relative_to(C).as_posix()}:{text.count(chr(10), 0, m.start()) + 1}"
            if args and all(a.startswith(":") for a in args):
                given = [a[1:] for a in args]
                ok = [g.lstrip("p_") if g not in names else g for g in given] == [n[2:] if n.startswith("p_") else n for n in names] or given == names
                ok = ok or [g[2:] if g.startswith("p_") else g for g in given] == [n[2:] if n.startswith("p_") else n for n in names]
                kind = f"named binds in SQL order {given}"
            else:
                ok = len(names) - sum(defaults) <= len(args) <= len(names)
                kind = f"{len(args)} positional arguments"
            checked += 1
            if not ok:
                problems.append(where)
            print(f"  {'OK ' if ok else 'BAD'} {where}: {name} — {kind} for {len(names)} parameters")
print(f"call sites checked: {checked} | problems: {len(problems)} {problems}")
print("returns:", {n: ' '.join(re.search(rf"FUNCTION\s+amc_acl\.{n}\s*\(.*?\)\s*RETURNS\s+(\S+)", SQL, re.S).group(1).split()) for n in signatures})
sys.exit(1 if problems else 0)
