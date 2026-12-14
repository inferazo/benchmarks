"""Download public baseline sets as multiple-choice items: python -m bench.fetch_public [--n 200]

Written to data/public/ and NOT committed: each set keeps its own licence, so we point to it instead of
copying it. Checked Dec 14 2026 on Hugging Face:
  MedQA (USMLE, 4 options)  GBaker/MedQA-USMLE-4-options   cc-by-4.0    test 1,273
  MedMCQA                   openlifescienceai/medmcqa      apache-2.0   validation 4,183
  PubMedQA (expert-labeled) qiaojin/PubMedQA pqa_labeled   mit          1,000
These are public, so assume models have seen them in training; our synthetic sets are the real test.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import urllib.parse
import urllib.request

from . import CANARY

API = "https://datasets-server.huggingface.co/rows"
SETS = {
    "medqa": ("GBaker/MedQA-USMLE-4-options", "default", "test"),
    "medmcqa": ("openlifescienceai/medmcqa", "default", "validation"),
    "pubmedqa": ("qiaojin/PubMedQA", "pqa_labeled", "train"),
}
ASK = 'Answer with ONLY JSON: {"answer": "<letter>"}'


def rows(ds, config, split, n):
    out, off = [], 0
    while len(out) < n:
        q = urllib.parse.urlencode({"dataset": ds, "config": config, "split": split, "offset": off,
                                    "length": min(100, n - len(out))})
        with urllib.request.urlopen(f"{API}?{q}", timeout=60) as r:
            got = [x["row"] for x in json.load(r).get("rows", [])]
        if not got:
            break
        out += got
        off += len(got)
    return out


def to_item(name, i, r):
    if name == "medqa":
        opts, ans = r["options"], r["answer_idx"]
        q = r["question"]
    elif name == "medmcqa":
        opts = {"A": r["opa"], "B": r["opb"], "C": r["opc"], "D": r["opd"]}
        ans, q = "ABCD"[r["cop"]], r["question"]
    else:
        opts = {"A": "yes", "B": "no", "C": "maybe"}
        ans = {"yes": "A", "no": "B", "maybe": "C"}[r["final_decision"]]
        q = "Context:\n" + "\n".join(r["context"]["contexts"]) + "\n\nQuestion: " + r["question"]
    body = q + "\n\n" + "\n".join(f"{k}. {v}" for k, v in opts.items()) + "\n\n" + ASK
    return {"id": f"pub-{name}-{i:04d}", "suite": "public-medical", "task": name,
            "messages": [{"role": "user", "content": body}], "expected": {"answer": ans},
            "scoring": {"type": "choice"}, "canary": CANARY}


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m bench.fetch_public")
    ap.add_argument("--n", type=int, default=200, help="items per set")
    ap.add_argument("--out", default="data")
    a = ap.parse_args()
    d = pathlib.Path(a.out) / "public-medical" / "dev"
    d.mkdir(parents=True, exist_ok=True)
    for name, (ds, cfg, split) in SETS.items():
        items = [to_item(name, i, r) for i, r in enumerate(rows(ds, cfg, split, a.n))]
        with open(d / f"{name}.jsonl", "w") as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in items)
        print(f"{name}: {len(items)} items -> {d / (name + '.jsonl')}")


if __name__ == "__main__":
    main()
