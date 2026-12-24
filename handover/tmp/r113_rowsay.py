"""Run 113: list the ledger rows that hold a phrase; print the row prefix and each sentence around the phrase.

usage: r113_rowsay.py <ledger> <phrase> [<phrase>...]   (sentences are split at «. »; 260 characters around each hit)
"""
import sys

text = open(sys.argv[1], encoding="utf-8").read().replace("\r\n", "\n")
for phrase in sys.argv[2:]:
    print(f"##### {phrase!r}: {text.count(phrase)} occurrences")
    for line in text.split("\n"):
        if phrase in line:
            prefix = line[:48]
            start = 0
            while True:
                i = line.find(phrase, start)
                if i < 0:
                    break
                a = line.rfind(". ", 0, i)
                a = a + 2 if a >= 0 else max(0, i - 120)
                b = line.find(". ", i)
                b = b + 1 if b >= 0 and b - i < 400 else min(len(line), i + 320)
                print(f"[{prefix}] …{line[a:b][:640]}…")
                start = i + len(phrase)
