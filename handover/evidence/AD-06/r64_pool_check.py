"""Which pool does the browser fixture's engine get, and why (r64)."""
import sqlalchemy
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

path = "C:/Users/PC/AppData/Local/Temp/pytest-of-PC/pytest-0/knowledge.sqlite"
url = make_url("sqlite:///" + path)
print("sqlalchemy", sqlalchemy.__version__)
print("url", url, "| database", repr(url.database), "| url.database in memory list:", url.database in (None, "", ":memory:"))
print("dialect pool class", url.get_dialect()().get_pool_class(url).__name__)
engine = create_engine(url, connect_args={"check_same_thread": False, "timeout": 20})
print("engine pool", type(engine.pool).__name__)
