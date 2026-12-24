import pytest

NEED = False


@pytest.fixture
def gate_only(request):
    variant = getattr(request.node, "callspec", None)
    if variant is not None and variant.params.get("api") == "postgres":
        pytest.skip("The content gate lab is SQLite-only: it pins the registry in place of a publisher")


@pytest.mark.skipif(NEED, reason="needs the pinned local model at AMC_LOCAL_MODEL_URL")
def test_decorator():
    assert True


@pytest.mark.skip(reason="unconditional marker")
def test_marker():
    assert True


@pytest.mark.parametrize("api", ["sqlite", "postgres"])
def test_fixture(api, gate_only):
    assert True


@pytest.mark.parametrize("api", ["sqlite", "postgres"])
def test_body(api):
    if api == "sqlite":
        pytest.skip("Row policies and the receiver's proof exist on PostgreSQL only")


def test_fails():
    assert 1 == 2
