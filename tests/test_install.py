"""tools/browser/install.sh: a try that hangs ends with all it started, and the next one can work."""
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Install(unittest.TestCase):
    def test_a_try_that_hangs_leaves_no_lock(self):
        with tempfile.TemporaryDirectory() as place:
            place = Path(place)
            # An installer whose child holds a lock and hangs, but only the first time.
            for name, text in {
                "npm": "exit 0",
                "npx": f'[ "$2" = install ] && exit 0\necho x >> {place}/tries\n'
                       f'flock -n {place}/lock true || {{ echo locked >> {place}/said; exit 100; }}\n'
                       f'[ $(wc -l < {place}/tries) = 1 ] && flock {place}/lock sleep 30\nexit 0',
                "sudo": f'echo "$@" >> {place}/root\nexec "$@"', "dpkg": "exit 0", "id": "echo 1000",
            }.items():
                (place / name).write_text(f"#!/bin/sh\n{text}\n")
                (place / name).chmod(0o755)
            start = time.monotonic()
            done = subprocess.Popen([ROOT / "tools/browser/install.sh", "chromium"], env={**os.environ, "PATH": f"{place}:{os.environ['PATH']}", "LIMIT": "2"},
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
            try:
                said, _ = done.communicate(timeout=25)
            finally:                    # whatever it started ends with it
                left = subprocess.run(["pkill", "-KILL", "-s", str(done.pid)]).returncode == 0
                done.wait()
            self.assertEqual(0, done.returncode, said)
            self.assertFalse(left, "something still ran")
            # Root ends what root started: the limit stands inside sudo, around apt.
            self.assertIn("timeout --kill-after=10 2 npx playwright-core install-deps chromium", (place / "root").read_text())
            self.assertLess(time.monotonic() - start, 20)
            self.assertEqual(2, len((place / "tries").read_text().split()))
            self.assertFalse((place / "said").exists())


if __name__ == "__main__":
    unittest.main()
