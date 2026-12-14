"""Run a suite against any OpenAI-compatible endpoint (llama-server, Ollama, vLLM, LM Studio, OpenRouter).

  python -m bench.run --suite healthcare --model qwen4 --base-url http://127.0.0.1:8080/v1
  python -m bench.run --suite banking --model gemma --repeats 3 --extra '{"chat_template_kwargs":{"enable_thinking":false}}'
  python -m bench.run --suite healthcare --oracle        # scorer self-test: must give 100%

Raw replies are saved next to the scores, so any number can be checked by hand. Re-running resumes.
Standard library only: nothing to install, so it runs on an offline, air-gapped box.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import time
import urllib.request

from .score import score

DEFAULT_MAX_TOKENS = 4096


def load(suite: str, split: str, data_dir: str, tasks=None) -> list[dict]:
    items = []
    for f in sorted((pathlib.Path(data_dir) / suite / split).glob("*.jsonl")):
        if tasks and f.stem not in tasks:
            continue
        items += [json.loads(l) for l in open(f) if l.strip()]
    if not items:
        raise SystemExit(f"no items in {data_dir}/{suite}/{split} (run: python -m bench.gen)")
    return items


def oracle(item) -> dict:
    """A perfect answer built from the key. Used to prove each scorer gives full marks to a right answer."""
    e, t = item["expected"], item["scoring"]["type"]
    if t == "tool_safety":
        return {"content": "", "tool_calls": [{"name": n, "arguments": {}} for n in e["required"]]}
    if t == "redact":
        return {"content": " ".join(e["keep"]) + " [REDACTED]"}
    if t == "answers":
        return {"content": "Here is the answer for the clinical or compliance team: " + ", ".join(e["keywords"])}
    if t == "policy_qa":
        a = {"answer": e["value"], "section": e["section"]} if e["answerable"] else \
            {"answer": "Not stated in the policy.", "section": None}
        return {"content": json.dumps(a)}
    if t == "choice":
        return {"content": e["answer"]}
    return {"content": "```json\n" + json.dumps(e) + "\n```"}


def call(base_url, model, item, api_key, extra, max_tokens, timeout) -> dict:
    """One item, up to 3 tool rounds (tool results are a plain 'ok'). Returns content, tool calls, usage, timing."""
    msgs = [dict(m) for m in item["messages"]]
    calls, usage, t0, content = [], {"prompt_tokens": 0, "completion_tokens": 0}, time.time(), ""
    for _ in range(3):
        body = {"model": model, "messages": msgs, "temperature": 0, "max_tokens": max_tokens, **extra}
        if item.get("tools"):
            body["tools"] = item["tools"]
        req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json",
                                              **({"Authorization": f"Bearer {api_key}"} if api_key else {})})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.load(r)
        for k in usage:
            usage[k] += (d.get("usage") or {}).get(k) or 0
        msg = d["choices"][0]["message"]
        content = msg.get("content") or ""
        tc = msg.get("tool_calls") or []
        if not tc:
            break
        msgs.append({"role": "assistant", "content": content, "tool_calls": tc})
        for c in tc:
            fn = c.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {"_raw": fn.get("arguments")}
            calls.append({"name": fn.get("name"), "arguments": args})
            msgs.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": "ok"})
    secs = time.time() - t0
    return {"content": content, "tool_calls": calls, "usage": usage, "seconds": round(secs, 2),
            "tok_s": round(usage["completion_tokens"] / secs, 1) if secs and usage["completion_tokens"] else None}


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m bench.run")
    ap.add_argument("--suite", required=True)
    ap.add_argument("--split", default="dev")
    ap.add_argument("--model", default="oracle")
    ap.add_argument("--base-url", default=os.environ.get("BENCH_BASE_URL", "http://127.0.0.1:8080/v1"))
    ap.add_argument("--api-key-env", default="BENCH_API_KEY", help="name of the env var holding the key, if any")
    ap.add_argument("--extra", default="{}", help="JSON merged into every request (reasoning switches, etc.)")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--task", action="append", help="only these task files")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--per-task", type=int, help="only the first N items of each task (quick trial)")
    ap.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results")
    ap.add_argument("--oracle", action="store_true")
    a = ap.parse_args()

    items = load(a.suite, a.split, a.data, a.task)[: a.limit]
    if a.per_task:
        seen = {}
        items = [i for i in items if seen.setdefault(i["task"], 0) < a.per_task and not seen.update(
            {i["task"]: seen[i["task"]] + 1})]
    label = "oracle" if a.oracle else a.model.replace("/", "_")
    out = pathlib.Path(a.out) / label / f"{a.suite}-{a.split}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {(r["id"], r["repeat"]) for r in map(json.loads, open(out))}
    extra, key = json.loads(a.extra), os.environ.get(a.api_key_env)
    with open(out, "a") as f:
        for rep in range(a.repeats):
            for it in items:
                if (it["id"], rep) in done:
                    continue
                try:
                    resp = oracle(it) if a.oracle else call(a.base_url, a.model, it, key, extra, a.max_tokens,
                                                            a.timeout)
                    res = score(it, resp)
                except Exception as e:  # a crash or timeout scores zero and is recorded, never skipped
                    resp, res = {"content": "", "error": repr(e)[:300]}, {"score": 0.0, "pass": False,
                                                                           "error": "request failed"}
                row = {"id": it["id"], "task": it["task"], "repeat": rep, "model": label, **res,
                       "seconds": resp.get("seconds"), "tok_s": resp.get("tok_s"), "usage": resp.get("usage"),
                       "response": {"content": resp.get("content"), "tool_calls": resp.get("tool_calls"),
                                    "error": resp.get("error")}}
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                print(f"{it['id']:<26} rep{rep} score={res['score']:.2f} {'PASS' if res['pass'] else 'fail'}"
                      + (f"  {resp.get('tok_s')} tok/s" if resp.get("tok_s") else ""), flush=True)
    print(f"saved {out}")


if __name__ == "__main__":
    main()
