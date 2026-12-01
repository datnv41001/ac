"""Reviewed D3.1 request body SHA-256 values used by both arms and the host sealer."""

import json


WEIGHTS = {
    "A": ["74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db  qwen2.5-0.5b-instruct-q4_k_m.gguf"],
    "B": [
        "dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db  qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf",
        "539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a  qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf",
    ],
}

REQUESTS = {
    "SC01": "79dcda24dc175fea477064a78257abb11a2754aafece6347a633ac1f68ee9920",
    "SC02": "b3c9664c42c2b926e4c2cbc404cb120742bba40aa101da5318b0328916eef6ae",
    "SC03": "4a806f69cb0ec3dafb89a4083dbc04540aaa0aa1b838fe4152d9e7c16ef5daef",
    "SC04": "d845f6b8355d019cb6592c072b7f213137b8d130ce851cecadbbbe6a6b10f177",
    "SC05": "ff20f677a3be3ec76b403868562cf9e22b48d8c0283b84577868e09b6e4bfe90",
    "SC06": "216eb91caa5f9e379f11ed5ec9784dd3cc7357323a93a6690e7765242a142c13",
    "SC07": "189971d277934f6b29f041f3a7f23e2055af6a28240469a0455a7709ecfd8a1f",
    "SC08": "c561a87bbe43943169c7e8be5069302057285f7852f9011abb2659e606c52e4d"
}


def verify_arm(out, arm, slots):
    from matched_admission import admit

    admission = json.loads((out / "matched-admission.json").read_bytes())
    admit(admission["ram_bytes"], admission["disk_bytes"])
    ctx = json.loads((out / "context.json").read_bytes())
    return (
        ctx["arm"] == admission["arm"] == arm
        and ctx["n_ctx"] == 8192
        and ctx["slots"] == 1
        and (out / "model.sha256").read_text().splitlines() == WEIGHTS[arm]
        and set(ctx["tokenizer"]) == set(REQUESTS)
        and all(ctx["tokenizer"][k]["tokens"] == slots[k]["usage"]["input_tokens"] for k in REQUESTS)
    )
