import sys
from pathlib import Path
text = Path(sys.argv[1]).read_text(encoding="utf-8")
out = []
a = text.index("(4) quy tắc giữ nguyên")
b = text.index("Điều kiện thời gian giữ nguyên", a)
out.append("CHECKPOINT (4) … before time rule:\n" + text[a:b])
a = text.index("3 trong 4 lần chạy SQLite")
b = text.index("Kiểm 13 cột varchar", a)
out.append("\nJOURNAL sqlite sentence:\n" + text[a:b])
a = text.index("Chờ chủ dự án: XD-01, XD-02, AD-49, AD-50, AD-51, AD-52 và AD-35")
out.append("\nKE TIEP owner list:\n" + text[a:a + 260])
out.append("\ncounts: raw_sqlstate %d | raw_sequence %d | review lần thứ 12: %d | quyết định của lượt 94: %d | {' in text: %d" % (
    text.count("raw_sqlstate"), text.count("raw_sequence"), text.count("Giữ quy định review lần thứ 12"), text.count("quyết định của lượt 94"), text.count("{N[") + text.count("{c.") + text.count("{D[") + text.count("{INV[") + text.count("{MFACT[") + text.count("{OLD_")))
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("ok")
