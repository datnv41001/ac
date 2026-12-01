"""Count the eight rendered ChatML prompts offline. No model server or generation."""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from scripts.fetch_workforce_model import DIGEST


def count(directory, tokenizer, gguf):
    with gguf.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    if checksum != DIGEST:
        raise ValueError("Model file differs from the verified project pin")
    rows = []
    with TemporaryDirectory() as folder:
        prompt = Path(folder) / "prompt.txt"
        for index in range(1, 9):
            case = f"SC{index:02}"
            record = json.loads((directory / (case + ".json")).read_bytes())
            body = record["request"]
            if record["case"] != case or body["model"] != "amc-local" or body["max_tokens"] != 512:
                raise ValueError(f"Unexpected request identity for {case}")
            chat = "".join("<|im_start|>" + m["role"] + "\n" + m["content"] + "<|im_end|>\n" for m in body["messages"]) + "<|im_start|>assistant\n"
            prompt.write_bytes(chat.encode())
            output = subprocess.check_output([str(tokenizer), "--offline", "--no-bos", "--ids", "-m", str(gguf), "-f", str(prompt)], timeout=60)
            ids = ast.literal_eval(output.decode().strip())
            if not isinstance(ids, list) or not ids or any(type(t) is not int for t in ids):
                raise ValueError("Invalid tokenizer result")
            rows.append(dict(case=case, chatml_tokens=len(ids), **record["estimate"]))
    return {
        "model_sha256": checksum,
        "model_alias": "amc-local",
        "calls_executed": 0,
        "maximum_calls_proposed": 8,
        "concurrency": 1,
        "retries": 0,
        "cases": rows,
        "chatml_tokens_total": sum(r["chatml_tokens"] for r in rows),
        "gateway_input_ceiling": sum(r["input_token_reservation"] for r in rows),
        "maximum_completion_tokens": sum(r["output_token_cap"] for r in rows),
        "maximum_provider_cost_microusd": sum(r["provider_cost_cap_microusd"] for r in rows),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory", "tokenizer", "gguf"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(count(args.directory, args.tokenizer.resolve(), args.gguf.resolve()), indent=2))
