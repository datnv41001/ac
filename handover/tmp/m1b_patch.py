"""Four wording and link fixes after the eighth run's closing script wrote the four documents.

Usage: m1b_patch.py <repo>
"""

import sys
from pathlib import Path

repo = Path(sys.argv[1])


def patch(name, changes):
    path = repo / name
    with open(path, newline="") as handle:
        text = handle.read()
    for old, new in changes:
        assert text.count(old) == 1, (name, old, text.count(old))
        text = text.replace(old, new)
    for line in text.split("\n"):
        assert not line.startswith("|") or line.rstrip("\r").endswith("|"), line[:80]
    with open(path, "w", newline="") as handle:
        handle.write(text)
    print("patched", name, len(changes))


# The roadmap lives in docs/, so a sibling document is linked without the folder prefix.
patch("docs/AMC-ROADMAP.md", [
    ("[lưu trữ phần A](docs/AMC-AUTO-DEV-ARCHIVE.md)", "[lưu trữ phần A](AMC-AUTO-DEV-ARCHIVE.md)"),
])
patch("docs/AMC-AUTO-DEV-LEDGER.md", [
    ("năm lượt không có khóa (bốn BUSY, 1 BLOCKED)", "năm lượt không có khóa (bốn BUSY, một BLOCKED)"),
    ("Lượt 15:53: Không gọi mô hình; số khối", "Lượt 15:53: không gọi mô hình; số khối"),
    ("AD-44 nên xong trước hoặc cùng lượt chốt M1.",
     "AD-44 còn mở sau khi M1 chốt ở L3 (vốn định xong trước hoặc cùng lượt chốt); nên xong trước khi chuẩn bị phát hành."),
])
