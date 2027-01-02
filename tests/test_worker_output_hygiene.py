"""Row 8 of the negative test matrix for the processes without the web app: what a worker prints when it fails names nobody (AD-15).

The container keeps the output of a worker as a log. A statement that fails is quoted by its exception with every bound value, and the
dispatcher binds the whole instruction for the model, with the facts of a customer in it."""

import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from psycopg.conninfo import conninfo_to_dict
from sqlalchemy import URL

from test_pool_dispatch import pool_lab  # noqa: F401  (a fixture)
from test_redaction import absent, private

ROOT = Path(__file__).resolve().parents[1]
# Programs a person starts by hand; they end after one answer and hold no text of a customer.
BY_HAND = {"edge_guard.py", "production_creative.py"}


def output(*command, env=(), timeout=60):
    done = subprocess.run([sys.executable, "-X", "utf8", *command], cwd=ROOT, capture_output=True, encoding="utf-8", timeout=timeout,
                          env=os.environ | {"PYTHONPATH": str(ROOT)} | dict(env))
    return done.returncode, done.stdout + done.stderr


@pytest.mark.parametrize("where", ["main", "thread", "log", "warning"])
def test_a_worker_that_fails_prints_what_and_where_but_no_value(where):
    values = private({"headers": {"Authorization": "Bearer eyJhbGciOiJ9.eyJzdWIi.c2ln"}})
    code = """
import json, logging, sys, threading
from sqlalchemy.exc import IntegrityError
from app import redaction
redaction.watch_process()
text = json.loads(sys.argv[1])
def fail():
    try:
        raise ValueError("Failing row contains (" + text + ")")
    except ValueError as cause:
        raise IntegrityError("INSERT INTO attempts (body) VALUES (:body)", {"body": text}, cause) from cause
if sys.argv[2] == "thread":
    running = threading.Thread(target=fail); running.start(); running.join()
elif sys.argv[2] == "log":
    try:
        fail()
    except IntegrityError as failed:
        logging.getLogger("some.library").exception("stopped: %s", failed)
elif sys.argv[2] == "warning":
    from pydantic import BaseModel
    class Customer(BaseModel):
        orders: int
    Customer.model_construct(orders=text).model_dump()
else:
    fail()
"""
    import json

    status, told = output("-c", code, json.dumps(" ".join(values.values())), where)
    assert status == (1 if where == "main" else 0)
    absent(values, told)
    if where == "warning":
        assert "UserWarning at " in told and "main.py" in told
        return
    assert "sqlalchemy.exc.IntegrityError" in told and "builtins.ValueError" in told and "in fail" in told


def test_the_process_that_asks_the_model_prints_no_instruction_or_reply(monkeypatch, capfd):
    from app import workforce_worker
    from app.workforce_gateway import Gateway

    values, sent = private({"headers": {"Authorization": "Bearer eyJhbGciOiJ9.eyJzdWIi.c2ln"}}), []

    def receive(config, body):
        raise KeyError(body["messages"])

    class Pipe:
        send, close = sent.append, lambda self: sent.append("closed")

    monkeypatch.setattr(workforce_worker, "receive", receive)
    workforce_worker._child(Pipe(), Gateway("local", "amc-local", "http://localhost/v1", 0, 0, 180), {"messages": " ".join(values.values())})
    told = "".join(capfd.readouterr())
    absent(values, told)
    # The parent sees a closed pipe without an answer, as it does for a process that died.
    assert sent == ["closed"] and "builtins.KeyError" in told and "in _child" in told


def test_every_process_of_the_product_watches_what_it_prints():
    started = {}
    for file in (ROOT / "app").glob("*.py"):
        for node in ast.parse(file.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.If) and "__main__" in ast.unparse(node.test):
                started[file.name] = ast.unparse(node.body[0]) == "redaction.watch_process()"
    assert {name for name, watched in started.items() if not watched} == BY_HAND
    assert {"pool_dispatch.py", "pool_worker.py", "workforce_worker.py"} <= set(started)


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Set AMC_TEST_PG=1 to run PostgreSQL acceptance tests")
@pytest.mark.parametrize("watched", [True, False])
def test_the_dispatcher_prints_no_instruction_when_its_insert_fails(pool_lab, watched):  # noqa: F811
    """The real process, the real INSERT, and a refusal of PostgreSQL that quotes the instruction whole (the libraries cut a long value in the
    middle, so a name would be missing by luck). Without the watch the same run shows all of it."""
    lab, login = pool_lab, None
    login = conninfo_to_dict(lab.logins[0][1])
    url = URL.create("postgresql+psycopg", login["user"], login["password"], login["host"], int(login["port"]), login["dbname"])
    lab.owner.execute("""create function amc_ops.synthetic_refusal() returns trigger language plpgsql as
        $$ begin raise exception 'synthetic' using errcode='23514', detail='Failing row contains ('||new.body::text||')'; end $$""")
    lab.owner.execute("create trigger synthetic_refusal before insert on amc_ops.attempts for each row execute function amc_ops.synthetic_refusal()")
    try:
        bare = "import runpy; from app import redaction; redaction.watch_process = lambda: None; runpy.run_module('app.pool_dispatch', run_name='__main__')"
        status, told = output(*(("-m", "app.pool_dispatch") if watched else ("-c", bare)), env={"AMC_DISPATCH_URL": url.render_as_string(hide_password=False),
                                                              "AMC_WORKFORCE_PROVIDER": "local", "AMC_LOCAL_MODEL_URL": "http://localhost/v1"})
    finally:
        lab.owner.execute("drop function amc_ops.synthetic_refusal() cascade")
    assert status == 1 and "sqlalchemy.exc.IntegrityError" in told and "in dispatch" in told and login["password"] not in told
    assert not watched or "sqlstate=23514" in told
    words = {"notebook", "Notebook reference for client", "Failing row", "messages", "[parameters:", "[SQL:"}
    assert {word for word in words if word in told} == (set() if watched else words)


def test_the_database_server_logs_a_failed_statement_without_its_values():
    """PostgreSQL writes its own log, past our filter. By default a refused row stands there whole, and so does the text of the statement."""
    service = (ROOT / "compose.yaml").read_text(encoding="utf-8").split("  migrate:")[0]
    command = json.loads(re.search(r"^    command: (\[.*\])$", service, re.M)[1])
    assert command == ["postgres", "-c", "log_error_verbosity=terse", "-c", "log_min_error_statement=panic"]
    guide = (ROOT / "docs/SERVER.md").read_text(encoding="utf-8")
    for name in ("log_error_verbosity", "log_min_error_statement"):  # whoever turns the detail on reads how to turn it off
        assert f"ALTER DATABASE amc SET {name}" in guide and f"ALTER DATABASE amc RESET {name}" in guide
    for file in (*(ROOT / "app").glob("*.py"), *(ROOT / "migrations").rglob("*.sql"), *(ROOT / "migrations").glob("*.py")):
        assert not re.search(r"log_(parameter|statement|min|error|duration)", file.read_text(encoding="utf-8")), file.name
