from pathlib import Path
T = Path(__file__).resolve().parent
led = (T / "r126rec-led-written.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
floor = next(r for r in led if r.startswith("| Sàn test |"))
SAN_NEWSPAN = "`tests/test_billing_payments.py`, `migrations/registry-runtime.lock.json`, fingerprint runtime `8102935b98cf`"
print("NEWSPAN in floor:", SAN_NEWSPAN in floor, "| count:", floor.count(SAN_NEWSPAN))
print("lockrec count:", floor.count("`migrations/registry-runtime.lock.json`"))
print("HEAD:", floor[:260])
lp = next(r for r in led if r.startswith("| Lượt trước |"))
print("LP repairs:", "Sửa trong lượt này nhờ bản đọc trọn sổ" in lp, "| lockrec:", "`migrations/registry-runtime.lock.json`" in lp)
print("LP cho ra:", "cho ra 13 dòng (11 dòng trước hai dòng của lượt 125)" in lp, "| lượt này count:", lp.count("lượt này"))
