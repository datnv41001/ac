"""Run 104, read-only: every criterion of field 10 of the AD-54 sheet against the committed code, the committed test file and the
logs, each by a command (never from memory). Writes crosscheck-104.txt. Usage: r104_crosscheck.py <repo> <W>"""
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
CODE, HEAD = "6dac3ab", "2b99a1a"
TEST = "tests/test_review_lifecycle.py"
NAME = "test_history_keeps_the_order_of_events_that_share_one_clock_tick"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def verdict(name):
    hits = [line.strip() for line in log(name).split("\n") if re.match(r"^\d+ (passed|failed)", line.strip())]
    assert len(hits) == 1, (name, hits)
    return hits[0]


test = git("show", f"{HEAD}:{TEST}")
delivery = git("show", f"{HEAD}:app/delivery.py")
sqlite, lab = "AD-54b-sqlite-1.log", "AD-54b-lab-1.log"
rows = [
    ("the regression test is in the committed test file", test.count(f"def {NAME}(api, delivery, monkeypatch):") == 1),
    ("the test freezes the clock of the module under test", 'monkeypatch.setattr(module, "utcnow", lambda: frozen)' in test),
    ("the test makes ids descend", "count(10**6, -1)" in test),
    ("the test expects comment, comment, then the decision", '== [("comment", "first"), ("comment", "second"), ("approved", "")]' in test),
    ("the test asserts three different stamps", "len(set(stamps)) == len(stamps)" in test),
    ("the committed module defines next_entry_stamp", delivery.count("def next_entry_stamp(db, review):") == 1),
    ("append stamps the entry through next_entry_stamp", "created_at=next_entry_stamp(db, review)))" in delivery),
    ("the advisory lock per review is taken on PostgreSQL", "pg_advisory_xact_lock(hashtextextended(:review,54054))" in delivery),
    ("event_list still orders by created_at then id", "order_by(ReviewEntry.created_at, ReviewEntry.id)" in delivery),
    ("the code did not change between the item commit and HEAD (app, tests, migrations)", git("diff", "--stat", CODE, HEAD, "--", "app", "tests", "migrations").strip() == ""),
    ("the mutation that returns the clock was caught at run 103", verdict("AD-54a-mutation-2.log").startswith("1 failed") and f"{NAME}[sqlite]" in log("AD-54a-mutation-2.log")),
    ("the default suite of run 103 on the clean tree of the item commit: 0 failed, 759 passed", verdict("AD-54a-default.log").startswith("759 passed") and "pytest exit=0" in log("AD-54a-default.log")
     and log("AD-54a-default.log").split("\n")[0].startswith(f"tree {CODE} uncommitted=0 |")),
    ("today: the whole file on SQLite on the committed tree", verdict(sqlite) == "7 passed, 10 skipped in 20.15s" and "pytest exit=0" in log(sqlite) and log(sqlite).split("\n")[0].startswith(f"tree {HEAD} uncommitted=0 |")),
    ("today: the whole file on the PostgreSQL lab on the committed tree", verdict(lab).startswith("17 passed") and "pytest exit=0" in log(lab) and log(lab).split("\n")[0].startswith(f"tree {HEAD} uncommitted=0 |")),
    ("today: the runtime fingerprint check is APPROVED", "RESULT: APPROVED" in log("AD-54b-fp-check.out")),
]
out = [f"Cross-check of field 10 of the AD-54 sheet, run 104, HEAD {HEAD}, item commit {CODE} (read-only; every line comes from a command)."]
out += [f"{'ok' if ok else 'FAILED'} {n}: {name}" for n, (name, ok) in enumerate(rows, 1)]
out += [f"verdicts: SQLite «{verdict(sqlite)}»; PostgreSQL lab «{verdict(lab)}»; default suite of run 103 «{verdict('AD-54a-default.log')}»; mutation 2 of run 103 «{verdict('AD-54a-mutation-2.log')}».",
        f"RESULT: CROSSCHECK {sum(ok for _, ok in rows)}/{len(rows)}"]
(W / "evidence" / "AD-54" / "crosscheck-104.txt").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("\n".join(out))
