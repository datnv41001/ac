import json, sys
from pathlib import Path
F = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
def show(node, path="", depth=0):
    for key, value in node.items():
        if isinstance(value, dict) and depth < 2:
            print(f"{path}{key}: {{{', '.join(value)}}}")
            show(value, path + "  ", depth + 1)
        else:
            text = json.dumps(value, ensure_ascii=False)
            print(f"{path}{key} = {text[:230]}")
show(F)
