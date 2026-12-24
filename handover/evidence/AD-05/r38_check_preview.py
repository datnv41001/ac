"""Proofreading aid for a closing preview: every table row the tool is about to add or change must keep the number of
cells its table has (a pipe inside a cell, even in backticks, splits the row in GFM).
Usage: r38_check_preview.py <repo> <preview txt>   → prints one line per table row and a final verdict"""
import sys
from pathlib import Path

repo, preview = Path(sys.argv[1]), Path(sys.argv[2])


def pipes(line):
    return line.count("|")


def rows_of(name):
    with open(repo / name, encoding="utf-8", newline="") as handle:
        return handle.read().replace("\r\n", "\n").split("\n")


ledger = {}
for line in rows_of("docs/AMC-AUTO-DEV-LEDGER.md"):
    if line.startswith("|"):
        ledger.setdefault(line.split("|")[1].strip(), []).append(pipes(line))
archive = rows_of("docs/AMC-AUTO-DEV-ARCHIVE.md")
journal_header = next(line for line in archive if line.startswith("| Lượt | Hạng mục |"))
measure_header = next(line for line in archive if line.startswith("| Bộ test |"))
section, bad, seen = None, [], 0
for line in preview.read_text(encoding="utf-8").split("\n"):
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
        section = line
        continue
    if not line.startswith("|"):
        continue
    seen += 1
    if section == "LEDGER":
        key = line.split("|")[1].strip()
        old = ledger.get(key)
        verdict = "OLD ROW NOT FOUND" if not old else ("ok" if pipes(line) in old else f"CHANGED {sorted(set(old))} -> {pipes(line)}")
    elif section == "ARCHIVE":
        want = pipes(journal_header) if line.startswith("| 2026-") else pipes(measure_header)
        verdict = "ok" if pipes(line) == want else f"CHANGED {want} -> {pipes(line)}"
    else:
        verdict = "not a table row"
    print(f"{section:7} pipes {pipes(line):2} | {line[:44]} | {verdict}")
    if not verdict.startswith(("ok", "not")):
        bad.append((section, line[:60], verdict))
print("table rows checked:", seen, "| problems:", len(bad))
for item in bad:
    print("  ", item)
