"""Run 124, main session: repair 1 of the migration text. The scratch rehearsal of 19:19 (AD-59j-scratch-publish-1.log) refused
005_refund_note.sql with «function result type must be specified»: the generator r124m_code.py replaced the whole header
«CREATE FUNCTION amc_acl.billing_refund_step() RETURNS trigger» by a CREATE OR REPLACE without the result type. This script
puts «RETURNS trigger» back in the generator (so the tool and its product agree) and in the file of the clone, then proves by
a check run of the generator that the dry text and the file of the clone are the same text. Line endings (CRLF) are kept.
Applied once (marker tmp/r124m-fix1.marker).   Usage: r124m_fix1.py <clone> <W tmp>"""
import subprocess
import sys
from pathlib import Path

C, T = Path(sys.argv[1]), Path(sys.argv[2])
MARK = T / "r124m-fix1.marker"
assert not MARK.exists(), "the repair was already applied"
BAD = "CREATE OR REPLACE FUNCTION amc_acl.billing_refund_step()\n"
GOOD = "CREATE OR REPLACE FUNCTION amc_acl.billing_refund_step() RETURNS trigger\n"

p = C / "migrations/billing/005_refund_note.sql"
raw = p.read_bytes().decode("utf-8")
assert "\r\n" in raw and raw.count(BAD) == 0 and raw.count(BAD.rstrip("\n")) == 1, (raw.count(BAD), raw.count(BAD.rstrip("\n")))
p.write_bytes(raw.replace(BAD.rstrip("\n"), GOOD.rstrip("\n")).encode("utf-8"))
print("clone file repaired")

g = T / "r124m_code.py"
s = g.read_text(encoding="utf-8")
OLD = 'step = step.replace(STEP_OLD, "CREATE OR REPLACE FUNCTION amc_acl.billing_refund_step()").replace('
NEW = 'step = step.replace(STEP_OLD, "CREATE OR REPLACE FUNCTION amc_acl.billing_refund_step() RETURNS trigger").replace('
assert s.count(OLD) == 1, s.count(OLD)
g.write_text(s.replace(OLD, NEW), encoding="utf-8", newline="\n")
print("generator repaired")

(T / "r124m-code-dry-migration.sql").unlink()
run = subprocess.run([sys.executable, "-X", "utf8", str(g), str(C), str(T), "check"], capture_output=True, text=True, encoding="utf-8")
print("generator check exit", run.returncode, "|", (run.stdout + run.stderr).strip().splitlines()[-1])
dry = (T / "r124m-code-dry-migration.sql").read_bytes()
assert dry == p.read_bytes(), "the dry text and the file of the clone differ"
assert dry.count(b"RETURNS trigger") == 1 and dry.count(b"SECURITY DEFINER") == 1
print("dry text == file of the clone:", len(dry), "bytes")
MARK.write_text("repair 1 applied\n", encoding="utf-8")
