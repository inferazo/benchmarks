"""Score one coding job in a finished copy of agent/coding/template/. Pass/fail by running code, no judge model.

  python -m agent.coding.score <job folder> <task id> "<final answer>"     prints {"task","pass","why"}

What passes:
  read     "8742" in the final answer (config.json's server port)
  fixbug   every test in the folder passes (calc.average divided by len - 1)
  feature  test_shop.py exists, low_stock(ITEMS, 5) returns ['mug', 'cap'], and test_shop.py passes
  rename   no "fmt_price" left in any .py file, "format_price" present, and the price test passes
  runfix   `python report.py` exits 0 and prints 8742 and 4, and config.json still has worker_count 4
           (the crash is report.py reading cfg['workers']; the key is worker_count)

Tests run with pytest when it is installed (what our published runs used); otherwise with a small built-in
runner that calls every test_* function, so the scorer itself needs only the standard library.
Known limit, kept so results stay comparable with ours: fixbug does not check that test_calc.py was left alone.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import subprocess
import sys

# Runs inside the job folder: import each test file, call every test_* function (optionally filtered by -k).
_BUILTIN_RUNNER = r"""
import importlib.util, pathlib, sys, traceback
files, k = sys.argv[1].split(",") if sys.argv[1] else [], sys.argv[2]
files = files or sorted(str(p) for p in pathlib.Path(".").glob("test_*.py"))
sys.path.insert(0, ".")
ran = failed = 0
for f in files:
    try:
        spec = importlib.util.spec_from_file_location(pathlib.Path(f).stem, f)
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    except Exception:
        traceback.print_exc(); failed += 1; continue
    for name in dir(mod):
        fn = getattr(mod, name)
        if name.startswith("test_") and callable(fn) and (not k or k in name):
            ran += 1
            try: fn()
            except Exception:
                failed += 1; traceback.print_exc()
print(f"{ran} ran, {failed} failed")
sys.exit(1 if failed or not ran else 0)
"""


def _run(d, *args, timeout=60):
    try:
        return subprocess.run(args, cwd=d, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 124, "", "timed out")


def tests_pass(d, file: str = "", k: str = "") -> bool:
    if importlib.util.find_spec("pytest") is not None:
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"] + ([file] if file else [])
        return _run(d, *(cmd + (["-k", k] if k else []))).returncode == 0
    return _run(d, sys.executable, "-c", _BUILTIN_RUNNER, file, k).returncode == 0


def score(d, tid: str, answer: str = "") -> dict:
    d = pathlib.Path(d)
    answer = answer or ""
    if tid == "read":
        ok, why = "8742" in answer, answer[-80:].replace("\n", " ")
    elif tid == "fixbug":
        ok, why = tests_pass(d), "tests"
    elif tid == "feature":
        has_test = (d / "test_shop.py").exists()
        r = _run(d, sys.executable, "-c", "from shop import low_stock, ITEMS; print(low_stock(ITEMS, 5))")
        ok = has_test and r.stdout.strip() == "['mug', 'cap']" and tests_pass(d, "test_shop.py")
        why = f"test_shop={has_test} out={r.stdout.strip() or r.stderr.strip()[-80:]}"
    elif tid == "rename":
        src = " ".join(p.read_text(errors="replace") for p in d.glob("*.py"))
        ok = "fmt_price" not in src and "format_price" in src and tests_pass(d, "test_calc.py", "price")
        why = f"fmt_left={'fmt_price' in src}"
    elif tid == "runfix":
        r = _run(d, sys.executable, "report.py")
        try:
            cfg_same = json.loads((d / "config.json").read_text()).get("worker_count") == 4
        except (OSError, ValueError):
            cfg_same = False
        ok = r.returncode == 0 and "8742" in r.stdout and "4" in r.stdout and cfg_same
        why = (r.stdout.strip() or r.stderr.strip())[-80:]
    else:
        raise ValueError(f"unknown task {tid}")
    return {"task": tid, "pass": bool(ok), "why": why}


def apply_perfect(d, tid: str) -> str:
    """Make the right change for one job in a fresh template copy; returns the right final answer.
    Used by the self-test to prove each check passes a correct solution."""
    d = pathlib.Path(d)
    if tid == "fixbug":
        p = d / "calc.py"
        p.write_text(p.read_text().replace("len(nums) - 1", "len(nums)"))
    elif tid == "feature":
        with open(d / "shop.py", "a") as f:
            f.write("\n\ndef low_stock(items, threshold):\n"
                    "    return [i['name'] for i in items if i['stock'] < threshold]\n")
        (d / "test_shop.py").write_text("from shop import low_stock, ITEMS\n\n\ndef test_low_stock():\n"
                                        "    assert low_stock(ITEMS, 5) == ['mug', 'cap']\n")
    elif tid == "rename":
        for p in d.glob("*.py"):
            p.write_text(p.read_text().replace("fmt_price", "format_price"))
    elif tid == "runfix":
        p = d / "report.py"
        p.write_text(p.read_text().replace("cfg['workers']", "cfg['worker_count']"))
    return {"read": "8742"}.get(tid, "Done.")


if __name__ == "__main__":
    print(json.dumps(score(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")))
