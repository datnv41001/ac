"""A loopback stand-in for the model server: it answers the gateway's own request with text of the asked shape, and it says what it is.

It names no build and no weights, so the chain checker never takes a run on it for a run on the pinned model."""
import json
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread


def value(name, spec):
    if spec["type"] == "array":
        return [value(name, spec["items"])]
    if spec.get("enum"):
        return spec["enum"][0]
    text = "Câu mẫu của máy giả cho mục " + name.replace("_", " ") + ", người biên tập cần viết lại."
    return text[:spec.get("maxLength", len(text))].strip().ljust(spec.get("minLength", 0), ".")


class Handler(BaseHTTPRequestHandler):
    def answer(self, body):
        reply = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)

    def do_GET(self):
        self.answer({"fixture": True} if self.path == "/props" else {"data": [{"id": "amc-local"}]})

    def do_POST(self):
        schema = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["response_format"]["json_schema"]["schema"]
        content = json.dumps({name: value(name, spec) for name, spec in schema["properties"].items()}, ensure_ascii=False)
        self.answer({"choices": [{"finish_reason": "stop", "message": {"content": content}}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}})

    def log_message(self, *args):
        pass


@contextmanager
def fixture_model():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/v1"
    finally:
        server.shutdown()
        server.server_close()
