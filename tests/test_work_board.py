"""Bảng việc chung của các AI: không đánh dấu sai được, không hai bên giữ cùng tệp. Chỉ đọc tệp: không cơ sở dữ liệu, không mạng."""
import copy

import pytest

from scripts import work_board as wb


def item(code, needs=(), files=(), who="", **more):
    return {"id": code, "title": f"việc {code}", "wave": 1, "for": who, "needs": list(needs), "state": wb.TODO, "by": "", "files": list(files),
            "commits": [], "evidence": "", "checked_by": "", "left": "", "decision": "", "updated": "", **more}


@pytest.fixture
def board():
    return {"foundation": "nền", "flow": ["kéo về trước"], "rules": ["một luật"], "later": [["a", "b"]], "log": [], "items": [
        item("A1", files=["app/x.py"], who="Claude"), item("B1", files=["app/x.py", "app/y.py"], who="Codex"),
        item("C1", needs=["A1"]), item("F6", needs=["C1"]), item("Z9")]}


def merged(board, code, by):
    board = wb.change(board, "take", code, "t1", by=by)
    return wb.change(board, "merged", code, "t2", commit="abc123", text="12 đạt", left="")


def test_the_committed_page_is_the_rendered_board():
    board = wb.load()
    wb.check(board)
    assert (wb.ROOT / wb.PAGE).read_text(encoding="utf-8") == wb.render(board)
    assert {i["id"] for i in board["items"]} >= {"F1", "A1a", "B1", "F6"}


def test_work_goes_from_taken_to_merged_to_checked_by_someone_else(board):
    board = merged(board, "A1", "Claude")
    with pytest.raises(ValueError, match="someone other than Claude"):
        wb.change(board, "done", "A1", "t3", by="Claude", text="tự kiểm")
    board = wb.change(board, "done", "A1", "t3", by="Codex", text="chạy lại 12 đạt")
    row = wb.index(board)["A1"]
    assert (row["state"], row["commits"], row["checked_by"]) == (wb.DONE, ["abc123"], "Codex")
    assert [line["to"] for line in board["log"]] == [wb.DOING, wb.MERGED, wb.DONE]
    assert "**1 xong" in wb.render(board)


def test_two_ais_cannot_hold_the_same_file(board):
    board = wb.change(board, "take", "A1", "t1", by="Claude")
    with pytest.raises(ValueError, match=r"A1 \(Claude\): app/x.py"):
        wb.change(board, "take", "B1", "t2", by="Codex")
    assert "B1" not in {i["id"] for i in wb.ready(board)}
    assert wb.index(wb.change(board, "take", "B1", "t2", by="Codex", files=["app/y.py"]))["B1"]["state"] == wb.DOING


@pytest.mark.parametrize("action,code,say,said", [
    ("take", "C1", {"by": "Claude"}, "waits for A1"), ("take", "B1", {"by": "Claude"}, "assigned to Codex"),
    ("take", "Q7", {"by": "Claude"}, "not on the board"), ("merged", "A1", {"commit": "abc", "text": "x"}, "cannot merged"),
    ("done", "A1", {"by": "Codex", "text": "x"}, "cannot done"), ("block", "A1", {"text": ""}, "say what blocks it")])
def test_a_step_that_is_not_true_is_refused_and_changes_nothing(board, action, code, say, said):
    before = copy.deepcopy(board)
    with pytest.raises(ValueError, match=said):
        wb.change(board, action, code, "t", **say)
    assert board == before


def test_what_is_taken_cannot_be_taken_again_until_released(board):
    board = wb.change(board, "take", "Z9", "t1", by="Codex")
    with pytest.raises(ValueError, match="held by Codex"):
        wb.change(board, "take", "Z9", "t2", by="Claude")
    board = wb.change(board, "release", "Z9", "t3", text="chưa làm gì")
    assert wb.index(wb.change(board, "take", "Z9", "t4", by="Claude"))["Z9"]["by"] == "Claude"


def test_the_path_to_the_trial_comes_first_and_a_merged_need_is_enough(board):
    assert [i["id"] for i in wb.ready(board)] == ["A1", "B1", "Z9"]
    assert [i["id"] for i in wb.ready(merged(board, "A1", "Claude"), "Claude")] == ["C1", "Z9"]


def test_a_commit_outside_this_history_is_refused():
    with pytest.raises(ValueError, match="not in this checkout"):
        wb.in_main("0" * 40)
    assert len(wb.in_main("HEAD")) == 12


def test_saving_and_loading_keeps_every_word(board, tmp_path):
    (tmp_path / "docs").mkdir()
    for now in (board, wb.change(board, "take", "A1", "t1", by="Claude")):
        wb.save(now, tmp_path)
        assert wb.load(tmp_path) == now
