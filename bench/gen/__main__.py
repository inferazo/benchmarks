"""python -m bench.gen --split dev            (public set, fixed seed, committed)
python -m bench.gen --split test --seed N   (private set: keep N secret, never commit data/*/test)"""
from __future__ import annotations

import argparse
import json
import pathlib

from . import (accounting, banking, customer_service, cybersecurity, education, financial_advisors, healthcare,
               insurance, legal, real_estate, recruiting)

SUITES = {"healthcare": healthcare, "banking": banking, "insurance": insurance, "legal": legal,
          "accounting": accounting, "customer_service": customer_service, "recruiting": recruiting,
          "cybersecurity": cybersecurity, "real_estate": real_estate, "financial_advisors": financial_advisors,
          "education": education}
DEV_SEED = 20261214


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m bench.gen")
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--seed", type=int, help="required for --split test; keep it private")
    ap.add_argument("--out", default="data")
    ap.add_argument("--suite", choices=list(SUITES), action="append")
    a = ap.parse_args()
    if a.split == "test" and a.seed is None:
        ap.error("--split test needs --seed (a private number you do not publish)")
    if a.split == "dev" and a.seed not in (None, DEV_SEED):
        ap.error("the dev split always uses the published seed")
    seed = DEV_SEED if a.split == "dev" else a.seed
    for name in a.suite or list(SUITES):
        for task, items in SUITES[name].generate(seed, a.split).items():
            d = pathlib.Path(a.out) / name / a.split
            d.mkdir(parents=True, exist_ok=True)
            with open(d / f"{task}.jsonl", "w") as f:
                for it in items:
                    f.write(json.dumps(it, ensure_ascii=False) + "\n")
            print(f"{name}/{a.split}/{task}.jsonl  {len(items)} items")


if __name__ == "__main__":
    main()
