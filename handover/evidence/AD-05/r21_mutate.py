"""Temporary mutation for the power check of tests/test_error_response_hygiene.py: a 500 handler that echoes the exception text."""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "app" / "main.py"
text = open(path, encoding="utf-8", newline="").read()
assert "synthetic_leak" not in text
eol = "\r\n" if "\r\n" in text else "\n"
addition = eol.join(["", "", "@app.exception_handler(Exception)", "async def synthetic_leak(request, exc):",
                     "    return JSONResponse(status_code=500, content={\"detail\": str(exc)})", ""])
open(path, "w", encoding="utf-8", newline="").write(text.rstrip("\r\n") + eol + addition)
print("mutation added")
