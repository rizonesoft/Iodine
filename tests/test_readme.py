"""README.md, the live website and the links of the family."""
import http.server
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import live
import readme
from sync import Refused


class Readme(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.root = Path(place.name)
        for name in ("symbols/index.json", "symbols/sync.json", "identity/brand.json", "family.json", "README.md", "tools/browser/pictures.mjs"):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, self.root / name)
        shutil.copytree(ROOT / "docs/images", self.root / "docs/images")
        shutil.copytree(ROOT / "site", self.root / "site")
        self.file = self.root / "README.md"

    def test_what_is_here_is_up_to_date(self):
        # The pictures are taken anew after a change of the website, not in the same moment.
        self.assertEqual([], [s for s in readme.stale(ROOT) if "older website" not in s])

    def test_the_counts_are_those_of_the_files(self):
        files = [p for folder in ("symbols", "symbols/more") for style in ("regular", "filled", "accent") for p in (ROOT / folder / style).glob("*.svg")]
        regular = {p.name for p in files if p.parent.name == "regular" and not p.name.endswith(".20.svg")}
        said = readme.parts(ROOT)["counts"]
        self.assertIn(f"**{len(regular):,} symbols, {len(files):,} drawings:**", said)
        for style in ("Filled", "Accent"):
            self.assertIn(f"{sum(p.parent.name == style.lower() and not p.name.endswith('.20.svg') for p in files):,} in {style}", said)

    def test_a_second_run_changes_nothing_and_a_change_is_found_and_made_good(self):
        whole = self.file.read_text()
        self.assertEqual(0, readme.main([], self.root))
        self.assertEqual(whole, self.file.read_text())
        self.file.write_text(whole.replace(" drawings:**", "1 drawings:**").replace("https://fonts.impossibleos.co/", "https://fonts.example/"))
        now = self.file.read_bytes()
        self.assertEqual(["README.md, counts", "README.md, family"], [s for s in readme.stale(self.root) if "older website" not in s])
        self.assertEqual(1, readme.main(["--check"], self.root))
        self.assertEqual(now, self.file.read_bytes())
        self.assertEqual(0, readme.main([], self.root))
        self.assertEqual(whole, self.file.read_text())

    def test_what_the_writer_wrote_stays_byte_for_byte(self):
        whole = self.file.read_text()
        mine = "Mine: é “x”  \n\n\n" + whole.replace("## Licence", "## Licence, mine")
        self.file.write_text(mine.replace(" drawings:**", " pictures:**"))
        readme.main([], self.root)
        self.assertEqual(mine, self.file.read_text())

    def test_marks_that_are_wrong_leave_the_file_as_it_was(self):
        whole = self.file.read_text()
        start, end = "<!-- made:counts -->", "<!-- /made:counts -->"
        for name, text in {"missing": whole.replace(end, ""), "twice": whole + start, "reversed": whole.replace(start, "@").replace(end, start).replace("@", end),
                           "one in the other": whole.replace(end, "").replace("<!-- /made:pictures -->", "").replace(start, start + "<!-- /made:pictures -->" + end)}.items():
            with self.subTest(name):
                self.file.write_text(text)
                self.assertEqual(2, readme.main([], self.root))
                self.assertEqual(text, self.file.read_text())

    def test_a_write_that_fails_leaves_the_file_and_nothing_beside_it(self):
        self.file.write_text(self.file.read_text().replace(" drawings:**", " pictures:**"))
        now = self.file.read_bytes()
        with mock.patch("os.fsync", side_effect=OSError(28, "No space left on device")):
            self.assertEqual(2, readme.main([], self.root))
        self.assertEqual(now, self.file.read_bytes())
        self.assertEqual([], list(self.root.glob(".new-*")))

    def test_a_picture_that_was_changed_or_shows_another_website_is_found(self):
        (self.root / "docs/images/site-dark.png").write_bytes(b"other")
        self.assertIn("docs/images/site-dark.png", readme.stale(self.root))
        (self.root / "site/style.css").write_text("")
        self.assertIn("docs/images, made from an older website", readme.stale(self.root))

    def test_the_family_is_one_list(self):
        family = self.root / "family.json"
        family.write_text(family.read_text().replace("https://fonts.impossibleos.co/", "https://type.impossibleos.co/"))
        self.assertIn("https://type.impossibleos.co/", readme.parts(self.root)["family"])
        for bad in ("http://impossibleos.co/", 'https://x\\"onclick=1/', "javascript:1"):
            family.write_text((ROOT / "family.json").read_text().replace("https://impossibleos.co/", bad))
            with self.subTest(bad), self.assertRaises(Refused):
                readme.family(self.root)


