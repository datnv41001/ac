"""Run 132 (main session): code points of the run-132 notes sentence in the checkpoint of the rehearsal ledger against the
code points of the expected string in the spot check source (read-only; Unicode normalization suspected).
Usage: r132m_probe_cp2.py <repo>"""
import subprocess
import sys
import unicodedata
from pathlib import Path

repo = Path(sys.argv[1])
T = Path(__file__).resolve().parent
led = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8").stdout
cp = next(r for r in led.split("\n") if r.startswith("**Checkpoint cho lượt kế"))
i = cp.index("Lượt 132 thêm")
a = cp[i:i + 62]
print("ledger  :", repr(a))
print("hex     :", " ".join(f"{ord(ch):04X}" for ch in a))
print("NFC?    ", a == unicodedata.normalize("NFC", a), "| NFD?", a == unicodedata.normalize("NFD", a))
src = (T / "r132_spotcheck.py").read_text(encoding="utf-8")
raw = (T / "r132_spotcheck.py").read_bytes()
j = src.index("thêm phép thử của phần hai `AD-61` ở `{CODE}`")
b = src[j - 12:j + 50]
print("spotcheck:", repr(b))
print("hex      :", " ".join(f"{ord(ch):04X}" for ch in b))
print("NFC?     ", b == unicodedata.normalize("NFC", b), "| NFD?", b == unicodedata.normalize("NFD", b))
full = "Lượt 132 thêm phép thử của phần hai `AD-61` ở `d90678d`"
print("full literal from this probe found in cp:", full in cp, "| NFC(full) in NFC(cp):", unicodedata.normalize("NFC", full) in unicodedata.normalize("NFC", cp))
print("raw bytes of the spot check source are NFC:", raw.decode("utf-8") == unicodedata.normalize("NFC", raw.decode("utf-8")))
print("raw bytes of the spot check source are NFD:", raw.decode("utf-8") == unicodedata.normalize("NFD", raw.decode("utf-8")))
texts = (T / "r132-texts.json").read_bytes().decode("utf-8")
print("r132-texts.json NFC:", texts == unicodedata.normalize("NFC", texts), "| NFD:", texts == unicodedata.normalize("NFD", texts))
