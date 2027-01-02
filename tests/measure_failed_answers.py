"""AD-53: count what a client receives when a request fails unexpectedly: an answer 500 with a reference, or a dropped connection.

Nothing in the product fails on purpose. While the requests run, the table `clients` carries another name in a database made for tests, so a
real database error reaches the handler of unexpected errors through real uvicorn and real sockets. The table gets its name back at the end.

  python tests/measure_failed_answers.py --out counts.json                 a new SQLite file and its own uvicorn
  python tests/measure_failed_answers.py --without-answered --out …        the same without app/safe_errors.py Answered: only counts
  python tests/measure_failed_answers.py --database --out …                DATABASE_URL and AMC_MIGRATION_DSN of a PostgreSQL named amc_test…
  python tests/measure_failed_answers.py --compose PROJECT --url URL --out …   a disposable Compose stack that is already running

The exit code is 1 when one request gets no answer, or another answer than expected. Only --without-answered accepts that."""
import argparse
import collections
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import itertools
import json
import os
from pathlib import Path
import platform
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

import httpx

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = "X-Error-Reference"
TABLE, AWAY = "clients", "clients_away_for_ad53"
SIZES = (200, 16_000, 70_000, 300_000, 1_000_000, 3_900_000)  # bytes; uvicorn stops reading at 64 KiB until the app asks for more
SLOW_FROM = 70_000
OWN_SERVER = """
import sys, uvicorn
from app import safe_errors
if sys.argv[2] == "without":
    async def plain(self, scope, receive, send):
        await self.app(scope, receive, send)
    safe_errors.Answered.__call__ = plain
uvicorn.run("app.main:app", host="127.0.0.1", port=int(sys.argv[1]), proxy_headers=False, access_log=False, log_level="critical")
"""


def cases(sizes):
    """The route reads its body before it fails, or never reads it. The sender sends it at once, or pauses halfway."""
    for body, size, sending, connection in itertools.product(("read", "unread"), sizes, ("at once", "with a pause"), ("keep-alive", "close")):
        if sending == "at once" or size >= SLOW_FROM:
            yield {"body": body, "bytes": size, "sending": sending, "connection": connection}


