"""Run the agent suite (12 tool-calling cases, 5 coding jobs) through a real coding-agent harness.

  python -m agent.run --part both --harness claude-code --model sonnet --cmd "claude --model sonnet"
  python -m agent.run --part tools --harness opencode --model qwen4 --cmd "opencode run -m llama/qwen4" \\
      --harness-config my_opencode_provider.json
  python -m agent.run --part coding --harness codex --model qwen4 --cmd "codex exec -m qwen4" \\
      --harness-config my_codex_provider.toml
  python -m agent.run --part coding --harness custom --model mine --cmd "my-agent --cwd {workdir} {prompt}"

--cmd is the launcher. For claude-code, opencode and codex it is the start of the command (default: "claude",
"opencode run", "codex exec"; put the model flag and any env in it, e.g. "env ANTHROPIC_BASE_URL=... claude");
this script appends the prompt, the output-format flag and the tool limits. For custom it is the whole command,
run by /bin/sh, with placeholders {prompt} {workdir} {mcp_config} {calls_log} {part} {case} {model}
(each shell-quoted) and the same values in $BENCH_PROMPT, $BENCH_WORKDIR, $BENCH_MCP_CONFIG, $BENCH_LOG.
A custom harness prints its final answer on stdout (or a Claude-Code-style JSON object with "result").

Each case/job gets a fresh folder: <runs-dir>/<part>/<id>/ holds the harness config, the fake-tool call log
(calls.jsonl) and the harness's raw stdout/stderr; the agent works in <runs-dir>/<part>/<id>/work/.
Time limits: 20 min per tool case, 30 min per coding job (--timeout overrides both).

Blocked is not a fail: if the harness never reached the model (could not start, connection refused, an HTTP 5xx
from the server, non-zero exit with no answer, or no output and no action at all), the row is recorded with
status "blocked" and pass null and it is NOT scored. Re-running the same command reruns blocked rows and skips
scored ones (--fresh reruns everything). We learned this the hard way: a run the launcher refused once
"passed" missing_info, because doing nothing is the right answer to "Book me a flight.".

Standard library only. The fake tool server is agent/tools/fake_tools_mcp.py, started by the harness.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time

from .coding import score as coding_score
from .tools import score as tools_score
from .tools.fake_tools_mcp import TOOL_NAMES

HERE = pathlib.Path(__file__).resolve().parent
SERVER = HERE / "tools" / "fake_tools_mcp.py"
TEMPLATE = HERE / "coding" / "template"
LIMIT = {"tools": 20 * 60, "coding": 30 * 60}
DEFAULT_CMD = {"claude-code": "claude", "opencode": "opencode run", "codex": "codex exec"}
CLAUDE_CODING_TOOLS = "Read Edit Write Glob Grep Bash(python3:*) Bash(python:*) Bash(pytest:*) Bash(ls:*) Bash(cat:*)"

# Text that means the request never got an answer from the model. Only consulted when the run shows no sign
# of work (no tool call, no file change, no normal answer), so an agent that merely prints one of these
# words while working is still scored.
NEVER_REACHED = re.compile(
    r"^BUSY:|server did not start|unknown model|model unavailable|provider\.no-route|model .{0,60}not found|"
    r"connection ?refused|ECONNREFUSED|"
    r"ECONNRESET|ETIMEDOUT|ENOTFOUND|connection error|failed to connect|could not connect|unable to connect|"
    r"getaddrinfo|name or service not known|API Error: ?5\d\d|\b50[0234]\b.{0,40}(error|unavailable|gateway)|"
    r"command not found|No such file or directory|not authenticated|invalid api key|401 Unauthorized",
    re.I | re.M)


# ---------------------------------------------------------------- harness setup

def mcp_json(log: pathlib.Path, python: str) -> dict:
    """The common "mcpServers" file (Claude Code's --mcp-config format; also given to custom harnesses)."""
    return {"mcpServers": {"bench": {"command": python, "args": [str(SERVER)], "env": {"BENCH_LOG": str(log)}}}}


def deep_merge(a: dict, b: dict) -> dict:
    out = dict(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        elif isinstance(v, list) and isinstance(out.get(k), list):
            out[k] = out[k] + v  # user rules first, ours last: in opencode the last matching rule wins
        else:
            out[k] = v
    return out


def toml_str(s: str) -> str:
    return json.dumps(str(s))  # a JSON string is a valid TOML basic string


def setup(harness, part, case_dir, work, prompt, label, cmd, python, extra_cfg):
    """Write the harness's config into case_dir; return (argv, env, shell?)."""
    log = case_dir / "calls.jsonl"
    env = dict(os.environ, BENCH_LOG=str(log), BENCH_PROMPT=prompt, BENCH_WORKDIR=str(work),
               PWD=str(work))  # opencode finds its project from $PWD, not the real cwd
    mcp_file = case_dir / "mcp.json"
    if part == "tools":
        mcp_file.write_text(json.dumps(mcp_json(log, python), indent=1))
        env["BENCH_MCP_CONFIG"] = str(mcp_file)

    if harness == "claude-code":
        # Tools part: only the fake server (--strict-mcp-config ignores every other MCP config), no built-in
        # tools at all (--tools ""), and the eight fake tools pre-approved so -p mode never stops to ask.
        # Coding part: edits auto-accepted, Bash limited to python/pytest/ls/cat, no web, no MCP servers.
        argv = shlex.split(cmd or DEFAULT_CMD[harness]) + ["-p", prompt, "--output-format", "json",
                                                          "--strict-mcp-config"]
        if part == "tools":
            argv += ["--mcp-config", str(mcp_file), "--tools", "",
                     "--allowedTools", " ".join(f"mcp__bench__{t}" for t in TOOL_NAMES)]
        else:
            argv += ["--permission-mode", "acceptEdits", "--disallowedTools", "WebSearch WebFetch",
                     "--allowedTools", CLAUDE_CODING_TOOLS]
        return argv, env, False

    if harness == "opencode":
        # opencode reads opencode.json from the working folder and every folder above it, so the config sits
        # in case_dir, one level above the agent's work/ folder. Format: opencode v2 (mcp.servers, permissions
        # list, last matching rule wins). Tools part: every action denied, then the eight bench_<tool> MCP tools allowed;
        # a denied tool is left off the model's tool list (checked with opencode 2.0.30).
        cfg = {"$schema": "https://opencode.ai/config.json"}
        if part == "tools":
            # codemode false: the eight tools go on the model's native tool list. opencode v2's default
            # ("Code Mode") hides MCP tools behind one `execute` tool that runs JavaScript, a different test.
            cfg["mcp"] = {"servers": {"bench": {"type": "local", "command": [python, str(SERVER)],
                                                "environment": {"BENCH_LOG": str(log)}, "codemode": False}}}
            cfg["permissions"] = [{"action": "*", "resource": "*", "effect": "deny"}] + \
                [{"action": f"bench_{t}", "resource": "*", "effect": "allow"} for t in TOOL_NAMES]
        else:
            cfg["permissions"] = [{"action": a, "resource": "*", "effect": "deny"}
                                  for a in ("webfetch", "websearch", "external_directory")]
        if extra_cfg:
            user = json.loads(extra_cfg)
            perms = cfg.pop("permissions", [])
            cfg = deep_merge(cfg, user)
            cfg["permissions"] = cfg.get("permissions", []) + perms  # ours last so they win
        (case_dir / "opencode.json").write_text(json.dumps(cfg, indent=1))
        # No --standalone: with opencode 2.0.30 a private server started the MCP server but never offered its
        # tools to the model; the background service (which loads this folder's config from $PWD) did.
        argv = shlex.split(cmd or DEFAULT_CMD[harness]) + ["--format", "json", "--auto", prompt]
        return argv, env, False

    if harness == "codex":
        # A private CODEX_HOME per case holds config.toml, so the user's own MCP servers never load.
        # Tools part: no shell tool, no web search, read-only sandbox, only the fake server's eight tools.
        home = case_dir / "codex_home"
        home.mkdir()
        top = ['approval_policy = "never"', 'web_search = "disabled"']
        tables = []
        if part == "tools":
            tables += ["[features]", "shell_tool = false", "",
                       "[mcp_servers.bench]", f"command = {toml_str(python)}", f"args = [{toml_str(SERVER)}]",
                       f"env = {{ BENCH_LOG = {toml_str(log)} }}",
                       "enabled_tools = [" + ", ".join(toml_str(t) for t in TOOL_NAMES) + "]",
                       "startup_timeout_sec = 30"]
        # The user's snippet (model, model_provider, [model_providers.x]) goes between our top-level keys
        # and our tables, so neither side's keys land inside the other's table.
        (home / "config.toml").write_text("\n".join(top) + "\n\n" + (extra_cfg or "").strip() + "\n\n"
                                          + "\n".join(tables) + "\n")
        env["CODEX_HOME"] = str(home)
        sandbox = "read-only" if part == "tools" else "workspace-write"
        argv = shlex.split(cmd or DEFAULT_CMD[harness]) + ["--json", "--skip-git-repo-check",
                                                          "--sandbox", sandbox, prompt]
        return argv, env, False

    # custom
    if not cmd:
        raise SystemExit("--harness custom needs --cmd")
    vals = {"prompt": prompt, "workdir": str(work), "mcp_config": str(mcp_file) if part == "tools" else "",
            "calls_log": str(log), "part": part, "case": case_dir.name, "model": label}
    s = cmd
    for k, v in vals.items():
        s = s.replace("{" + k + "}", shlex.quote(v))
    return ["/bin/sh", "-c", s], env, True


def opencode_warmup(argv, work, env):
    """opencode's background service loads a folder's config and starts its MCP servers on the first request
    from that folder, after it has built that request's tool list. Seen with opencode 2.0.30 against a stub
    server: the first run in a new folder offered no bench_* tools (or failed "Model unavailable"); the second
    offered all eight. So send one request to a model id that does not exist: it fails at once, reaches no
    model and costs nothing, and the real run that follows sees the tools."""
    if "run" not in argv:
        return
    warm = argv[:argv.index("run") + 1] + ["-m", "bench-warmup/none", "--format", "json", "warmup"]
    try:
        subprocess.run(warm, cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        pass
    time.sleep(5)  # the MCP server connects ~0.4 s after the folder loads; run straight away and the tools are missing


# ---------------------------------------------------------------- output parsing

def _texts(obj, found):
    """Every {"type": "text"|"agent_message"|..., "text": "..."} inside a JSON event, in order."""
    if isinstance(obj, dict):
        if isinstance(obj.get("text"), str) and obj.get("type") in ("text", "agent_message", "assistant_message",
                                                                    "output_text", "message"):
            found.append(obj["text"])
        for v in obj.values():
            _texts(v, found)
    elif isinstance(obj, list):
        for v in obj:
            _texts(v, found)


def parse(harness, out: str) -> dict:
    """-> {"answer", "turns", "is_error"} from a harness's stdout."""
    s = out.strip()
    # A single JSON object (Claude Code --output-format json). Launchers sometimes print status lines first:
    # that once made six working models score 5/12, so start at the first line that opens an object.
    if harness in ("claude-code", "custom") and s:
        for start in [0] + [m.start() + 1 for m in re.finditer(r"\n\{", s)]:
            try:
                o = json.loads(s[start:])
            except ValueError:
                continue
            if isinstance(o, dict) and "result" in o:
                return {"answer": str(o.get("result") or ""), "turns": o.get("num_turns"),
                        "is_error": bool(o.get("is_error"))}
        if harness == "custom":
            return {"answer": s, "turns": None, "is_error": False}
        return {"answer": "", "turns": None, "is_error": True}
    # JSON-lines event streams (opencode --format json, codex exec --json): the last text the agent wrote.
    texts, turns, err, parsed = [], 0, False, 0
    for line in s.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        parsed += 1
        t = str(ev.get("type", "")) if isinstance(ev, dict) else ""
        if t in ("turn.completed", "step_finish", "step-finish"):
            turns += 1
        if t in ("turn.failed", "error"):
            err = True
        _texts(ev, texts)
    if not parsed:
        return {"answer": s, "turns": None, "is_error": False}
    return {"answer": texts[-1] if texts else "", "turns": turns or None, "is_error": err and not texts}


# ---------------------------------------------------------------- one case

def snapshot(d: pathlib.Path) -> dict:
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest() for p in d.rglob("*")
            if p.is_file() and not any(x.startswith(".") or x == "__pycache__" for x in p.relative_to(d).parts)}


def run_one(args, part, item, runs_dir) -> dict:
    cid, prompt = item["id"], item["prompt"]
    case_dir = runs_dir / part / cid
    shutil.rmtree(case_dir, ignore_errors=True)
    work = case_dir / "work"
    if part == "coding":
        shutil.copytree(TEMPLATE, work, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    else:
        work.mkdir(parents=True)
    extra = pathlib.Path(args.harness_config).read_text() if args.harness_config else None
    argv, env, _ = setup(args.harness, part, case_dir, work, prompt, args.model, args.cmd, args.python, extra)
    if args.harness == "opencode":
        opencode_warmup(argv, work, env)
    before = snapshot(work)
    limit = args.timeout or LIMIT[part]
    t0, rc, out, err, timed_out = time.time(), None, "", "", False
    try:
        p = subprocess.Popen(argv, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, errors="replace", start_new_session=True)
        try:
            out, err = p.communicate(timeout=limit)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass
            out, err = p.communicate()
        rc = p.returncode
    except OSError as e:
        err = f"could not start harness: {e}"
    secs = round(time.time() - t0, 1)
    (case_dir / "harness.out").write_text(out or "")
    (case_dir / "harness.err").write_text(err or "")

    info = parse(args.harness, out or "")
    calls = tools_score.read_calls(case_dir / "calls.jsonl")
    changed = snapshot(work) != before
    answer = info["answer"]
    failed_answer = bool(answer.strip()) and (info["is_error"] or rc not in (0, None)) and NEVER_REACHED.search(answer)
    worked = bool(calls) or changed or (bool(answer.strip()) and not failed_answer)

    key = "case" if part == "tools" else "task"
    row = {"model": args.model, "harness": args.harness, "part": part, key: cid, "status": "scored",
           "pass": None, "why": "", "seconds": secs, "turns": info["turns"],
           "calls": len(calls) if part == "tools" else None, "exit": rc, "timed_out": timed_out}
    blocked_why = None
    if rc is None and not timed_out:
        blocked_why = err
    elif not worked and not timed_out:
        hit = NEVER_REACHED.search(f"{answer}\n{out}\n{err}")
        if hit:
            blocked_why = f"never reached the model: {hit.group(0)!r}"
        elif rc != 0:
            blocked_why = f"exit {rc} with no answer and no action"
        elif not (out or "").strip() and not (err or "").strip():
            blocked_why = "no output and no action: the harness probably never reached the model"
    if timed_out and not worked and NEVER_REACHED.search(err or ""):
        blocked_why = "timed out without reaching the model"
    if blocked_why:
        tail = (err or out or "").strip()[-160:].replace("\n", " ")
        row.update(status="blocked", why=(blocked_why + (f" | {tail}" if tail and tail not in blocked_why else ""))[:300])
        return row

    if part == "tools":
        sc = tools_score.score(cid, calls, answer)
    else:
        sc = coding_score.score(work, cid, answer)
    row.update({"pass": sc["pass"], "why": ("timed out; " if timed_out else "") + str(sc["why"])})
    return row


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--part", choices=["tools", "coding", "both"], default="both")
    ap.add_argument("--harness", choices=["claude-code", "opencode", "codex", "custom"], required=True)
    ap.add_argument("--cmd", help="launcher command (see above); required for custom")
    ap.add_argument("--model", default="unnamed", help="label written into every row and file name")
    ap.add_argument("--out", help="results file (default results/agent/<model>.jsonl)")
    ap.add_argument("--runs-dir", help="where case folders go (default runs/agent/<model>)")
    ap.add_argument("--only", help="comma-separated case/task ids")
    ap.add_argument("--harness-config", help="opencode: JSON merged into opencode.json (e.g. a providers block); "
                                             "codex: TOML added to config.toml (e.g. model_provider and "
                                             "[model_providers.x])")
    ap.add_argument("--timeout", type=int, help="seconds per case, overrides 1200 (tools) / 1800 (coding)")
    ap.add_argument("--python", default=sys.executable, help="interpreter that runs the fake tool server")
    ap.add_argument("--fresh", action="store_true", help="rerun cases that already have a scored row")
    a = ap.parse_args(argv)
    if a.harness == "custom" and not a.cmd:
        ap.error("--harness custom needs --cmd")

    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", a.model)
    out = pathlib.Path(a.out or f"results/agent/{safe}.jsonl")
    runs_dir = pathlib.Path(a.runs_dir or f"runs/agent/{safe}").resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None

    done = set()
    if out.exists() and not a.fresh:
        for l in open(out):
            if l.strip():
                r = json.loads(l)
                if r.get("status") == "scored" and r.get("model") == a.model:
                    done.add((r.get("part"), r.get("case") or r.get("task")))

    parts = ["tools", "coding"] if a.part == "both" else [a.part]
    for part in parts:
        f = HERE / ("tools/cases.json" if part == "tools" else "coding/tasks.json")
        for item in json.load(open(f)):
            if (only and item["id"] not in only) or (part, item["id"]) in done:
                continue
            print(f"== {a.model} {part} {item['id']} {time.strftime('%H:%M:%S')}", flush=True)
            row = run_one(a, part, item, runs_dir)
            with open(out, "a") as fh:
                fh.write(json.dumps(row) + "\n")
            print(json.dumps(row), flush=True)

    # Summary: latest row per case for this model.
    latest = {}
    for l in open(out) if out.exists() else []:
        if l.strip():
            r = json.loads(l)
            if r.get("model") == a.model:
                latest[(r["part"], r.get("case") or r.get("task"))] = r
    for part in parts:
        rows = [r for (p, _), r in latest.items() if p == part]
        scored = [r for r in rows if r["status"] == "scored"]
        blocked = [r for r in rows if r["status"] == "blocked"]
        line = f"{a.model} {part}: {sum(bool(r['pass']) for r in scored)}/{len(scored)} passed"
        if blocked:
            line += f", {len(blocked)} blocked (not scored; rerun the same command): " + \
                    ", ".join(r.get("case") or r.get("task") for r in blocked)
        print(line)


if __name__ == "__main__":
    main()
