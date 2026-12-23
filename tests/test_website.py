"""The website: built whole from the copy, checked, and exchanged in one step."""
import contextlib
import html
import io
import json
import re
import struct
import shutil
import sys
import tempfile
import unittest
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock
from urllib.parse import unquote, urldefrag, urljoin

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import font
import website
from sdk import git
from sync import Refused, blob, digest, file_of

MADE_OF = "a" * 40
FONTS = {"release": "v9.9", "codes": {"E74E": ["Save"], "E700": ["GlobalNavButton", "GlobalNavigationButton"]}, "from": {"E74E": "Save"},
         "drawings": {"Save": blob((ROOT / "symbols/regular/Save.20.svg").read_bytes())}}
NEEDED = ("GlobalNavButton", "Brightness", "QuietHours", "Search", "ChevronLeft", "ChevronRight", "Cancel", "Save", "SaveAs", "ActionCenter")


class Small(unittest.TestCase):
    """A repository with a few symbols, that a test may spoil."""
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.root = Path(place.name)
        for name in ("site", "identity"):
            shutil.copytree(ROOT / name, self.root / name)
        shutil.copyfile(ROOT / "family.json", self.root / "family.json")
        shutil.copy(ROOT / "LICENSE", self.root)
        top, own = ROOT / "symbols", self.root / "symbols"
        rows = json.loads((top / "index.json").read_text())
        self.rows = [r for r in rows if r["name"] in NEEDED] + [r for r in rows if not r["codepoint"] and len(r["styles"]) == 3][:3]
        for r in self.rows:
            for style in r["styles"]:
                for size in (16, 20):
                    path = file_of(r["name"], style, size, bool(r["codepoint"]) and (top / file_of(r["name"], style, size, True)).exists())
                    (own / path).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(top / path, own / path)
        for name in ("manifest.json", "sync.json"):
            shutil.copy(top / name, own / name)
        self.write("legacy-aliases.json", {})
        self.write("moved.json", {})
        self.write("index.json", self.rows)

    def write(self, name, value):
        (self.root / "symbols" / name).write_text(json.dumps(value))

    def build(self, fonts=FONTS):
        return website.Site(self.root, fonts, MADE_OF).build()


def nowhere(files, home="https://iodine.impossibleos.co/"):
    """{(page, address)} of the links inside the website to what site.json does not name, read as Impossible SDK reads them."""
    named, found = set(json.loads(files["site.json"])["files"]), set()

    class Marks(HTMLParser):
        def handle_starttag(self, tag, attrs):
            found.update((page, link) for key, value in attrs if key in ("href", "src") and value
                         and (link := urldefrag(urljoin(home + page, value))[0].partition("?")[0]).startswith(home))
    for page, data in files.items():
        if page.endswith(".html"):
            Marks().feed(data.decode())

    def there(path):
        return {f"{path}index.html"} if path.endswith("/") or not path else {path, f"{path}.html", f"{path}/index.html"}
    return {(page, link) for page, link in found if not there(unquote(link.removeprefix(home))) & named}


class Commit(Small):
    def test_the_first_page_and_the_list_name_the_commit(self):
        files = self.build()
        mark = f"https://github.com/rizonesoft/Iodine/commit/{MADE_OF}".encode()
        self.assertEqual({"index.html"}, {name for name, data in files.items() if mark in data})
        said = json.loads(files["site.json"])
        self.assertEqual(MADE_OF, said["commit"])
        self.assertEqual({name: digest(data) for name, data in files.items() if name != "site.json"}, said["files"])
        self.assertEqual(sorted(files), json.loads(files["data/files.json"]))
        metas = lambda data: re.findall(r'<meta name="commit" content="([^"]*)">', data.decode())
        self.assertEqual([mark.decode()], metas(files["index.html"]))
        self.assertEqual([], [name for name, data in files.items() if name.endswith(".html") and name != "index.html" and metas(data)])
        of_sdk = json.loads((self.root / "symbols/sync.json").read_text())["commit"]
        self.assertIn(of_sdk.encode(), files["index.html"])
        self.assertEqual(of_sdk, json.loads(files["data/symbols.json"])["commit"])

    def test_every_link_inside_the_website_is_in_the_list(self):
        files = self.build()
        self.assertIn(b"/svg/accent/ActionCenter.20.svg", files["icons/ActionCenter/index.html"])
        self.assertEqual(set(), nowhere(files))
        files["404.html"] += b'<a href = "/missing">a</a><img src="/gone"><a href="/icons">b</a><a href="/404">c</a>'
        self.assertEqual({("404.html", "https://iodine.impossibleos.co/missing"), ("404.html", "https://iodine.impossibleos.co/gone")}, nowhere(files))

    def test_a_build_names_the_commit_of_its_checkout(self):
        git(self.root, "init", "-q")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "x")
        head = git(self.root, "rev-parse", "HEAD")
        with mock.patch.object(website, "ROOT", self.root), mock.patch.object(website.font, "coverage", return_value=FONTS), \
                mock.patch.object(sys, "argv", ["website.py", "--out", str(self.root / "out")]), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, website.main())
        self.assertEqual(head, json.loads((self.root / "out/site.json").read_text())["commit"])
        self.assertIn(f'<meta name="commit" content="https://github.com/rizonesoft/Iodine/commit/{head}">', (self.root / "out/index.html").read_text())

    def test_another_commit_changes_these_two_files_alone_and_no_commit_is_refused(self):
        first, second = self.build(), website.Site(self.root, FONTS, "b" * 40).build()
        self.assertEqual({"index.html", "site.json"}, {name for name in first if first[name] != second[name]})
        for word in ("", "main", "a" * 12, "A" * 40, "a" * 41):
            with self.assertRaisesRegex(Refused, "a commit"):
                website.Site(self.root, FONTS, word)


