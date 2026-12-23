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
from sync import blob
from test_website import MADE_OF


class Browser(unittest.TestCase):
    def test_the_site_in_a_browser(self):
        named = {r["codepoint"][2:]: r["name"] for r in json.loads((ROOT / "symbols/index.json").read_text()) if r["codepoint"]}
        # Of four symbols the font shows one as it is, one as it was, another drawing and none.
        kinds = {n: [name for _, name in list(named.items())[n::4]] for n in range(4)}
        at = {name: code for code, name in named.items()}
        now = {name: blob(next(p for part in ("", "more/") if (p := ROOT / f"symbols/{part}regular/{name}.20.svg").is_file()).read_bytes()) for name in kinds[0]}
        fonts = {"release": "v9.9", "codes": {at[name]: [] for n in (0, 1, 2) for name in kinds[n]} | {"E700": ["GlobalNavigationButton"]},
                 "from": {at[name]: name for n in (0, 1) for name in kinds[n]}, "drawings": now | dict.fromkeys(kinds[1], "0" * 40)}
        with tempfile.TemporaryDirectory() as place:
            website.write(website.Site(ROOT, fonts, MADE_OF).build(), Path(place) / "site")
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
