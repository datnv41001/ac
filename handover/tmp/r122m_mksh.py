# r122m_mksh.py — run 122: derive the six lock-phase shell scripts of run 122 from the proven scripts of run 119 (same run
# type: sheet commit, item commit with a migration and a new line version, one fingerprint before the migrate). Substitutions
# only; every replacement must hit at least once where the source had it (asserted by the counts printed); the result is
# reviewed line by line before the first rehearsal. Usage: r122m_mksh.py
import pathlib, re

T = pathlib.Path(__file__).resolve().parent
RULES = [
    ("r119", "r122"), ("AD-59e", "AD-59h"), ("Run 119", "Run 122"), ("run 119", "run 122"),
    ("046bb7a", "52416d8"), ("records of run 118", "records of run 121"), ("AD-59 run 118 records:", "AD-59 run 121 records:"),
    ("AD-59 run 122 sheet:", "AD-59 run 122 sheet:"), ("AD-59 part two code:", "AD-59 part three code:"),
    ("119 117 2 27 4 20 62 25", "122 120 2 27 7 23 62 25"),
    ("119 locked, 117 with progress, 2 failed, 27 without lock, 4 since review 14, 20 since ra 32 #3", "122 locked, 120 with progress, 2 failed, 27 without lock, 7 since review 14, 23 since ra 32 #3"),
    ("part two", "part three"), ("part2", "part3"), ("phần hai", "phần ba"),
    ("003_balance.sql", "004_payments.sql"), ("version 3", "version 4"), ("[1, 2, 3]", "[1, 2, 3, 4]"), ("no. 220", "no. 221"),
    ('grep -q "dry run complete" "$(ls "$L"/"$LB"-dry-*.out | head -1)" || { echo "THE FIRST DRY RUN DID NOT COMPLETE"; exit 1; }',
     'grep -q "dry run complete" "$(ls "$L"/"$LB"-dry-*.out | tail -1)" || { echo "THE LATEST DRY RUN DID NOT COMPLETE"; exit 1; }'),
    ('  echo "run-begin exit $RB"\n  [ "$RB" -eq 0 ] || { echo "run-begin failed; STALE lines: $(grep -c STALE "$L/$LB-run-begin.out")"; exit 1; }',
     '  echo "run-begin exit $RB"\n  if [ "$RB" -ne 0 ]; then\n    if [ "$RB" -eq 3 ]; then echo "ANOTHER RUN HOLDS THE LOCK (exit 3) — STOP"; else echo "run-begin failed ($RB); STALE lines: $(grep -c STALE "$L/$LB-run-begin.out")"; fi\n    exit 1\n  fi'),
]
for name in ("r119_a.sh", "r119_sheet.sh", "r119_fp.sh", "r119_commit.sh", "r119_default.sh", "r119_c.sh"):
    text = (T / name).read_text(encoding="utf-8")
    counts = []
    for old, new in RULES:
        n = text.count(old)
        counts.append(n)
        text = text.replace(old, new)
    # the identity rule r119 -> r122 already renamed every tool reference; make sure nothing of run 119 is left
    left = sorted(set(re.findall(r"r119\w*|\b119\b|046bb7a|AD-59e\b|\b220\b|\b003\b|\[1, 2, 3\]", text)))
    out = T / name.replace("r119_", "r122_")
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"{out.name}: rule hits {counts} | leftovers {left}")
