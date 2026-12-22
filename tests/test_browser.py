"""The whole site in real browsers: tools/browser/check.mjs over a build of the present copy.

CHECK_BROWSERS names the browsers, Chromium alone unless told otherwise. What is
missing for the run (Node, `npm ci` in tools/browser, a browser) is a failure.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import website


class Browser(unittest.TestCase):
    def test_the_site_in_a_browser(self):
        codes = [r["codepoint"][2:] for r in json.loads((ROOT / "symbols/index.json").read_text()) if r["codepoint"]]
        fonts = {"release": "v9.9", "codes": {c: [] for c in codes[::2]} | {"E700": ["GlobalNavigationButton"]}}
        with tempfile.TemporaryDirectory() as place:
            website.write(website.Site(ROOT, fonts).build(), Path(place) / "site")
            run = subprocess.Popen(["node", str(ROOT / "tools/browser/check.mjs"), str(Path(place) / "site"), str(ROOT / "symbols")], text=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True, env={"CHECK_BROWSERS": "chromium", **os.environ})
            try:
                said, _ = run.communicate(timeout=600)
            finally:
                if run.poll() is None:
                    os.killpg(run.pid, 9)
            self.assertEqual(0, run.returncode, said[-6000:])


if __name__ == "__main__":
    unittest.main()