class Pages(Small):
    def test_every_file_is_one_that_github_publishes(self):
        """Its upload leaves out what begins with a dot, so the live website could never be equal."""
        self.assertEqual([], [f for f in self.build() if any(part.startswith(".") for part in f.split("/"))])

    def test_two_builds_are_the_same_and_every_symbol_has_its_page(self):
        files = self.build()
        self.assertEqual(files, self.build())
        titles, says = set(), set()
        for r in self.rows:
            page = files[f"icons/{r['name']}/index.html"].decode()
            titles.add(re.search("<title>(.*?)</title>", page)[1])
            says.add(re.search('name="description" content="(.*?)"', page)[1])
            self.assertEqual(2 + 2 * len(r["styles"]), page.split('<div class="few">')[0].split("<article")[1].count("<svg "))
            self.assertIn(f"<loc>{website.HOME}/icons/{r['name']}/</loc>", files["sitemap.xml"].decode())
            self.assertIn(f'href="/icons/{r["name"]}/"', files["index.html"].decode())
            self.assertIn(f"href=/icons/{r['name']}/>", files["icons/index.html"].decode())
        self.assertEqual((len(self.rows),) * 2, (len(titles), len(says)))

    def test_words_of_the_copy_are_never_markup(self):
        self.rows[0]["meaning"], self.rows[0]["fluent"] = 'a <b onclick="x">&amp; {{main}}', ["<i>"]
        self.write("index.json", self.rows)
        page = self.build()[f"icons/{self.rows[0]['name']}/index.html"].decode()
        self.assertNotIn("<b ", page)
        self.assertNotIn("<i>", page)
        self.assertIn(html.escape('<b onclick="x">&amp; {{main}}'), page)

    def test_old_names_lead_on_or_say_that_they_are_gone(self):
        self.write("moved.json", {"OldSave": "Save", "Lost": None})
        files = self.build()
        old, gone = files["icons/OldSave/index.html"].decode(), files["icons/Lost/index.html"].decode()
        self.assertIn('<meta http-equiv="refresh" content="0;url=/icons/Save/">', old)
        self.assertIn(f'<link rel="canonical" href="{website.HOME}/icons/Save/">', old)
        self.assertIn('<a href="/icons/Save/">Go to Save</a>', old)
        self.assertIn("Lost is gone", gone)
        self.assertIn('href="/?q=Lost"', gone)
        self.assertNotIn("OldSave", files["sitemap.xml"].decode())
        save = next(s for s in json.loads(files["data/symbols.json"])["symbols"] if s[0] == "Save")
        self.assertIn("OldSave", save[8])

    def test_a_dead_link_is_refused(self):
        page = self.root / "site/browser.html"
        page.write_text(page.read_text() + '<a href="/nowhere/">x</a>')
        with self.assertRaisesRegex(Refused, "index.html: /nowhere/"):
            self.build()

    def test_the_font_says_which_symbols_it_has(self):
        files = self.build()
        table = {s[0]: s for s in json.loads(files["data/symbols.json"])["symbols"]}
        self.assertEqual([3, 1, 0], [table[n][7] for n in ("Save", "GlobalNavButton", "SaveAs")])
        for name, words in (("Save", "This drawing, in 9.9"), ("GlobalNavButton", "Another drawing, in 9.9"), ("SaveAs", "Not in the font")):
            self.assertIn(f"<dd>{words}</dd>", files[f"icons/{name}/index.html"].decode())
        older = website.Site(self.root, {**FONTS, "drawings": {"Save": "0" * 40}}, MADE_OF).build()
        self.assertIn("<dd>An older drawing, in 9.9</dd>", older["icons/Save/index.html"].decode())
        self.assertIn('data-shows="older"', older["icons/Save/index.html"].decode())
        self.assertEqual(2, next(s for s in json.loads(older["data/symbols.json"])["symbols"] if s[0] == "Save")[7])
        self.assertIn("GlobalNavigationButton", table["GlobalNavButton"][8])

    def test_the_files_of_the_sdk_are_published_and_linked(self):
        self.rows[0]["c"] = "IM_ICON_X"
        self.write("index.json", self.rows)
        files = self.build()
        for r in self.rows:
            page = files[f"icons/{r['name']}/index.html"].decode()
            for style in r["styles"]:
                for size in (16, 20):
                    path, more = file_of(r["name"], style, size, True), file_of(r["name"], style, size, False)
                    there = self.root / "symbols" / path
                    self.assertEqual((there if there.exists() else self.root / "symbols" / more).read_bytes(), files[f"svg/{path}"])
                    self.assertIn(f'<a href="/svg/{path}" download', page)
            self.assertEqual(r is self.rows[0], 'data-c="IM_ICON_X"' in page)
            self.assertEqual(r["name"] in ("Save", "GlobalNavButton"), "data-code=" in page)
            self.assertIn('data-font="https://github.com/rizonesoft/ImpossibleFonts/releases/download/v9.9/iodine.zip"', page)

    def test_a_change_of_anything_is_another_batch(self):
        first = website.Site(self.root, FONTS, MADE_OF).batch
        (self.root / "site/words.json").write_text("{}")
        second = website.Site(self.root, FONTS, MADE_OF).batch
        self.assertEqual(3, len({first, second, website.Site(self.root, {**FONTS, "release": "v9.10"}, MADE_OF).batch}))

    def test_the_family_alone_changes_every_header_and_the_batch(self):
        first, family = website.Site(self.root, FONTS, MADE_OF), self.root / "family.json"
        self.assertIn('<a href="https://fonts.impossibleos.co/" title="Impossible Fonts">Fonts</a>', first.build()["index.html"].decode())
        family.write_text(family.read_text().replace("https://fonts.impossibleos.co/", "https://type.impossibleos.co/"))
        second = website.Site(self.root, FONTS, MADE_OF)
        files = second.build()
        self.assertNotEqual(first.batch, second.batch)
        for page in ("index.html", "404.html", "icons/Save/index.html"):
            self.assertIn('href="https://type.impossibleos.co/"', files[page].decode())
        workflow = (ROOT / ".github/workflows/pages.yml").read_text()
        self.assertRegex(workflow, r"paths: \[.*\bfamily\.json\b")


