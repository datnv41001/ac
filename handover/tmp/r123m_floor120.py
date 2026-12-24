# r123m_floor120.py — run 123 (main session): what run 120's records commit (e10d011) added to «Sàn test» and to part D
# (the precedent of a page run whose floor keeps its numbers). Read-only. Usage: r123m_floor120.py <repo>
import difflib, subprocess, sys
repo = sys.argv[1]
def show(commit, name):
    return subprocess.run(["git", "-C", repo, "show", f"{commit}:{name}"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")
led_a, led_b = show("e6ab58f", "docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), show("e10d011", "docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
ra = next(r for r in led_a if r.startswith("| Sàn test |")); rb = next(r for r in led_b if r.startswith("| Sàn test |"))
sm = difflib.SequenceMatcher(None, ra, rb, autojunk=False)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag != "equal":
        print(f"«Sàn test» e6ab58f -> e10d011 [{tag}] +{j2 - j1} -{i2 - i1}:\n   OLD …{ra[max(0, i1 - 60):i2 + 60]}\n   NEW …{rb[max(0, j1 - 60):j2 + 420]}")
a_a, a_b = show("e6ab58f", "docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n"), show("e10d011", "docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
new_rows = [r for r in a_b if r not in a_a and r.startswith("|")]
print("part rows added by e10d011:", len(new_rows))
for r in new_rows:
    print("   ", r[:330])
