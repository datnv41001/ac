"""AD-15: a failing request leaves no secret and no personal data in the log or in the answer; its reference leads support to the log line."""
import asyncio
import copy
import gc
import io
import logging
import os
import re
import socket
import threading
import time
from contextlib import contextmanager
from types import SimpleNamespace
from urllib.parse import quote
from uuid import uuid4

import httpx
import pytest
import uvicorn
from sqlalchemy import create_engine, event
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from uvicorn.config import LOGGING_CONFIG

from agency_fixtures import account, create
from app import main
from app.database import Base, get_db


@contextmanager
def server():
    """The app behind uvicorn as the Dockerfile starts it, access log on, with everything it logs kept in memory."""
    log, config = io.StringIO(), copy.deepcopy(LOGGING_CONFIG)
    for handler in config["handlers"].values():
        handler["stream"] = log
    config["root"] = {"handlers": ["default"], "level": "INFO"}
    # SQLite gets its schema from the fixture; the start-up of the app would open the database file of the clone.
    lifespan = "off" if main.app.dependency_overrides else "on"
    before = {name: (logger.handlers[:], logger.level, logger.propagate) for name in ("", "uvicorn", "uvicorn.error", "uvicorn.access")
              for logger in [logging.getLogger(name)]}
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        running = uvicorn.Server(uvicorn.Config(main.app, log_config=config, proxy_headers=False, lifespan=lifespan))
        thread = threading.Thread(target=running.run, kwargs={"sockets": [sock]})
        thread.start()
        try:
            for _ in range(400):
                if running.started or not thread.is_alive():
                    break
                time.sleep(0.025)
            assert running.started, log.getvalue()
            # The server closes a connection after a failure, so no request starts on a pooled one.
            with httpx.Client(base_url=url, timeout=10, trust_env=False, headers={"Connection": "close"}) as api:
                yield SimpleNamespace(api=api, log=log)
        finally:
            running.should_exit = True
            thread.join(10)
            for name, (handlers, level, propagate) in before.items():
                logger = logging.getLogger(name)
                logger.handlers[:], logger.propagate = handlers, propagate
                logger.setLevel(level)
            assert not thread.is_alive()


