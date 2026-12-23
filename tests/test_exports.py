"""What the site gives, taken with its own buttons and read back by other programs."""
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import website
from sync import file_of
from test_website import FONTS, MADE_OF

C = {"Save": "IM_ICON_SAVE", "Back": "IM_ICON_BACK", "DocumentDatabase": "IM_ICON_DOCUMENT_DATABASE", "TooltipQuoteOff": "IM_ICON_TOOLTIP_QUOTE_OFF"}
ICON = [16, 20, 24, 32, 40, 48, 64, 256]


def png(data):
    """Size and pixels of a PNG, read here: 8 bits a channel, with or without alpha."""
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    at, packed = 8, b""
    while at < len(data):
        length, kind = struct.unpack_from(">I4s", data, at)
        part = data[at + 8:at + 8 + length]
        assert zlib.crc32(kind + part) == struct.unpack_from(">I", data, at + 8 + length)[0]
        if kind == b"IHDR":
            width, height, depth, colour, *rest = struct.unpack(">IIBBBBB", part)
            assert depth == 8 and colour in (2, 6) and rest == [0, 0, 0]
        packed += part if kind == b"IDAT" else b""
        at += length + 12
    raw, n = zlib.decompress(packed), 4 if colour == 6 else 3
    line, last, out = width * n, bytearray(width * n), bytearray()
    for y in range(height):
        how, row = raw[y * (line + 1)], bytearray(raw[y * (line + 1) + 1:(y + 1) * (line + 1)])
        for x in range(line):
            a, b, c = row[x - n] if x >= n else 0, last[x], last[x - n] if x >= n else 0
            p = a + b - c
            row[x] = (row[x] + (0, a, b, (a + b) // 2, min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2])[how]) & 255
        last = row
        out += row if n == 4 else b"".join(bytes(row[x:x + 3]) + b"\xff" for x in range(0, line, 3))
    return width, height, bytes(out)


def off(a, b):
    """The most two pictures differ, as seen: a colour under nothing does not count."""
    assert len(a) == len(b)
    most = 0
    for i in range(0, len(a), 4):
        if a[i:i + 4] != b[i:i + 4]:
            most = max(most, abs(a[i + 3] - b[i + 3]), *(abs(a[i + k] * a[i + 3] - b[i + k] * b[i + 3]) / 255 for k in range(3)))
    return most


class Taken(unittest.TestCase):
    """One run of the browser serves all tests; EXPORTS_OUT keeps what it took."""
    @classmethod
    def setUpClass(cls):
        place = tempfile.TemporaryDirectory()
        cls.addClassCleanup(place.cleanup)
        cls.site, cls.out = Path(place.name) / "site", Path(os.environ.get("EXPORTS_OUT") or Path(place.name) / "out").absolute()
        whole = website.Site(ROOT, FONTS, MADE_OF)
        for s in whole.symbols:             # a batch from before the SDK named its symbols in C still proves the code
            if s["name"] in C:
                s.setdefault("c", C[s["name"]])
        website.write(whole.build(), cls.site)
        done = subprocess.run(["node", ROOT / "tools/browser/exports.mjs", cls.site, ROOT / "symbols", cls.out], capture_output=True, text=True, timeout=400)
        if done.returncode:
            raise AssertionError(done.stdout[-1500:] + done.stderr[-3000:])
        cls.made = json.loads((cls.out / "made.json").read_text())

    def of(self, *kinds):
        found = [m for m in self.made if m["kind"] in kinds]
        self.assertTrue(found)
        return found

    def test_png(self):
        sizes = set()
        for m in self.of("png"):
            with self.subTest(m["file"], back=m["back"]):
                width, height, pixels = png((self.out / m["file"]).read_bytes())
                self.assertEqual((m["size"],) * 2, (width, height))
                self.assertLessEqual(off(pixels, (self.out / m["pixels"]).read_bytes()), 3)
                self.assertTrue(any(pixels[3::4]))
                if m["back"]:
                    self.assertEqual({255}, set(pixels[3::4]))
                sizes.add(m["size"])
        self.assertEqual({16, 20, 24, 32, 40, 48, 60, 64, 80, 96, 128, 256, 512}, sizes)

    def test_icon(self):
        for m in self.of("ico"):
            data = (self.out / m["file"]).read_bytes()
            self.assertEqual((0, 1, len(ICON)), struct.unpack_from("<HHH", data))
            end = 6 + 16 * len(ICON)
            for n, size in enumerate(ICON):
                width, height, _, _, planes, bits, length, at = struct.unpack_from("<BBBBHHII", data, 6 + 16 * n)
                self.assertEqual((size % 256, size % 256, 1, 32, end), (width, height, planes, bits, at))
                frame, end = data[at:at + length], at + length
                wanted = self.out / f"pixels/{m['name']}-{m['style']}-{size}.rgba"
                if size == 256:
                    pixels = png(frame)[2]
                else:
                    self.assertEqual((40, size, size * 2, 1, 32, 0), struct.unpack_from("<IiiHHI", frame))
                    line = (size + 31) // 32 * 4
                    self.assertEqual(40 + size * size * 4 + size * line, length)
                    rows = [frame[40 + y * size * 4:40 + (y + 1) * size * 4] for y in reversed(range(size))]
                    pixels = b"".join(bytes((r[x + 2], r[x + 1], r[x], r[x + 3])) for r in rows for x in range(0, size * 4, 4))
                    mask = frame[40 + size * size * 4:]
                    clear = [mask[(size - 1 - y) * line + x // 8] >> (7 - x % 8) & 1 for y in range(size) for x in range(size)]
                    self.assertEqual([int(a == 0) for a in pixels[3::4]], clear)
                if wanted.exists():
                    self.assertLessEqual(off(pixels, wanted.read_bytes()), 3, f"{m['file']}, {size}")
            self.assertEqual(len(data), end)

    def test_zip_and_list_hold_the_choice(self):
        rows = {s["name"]: s for s in json.loads((ROOT / "symbols/index.json").read_text())}
        commit = json.loads((ROOT / "symbols/sync.json").read_text())["commit"]
        def drawing(name, style, size):
            first = (ROOT / "symbols" / file_of(name, "regular", 16, True)).exists()
            return (ROOT / "symbols" / file_of(name, style, size, first)).read_bytes()
        (packed,), (listed,) = self.of("zip"), self.of("json")
        styles = {n: "regular" if n in packed["plain"] else "filled" for n in packed["names"]}
        with zipfile.ZipFile(self.out / packed["file"]) as files:
            self.assertIsNone(files.testzip())
            self.assertEqual({"LICENSE.txt", "symbols.json", *(file_of(n, s, size, True) for n, s in styles.items() for size in (16, 20))}, set(files.namelist()))
            self.assertEqual((ROOT / "LICENSE").read_bytes(), files.read("LICENSE.txt"))
            for name, style in styles.items():
                for size in (16, 20):
                    self.assertEqual(drawing(name, style, size), files.read(file_of(name, style, size, True)))
            about = json.loads(files.read("symbols.json"))
        data = json.loads((self.out / listed["file"]).read_text())
        for found in (about, data):
            self.assertEqual(commit, found["commit"])
            self.assertEqual(styles, {s["name"]: s["style"] for s in found["symbols"]})
            for s in found["symbols"]:
                self.assertEqual((rows[s["name"]]["meaning"], rows[s["name"]]["role"]), (s["meaning"], s["role"]))
        for s in data["symbols"]:
            self.assertEqual({str(n): drawing(s["name"], s["style"], n).decode() for n in (16, 20)}, s["drawings"])

    def test_c_is_what_the_sdk_draws(self):
        """Compiled with the SDK's own renderer at the recorded commit, and compared with a call written here."""
        code = self.of("c")
        self.assertEqual(5, len(code))
        source = sdk(self.out)
        parts = [source / f"ui/{n}.c" for n in ("icon", "icon_data", "icon_more_data", "path", "draw", "transform", "layer", "theme", "gradient", "clip")]
        flags = ["clang", "-std=c23", "-Wall", "-Werror=implicit-function-declaration", "-ffunction-sections", "-fdata-sections", f"-I{source / 'ui'}"]
        for m in code:
            with self.subTest(m["file"]):
                text = (self.out / m["file"]).read_text()
                call, ident = re.search(r"bool (draw_\w+)\(", text)[1], C[m["name"]]
                argb = lambda colour: "0xFF" + colour[1:]
                main = self.out / "main.c"
                main.write_text(MAIN % {"file": m["file"], "call": call, "id": ident, "style": m["style"].upper(), "rtl": "true" if m.get("rtl") else "false",
                                        "colour": argb(m.get("colour", "#000000")), "accent": argb(m.get("accent", "#0078d4"))})
                subprocess.run([*flags, "-Wl,--gc-sections", main, *parts, "-o", self.out / "main"], check=True, timeout=120)
                self.assertEqual("same", subprocess.run([self.out / "main"], capture_output=True, text=True, timeout=20).stdout)


MAIN = """#include "%(file)s"
#include "icon_more_data.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void *take(void *c, size_t n) { (void)c; return malloc(n); }
static void *more(void *c, void *p, size_t o, size_t n) { (void)c; (void)o; return realloc(p, n); }
static void give(void *c, void *p, size_t n) { (void)c; (void)n; free(p); }
static uint32_t mine[24 * 24], theirs[24 * 24], blank[24 * 24];
int main(void)
{
    im_allocator alloc = { take, more, give, nullptr };
    im_surface a = { .pixels = mine, .width = 24, .height = 24, .stride = 24, .scale = IM_ONE }, b = a;
    b.pixels = theirs;
    for (int i = 0; i < 24 * 24; i++) mine[i] = theirs[i] = blank[i] = 0xFFFFFF;
    bool ok = %(call)s(&a, alloc, 2 * IM_ONE, 3 * IM_ONE);
    im_icon_add_more();
    ok &= im_icon_draw_grid(&b, alloc, %(id)s, IM_ICON_%(style)s, IM_ICON_GRID_20,
                            (im_rect){ 2 * IM_ONE, 3 * IM_ONE, 22 * IM_ONE, 23 * IM_ONE }, %(colour)s, %(accent)s, %(rtl)s);
    fputs(!ok ? "failed" : !memcmp(mine, blank, sizeof mine) ? "nothing" : memcmp(mine, theirs, sizeof mine) ? "other" : "same", stdout);
}
"""


def sdk(place):
    """The SDK's renderer at the commit the copy was made from; only `ui/` of it."""
    commit = json.loads((ROOT / "symbols/sync.json").read_text())["commit"]
    kept = ROOT / "build/sdk" / commit
    if not (kept / "ui/icon.c").exists():       # a commit never changes, so what was fetched stays right
        with tempfile.TemporaryDirectory() as new:
            git = lambda *words: subprocess.run(["git", "-C", new, *words], check=True, timeout=300)
            git("init", "-q")
            git("fetch", "-q", "--depth", "1", "--filter=blob:none", f"https://github.com/{website.SDK}", commit)
            git("sparse-checkout", "set", "--no-cone", "/ui/")
            git("checkout", "-q", "FETCH_HEAD")
            kept.mkdir(parents=True, exist_ok=True)
            shutil.copytree(Path(new) / "ui", kept / "ui", dirs_exist_ok=True)
    return kept


class Whole(unittest.TestCase):
    def test_the_whole_set(self):
        site = website.Site(ROOT, FONTS, MADE_OF)
        first, licence = site.whole(b"licence"), b"licence"
        self.assertEqual(first, website.Site(ROOT, FONTS, MADE_OF).whole(licence))
        copy = {file_of(s["name"], style, size, True): (s["name"], style, size) for s in site.symbols for style in s["styles"] for size in (16, 20)}
        with zipfile.ZipFile(io.BytesIO(first)) as files:
            self.assertEqual({"LICENSE.txt", "symbols.json", *copy}, set(files.namelist()))
            about = json.loads(files.read("symbols.json"))
            for path, (name, style, size) in copy.items():
                there = ROOT / "symbols" / path
                self.assertEqual((there if there.exists() else ROOT / "symbols/more" / path).read_bytes(), files.read(path))
        self.assertEqual(site.commit, about["commit"])
        self.assertEqual(len(site.symbols), len(about["symbols"]))


if __name__ == "__main__":
    unittest.main()
