# r122m_patch_records5c.py — run 122 (main session): the rehearsal setup writes a placeholder for the read of the lab's billing
# version AFTER the migrate when no real read exists (the closing now requires that read: the lab must answer version 4).
# Idempotent. Usage: r122m_patch_records5c.py
import pathlib

T = pathlib.Path(__file__).resolve().parent
p = T / "r122_rehearse_setup.py"
text = p.read_text(encoding="utf-8")
OLD = '    out.append("lab version reads: copies of the real read before the lock stand for both reads of the lock phase")\n'
NEW = OLD + r'''if not (WS / "logs" / f"{LB}-labver-after-migrate.out").exists():  # patch 5c: the closing requires the read after the migrate
    (WS / "logs" / f"{LB}-labver-after-migrate.out").write_text(
        f"read at {LOCK_AT} on {TODAY} | one SELECT on amc_acl.billing_versions (lab, env sourced; no DSN printed)\nbilling_versions [1, 2, 3, 4]\n",
        encoding="utf-8", newline="\n")
    out.append("lab version read after the migrate: placeholder billing_versions [1, 2, 3, 4] (the real run reads the lab under the lock)")
'''
if "patch 5c:" in text:
    print("patch 5c: already applied")
else:
    assert text.count(OLD) == 1, text.count(OLD)
    text = text.replace(OLD, NEW)
    compile(text, "r122_rehearse_setup.py", "exec")
    p.write_text(text, encoding="utf-8", newline="\n")
    print("patch 5c applied to r122_rehearse_setup.py")
