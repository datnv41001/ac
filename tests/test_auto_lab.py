"""The lab tool's process listing: whatever bytes PowerShell returns, the listing is text and never a crash."""

import os
import subprocess
import time

from scripts import auto_lab

UTF8_SETTING = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; "


def listing(monkeypatch, raw, returncode=0):
    calls = []

    def run(args, **options):
        calls.append((args, options))
        return subprocess.CompletedProcess(args, returncode, stdout=raw, stderr=b"")

    monkeypatch.setattr(auto_lab.subprocess, "run", run)
    return auto_lab.processes(), calls


def test_listing_decodes_powershell_bytes_as_utf8_after_asking_powershell_for_utf8(monkeypatch):
    # Windows PowerShell writes IBM437 unless told otherwise; a byte such as 0xFA for "·" is not UTF-8, and under
    # Python's UTF-8 mode a text pipe turns that into a failed read and no stdout at all.
    text, calls = listing(monkeypatch, b"4242 C:\\tools python.exe -c \xfa l?t\r\n")
    assert text.startswith("4242 C:\\tools python.exe -c ") and "l?t" in text
    assert "text" not in calls[0][1] and "encoding" not in calls[0][1]  # the tool decodes; the pipe stays bytes
    assert calls[0][0][:3] == ["powershell", "-NoProfile", "-Command"] and calls[0][0][3].startswith(UTF8_SETTING)
    vietnamese = "4242 C:\\tools python.exe -c · lượt dữ kiện".encode("utf-8")
    assert listing(monkeypatch, vietnamese)[0] == "4242 C:\\tools python.exe -c · lượt dữ kiện"


def test_listing_is_empty_when_powershell_fails(monkeypatch):
    assert listing(monkeypatch, b"", returncode=1)[0] == ""


def test_run_status_prints_the_lock_line_even_when_the_listing_cannot_be_read(monkeypatch, tmp_path, capsys):
    folder = tmp_path / "lab"
    folder.mkdir()
    (folder / "auto.env").write_text("", encoding="utf-8")
    (folder / "RUN.lock").write_text("item=AD-47\nstarted=2026-12-11T19:40:41\ntoken=" + "0" * 16 + "\n", encoding="utf-8")

    def missing(*args, **options):
        raise FileNotFoundError("powershell")

    monkeypatch.setattr(auto_lab.subprocess, "run", missing)
    auto_lab.run_status(folder / "auto.env")
    # The lock is the fact a run decides on; the listing is only a hint and may be absent.
    assert capsys.readouterr().out.splitlines() == ["run lock: item=AD-47 started=2026-12-11T19:40:41 age=0 minutes"]


def test_a_fresh_lock_never_reads_as_written_in_the_future(monkeypatch, tmp_path, capsys):
    # Windows may stamp a file a few milliseconds ahead of the process clock; a lock written a moment ago then read as one minute
    # in the future (seen once in the default suite of 2026-12-13).
    folder = tmp_path / "lab"
    folder.mkdir()
    (folder / "auto.env").write_text("", encoding="utf-8")
    lock = folder / "RUN.lock"
    lock.write_text("item=AD-47\nstarted=2026-12-11T19:40:41\ntoken=" + "0" * 16 + "\n", encoding="utf-8")
    ahead = time.time() + 20
    os.utime(lock, (ahead, ahead))

    def missing(*args, **options):
        raise FileNotFoundError("powershell")

    monkeypatch.setattr(auto_lab.subprocess, "run", missing)
    auto_lab.run_status(folder / "auto.env")
    assert capsys.readouterr().out.splitlines() == ["run lock: item=AD-47 started=2026-12-11T19:40:41 age=0 minutes"]
    # The refusal of a second run-begin reads the same age and stays BUSY.
    assert auto_lab.run_begin(folder / "auto.env", "AD-47") == (3, "")
    assert capsys.readouterr().out.splitlines() == ["BUSY: AD-47 started 2026-12-11T19:40:41, 0 minutes old; leave the tree alone"]
