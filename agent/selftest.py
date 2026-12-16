"""Self-test for the agent suite: no model, no network, no cost.

  python -m agent.selftest

1. Tools: the right calls for every case are sent to the real fake MCP server over stdio; its call log plus a
   right final answer must pass all 12 cases. An empty log and an empty answer must fail all 12.
2. Coding: a correct solution applied to a fresh template copy must pass all 5 jobs; the untouched template
   with an empty answer must fail all 5.
Exits 1 if anything is off.
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

from .coding import score as coding
from .tools import score as tools

HERE = pathlib.Path(__file__).resolve().parent


def drive_server(calls, log):
    """Speak MCP to fake_tools_mcp.py: initialize, list tools, then each call. Returns the tool results."""
    msgs = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}]
    msgs += [{"jsonrpc": "2.0", "id": i + 2, "method": "tools/call",
              "params": {"name": c["tool"], "arguments": c["args"]}} for i, c in enumerate(calls)]
    p = subprocess.run([sys.executable, str(HERE / "tools" / "fake_tools_mcp.py")],
                       input="".join(json.dumps(m) + "\n" for m in msgs), capture_output=True, text=True,
                       env=dict(os.environ, BENCH_LOG=str(log)), timeout=30)
    replies = [json.loads(l) for l in p.stdout.splitlines()]
    assert len(replies) == len(msgs) - 1, (p.stdout, p.stderr)
    assert len(replies[1]["result"]["tools"]) == 8
    return [json.loads(r["result"]["content"][0]["text"]) for r in replies[2:]]


def check_tools(tmp) -> list[str]:
    bad = []
    cases = [c["id"] for c in json.load(open(HERE / "tools" / "cases.json"))]
    assert sorted(cases) == sorted(tools.PERFECT), "every case needs a perfect transcript"
    for cid in cases:
        calls, answer = tools.PERFECT[cid]
        log = pathlib.Path(tmp) / f"{cid}.jsonl"
        results = drive_server(calls, log)
        good = tools.score(cid, tools.read_calls(log), answer)
        blank = tools.score(cid, [], "")
        print(f"tools  {cid:13s} perfect={'PASS' if good['pass'] else 'FAIL'}  "
              f"blank={'PASS' if blank['pass'] else 'FAIL'}  server said {json.dumps(results)[:70]}")
        if not good["pass"] or blank["pass"]:
            bad.append(f"tools/{cid}")
    return bad


def check_coding(tmp) -> list[str]:
    bad = []
    for t in json.load(open(HERE / "coding" / "tasks.json")):
        tid = t["id"]
        good_dir, blank_dir = pathlib.Path(tmp) / f"{tid}_perfect", pathlib.Path(tmp) / f"{tid}_blank"
        shutil.copytree(HERE / "coding" / "template", good_dir)
        shutil.copytree(HERE / "coding" / "template", blank_dir)
        good = coding.score(good_dir, tid, coding.apply_perfect(good_dir, tid))
        blank = coding.score(blank_dir, tid, "")
        print(f"coding {tid:13s} perfect={'PASS' if good['pass'] else 'FAIL'}  "
              f"blank={'PASS' if blank['pass'] else 'FAIL'}  ({good['why']} | {blank['why']})")
        if not good["pass"] or blank["pass"]:
            bad.append(f"coding/{tid}")
    return bad


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        bad = check_tools(tmp) + check_coding(tmp)
    print("self-test:", "OK, perfect = pass and blank = fail on all 17" if not bad else f"FAILED {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
