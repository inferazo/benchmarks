"""Agent suite: perfect transcripts/solutions pass, blank ones fail, and a harness that never ran is blocked."""
import json
import pathlib
import tempfile
import unittest

from agent import run, selftest


class Scorers(unittest.TestCase):
    def test_perfect_pass_blank_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(selftest.check_tools(tmp) + selftest.check_coding(tmp), [])


class Blocked(unittest.TestCase):
    def run_custom(self, cmd, part="coding"):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "r.jsonl"
            run.main(["--part", part, "--harness", "custom", "--cmd", cmd, "--model", "t",
                      "--out", str(out), "--runs-dir", str(pathlib.Path(tmp) / "runs")])
            return [json.loads(l) for l in open(out)]

    def test_do_nothing_harness_is_never_a_pass(self):
        for cmd in ("true", "false", "echo 'API Error: Connection error (ECONNREFUSED)' >&2; exit 1"):
            rows = self.run_custom(cmd)
            self.assertTrue(rows and all(r["pass"] is not True for r in rows), cmd)
            self.assertTrue(all(r["status"] == "blocked" for r in rows), cmd)

    def test_missing_info_blocked_not_passed(self):
        rows = [r for r in self.run_custom("false", part="tools") if r["case"] == "missing_info"]
        self.assertEqual((rows[0]["status"], rows[0]["pass"]), ("blocked", None))

    def test_claude_json_after_launcher_noise(self):
        out = 'Loading model...\nready\n{"result": "8742", "num_turns": 2, "is_error": false}'
        self.assertEqual(run.parse("claude-code", out)["answer"], "8742")


if __name__ == "__main__":
    unittest.main()
