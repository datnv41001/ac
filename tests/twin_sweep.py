"""Rows 1 and 3 of the negative test matrix, measured: an identifier of another scope, in a path, a query or a body, selects nothing.

An existing test runs twice at the same time, in step, in one database. Both twins do the same work, each with its own records, so at every
request the record of the other twin really exists, is of the same kind and is in the same state. Before a request of twin A goes out, the
same request goes out once for each identifier it carries, with the identifier twin B has in the same place, and once with an identifier
nobody has. The two answers must be the same, so the service treats the record of B as one that does not exist; neither holds anything of B
or changes a table. One more request carries all of B's identifiers together, since a mismatch between two fields could refuse a single one
before its scope is asked. Then the request of A itself goes out: it is the control, and only the fields of a request that succeeded count.

`tenant` gives each twin its own organisation. In `client` both work in one organisation, and the records of B belong to another client."""

import inspect
import json
import os
import pkgutil
import re
import sqlite3
import sys
import tempfile
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from secrets import token_hex
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from urllib.parse import parse_qsl, urlsplit

import psycopg
import pytest
from greenlet import getcurrent, greenlet
from psycopg import sql

import agency_fixtures
import pool_lab
from route_inventory import OWN_KEYS, finder
from test_client_decision_scope import bind_of

RANDOM = re.compile(r"[0-9a-f]{8}-?(?:[0-9a-f]{4}-?){3}[0-9a-f]{12}|[0-9a-f]{64}")
# Attempts are counted also when they are refused.
LIMITS = {"identity_windows_dev", "identity_windows"}
MISSING = object()


class Unsuitable(Exception):
    """The test cannot run as twins."""


def leaves(value, at=()):
    """(place, text) of every text in a JSON value; the keys of an object too, since some bodies use identifiers there."""
    if isinstance(value, dict):
        for name, inner in value.items():
            yield from leaves(inner, (*at, name))
    elif isinstance(value, (list, tuple)):
        for number, inner in enumerate(value):
            yield from leaves(inner, (*at, number))
    elif isinstance(value, str):
        yield at, value


def put(value, at, new):
    """A copy of the value with one place changed."""
    if not at:
        return new
    made = list(value) if isinstance(value, (list, tuple)) else dict(value)
    made[at[0]] = put(made[at[0]], at[1:], new)
    return made


def swapped(text, pairs):
    for old, new in pairs.items():
        text = text.replace(old, new)
    return text


def alike(text):
    """An answer without what is new in every answer: identifiers and times."""
    return re.sub(r"\d{4}-\d\d-\d\dT[\d:.]+(Z|[+-]\d\d:\d\d)?", "*", RANDOM.sub("*", text))


def plain(at):
    return ".".join(part for part in at if isinstance(part, str))


def listed(operation, name):
    """The name the inventory has for a field of a body: a field that is a dictionary stands for all its entries."""
    return next((field for field in operation.in_body if name.startswith(field + ".")), name)


class Request:
    def __init__(self, method, url, options):
        split = urlsplit(str(url))
        self.method, self.path, self.options = method.upper(), split.path, options
        given = options.get("params") or {}
        self.query = dict(parse_qsl(split.query, keep_blank_values=True)) | dict(given.items() if hasattr(given, "items") else given)
        self.body = options.get("json")

    def sent(self, client, path=None, query=None, body=None):
        options = {name: value for name, value in self.options.items() if name not in ("params", "json")}
        if (query := self.query if query is None else query):
            options["params"] = query
        if (body := self.body if body is None else body) is not None:
            options["json"] = body
        return client.request(self.method, path or self.path, **options)


