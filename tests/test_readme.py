"""README.md, the live website and the links of the family."""
import http.server
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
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
        for name in ("symbols/index.json", "symbols/sync.json", "identity/brand.json", "family.json", "README.md"):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, self.root / name)
        shutil.copytree(ROOT / "docs/images", self.root / "docs/images")
        shutil.copytree(ROOT / "site", self.root / "site")
        self.file = self.root / "README.md"

    def test_what_is_here_is_up_to_date(self):
        # The pictures are taken anew after a change of the website, not in the same moment.
        self.assertEqual([], [s for s in readme.stale(ROOT) if "older website" not in s])

    def test_it_is_written_where_no_lock_of_unix_is(self):
        """Impossible SDK makes the README again on Windows, which has no fcntl. Until 2026-12-24 it read "changed" there."""
        good = self.file.read_bytes()
        shutil.copytree(ROOT / "tools", self.root / "tools", ignore=shutil.ignore_patterns("node_modules", "__pycache__"))
        self.file.write_bytes(good.replace(b"symbols, ", b"things, ", 1))
        done = subprocess.run([sys.executable, "-B", "-c", "import runpy, sys; sys.modules['fcntl'] = None; sys.path.insert(0, 'tools'); sys.argv = ['readme.py']; runpy.run_path('tools/readme.py', run_name='__main__')"],
                              cwd=self.root, capture_output=True, text=True, timeout=60)
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        self.assertEqual(good, self.file.read_bytes())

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
        whole = self.file.read_bytes()
        head, tail = whole.split(b"## Licence")
        mine = "Mine: é “x”  \r\n\n\r\n".encode() + head + b"## Licence, mine" + tail.replace(b"\n", b"\r\n")
        self.file.write_bytes(mine.replace(b" drawings:**", b" pictures:**"))
        self.assertEqual(0, readme.main([], self.root))
        self.assertEqual(mine, self.file.read_bytes())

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

    def shot(self, built=None, fail=None):
        """--pictures with a browser that is not there."""
        def run(*command, **_):
            for name in readme.PICTURES:
                (Path(command[3]) / name).write_bytes(b"new " + name.encode())
        folder = self.root / "built"
        (folder / "data").mkdir(parents=True, exist_ok=True)
        (folder / "data/build.json").write_text(json.dumps({"from": built or readme.source(self.root)}))
        real, count = os.fsync, []

        def sync(file):
            count.append(1)
            if len(count) == fail:
                raise OSError(28, "No space left on device")
            real(file)
        with mock.patch.object(readme, "run", run), mock.patch("os.fsync", sync):
            return readme.main(["--pictures", str(folder)], self.root)

    def all(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file() and "built" not in p.parts}

    def test_new_pictures_come_all_or_not_at_all(self):
        before = self.all()
        self.assertEqual(2, self.shot(built="another website"))
        for n in range(1, 5):
            self.assertEqual(2, self.shot(fail=n))
        self.assertEqual(before, self.all())
        self.assertEqual(0, self.shot())
        self.assertEqual([], readme.stale(self.root))
        self.file.write_text(self.file.read_text().replace("<!-- /made:counts -->", ""))
        (self.root / "docs/images/site-dark.png").write_bytes(b"old")
        before = self.all()
        self.assertEqual(2, self.shot())
        self.assertEqual(before, self.all())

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

    def test_the_right_bytes_of_an_answer_that_was_cut_off_are_not_the_file(self):
        only = self.built / "only"
        only.mkdir()
        (only / "a.txt").write_text("abc")
        home = served(self, lambda ask, _: ask.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nabc"))
        self.assertEqual({"a.txt": "cut off"}, live.differing(only, home))

    def test_a_website_that_wants_a_rest_gets_one_and_is_asked_only_for_the_rest(self):
        folder = self.built / "many"
        folder.mkdir()
        for n in range(30):
            (folder / f"{n}.txt").write_text("abc")
        asked, shut = [], []

        def answer(ask, path):
            asked.append(path)
            ask.sendall(b"HTTP/1.1 429 No\r\nContent-Length: 0\r\nConnection: close\r\n\r\n" if len(asked) > 10 and not shut else b"HTTP/1.1 200 OK\r\nContent-Length: 3\r\nConnection: close\r\n\r\nabc")
        home = served(self, answer)
        with mock.patch.object(live, "PACE", 100):
            left = live.differing(folder, home)
            self.assertEqual({live.TOO_MANY}, set(left.values()))
            self.assertLess(len(asked), 25)              # it stopped asking
            self.assertEqual(20, len(left))
            shut.append(1)
            asked.clear()
            self.assertEqual({}, live.differing(folder, home, set(left)))
        self.assertEqual(20, len(asked))

    def test_what_an_earlier_publication_had_is_gone(self):
        (self.there / "icons/Old").mkdir(parents=True)
        (self.there / "icons/Old/index.html").write_text("old")
        self.assertEqual({}, live.differing(self.built, self.home))
        earlier = ["x.txt", "icons/Old/index.html", "svg/regular/Old.svg"]
        self.assertEqual({"icons/Old/index.html": "still there"}, live.differing(self.built, self.home, gone=earlier))
        shutil.rmtree(self.there / "icons/Old")
        self.assertEqual({}, live.differing(self.built, self.home, {"icons/Old/index.html"}, earlier))

    def test_no_answer_is_told(self):
        self.assertEqual({live.LATE}, set(live.settled(self.built, self.home, wait=60, most=0, again=lambda wrong: False).values()))        # no time is left: nothing is asked, and nothing is right
        said = live.differing(self.built, "http://127.0.0.1:9/")
        self.assertEqual(6, len(said))
        self.assertTrue(all("no answer" in s for s in said.values()))


def served(test, answer):
    """A server that answers as it is told, byte by byte. It ends with the test."""
    server = socket.create_server(("127.0.0.1", 0))
    over = threading.Event()

    def one(ask):
        with ask:
            try:
                answer(ask, ask.recv(65536).split()[1].decode())
            except (OSError, IndexError):
                pass

    def serve():
        while not over.is_set():
            try:
                threading.Thread(target=one, args=(server.accept()[0],), daemon=True).start()
            except OSError:
                return
    threading.Thread(target=serve, daemon=True).start()
    test.addCleanup(lambda: (over.set(), server.shutdown(socket.SHUT_RDWR), server.close()))
    return f"http://127.0.0.1:{server.getsockname()[1]}/"


class Family(unittest.TestCase):
    MEMBER = {"name": "Impossible X", "short": "X", "address": "https://x.example/", "repository": "rizonesoft/X"}

    def said(self, website, text):
        def give(found):
            def read(_):
                if isinstance(found, Exception):
                    raise found
                return found
            return read
        return [s for _, _, s in live.backlinks([self.MEMBER], give(website), give(text))]

    def test_the_website_and_the_readme_each_for_itself(self):
        link, words = '<a class="x" href="https://iodine.impossibleos.co/">Iodine</a>', "Iodine is at https://iodine.impossibleos.co/"
        self.assertEqual(["links here", "no link"], self.said(link, words))
        self.assertEqual(["no link", "links here"], self.said(words, '<a href="https://github.com/rizonesoft/Iodine">Iodine</a>'))

    def test_what_only_looks_like_a_link(self):
        for text in ('<!-- <a href="https://iodine.impossibleos.co/">I</a> -->', '<img src="https://iodine.impossibleos.co/">', '<a href="https://iodine.impossibleos.co.example/">I</a>',
                     '<a href="http://iodine.impossibleos.co/">I</a>', '<a href="https://github.com/rizonesoft/Iodine2">I</a>', '<a href="https://[">x</a>',
                     *(around % '<a href="https://iodine.impossibleos.co/">I</a>' for around in (
                         *(f"<{tag}><p>%s</p></{tag}>" for tag in "template noscript textarea title iframe select dialog button object svg script style unheardof".split()),
                         "<template/>%s</template>", "<svg><g/>%s</svg>", "<svg><template></svg>%s", "<div hidden><table><tr><td></div>%s", "<div><template></div>%s</template>", "<div inert><p>%s</div>", "<div hidden>%s</div>", "<div HIDDEN=until-found>%s</div>", "<nav popover>%s</nav>", '<p style="display:/**/none">%s</p>', '<p style="d\\69splay:none">%s</p>', "<dialog><p>%s</dialog>",
                         '<div style="color:red; Display : none">%s</div>', '<p style="visibility:hidden">%s</p>'))):
            with self.subTest(text):
                self.assertEqual("no link", self.said("", text)[1])

    def test_a_link_after_an_inert_part_counts(self):
        for before in ('<template><a href="/x">x</a></template>', "<!doctype html><html><head><title>x</title><meta charset=utf-8><link rel=icon><body>", "<ul><li>one<li>", "<div hidden><p>x</div>",
                       "<svg><path/></svg>", "<svg><g><path></svg>", "<svg/>", "<datalist><option>one<option>two</datalist>", "<div><table><tr><td>x</table></div>", "<img hidden><br/>", "<script>'<div hidden>'</script>", "<div><p style='color:red'>", "<x-table><table><tr><td>", "</div></p>", "<details><summary>", "<p><bdi>", "<dialog open>", "<ins><kbd>"):
            with self.subTest(before):
                self.assertEqual("links here", self.said("", before + '<a href="https://iodine.impossibleos.co/">I</a>')[1])

    def test_a_readme_has_the_same_limits(self):
        with tempfile.TemporaryDirectory() as place, mock.patch.dict(os.environ, {"PATH": f"{place}:{os.environ['PATH']}"}), mock.patch.object(live, "LONGEST", 2):
            for script, said in (("printf there", None), ("exec head -c 9000000 /dev/zero", "maximum"), ("exec sleep 30", "timed out"), ("echo no such thing >&2; exit 1", "no such thing")):
                (Path(place) / "gh").write_text("#!/bin/sh\n" + script)
                (Path(place) / "gh").chmod(0o755)
                start = time.monotonic()
                with self.subTest(script):
                    if said:
                        self.assertRaisesRegex(OSError, said, live.rendered, "x/y")
                    else:
                        self.assertEqual("there", live.rendered("x/y"))
                    self.assertLess(time.monotonic() - start, 5)

    def test_an_address_that_does_not_answer_is_not_one_without_a_link(self):
        self.assertEqual(["not read: timed out", "no link"], self.said(TimeoutError("timed out"), ""))

    def test_nowhere_else_and_not_without_end(self):
        def answer(ask, path):
            ok = b"HTTP/1.1 200 OK\r\n"
            if path == "/":
                ask.sendall(ok + b"Content-Length: 4\r\n\r\nhere")
            elif path == "/on":
                ask.sendall(b"HTTP/1.1 302 Found\r\nLocation: /\r\nContent-Length: 0\r\n\r\n")
            elif path == "/away":
                ask.sendall(b"HTTP/1.1 302 Found\r\nLocation: https://elsewhere.example/\r\nContent-Length: 0\r\n\r\n")
            elif path == "/round":
                ask.sendall(b"HTTP/1.1 302 Found\r\nLocation: /round\r\nContent-Length: 0\r\n\r\n")
            elif path == "/much":                     # each answer is small enough, and both together are not
                ask.sendall(b"HTTP/1.1 302 Found\r\nLocation: /more\r\nContent-Length: 4000000\r\n\r\n" + b"x" * 4_000_000)
            elif path == "/more":
                ask.sendall(ok + b"Content-Length: 4000000\r\n\r\n" + b"x" * 4_000_000)
            elif path == "/heads":                    # the page fits, and its head is what is too much
                ask.sendall(ok + b"X-Head: " + b"x" * 60_000 + b"\r\nContent-Length: 4950000\r\n\r\n" + b"x" * 4_950_000)
            elif path == "/slowly":                   # four steps in time, and all of them not
                time.sleep(.9)
                ask.sendall(b"HTTP/1.1 302 Found\r\nLocation: /slowly\r\nContent-Length: 0\r\n\r\n")
            elif path == "/cut":
                ask.sendall(ok + b"Content-Length: 100\r\n\r\nshort")
            elif path in ("/long", "/longer"):       # the size is told, or is not, and comes with a redirect
                ask.sendall((b"HTTP/1.1 302 Found\r\nLocation: /\r\n" if path == "/longer" else ok) + b"Connection: close\r\n\r\n")
                for _ in range(12):
                    ask.sendall(b"x" * 1_000_000)
            else:                                     # a line of the head now and then, for ever
                ask.sendall(ok)
                while True:
                    time.sleep(.2)
                    ask.sendall(b"X-More: 1\r\n")
        home = served(self, answer).rstrip("/")
        self.assertEqual("here", live.read(home + "/on", "http"))
        with mock.patch.object(live, "LONGEST", 3):
            for path, said in {"/away": "leads to", "/round": "on and on", "/long": "maximum", "/longer": "maximum", "/cut": "", "/slow": "timed out", "/slowly": "timed out", "/much": "maximum", "/heads": "maximum"}.items():
                start = time.monotonic()
                with self.subTest(path), self.assertRaisesRegex(OSError, "(?i)" + said):
                    live.read(home + path, "http")
                self.assertLess(time.monotonic() - start, 5)


if __name__ == "__main__":
    unittest.main()
