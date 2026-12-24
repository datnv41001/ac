"""Run 98, read-only: the two pre-lock facts that need a parser. Prints no secret and no command line.
Usage: r98_prelock_extra.py <ledger>"""
import re
import subprocess
import sys
from pathlib import Path

ledger = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n")
status_lines = [line for line in ledger.split("\n") if line.startswith("**Trạng thái lịch:")]
assert len(status_lines) == 1, len(status_lines)
token = re.match(r"\*\*Trạng thái lịch:\s*([A-ZÀ-Ỹ ]+?)\.\*\*", status_lines[0])
state = token.group(1).strip() if token else "UNPARSED"
print(f"schedule line of the ledger status: {state} | stop request: {state != 'ĐANG CHẠY'}")
out = subprocess.run(["powershell", "-NoProfile", "-Command",
                      "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Select-Object -ExpandProperty CommandLine"],
                     capture_output=True, text=True, errors="replace").stdout.split("\n")
lines = [line for line in out if line.strip()]
print(f"python processes: {len(lines)} | with pytest on the command line: {sum('pytest' in line for line in lines)}")
