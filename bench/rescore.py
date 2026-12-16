"""python -m bench.rescore results/   Re-apply the current scorer to every saved answer (no model calls).

Use after a scorer fix: each results/<model>/<suite>-<split>.jsonl line keeps the model's raw response, so scores
are recomputed from data/<suite>/<split>/*.jsonl by item id. Rewrites files in place (via .tmp) and prints what
changed per model and suite."""
import glob, json, os, sys
from bench.score import score

def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "results"
    items = {}
    for f in glob.glob("data/*/*/*.jsonl"):
        for line in open(f):
            it = json.loads(line); items[it["id"]] = it
    for f in sorted(glob.glob(os.path.join(root, "*", "*.jsonl"))):
        rows, changed, before, after = [], 0, 0.0, 0.0
        for line in open(f):
            r = json.loads(line); it = items.get(r["id"])
            if it is None or not isinstance(r.get("response"), dict) or r["response"].get("error"):
                rows.append(r); continue
            new = score(it, r["response"])
            before += r.get("score", 0) or 0; after += new.get("score", 0) or 0
            if abs((new.get("score") or 0) - (r.get("score") or 0)) > 1e-9: changed += 1
            r.update(new); rows.append(r)
        if changed:
            tmp = f + ".tmp"
            with open(tmp, "w") as o:
                for r in rows: o.write(json.dumps(r) + "\n")
            os.replace(tmp, f)
            print(f"{f}: {changed} items changed, total score {before:.2f} -> {after:.2f}")

if __name__ == "__main__":
    main()
