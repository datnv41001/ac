"""Evidence of run 75 without the bulk of the logs: the pre-lock checks, the lock, the reading test (red, then green on both branches),
the four modules' test files on SQLite and on the lab, ruff, the default suite (header, verdict, end), the automation copy (the
schedule reported paused again), the model, the closing dry runs (one provisional while the suite ran, one with the real numbers),
the real write, the document shape check, the guard, the release, the token scan, the time labels and the read-back spot check.
Anything that looks like a DSN, a token, a password, a UUID or a long hex value other than the recorded fingerprints and commit
hashes is redacted before writing.
Usage: r75_lines.py <W> <out>"""
import re
import sys
from pathlib import Path

W, out = Path(sys.argv[1]), Path(sys.argv[2])
keep = []


def lines(name):
    path = W / "logs" / name
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").split("\n") if path.exists() else []


def verdicts(name, limit=3):
    picked = [line for line in lines(name) if re.search(r"^\d+ (passed|failed)|^=+ \d+ passed|^ERROR|^(AssertionError|TypeError|KeyError|ValueError|IndexError|AttributeError|SyntaxError|FileNotFoundError)", line)]
    return [f"{name}: " + " | ".join(part.strip()[:230] for part in picked[:limit])]


keep += ["PRE-LOCK CHECKS (read-only), THEN THE LOCK"]
keep += ["AD-19c-prelock.log:"] + [line[:200] for line in lines("AD-19c-prelock.log") if line.strip()]
keep += ["AD-19c-lock.txt:"] + [line[:200] for line in lines("AD-19c-lock.txt") if line.strip()]
keep += ["", "THE READING TEST OF THE MATRIX SECTION: RED BEFORE THE SECTION EXISTED, GREEN ON SQLITE AND WITH THE POSTGRESQL BRANCH"]
for name in ("AD-19c-red.log", "AD-19c-green.log", "AD-19c-green-pg.log"):
    keep += verdicts(name)
keep += ["", "THE FOUR MODULES' TEST FILES ON SQLITE AND ON THE LAB (verbose, so that every test is named; measured for the ten rows of the matrix)"]
for name in ("AD-19c-four-sqlite.log", "AD-19c-four-pg.log"):
    keep += [name + ":"] + [line[:200] for line in lines(name) if re.search(r"^(tree|started|ended|pytest exit)|^=+ \d+ passed|^FAILED|^ERROR", line)]
keep += [name + ": the ten cited tests"] + [f"{line.split(' ')[0]} {line.split(' ')[1]}" for name in ("AD-19c-four-pg.log",) for line in lines(name)
                                                 if re.search(r"::(test_only_this_tenant_and_this_client_see_or_change_an_incident|test_only_this_tenant_and_this_client_see_change_or_sign_a_statement_of_work|test_only_staff_of_this_tenant_read_change_cancel_or_grant_work|test_only_staff_write_and_only_the_contact_of_this_client_reads_and_approves|test_a_client_of_another_tenant_named_in_the_body_cannot_receive_a_statement_of_work|test_every_staff_write_leaves_one_audit_event_and_a_replay_leaves_none|test_every_staff_write_leaves_one_audit_event_and_a_client_approval_leaves_none|test_a_plan_change_and_a_cancellation_reconcile_the_entitlement_before_work_is_granted|test_a_price_or_scope_change_forces_a_new_signoff_of_the_current_revision|test_the_client_approves_rights_claims_and_statements_before_the_brief_is_handed_over)\[postgres\]", line)]
