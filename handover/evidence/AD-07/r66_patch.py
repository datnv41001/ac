"""Run 66: wire the commercial module (AGY-03) into the three places every module line needs. Each replacement must match
exactly once; nothing is written if any of them fails.
Usage: r66_patch.py <repo>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
plans = []


def plan(name, old, new):
    path = repo / name
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8")
    if eol == "\r\n":
        text = text.replace("\r\n", "\n")
        assert "\r" not in text
    assert text.count(old) == 1, (name, text.count(old), old[:60])
    plans.append((path, text.replace(old, new), eol))


plan("migrations/apply.py",
     '            raise ValueError("Unsupported support desk schema version")\n',
     '            raise ValueError("Unsupported support desk schema version")\n'
     '        # The commercial module is an independent line with its own version table, like the support desk.\n'
     '        if not conn.execute("SELECT to_regclass(\'amc_acl.commercial_versions\')").fetchone()[0]:\n'
     '            conn.execute((HERE / "commercial" / "001_sow.sql").read_text(encoding="utf-8"))\n'
     '        if conn.execute("SELECT version FROM amc_acl.commercial_versions ORDER BY version").fetchall() != [(1,)]:\n'
     '            raise ValueError("Unsupported commercial schema version")\n')
plan("app/database.py",
     '            raise RuntimeError("Run the migration publisher to install the support desk")\n',
     '            raise RuntimeError("Run the migration publisher to install the support desk")\n'
     '        # The commercial module keeps its own version table; a partial install must not start.\n'
     '        from migrations.commercial_contract import commercial_installed\n'
     '        if not commercial_installed(conn):\n'
     '            raise RuntimeError("Run the migration publisher to install the commercial module")\n')
main = (repo / "app" / "main.py").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
imports = [n for n, line in enumerate(main) if line.startswith("from .") and " import router as " in line]
after = next(n for n in imports if main[n].split()[1] > ".commercial")
plan("app/main.py", main[after] + "\n", "from .commercial import router as commercial_router\n" + main[after] + "\n")
plan("app/main.py", "app.include_router(support_router)\n", "app.include_router(support_router)\napp.include_router(commercial_router)\n")
for path, text, eol in plans:
    path.write_bytes(text.replace("\n", eol).encode("utf-8"))
print("patched", sorted({path.relative_to(repo).as_posix() for path, _, _ in plans}), "| inserted the import before", main[after][:50])
