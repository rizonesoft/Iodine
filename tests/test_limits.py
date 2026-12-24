"""The limits of speed and resources: which there are, that each can be passed, and that a slower website is found out."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_website import FONTS, MADE_OF, ROOT, Small
import website

NAMES = {
    "first symbols", "first symbols on a phone", "a key", "a key on a phone", "a step of scrolling",
    "bytes to the first symbols", "requests to the first symbols", "bytes of the browser", "requests of the browser", "bytes of a symbol's page", "requests of a symbol's page",
    "memory kept by 1,000 searches", "memory kept by 200 opened symbols", "memory kept by 100 exports",
    "a ZIP of all symbols", "most memory for a ZIP of all symbols", "a build", "most memory of a build", "size of the website for each symbol", "files of the website for each symbol",
}
LIMITS = json.loads((ROOT / "tools/limits.json").read_text())


def table(limits, measured):
    """(lines, wrong) of tools/browser/table.mjs, or what it refuses."""
    code = f"import {{limits, compare}} from {json.dumps((ROOT / 'tools/browser/table.mjs').as_uri())}; let all = ''; for await (const part of process.stdin) all += part; const [l, m] = JSON.parse(all); const {{lines, wrong}} = compare(limits(JSON.stringify(l)), new Map(m)); console.log(JSON.stringify([lines, wrong]));"
    done = subprocess.run(["node", "--input-type=module", "-e", code], input=json.dumps([limits, list(measured.items())]), capture_output=True, text=True, timeout=30)
    return json.loads(done.stdout) if done.returncode == 0 else re.search(r"Error: (.*)", done.stderr)[1]


class Table(unittest.TestCase):
    def test_no_limit_and_no_measurement_goes_missing(self):
        """By name, so that taking one out of the file and out of the tool together is found too."""
        self.assertEqual(NAMES, {row["name"] for row in LIMITS})
        code = (ROOT / "tools/browser/limits.mjs").read_text()
        for name in NAMES:
            stem = re.sub(r" on a phone$|^(bytes|requests) ", "", name)
            self.assertIn(stem, code)
        for name in ("everySymbolInTheGrid", "search"):
            self.assertIn(f"async {name}(", (ROOT / "tools/browser/check.mjs").read_text())

    def test_the_promises_that_stood_before_are_never_widened(self):
        self.assertEqual({"first symbols": 1000, "a key": 50, "a step of scrolling": 50}, {row["name"]: row["limit"] for row in LIMITS if row["name"] in ("first symbols", "a key", "a step of scrolling")})

    def test_each_limit_is_passed_by_its_own_name(self):
        right = {row["name"]: row["limit"] for row in LIMITS}
        lines, wrong = table(LIMITS, right)
        self.assertEqual((len(NAMES), []), (len(lines), wrong))
        for row in LIMITS:
            _, wrong = table(LIMITS, {**right, row["name"]: row["limit"] * 1.01})
            self.assertEqual([row["name"]], [w.split(":")[0] for w in wrong])
            left = {n: v for n, v in right.items() if n != row["name"]}
            self.assertEqual([f"{row['name']}: was not measured"], table(LIMITS, left)[1])
        self.assertEqual(["something: has no limit"], table(LIMITS, {**right, "something": 1})[1])
        self.assertEqual(["a key: null is no measurement"], table(LIMITS, {**right, "a key": None})[1])

    def test_a_report_without_a_value_and_a_part_nobody_has_are_refused(self):
        with tempfile.TemporaryDirectory() as place:
            place = Path(place)
            (place / "site/data").mkdir(parents=True)
            (place / "site/data/symbols.json").write_text('{"batch":"b"}')
            whole = {"batch": "b", "files": 1, "bytes": 13, "ms": 5, "memory": 5}
            for report, part, words in (({**whole, "memory": None}, "keys", "lacks a measurement"), ({**whole, "ms": 0}, "keys", "lacks a measurement"), ({**whole, "files": 2}, "keys", "another build"), (whole, "constructor", "no part is called")):
                (place / "report.json").write_text(json.dumps(report))
                done = subprocess.run(["node", ROOT / "tools/browser/limits.mjs", place / "site", ROOT / "symbols", "--build", place / "report.json", part], capture_output=True, text=True, timeout=60)
                self.assertNotEqual(0, done.returncode)
                self.assertIn(words, done.stderr)

    def test_a_wrong_file_of_limits_is_refused(self):
        for change in ({"limit": 0}, {"limit": "50"}, {"unit": ""}, {"why": " "}, {"name": LIMITS[1]["name"]}):
            self.assertRegex(table([{**LIMITS[0], **change}, *LIMITS[1:]], {}), "limits.json")

    def test_they_run_alone_and_before_the_publication(self):
        text = (ROOT / ".github/workflows/pages.yml").read_text()
        build, deploy = text.split("\n  deploy:\n")
        steps = [build.index(part) for part in ("--measure measured.json", "check.mjs _site symbols", "limits.mjs _site symbols --build measured.json", "upload-pages-artifact")]
        self.assertEqual(sorted(steps), steps)
        self.assertNotIn("continue-on-error", text)
        self.assertNotIn("|| true", build)
        self.assertRegex(deploy, r"^    needs: build\n")


class Build(Small):
    def test_the_report_is_of_this_build(self):
        files = self.build()
        batch = json.loads(files["data/symbols.json"])["batch"]
        said = website.measured(files, batch, 0)
        self.assertEqual((batch, len(files), sum(map(len, files.values()))), (said["batch"], said["files"], said["bytes"]))
        self.assertGreater(said["memory"], 10 << 20)
        double = website.measured({**files, **{"twice/" + n: d for n, d in files.items()}}, batch, 0)
        self.assertEqual(said["bytes"] * 2, double["bytes"])


def measure(site, report, *part):
    """(exit code, what it says) of the measurements, whose browser never outlives them."""
    done = subprocess.Popen(["node", str(ROOT / "tools/browser/limits.mjs"), str(site), str(ROOT / "symbols"), "--build", str(report), *part], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        said, _ = done.communicate(timeout=400)
    finally:
        if done.poll() is None:
            os.killpg(done.pid, 9)
    return done.returncode, said


class Slower(unittest.TestCase):
    """The whole website with a fault for each kind of measurement, in a real browser."""
    def test_a_slower_website_is_found_out_by_name(self):
        place = Path(tempfile.mkdtemp(prefix="iodine-"))
        self.addCleanup(shutil.rmtree, place, True)
        site = website.Site(ROOT, FONTS, MADE_OF)
        files = site.build()

        def add(path, text, before=b""):
            self.assertTrue(before in files[path])
            files[path] = files[path].replace(before, text.encode() + before, 1) if before else files[path] + text.encode()
        noise = os.urandom(150000).hex()
        add("index.html", f"<!--{noise}--><script>for (let n = 0; n < 12; n++) new Image().src = '/large.png?' + n; {{ const until = performance.now() + 1200; while (performance.now() < until); }}</script>", b"<main")
        add("icons/Save/index.html", f"<!--{noise}--><img alt=\"\" src=\"/large.png\">", b"</body>") if b"</body>" in files["icons/Save/index.html"] else add("icons/Save/index.html", f"<!--{noise}--><img alt=\"\" src=\"/large.png\">")
        files["large.png"] = os.urandom(300000)
        add("app.js", """
{ const slow = ms => { const until = performance.now() + ms; while (performance.now() < until); }, kept = window.kept = [], keep = () => kept.push(Array.from({length: 3000}, Math.random));
  /* The number is right at once, and the drawings come later: only for keys. */
  let typed = false; document.head.append(Object.assign(document.createElement('style'), {textContent: '.late svg{visibility:hidden}'}));
  addEventListener('keydown', () => { typed = true; }, true); addEventListener('keyup', () => { typed = false; }, true);
  if (document.querySelector('#count')) new MutationObserver(() => { if (typed) { const grid = document.querySelector('#grid'); grid.classList.add('late'); setTimeout(() => grid.classList.remove('late'), 250); } }).observe(document.querySelector('#count'), {childList: true});
  addEventListener('scroll', () => slow(80));
  document.addEventListener('input', e => { if (e.target.id === 'q') keep(); }, true);
  document.addEventListener('click', e => { if (e.target.closest?.('.cell, .take button')) for (let n = 0; n < 9; n++) keep(); }, true);
  addEventListener('load', () => { for (let n = 0; n < 12; n++) new Image().src = '/large.png?' + n; }); }
