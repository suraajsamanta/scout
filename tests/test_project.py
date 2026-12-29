import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from workbrief.scripts.project import snapshot, changes


class Overview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        Path("pyproject.toml").write_text("")
        Path("code.py").write_text("a")
        self.commit()

    def git(self, *args):
        subprocess.run(["git", *args], check=True, capture_output=True,
                       env=dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"))

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-m", "never expose commit content")

    def test_snapshot_and_resume(self):
        first = snapshot()
        self.assertIn("Python", first["line"])
        self.assertIn("main", first["line"])
        self.assertIn("First checkpoint", changes(None, first))
        self.assertEqual(changes(first, snapshot()), "")
        Path(".workbrief").mkdir()
        Path(".workbrief/notes").write_text("ignore me")
        Path(".env.local").write_text("ignore me")
        self.assertEqual(snapshot(), first)
        Path("code.py").write_text("hidden content")
        second = snapshot()
        self.assertIn("code.py", changes(first, second))
        self.assertNotIn("hidden content", json.dumps(second))
        Path("code.py").write_text("hidden version")
        self.assertIn("code.py", changes(second, snapshot()))
        self.commit()
        delta = changes(first, snapshot())
        self.assertIn("1 new commit", delta)
        self.assertIn("code.py", delta)
        self.assertNotIn(".env", delta)
        self.assertNotIn(".workbrief", delta)
        self.assertNotIn("never expose", delta)

    def test_no_filters_hooks_or_home_scan(self):
        Path(".gitattributes").write_text("code.py filter=demo\n")
        self.git("config", "filter.demo.clean", "touch executed && cat")
        self.git("config", "core.fsmonitor", "touch executed")
        Path("code.py").write_text("changed")
        self.assertIn("code.py", snapshot()["dirty"])
        self.assertFalse(Path("executed").exists())
        with patch.object(Path, "home", return_value=Path.cwd()), patch(
                "workbrief.scripts.project._git", side_effect=AssertionError):
            self.assertIn("project folder", snapshot()["line"])

    def test_ignore_session_only_commit(self):
        first = snapshot()
        Path(".workbrief").mkdir()
        Path(".workbrief/notes").touch()
        self.commit()
        self.assertEqual(changes(first, snapshot()), "")

    def test_scope_and_limits(self):
        Path("nested").mkdir()
        os.chdir("nested")
        Path("../code.py").write_text("outside")
        Path("local").write_text("x")
        self.assertEqual(list(snapshot()["dirty"]), ["local"])
        for i in range(90):
            Path(str(i)).touch()
        state = snapshot()
        self.assertTrue(state["partial"])
        self.assertEqual(len(state["dirty"]), 64)

    def test_overview(self):
        Path('package.json').write_text('{"dependencies":{"next":"14","pg":"8"}}')
        Path('apps/web').mkdir(parents=True)
        Path('packages/db').mkdir(parents=True)
        line = snapshot()['line']
        for label in ('Next.js', 'PostgreSQL', '1 app', '1 package'):
            self.assertIn(label, line)
