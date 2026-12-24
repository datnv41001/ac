"""Run 80: run the closing script in memory as a dry run and print which set holds the number «0,5» and which fact put it there.
Read-only (the dry run writes only the preview file).
Usage: r80_probe2.py <W> <repo>"""
import runpy
import sys
from pathlib import Path

W, repo = Path(sys.argv[1]), Path(sys.argv[2])
sys.argv = [str(W / "tmp" / "r80.py"), str(repo), str(W), "--dry"]
g = runpy.run_path(str(W / "tmp" / "r80.py"), run_name="__main__")
c = g["c"]
print("0,5 in values:", "0,5" in c.values, "| in trusted:", "0,5" in c.trusted)
print("values with a comma:", sorted(v for v in c.values if "," in v))
print("trusted with a comma:", sorted(v for v in c.trusted if "," in v))
