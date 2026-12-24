"""Run 116: add the artefacts of a first record whose draft the lab refused to the rehearsal workspace (fictitious content in the
shapes of the real logs): the draft fingerprint goes into the stub lock file before the final one, the append log of the draft,
the two red lab logs, the reinstall log.
Usage: r116_rehearse_draft.py <W>"""
import hashlib
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
WS = W / "tmp" / "r116-w"
lock_path = WS / "stubs" / "registry-runtime.lock.json"
lock = json.loads(lock_path.read_text(encoding="utf-8"))
keys = list(lock["fingerprints"])
final = keys[-1]
FPD = hashlib.sha256(b"r116 rehearsal: fictitious draft fingerprint of no real code").hexdigest()
entry = lock["fingerprints"].pop(final)  # the setup put the final (fictitious) fingerprint last; the draft goes before it
lock["fingerprints"][FPD] = entry
lock["fingerprints"][final] = entry
assert list(lock["fingerprints"])[-2:] == [FPD, final] and len(lock["fingerprints"]) == 218, list(lock["fingerprints"])[-2:]
lock_path.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59b-fp-append-1.out").write_text(
    "python                     : cpython-3.12.16\nfingerprint                : " + FPD + "\nalready recorded           : False\nRESULT: APPROVABLE\n"
    "recorded " + FPD + " for cpython-3.12.16 with 14 adapter digests\nRESULT: APPROVED\nRecord this fingerprint, the commit and the reason in the development ledger.\n", encoding="utf-8", newline="\n")
HEAD = "tree 3c1f9e2a4b7d uncommitted=8 | AD-59 part one, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started 23:55:10 on 2026-12-15\n"
(WS / "logs" / "AD-59b-lab-0-red.log").write_text(HEAD + "collected 24 items\n........FFFFFF.................\n7 failed, 17 passed in 27.70s\npytest exit=1\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59b-lab-1-2-red.log").write_text(HEAD + "collected 24 items\n............F.........F.\n2 failed, 22 passed in 29.00s\npytest exit=1\n", encoding="utf-8", newline="\n")
(WS / "logs" / "AD-59b-lab-reinstall.log").write_text(
    "synthetic test rows the lab arm wrote through the draft into billing_tax_rates, removed with it: 8\n"
    "synthetic test rows the lab arm wrote through the draft into billing_invoices, removed with it: 0\n"
    "synthetic test rows the lab arm wrote through the draft into billing_invoice_lines, removed with it: 0\n"
    "billing versions now: [(1,)]\n", encoding="utf-8", newline="\n")
print(f"draft artefacts added: draft fingerprint {FPD[:12]}, final {final[:12]}, {len(lock['fingerprints'])} keys")
