import sys
text = open(sys.argv[1], encoding="utf-8", newline="").read().replace("\r\n", "\n")
sec = text[text.index("## Số đo máy phát triển"):]
sec = sec[:sec.index("\n## ", 1)] if "\n## " in sec[1:] else sec
print(sec[:1500])
print("== XD-02 status line / chi phí / rủi ro")
for line in text.split("\n"):
    if "Bản nháp" in line and "XD-02" in line:
        print(line[:300])
