"""Run 73, read-only: the inventory the sheet of AD-19 cites, counted by script from the repository (not typed): for each of the four
modules of the stage its migration objects, routes, audit events and test functions; the tables of the whole schema with and without
row-level security in the migrations; the documents and tests that speak of a threat model; the rows of the negative-test matrix that
name a test of the four modules. Output: one JSON file and ASCII counts.
Usage: r73_inventory.py <repo> <out json>"""
import json
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
MODULES = {"support_desk": ("SAA-09", "AD-06"), "commercial": ("AGY-03", "AD-07"), "billing": ("SAA-05", "AD-08"), "influence": ("MKT-14", "AD-09")}
code = {folder: [p for p in (repo / folder).rglob("*") if p.is_file() and p.suffix in (".py", ".sql", ".json", ".js", ".html", ".css")] for folder in ("app", "migrations", "tests", "catalog")}
facts = {"files": {folder: len(group) for folder, group in code.items()}, "modules": {}}
for name, (module, item) in MODULES.items():
    sql = next((repo / "migrations" / name).glob("*.sql"))
    text = sql.read_text(encoding="utf-8")
    app = (repo / "app" / f"{name}.py").read_text(encoding="utf-8")
    test = (repo / "tests" / f"test_{name}.py").read_text(encoding="utf-8")
    tables = [t for t in re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(?:\w+\.)?(\w+)", text) if not t.endswith("_versions")]
    facts["modules"][name] = {
        "module": module, "item": item, "migration": sql.name, "tables": tables, "tables_n": len(tables),
        "policies_n": len(re.findall(r"CREATE POLICY", text)), "triggers_n": len(re.findall(r"CREATE TRIGGER", text)), "functions_n": len(re.findall(r"CREATE (?:OR REPLACE )?FUNCTION", text)),
        "rls_n": len(re.findall(r"ENABLE ROW LEVEL SECURITY", text)), "force_n": len(re.findall(r"FORCE ROW LEVEL SECURITY", text)),
        "routes": re.findall(r"@router\.(get|post|put|patch|delete)\(\"([^\"]*)\"", app),
        "events": sorted(set(re.findall(r'"(' + ("support" if name == "support_desk" else name) + r'\.[a-z_]+)"', app))),
        "tests": re.findall(r"^def (test_\w+)", test, re.M), "guards_n": len(re.findall(r"CREATE TRIGGER", (repo / "app" / f"{name}_models.py").read_text(encoding="utf-8"))) if (repo / "app" / f"{name}_models.py").exists() else 0,
        "prefix": re.search(r'APIRouter\(prefix="([^"]+)"', app).group(1) if re.search(r'APIRouter\(prefix="([^"]+)"', app) else None,
    }
    facts["modules"][name]["routes_n"] = len(facts["modules"][name]["routes"])
    facts["modules"][name]["events_n"] = len(facts["modules"][name]["events"])
all_sql = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in (repo / "migrations").rglob("*.sql"))
created = sorted({t.lower() for t in re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(?:\w+\.)?(\w+)", all_sql)})
enabled = sorted({t.lower() for t in re.findall(r"ALTER TABLE (?:ONLY )?(?:\w+\.)?(\w+) ENABLE ROW LEVEL SECURITY", all_sql)} | {m.lower() for m in re.findall(r"(\w+)\s+ENABLE ROW LEVEL SECURITY", all_sql)})
models = (repo / "app" / "models.py").read_text(encoding="utf-8")
model_tables = sorted(set(re.findall(r"__tablename__\s*=\s*\"(\w+)\"", models)))
facts["schema"] = {"tables_created_in_migrations": len(created), "tables_with_rls_in_migrations": len([t for t in created if t in enabled]),
                   "model_tables": len(model_tables), "model_tables_without_rls": sorted(t for t in model_tables if t not in enabled),
                   "model_tables_with_rls": len([t for t in model_tables if t in enabled])}
words = re.compile(r"threat model|trust boundary|đe dọa|ranh giới tin cậy", re.I)
facts["threat_model"] = {"docs_naming_it": sorted(p.relative_to(repo).as_posix() for p in (repo / "docs").rglob("*.md") if words.search(p.read_text(encoding="utf-8", errors="replace"))),
                         "tests_naming_it": sorted(p.relative_to(repo).as_posix() for p in code["tests"] if words.search(p.read_text(encoding="utf-8", errors="replace"))),
                         "app_naming_it": sum(bool(words.search(p.read_text(encoding="utf-8", errors="replace"))) for p in code["app"])}
matrix = (repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_text(encoding="utf-8")
facts["matrix"] = {"lines_naming_a_test_of_the_four_modules": [line[:60] for line in matrix.split("\n") if re.search(r"test_support_desk|test_commercial|test_billing|test_influence", line)]}
blockers = (repo / "docs" / "SECURITY_AND_GA_BLOCKERS.md").read_text(encoding="utf-8")
facts["blockers"] = {"mandatory_lines": len(re.findall(r"^\d\. (?:Tenant A|Agency A|User-controlled|Agent tool|Failed/revoked|Revoked token|Third-party|Accidental)", blockers, re.M))}
out.write_text(json.dumps(facts, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
for name, m in facts["modules"].items():
    print(f"{name}: tables {m['tables_n']} | policies {m['policies_n']} | triggers {m['triggers_n']} | functions {m['functions_n']} | rls {m['rls_n']} force {m['force_n']} | routes {len(m['routes'])} | events {len(m['events'])} | tests {len(m['tests'])} | sqlite guards {m['guards_n']}")
    print("   routes:", "; ".join(f"{a.upper()} {b}" for a, b in m["routes"]))
    print("   events:", ", ".join(m["events"]))
print("schema:", facts["schema"]["tables_created_in_migrations"], "tables created in migrations,", facts["schema"]["tables_with_rls_in_migrations"], "with RLS;",
      facts["schema"]["model_tables"], "model tables,", facts["schema"]["model_tables_with_rls"], "with RLS;", len(facts["schema"]["model_tables_without_rls"]), "model tables without RLS:",
      ", ".join(facts["schema"]["model_tables_without_rls"]))
print("threat model: docs", len(facts["threat_model"]["docs_naming_it"]), "| tests", len(facts["threat_model"]["tests_naming_it"]), "| app files", facts["threat_model"]["app_naming_it"])
print("matrix lines naming the four modules:", len(facts["matrix"]["lines_naming_a_test_of_the_four_modules"]), "| mandatory lines:", facts["blockers"]["mandatory_lines"])
