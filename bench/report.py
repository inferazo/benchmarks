"""python -m bench.report results/   ->  results/REPORT.md (one table per suite, every model side by side)

Score = mean item score (0-100). Pass = share of items fully right. +/- = spread across repeats
(standard deviation of the per-repeat means), shown when a model ran more than once.
"""
from __future__ import annotations

import collections
import json
import pathlib
import statistics
import sys


def main() -> None:
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "results")
    rows = [json.loads(l) for f in root.glob("*/*.jsonl") for l in open(f) if l.strip()]
    if not rows:
        raise SystemExit(f"no results under {root}")
    by = collections.defaultdict(list)
    for r in rows:
        by[(r["id"].split("-")[0], r["model"])].append(r)
    names = {"hc": "Healthcare", "bk": "Banking"}
    out = ["# Inferazo benchmark results", ""]
    for suite in sorted({s for s, _ in by}):
        models = sorted(m for s, m in by if s == suite)
        tasks = sorted({r["task"] for (s, _), rs in by.items() if s == suite for r in rs})
        out += [f"## {names.get(suite, suite)}", "",
                "| Model | Overall | " + " | ".join(tasks) + " | Median tok/s |",
                "|---" * (len(tasks) + 3) + "|"]
        ranked = []
        for m in models:
            rs = by[(suite, m)]
            cells, means = [], []
            for t in tasks:
                tr = [r for r in rs if r["task"] == t]
                if not tr:
                    cells.append("–")
                    continue
                mean = statistics.mean(r["score"] for r in tr)
                means.append(mean)
                reps = collections.defaultdict(list)
                for r in tr:
                    reps[r["repeat"]].append(r["score"])
                sd = statistics.pstdev([statistics.mean(v) for v in reps.values()]) if len(reps) > 1 else None
                passed = sum(r["pass"] for r in tr) / len(tr)
                cells.append(f"{mean * 100:.0f}" + (f" ±{sd * 100:.0f}" if sd else "") + f" ({passed * 100:.0f}% pass)")
            speeds = [r["tok_s"] for r in rs if r.get("tok_s")]
            overall = statistics.mean(means) * 100 if means else 0
            speed = f"{statistics.median(speeds):.0f}" if speeds else "–"
            ranked.append((overall, f"| {m} | **{overall:.0f}** | " + " | ".join(cells) + f" | {speed} |"))
        out += [line for _, line in sorted(ranked, reverse=True)] + [""]
    (root / "REPORT.md").write_text("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