class Side:
    """What a scenario sees as `api`. Each request waits until the other twin has come to the same step."""

    def __init__(self, conductor, name):
        self._conductor, self._name = conductor, name

    def request(self, method, url, **options):
        twins = self._conductor
        if twins.direct or getcurrent() not in twins.runs.values():
            return twins.client.request(method, url, **options)
        answer = twins.main.switch(Request(method, url, options))
        if isinstance(answer, Exception):
            raise answer
        return answer

    def __getattr__(self, name):
        if name in ("get", "post", "put", "patch", "delete", "head", "options"):
            return lambda url, **options: self.request(name, url, **options)
        return getattr(self._conductor.client, name)


class Twins:
    def __init__(self, client, mode="tenant", wanted=None, most=2, done=(), store=None, alone=False):
        self.done = done
        self.client, self.mode, self.wanted, self.most, self.direct = client, mode, wanted, most, False
        self.find, self.found, self.problems, self.owner, self.pending, self.keys = finder(), {}, [], {}, [], set()
        self.accounts, self.turn, self.runs, self.seen_text = {"a": [], "b": []}, "a", {}, {}
        self.main, self.steps, self.partly, self.environment = None, 0, False, dict.fromkeys("ab", dict(os.environ))
        self.store, self.attacking = store or Memory(bind_of()), False
        self.replaced = Replaced()
        # A scenario that runs the dispatcher itself needs this: the dispatcher serves the whole database, so each twin first does what follows
        # from its request, before the other one's goes out. Otherwise both go out first: a clock that a scenario moves is moved for both, and a
        # key B has used is then tried by A.
        self.alone = alone
        # Some helpers of the scenarios choose their way to the database by the kind of client they are given.
        self.api_of = type(type(client).__name__, (Side,), {"__module__": type(client).__module__})

    # ---- running

    def account(self, api, label, project=None):
        """In `client` mode the first account, the owner, is one person for both twins. Every other person is their own."""
        side, made = self.turn, self.accounts[self.turn]
        if self.mode == "client" and side == "b" and not made:
            made.append(deepcopy(self.accounts["a"][0]))
        else:
            self.direct = True
            try:
                made.append(self.real_account(self.client, label, project))
            finally:
                self.direct = False
            for name in ("id", "tenant", "email"):
                self.owner.setdefault(made[-1][name], side)
        return made[-1]

    def run(self, scenario, module):
        self.main, self.real_account = getcurrent(), agency_fixtures.account
        closers = {"a": [], "b": []}
        with self.replaced, PatchAll(((agency_fixtures, "account", self.account), (agency_fixtures, "postgres_api", self.side), (pool_lab, "lab_client", self.side))):
            try:
                waiting = {}
                for side in ("a", "b"):
                    self.runs[side] = greenlet(lambda side=side: scenario(**arguments(scenario, module, self.api_of(self, side), closers[side])))
                    waiting[side] = self.resume(side)
                while any(waiting.values()):
                    self.step(waiting)
            except pytest.skip.Exception:  # the rest of the scenario needs the other database
                self.partly = True
            finally:
                for side in ("b", "a"):
                    self.enter(side)
                    self.direct = True
                    for close in reversed(closers[side]):
                        close()
        return self

    @contextmanager
    def side(self, *_):
        """For a test that opens its client itself."""
        yield self.api_of(self, self.turn)

    def enter(self, side):
        """What a scenario puts into the environment, such as a key, or in the place of a function holds for its own twin only."""
        if side != self.turn:
            self.replaced.switch(self.turn, side)
            self.environment[self.turn] = dict(os.environ)
            os.environ.clear()
            os.environ.update(self.environment[side])
            self.turn = side

    def resume(self, side, answer=None):
        """Let one twin work until its next request. Nothing runs at the same time."""
        self.enter(side)
        request = self.runs[side].switch(answer) if answer is not None else self.runs[side].switch()
        return request if isinstance(request, Request) and not self.runs[side].dead else None

    def step(self, waiting):
        a, b = waiting["a"], waiting["b"]
        if not (a and b):
            raise Unsuitable("one twin made more requests than the other")
        operation, other = self.find(a.method, a.path), self.find(b.method, b.path)
        if operation is not other:
            raise Unsuitable(f"the twins left step: {a.method} {a.path} and {b.method} {b.path}")
        self.steps += 1
        self.enter("a")
        tried = self.attack(operation, a, b) if operation else []
        answers = {}
        for side, request in (("a", a), ("b", b)):
            self.enter(side)
            answers[side] = request.sent(self.client)
            self.learn(side, answers[side])
            if self.alone:
                waiting[side] = self.resume(side, answers[side])
        if self.mode == "tenant" and (strange := [item for item, side in self.owner.items() if side == "b" and item in answers["a"].text]):
            self.problems.append((operation and operation.name, "own request", "leaked", answers["a"].status_code, strange, answers["a"].text[:300]))
        if answers["a"].status_code < 400:
            for place, status, kind in tried:
                self.found.setdefault((operation.name, place), Counter())[f"{kind} {status}"] += 1
            self.problems += self.pending
            self.keys |= self.own_keys(a)
            if operation and answers["b"].status_code < 400:
                self.borrow(operation, a, b)
        else:
            self.problems += [item for item in self.pending if item[2] == "leaked"]
        self.pending = []
        if not self.alone:
            for side in ("a", "b"):
                waiting[side] = self.resume(side, answers[side])

    def learn(self, side, answer):
        """An identifier belongs to the twin it was first shown to."""
        for text in RANDOM.findall(answer.text):
            if len(text) != 64:
                self.owner.setdefault(text, side)

    # ---- the other twin's identifiers

    def places(self, operation, a, b):
        """(name of the place, request parts with the other twin's value, that value) for each identifier of a request."""
        found = operation.match.match(a.path), operation.match.match(b.path)
        mine, theirs = ({name: value for name, value in item.groupdict().items()} for item in found)
        for name in mine:
            if mine[name] != theirs[name]:
                start, end = found[0].span(name)
                yield "path", name, dict(path=a.path[:start] + theirs[name] + a.path[end:]), theirs[name]
        for name in a.query:
            if name in b.query and a.query[name] != b.query[name]:
                yield "query", name, dict(query=a.query | {name: b.query[name]}), str(b.query[name])
        if isinstance(a.body, dict) and isinstance(b.body, dict):
            others = dict(leaves(b.body))
            for at, value in leaves(a.body):
                if at in others and others[at] != value:
                    yield "body", listed(operation, plain(at)), dict(body=put(a.body, at, others[at])), others[at]

    def own_keys(self, request):
        return {value for at, value in leaves(request.body) if plain(at) in OWN_KEYS}

    def attack(self, operation, a, b):
        self.pending, tried, together, sent = [], [], {}, set()
        keys = self.own_keys(a)
        if operation.path.startswith("/api/auth/") or keys & self.keys:
            return tried  # a repeated command is answered from its receipt
        places = list(self.places(operation, a, b))
        chosen = [name for _, name, _, value in places if name != "tenant_id" and name.rsplit(".", 1)[-1] not in OWN_KEYS and self.selects(value)]
        # An employee of the agency works for every client. A request that names one record only, or nothing but records of B, is their free
        # choice; what must be refused is a mixture, where the request already stands at a client and names a record of another.
        staff = self.mode == "client" and not self.reads_for_a_client(a)
        if staff and len(chosen) < 2:
            return tried
        for place, name, parts, value in places:
            field = f"{place}:{name}"
            if name.rsplit(".", 1)[-1] in OWN_KEYS and place != "path" or not self.selects(value):
                self.seen_text.setdefault((operation.name, field), value)
                continue
            if place == "path" and name != "tenant_id":
                together.setdefault("path", []).append((name, value))
            elif place == "body":
                whole = together.get("body", a.body)
                at = next(at for at, text in leaves(parts["body"]) if listed(operation, plain(at)) == name and text == value)
                together["body"] = put(whole, at, value)
                sent.add(value)
            if self.due(operation, field):
                tried.append((field, *self.judge(operation, field, a, parts, {value})))
        if not staff and self.due(operation, "all at once"):
            parts = {}
            if len(together.get("path", ())) > 1:
                own, other = operation.match.match(a.path).groupdict(), dict(together["path"])
                parts["path"] = re.sub(r"\{(\w+)\}", lambda item: other.get(item[1], own[item[1]]), operation.path)
                sent |= set(other.values())
            if "body" in together:
                parts["body"] = together["body"]
            if parts:
                tried.append(("all at once", *self.judge(operation, "all at once", a, parts, sent)))
        return tried

    def borrow(self, operation, a, b):
        """A key the caller makes up for its own command: the one B has just used must not open the receipt of B. The command may succeed,
        so this needs a database that can be put back."""
        if not isinstance(self.store, Memory) or not isinstance(a.body, dict) or not isinstance(b.body, dict):
            return
        others = dict(leaves(b.body))
        for at, value in leaves(a.body):
            name = plain(at)
            if name.rsplit(".", 1)[-1] not in OWN_KEYS or others.get(at, value) == value or not self.due(operation, "body:" + name):
                continue
            before = self.image()
            answer = a.sent(self.client, body=put(a.body, at, others[at]))
            self.changed(before)
            shown = [item for item, side in self.owner.items() if side == "b" and item != others[at] and item in answer.text]
            kind = "leaked" if shown else "broke" if answer.status_code >= 500 else "own"
            self.found.setdefault((operation.name, "body:" + name), Counter())[f"{kind} {answer.status_code}"] += 1
            if kind != "own":
                self.problems.append((operation.name, "body:" + name, kind, answer.status_code, shown, answer.text[:300]))

    def reads_for_a_client(self, request):
        """Whether the sender is a person of a client, who has that one client only."""
        sent = (request.options.get("headers") or {}).get("Authorization")
        sender = [who["id"] for who in self.accounts["a"] if who["headers"]["Authorization"] == sent]
        found = re.match(r"/api/tenants/([^/?]+)", request.path)
        return bool(sender and found) and ("client_viewer",) in map(tuple, self.store.rows(
            "SELECT role FROM memberships WHERE tenant_id=? AND user_id=?", found[1], sender[0]))

    def selects(self, value):
        """Only the identifiers of records: a digest or an address is compared with a record, it does not choose one."""
        known = re.sub(r"^\d:", "", value)  # the cursor of a list carries its rank in front of the identifier
        return bool(RANDOM.fullmatch(known)) and len(known) != 64 and self.owner.get(known) != "a"

    def due(self, operation, field):
        swept = sum(count for kind, count in self.found.get((operation.name, field), Counter()).items() if not kind.startswith("named"))
        return swept < self.most and (operation.name, field) not in self.done and (self.wanted is None or field == "all at once" or (operation.name, field) in self.wanted)

    def judge(self, operation, field, request, parts, sent):
        before, self.attacking = self.image(), True
        answer = request.sent(self.client, **parts)
        self.attacking = False
        changed = self.changed(before)
        nobody = {value: RANDOM.sub(lambda found: str(uuid4()) if "-" in found[0] else token_hex(len(found[0]) // 2), value) for value in sent}
        control = request.sent(self.client, **json.loads(swapped(json.dumps(parts), nobody)))
        self.changed(before)
        status, text = answer.status_code, answer.text
        shown = sorted(item for item, side in self.owner.items() if side == "b" and item not in sent and item in text)
        if status >= 500:
            kind = "broke"
        elif shown:
            kind = "leaked"
        elif changed and status < 400 and (status, alike(text)) == (control.status_code, alike(control.text)):
            kind = "named"  # the name the caller gives to something new of its own: the one B uses works like any other
        elif changed:
            kind = "changed"
        elif (status, swapped(text, nobody)) != (control.status_code, control.text):
            kind = "told apart"
        else:
            # Same answer as for an identifier nobody has, and no row written: a read or a check that found nothing.
            kind = "refused" if status >= 400 else "empty"
        if kind not in ("refused", "empty", "named"):
            self.pending.append((operation.name, field, kind, status, changed, text[:300], control.status_code, control.text[:300]))
        return status, kind

    def image(self):
        return self.store.image()

    def changed(self, before):
        return self.store.changed(before)


class Memory:
    """The SQLite database of a test, whole. A change is taken back, so that the twins go on from the same state."""

    def __init__(self, bind):
        self.raw = bind.raw_connection().driver_connection

    def image(self):
        return self.raw.serialize()

    def rows(self, query, *values):
        return self.raw.execute(query, values).fetchall()

    def changed(self, before):
        """Names of the tables a request changed."""
        if (after := self.raw.serialize()) == before:
            return []
        counts = []
        for image in (before, after):
            other = sqlite3.connect(":memory:")
            other.deserialize(image)
            names = [row[0] for row in other.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            counts.append({name: sorted(map(repr, other.execute(f'SELECT * FROM "{name}"'))) for name in names})
            other.close()
        # Put back by a backup, which makes the connection prepare its cached statements again. To deserialize into a connection in use leaves
        # them pointing at the schema that is gone; Python crashed there on Linux (GitHub run 520).
        self.raw.rollback()
        saved = sqlite3.connect(":memory:")
        saved.deserialize(before)
        saved.backup(self.raw)
        saved.close()
        return sorted(name for name in counts[1] if counts[0].get(name) != counts[1][name] and name not in LIMITS)


class Server:
    """Every table of a disposable PostgreSQL database, read past the row policies as one number each. Nothing can be taken back here."""

    def __init__(self, dsn):
        self.owner = psycopg.connect(dsn, autocommit=True)
        assert self.owner.info.dbname.startswith("amc_test")
        assert self.owner.execute("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user").fetchone()[0]
        tables = self.owner.execute("SELECT schemaname, tablename FROM pg_tables WHERE schemaname NOT IN ('pg_catalog','information_schema')").fetchall()
        assert len(tables) > 100
        self.query = sql.SQL(" UNION ALL ").join(
            sql.SQL("SELECT {}, count(*), sum(hashtextextended(t::text, 0)) FROM {} t").format(sql.Literal(name), sql.Identifier(schema, name))
            for schema, name in tables if name not in LIMITS)

    def image(self):
        return sorted(self.owner.execute(self.query).fetchall())

    def rows(self, query, *values):
        return self.owner.execute(query.replace("?", "%s"), values).fetchall()

    def changed(self, before):
        after = self.image()
        # Attempts are counted. A sweep makes hundreds from one address, and the limit is not what it looks at.
        self.owner.execute("DELETE FROM amc_acl.identity_windows")
        return sorted({row[0] for row in set(before) ^ set(after)})

    def close(self):
        self.owner.close()


class Replaced:
    """What the twins put in the place of something with `monkeypatch`, each for itself. Without this the second twin would keep the
    replacement of the first one as the thing to put back, and leave it behind for every scenario after it."""

    def __init__(self):
        self.first, self.own = {}, {"a": {}, "b": {}}

    def __enter__(self):
        put, put_item = pytest.MonkeyPatch.setattr, pytest.MonkeyPatch.setitem

        def setattr_(patcher, target, name, *rest, **more):
            home, label = (pkgutil.resolve_name(target.rpartition(".")[0]), target.rpartition(".")[2]) if isinstance(target, str) else (target, name)
            self.note(False, home, label)
            return put(patcher, target, name, *rest, **more)

        def setitem_(patcher, target, name, value):
            self.note(True, target, name)
            return put_item(patcher, target, name, value)
        self.patches = [patch.object(pytest.MonkeyPatch, "setattr", setattr_), patch.object(pytest.MonkeyPatch, "setitem", setitem_)]
        for item in self.patches:
            item.start()
        return self

    def __exit__(self, *_):
        for item in self.patches:
            item.stop()
        for place, (home, value) in self.first.items():
            self.write(place, home, value)

    def note(self, item, home, name):
        place = (item, id(home), name)
        if place not in self.first and home is not os.environ:  # `enter` keeps the whole environment of each twin
            self.first[place] = home, self.read(place, home)

    def switch(self, before, after):
        for place, (home, value) in self.first.items():
            self.own[before][place] = self.read(place, home)
            self.write(place, home, self.own[after].get(place, value))

    @staticmethod
    def read(place, home):
        item, _, name = place
        return home.get(name, MISSING) if item else vars(home).get(name, MISSING) if hasattr(home, "__dict__") else getattr(home, name, MISSING)

    def write(self, place, home, value):
        item, _, name = place
        if self.read(place, home) is value:
            return
        if item:
            home.pop(name, None) if value is MISSING else home.__setitem__(name, value)
        elif value is MISSING:
            delattr(home, name)
        else:
            setattr(home, name, value)


class PatchAll:
    """Whoever asks the test helpers for an account or for a client gets the one of the twin that is working."""

    def __init__(self, given):
        loaded = list(sys.modules.values())
        self.given = [(name, value, getattr(home, name)) for home, name, value in given]
        self.patches = [patch.object(module, name, value) for home, name, value in given for real in [getattr(home, name)]
                        for module in loaded if getattr(module, name, None) is real]

    def __enter__(self):
        for item in self.patches:
            item.start()

    def __exit__(self, *_):
        for item in reversed(self.patches):
            item.stop()
        # A module that the scenario itself was the first to import took our stand-in for the helper and would keep it, client and all.
        for module in list(sys.modules.values()):
            for name, value, real in self.given:
                if getattr(module, "__dict__", {}).get(name) is value:
                    setattr(module, name, real)


def first_parameters(function):
    """The first case of a parametrized test."""
    chosen = {}
    for mark in getattr(function, "pytestmark", ()):
        if mark.name == "parametrize" and not mark.kwargs.get("indirect"):
            names, values = mark.args[0], next(iter(mark.args[1]))
            marked = hasattr(values, "marks")
            values = values.values if marked else values
            names = [item.strip() for item in names.split(",")] if isinstance(names, str) else list(names)
            chosen.update(zip(names, values if len(names) > 1 or marked else [values]))
    return chosen


def arguments(function, module, api, closers, made=None, param=None):
    """The fixtures of a test, made for one twin. They come from the module of the test and from agency_fixtures."""
    if made is None:
        made = {"api": api, "client": api}
        for name, value in vars(module).items():  # what the module does before each of its tests, asked for or not
            if getattr(getattr(value, "_fixture_function_marker", None), "autouse", False) is True:
                made[name] = fixture(name, module, api, closers, made, param)
    chosen, found = first_parameters(function), {}
    for name in inspect.signature(function).parameters:
        if name in chosen:
            found[name] = chosen[name]
            continue
        if name not in made:
            made[name] = fixture(name, module, api, closers, made, param)
        found[name] = made[name]
    return found


def fixture(name, module, api, closers, made, param):
    if name == "monkeypatch":
        own = pytest.MonkeyPatch()
        closers.append(own.undo)
        return own
    if name == "tmp_path":
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        closers.append(folder.cleanup)
        return Path(folder.name)
    if name == "request":
        return SimpleNamespace(param=param)
    definition = getattr(module, name, None) or getattr(agency_fixtures, name, None)
    if not hasattr(definition, "_get_wrapped_function"):
        raise Unsuitable(f"no fixture {name} for twins")
    function = definition._get_wrapped_function()
    params = definition._fixture_function_marker.params
    home = inspect.getmodule(function)
    value = function(**arguments(function, home, api, closers, made, params[0] if params else None))
    if inspect.isgenerator(value):
        running, value = value, next(value)
        closers.append(lambda: next(running, None))
    return value
