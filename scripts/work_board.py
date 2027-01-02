"""AMC · Bảng việc chung của các AI: ai đang làm gì, xong tới đâu, việc nào làm được tiếp.

Trạng thái nằm ở `docs/AMC-WORK-BOARD.json`; `docs/AMC-WORK-BOARD.md` do script này sinh, không sửa tay. Phiếu chi tiết nằm
ngoài kho, cạnh thư mục `main`. Chỉ bên điều phối ghi bảng, dưới `RUN.lock`; bên kia đọc.

Dùng (từ gốc của repo):
  python scripts/work_board.py next [--by Claude]                         việc làm được ngay
  python scripts/work_board.py take B1 --by Claude [--files app/lead_desk.py,app/static/lead-desk.js]
  python scripts/work_board.py note B1 --left "còn màn báo cáo theo nơi"
  python scripts/work_board.py merged B1 --commit <sha> --evidence "..." --left "..."   đã vào main, chờ bên khác kiểm
  python scripts/work_board.py done B1 --checked-by Codex --evidence "..."
  python scripts/work_board.py block B1 --why "..." | release B1 --why "..."
  python scripts/work_board.py --write | --check
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA, PAGE = "docs/AMC-WORK-BOARD.json", "docs/AMC-WORK-BOARD.md"
TODO, DOING, MERGED, DONE, BLOCKED, LATER = "Chưa làm", "Đang làm", "Chờ kiểm", "Xong", "Bị chặn", "Để sau"
STATES = (TODO, DOING, MERGED, DONE, BLOCKED, LATER)
GATE = "F6"


def load(root=ROOT):
    return json.loads((root / DATA).read_text(encoding="utf-8"))


def index(board):
    return {item["id"]: item for item in board["items"]}


def check(board):
    """Raise ValueError at the first statement on the board that cannot be true."""
    items, seen = index(board), set()
    if len(items) != len(board["items"]):
        raise ValueError("one code is listed twice")
    for item in board["items"]:
        code, state = item["id"], item["state"]
        if state not in STATES:
            raise ValueError(f"{code}: unknown state {state}")
        for need in item["needs"]:
            if need not in seen:
                raise ValueError(f"{code}: {need} has to stand before it")
        seen.add(code)
        if state in (DOING, MERGED, DONE) and not item["by"]:
            raise ValueError(f"{code}: say who works on it")
        if state in (MERGED, DONE) and not (item["commits"] and item["evidence"]):
            raise ValueError(f"{code}: a commit and evidence are missing")
        if state == DONE and item["checked_by"] in ("", item["by"]):
            raise ValueError(f"{code}: someone other than {item['by']} has to check it")
        if state == BLOCKED and not item["left"]:
            raise ValueError(f"{code}: say what blocks it")
        if state in (DOING, MERGED, DONE) and waiting(item, items):
            raise ValueError(f"{code}: started before {', '.join(waiting(item, items))}")


def waiting(item, items):
    return [need for need in item["needs"] if items[need]["state"] not in (MERGED, DONE)]


def clashes(item, files, items, by):
    """Work in progress in other hands that says it writes one of the same files."""
    return {code: both for code, other in items.items()
            if code != item["id"] and other["state"] == DOING and other["by"] != by and (both := sorted(set(files) & set(other["files"])))}


def before_gate(items):
    found, queue = set(), list(items[GATE]["needs"])
    while queue:
        code = queue.pop()
        if code not in found:
            found.add(code)
            queue += items[code]["needs"]
    return found


def ready(board, by=None):
    """Work that can start now: needs are merged, no file is held by someone else. The path to the trial comes first."""
    items = index(board)
    first = before_gate(items)
    open_now = [item for item in board["items"] if item["state"] == TODO and not waiting(item, items)
                and not clashes(item, item["files"], items, by or item["for"]) and (by is None or item["for"] in ("", by))]
    return sorted(open_now, key=lambda item: (item["id"] not in first, bool(by) and item["for"] != by))


def in_main(commit, root=ROOT):
    """The full id of the commit when HEAD contains it."""
    full = subprocess.run(["git", "rev-parse", "--verify", "--quiet", commit + "^{commit}"], cwd=root, capture_output=True, text=True).stdout.strip()
    if not full or subprocess.run(["git", "merge-base", "--is-ancestor", full, "HEAD"], cwd=root, capture_output=True).returncode:
        raise ValueError(f"commit {commit} is not in this checkout's history; merge it first")
    return full[:12]


def change(board, action, code, now, **say):
    """Apply one command and add one line to the log. `board` is changed only when the result is valid."""
    new = json.loads(json.dumps(board))
    items = index(new)
    if code not in items:
        raise ValueError(f"{code} is not on the board")
    item, was = items[code], items[code]["state"]
    allowed = {"take": (TODO, BLOCKED), "note": STATES, "merged": (DOING,), "done": (MERGED,), "block": (TODO, DOING, MERGED), "release": (DOING, BLOCKED)}
    if was not in allowed[action]:
        raise ValueError(f"{code} is «{was}»" + (f", held by {item['by']}" if item["by"] else "") + f"; cannot {action}")
    text = say.get("text") or ""
    if action == "take":
        files = say.get("files") or item["files"]
        if missing := waiting(item, items):
            raise ValueError(f"{code} waits for {', '.join(missing)}")
        if item["for"] not in ("", say["by"]):
            raise ValueError(f"{code} is assigned to {item['for']}")
        if both := clashes(item, files, items, say["by"]):
            raise ValueError("same files in progress: " + "; ".join(f"{c} ({items[c]['by']}): {', '.join(f)}" for c, f in both.items()))
        item.update(state=DOING, by=say["by"], files=files)
    elif action == "merged":
        item.update(state=MERGED, commits=item["commits"] + [say["commit"]], evidence=text, left=say.get("left") or "")
    elif action == "done":
        item.update(state=DONE, checked_by=say["by"], evidence=f"{item['evidence']} {text}".strip())
    elif action == "release":
        item.update(state=TODO, by="", left=text)
    else:
        item.update(left=text, **({"state": BLOCKED} if action == "block" else {}))
    item["updated"] = now
    who = say.get("by") or item["by"] or "điều phối"
    new["log"].append({"at": now, "id": code, "who": who, "from": was, "to": item["state"], "text": (text or item["left"])[:240]})
    check(new)
    return new


def cell(text):
    return " ".join(str(text).split()).replace("|", "\\|") or "–"


def link(item):
    return f"**{item['id']}** {cell(item['title'])}"


def render(board):
    items = index(board)
    first, count = before_gate(items), {state: sum(i["state"] == state for i in board["items"]) for state in STATES}
    core = [items[code] for code in items if code in first]
    out = ["# AMC · Bảng việc chung", "",
           "Tệp do `scripts/work_board.py` sinh, không sửa tay. Mọi AI đọc bảng này trước khi chọn việc.", "",
           f"**{count[DONE]} xong · {count[MERGED]} chờ kiểm · {count[DOING]} đang làm · {count[TODO]} chưa làm · {count[BLOCKED]} bị chặn · {count[LATER]} để sau**, trên {len(items)} việc. "
           f"Phần cần cho đợt dùng thử {GATE}: {sum(i['state'] in (MERGED, DONE) for i in core)}/{len(core)}.", "", board["foundation"], ""]
    for state, title in ((DOING, "Đang làm"), (MERGED, "Đã vào main, chờ bên khác kiểm"), (BLOCKED, "Bị chặn")):
        out += [f"## {title}", ""]
        rows = [i for i in board["items"] if i["state"] == state]
        out += [f"- {link(i)} · **{cell(i['by'])}** · {i['updated']} · Còn: {cell(i['left'])}" + (f" · Tệp: {', '.join(f'`{f}`' for f in i['files'])}" if state == DOING else "") for i in rows] or ["Chưa có."]
        out += [""]
    out += ["## Làm được tiếp ngay", ""]
    out += [f"- {link(i)} · {'giao **' + i['for'] + '**' if i['for'] else 'ai rảnh thì nhận'}" for i in ready(board)[:10]] or ["Không có việc nào đủ điều kiện."]
    out += ["", "## Đã xong", ""]
    out += [f"- {link(i)} · {cell(i['by'])}, {cell(i['checked_by'])} kiểm · {', '.join(f'`{c}`' for c in i['commits'])} · {cell(i['evidence'])}" for i in board["items"] if i["state"] == DONE] or ["Chưa có."]
    out += ["", "## Hai AI cùng làm một kho", ""] + [f"{n}. {step}" for n, step in enumerate(board["flow"], 1)]
    out += ["", "## Luật dùng bảng", ""] + [f"{n}. {rule}" for n, rule in enumerate(board["rules"], 1)]
    out += ["", "## Toàn bộ việc, theo thứ tự làm", "", f"Cột «{GATE}» có dấu ● là việc phải xong trước đợt dùng thử.", "",
            f"| Việc | Đợt | {GATE} | Giao | Cần trước | Trạng thái | Còn lại | Cần người quyết |", "|---|---|---|---|---|---|---|---|"]
    out += [f"| {link(i)} | {i['wave'] or '–'} | {'●' if i['id'] in first else ''} | {cell(i['by'] or i['for'])} | {', '.join(i['needs']) or '–'} | {i['state']} | {cell(i['left'])} | {cell(i['decision'])} |" for i in board["items"]]
    out += ["", "## Để sau, và khi nào mở lại", "", "| Việc | Mở khi |", "|---|---|"] + [f"| {cell(a)} | {cell(b)} |" for a, b in board["later"]]
    out += ["", "## Nhật ký, mới nhất trước", ""]
    out += [f"- {row['at']} · {row['id']} · {cell(row['who'])} · {row['from']} → {row['to']} · {cell(row['text'])}" for row in reversed(board["log"][-40:])] or ["Chưa có."]
    return "\n".join(out) + "\n"


def save(board, root=ROOT):
    check(board)
    lines = ",\n".join("  " + json.dumps(item, ensure_ascii=False) for item in board["items"])
    log = ",\n".join("  " + json.dumps(row, ensure_ascii=False) for row in board["log"])
    head = {key: value for key, value in board.items() if key not in ("items", "log")}
    text = json.dumps(head, ensure_ascii=False, indent=1)[:-2] + f',\n "items": [\n{lines}\n ],\n "log": [\n{log}\n ]\n}}\n'
    (root / DATA).write_text(text, encoding="utf-8", newline="\n")
    (root / PAGE).write_text(render(board), encoding="utf-8", newline="\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    commands = parser.add_subparsers(dest="action")
    commands.add_parser("next").add_argument("--by")
    for name, options in {"take": ("by", "files"), "note": ("left",), "merged": ("commit", "evidence", "left"), "done": ("checked-by", "evidence"),
                          "block": ("why",), "release": ("why",)}.items():
        command = commands.add_parser(name)
        command.add_argument("id")
        for option in options:
            command.add_argument("--" + option, required=(name, option) not in (("take", "files"), ("merged", "left")))
    args = parser.parse_args(argv)
    try:
        board = load()
        if args.action == "next":
            print("\n".join(f"{i['id']:4} {i['for'] or 'ai rảnh':8} {i['title']}" for i in ready(board, args.by)) or "Không có việc nào đủ điều kiện.")
        elif args.action:
            say = {"by": getattr(args, "by", None) or getattr(args, "checked_by", None), "left": getattr(args, "left", None),
                   "text": next((v for k in ("evidence", "why", "left") if (v := getattr(args, k, None))), "")}
            if getattr(args, "files", None):
                say["files"] = [name for name in re.split(r"[,\s]+", args.files) if name]
            if args.action == "merged":
                say["commit"] = in_main(args.commit)
            save(change(board, args.action, args.id, f"{datetime.now(timezone(timedelta(hours=7))):%d/%m/%Y %H:%M}", **say))
            print(f"{args.id}: {index(load())[args.id]['state']}. Commit {DATA} và {PAGE} dưới khóa rồi đẩy.")
        elif args.write:
            save(board)
        else:
            check(board)
            if (ROOT / PAGE).read_text(encoding="utf-8") != render(board):
                raise ValueError(f"{PAGE} is not what {DATA} says; run --write")
            print("RESULT: OK")
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
