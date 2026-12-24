import pytest


def test_long():
    raise RuntimeError("Apply the PostgreSQL schema migrations before starting the API")


def test_dict():
    assert {"a": 1, "b": [1, 2, 3], "c": "x" * 200} == {}
