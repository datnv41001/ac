"""Run 74, read-only: the database layer of the four sandbox modules as the LAB holds it, read from the catalogs (`pg_class`,
`pg_policies`, `information_schema.triggers`, the role grants) with the runtime role of the lab. The DSN comes from the
environment and is never printed. The numbers of the threat model are these, not counts made from the migration text.
Usage: r74_catalog.py <tables json> <out json>   (run with the lab environment loaded)"""
import json
import os
import sys
from pathlib import Path

import sqlalchemy as sa

tables, out = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2])
engine = sa.create_engine(os.environ["DATABASE_URL"])
result = {"tables": {}, "policies": [], "triggers": [], "table_grants": [], "column_grants": [], "functions": []}
with engine.connect() as db:
    rows = db.execute(sa.text("select c.relname, c.relrowsecurity, c.relforcerowsecurity from pg_class c join pg_namespace n on n.oid=c.relnamespace "
                              "where n.nspname='public' and c.relkind='r' and c.relname = any(:t) order by 1"), {"t": tables}).all()
    result["tables"] = {name: {"rls": bool(rls), "forced": bool(forced)} for name, rls, forced in rows}
    for row in db.execute(sa.text("select tablename, policyname, cmd, roles::text, qual, with_check from pg_policies where schemaname='public' "
                                  "and tablename = any(:t) order by 1, 2"), {"t": tables}).all():
        result["policies"].append({"table": row[0], "name": row[1], "for": row[2], "roles": row[3], "using": " ".join((row[4] or "").split()), "check": " ".join((row[5] or "").split())})
    for row in db.execute(sa.text("select event_object_table, trigger_name, action_timing, event_manipulation from information_schema.triggers "
                                  "where event_object_schema='public' and event_object_table = any(:t) order by 1, 2, 4"), {"t": tables}).all():
        result["triggers"].append({"table": row[0], "name": row[1], "timing": row[2], "event": row[3]})
    for row in db.execute(sa.text("select table_name, privilege_type from information_schema.role_table_grants where grantee='amc_runtime' "
                                  "and table_name = any(:t) order by 1, 2"), {"t": tables}).all():
        result["table_grants"].append({"table": row[0], "privilege": row[1]})
    for row in db.execute(sa.text("select table_name, column_name, privilege_type from information_schema.role_column_grants where grantee='amc_runtime' "
                                  "and table_name = any(:t) order by 1, 2, 3"), {"t": tables}).all():
        result["column_grants"].append({"table": row[0], "column": row[1], "privilege": row[2]})
    for row in db.execute(sa.text("select p.proname, p.proconfig::text, pg_get_userbyid(p.proowner) from pg_proc p where p.pronamespace='amc_acl'::regnamespace "
                                  "and p.proname = any(:f) order by 1"), {"f": ["authenticated_actor", "member_role", "client_scope"]}).all():
        result["functions"].append({"name": row[0], "config": row[1], "owner": row[2]})
    result["role"] = db.execute(sa.text("select current_user")).scalar()
    result["schema_version_rows"] = [list(row) for row in db.execute(sa.text("select table_name from information_schema.tables where table_schema='amc_acl' "
                                                                             "and table_name in ('support_versions','commercial_versions','billing_versions','influence_versions') order by 1")).all()]
result["counts"] = {"tables": len(result["tables"]), "tables_rls_forced": sum(1 for t in result["tables"].values() if t["rls"] and t["forced"]),
                    "tables_rls_not_forced": sorted(n for n, t in result["tables"].items() if t["rls"] and not t["forced"]),
                    "tables_without_rls": sorted(n for n, t in result["tables"].items() if not t["rls"]), "policies": len(result["policies"]),
                    "policies_by_table": {t: sum(1 for p in result["policies"] if p["table"] == t) for t in sorted(result["tables"])},
                    "triggers": len({(t["table"], t["name"]) for t in result["triggers"]})}
out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
engine.dispose()
print(json.dumps({"role": result["role"], "counts": result["counts"], "version_rows": result["schema_version_rows"], "helper_functions": [f["name"] for f in result["functions"]]}, ensure_ascii=False))
