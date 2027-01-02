"""AD-53: the measurement sees a dropped connection when there is one, and the app drops none after an unexpected error."""
import socket
import threading

import httpx

import measure_failed_answers as measure


def test_real_uvicorn_answers_every_failed_request_and_the_next_one():
    """A small part of the measurement in every run of the suite: both kinds of body, below and above the 64 KiB that uvicorn reads ahead."""
    found = measure.run(rounds=2, sizes=(200, 300_000))
    assert found["failures"] == found["next_requests"] == {"requests": 24, "answered": 24, "dropped": 0, "other": 0}, found["cases"]


def test_a_closed_connection_counts_as_dropped_and_a_500_without_reference_as_another_answer():
    replies = [b"", b"HTTP/1.1 500 Internal Server Error\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"]
    with socket.create_server(("127.0.0.1", 0)) as listener:
        def serve():
            for reply in replies:
                with listener.accept()[0] as peer:
                    asked = b""
                    while not asked.endswith(b"{}"):  # an unread rest would reset the connection, which is the fault under test
                        asked += peer.recv(65536)
                    peer.sendall(reply)
        thread = threading.Thread(target=serve)
        thread.start()
        with httpx.Client(base_url=f"http://127.0.0.1:{listener.getsockname()[1]}", timeout=10, trust_env=False) as api:
            seen = [measure.outcome(lambda: api.post("/", content=b"{}"), 500, reference=True) for _ in replies]
        thread.join(10)
    assert seen[0][0] == "dropped" and seen[1] == ("other", "500")
    assert measure.table({seen[0]: 3, seen[1]: 1}) == {"requests": 4, "answered": 0, "dropped": 3, "other": 1, "kinds": {seen[0][1]: 3, "500": 1}}


def test_the_table_gets_its_name_back_when_the_measurement_breaks():
    said = []
    try:
        with measure.away(said.append):
            raise RuntimeError("stopped halfway")
    except RuntimeError:
        pass
    assert said == ["ALTER TABLE clients RENAME TO clients_away_for_ad53", "ALTER TABLE clients_away_for_ad53 RENAME TO clients"]
