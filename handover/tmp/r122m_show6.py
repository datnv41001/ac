# r122m_show6.py — run 122 (main session): print the sentence on the runs without a lock («Giữa lượt …») of a rehearsal
# ledger, split into its brackets, to read the grouping of equal causes. Usage: r122m_show6.py <ledger> <out>
import pathlib
import sys

lines = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
prev = [line for line in lines if line.startswith("| Lượt trước |")]
assert len(prev) == 1
text = prev[0]
start = text.index("Giữa lượt 121")
end = text.index(").", start) + 1
sentence = text[start:end]
out = [f"sentence: {len(sentence)} chars", sentence]
# brackets: a new bracket starts at «HH:MM ngày DD/MM/YYYY, `KIND`:»; inside a bracket the times are separated by «, »
import re
brackets = re.split(r"; (?=\d\d:\d\d ngày )", sentence[sentence.index("(") + 1:-1])
out.append(f"brackets: {len(brackets)}")
for i, bracket in enumerate(brackets, start=1):
    out.append(f"  [{i}] times: {len(re.findall(r'\d\d:\d\d ngày \d\d/\d\d/\d{4}', bracket))} | {bracket[:150]}")
pathlib.Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("\n".join(out[:1] + out[2:]))
