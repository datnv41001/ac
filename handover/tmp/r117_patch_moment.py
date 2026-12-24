"""Run 117: write the moment helper of the invoice section with zero-padded parts (the locale gives «1/1/2026» without padding).
Usage: r117_patch_moment.py <path of app/static/billing-desk.js>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
text = raw.decode("utf-8")
old = "  const moment=value=>{const d=new Date(value);return d.toLocaleDateString('vi-VN')+' '+d.toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'});};"
new = "  const moment=value=>{const d=new Date(value),pad=n=>String(n).padStart(2,'0');return pad(d.getDate())+'/'+pad(d.getMonth()+1)+'/'+d.getFullYear()+' '+pad(d.getHours())+':'+pad(d.getMinutes());};"
assert text.count(old) == 1, text.count(old)
path.write_bytes(text.replace(old, new).encode("utf-8"))
print("moment helper replaced; eol", "CRLF" if eol == "\r\n" else "LF")
