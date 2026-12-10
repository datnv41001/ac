"""Compare four previously published DEV first returns on byte-identical inputs."""
import argparse
import hashlib
import json
from zipfile import ZipFile


RUNS = (
    ("efdedf4711f47d048839342aced79b951378ee0b", "6d34b9f8ebae24ed6fe0cc294f9f101e40ebe9d601fe1cb1f3626427c571a3c2"),
    ("109b13524e72a8d45df67bd5a49c7b4a753d4181", "fbbf4f35823b15eb04892fa4318fdec2cf1f78d2bdfbf248b4e15ad2201554f4"),
)


def samples(path, commit, expected):
    result = {}
    with open(path, "rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != expected:
            raise ValueError("Archive digest mismatch")
        file.seek(0)
        with ZipFile(file) as z:
            lock = json.loads(z.read("CANDIDATE-LOCK.json"))
            if lock["commit"] != commit:
                raise ValueError("Candidate mismatch")
            for profile in ("untraced_dependency", "incidental_code"):
                for form in (0, 1):
                    case = f"DEV-PRIMERBASE-{profile}-{form}"
                    folder = "review-cli/" + case + "/"
                    proc = json.loads(z.read(folder + "first-PROCESS.json"))
                    outputs = [z.read(folder + f) for f in ("stdin.json", "first.stdout", "first.stderr")]
                    for field, raw in zip(("stdin", "stdout", "stderr"), outputs):
                        if hashlib.sha256(raw).hexdigest() != proc[field]:
                            raise ValueError(f"{case}: {field} digest mismatch")
                    inp, out = map(json.loads, outputs[:2])
                    if (inp["case_id"] != case or out["case_id"] != case or proc["exit"] != 0 or proc["retry"]
                            or proc["timeout"] or proc["entry_sha256"] != lock["entry_sha256"]):
                        raise ValueError(f"{case}: incomplete or mismatched first return")
                    action, = out["next_actions"]
                    derived = [(c["calculation"]["result"], set(c["source_ids"])) for c in out["claims"] if c["calculation"]]
                    if profile == "untraced_dependency":
                        ok = (out["decision"] == "ANSWER" and derived == [("703", {"BV", "LA"})]
                              and action["role"] == "sales" and "703 mL" in out["customer_reply"])
                        rule = "Sales reports an independently sourced and permitted measurement"
                    else:
                        ok = (out["decision"] == ("PARTIAL" if form else "HOLD") and not derived
                              and action["role"] == "catalog_owner" and "Quyền LA đã đủ" in out["customer_reply"]
                              and all("687 mL [MN" in action[field] and "0,703 L [BV" in action[field]
                                      and "lệch 16 mL" in action[field] and action[field].count("đối soát") == 1
                                      for field in ("action", "resume_condition")))
                        rule = "Keep the disputed quantity pending and hand both signed lines to Catalog once"
                    result[case] = {"stdin": proc["stdin"], "stdout": proc["stdout"], "decision": out["decision"],
                                    "rule": rule, "observed": ok}
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("before")
    cli.add_argument("after")
    args = cli.parse_args()
    before, after = [samples(path, *run) for path, run in zip((args.before, args.after), RUNS)]
    if any(before[k]["stdin"] != after[k]["stdin"] for k in after):
        raise ValueError("Comparison requires identical inputs")
    print(json.dumps({"before": before, "after": after}, indent=2, ensure_ascii=False))
    raise SystemExit(int(not all(r["observed"] for r in after.values())))
