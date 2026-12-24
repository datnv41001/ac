"""Shared helpers for the closing scripts of scheduled runs. Kept outside the repository; nothing here touches Git state.

load/save keep line endings and refuse a table row without its closing pipe or a lower-case placeholder left on a
new or changed line (a literal that lost its f prefix). Row helpers address a row by its first cell and refuse a
replacement that loses that cell.
"""

import re
import subprocess
from pathlib import Path


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True, encoding="utf-8").stdout


def load(repo, name):
    with open(repo / name, newline="") as handle:
        return handle.read()


def eol_of(text):
    return "\r\n" if "\r\n" in text else "\n"


def save(repo, name, text):
    old = set(git(repo, "show", f"HEAD:{name}").splitlines())
    for line in text.splitlines():
        assert not line.startswith("|") or line.endswith("|"), line[:80]
        if line not in old:
            assert not re.search(r"\{[a-z_]+\}", line), line[:120]
    with open(repo / name, "w", newline="") as handle:
        handle.write(text)


def one(rows, prefix):
    found = [i for i, line in enumerate(rows) if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def replace_row(rows, prefix, new):
    i = one(rows, prefix)
    assert new.startswith(prefix), "a replacement keeps its first cell"
    assert not rows[i].startswith("|") or new.endswith("|"), "a replacement row keeps its closing pipe"
    rows[i] = new


def append_to_row(rows, prefix, text):
    """Add a sentence before the closing pipe of a table row."""
    i = one(rows, prefix)
    body = rows[i].rstrip("\r")
    assert body.endswith(" |")
    rows[i] = body[:-1].rstrip() + " " + text + " |"


def edit_cells(rows, prefix, count, **changes):
    i = one(rows, prefix)
    cells = rows[i].rstrip("\r").strip("|").split("|")
    assert len(cells) == count, (prefix, len(cells))
    for key, value in changes.items():
        cells[int(key[1:]) - 1] = f" {value} "  # keys are 1-based cell numbers
    rows[i] = "|" + "|".join(cells) + "|"


def insert_after(rows, prefix, new):
    i = one(rows, prefix)
    rows[i + 1:i + 1] = new


def insert_before(rows, prefix, new):
    i = one(rows, prefix)
    rows[i:i] = new


def summary_of(text):
    """The last pytest summary line of a log, and its seconds without the unit."""
    line = next(candidate.strip().strip("= ").strip() for candidate in reversed(text.split("\n"))
                if re.search(r"\d+ passed|\d+ failed", candidate) and re.search(r" in [\d.]+s", candidate))
    return line, re.search(r" in ([\d.]+)s", line).group(1)


def num(value):
    return f"{int(value):,}".replace(",", " ")