class Brand(Small):
    def test_the_colours_of_a_page_are_those_of_the_style(self):
        files = self.build()
        style = (ROOT / "site/style.css").read_text()
        for page, part, token in (("404.html", 'content="{}" media="(prefers-color-scheme:light)"', "bg"), ("index.html", 'id="colour" type="color" value="{}"', "ink"), ("index.html", 'id="accent" type="color" value="{}"', "acc")):
            self.assertIn(part.format(re.search(rf"--{token}:(#[0-9a-f]+)", style)[1]), files[page].decode())
        for name in ("page.html", "browser.html"):
            self.assertNotRegex((ROOT / "site" / name).read_text(), "#[0-9a-f]{6}")

    def test_every_page_carries_the_icon_and_the_card(self):
        files = self.build()
        for path in ("index.html", "icons/Save/index.html", "icons/index.html", "404.html"):
            page = files[path].decode()
            for part in ('<link rel="icon" href="/icon.svg"', '<link rel="apple-touch-icon" href="/icon-256.png">', f'content="{website.HOME}/social-preview.png"', '<img src="/icon-small.svg"'):
                self.assertIn(part, page, path)
        for name in ("icon.ico", "icon.svg", "icon-small.svg", "icon-256.png", "social-preview.png"):
            self.assertEqual((ROOT / "identity" / name).read_bytes(), files[name])


