"""Print how many python processes run pytest. Usage: pytest_procs.py"""

import subprocess

script = ('Get-CimInstance Win32_Process -Filter "Name=\'python.exe\'" | '
          'Where-Object { $_.CommandLine -match "pytest" -and $_.CommandLine -notmatch "pytest_procs" } | '
          'Measure-Object | Select-Object -ExpandProperty Count')
print(subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True).stdout.strip() or "0")
