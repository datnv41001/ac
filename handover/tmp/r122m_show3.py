# r122m_show3.py — run 122 (main session): print the lines of the records tools that carry the phrases to correct.
# Usage: r122m_show3.py
import pathlib

T = pathlib.Path(__file__).resolve().parent
for name, numbers in (("r122.py", (418, 443, 462, 463, 635, 665, 695)), ("r122_evidence.py", (156, 160, 166, 167)), ("r122_messages.py", ())):
    lines = (T / name).read_text(encoding="utf-8").split("\n")
    for number in numbers:
        print(f"--- {name}:{number}\n{lines[number - 1]}")
text = (T / "r122_messages.py").read_text(encoding="utf-8")
for number, line in enumerate(text.split("\n"), start=1):
    if "chỉ thêm" in line or "khóa yêu cầu" in line or "tác tử" in line:
        print(f"--- r122_messages.py:{number}\n{line}")