class Drawings(unittest.TestCase):
    def test_every_drawing_is_that_of_the_copy(self):
        site = website.Site(ROOT, FONTS, MADE_OF)
        site.data()
        table = json.loads(site.files["data/symbols.json"])["symbols"]
        seen = 0
        for style in website.STYLES:
            for size in (16, 20):
                drawings = json.loads(site.files[f"data/{style}-{size}.json"])["drawings"]
                self.assertEqual(len(site.symbols), len(drawings))
                for s, row, drawing in zip(site.symbols, table, drawings):
                    self.assertEqual(s["name"], row[0])
                    self.assertEqual(style in s["styles"], drawing is not None)
                    if drawing is None:
                        continue
                    first = (ROOT / "symbols" / file_of(s["name"], style, size, True)).exists()
                    source = (ROOT / "symbols" / file_of(s["name"], style, size, first)).read_text().rstrip()
                    self.assertEqual(source, f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">{drawing}</svg>')
                    seen += 1
        self.assertEqual(sum(2 * len(s["styles"]) for s in site.symbols), seen)


class Writing(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.out = Path(place.name) / "out"
        self.old = {"index.html": b"old", "data/symbols.json": b"{}", "gone.html": b"x"}
        self.new = {"index.html": b"new", "data/symbols.json": b"{}", "a/b.html": b"y"}

    def there(self):
        return {str(p.relative_to(self.out)): p.read_bytes() for p in self.out.rglob("*") if p.is_file()}

    def test_a_new_site_takes_the_place_of_the_old(self):
        website.write(self.old, self.out)
        with mock.patch.object(website, "exchange", side_effect=KeyboardInterrupt), mock.patch.object(website, "discard"), self.assertRaises(KeyboardInterrupt):
            website.write(self.new, self.out)       # killed: nothing is tidied up
        self.assertTrue((self.out.with_name("out.new") / "site/index.html").exists())
        website.write(self.new, self.out)
        self.assertEqual(self.new, self.there())
        self.assertEqual(["out"], [p.name for p in self.out.parent.iterdir()])

    def test_a_full_disk_leaves_the_old_site(self):
        website.write(self.old, self.out)
        real, left = Path.write_bytes, [2]

        def full(path, data):
            left[0] -= 1
            if left[0] < 0:
                raise OSError(28, "No space left on device")
            return real(path, data)
        with mock.patch.object(Path, "write_bytes", full), self.assertRaisesRegex(Refused, "No space left"):
            website.write(self.new, self.out)
        self.assertEqual(self.old, self.there())
        website.write(self.new, self.out)
        self.assertEqual(self.new, self.there())

    def test_a_folder_with_something_else_is_left_alone(self):
        self.out.mkdir()
        (self.out / "letter.txt").write_text("mine")
        with self.assertRaisesRegex(Refused, "something else"):
            website.write(self.new, self.out)
        self.assertEqual({"letter.txt": b"mine"}, self.there())

    def test_a_folder_beside_it_with_something_else_is_left_alone(self):
        beside = self.out.with_name("out.new")
        beside.mkdir()
        (beside / "letter.txt").write_text("mine")
        with self.assertRaisesRegex(Refused, "something else"):
            website.write(self.new, self.out)
        self.assertEqual("mine", (beside / "letter.txt").read_text())
        self.assertFalse(self.out.exists())


def ttf(*codes):
    """A font with a glyph for each code point and no more tables than it needs."""
    groups = b"".join(struct.pack(">3I", c, c, n + 1) for n, c in enumerate(sorted(codes)))
    tables = {b"cmap": struct.pack(">HHHHI", 0, 1, 3, 10, 12) + struct.pack(">HHIII", 12, 0, 16 + len(groups), 0, len(codes)) + groups,
              b"glyf": bytes(4), b"head": bytes(54), b"hhea": bytes(36), b"hmtx": bytes(4), b"maxp": struct.pack(">IH", 0x10000, len(codes) + 1)}
    at, listed, body = 12 + 16 * len(tables), b"", b""
    for name, table in tables.items():
        padded = table + bytes(-len(table) % 4)
        listed += struct.pack(">4s3I", name, sum(struct.unpack(f">{len(padded) // 4}I", padded)) & 0xFFFFFFFF, at + len(body), len(table))
        body += padded
    return struct.pack(">4sHHHH", b"\0\1\0\0", len(tables), 0, 0, 0) + listed + body


class Font(unittest.TestCase):
    def archive(self, listed, **files):
        data = io.BytesIO()
        codes = [int(c, 16) for c in listed if re.fullmatch("[0-9A-F]{4}", c)]
        with zipfile.ZipFile(data, "w") as out:
            for name, content in {font.MAP: json.dumps(listed), font.FONT: ttf(*codes), **files}.items():
                if content is not None:
                    out.writestr(name, content)
        return data.getvalue()

    def test_a_good_release(self):
        data = self.archive({"E74E": {"segoe": "Save", "mdl2": "Save", "how": "SDK", "source": "Save"}, "E700": {"segoe": "A", "mdl2": "B", "how": "whole", "source": "A20"}})
        self.assertEqual({"release": "v1", "codes": {"E700": ["A", "B"], "E74E": ["Save"]}, "from": {"E74E": "Save"}}, font.read("v1", digest(data), data))

    def test_what_the_font_shows_for_a_symbol(self):
        fonts = {"codes": dict.fromkeys(("E001", "E002", "E003", "E004"), []), "from": {"E001": "Save", "E002": "Copy"}, "drawings": {"Save": "new", "Copy": "c"}}
        for codes, own, right in ((["E001"], "new", ("E001", "same")), (["E001"], "old", ("E001", "older")), (["E002"], "new", ("E002", "other")), (["E003"], "new", ("E003", "other")),
                                  (["E009"], "new", (None, "")), ([], "new", (None, "")), (["E009", "E003", "E002", "E001"], "new", ("E001", "same")), (["E003", "E001"], "old", ("E001", "older"))):
            with self.subTest(codes=codes, own=own):
                self.assertEqual(right, font.state("Save", codes, fonts, own))

    def test_the_list_of_drawings_is_whole_or_refused(self):
        one = {"path": "Save.20.svg", "sha": "a" * 40}
        self.assertEqual({"Save": "a" * 40}, font.drawings("v1", lambda path: {"truncated": False, "tree": [one, {"path": "x.txt", "sha": "b" * 40}]}))
        for answer in ({"truncated": True, "tree": [one]}, {"truncated": False, "tree": []}, {}, [], {"truncated": False, "tree": [{"path": "Save.20.svg"}]}):
            with self.subTest(answer), self.assertRaisesRegex(Refused, "not listed whole"):
                font.drawings("v1", lambda path: answer)

    def test_a_drawing_the_release_does_not_have_is_refused(self):
        data = self.archive({"E74E": {"how": "SDK", "source": "Save"}})
        with mock.patch.multiple(font, latest=lambda: ("v1", digest(data)), download=lambda _: data, drawings=lambda _: {"Copy": "c"}), self.assertRaisesRegex(Refused, "does not have: Save"):
            font.coverage()

    def test_a_damaged_release_is_refused_by_name(self):
        good = self.archive({"E74E": {}})
        for reason, data, sha in (("another digest", good, digest(b"")), ("not the Iodine font", b"no archive", None),
                                  ("not the Iodine font", self.archive({"E74E": {}}, **{font.FONT: None}), None),
                                  ("damaged", self.archive({"E74E": {}}, **{font.FONT: ""}), None),
                                  ("damaged", self.archive({"E74E": {}}, **{font.FONT: b"x"}), None),
                                  ("damaged", self.archive({"E74E": {}}, **{font.FONT: ttf(0xE74E)[:-6]}), None),
                                  ("damaged", self.archive({"E74E": {}}, **{font.FONT: ttf(0xE74E).replace(b"\xe7\x4e", b"\xe7\x4f")}), None),
                                  ("does not have: E74E", self.archive({"E74E": {}}, **{font.FONT: ttf(0xE74F)}), None),
                                  ("no code point", self.archive({}), None), ("no code point", self.archive([]), None),
                                  ("wrong entry", self.archive({"zz": {}}), None), ("wrong entry", self.archive({"E74E": 1}), None)):
            with self.subTest(reason), self.assertRaisesRegex(Refused, f"v1.*{reason}|{reason}"):
                font.read("v1", sha or digest(data), data)

    def test_a_release_without_the_font_is_refused(self):
        sha = "sha256:" + "0" * 64
        self.assertEqual(("v1", "0" * 64), font.latest(lambda path: {"tag_name": "v1", "assets": [{"name": "x.zip", "digest": sha}, {"name": font.ASSET, "digest": sha}]}))
        for answer in ({}, {"tag_name": "v1", "assets": []}, {"tag_name": "v1", "assets": [{"name": font.ASSET, "digest": None}]}, {"tag_name": "../x", "assets": [{"name": font.ASSET, "digest": sha}]}, []):
            with self.subTest(answer), self.assertRaisesRegex(Refused, "no iodine.zip"):
                font.latest(lambda path: answer)


if __name__ == "__main__":
    unittest.main()
