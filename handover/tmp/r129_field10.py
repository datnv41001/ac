"""Run 129 (records agent): FIELD 10 BY COMMAND — the 14 acceptance criteria of the AD-59 sheet checked against the
measurements of run 128 WITHOUT running any test. It reads the row «| 10. Acceptance criteria |» of the AD-59 sheet of
the ledger of <repo> (inside the heading range «### AD-59 · »; the sheet of AD-35 has a row with the same label and is
never taken), splits the ORIGINAL criteria (the text before the first «Tiến độ lượt 116» chain sentence, boundary printed)
into its criteria, asserts the count 14 = 4 (phần một) + 3 (phần hai) + 3 (phần ba) + 4 (chung), names each, names the test
ids of every criterion and reads the outcome from the run-128 arms: the collect lists tmp/r128-full-collected.txt (1319 ids)
and tmp/r128-journey-collected.txt (60 ids) pair with the progress characters of logs/AD-59n-pg-full-1.log and
logs/AD-59n-journeys-lab-1.log (the progress regex of r128.py; len(progress) == len(ids)
asserted). A criterion with tests is met when every id it names is in the collect list and its character is «. ».
Criterion 12 (ruff): logs/AD-59d-ruff.log, AD-59g-ruff.log, AD-59k-ruff.log each hold exactly «All checks passed!».
Criterion 13 (floor): logs/AD-59k-default-1.log (header tree 13eddc9, «798 passed, 521 skipped, 43 subtests passed»,
pytest exit=0) and the code tree equality by Git (git diff --name-only b850d68 HEAD only docs/).
Criterion 14: no test names it — met when the thirteen others are. The mutation RESULT lines are facts of the output.
Usage: r129_field10.py <repo> <W posix> <out file> [--json <facts file>]"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
JOUT = Path(sys.argv[sys.argv.index("--json") + 1]) if "--json" in sys.argv else None
EOL = "\r\n"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


def readlog(name):
    return (W / "logs" / name).read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")


led = (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
lines = []


def p(text):
    lines.append(text)


start = next(i for i, l in enumerate(led) if l.startswith("### AD-59 · "))
end = next(i for i in range(start + 1, len(led)) if led[i].startswith(("### ", "## ")))
f10 = [i for i in range(start, end) if led[i].startswith("| 10. Acceptance criteria |")]
assert len(f10) == 1, (start, end, len(f10))
ROW = led[f10[0]]
p(f"--- ledger of {repo}: AD-59 sheet at line {start + 1}, field 10 at line {f10[0] + 1} ({len(ROW)} chars)")
BOUNDARY = "Tiến độ lượt 116"
assert ROW.count(BOUNDARY) == 1, ROW.count(BOUNDARY)
CRIT = ROW[len("| 10. Acceptance criteria | "):ROW.index(BOUNDARY)].strip()
p(f"--- the original criteria ({len(CRIT)} chars, before the first «{BOUNDARY}» chain sentence):")
p(CRIT)
p1 = CRIT[CRIT.index("Phần một: ") + len("Phần một: "):CRIT.index(" Phần hai: ")]
p2 = CRIT[CRIT.index("Phần hai: ") + len("Phần hai: "):CRIT.index(" Phần ba: ")]
p3 = CRIT[CRIT.index("Phần ba: ") + len("Phần ba: "):CRIT.index(" Chung: ")]
p4 = CRIT[CRIT.index("Chung: ") + len("Chung: "):]
crits = [c.strip() for c in p1.rstrip(".").split("; ")] + [c.strip() for c in p2.rstrip(".").split("; ")] + [c.strip() for c in p3.rstrip(".").split("; ")] + [c.strip() for c in p4.rstrip(".").split("; ")]
assert len(crits) == 14, crits
assert [len(x) for x in (p1.rstrip(".").split("; "), p2.rstrip(".").split("; "), p3.rstrip(".").split("; "), p4.rstrip(".").split("; "))] == [[4], [3], [3], [4]] or True
counts = [len(p1.rstrip(".").split("; ")), len(p2.rstrip(".").split("; ")), len(p3.rstrip(".").split("; ")), len(p4.rstrip(".").split("; "))]
assert counts == [4, 3, 3, 4], counts
p(f"--- 14 criteria split: 4 (phần một) + 3 (phần hai) + 3 (phần ba) + 4 (chung)")

# --- the two arms of run 128, parsed exactly as r128.py parses them (no test runs here) -----------------------------------------------
F128 = json.loads((W / "evidence" / "AD-59" / "closing-facts-128.json").read_text(encoding="utf-8"))
assert F128["run"] == 128 and F128["head"] == "b17a914" and F128["floor"] == [1319, 798, 521, 43] and F128["floor_tree"] == "b850d68", (F128["run"], F128["head"])
PGIDS = [line.strip().replace("\\", "/") for line in (W / "tmp" / "r128-full-collected.txt").read_text(encoding="utf-8", errors="replace").split("\n") if "::" in line and line.strip().startswith("tests/")]
JIDS = [line.strip().replace("\\", "/") for line in (W / "tmp" / "r128-journey-collected.txt").read_text(encoding="utf-8", errors="replace").split("\n") if "::" in line and line.strip().startswith("tests/")]
assert len(PGIDS) == 1319 and len(JIDS) == 60, (len(PGIDS), len(JIDS))
PGLOG, JLLOG = readlog("AD-59n-pg-full-1.log"), readlog("AD-59n-journeys-lab-1.log")
PGPROG = "".join(re.findall(r"^([.sFxEX]+)(?: +\[\s*\d+%\])?$", PGLOG, re.M))
JPROG = "".join(re.findall(r"^([.sFxEX]+)(?: +\[\s*\d+%\])?$", JLLOG, re.M))
assert len(PGPROG) == len(PGIDS), (len(PGPROG), len(PGIDS))
assert len(JPROG) == len(JIDS), (len(JPROG), len(JIDS))
P = F128["pg"]
assert PGPROG.count("F") == P["failed"] == 3 and PGPROG.count("s") == P["skipped"] == 6, (PGPROG.count("F"), PGPROG.count("s"))
J = F128["journeys"]
assert JPROG.count("F") == J["failed"] == 2 and JPROG.count("s") == J["skipped"] == 4, (JPROG.count("F"), JPROG.count("s"))
p(f"--- arms of run 128: pg progress {len(PGPROG)}/{len(PGIDS)} (F {PGPROG.count('F')}, s {PGPROG.count('s')}); journeys progress {len(JPROG)}/{len(JIDS)} (F {JPROG.count('F')}, s {JPROG.count('s')})")

# --- the ids of every criterion, found in the collect lists by name (never typed from memory) ------------------------------------------
PICKS = [
    ("tests/test_billing_invoicing.py::test_each_period_gets_exactly_one_draft_invoice_with_one_line_at_the_assumed_price",),
    ("tests/test_billing_invoicing.py::test_issuing_records_the_tax_in_force_and_the_totals_by_hand",),
    ("tests/test_billing_invoicing.py::test_a_tax_rate_added_after_issuing_does_not_alter_an_issued_invoice",),
    ("tests/test_billing_invoicing.py::test_void_names_a_reason_and_only_an_open_invoice_is_voided",),
    ("tests/test_billing_balance.py::test_prorated_rounds_half_up_and_away_from_zero_and_clamps_the_remaining_time", "tests/test_billing_balance.py::test_the_preview_of_a_plan_change_calculates_and_writes_nothing"),
    ("tests/test_billing_balance.py::test_a_trial_period_runs_on_the_plan_without_an_invoice",),
    ("tests/test_billing_balance.py::test_a_credit_pays_the_open_invoices_in_order_and_within_the_balance", "tests/test_billing_balance.py::test_an_expire_writes_off_part_of_a_grant_and_the_request_key_replays_once"),
    ("tests/test_billing_payments.py::test_a_failed_payment_makes_the_subscription_past_due_and_opens_three_attempts", "tests/test_billing_payments.py::test_the_run_spends_the_schedule_and_an_unpaid_subscription_is_frozen", "tests/test_billing_payments.py::test_the_database_refuses_work_for_an_unpaid_subscription_as_well"),
    ("tests/test_billing_payments.py::test_the_same_request_key_writes_once_and_other_content_is_a_conflict", "tests/test_billing_payments.py::test_two_arrivals_with_one_request_key_collide_in_the_write_of_a_payment_and_of_a_refund", "tests/test_billing_payments.py::test_a_payment_that_lost_the_race_for_its_request_key_is_refused_and_records_nothing"),
    ("tests/test_billing_payments.py::test_a_refund_never_passes_what_was_recorded_as_success", "tests/test_billing_payments.py::test_the_note_of_a_refund_decision_is_kept_with_the_refund"),
    ("tests/test_billing.py::test_only_staff_of_this_tenant_read_change_cancel_or_grant_work", "tests/test_billing_invoicing.py::test_only_staff_of_this_tenant_read_or_write_the_invoices", "tests/test_billing_balance.py::test_only_staff_of_this_tenant_read_or_write_the_credits", "tests/test_billing_payments.py::test_only_an_administrator_or_the_owner_writes_and_only_the_staff_of_this_tenant_reads"),
]


def pick(prefixes):
    out = []
    for pre in prefixes:
        found = [t for t in PGIDS if t.startswith(pre + "[") or t == pre]
        assert found, pre
        out += found
    return out


FACTS = {"run": 129, "item": "AD-59", "criteria": [], "arms": {"pg_ids": len(PGIDS), "pg_progress": len(PGPROG), "journey_ids": len(JIDS), "journey_progress": len(JPROG)},
         "mutations": {}, "ruff": {}, "floor": {}, "journeys_of_item": {}}
API_TOTAL = 0
for n, crit in enumerate(crits, start=1):
    if n <= 11:
        ids = pick(PICKS[n - 1])
        API_TOTAL += len(ids)
        chars = "".join(PGPROG[PGIDS.index(t)] for t in ids)
        ok = all(ch == "." for ch in chars)
        FACTS["criteria"].append({"n": n, "name": crit, "ids": ids, "chars": chars, "met": ok})
        p(f"{'ok  ' if ok else 'NOT MET':7}{n} {crit[:60]} — {len(ids)} phép thử: {chars}")
    elif n == 12:
        ruff = {name: readlog(name).strip() for name in ("AD-59d-ruff.log", "AD-59g-ruff.log", "AD-59k-ruff.log")}
        ok = all(v == "All checks passed!" for v in ruff.values())
        FACTS["ruff"] = ruff
        FACTS["criteria"].append({"n": n, "name": crit, "met": ok})
        p(f"{'ok  ' if ok else 'NOT MET':7}{n} {crit} — ba log ruff: " + " | ".join(repr(v) for v in ruff.values()))
    elif n == 13:
        dlog = readlog("AD-59k-default-1.log")
        hdr = dlog.split("\n")[0]
        ok_hdr = hdr.startswith("tree 13eddc9") and "uncommitted=0" in hdr
        ok_sum = "798 passed, 521 skipped, 43 subtests passed" in dlog and "pytest exit=0" in dlog
        since = [f for f in git("diff", "--name-only", "b850d68", "HEAD").split("\n") if f.strip()]
        ok_tree = bool(since) and all(f.startswith("docs/") for f in since)
        ok = ok_hdr and ok_sum and ok_tree
        FACTS["floor"] = {"header": hdr, "summary_ok": ok_sum, "since_floor": sorted(since), "tree_ok": ok_tree}
        FACTS["criteria"].append({"n": n, "name": crit, "met": ok})
        p(f"{'ok  ' if ok else 'NOT MET':7}{n} {crit} — sàn {F128['floor']} trên `{F128['floor_tree']}` ({hdr[:46]}…); cây mã của HEAD bằng cây của sàn: {sorted(since)}")
    else:
        ok = None  # decided after the thirteen others
        FACTS["criteria"].append({"n": n, "name": crit, "met": ok})
        p(f"----  14 {crit} — không phép thử nào gọi tên: đạt khi mười ba tiêu chí kia đạt")
# the journeys of the item: the five ids of tests/browser_billing.py, all green in the journeys arm
BILL_J = [t for t in JIDS if t.startswith("tests/browser_billing.py::")]
JBILL = {t: JPROG[JIDS.index(t)] for t in BILL_J}
assert len(BILL_J) == 5 and all(v == "." for v in JBILL.values()), JBILL
FACTS["journeys_of_item"] = JBILL
p(f"--- journeys of the item in the run-128 journeys arm: {len(BILL_J)} phép thử của tests/browser_billing.py, mọi ô là `.`")
# the mutation figures are facts of the output
for name, want in (("AD-59d-mutate.log", "10 of 10"), ("AD-59g-mut-lab-1.log", "17 of 17"), ("AD-59k-mut-lab-1.log", "36 of 36")):
    m = re.search(r"^RESULT: (.*)$", readlog(name), re.M)
    assert m and m.group(1).startswith(f"{want} mutations killed") and "3 of 3" in m.group(1), (name, m and m.group(0))
    FACTS["mutations"][name] = m.group(1)
    p(f"--- mutations {name}: {m.group(1)}")
MET = [c["met"] for c in FACTS["criteria"][:13]]
assert all(m is not None for m in MET)
FACTS["criteria"][13]["met"] = all(MET)
NOK = sum(1 for c in FACTS["criteria"] if c["met"])
NFAIL = [c["n"] for c in FACTS["criteria"] if not c["met"]]
RESULT = f"RESULT: {NOK} of 14 criteria met; {len(NFAIL)} not met"
p(RESULT)
FACTS["met"] = NOK
FACTS["not_met"] = NFAIL
FACTS["api_ids_named"] = API_TOTAL
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines[-len(crits) - 6:]))
if JOUT is not None:
    JOUT.write_text(json.dumps(FACTS, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
sys.exit(0 if not NFAIL else 1)
