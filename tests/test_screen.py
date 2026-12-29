"""Exercise the actual curses display and keystrokes in an isolated pseudo-terminal."""

import fcntl
import json
import os
from pathlib import Path
import pty
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest

from workbrief.scripts import screen


CLIENT = """
from workbrief.scripts.screen import run
from pathlib import Path
import json, sys
source = Path(sys.argv[1])

def read():
    return json.loads(source.read_text())

def submit(rev, answer):
    if answer == "invalid":
        raise ValueError("Try a different answer")
    source.with_suffix(".answer").write_text(json.dumps([rev, answer]))
    source.write_text(json.dumps({"kind": "waiting", "rev": rev + 1}))

run(read, submit)
"""


class ScreenTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "session"
        self.publish(1, "Which language?")
        self.master, slave = pty.openpty()
        self.addCleanup(os.close, self.master)
        self.addCleanup(os.close, slave)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
        self.process = subprocess.Popen(
            [sys.executable, "-c", CLIENT, str(self.path)],
            cwd=Path(__file__).resolve().parents[1],
            env=dict(os.environ, TERM="xterm-256color", PYTHONUTF8="1"),
            stdin=slave, stdout=slave, stderr=slave,
        )
        self.addCleanup(self.stop)
        self.until("Tab custom")

    def stop(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()

    def publish(self, rev, question, kind="question"):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(
            kind=kind, rev=rev, stage="Design", summary="Keep offline", plan="Build tests",
            question=question, options=[dict(label="Go"), dict(label="Python")], recommended=2,
            history=[dict(question="Never show this")],
        )))
        tmp.replace(self.path)

    def until(self, needle):
        output = b""
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            if select.select([self.master], [], [], .1)[0]:
                output += os.read(self.master, 8192)
            if needle.encode() in output:
                self.assertNotIn(b"Never show this", output)
                return output
            if self.process.poll() is not None:
                break
        self.fail(f"Did not render {needle!r}: {output!r}")

    def test_selection_refresh_and_custom_input(self):
        os.write(self.master, b"2\r")
        self.until("next question")
        answer = self.path.with_suffix(".answer")
        self.assertEqual(json.loads(answer.read_text()), [1, "Python"])
        self.publish(3, "Check-in now?", "milestone")
        self.assertIn(b"\x07", self.until("Check-in"))
        os.write(self.master, b"\tinvalid\r")
        self.until("Try a different answer")
        os.write(self.master, "\x15Rust ∞\r".encode())
        self.until("next question")
        self.assertEqual(json.loads(answer.read_text()), [3, "Rust ∞"])
        os.write(self.master, b"q")
        self.until("\x1b[?1049l")
        self.assertEqual(self.process.wait(timeout=3), 0)

    def test_revision_change_cancels_input_and_respects_mute(self):
        os.write(self.master, b"m")
        self.until("unmute")
        os.write(self.master, b"\tnew idea")
        self.until("Esc cancel")
        self.publish(4, "Other question", "milestone")
        self.assertNotIn(b"\x07", self.until("Draft discarded"))
        self.assertFalse(self.path.with_suffix(".answer").exists())

    def test_depth_uses_literal_count(self):
        self.publish(2, "How many questions?", "depth")
        self.until("type count")
        os.write(self.master, b"2\r")
        self.until("next question")
        self.assertEqual(json.loads(self.path.with_suffix(".answer").read_text()), [2, "2"])

    def test_approval_does_not_default_to_approve(self):
        self.publish(2, "Ready to proceed?", "approval")
        self.until("Ready")
        os.write(self.master, b"\r")
        self.until("Esc cancel")
        self.assertFalse(self.path.with_suffix(".answer").exists())


class WidthTests(unittest.TestCase):
    def test_unicode_width(self):
        self.assertEqual(screen.clip("ABC界", 4), "ABC")
        self.assertEqual(screen.clean("abc\x1b\nxyz"), "abc xyz")
