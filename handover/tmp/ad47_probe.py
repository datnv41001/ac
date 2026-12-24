"""Measure how Windows PowerShell encodes redirected output, with and without a UTF-8 console setting. Read-only.

Usage: ad47_probe.py
"""

import subprocess

TEXT = "· lượt dữ kiện thứ tự"
for label, prefix in (("default", ""), ("utf8 console", "[Console]::OutputEncoding=[Text.Encoding]::UTF8; ")):
    query = prefix + "Write-Output ([Console]::OutputEncoding.WebName); Write-Output '" + TEXT + "'"
    found = subprocess.run(["powershell", "-NoProfile", "-Command", query], capture_output=True)
    raw = found.stdout
    report = [f"{label:14} | exit {found.returncode} | stdout {raw!r}"]
    for codec in ("utf-8", "cp1252", "cp437"):
        try:
            report.append(f"   decodes as {codec}: {raw.decode(codec)!r}")
        except UnicodeDecodeError as error:
            report.append(f"   decodes as {codec}: NO ({error})")
    report.append(f"   stderr {found.stderr[:120]!r}")
    print("\n".join(report))
