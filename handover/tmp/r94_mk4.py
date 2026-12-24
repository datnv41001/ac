from pathlib import Path
T = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp")
def derive(src, dst, pairs):
    s = (T / src).read_text(encoding="utf-8")
    for old, new in pairs:
        assert s.count(old) >= 1, (src, old)
        s = s.replace(old, new)
    compile(s, dst, "exec")
    (T / dst).write_text(s, encoding="utf-8")
derive("r93_prewrite.py", "r94_prewrite.py", [
    ('"""Run 93: read-only checks', '"""Run 94: read-only checks'),
    ('Usage: r93_prewrite.py', 'Usage: r94_prewrite.py'),
    ('AD-60b-run-begin.out', 'AD-60c-run-begin.out'),
])
derive("r93_labels.py", "r94_labels.py", [('"""Run 92: extract', '"""Run 94: extract'), ('Usage: r93_labels.py', 'Usage: r94_labels.py')])
derive("r93_receipt.py", "r94_receipt.py", [
    ('"""Run 93: slice', '"""Run 94: slice'), ('Usage: r93_receipt.py', 'Usage: r94_receipt.py'),
    ('"AD-60b-release.log"', '"AD-60c-release.log"'), ('run 93 receipt', 'run 94 receipt'),
    ('"close-receipt-93.txt"', '"close-receipt-94.txt"'),
])
print("mk4 ok")
