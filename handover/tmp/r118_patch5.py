"""Run 118: third patch after the rehearsal of the main session stopped at the new per-variant assertion.
(a) r118.py: the per-variant regex must cross parentheses inside a mutant's meaning («…database function (55000) is no longer…»).
(b) r118_rehearse_setup.py: the placeholder mutation lines of the rehearsal carry the shape the driver prints since
    r118_patch_driver4.py («<variant> red; <variant> stayed green»), the shape the real log of the lock phase will have.
Usage: r118_patch5.py <W/tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
PAIRS = {
    "r118.py": [
        ('ARMS = {int(n): v for n, v in re.findall(r"^mutation (\\d+) \\([^)]*\\): KILLED \\| pytest exit \\d+ \\| (.*)$", MUTTXT, re.M)}',
         'ARMS = {int(n): v for n, v in re.findall(r"^mutation (\\d+) \\(\\w+, .*?\\): KILLED \\| pytest exit \\d+ \\| (.*)$", MUTTXT, re.M)}'),
    ],
    "r118_rehearse_setup.py": [
        ('    lines.append(f"mutation {number} ({fname}, {meaning}): KILLED | pytest exit 1 | RED: the mutated {fname} lost the refusal or dressed a failure of another kind as one (rehearsal placeholder)")',
         '    arms = {"1": "test_probe[sqlite] stayed green; test_probe[postgres] red", "2": "test_probe[sqlite] stayed green; test_probe[postgres] red", "3": "test_probe[sqlite] red; test_probe[postgres] stayed green"}.get(number, "test_probe red")\n'
         '    lines.append(f"mutation {number} ({fname}, {meaning}): KILLED | pytest exit 1 | {arms}")  # the shape of the driver since r118_patch_driver4.py; the real run reads the real log'),
    ],
}
for name, pairs in PAIRS.items():
    path = T / name
    text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        old = old.replace("\r\n", "\n").replace("\\\\", "\\") if False else old.replace("\r\n", "\n")
        new = new.replace("\r\n", "\n")
        assert text.count(old) == 1, (name, text.count(old), old[:80])
        text = text.replace(old, new)
    compile(text, name, "exec")
    path.write_bytes(text.encode("utf-8"))
    print(f"{name}: {len(pairs)} replacements")