@pytest.fixture(params=["sqlite", "postgres"])
def served(request, tmp_path):
    if request.param == "postgres":
        if os.environ.get("AMC_TEST_PG") != "1":
            pytest.skip("Set AMC_TEST_PG=1 to run PostgreSQL acceptance tests")
        with server() as running:
            yield running
        return
    # A file, not one shared connection in memory: a browser sends several requests at the same time.
    engine = create_engine(f"sqlite+pysqlite:///{(tmp_path / 'served.db').as_posix()}", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _fk(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)

    def override_db():
        with Session(engine) as session:
            yield session

    main.app.dependency_overrides[get_db] = override_db
    try:
        with server() as running:
            yield running
    finally:
        main.app.dependency_overrides.clear()
        engine.dispose()


def logged(served, text):
    """The log once it holds `text`: the server writes its own line after the answer has left."""
    for _ in range(200):
        if text in served.log.getvalue():
            break
        time.sleep(0.01)
    return served.log.getvalue()


def private(actor):
    """What passes through the failing request; all synthetic."""
    nonce = uuid4().hex
    return {"token": actor["headers"]["Authorization"].removeprefix("Bearer "), "password": "mua xuân " + nonce[:8],
            "address": f"postgresql+psycopg://amc_runtime:{nonce}@db-{nonce[:6]}.invalid:5432/amc", "email": f"lan.{nonce[:8]}@example.com",
            "phone": "0912 345 678", "phone_abroad": "+84987654321", "name": "Nguyễn Thị Ngọc Lan"}


def absent(values, text):
    for kind, value in values.items():
        for form in (value, quote(value), quote(value, safe=""), quote(value).replace("%20", "+"), value.encode("unicode_escape").decode(), value.replace(" ", "")):
            assert form not in text, kind


@pytest.mark.parametrize("kind", ["service", "database"])
def test_failing_request_leaks_nothing_and_its_reference_finds_the_log_line(served, monkeypatch, kind):
    owner = account(served.api, "XuongGom")
    values = private(owner)
    text = " ".join(values.values())

    def audit(*args, **kwargs):
        raise RuntimeError("cannot record " + text) from ValueError(text)

    def commit(self):
        raise OperationalError("INSERT INTO clients (name) VALUES (:name)", {"name": text}, Exception("connection failed: " + text))

    with monkeypatch.context() as patch:
        patch.setattr(*((main, "audit", audit) if kind == "service" else (Session, "commit", commit)))
        answer = served.api.post(f"/api/tenants/{owner['tenant']}/clients", headers=owner["headers"], params=values, json={"name": values["name"]})
    assert answer.status_code == 500
    log = logged(served, "Exception in ASGI application")
    absent(values, log)
    absent(values, answer.text + str(answer.headers))
    reference = answer.headers["X-Error-Reference"]
    assert re.fullmatch(r"[A-Z2-9]{4}-[A-Z2-9]{4}", reference)
    assert answer.json() == {"detail": "Something went wrong on our side. Give support the reference of this answer."}
    # Support finds the one failure: which function of the app was called, what was raised, and where.
    [line] = [line for line in log.splitlines() if "unexpected_error" in line]
    assert reference in line and "app.main.create_client" in line
    assert ("RuntimeError" if kind == "service" else "OperationalError") in log and f"in {'audit' if kind == 'service' else 'commit'}" in log
    # The access log still says what was called and how it ended.
    assert f'"POST /api/tenants/{owner["tenant"]}/clients?[hidden] HTTP/1.1" 500' in log


def test_a_known_refusal_keeps_its_answer_and_its_url_leaves_no_name_in_the_log(served):
    owner = account(served.api, "XuongGom")
    values, base = private(owner), f"/api/tenants/{owner['tenant']}"
    made = create(served.api, base + "/clients", owner, {"name": values["name"]})
    refused = served.api.get(base + "/campaigns/" + quote(values["name"]) + "/readiness", headers=owner["headers"], params=values)
    assert refused.status_code == 404 and "X-Error-Reference" not in refused.headers
    assert served.api.get(base + "/clients").status_code == 401
    off = served.api.post(f"{base}/campaigns/{made['id']}/strategy", headers=owner["headers"])
    assert off.status_code in (404, 410) and isinstance(off.json()["detail"], str)
    lost = served.api.get("/khach/" + quote(values["phone"]) + "/" + values["email"])
    assert lost.status_code == 404 and lost.json() == {"detail": "Not Found"}
    log = logged(served, "/[hidden]/[hidden]/[hidden]")
    absent(values, log)
    assert "unexpected_error" not in log
    assert f'"GET {base}/campaigns/[hidden]/' in log and f'"POST {base}/campaigns/{made["id"]}/strategy HTTP/1.1" {off.status_code}' in log


def test_two_failures_have_two_references_and_each_log_line_names_its_own_function(served, monkeypatch):
    owner = account(served.api, "TiemBanh")
    base = f"/api/tenants/{owner['tenant']}"
    client = create(served.api, base + "/clients", owner, {"name": "Tiệm bánh"})["id"]

    def audit(*args, **kwargs):
        raise KeyError("Nguyễn Văn Bánh")

    with monkeypatch.context() as patch:
        patch.setattr(main, "audit", audit)
        answers = [served.api.post(base + path, headers=owner["headers"], json=body) for path, body in
                   (("/clients", {"name": "Tiệm hoa"}), ("/brands", {"client_id": client, "name": "Bánh mì"}))]
    assert [item.status_code for item in answers] == [500, 500]
    references = [item.headers["X-Error-Reference"] for item in answers]
    log = logged(served, f"reference={references[1]}\n")
    assert len(set(references)) == 2 and answers[0].content == answers[1].content
    for reference, function in zip(references, ("create_client", "create_brand")):
        assert [line for line in log.splitlines() if "unexpected_error" in line and reference in line and line.endswith("app.main." + function)]
    # The failed requests left nothing behind, and the same request works afterwards.
    assert [row["name"] for row in served.api.get(base + "/clients", headers=owner["headers"]).json()] == ["Tiệm bánh"]
    create(served.api, base + "/clients", owner, {"name": "Tiệm hoa"})


HIDDEN_TEXTS = [
    ("login failed for lan.nguyen+shop@example.com.vn", "lan.nguyen"), ("next=lan%40example.com", "lan%40"),
    ("call 0912345678 now", "0912345678"), ("call 0912.345.678", "345"), ("call 091-234-56-78", "234"), ("call (028) 3822 1234", "3822"),
    ("call +84 912 345 678", "912"), ("call (+84) 912345678", "912"), ("call 84912345678", "912"), ("tel:%2B84912345678", "912"),
    ("zalo_0912345678", "0912"), ("SĐT0912345678", "0912"), ("call +65 9123 4567", "9123"), ("call +84 (0) 912 345 678", "912"),
    ("postgresql+psycopg://amc:hoa-mai@10.1.2.3:5432/amc failed", "10.1.2.3"), ("postgres://amc@db.noi-bo/amc", "noi-bo"),
    ("postgresql%2Bpsycopg%3A%2F%2Famc%3Ahoa%40db", "hoa"), ("https://an:hoa-mai@kho.example/x", "hoa-mai"),
    ("GET https://kho.example/khach/Ng%E1%BB%8Dc%20Lan/don failed", "Lan"),
    ("host=db.noi-bo port=5432 password=hoa,mai", "mai"), ('connection to server at "db.noi-bo", port 5432', "noi-bo"),
    ("{'password': 'hoa mai \\' lan'}", "lan"), ('{"new_password":"hoa mai"}', "mai"), ("JWT_SECRET=hoamai", "hoamai"), ("mật khẩu: hoamai", "hoamai"),
    ("AMC_QUOTA_KEY = hoamai", "hoamai"), ("Authorization: Bearer hoamai", "hoamai"), ("(b'authorization', b'Bearer hoamai')", "hoamai"),
    ("Cookie: a=hoa; b=mai", "mai"), ("(b'cookie', b'a=hoa; b=mai')", "mai"), ("GET /api/x?ten=Lan&ho=Ng HTTP", "Lan"),
    ("Authorization: Token hoamai", "hoamai"), ("Authorization: Digest username=lan, response=hoamai", "hoamai"), ("password='hoa mai", "mai"),
    ("call 0912\u2011345\u2011678", "345"), ("call 0912\u2009345\u2009678", "345"), ("zalo 0912345678d", "0912"), ("Email 'lan nguyen'@example.com", "lan"),
    ("got eyJhbGciOiJ9.eyJzdWIi.c2ln here", "eyJ"), ("got Zq3xWv8Lk2Rt9Yp4Bn7Mc1", "Zq3x"), ("got " + "ab12" * 16, "ab12"),
]


@pytest.mark.parametrize("text, secret", HIDDEN_TEXTS)
def test_mask_hides_what_has_a_pattern(text, secret):
    from app.redaction import HIDDEN, mask

    assert secret not in mask(text) and HIDDEN in mask(text)
    assert mask(mask(text)) == mask(text)


@pytest.mark.parametrize("text", [
    "identity_admission_limited action=login retry_after=30", "Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)",
    "Started server process [28684]", "unexpected_error reference=K7Q2-M9XF endpoint=app.main.create_client",
    "tenant 091a0912-3456-4789-8123-091234567890 took 0.0912345678 s", "run 09123456784b4c8d9e09123456789012 at 2026-12-25 09:12:33",
    "Apply the PostgreSQL schema migrations before starting the API", 'File "app/main.py", line 331, in create_client',
])
def test_mask_leaves_what_support_needs(text):
    from app.redaction import mask

    assert mask(text) == text


def test_mask_of_a_very_long_text_is_quick():
    from app.redaction import mask

    began = time.perf_counter()
    for piece in ("a", "0 ", "a.", "password", "?a=", "://", "\\'", "eyJ.", "+84-", "host name \""):
        mask(piece * (200_000 // len(piece)))
    assert time.perf_counter() - began < 20


async def lose_a_task(text):
    """Nobody awaits it: the event loop then logs the task with its exception inside the message."""
    async def work():
        raise LookupError(text)

    task = asyncio.create_task(work())
    await asyncio.wait([task])
    del task
    gc.collect()


def test_every_logger_is_covered_and_a_broken_log_call_does_not_fail(caplog):
    check_broken_log(caplog, OSError, 111)


@pytest.mark.parametrize("failure_type, number", [(OSError, 9999), (ConnectionRefusedError, 111)])
def test_redaction_preserves_explicit_exception_types(caplog, failure_type, number):
    check_broken_log(caplog, failure_type, number)


def check_broken_log(caplog, failure_type, number):
    values = private({"headers": {"Authorization": "Bearer eyJhbGciOiJ9.eyJzdWIi.c2ln"}})
    log, text = logging.getLogger("some.library.child"), " ".join(values.values())
    group = ExceptionGroup(text, [ValueError(text)])
    group.add_note(text)
    try:
        try:
            raise group
        except ExceptionGroup:
            # OSError(111, ...) is a ConnectionRefusedError on Linux, an OSError on Windows.
            error = failure_type(number, text)
            expected = "builtins." + type(error).__name__
            raise error
    except OSError as failure:
        log.exception("stopped")
        log.warning("stopped by %s", failure)
        log.warning(failure)
        log.error(f"job failed: {failure}", exc_info=failure)
    asyncio.run(lose_a_task(text))
    log.warning("two %s only one " + values["email"], *["a", "b"])
    log.warning("phone %(phone)s", {"phone": values["phone"]})
    log.warning("%d of 5 done", 3)
    absent(values, caplog.text)
    # A handler that writes the traceback itself, as many collectors do, finds none to write.
    absent(values, "".join(logging.Formatter().formatException(record.exc_info) for record in caplog.records if record.exc_info))
    for kept in (f"{expected} errno={number}", "builtins.ValueError", "ExceptionGroup", "Log message withheld", "stopped by builtins.", "3 of 5 done", "line ", "never retrieved", "exception=builtins.LookupError", f"job failed: {expected}"):
        assert kept in caplog.text, kept
