"""Run 130 (main session): the points found while READING the own rehearsal's preview (11:10-11:15), applied by exact match (each old
string must be found EXACTLY ONCE; nothing else changes). Idempotent.
  P1  the journal row lost the full stop between the reader sentence and the app sentence («…lần dùng công cụ) Ứng dụng báo lịch»).
  P2  «chưa phép thử nào gửi văn bản lệnh hay thẻ HTML qua route bốn module» and «quét văn bản lệnh và innerHTML trên tests/ cho 0 tệp»
      were wider than the scan behind them: the scan of r130.py looks for FOUR patterns (ignore previous, bỏ qua người vận hành,
      <script, innerHTML) in tests/*.py and finds 0 files. The archive rows now name the scan and its patterns.
  P3  «closed_at … sau khi hết kỳ» followed the comment of the test; the trigger compares the VALUE with ends_at and reads no clock
      (migrations/billing/001_subscription.sql: OLD.closed_at IS NOT NULL OR NEW.closed_at IS NULL OR NEW.closed_at < NEW.ends_at).
      The sheet, the «Chờ chủ dự án» row now say «chỉ một lần và không sớm hơn giờ hết kỳ»; r130.py pins the rule line and the test
      comment by command.
  P4  the clock scan of r130.py was narrow and case-sensitive; a broader case-insensitive scan (now() current_timestamp
      statement_timestamp transaction_timestamp localtime timeofday 'now') gives the same files and the same counts on every
      migration of the four modules (tmp/r130m_anchorprobe4.py), so r130.py now counts with the broader one.
Usage: r130m_fix3.py"""
from pathlib import Path

T = Path(__file__).resolve().parent

FIXES = {
    "r130_sheet.py": [
        ("và `closed_at` do người gọi đặt một lần sau khi hết kỳ (`tests/test_billing.py` dòng 351-357).",
         "và `closed_at` do người gọi đặt, chỉ một lần và không sớm hơn giờ hết kỳ (`tests/test_billing.py` dòng 351-357)."),
    ],
    "r130.py": [
        ("c.fact(raw_sqlstate_files=len(HELP_S), raw_update_files=len(HELP_U))\n",
         "c.fact(raw_sqlstate_files=len(HELP_S), raw_update_files=len(HELP_U))\n"
         "# closed_at of a period: the caller sets the value, once, never before the period's end (the trigger compares it with ends_at and reads\n"
         "# no clock); the test says the same (main session finding P3)\n"
         "B001 = read_lines(\"migrations/billing/001_subscription.sql\")\n"
         "CLRULE = [l for l in B001 if \"NEW.closed_at < NEW.ends_at\" in l and \"OLD.closed_at IS NOT NULL\" in l and \"NEW.closed_at IS NULL\" in l]\n"
         "assert len(CLRULE) == 1, CLRULE\n"
         "assert \"A period closes once, after its end\" in TB[349], TB[349]\n"
         "c.fact(closed_at_rule_line=B001.index(CLRULE[0]) + 1)\n"),
        ("    CLOCKROWS[rel] = len(re.findall(r\"clock_timestamp|now\\(\\)|CURRENT_TIMESTAMP\", (repo / rel).read_text(encoding=\"utf-8\")))\n",
         "    CLOCKROWS[rel] = len(re.findall(r\"clock_timestamp|now\\s*\\(|current_timestamp|statement_timestamp|transaction_timestamp|localtimestamp|timeofday|'now'\",\n"
         "                                      (repo / rel).read_text(encoding=\"utf-8\"), re.I))  # the broad, case-insensitive scan (main session finding P4)\n"),
        ("từ người gọi; chưa phép thử nào gửi văn bản lệnh hay thẻ HTML \"\n"
         "    f\"qua route bốn module; bốn script trang dùng `textContent` | Trường 8 của phiếu và phần một đến phần bốn |\",\n",
         "từ người gọi; quét `tests/` với bốn mẫu (`ignore previous`, \"\n"
         "    f\"`bỏ qua người vận hành`, `<script`, `innerHTML`) cho 0 tệp — chưa phép thử nào gửi các văn bản này qua route bốn module; \"\n"
         "    f\"bốn script trang dùng `textContent` | Trường 8 của phiếu và phần một đến phần bốn |\",\n"),
        ("`closed_at` chỉ đặt được một lần sau khi hết kỳ)", "`closed_at` chỉ đặt được một lần và không sớm hơn giờ hết kỳ)"),
        ("0 route của bốn module), quét văn bản lệnh và \"\n"
         "        f\"`innerHTML` trên `tests/` cho 0 tệp, bốn script trang của bốn module dùng `textContent` và không có `innerHTML`. \"\n",
         "0 route của bốn module), quét `tests/` với bốn mẫu \"\n"
         "        f\"(`ignore previous`, `bỏ qua người vận hành`, `<script`, `innerHTML`) cho 0 tệp, bốn script trang của bốn module dùng `textContent` \"\n"
         "        f\"và không có `innerHTML`. \"\n"),
        ("{READ_TEXT.strip()} \"\n        f\"Ứng dụng báo lịch",
         "{READ_TEXT.strip()}. \"\n        f\"Ứng dụng báo lịch"),
    ],
}

for name, fixes in FIXES.items():
    path = T / name
    text = path.read_text(encoding="utf-8")
    applied = kept = 0
    for old, new in fixes:
        if new in text:
            kept += 1
            continue
        count = text.count(old)
        assert count == 1, (name, count, old[:80])
        text = text.replace(old, new)
        applied += 1
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: {applied} correction(s) applied, {kept} already there")
