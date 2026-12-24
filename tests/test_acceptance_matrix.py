"""AD-10 · Ma trận nghiệm thu: tài liệu `docs/AMC-ACCEPTANCE-MATRIX.md` là khối mà script sinh từ điều lệ, Master Instructions và
các tệp phép thử (tiền lệ: `tests/test_skip_inventory.py`). Năm phép thử đồng bộ, chỉ đọc tệp: không cơ sở dữ liệu, không mạng."""
import re

from scripts import acceptance_matrix as am

MODULE_ROW = re.compile(r"^\| ((?:SAA|AGY|MKT|AIO)-\d\d) \| ")


def document():
    return am.committed_block((am.ROOT / am.DOCUMENT).read_text(encoding="utf-8"))


def cells_of(line):
    return [cell.strip() for cell in line.rstrip()[1:-1].split("|")]


def test_committed_block_is_the_rendered_block():
    assert document() == "\n".join(am.render()) + "\n"


def test_every_charter_module_stands_once_in_order_with_its_signal_and_one_of_the_four_levels():
    mods = am.modules()
    ids = [m["id"] for m in mods]
    assert len(ids) == 49 and len(set(ids)) == 49
    table = document().split("### 1. ")[1].split("### 2. ")[0]
    rows = [line for line in table.split("\n") if MODULE_ROW.match(line)]
    cells = [cells_of(line) for line in rows]
    assert [c[0] for c in cells] == ids
    assert [c[4] for c in cells] == [m["signal"].replace("|", "¦") for m in mods]  # the acceptance signal, character for character
    assert [c[7] for c in cells] == [am.level_of(i) for i in ids]
    assert all(level in am.LEVELS for level in (c[7] for c in cells))


def test_read_links_point_at_collected_tests_and_carry_their_level():
    files = am.collected_tests()
    assert files and all(f.startswith("tests/") and f.rsplit("/", 1)[-1].startswith("test_") and f.endswith(".py") for f in files)
    counts = am.check_links(files)  # raises when a link is not a collected file with the named function, or a level stands without a link
    assert sum(counts.values()) == 49 and set(counts) == set(am.LEVELS)
    for mid, link in am.READ_LINKS.items():
        if link["level"] in am.LEVELS[:2]:
            assert link["tests"], f"{mid}: «{link['level']}» needs a read test"
    assert counts["có"] + counts["một phần"] == sum(1 for link in am.READ_LINKS.values() if link["tests"] and link["level"] in am.LEVELS[:2])


def test_part_f_and_part_h_are_complete():
    groups, items, ids = am.part_f(), am.part_h(), {m["id"] for m in am.modules()}
    assert len(groups) == 18 and all(g["codes"] and set(g["codes"]) <= ids for g in groups)
    kinds = [kind for kind, _ in items]
    assert kinds.count("invocation") == 15 and kinds.count("hệ thống") == 16 and len(set(items)) == 31
    text = document()
    assert "### 2. 18 nhóm nghiệp vụ" in text and "15 mục invocation, 16 mục hệ thống" in text
    assert sum(1 for line in text.split("\n") if line.startswith("| invocation | ")) == 15
    assert sum(1 for line in text.split("\n") if line.startswith("| hệ thống | ")) == 16


def test_checklist_items_point_at_collected_tests_and_carry_their_level():
    files = am.collected_tests()
    items = am.part_h()
    counts = am.check_item_links(files)  # raises when a link is not a collected file with the named function, or a level stands without a link
    assert sum(counts.values()) == len(items) == 31 and counts["chưa đọc"] == 0, counts  # every checklist item was read
    for key, link in am.ITEM_LINKS.items():
        if link["level"] in am.LEVELS[:2]:
            assert link["tests"], f"{key}: «{link['level']}» needs a read test"
    table = document().split("### 3. ")[1]
    rows = [line for line in table.split("\n") if line.startswith(("| invocation | ", "| hệ thống | "))]
    assert len(rows) == len(items)
    for (kind, item), line in zip(items, rows):
        c = cells_of(line)
        assert len(c) == 4 and c[0] == kind and c[1] == am.cell(item), line[:80]
        link = am.ITEM_LINKS[(kind, item)]
        assert c[3] == link["level"] and c[2] != "—", line[:80]
        for node in link["tests"]:
            assert node in c[2], node
        assert am.cell(link["reason"]) in c[2], line[:80]
