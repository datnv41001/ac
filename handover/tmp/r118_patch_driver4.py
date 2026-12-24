"""Run 118: third repair of the mutation driver, asked by the lab rehearsal (AD-59d-rehearsal-mutate.log of attempts 1 and 2:
mutant 3 «SURVIVED» while its log shows the SQLite variant RED on the test's own assertion at line 348).
(1) The trace file holds the outcome of the LAST variant that ran (probe_mutate.py), so the verdict is now read per variant from
    the pytest log: red = the test itself failed, green = only the probe's own assertion failed. A mutant is killed when at
    least one variant is red; the result line names every variant.
(2) --label=<text> gives an attempt its own log names (attempts 1 and 2 shared one label and the second overwrote the per-mutant
    logs of the first).
Usage: r118_patch_driver4.py <path of tmp/r118_mutate.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
PAIRS = [
    ("import json\nimport os\n", "import json\nimport os\nimport re\n"),
    ('LABEL, MODULE, FILE = "AD-59d", "app.billing_invoicing", "tests/test_billing_invoicing.py"',
     'LABEL = next((arg.split("=", 1)[1] for arg in sys.argv if arg.startswith("--label=")), "AD-59d")  # each attempt its own log names\nMODULE, FILE = "app.billing_invoicing", "tests/test_billing_invoicing.py"'),
    ('    spec = W / "tmp" / f"r118-mut-{tag}.json"', '    spec = W / "tmp" / f"r118-mut-{LABEL}-{tag}.json"'),
    (
        r'''    text = trace.read_text(encoding="utf-8") if trace.exists() else ""
    verdict = ("KILLED" if text.startswith("RED") else "SURVIVED" if text.startswith("stayed green") else "SKIPPED" if code == 0 and not text else "BROKEN")
''',
        r'''    text = trace.read_text(encoding="utf-8") if trace.exists() else ""
    content = log.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    # The trace file holds the outcome of the LAST variant that ran (probe_mutate.py), so every variant is read from the log:
    # red = the test itself failed, green = only the probe's own assertion failed.
    parts = re.split(r"\n_+ (test_probe(?:\[[^\]]+\])?) _+\n", "\n" + content)
    arms = {parts[number]: ("green" if "the test stayed green with the mutation applied" in parts[number + 1] else "red") for number in range(1, len(parts), 2)}
    verdict = "KILLED" if "red" in arms.values() else "SURVIVED" if arms else "SKIPPED" if code == 0 and not text else "BROKEN"
    variants = "; ".join(f"{name} {'red' if state == 'red' else 'stayed green'}" for name, state in arms.items())
''',
    ),
    (r'''    return verdict, code, text.split("\n")[1:3], lines[:3]''',
     r'''    return verdict, code, (variants or " <- ".join(text.split("\n")[1:3])), lines[:3]'''),
    ("""    print(f"mutation {number} ({name}, {meaning}): {verdict} | pytest exit {code} | {' <- '.join(trace)[:160]}")""",
     """    print(f"mutation {number} ({name}, {meaning}): {verdict} | pytest exit {code} | {trace[:200]}")"""),
    ("""        print(f"control {tag} ({test}, no change at all): {verdict} | pytest exit {code}")""",
     """        print(f"control {tag} ({test}, no change at all): {verdict} | pytest exit {code} | {trace[:200]}")"""),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print(f"driver patched: {len(PAIRS)} replacements; verdict per variant, --label for the log names")
