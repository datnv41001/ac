# r121m_patch10.py — run 121, main session, patch 10 (applied once, marker file), UNDER THE LOCK after the first real dry run
# failed: the schedule application changed its state between run 120 and run 121 (automation log of run 121:
# «enabled: 0 | status: paused»; run 120: «enabled: 1 | status: active»). The closing script assumed an unchanged state.
#   r121.py                — the row «Lịch» and the checkpoint now tell the change: the new state at the head of run 121, the
#                            old state named before it, the streak of the old state closed with run 120; the unchanged case
#                            writes the same text as before. The facts file gains "app_before".
#   r121_spotcheck.py      — the «Lịch» check accepts both shapes and names the change.
#   r121_rehearse_setup.py — the rehearsal uses the REAL automation log of this run when it exists.
# Every anchor must occur the stated number of times; nothing else changes.
import pathlib, sys

T = pathlib.Path(__file__).resolve().parent
MARK = T / "r121m-patch10.done"
if MARK.exists():
    print("marker present: nothing done")
    sys.exit(0)


def patch(name, pairs):
    path = T / name
    text = path.read_bytes().decode("utf-8")
    for old, new, n in pairs:
        got = text.count(old)
        assert got == n, (name, got, n, old[:80])
        text = text.replace(old, new)
    path.write_bytes(text.encode("utf-8"))
    print("patched", name, len(pairs))


