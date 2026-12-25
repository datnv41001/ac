"""Vietnamese text search: case, Unicode form and spacing never matter, accents matter only when they help.

A query without accents finds accented and unaccented text. A query with accents finds the same accents; when nothing in the
whole scope has them it is read without accents. So «hòa» finds «hoà» only while nothing is spelled «hòa»; «hoa» finds both.
Stored text is never changed.
Python and PostgreSQL apply the same steps. A PostgreSQL cluster with the C locale lowers ASCII letters only, so the text is
decomposed first: then a Vietnamese letter is an ASCII letter with marks, except đ, which is translated by name.
"""

import re
import unicodedata

from sqlalchemy import String, literal, or_, select
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.sql.functions import FunctionElement

# Both patterns are read by Python and by PostgreSQL. Every space is listed because \s depends on the locale there.
MARKS = r"[\u0300-\u036f]+"
SPACES = r"[ \t\n\r\u00a0\u2000-\u200a\u202f\u3000]+"


def exact(text):
    """The text in lower case and one Unicode form, with its accents."""
    text = re.sub(SPACES, " ", unicodedata.normalize("NFD", text))
    return unicodedata.normalize("NFC", text.replace("Đ", "đ").lower())


def plain(text):
    """The same without accents: «Áo Mưa» and «ao mua» become equal."""
    text = re.sub(SPACES, " ", re.sub(MARKS, "", unicodedata.normalize("NFD", text)))
    return unicodedata.normalize("NFC", text.replace("đ", "d").replace("Đ", "d").lower())


class sql_exact(FunctionElement):
    type = String()
    inherit_cache = True


class sql_plain(FunctionElement):
    type = String()
    inherit_cache = True


@compiles(sql_exact, "postgresql")
def _exact_postgresql(element, compiler, **kw):
    text = f"regexp_replace(normalize({compiler.process(element.clauses, **kw)}, NFD), '{SPACES}', ' ', 'g')"
    return f"normalize(lower(translate({text}, 'Đ', 'đ')), NFC)"


@compiles(sql_plain, "postgresql")
def _plain_postgresql(element, compiler, **kw):
    text = f"regexp_replace(normalize({compiler.process(element.clauses, **kw)}, NFD), '{MARKS}', '', 'g')"
    return f"normalize(lower(translate(regexp_replace({text}, '{SPACES}', ' ', 'g'), 'đĐ', 'dd')), NFC)"


@compiles(sql_exact, "sqlite")
def _exact_sqlite(element, compiler, **kw):
    return f"amc_search_exact({compiler.process(element.clauses, **kw)})"


@compiles(sql_plain, "sqlite")
def _plain_sqlite(element, compiler, **kw):
    return f"amc_search_plain({compiler.process(element.clauses, **kw)})"


def register_sqlite(connection):
    for name, rule in (("amc_search_exact", exact), ("amc_search_plain", plain)):
        connection.create_function(name, 1, lambda value, rule=rule: None if value is None else rule(str(value)), deterministic=True)


def _contains(rule, columns, query):
    # The database folds the query too, so both sides follow its own idea of lower case. Folding adds no wildcard.
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = rule(literal("%" + escaped + "%", String))
    return or_(*(rule(column).like(pattern, escape="\\") for column in columns))


def matches(db, scope, columns, query):
    """The condition that one of the columns contains the query as literal text.

    `scope` is the select with every tenant, brand, visibility and state filter but without the page cursor: the rule is
    chosen once for all pages, and a row the reader may not see cannot influence it.
    """
    query = query.strip()
    same_accents = _contains(sql_exact, columns, query)
    bare = plain(query)
    if not bare.strip():
        return same_accents  # only loose accent marks: without them nothing is left to search for
    if bare != exact(query) and db.scalar(select(scope.where(same_accents).exists())):
        return same_accents
    return _contains(sql_plain, columns, query)
