"""Time one tiny completion on the pinned loopback model. Prints no URL."""
import json
import os
import time
from urllib.request import Request, urlopen

base = os.environ["AMC_LOCAL_MODEL_URL"].rstrip("/")
body = json.dumps({"messages": [{"role": "user", "content": "Say OK"}], "max_tokens": 5, "temperature": 0}).encode()
start = time.monotonic()
try:
    with urlopen(Request(base + "/v1/chat/completions", data=body, headers={"Content-Type": "application/json"}), timeout=30) as response:
        payload = json.loads(response.read())
    print("completion ok in %.1fs; usage=%s" % (time.monotonic() - start, payload.get("usage")))
except Exception as exc:  # The probe reports, it does not hide.
    print("completion FAILED after %.1fs: %s" % (time.monotonic() - start, type(exc).__name__))
