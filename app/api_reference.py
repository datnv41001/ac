"""The list of routes for a developer, off unless the operator sets AMC_API_REFERENCE=on.

FastAPI's own pages run a script from a public host on the address of the product. This one is written by the server: no script, no
file and no request to anybody. It shows names and types, no data."""
from functools import lru_cache
from html import escape
import os

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

STYLE = """:root{color-scheme:light dark}body{font:16px/1.5 system-ui,sans-serif;max-width:70rem;margin:auto;padding:1rem;overflow-wrap:anywhere}
summary{min-height:44px;display:flex;gap:.75rem;align-items:center;flex-wrap:wrap;cursor:pointer}details{border-top:1px solid #8888}
code{font-family:ui-monospace,monospace}li{margin:.25rem 0}a{color:LinkText}summary:focus-visible,a:focus-visible{outline:3px solid Highlight}"""


def kind(schema: dict) -> str:
    if ref := schema.get("$ref"):
        name = escape(ref.rsplit("/", 1)[1])
        return f'<a href="#{name}">{name}</a>'
    if choices := schema.get("anyOf") or schema.get("oneOf"):
        return " hoặc ".join(map(kind, choices))
    if values := schema.get("enum") or ("const" in schema and [schema["const"]]):
        return " | ".join(f"<code>{escape(str(value))}</code>" for value in values)
    if schema.get("type") == "array":
        return "danh sách " + kind(schema.get("items", {}))
    return escape(" ".join(filter(None, (schema.get("type", "bất kỳ"), schema.get("format")))))


def line(name, schema, required):
    return f"<li><code>{escape(name)}</code>: {kind(schema)}{', bắt buộc' if required else ''}</li>"


def written(document: dict) -> str:
    routes, models = [], []
    for path, methods in document["paths"].items():
        for method, operation in methods.items():
            lines = [line(p["name"], p.get("schema", {}), p.get("required")) for p in operation.get("parameters", ())]
            for content in operation.get("requestBody", {}).get("content", {}).values():
                lines.append(f"<li>Nội dung gửi lên: {kind(content.get('schema', {}))}</li>")
            routes.append(f"<details><summary><strong>{escape(method.upper())}</strong> <code>{escape(path)}</code> {escape(operation.get('summary', ''))}</summary>"
                          f"<p>{escape(operation.get('description', ''))}</p><ul>{''.join(lines)}</ul></details>")
    for name, model in document.get("components", {}).get("schemas", {}).items():
        items = "".join(line(key, item, key in model.get("required", ())) for key, item in model.get("properties", {}).items())
        models.append(f'<section id="{escape(name)}"><h3>{escape(name)}</h3><ul>{items or f"<li>{kind(model)}</li>"}</ul></section>')
    title = escape(document["info"]["title"])
    return (f'<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{title}</title><style>{STYLE}</style>'
            f'<main><h1>Tài liệu API</h1><p>{title}. {len(routes)} đường gọi. Bản cho máy đọc: <a href="/openapi.json">openapi.json</a></p>'
            f"<h2>Đường gọi</h2>{''.join(routes)}<h2>Mẫu dữ liệu</h2>{''.join(models)}</main></html>")


def install(app: FastAPI) -> None:
    if os.getenv("AMC_API_REFERENCE") != "on":
        return
    page = lru_cache(maxsize=1)(lambda: written(app.openapi()))
    # Plain functions: the first call reads every route for some seconds and must not stop the server.
    app.add_api_route("/docs", lambda: HTMLResponse(page()), include_in_schema=False)
    app.add_api_route("/openapi.json", lambda: app.openapi(), include_in_schema=False)