patch("r121.py", [
    ("ORDINAL = words_to_number(ACTIVE.group(7)) if ACTIVE else None\n"
     "assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (STATUS, str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()\n"
     "ORD_BEFORE, ORD_AFTER = c.fact(ordinal_before=ORDINAL, ordinal_after=ORDINAL + 1)[\"ordinal_before\"], ORDINAL + 1\n"
     "assert words(ORD_BEFORE) == ACTIVE.group(7) and ORD_AFTER == 33, (ACTIVE.group(7), ORD_AFTER)\n",
     "ORDINAL = words_to_number(ACTIVE.group(7)) if ACTIVE else None\n"
     "assert ACTIVE and (ACTIVE.group(2), ACTIVE.group(3)) == (str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()\n"
     "ENOLD = re.search(r\"Ứng dụng báo `enabled` (\\d+), \" + re.escape(ACTIVE.group(0)), lich)  # the enabled flag stands right before the status sentence\n"
     "assert ENOLD, lich[:300]\n"
     "PREV_STATUS = ACTIVE.group(1)\n"
     "SAME = (PREV_STATUS == STATUS and int(ENOLD.group(1)) == EN)  # False when the schedule changed its state between the two runs\n"
     "c.fact(app_enabled_before=int(ENOLD.group(1)), app_status_before=PREV_STATUS, app_enabled=EN, app_status=STATUS, app_state_same=int(SAME))\n"
     "if SAME:\n"
     "    ORD_BEFORE, ORD_AFTER = c.fact(ordinal_before=ORDINAL, ordinal_after=ORDINAL + 1)[\"ordinal_before\"], ORDINAL + 1\n"
     "    assert words(ORD_BEFORE) == ACTIVE.group(7) and ORD_AFTER == 33, (ACTIVE.group(7), ORD_AFTER)\n"
     "else:  # the streak of the old state ended with the previous run; this run is the first with the new state\n"
     "    ORD_BEFORE, ORD_AFTER = c.fact(ordinal_before=ORDINAL, ordinal_after=0)[\"ordinal_before\"], 0\n"
     "    assert words(ORD_BEFORE) == ACTIVE.group(7), (ACTIVE.group(7),)\n", 1),
    ("        (ACTIVE.group(0), f\"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại\"),\n",
     "        ((ACTIVE.group(0), f\"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại\") if SAME else\n"
     "         (ENOLD.group(0), f\"Ứng dụng báo `enabled` {EN}, trạng thái `{STATUS}` ở đầu lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}); trước đó `enabled` {ENOLD.group(1)}, trạng thái `{PREV_STATUS}` ở đầu lượt {values[0] - 1} và lượt {values[0]}, sau {words(ORD_BEFORE)} lượt liên tiếp báo hoạt động trở lại\")),\n", 1),
    ("assert f\"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}\" in NEW_LICH and f\"trong đó {words(values[1] + 1)} lượt có tiến triển\" in NEW_LICH, NEW_LICH[-700:]\n"
     "assert f\"{words(RUN).capitalize()} lượt định kỳ\" in NEW_LICH and f\"lượt thứ {words(ORD_AFTER)} liên tiếp\" in NEW_LICH, NEW_LICH[:400]\n",
     "LICHHEAD = (f\"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}\" if SAME else\n"
     "            f\"Ứng dụng báo `enabled` {EN}, trạng thái `{STATUS}` ở đầu lượt {RUN} (lượt {RUN} mở lúc {LOCK}\")\n"
     "assert LICHHEAD in NEW_LICH and f\"trong đó {words(values[1] + 1)} lượt có tiến triển\" in NEW_LICH, NEW_LICH[-700:]\n"
     "LICHSTREAK = (f\"lượt thứ {words(ORD_AFTER)} liên tiếp\" if SAME else\n"
     "              f\"trạng thái `{PREV_STATUS}` ở đầu lượt {values[0] - 1} và lượt {values[0]}, sau {words(ORD_BEFORE)} lượt liên tiếp\")\n"
     "assert f\"{words(RUN).capitalize()} lượt định kỳ\" in NEW_LICH and LICHSTREAK in NEW_LICH, NEW_LICH[:400]\n", 1),
    ("LICHCP = f\"`{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi\"\n",
     "LICHCP = (f\"`{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi\" if SAME else\n"
     "          f\"Lịch: ứng dụng báo `enabled` {ENOLD.group(1)}, trạng thái `{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi\")\n", 1),
    ("        (LICHCP, f\"`{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi\"),\n",
     "        (LICHCP, f\"`{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (sau chuỗi\" if SAME else\n"
     "                f\"Lịch: ứng dụng báo `enabled` {EN}, trạng thái `{STATUS}` ở đầu lượt {RUN}, trước đó `{ACTIVE.group(1)}` ở đầu lượt {values[0] - 1} và lượt {values[0]} (sau chuỗi\"),\n", 1),
    ("\"calls\": CALLS, \"app\": APPF[\"app\"],\n",
     "\"calls\": CALLS, \"app\": APPF[\"app\"], \"app_before\": {\"enabled\": int(ENOLD.group(1)), \"status\": PREV_STATUS, \"state_same\": SAME},\n", 1),
])
patch("r121_spotcheck.py", [
    ("      all(s in lich for s in (\"ở đầu lượt 120 và lượt 121\", \"Một trăm hai mươi mốt lượt định kỳ có khóa\", \"một trăm mười chín lượt có tiến triển\",\n",
     "      (f\"trạng thái `{facts['app']['status']}` ở đầu lượt 120 và lượt 121 (\" in lich if facts[\"app_before\"][\"state_same\"] else\n"
     "       f\"trạng thái `{facts['app']['status']}` ở đầu lượt 121 (lượt 121 mở lúc \" in lich\n"
     "       and f\"trước đó `enabled` {facts['app_before']['enabled']}, trạng thái `{facts['app_before']['status']}` ở đầu lượt 119 và lượt 120, sau \" in lich)\n"
     "      and all(s in lich for s in (\"Một trăm hai mươi mốt lượt định kỳ có khóa\", \"một trăm mười chín lượt có tiến triển\",\n", 1),
])
patch("r121_rehearse_setup.py", [
    ("(WS / \"logs\" / f\"{LB}-automation.log\").write_text(\n"
     "    \"title: AMC — Chủ dự án sản phẩm tự động trên main cục bộ 15 phút 1 lần | enabled: 1 | status: active\\n\"\n"
     "    \"stored chars: 18942 | copy chars: 18942 | stored lines: 109 | copy lines: 109\\nIDENTICAL\\n(rehearsal placeholder log: the real run writes its own output)\\n\",\n"
     "    encoding=\"utf-8\", newline=\"\\n\")\n",
     "if (W / \"logs\" / f\"{LB}-automation.log\").exists():  # the REAL automation log of this run, when it exists: the rehearsal sees the real state of the schedule\n"
     "    (WS / \"logs\" / f\"{LB}-automation.log\").write_bytes((W / \"logs\" / f\"{LB}-automation.log\").read_bytes())\n"
     "else:\n"
     "    (WS / \"logs\" / f\"{LB}-automation.log\").write_text(\n"
     "        \"title: AMC — Chủ dự án sản phẩm tự động trên main cục bộ 15 phút 1 lần | enabled: 1 | status: active\\n\"\n"
     "        \"stored chars: 18942 | copy chars: 18942 | stored lines: 109 | copy lines: 109\\nIDENTICAL\\n(rehearsal placeholder log: the real run writes its own output)\\n\",\n"
     "        encoding=\"utf-8\", newline=\"\\n\")\n", 1),
])
MARK.write_text("patch 10 applied: the schedule state changed (paused) — row «Lịch», checkpoint, facts, spot check, rehearsal setup\n", encoding="utf-8")
print("patch 10 applied")
