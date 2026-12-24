"""Run 77: second patch of the closing script after the full read of the preview: the schedule row must say how many runs kept
arriving (four, not three), and the lab sentence of the checkpoint must not keep a space in front of its comma.
Usage: r77_patch2.py <r77.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
PAIRS = [
    ('        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển")):',
     '        (f"{words(values[0]).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1])} lượt có tiến triển", f"{words(RUN).capitalize()} lượt định kỳ có khóa tính đến lượt này; trong đó {words(values[1] + 1)} lượt có tiến triển"),\n'
     '        (f"trong khi cả {COUNT_WORD[values[0] - 73]} lượt vẫn được kích hoạt", f"trong khi cả {COUNT_WORD[RUN - 73]} lượt vẫn được kích hoạt")):'),
    ('REST.count("và của PR & Influence ở mức 1; ghi fingerprint") == 1', 'REST.count(" và của PR & Influence ở mức 1; ghi fingerprint") == 1'),
    ('.replace("và của PR & Influence ở mức 1; ghi fingerprint", ", của PR & Influence ở mức 1 và của bộ nhận webhook ở mức 1; ghi fingerprint")',
     '.replace(" và của PR & Influence ở mức 1; ghi fingerprint", ", của PR & Influence ở mức 1 và của bộ nhận webhook ở mức 1; ghi fingerprint")'),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (old[:60], text.count(old))
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8")
print("patched", path.name, len(PAIRS), "edits")