def content(case):
    whole = b'{"name":"Synthetic client"}'.rjust(case["bytes"])  # blanks in front are valid JSON
    if case["sending"] == "at once":
        return whole

    def halves():
        yield whole[:len(whole) // 2]
        time.sleep(0.05)
        yield whole[len(whole) // 2:]
    return halves()


def outcome(call, expected, reference=False):
    try:
        answer = call()
    except httpx.TransportError as exc:
        return "dropped", type(exc).__name__
    good = answer.status_code == expected and (not reference or answer.headers.get(REFERENCE))
    return "answered" if good else "other", str(answer.status_code)


def one_case(url, path, headers, case, rounds):
    """One client for the whole case: with keep-alive it offers the connection of a failed request to the next one."""
    told = {"failures": collections.Counter(), "next_requests": collections.Counter()}
    close = {"Connection": "close"} if case["connection"] == "close" else {}
    with httpx.Client(base_url=url, timeout=30, trust_env=False, headers=close) as api:
        for _ in range(rounds):
            method = "POST" if case["body"] == "read" else "GET"
            told["failures"][outcome(lambda: api.request(method, path, headers={**headers, "Content-Type": "application/json"},
                                                         content=content(case)), 500, reference=True)] += 1
            told["next_requests"][outcome(lambda: api.get("/api/health"), 200)] += 1
    return {**case, **{name: table(counts) for name, counts in told.items()}}


def table(counts):
    found = {"requests": sum(counts.values()), "answered": 0, "dropped": 0, "other": 0, "kinds": {}}
    for (group, kind), n in sorted(counts.items()):
        found[group] += n
        if group != "answered":
            found["kinds"][kind] = found["kinds"].get(kind, 0) + n
    return found


def total(rows, name):
    return {key: sum(row[name][key] for row in rows) for key in ("requests", "answered", "dropped", "other")}


def measure(url, path, headers, rounds=10, sizes=SIZES, threads=4):
    with ThreadPoolExecutor(threads) as pool:
        rows = list(pool.map(lambda case: one_case(url, path, headers, case, rounds), cases(sizes)))
    return {"failures": total(rows, "failures"), "next_requests": total(rows, "next_requests"), "cases": rows}


@contextmanager
def away(run):
    """`run` executes one statement as the owner of the database. Whatever happens in between, the table gets its name back."""
    run(f"ALTER TABLE {TABLE} RENAME TO {AWAY}")
    try:
        yield
    finally:
        run(f"ALTER TABLE {AWAY} RENAME TO {TABLE}")


def wait_for(url, alive=lambda: True):
    for _ in range(600):
        try:
            if httpx.get(url + "/api/health", timeout=2, trust_env=False).status_code == 200:
                return
        except httpx.TransportError:
            pass
        assert alive(), "The server stopped before it answered"
        time.sleep(0.1)
    raise TimeoutError("The server did not answer in time")


@contextmanager
def own_server(folder, answered=True, database=None):
    """The app behind uvicorn in a process of its own, on a new SQLite file unless `database` names another one."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    env = {**os.environ, "DATABASE_URL": database or f"sqlite:///{(Path(folder) / 'answers.db').as_posix()}", "PYTHONPATH": str(ROOT)}
    process = subprocess.Popen([sys.executable, "-c", OWN_SERVER, str(port), "with" if answered else "without"], cwd=ROOT, env=env,
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait_for(f"http://127.0.0.1:{port}", lambda: process.poll() is None)
        yield f"http://127.0.0.1:{port}"
    finally:
        process.terminate()
        process.wait(20)


def sqlite_owner(folder):
    def run(statement):
        with closing(sqlite3.connect(Path(folder) / "answers.db", timeout=20)) as db:
            db.execute(statement)
            db.commit()
    return run


def postgres_owner(dsn):
    import psycopg

    def run(statement):
        with psycopg.connect(dsn) as db:
            assert db.info.host in ("127.0.0.1", "localhost", "::1") and db.info.dbname.startswith("amc_test"), "Only a local test database"
            db.execute("SET lock_timeout='20s'")
            db.execute(statement)
    return run


def compose_owner(project):
    def run(statement):
        subprocess.run(["docker", "compose", "-p", project, "exec", "-T", "db", "psql", "-q", "-U", "amc", "-d", "amc", "-v", "ON_ERROR_STOP=1",
                        "-c", "SET lock_timeout='20s'", "-c", statement], cwd=ROOT, check=True, stdout=subprocess.DEVNULL, timeout=60)
    return run


def against(url, owner, project=None, **settings):
    from agency_fixtures import account

    with httpx.Client(base_url=url, timeout=30, trust_env=False) as api:
        person = account(api, "Ad53", project)
        path = f"/api/tenants/{person['tenant']}/clients"
        with away(owner):
            result = measure(url, path, person["headers"], **settings)
        # The same request works again once the table is back, so it was the missing table that failed.
        again = api.post(path, headers=person["headers"], json={"name": "Synthetic client"})
        assert again.status_code == 201, again.status_code
    return result


def run(mode="sqlite", url=None, project=None, answered=True, **settings):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        if mode == "compose":
            wait_for(url)
            return against(url, compose_owner(project), project, **settings)
        os.environ.setdefault("AMC_DEV_MAILBOX_DIR", str(Path(folder) / "mail"))
        database = os.environ["DATABASE_URL"] if mode == "postgres" else None
        owner = postgres_owner(os.environ["AMC_MIGRATION_DSN"]) if mode == "postgres" else sqlite_owner(folder)
        with own_server(folder, answered, database) as own:
            return against(own, owner, **settings)


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--rounds", type=int, default=10)
    parser.add_argument("--without-answered", action="store_true")
    place = parser.add_mutually_exclusive_group()
    place.add_argument("--database", action="store_true")
    place.add_argument("--compose", metavar="PROJECT")
    parser.add_argument("--url")
    args = parser.parse_args(arguments)
    if bool(args.compose) != bool(args.url) or args.compose and args.without_answered:
        parser.error("--compose needs --url, and its server cannot be changed")
    mode = "compose" if args.compose else "postgres" if args.database else "sqlite"
    began = time.monotonic()
    result = run(mode, args.url, args.compose, not args.without_answered, rounds=args.rounds)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    report = {"measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "commit": commit, "mode": mode,
              "client_system": platform.platform(), "python": platform.python_version(), "answered_is_active": not args.without_answered,
              "rounds_per_case": args.rounds, "seconds": round(time.monotonic() - began, 1), **result}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({key: report[key] for key in ("mode", "client_system", "answered_is_active", "seconds", "failures", "next_requests")}))
    clean = all(report[name]["answered"] == report[name]["requests"] for name in ("failures", "next_requests"))
    return 0 if clean or args.without_answered else 1


if __name__ == "__main__":
    sys.exit(main())