keep += ["", "RUFF ON THE FOUR FOLDERS OF CI, THEN THE DEFAULT SUITE ON THE COMMITTED TREE"]
keep += ["AD-19c-ruff.log: " + " | ".join(line.strip()[:160] for line in lines("AD-19c-ruff.log") if "tree " in line or "All checks passed" in line or "exit" in line)]
keep += ["AD-19c-default.log:"] + [line[:260] for line in lines("AD-19c-default.log") if re.search(r"^(tree|started|ended|FAILED|ERROR|pytest exit)|\d+ (passed|failed).* in \d", line)]
keep += ["", "THE AUTOMATION COPY (the schedule reported paused while this run was activated) AND THE MODEL"]
keep += ["AD-19c-automation-check.log: " + " | ".join(line.strip()[:120] for line in lines("AD-19c-automation-check.log") if "IDENTICAL" in line or "enabled:" in line)]
for name in ("AD-19c-model-before.txt", "AD-19c-model-after.txt"):
    keep += [name + ": " + " | ".join(line.strip()[:120] for line in lines(name) if "model calls after" in line)]
keep += ["", "CLOSING: TWO DRY RUNS, THEN THE REAL WRITE, THE DOCUMENT SHAPE CHECK AND THE GUARD"]
for name in ("AD-19c-close-dry1.log", "AD-19c-close-dry2.log", "AD-19c-close.log"):
    keep += [name + ": " + " | ".join(line[:200] for line in lines(name) if line.startswith("r75:") or line in ("written", "dry run complete", "closing-facts written")
                                       or line.startswith(("AssertionError", "KeyError", "ValueError", "IndexError", "TypeError", "AttributeError")))]
keep += ["The first complete dry run was read as an old/new diff of every edited row; two sentences were corrected before the write: the count of the tests the document cites (it had counted the two reading functions, which did not exist in the full run of the stage end) and field 5 of the sheet, which still named the earlier commit."]
keep += ["AD-19c-shape.log:"] + [line[:200] for line in lines("AD-19c-shape.log") if " now {" in line or "new A row cells" in line]
keep += ["AD-19c-guard.log:"] + [line[:200] for line in lines("AD-19c-guard.log") if line.strip()]
keep += ["", "RELEASE WITH THE RUN'S OWN TOKEN, TOKEN SCAN, TIME LABELS"]
keep += ["AD-19c-release.log:"] + [line[:200] for line in lines("AD-19c-release.log") if re.search(r"^(backup holds|khóa trước khi nhả|token của lượt|--- tiến trình|nhả khóa|run-status sau|tệp lab/)", line)]
keep += ["AD-19c-token-scan.log:"] + [line[:200] for line in lines("AD-19c-token-scan.log") if line.strip()]
keep += ["AD-19c-labels.txt:"] + [line for line in lines("AD-19c-labels.txt") if line.strip()]
keep += ["", "READ-BACK SPOT CHECK FROM THE COMMITTED FILES"]
for name in ("AD-19c-spotcheck-1.log", "AD-19c-spotcheck.log"):
    if (W / "logs" / name).exists():
        keep += [name + ": " + " | ".join(line[:200] for line in lines(name) if line.startswith(("ok | ", "RESULT", "FAILED", "KeyError", "AssertionError")))]
SECRET = re.compile(r"(postgres(ql)?://)[^\s/@]+@[^\s]*|token=[^\s]+|Bearer [A-Za-z0-9_.\-]+|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
KNOWN = ("17de091a", "3f627c5", "652e8fa", "0647d0e", "e001641", "e306809", "c483d65", "e7d32d0", "77d87e0", "73eebe9", "3740781", "33915f9", "d75599b", "060b128", "752e3d6")


def keep_line(line):
    red = SECRET.sub(lambda m: m.group(1) + "<redacted>@" if m.group(1) else "<redacted>", line)
    red = re.sub(r"\b[0-9a-f]{32,}\b", lambda m: "<redacted>" if not m.group(0).startswith(KNOWN) else m.group(0), red)
    return re.sub(r"(password['\"]?: ['\"])[^'\"]+(['\"])", r"\1<redacted>\2", red).replace("AD-19c-run-begin.out", "<the log that holds the token>")


text = "\n".join(keep_line(line) for line in keep) + "\n"
assert "<redacted>@" not in text and "token=" not in text and "AD-19c-run-begin.out" not in text, (text.count("<redacted>"),)
out.write_text(text, encoding="utf-8")
print(f"{len(keep)} lines kept | {text.count('<redacted>')} redactions | {len(text)} chars")
