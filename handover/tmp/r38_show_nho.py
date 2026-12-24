import json, sys
spec = json.load(open(sys.argv[1], encoding="utf-8"))
def texts(node, where):
    if isinstance(node, dict):
        for k, v in node.items():
            texts(v, where + "." + str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            texts(v, where + "[" + str(i) + "]")
    elif isinstance(node, str):
        i = node.find("route nhỏ")
        while i >= 0:
            print(where, "…", node[max(0, i-60):i+90].replace("\n", " "))
            i = node.find("route nhỏ", i + 1)
texts(spec, "spec")