""")
        text = files["export.js"].decode()
        self.assertIn("export const pack = (all, commit, licence) => {", text)
        files["export.js"] = text.replace("export const pack = (all, commit, licence) => {", "export const pack = (all, commit, licence) => {\n  globalThis.held = new Uint8Array(6e8).fill(1); { const until = performance.now() + 9000; while (performance.now() < until); }").encode()
        files |= {"twice/" + name: data for name, data in files.items()}
        batch = json.loads(files["data/symbols.json"])["batch"]
        website.write(files, place / "site")
        report = website.measured(files, batch, 0)
        (place / "report.json").write_text(json.dumps({**report, "ms": 10 ** 9, "memory": 10 ** 12}))

        code, said = measure(place / "site", place / "report.json")
        over = {line[5:].split(":")[0] for line in said.splitlines() if line.startswith("OVER ")}
        self.assertEqual((1, NAMES), (code, over), said[-4000:])
        (place / "old.json").write_text(json.dumps({**report, "batch": "0" * 12}))
        code, said = measure(place / "site", place / "old.json")
        self.assertEqual(1, code)
        self.assertIn("tells of another build", said)

    def test_one_request_a_file_on_its_way_and_drawings_that_come_late_each_count(self):
        place = Path(tempfile.mkdtemp(prefix="iodine-"))
        self.addCleanup(shutil.rmtree, place, True)
        files = website.Site(ROOT, FONTS, MADE_OF).build()
        files["large.bin"] = os.urandom(1 << 20)
        website.write(files, place / "site")
        batch = json.loads(files["data/symbols.json"])["batch"]

        def weigh(first="", page=""):
            """{name: (measured, limit)} with something added to the first page and to one symbol's page."""
            now = dict(files)
            for path, text in (("index.html", first), ("icons/Save/index.html", page)):
                self.assertIn(b"<main", now[path])
                now[path] = now[path].replace(b"<main", text.encode() + b"<main", 1)
                (place / "site" / path).write_bytes(now[path])
            (place / "report.json").write_text(json.dumps(website.measured(now, batch, 0) | {"ms": 5}))
            code, said = measure(place / "site", place / "report.json", "weight")
            lines = re.findall(r"^(ok  |OVER) (.+): ([\d.]+) of ([\d.]+) ", said, re.M)
            told = {n: (float(v), float(most)) for _, n, v, most in lines}
            verdicts.update({n: (word.strip(), code) for word, n, _, _ in lines})
            self.assertIn("requests of a symbol's page", told, said[-3000:])
            return told

        def ask(n, path="/robots.txt"):
            return "<script>" + "".join(f"fetch('{path}?{k}');" for k in range(n)) + "</script>"
        verdicts = {}
        plain, kinds = weigh(), ("requests to the first symbols", "requests of the browser", "requests of a symbol's page")
        for more in (1, max(int(plain[k][1] - plain[k][0]) for k in kinds) + 1):        # over each limit
            with self.subTest(more=more):
                told = weigh(ask(more), ask(more))
                self.assertEqual({k: plain[k][0] + more for k in kinds}, {k: told[k][0] for k in kinds})
                for k in kinds:         # one over its limit is named and stops the publication, one at its limit does not
                    over = plain[k][0] + more > plain[k][1]
                    self.assertEqual("OVER" if over else "ok", verdicts[k][0], k)
        # The verdict of the whole run at each boundary: one limit is the very number that is measured, or one below it, and nothing else can be passed.
        weigh()
        for kind in kinds:
            for less, end, named in ((0, 0, set()), (1, 1, {kind})):
                with self.subTest(kind=kind, limit=plain[kind][0] - less):
                    (place / "limits.json").write_text(json.dumps([{**row, "limit": plain[kind][0] - less if row["name"] == kind else 10 ** 12} for row in LIMITS]))
                    code, said = measure(place / "site", place / "report.json", "weight", place / "limits.json")
                    self.assertEqual((end, named), (code, set(re.findall(r"^OVER (.+?):", said, re.M))), said[-3000:])
        told = weigh(ask(1, "/large.bin"))          # 5 seconds on this line, so the first symbols are there long before
        # What the page asks for right after its first symbols is counted or not, as busy as the machine is. The file is far larger than all of that.
        later = plain["bytes of the browser"][0] - plain["bytes to the first symbols"][0]
        # It grows with the symbols, inside the browser's own limit. Below half of the file it is still plain which of the two was counted.
        self.assertLess(later, 1024 / 2)
        self.assertAlmostEqual(1024, told["bytes to the first symbols"][0] - plain["bytes to the first symbols"][0], delta=later + 2)
        told = weigh("<style>#grid{opacity:0}</style><script>setTimeout(() => document.head.append(Object.assign(document.createElement('style'), {textContent: '#grid{opacity:1!important}'})), 3000)</script>")
        self.assertGreater(min(told["first symbols"][0], told["first symbols on a phone"][0]), 2500)
        for hide in ("transform:scale(0)", "filter:blur(3px)"):       # nobody listed these: what is painted decides
            late = weigh(f"<style id=late>#grid svg{{{hide}}}</style><script>setTimeout(() => document.querySelector('#late').remove(), 2500)</script>")
            self.assertGreater(late["first symbols"][0], 2400, hide)
        first = json.loads((ROOT / "symbols/index.json").read_text())[0]["name"].encode()
        right = b'aria-label="' + first + b'"'
        self.assertEqual(1, files["index.html"].count(right))
        files["index.html"] = files["index.html"].replace(right, b'aria-label="Wrong"')         # the page comes with the wrong symbol, and its code puts that right
        self.assertGreater(weigh()["first symbols"][0], plain["first symbols"][0] + 300)
        files["index.html"] = files["index.html"].replace(b'aria-label="Wrong"', right)
        cell = re.search(rb'(<a class="cell[^>]*><svg[^>]*>)(.*?)(</svg>)', files["index.html"], re.S)
        page = files["index.html"]
        files["index.html"] = page.replace(cell[0], cell[1] + b'<path d="M2 2L18 18" stroke="currentColor"/>' + cell[3], 1)     # the right name on another drawing
        self.assertGreater(weigh()["first symbols"][0], plain["first symbols"][0] + 300)

    def test_any_change_of_a_drawing_is_another_drawing(self):
        """The sign itself, on the drawings of the SDK: each part of one that is changed or lost, and neither the names of masks nor the way to write an element."""
        code = (ROOT / "tools/browser/limits.mjs").read_text()
        sign = re.search(r"^const sign = .*?^};$", code, re.M | re.S)[0]
        inner = lambda name: re.sub(r"^<svg[^>]*>|</svg>\n$", "", (ROOT / f"symbols/regular/{name}.20.svg").read_text())
        people, save = inner("People"), inner("Save")
        self.assertRegex(people, r'mask="url\(#')
        masks = re.findall(r'id="([^"]+)"', people)
        same = [people, re.sub(r'(id="|url\(#)', r"\1s7-", people), re.sub(r"<(path|rect)([^>]*)/>", r"<\1\2></\1>", people)]
        other = [save, re.sub(r'\smask="[^"]*"', "", people), re.sub(r'\smask="[^"]*"', "", people, count=1), people.replace(f"url(#{masks[0]})", "url(#nowhere)", 1), *[people.replace(part, "", 1) for part in re.findall(r'\s[\w-]+="[^"]*"|<(?:path|rect)[^>]*>', people)],
                 re.sub("L", "l", save, count=1)]
        said = subprocess.run(["node", "--input-type=module", "-e", sign + " let all = ''; for await (const part of process.stdin) all += part; console.log(JSON.stringify(JSON.parse(all).map(sign)));"], input=json.dumps(same + other), capture_output=True, text=True, timeout=30, check=True)
        signs = json.loads(said.stdout)
        self.assertEqual({signs[0]}, set(signs[:len(same)]))
        self.assertNotIn(signs[0], [s for s, o in zip(signs[len(same):], other) if o != people])
        self.assertGreater(len(other), 12)


if __name__ == "__main__":
    unittest.main()
