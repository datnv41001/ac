"""Produce an offline case-level comparison plan from the immutable Phase B archive."""

import hashlib
import json
from pathlib import Path
import zipfile

from scripts import wf03_semantic_d31 as candidate
from scripts.wf03_semantic_adapter import reservation

DATA = Path(__file__).resolve().parents[1] / "docs/evaluation/mi04-d31"
ZIP_SHA = "929382a5132e9330d44e233832defcfb5d9a3a7bda481bcd8b1b839d98001686"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest_body(body):
    return sha(json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())


def study(requests_dir=None):
    archive = DATA / "MI04-FIRST-RETURN.zip"
    if sha(archive.read_bytes()) != ZIP_SHA:
        raise ValueError("archive_changed")
    with zipfile.ZipFile(archive) as z:
        members = json.loads(z.read("MANIFEST.json"))
        if len(z.namelist()) != 40 or set(z.namelist()) != set(members) | {"MANIFEST.json"} or any(sha(z.read(n)) != h for n, h in members.items()):
            raise ValueError("member_integrity")
        matrix = json.loads(z.read("matrix.json"))
        accounts = json.loads(z.read("accounting.json"))
        slots = {}
        for n in range(1, 9):
            key = f"SC{n:02}"
            old = json.loads(json.loads(z.read(key + ".request.json"))["wire_utf8"])
            if old.pop("seed") != 42 or digest_body(old) != matrix[key]["request_digest"]:
                raise ValueError("request_integrity")
            ctx = json.loads(old["messages"][1]["content"])
            src = {s["id"]: s["text"] for s in ctx["sources"]}
            claims = [dict(handle=s["id"], wording=s["text"], complete_lines=s["qualified_lines"]) for s in ctx["sources"]]
            body = candidate.request({"scope": {"audience": ctx["buyer"]}, "claims": claims}, ctx)
            if body["messages"][1] != old["messages"][1]:
                raise ValueError("source_input_changed")
            if requests_dir is not None:
                doc = dict(case=key, request=body, estimate=reservation(body))
                (requests_dir / (key + ".json")).write_bytes((json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode())
            raw = json.loads(z.read(key + ".raw"))
            refs = json.loads(raw["choices"][0]["message"]["content"])["citations"]
            slots[key] = dict(
                raw_sha256=sha(z.read(key + ".raw")),
                http=json.loads(z.read(key + ".http.json"))["status"],
                ledger=accounts["slots"][key],
                usage=matrix[key]["usage"],
                validator=matrix[key]["validator"],
                latency_ms=matrix[key]["latency_ms"],
                bad_handle=sum(r["handle"] not in src for r in refs),
                bad_quote_at_valid_handle=sum(r["handle"] in src and r["quote"] not in src[r["handle"]] for r in refs),
                total_citations=len(refs),
                d31_request_sha256=digest_body(body),
                **reservation(body),
            )
        rows = [json.loads(line) for line in z.read("resources.jsonl").splitlines()]
        return dict(
            source_archive_sha256=ZIP_SHA, cases=slots, execution=accounts["execution_verdict"],
            quality="FAIL (independent reviewer)", telemetry_coverage=accounts["telemetry_coverage"],
            cleanup=json.loads(z.read("cleanup.json")), samples=len(rows),
            min_ram_gib=min(r["available_kib"] for r in rows) / 2**20,
            min_disk_gib=min(r["disk_free"] for r in rows) / 2**30,
            max_engine_rss_gib=max(r["engine_rss_kib"] for r in rows) / 2**20,
            reserve_per_arm=sum(s["input_token_reservation"] for s in slots.values()),
            maximum_single_reservation=max(s["input_token_reservation"] for s in slots.values()),
        )


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, ensure_ascii=False))