class Live(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.built, self.there = Path(place.name) / "built", Path(place.name) / "there"
        for name, text in {"index.html": "home", "icons/Save/index.html": "save", "data/a.json": "{}", "svg/a b.svg": "<svg/>", "404.html": "none", "x.txt": "whole text"}.items():
            (self.built / name).parent.mkdir(parents=True, exist_ok=True)
            (self.built / name).write_text(text)
        shutil.copytree(self.built, self.there)
        there = self.there

        class Pages(http.server.SimpleHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def __init__(self, *a):
                super().__init__(*a, directory=there)

            def send_error(self, code, *_):
                body = (there / "404.html").read_bytes()
                self.send_response(code)
                self.send_header("Content-Length", len(body))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Pages)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.home = f"http://127.0.0.1:{server.server_port}/"

    def test_equal_and_each_fault_by_name(self):
        self.assertEqual({}, live.differing(self.built, self.home))
        shutil.rmtree(self.there / "icons/Save")
        (self.there / "data/a.json").write_text("[]")
        (self.there / "x.txt").write_text("whole")
        (self.there / "404.html").write_text("other")
        self.assertEqual({"icons/Save/index.html": "missing", "data/a.json": "changed", "x.txt": "cut off", "404.html": "changed"}, live.differing(self.built, self.home))

    def test_a_longer_file_is_a_changed_one_and_no_build_is_no_success(self):
        (self.there / "x.txt").write_text("whole text and more")
        self.assertEqual({"x.txt": "changed"}, live.differing(self.built, self.home))
        with self.assertRaises(Refused):
            live.differing(self.built / "nothing", self.home)

    def test_no_answer_is_told(self):
        said = live.differing(self.built, "http://127.0.0.1:9/")
        self.assertEqual(6, len(said))
        self.assertTrue(all("no answer" in s for s in said.values()))


class Family(unittest.TestCase):
    MEMBER = {"name": "Impossible X", "short": "X", "address": "https://x.example/", "repository": "rizonesoft/X"}

    def said(self, website, text):
        def read(address):
            found = website if address == self.MEMBER["address"] else text
            if isinstance(found, Exception):
                raise found
            return found
        return [s for _, _, s in live.backlinks([self.MEMBER], read)]

    def test_the_website_and_the_readme_each_for_itself(self):
        link, words = '<a class="x" href="https://iodine.impossibleos.co/">Iodine</a>', "Iodine is at https://iodine.impossibleos.co/"
        self.assertEqual(["links here", "no link"], self.said(link, words))
        self.assertEqual(["no link", "links here"], self.said(words, "[Iodine](https://github.com/rizonesoft/Iodine)"))
        self.assertEqual(["no link", "links here"], self.said("[Iodine](https://iodine.impossibleos.co/)", link))

    def test_what_only_looks_like_a_link(self):
        for text in ("<!-- [I](https://iodine.impossibleos.co/) -->", "```\n[I](https://iodine.impossibleos.co/)\n```", "[I](https://iodine.impossibleos.co.example/)",
                     "[I](http://iodine.impossibleos.co/)", "[I](https://github.com/rizonesoft/Iodine2)"):
            with self.subTest(text):
                self.assertEqual("no link", self.said("", text)[1])

    def test_an_address_that_does_not_answer_is_not_one_without_a_link(self):
        self.assertEqual(["not read: timed out", "no link"], self.said(TimeoutError("timed out"), ""))

    def test_nowhere_else_and_not_without_end(self):
        class Bad(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/away":
                    self.send_response(302)
                    self.send_header("Location", "https://elsewhere.example/")
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Length", str(live.MOST * 2 if self.path == "/long" else 100))
                self.end_headers()
                try:
                    self.wfile.write(b"x" * (live.MOST * 2 if self.path == "/long" else 10))
                except OSError:
                    pass

            def log_message(self, *_):
                pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Bad)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        for path, said in {"/away": "leads to", "/long": "too long", "/cut": "cut off"}.items():
            with self.subTest(path), self.assertRaisesRegex(OSError, said):
                live.read(f"http://127.0.0.1:{server.server_port}{path}")


if __name__ == "__main__":
    unittest.main()
