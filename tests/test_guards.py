"""Each guard runs the way Claude Code runs it: event JSON on stdin, the decision read from stdout.

So these tests check the real hook scripts, not a copy of their logic.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / ".claude" / "hooks"


def run_hook(name, event, project=ROOT):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(project))
    proc = subprocess.run(
        [sys.executable, str(HOOKS / name)],
        input=json.dumps(event), capture_output=True, text=True, env=env, timeout=30,
    )
    if proc.returncode != 0:
        raise AssertionError(f"{name} exited {proc.returncode}: {proc.stderr}")
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def denied(result) -> bool:
    return bool(result) and result["hookSpecificOutput"]["permissionDecision"] == "deny"


class BashGuardTest(unittest.TestCase):
    def bash(self, command, project=ROOT):
        return run_hook("guard_bash.py", {"tool_name": "Bash", "tool_input": {"command": command}}, project)

    def test_blocks_destructive_commands(self):
        for command in [
            "rm -rf build", "rm -fr /tmp/x", "RM -Rf src",
            "git push origin main --force", "git push -f", "git reset --hard HEAD~3",
            "psql -c 'DROP TABLE users'",
            "touch .claude/state/tests-passed", "echo {} > .claude/settings.json",
        ]:
            with self.subTest(command=command):
                self.assertTrue(denied(self.bash(command)))

    def test_allows_normal_commands(self):
        for command in [
            "ls -la", "python run_tests.py", "git push origin main",
            "git push origin feature-f", "rm notes.txt",
        ]:
            with self.subTest(command=command):
                self.assertIsNone(self.bash(command))

    def test_ignores_other_tools(self):
        self.assertIsNone(run_hook("guard_bash.py", {"tool_name": "Read", "tool_input": {"file_path": "rm -rf"}}))

    def test_broken_config_keeps_the_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".claude").mkdir()
            (Path(tmp) / ".claude" / "guard.json").write_text("{not json", encoding="utf-8")
            self.assertTrue(denied(self.bash("rm -rf src", project=Path(tmp))))


class PathGuardTest(unittest.TestCase):
    def edit(self, path, tool="Edit"):
        return run_hook("guard_paths.py", {"tool_name": tool, "tool_input": {"file_path": path}})

    def test_blocks_protected_paths(self):
        for path in [
            ".env", ".ENV", str(ROOT / ".claude" / "settings.json"),
            ".claude/hooks/guard_bash.py", "migrations/0001_init.sql",
        ]:
            with self.subTest(path=path):
                self.assertTrue(denied(self.edit(path)))

    def test_blocks_paths_outside_the_project(self):
        outside = str(ROOT.parent / "elsewhere.txt")
        self.assertTrue(denied(self.edit(outside, tool="Write")))

    def test_allows_normal_files(self):
        for path in ["src/pricing.py", str(ROOT / "README.md"), "environment.md"]:
            with self.subTest(path=path):
                self.assertIsNone(self.edit(path))


class StopGuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name)
        (self.project / "src").mkdir()
        self.source = self.project / "src" / "app.py"
        self.source.write_text("x = 1\n", encoding="utf-8")
        self.marker = self.project / ".claude" / "state" / "tests-passed"

    def tearDown(self):
        self.tmp.cleanup()

    def stop(self, active=False):
        return run_hook("guard_stop_tests.py", {"hook_event_name": "Stop", "stop_hook_active": active}, self.project)

    def mark_tests_passed(self, offset_seconds):
        self.marker.parent.mkdir(parents=True, exist_ok=True)
        self.marker.write_text("ok", encoding="utf-8")
        when = self.source.stat().st_mtime + offset_seconds
        os.utime(self.marker, (when, when))

    def test_blocks_when_never_tested(self):
        self.assertEqual(self.stop()["decision"], "block")

    def test_allows_after_a_green_run(self):
        self.mark_tests_passed(+5)
        self.assertIsNone(self.stop())

    def test_blocks_again_after_a_new_edit(self):
        self.mark_tests_passed(-5)
        result = self.stop(active=True)
        self.assertEqual(result["decision"], "block")
        self.assertIn("second reminder", result["reason"])

    def test_no_source_files_no_block(self):
        self.source.unlink()
        self.assertIsNone(self.stop())


if __name__ == "__main__":
    unittest.main()
