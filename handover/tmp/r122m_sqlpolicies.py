# r122m_sqlpolicies.py — run 122 (main session, read-only, no lab): the policy matrix of the billing line after 004. With
# ENABLE + FORCE ROW LEVEL SECURITY the owner is filtered too, so every table a SECURITY DEFINER function of 004 reads or
# writes needs a policy for the function owner (the migrating role: TO CURRENT_USER at creation time) — the pattern 002 used
# for the owner's read of the periods. Policies are read from 001..004 in file order, DROP POLICY removes, a later
# CREATE of the same name replaces. Usage: r122m_sqlpolicies.py <clone>
import pathlib
import re
import sys

C = pathlib.Path(sys.argv[1])
folder = C / "migrations/billing"
files = sorted(p for p in folder.glob("*.sql") if re.search(r"/00\d_", p.as_posix()) or p.name[:4].isdigit())
print("files:", [p.name for p in files])
policies = {}
for path in files:
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"--[^\n]*", " ", text)
    for m in re.finditer(r"DROP POLICY\s+(?:IF EXISTS\s+)?(\w+)\s+ON\s+(?:[\w]+\.)?(\w+)", text, re.I):
        policies.pop((m.group(2).lower(), m.group(1).lower()), None)
    for m in re.finditer(r"CREATE POLICY\s+(\w+)\s+ON\s+(?:[\w]+\.)?(\w+)(?:\s+FOR\s+(\w+))?(?:\s+TO\s+((?:(?!\b(?:USING|WITH)\b).)+?))?\s+(?=\bUSING\b|\bWITH CHECK\b)", text, re.I | re.S):
        assert "CREATE POLICY" not in m.group(0)[14:], m.group(0)[:120]
        cmd = (m.group(3) or "ALL").upper()
        roles = " ".join((m.group(4) or "PUBLIC").split())
        policies[(m.group(2).lower(), m.group(1).lower())] = (cmd, roles, path.name)
    total = len(re.findall(r"CREATE POLICY", text, re.I))
forced = set()
for path in files:
    text = path.read_text(encoding="utf-8")
    forced |= {t.lower() for t in re.findall(r"ALTER TABLE\s+(?:[\w]+\.)?(\w+)\s+FORCE ROW LEVEL SECURITY", text, re.I)}
sql4 = (folder / "004_payments.sql").read_text(encoding="utf-8")
used = sorted({t.lower() for t in re.findall(r"\b(?:FROM|JOIN|UPDATE|INTO)\s+public\.(\w+)", sql4, re.I)})
print(f"tables 004 reads or writes: {used}")
print("table | FORCE RLS | policies: name [file] cmd -> roles")
for table in used:
    rows = sorted((k[1], v) for k, v in policies.items() if k[0] == table)
    print(f"{table} | {'FORCE' if table in forced else 'enable/unknown'} | {len(rows)} policies")
    for name, (cmd, roles, fname) in rows:
        print(f"    {name} [{fname}] {cmd} -> {roles}")
    owner = [name for name, (cmd, roles, fname) in rows if "CURRENT_USER" in roles.upper()]
    if table in ("billing_payments", "billing_refunds", "billing_dunning_attempts", "billing_dunning_policies") and not owner:
        print(f"    !! no policy for the owner on {table}")
