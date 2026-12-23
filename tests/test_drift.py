"""tools/drift.py: each kind of drift is planted, found by name, and repaired or told."""
import base64
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import textwrap
import threading
import time
import unittest
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from sdk import ROOT, Sdk, git, sync
from test_website import FONTS, Small
import drift
import family
import identity
import live
import readme
import website
from sync import Refused, Unreached, blob

COMMIT = "b" * 40
# Said here a second time, as the SDK's list has them: a wrong path in the tools is found.
ROWS = [{"kind": "copy", "owner": owner, "from": f"{there}/{source}", "consumer": "Iodine", "to": f"{here}/{to}"} for owner, there, here, files in (
    ("ImpossibleSDK", "icons", "symbols", [(n, n) for n in ("regular", "filled", "accent", "more/regular", "more/filled", "more/accent", "index.json", "manifest.json", "legacy-aliases.json")]),
    ("ImpossibleBrand", "identity/programs/iodine", "identity", [(n, n) for n in ("banner-dark.png", "banner-light.png", "social-preview.png", "icon.ico")]
     + [("png/icon-256.png", "icon-256.png"), ("png/icon-64.png", "icon-64.png"), ("icon/icon.svg", "icon.svg"), ("icon/icon-small.svg", "icon-small.svg")])) for source, to in files]
ROWS += [{"kind": "made", "owner": "Iodine", "from": "tools/readme.py", "consumer": "Iodine", "to": "README.md"},
         {"kind": "docs", "owner": "Iodine", "consumer": "Iodine", "to": "docs/use.md"},
         {"kind": "live", "owner": "Iodine", "consumer": "Iodine", "to": "https://iodine.impossibleos.co/", "record": True, "turns": 500}]
MEMBERS = [{"name": m["name"], "short": m["short"], "kind": "family", "site": m["address"], "repository": f"https://github.com/{m['repository']}"} for m in readme.family(ROOT)]
MEMBERS += [{"name": "Impossible Iodine", "short": "Iodine", "kind": "family", "site": "https://iodine.impossibleos.co/", "repository": "https://github.com/rizonesoft/Iodine"},
            {"name": "Sudoku", "short": "Sudoku", "kind": "program", "site": None, "repository": "https://github.com/rizonesoft/Sudoku"}]


def well(row):
    """The word tools/family.py has for a row that is as it should be."""
    return "not looked at" if row["kind"] == "live" else "in step"


class Brand:
    """Impossible Brand as GitHub's API tells of it."""
    def __init__(self):
        self.files = {there: (ROOT / "identity" / name).read_bytes() for name, there in identity.FILES.items()}
        self.commit = COMMIT

    def __call__(self, path):
        if path.startswith("commits?"):
            return [{"sha": self.commit}]
        if path.startswith("git/trees/"):
            return {"truncated": False, "tree": [{"path": p, "type": "blob", "sha": blob(d), "size": len(d)} for p, d in self.files.items()]}
        return {"content": base64.b64encode(next(d for d in self.files.values() if blob(d) == path.split("/")[-1])).decode()}


class Whole(unittest.TestCase):
    """This repository with three symbols, its origin, and all others it takes from."""
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix="iodine-"))
        self.addCleanup(shutil.rmtree, self.temp, True)
        self.sdk, self.brand = Sdk(self.temp / "sdk"), Brand()
        self.sdk.commit()
        home = self.temp / "first"
        (home / "build").mkdir(parents=True)
        for path in ("site", "docs/images", ".github", "design"):
            shutil.copytree(ROOT / path, home / path)
        (home / "tools").mkdir()
        shutil.copy(ROOT / "tools/identity.py", home / "tools")
        for path in ("family.json", "README.md", "LICENSE", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "docs/use.md", "docs/sources.json"):
            shutil.copy(ROOT / path, home / path)
        (home / ".gitignore").write_text("build/\n")
        (home / "identity").mkdir()
        shutil.copy(ROOT / "identity/README.md", home / "identity")
        git(home, "init", "-q", "-b", "main")
        self.keep(home)
        with contextlib.redirect_stdout(io.StringIO()):
            identity.take(home, COMMIT, self.brand)
            sync.sync(home, str(self.sdk.place), self.sdk.ask)
            readme.main([], home)
        self.picture(home)
        for guide in drift.sources(home):
            drift.read(home, guide)
        self.keep(home)
        self.origin = self.temp / "origin.git"
        git(self.temp, "clone", "-q", "--bare", str(home), str(self.origin))
        git(self.temp, "clone", "-q", str(self.origin), "home")
        self.home = self.temp / "home"
        (self.home / "build").mkdir()
        self.at = self.where(self.home)

    def picture(self, home):
        made = json.loads((home / "docs/images/made.json").read_text())
        made["from"] = readme.source(home)
        (home / "docs/images/made.json").write_text(json.dumps(made))

    def keep(self, home, words="kept"):
        git(home, "add", "-A")
        git(home, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", words)

    def where(self, root):
        at = drift.At(root)
        said = json.loads((ROOT / "family.json").read_text())["about"]
        at.sdk, at.url, at.brand = self.sdk.ask, str(self.sdk.place), self.brand
        at.fonts = lambda path: {"tag_name": "v9.9", "assets": [{"name": "iodine.zip", "digest": "sha256:" + "0" * 64}]}
        at.here = lambda path: dict(said)
        at.coverage = lambda: FONTS
        at.backlinks = lambda: [("Impossible OS", "website", "links here")]
        at.status = lambda address: 200
        at.kin = lambda: ([[row, well(row), ""] for row in ROWS], MEMBERS)
        return at

    def states(self, at=None):
        self.found = drift.look(at or self.at)
        if not self.at.built:                  # its two rows say so, which a test of its own holds
            for row in ("font", "website"):
                self.found[row] = [f for f in self.found[row] if "not looked at" not in f.what]
        return {name: drift.state(f) for name, f in self.found.items() if f}

    def said(self, name):
        return " | ".join(f.what for f in self.found[name])

    def push(self, at=None, **more):
        at, failed = at or self.at, {}
        at.found = drift.look(at)
        with contextlib.redirect_stdout(io.StringIO()):
            commit = sync.push(at.root, make=lambda tree: drift.repair(tree, at, failed, lambda _: None))
        git(at.root, "pull", "-q")
        return commit, failed


class Check(Whole):
    def test_everything_in_step_is_told_so_and_left_alone(self):
        self.assertEqual({}, self.states())
        self.assertEqual((None, {}), self.push())

    def test_each_planted_drift_is_found_by_name(self):
        home, about = self.home, json.loads((self.home / "family.json").read_text())["about"]

        def edit(path, change=lambda text: text + "\n"):
            return lambda: (home / path).write_text(change((home / path).read_text()))
        for row, state, name, plant in (
            ("symbols", "changed", "regular/Save.svg", edit("symbols/regular/Save.svg")),
            ("symbols", "changed", "regular/Save.svg", lambda: (home / "symbols/regular/Save.svg").unlink()),
            ("icon", "changed", "icon.svg", edit("identity/icon.svg")),
            ("letters", "changed", "inter.woff2", lambda: (home / "site/fonts/inter.woff2").write_bytes(b"x")),
            ("readme", "changed", "README.md, counts", edit("README.md", lambda t: t.replace("3 symbols", "4 symbols"))),
            ("readme", "changed", "README.md, family", edit("README.md", lambda t: t.replace("(https://fonts.", "(https://font."))),
            ("pictures", "changed", "docs/images", lambda: (home / "docs/images/site-dark.png").write_bytes(b"x")),
            ("pictures", "changed", "docs/images", edit("site/style.css")),
            ("about", "changed", "description", lambda: setattr(self.at, "here", lambda _: {**about, "description": "old"})),
            ("about", "changed", "topics", lambda: setattr(self.at, "here", lambda _: {**about, "topics": ["icons"]})),
            ("guides", "changed", "docs/use.md speaks of site/export.js", edit("site/export.js", lambda t: t.replace("[16, 20, 24,", "[16, 20, 28,", 1))),
            ("guides", "changed", "identity/README.md speaks of tools/identity.py?", edit("tools/identity.py", lambda t: t.replace("--check", "--look", 1))),
            ("guides", "changed", "CONTRIBUTING.md speaks of .github/workflows/", lambda: (home / ".github/workflows/sync.yml").rename(home / ".github/workflows/hourly.yml")),
            ("guides", "changed", "README.md#Licence speaks of LICENSE, which is not there", lambda: (home / "LICENSE").unlink()),
            ("guides", "changed", "docs/use.md speaks of symbols/regular/Save.20.svg", edit("symbols/regular/Save.20.svg")),
            ("guides", "changed", "answers 404", lambda: setattr(self.at, "status", lambda a: 404 if "ImpossibleFonts" in a else 200)),
            ("guides", "changed", "README.md#More is not in docs/sources.json", edit("README.md", lambda t: t + "\n## More\n\nWords.\n")),
            ("guides", "changed", "#licences, and there is no such heading", edit("README.md", lambda t: t + "\n[x](docs/use.md#licences) [y](docs/use.md#licence) [z](#licence)\n")),
            ("website", "changed", "site/new.png was made or taken", lambda: ((home / "site/new.png").write_bytes(b"x"), git(home, "add", "-A"))),
        ):
            with self.subTest(row=row, name=name):
                plant()
                self.assertEqual(state, self.states().get(row))
                self.assertIn(name, self.said(row))
                git(home, "reset", "-q", "--hard")
                git(home, "clean", "-qfd")
                self.at = self.where(home)
        self.assertEqual({}, self.states())

    def test_a_guide_that_was_read_is_in_step_and_only_that_one(self):
        (self.home / "site/export.js").write_text("// other\n")
        self.states()
        self.assertIn("docs/use.md speaks", self.said("guides"))
        self.assertIn("design/SPEC.md speaks", self.said("guides"))
        drift.read(self.home, "docs/use.md")
        self.states()
        self.assertNotIn("docs/use.md speaks", self.said("guides"))
        self.assertIn("design/SPEC.md speaks", self.said("guides"))
        before = (self.home / "docs/sources.json").read_bytes()
        (self.home / "LICENSE").unlink()
        for guide, words in (("nothing.md", "has no nothing.md"), ("README.md#Licence", "not there: LICENSE")):
            with self.assertRaisesRegex(Refused, words):
                drift.read(self.home, guide)
        self.assertEqual(before, (self.home / "docs/sources.json").read_bytes())

    def test_who_does_not_answer_is_never_in_step(self):
        def silent(*_):
            raise Unreached("no answer")
        self.at.sdk = self.at.brand = self.at.fonts = self.at.here = silent
        self.at.backlinks = lambda: [("Impossible OS", "website", "not read: no answer")]
        self.at.status = lambda address: 0
        self.assertEqual(dict.fromkeys(("symbols", "icon", "font", "about", "links", "guides"), "unreachable"), self.states())
        self.assertEqual((None, {}), self.push()[:1] + ({},))

    def test_what_was_not_looked_at_is_never_in_step(self):
        for built, how in ((None, "wait"), (self.temp / "nothing", "")):
            at = drift.At(self.home, built)
            at.fonts = self.at.fonts
            for row in ("font", "website"):
                (found,) = drift.CHECKS[row](at)
                self.assertEqual(("unreachable", how), (found.state, found.how))
                self.assertIn("not looked at", found.what)

    def test_every_drift_of_a_row_is_named(self):
        self.assertEqual(["website: changed", *[f"  file {n}" for n in range(50)]], drift.told({"website": [drift.Found("changed", f"file {n}") for n in range(50)]}).splitlines())

    def test_a_look_at_the_forms_that_was_cut_short_is_told(self):
        rows = json.loads((self.home / "symbols/index.json").read_text())
        want, named = sum(len(r["styles"]) for r in rows), sum(len(r["styles"]) for r in rows if r.get("c"))
        forms = {**dict.fromkeys(drift.FORMS[0], want), "c": named, **dict.fromkeys(drift.FORMS[2], sum(len(r["styles"]) for r in rows if (r["codepoint"] or "")[2:] in FONTS["codes"]))}
        whole = json.dumps({"looked": want, "forms": forms})
        self.at.forms, fault = self.temp / "forms.jsonl", json.dumps({"symbol": "Save", "form": "png", "what": "wrong"})
        for lines, states in ((whole, []), (f'{fault}\n{whole}', ["changed"]), (fault, ["changed", "unreachable"]), (f'{fault}\n{{"loo', ["changed", "unreachable"]), ("", ["unreachable"]), (json.dumps({"looked": want - 1, "forms": forms}), ["unreachable"]), (f'{{"looked":{want}}}', ["unreachable"]),
                              *((json.dumps({"looked": want, "forms": {**forms, form: n}}), ["unreachable"]) for form, n in (("png", 0), ("svg", want - 1), ("xaml", 1), ("c", named + 1), ("angular", want))),
                              (json.dumps({"looked": want, "forms": {k: v for k, v in forms.items() if k not in drift.FORMS[2]}}), ["unreachable"] * 4)):
            self.at.forms.write_text(lines)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(states, [f.state for f in drift.forms(self.at, FONTS)], lines)

    def test_an_answer_that_was_cut_off_is_no_answer(self):
        for code, said, status in ((0, "200", 200), (63, "200", 200), (18, "200", 0), (28, "200", 0), (0, "404", 404), (6, "000", 0)):
            with mock.patch.object(drift.subprocess, "run", return_value=subprocess.CompletedProcess([], code, said, "")):
                self.assertEqual(status, drift.At(self.home).status("https://x.example/"))

    def test_the_table_has_a_row_for_each_thing_and_no_other(self):
        file = self.home / "family.json"
        good = json.loads(file.read_text())
        for change in (lambda d: d["rows"].pop(), lambda d: d["rows"].append(d["rows"][0]), lambda d: d["rows"][0].update(kind="other"), lambda d: d["rows"][0].pop("owner"), lambda d: d["rows"][0].update(owner="rizonesoft/Other"), lambda d: d["rows"][0].update(here=["drawings/"]), lambda d: d.pop("about")):
            data = json.loads(json.dumps(good))
            change(data)
            file.write_text(json.dumps(data))
            with self.assertRaisesRegex(Refused, "family.json"):
                drift.look(self.at)


class Workflows(unittest.TestCase):
    def test_only_a_tested_commit_is_published_and_two_runs_never_push_at_once(self):
        text = {name: (ROOT / f".github/workflows/{name}.yml").read_text() for name in ("drift", "sync", "pages", "tests")}
        for name in ("drift", "sync"):
            self.assertRegex(text[name], r"concurrency:\n  group: sync\n  cancel-in-progress: false")
            site = text[name].split("\n  site:\n")[1]
            self.assertRegex(site, r"needs: \[\w+, tests\]")
            commit = re.search(r"commit: (.+)", site)[1]
            self.assertEqual(commit, re.search(r"commit: (.+)", text[name].split("\n  tests:\n")[1].split("\n  site:\n")[0])[1])
        self.assertNotIn("always()", text["sync"].split("\n  site:\n")[1])
        self.assertIn("needs.tests.result == 'success'", text["drift"].split("\n  site:\n")[1])
        self.assertEqual(3, text["pages"].count("ref: ${{ inputs.commit || 'main' }}"))
        self.assertIn("--memory build/drift.json", text["drift"])
        # Each check stands before the upload of the very folder it looked at, and none may fail in silence.
        build = text["pages"].split("\n  build:\n")[1].split("\n  deploy:\n")[0]
        checks, upload = build.split("actions/upload-pages-artifact")
        self.assertIn("path: _site", upload)
        self.assertEqual(["check.mjs", "every.mjs", "limits.mjs"], re.findall(r"run: node tools/browser/(\S+) _site symbols", checks))
        self.assertNotRegex(build, r"continue-on-error|run: .*(\|\||;)|\n        if:")
        self.assertRegex(text["pages"].split("\n  deploy:\n")[1], r"^    needs: build\n")

    def test_a_website_that_cannot_be_built_does_not_keep_the_repair_from_running(self):
        steps = re.split(r"\n      - ", (ROOT / ".github/workflows/drift.yml").read_text())
        for name in ("name: Build", "name: Every symbol"):
            self.assertIn("continue-on-error: true", next(s for s in steps if s.startswith(name)))
        self.assertNotIn("continue-on-error", next(s for s in steps if "tools/drift.py --repair" in s))

    def test_a_publication_without_the_list_of_the_one_before_stops(self):
        step = (ROOT / ".github/workflows/pages.yml").read_text().split("- name: What the website holds now")[1].split("- uses:")[0]
        script = textwrap.dedent(step.split("run: |\n")[1])
        with tempfile.TemporaryDirectory() as place:
            tool = Path(place) / "curl"
            tool.write_text('#!/bin/sh\necho x > earlier.json; printf "$ANSWER"\n')
            tool.chmod(0o755)
            for status, code, left in (("200", 0, "x\n"), ("404", 0, "[]\n"), ("503", 1, "x\n"), ("429", 1, "x\n"), ("000", 1, "x\n")):
                done = subprocess.run(["bash", "-e", "-c", script], cwd=place, env={**os.environ, "PATH": f"{place}:{os.environ['PATH']}", "ANSWER": status}, capture_output=True)
                self.assertEqual((code, left), (done.returncode, (Path(place) / "earlier.json").read_text()), status)


class Repair(Whole):
    def plant(self, change):
        """A drift that is on GitHub."""
        change(self.home)
        self.keep(self.home, "drift")
        git(self.home, "push", "-q", "origin", "HEAD:main")

    def test_what_is_made_or_taken_is_put_right_in_one_commit(self):
        def spoil(home):
            (home / "symbols/regular/Save.svg").write_text("x")
            (home / "identity/icon.svg").write_text("<svg x")
            (home / "README.md").write_text((home / "README.md").read_text().replace("3 symbols", "9 symbols"))
        whole = {p: (self.home / p).read_bytes() for p in ("symbols/regular/Save.svg", "identity/icon.svg", "README.md")}
        self.plant(spoil)
        self.assertEqual({"symbols", "icon", "readme"}, set(self.states()))
        commit, failed = self.push()
        self.assertEqual({}, failed)
        self.assertEqual("repair: symbols, icon, readme as the source has it", git(self.home, "log", "-1", "--format=%s", commit))
        self.assertEqual(whole, {p: (self.home / p).read_bytes() for p in whole})
        self.assertEqual({}, self.states())
        self.assertIsNone(self.push()[0])

    def test_a_new_icon_of_brand_and_a_new_batch_of_the_sdk_are_taken(self):
        self.brand.files["icon/icon.svg"], self.brand.commit = b"<svg new/>", "c" * 40
        self.sdk.seeds["Add"] = 9
        self.sdk.commit()
        self.assertEqual({"symbols": "behind", "icon": "behind", }, self.states())
        self.assertIn("identity/icon.svg, drawn anew", self.said("icon"))
        self.push()
        self.assertEqual(b"<svg new/>", (self.home / "identity/icon.svg").read_bytes())
        self.assertEqual("c" * 40, json.loads((self.home / "identity/brand.json").read_text())["commit"])
        self.assertEqual({"pictures": "changed"}, self.states())       # they show the website of before

    def test_a_wrong_source_is_told_and_nothing_of_it_is_taken(self):
        before = git(self.home, "ls-tree", "-r", "HEAD", "symbols")
        self.sdk.commit(change=lambda icons: (icons / "regular/Save.svg").write_text("<svg onload='x'/>"))
        self.assertEqual({"symbols": "behind"}, self.states())
        self.assertIn("regular/Save.svg", self.said("symbols"))
        self.assertEqual(["person"], [f.how for f in self.found["symbols"]])
        self.assertEqual((None, {}), self.push())
        self.assertEqual(before, git(self.home, "ls-tree", "-r", "HEAD", "symbols"))

    def test_a_file_nobody_lists_keeps_the_icon_as_it_is(self):
        self.plant(lambda home: ((home / "identity/mine.txt").write_text("mine"), (home / "identity/icon.svg").write_text("<svg x")))
        self.assertEqual({"icon": "changed"}, self.states())
        self.assertEqual((None, {}), self.push())
        self.assertEqual("mine", (self.home / "identity/mine.txt").read_text())
        with self.assertRaisesRegex(Refused, "nobody lists.*mine.txt"):
            identity.take(self.home, COMMIT, self.brand)

    def test_a_repair_that_fails_is_told_and_the_others_go_on(self):
        self.plant(lambda home: ((home / "symbols/regular/Save.svg").write_text("x"), (home / "identity/icon.svg").write_text("<svg x")))
        with mock.patch.object(identity, "exchange", side_effect=OSError(28, "No space left on device")):
            commit, failed = self.push()
        self.assertEqual(["icon"], list(failed))
        self.assertEqual("<svg x", (self.home / "identity/icon.svg").read_text())
        self.assertEqual("repair: symbols as the source has it", git(self.home, "log", "-1", "--format=%s", commit))
        self.assertEqual(["icon"], list(self.states()))

    def test_a_source_that_falls_silent_during_a_repair_is_no_failure(self):
        self.plant(lambda home: (home / "identity/icon.svg").write_text("<svg x"))
        with mock.patch.object(identity, "take", side_effect=Unreached("rate limit")):
            commit, failed = self.push()
        self.assertEqual((None, {}), (commit, failed))
        self.assertIn(("unreachable", "rate limit"), {(f.state, f.what) for f in self.at.found["icon"]})
        self.assertFalse(drift.remember({}, self.at.found, 0)["icon"]["seen"])

    def test_a_repair_that_stops_half_way_is_put_back_and_never_published(self):
        self.plant(lambda home: ((home / "symbols/regular/Save.svg").write_text("x"), (home / "docs/images/site-dark.png").write_bytes(b"x")))
        self.at.built = self.temp / "built"
        (self.at.built / "data").mkdir(parents=True)
        (self.at.built / "data/build.json").write_text(json.dumps({"from": readme.source(self.home)}))
        before, take, moved = git(self.home, "ls-tree", "-r", "HEAD", "docs/images"), Path.replace, []

        def shot(*command, **_):
            for name in readme.PICTURES:
                (Path(command[3]) / name).write_bytes(b"new")

        def replace(path, to):
            if Path(to).parent.name == "images" and "sync-tree" in str(to) and len(moved) < 2:
                moved.append(to)
                if len(moved) == 2:
                    raise OSError(5, "Input/output error")
            return take(path, to)
        with mock.patch.object(readme, "run", shot), mock.patch.object(Path, "replace", replace), mock.patch.dict(drift.CHECKS, website=lambda at: []), mock.patch.object(self.at, "answer", lambda _: "/v9.9/iodine.zip"), contextlib.redirect_stderr(io.StringIO()):
            commit, failed = self.push()
        self.assertEqual((["pictures"], 2), (list(failed), len(moved)))
        self.assertEqual("repair: symbols as the source has it", git(self.home, "log", "-1", "--format=%s", commit))
        self.assertEqual(before, git(self.home, "ls-tree", "-r", "HEAD", "docs/images"))

    def test_a_row_that_is_written_by_hand_is_never_repaired(self):
        def change(home):
            data = json.loads((home / "family.json").read_text())
            next(r for r in data["rows"] if r["name"] == "readme")["kind"] = "docs"
            (home / "family.json").write_text(json.dumps(data))
            (home / "README.md").write_text((home / "README.md").read_text().replace("3 symbols", "9 symbols"))
        self.plant(change)
        self.assertEqual((None, {}), self.push())
        self.assertIn("9 symbols", (self.home / "README.md").read_text())

    def test_an_edit_that_is_not_committed_is_never_touched(self):
        self.plant(lambda home: (home / "identity/icon.svg").write_text("<svg x"))
        (self.home / "docs/use.md").write_text("mine, not finished")
        self.at.found = drift.look(self.at)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(sync.push(self.home, make=lambda tree: drift.repair(tree, self.at, {})))
        self.assertEqual("mine, not finished", (self.home / "docs/use.md").read_text())

    def test_the_pictures_come_from_a_build_of_what_is_there(self):
        self.plant(lambda home: (home / "site/style.css").write_text((home / "site/style.css").read_text() + "\n"))
        self.at.built = self.temp / "built"
        (self.at.built / "data").mkdir(parents=True)

        def shot(*command, **_):
            for name in readme.PICTURES:
                (Path(command[3]) / name).write_bytes(b"new")
        for made_from, right in (("older", None), (readme.source(self.home), "repair: pictures as the source has it")):
            (self.at.built / "data/build.json").write_text(json.dumps({"from": made_from}))
            with mock.patch.object(readme, "run", shot), mock.patch.dict(drift.CHECKS, website=lambda at: []), mock.patch.object(self.at, "answer", lambda _: "/v9.9/iodine.zip"):
                commit, failed = self.push()
            self.assertEqual({}, failed)
            self.assertEqual(right, commit and git(self.home, "log", "-1", "--format=%s", commit))

    def test_the_pictures_write_nothing_of_another_row(self):
        def change(home):
            data = json.loads((home / "family.json").read_text())
            next(r for r in data["rows"] if r["name"] == "readme")["kind"] = "docs"
            (home / "family.json").write_text(json.dumps(data))
            (home / "README.md").write_text((home / "README.md").read_text().replace("3 symbols", "9 symbols"))
            (home / "docs/images/site-dark.png").write_bytes(b"x")
        self.plant(change)
        self.at.built = self.temp / "built"
        (self.at.built / "data").mkdir(parents=True)
        (self.at.built / "data/build.json").write_text(json.dumps({"from": readme.source(self.home)}))
        with mock.patch.object(readme, "run", lambda *command, **_: [(Path(command[3]) / name).write_bytes(b"new") for name in readme.PICTURES]), mock.patch.dict(drift.CHECKS, website=lambda at: []), mock.patch.object(self.at, "answer", lambda _: "/v9.9/iodine.zip"):
            commit, failed = self.push()
        self.assertEqual({}, failed)
        self.assertEqual({"docs/images"}, {str(Path(p).parent) for p in git(self.home, "show", "--name-only", "--format=", commit).split()})
        self.assertIn("9 symbols", (self.home / "README.md").read_text())


class Issues(unittest.TestCase):
    def setUp(self):
        self.open, self.said, self.known, self.hour = {}, [], {}, 0

    def ask(self, method, path, data):
        if method == "GET":
            return [{"title": t, "number": n, "body": b} for t, (n, b) in self.open.items()]
        self.said.append((method, path))
        if path == "issues":
            self.assertNotIn(data["title"], self.open)
            self.open[data["title"]] = (len(self.said), data["body"])
        elif data.get("state") == "closed":
            self.open = {t: v for t, v in self.open.items() if str(v[0]) != path.split("/")[1]}

    def run_after(self, hours, **found):
        """A run on a new machine: only what is remembered comes with it."""
        self.hour += hours
        rows = {"symbols": [], "guides": [], **found}
        self.known = drift.remember(json.loads(json.dumps(self.known)), rows, self.hour * 3600)
        drift.issues(rows, self.known, self.hour * 3600, self.ask, lambda _: None)

    def test_a_fault_opens_one_issue_and_closes_it(self):
        fault = [drift.Found("behind", "Save: `wrong`\n## x", "person")]
        self.run_after(0, symbols=fault)
        self.run_after(6, symbols=fault)
        self.assertEqual([("POST", "issues")], self.said)
        body = self.open["Drift: symbols"][1]
        self.assertIn("Save:  wrong  ## x\n```", body)
        self.assertIn("Since 1970-01-01 00:00 UTC", body)
        self.run_after(6)
        self.assertEqual({}, self.open)

    def test_silence_becomes_an_issue_after_a_day_and_never_closes_one(self):
        silent, fault = [drift.Found("unreachable", "no answer")], [drift.Found("changed", "old", "person")]
        for _ in range(4):
            self.run_after(6, symbols=silent)
        self.assertEqual({}, self.open)
        self.run_after(6, symbols=silent)
        self.assertEqual(["Drift: symbols"], list(self.open))
        self.run_after(6)
        self.assertEqual({}, self.open)
        self.run_after(6, symbols=silent)           # it answered in between: the day starts anew
        self.assertEqual({}, self.open)
        self.run_after(6, guides=fault)
        self.run_after(6, guides=silent)
        self.assertEqual(["Drift: guides"], list(self.open))

    def test_an_issue_stays_while_a_repair_has_not_proven_itself(self):
        self.run_after(0, symbols=[drift.Found("changed", "old", "person")])
        self.run_after(6, symbols=[drift.Found("changed", "old", "repair")])
        self.assertEqual(["Drift: symbols"], list(self.open))
        self.run_after(6)
        self.assertEqual({}, self.open)

    def test_a_dead_link_has_to_be_dead_twice(self):
        dead, known = {"guides": [drift.Found("changed", "docs/use.md leads to x, which answers 404", "again")]}, {}
        for now, how in ((dead, "again"), ({"guides": []}, None), (dead, "again"), (dead, "person"), (dead, "person")):
            found, once = drift.confirmed(now, json.loads(json.dumps(known)))
            self.assertEqual(how, found["guides"][0].how if found["guides"] else None)
            known = {drift.ONCE: once}
        gone = {"guides": [drift.Found("changed", "docs/use.md leads to x, which answers 410", "again")]}        # the same link, dead in another way
        self.assertEqual("person", drift.confirmed(gone, known)[0]["guides"][0].how)

    def test_what_is_repaired_or_waits_for_others_opens_none(self):
        self.run_after(0, symbols=[drift.Found("changed", "x", "repair")], guides=[drift.Found("behind", "x", "wait")])
        self.run_after(48, symbols=[drift.Found("changed", "x", "publish")], guides=[drift.Found("behind", "x", "wait")])
        self.assertEqual([], self.said)


class Here(Whole):
    def go(self, shortcuts=lambda *_: 0, write=None):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as wrong:
            return drift.here(self.at, write or self.write, shortcuts), wrong.getvalue()

    def write(self, name, value):
        self.box[name] = value

    def github(self, path):
        return {"workflow_runs": [{"created_at": self.last}]} if path else self.box

    def setUp(self):
        super().setUp()
        self.last = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        said, runs = self.at.here, self.github
        self.at.here = lambda path: runs(path) if path else said(path)

    def test_a_workflow_that_github_never_started_is_started(self):
        begun = []
        for hours, right in ((1, []), (3, ["sync.yml"]), (9, ["sync.yml", "drift.yml"])):
            begun.clear()
            self.last = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - hours * 3600))
            self.assertEqual(0, self.go(write=lambda name, _: begun.append(name))[0])
            self.assertEqual(right, begun)
        self.at.here = lambda path: {"workflow_runs": []} if path else json.loads((ROOT / "family.json").read_text())["about"]
        self.go(write=lambda name, _: begun.append(name))
        self.assertEqual(["sync.yml", "drift.yml"] * 2, begun)

    def test_description_and_topics_are_written_and_read_again(self):
        self.box = {"description": "old", "homepage": "", "topics": []}
        self.at.here = self.github
        self.assertEqual((0, ""), self.go())
        self.assertEqual(json.loads((ROOT / "family.json").read_text())["about"], self.box)
        self.assertEqual((0, ""), self.go(write=self.fail))
        self.box = {**self.box, "description": "old"}
        self.assertEqual(1, self.go(write=lambda *_: None)[0])          # said to be written, and is not

        def refused(*_):
            raise Unreached("403")
        self.assertIn("not written: description and topics: 403", self.go(write=refused)[1])

    def test_a_shortcut_that_is_wrong_is_written_again(self):
        asked, right = [], [False]

        def shortcuts(*words):
            asked.append(words)
            if not words:
                right[0] = True
            return 0 if right[0] else 1
        self.assertEqual(0, self.go(shortcuts)[0])
        self.assertEqual([("--check",), (), ("--check",)], asked)
        self.assertEqual(1, self.go(lambda *_: 1)[0])
        self.assertEqual(1, self.go(lambda *words: 1 if words else 0)[0])       # written, and still wrong
        asked = []
        self.assertEqual(1, self.go(lambda *words: asked.append(words) or 2)[0])        # nobody could look, so nothing is written
        self.assertEqual([("--check",)], asked)


class Website(Small):
    def setUp(self):
        super().setUp()
        self.write("moved.json", {"OldSave": "Save", "Gone": None})
        self.write("index.json", [{**r, "c": "IM_ICON_" + r["name"].upper()} for r in json.loads((self.root / "symbols/index.json").read_text())])
        self.out = self.root / "out/site"
        self.make()

    def make(self):
        shutil.rmtree(self.out, True)
        website.write(self.build(), self.out)

    def looked(self, pictures=True):
        """The last line of every.mjs when all is right, counted from the copy and the pages."""
        rows = json.loads((self.root / "symbols/index.json").read_text())
        some = lambda good: sum(len(r["styles"]) for r in rows if good(r))
        letters = some(lambda r: re.search(r'data-code="\w', (self.out / "icons" / r["name"] / "index.html").read_text()))
        forms = {**dict.fromkeys(drift.FORMS[0], some(bool)), "c": some(lambda r: r["c"]), **dict.fromkeys(drift.FORMS[2], letters)}
        return [{"looked": some(bool), "forms": {k: v for k, v in forms.items() if pictures or k not in ("png", "ico")}}]

    def edit(self, path, old, new):
        text = (self.out / path).read_text()
        self.assertIn(old, text)
        (self.out / path).write_text(text.replace(old, new, 1))

    def test_every_symbol_has_its_place_and_nothing_else_has_one(self):
        look = lambda: drift.places(self.out, self.root, FONTS)
        self.assertEqual([], look())
        svg = (self.root / "symbols/regular/Save.svg").read_text()
        inner = re.sub(r"^<svg[^>]*>|</svg>\n$", "", svg)

        large = re.sub(r"^<svg[^>]*>|</svg>\n$", "", (self.root / "symbols/regular/Save.20.svg").read_text())

        def pack(change):
            def work():
                path = self.out / "download/iodine-symbols.zip"
                with zipfile.ZipFile(path) as old:
                    files = {n: old.read(n) for n in old.namelist()}
                change(files)
                with zipfile.ZipFile(path, "w") as new:
                    for n, d in files.items():
                        new.writestr(n, d)
            return work

        def table(change):
            def work():
                path = self.out / "data/symbols.json"
                data = json.loads(path.read_text())
                change(data["symbols"])
                path.write_text(json.dumps(data))
            return work
        first = json.loads((self.root / "symbols/index.json").read_text())[0]["name"]
        for symbol, words, plant in (
            ("Save", "the pages", lambda: shutil.rmtree(self.out / "icons/Save")),
            ("Save", "its page shows another drawing", lambda: self.edit("icons/Save/index.html", inner, "<path d='M0 0'/>")),
            ("Save", "its page speaks of something else", lambda: self.edit("icons/Save/index.html", "<h1>Save</h1>", "<h1>Add</h1>")),
            ("Save", "the list", lambda: self.edit("icons/index.html", "<li><a href=/icons/Save/>", "<li><a href=/icons/>")),
            ("Save", "its line in the list shows another", lambda: self.edit("icons/index.html", "</svg>Save</a>", "</svg>Add</a>")),
            ("Save", "its line in the list shows another", lambda: self.edit("icons/index.html", large, "")),
            ("Save", "offers E700 (same), and the font has E74E (same)", lambda: self.edit("icons/Save/index.html", 'data-code="E74E"', 'data-code="E700"')),
            ("Save", "offers E74E (older), and the font has E74E (same)", lambda: self.edit("icons/Save/index.html", 'data-shows="same"', 'data-shows="older"')),
            ("Search", "offers E74E (same), and the font has none (none)", lambda: self.edit("icons/Search/index.html", '<div class="take"', '<div class="take" data-code="E74E" data-shows="same"')),
            ("Save", "the filter of the browser does not say that the font has same", table(lambda rows: next(r for r in rows if r[0] == "Save").__setitem__(7, 1))),
            ("Save", "the sitemap", lambda: self.edit("sitemap.xml", "icons/Save/", "")),
            ("Save", "the browser", table(lambda rows: rows.remove(next(r for r in rows if r[0] == "Save")))),
            ("Save", "its cell shows another drawing", lambda: self.edit("data/regular-16.json", json.dumps(inner)[1:-1], "")),
            (first, "its cell in the first page shows Wrong", lambda: self.edit("index.html", f'href="/icons/{first}/"', 'href="/icons/Wrong/"')),
            (first, "its cell in the first page shows nothing", lambda: (self.out / "index.html").write_text("")),
            (first, "its cell in the first page shows another drawing", lambda: (self.out / "index.html").write_text(re.sub(r'(<a class="cell[^>]*><svg[^>]*>).*?(</svg>)', r"\1\2", (self.out / "index.html").read_text(), count=1))),
            ("Save", "svg/regular/Save.svg", lambda: (self.out / "svg/regular/Save.svg").write_text(svg + " ")),
            ("Save", "svg/regular/Save.svg", lambda: (self.out / "svg/regular/Save.svg").unlink()),
            ("Save", "in the ZIP", pack(lambda files: files.update({"regular/Save.svg": b"x"}))),
            ("Stray", "stands in the pages and is no symbol", lambda: shutil.copytree(self.out / "icons/Save", self.out / "icons/Stray")),
            ("Stray", "stands in the browser and is no symbol", table(lambda rows: rows.append(["Stray"]))),
            ("regular/Stray.svg", "stands in svg/", lambda: (self.out / "svg/regular/Stray.svg").write_text(svg)),
            ("regular/Stray.svg", "stands in the ZIP", pack(lambda files: files.update({"regular/Stray.svg": b"x"}))),
            ("OldSave", "does not lead to Save", lambda: (self.out / "icons/OldSave/index.html").write_text("x")),
            ("Gone", "does not say that it is gone", lambda: shutil.rmtree(self.out / "icons/Gone")),
        ):
            with self.subTest(symbol=symbol, words=words):
                plant()
                found = look()
                self.assertTrue(any(name == symbol and words in what for name, what in found), found[:5])
                self.make()
                self.assertEqual([], look())

    def test_a_wrong_export_is_found_in_each_form_by_the_name_of_its_symbol(self):
        def every(code=0):
            done = subprocess.run(["node", ROOT / "tools/browser/every.mjs", self.out, self.root / "symbols", "--text"], capture_output=True, text=True, timeout=60)
            self.assertEqual(code, done.returncode, done.stderr)
            return [json.loads(line) for line in done.stdout.splitlines()]
        clean = self.looked(pictures=False)
        self.assertEqual(clean, every())
        code = (self.out / "export.js").read_text()
        end = "\n/* Pictures: the browser draws"
        self.assertIn(end, code)
        (self.out / "export.js").write_text(code.replace(end, "\nfor (const kind of Object.values(KINDS)) if (kind.text) { const text = kind.text; kind.text = (d, look) => d.name === 'Save' && d.style === 'regular' ? 'x' : text(d, look); }" + end))
        *found, _ = every(1)
        self.assertEqual({"Save"}, {f["symbol"] for f in found})
        self.assertEqual({"svg", "html", "data", "react", "vue", "svelte", "c", "character", "css", "xaml", "win32"}, {f["form"] for f in found})
        self.make()         # the next build, as every run of drift.yml makes one
        self.assertEqual(clean, every())
        self.assertEqual(clean, every())

    def test_a_form_that_keeps_the_shapes_and_loses_the_drawing_is_found(self):
        """A line that is gone, another colour, a mask that leads nowhere, another size, a shape out of its group."""
        run = lambda: [json.loads(line) for line in subprocess.run(["node", ROOT / "tools/browser/every.mjs", self.out, self.root / "symbols", "--text"], capture_output=True, text=True, timeout=60).stdout.splitlines()[:-1]]
        code, end = (self.out / "export.js").read_text(), "\n/* Pictures: the browser draws"
        for old, new in (("currentColor", "none"), ('fill=\\"none\\"', 'fill=\\"red\\"'), ('viewBox=\\"0 0 16', 'viewBox=\\"0 0 8'), ("<path", "<g></g><path")):
            (self.out / "export.js").write_text(code.replace(end, f'\nfor (const kind of Object.values(KINDS)) if (kind.text) {{ const text = kind.text; kind.text = (d, look) => d.name === "Save" ? text(d, look).replace("{old}", "{new}") : text(d, look); }}' + end))
            found = run()
            self.assertEqual({"Save"}, {f["symbol"] for f in found}, old)
            self.assertLessEqual({"svg", "html", "react", "vue", "svelte"}, {f["form"] for f in found}, old)
        (self.out / "export.js").write_text(code.replace(end, "\nconst path = KINDS.svg.text; KINDS.svg.text = (d, look) => path(d, look).replace(/L(?=[0-9.]+ )/, 'l');" + end))
        self.assertIn(("Save", "svg"), {(f["symbol"], f["form"]) for f in run()})         # a small l goes on from where it is: another drawing
        for change, form, what in (("delete KINDS.vue;", "vue", "is not offered"), ("delete KINDS.vue.text;", "vue", "is not made"), ("KINDS.vue.text = () => '';", "vue", "not the drawing"), ("delete KINDS.css.text;", "css", "is not made"), ("delete KINDS.c.text;", "c", "is not made"), ("KINDS.angular = {...KINDS.vue};", "angular", "nobody checks it"), ("KINDS.xaml = {...KINDS.xaml, needs: 'c'};", "xaml", "with c, not with code"), ("KINDS.vue = {...KINDS.vue, needs: 'code'};", "vue", "with code, not with all"), ("delete KINDS.css.needs;", "css", "with anything, not with code")):
            (self.out / "export.js").write_text(code.replace(end, "\n" + change + end))
            told = {f["symbol"] for f in run() if f["form"] == form and what in f["what"]}
            self.assertTrue("Save" in told if what in ("is not made", "not the drawing") else told == {"every symbol"}, (change, told))
        (self.out / "export.js").write_text(code)
        page = self.out / "icons/Save/index.html"
        page.write_text(re.sub(r'data-code="\w+"', 'data-code="F8FF"', page.read_text()))
        self.assertEqual([("Save", "character")], [(f["symbol"], f["form"]) for f in run()])
        page.write_text(page.read_text().replace('data-c="IM_ICON_SAVE"', 'data-c="IM_ICON_ADD"').replace("F8FF", "E74E"))
        self.assertEqual([("Save", "c")], [(f["symbol"], f["form"]) for f in run()])

    def test_a_picture_with_more_in_it_than_the_drawing_is_found(self):
        """In a browser: a ground nobody asked for lies only where the drawing has nothing."""
        code, old = (self.out / "export.js").read_text(), "if (look.back) {"
        self.assertEqual(1, code.count(old))
        run = lambda: [json.loads(line) for line in subprocess.run(["node", ROOT / "tools/browser/every.mjs", self.out, self.root / "symbols", "Save"], capture_output=True, text=True, timeout=60).stdout.splitlines()]
        self.assertEqual({"png": 3, "ico": 3}, {k: v for k, v in run()[-1]["forms"].items() if k in ("png", "ico")})
        self.assertEqual(1, len(run()))
        (self.out / "export.js").write_text(code.replace(old, "on.fillStyle = '#fff'; on.fillRect(0, 0, 2, 2);\n  " + old))
        self.assertEqual({("Save", "png"), ("Save", "ico")}, {(f["symbol"], f["form"]) for f in run()[:-1]})

    def served(self):
        """(folder, At): a live website that shows what is in the folder."""
        copy = self.root / "live"
        shutil.copytree(self.out, copy)

        class Quiet(SimpleHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def send_error(self, code, *_):
                body = (copy / "404.html").read_bytes()
                self.send_response(code)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(copy)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        looked = self.root / "forms.jsonl"
        looked.write_text(json.dumps(self.looked()[0]))
        at = drift.At(self.root, self.out, looked)
        at.home, at.coverage = f"http://127.0.0.1:{server.server_port}/", lambda: FONTS
        return copy, at

    def test_a_website_of_an_older_commit_is_published_again(self):
        copy, at = self.served()
        with mock.patch.object(live, "PACE", 5000):
            self.assertEqual([], drift.website(at))
            for name, content in website.Site(self.root, FONTS, "b" * 40).build().items():
                (copy / name).write_bytes(content)
            self.assertEqual({("changed", f"{live.HOME}{name}: changed", "publish") for name in ("index.html", "site.json")}, {f[:3] for f in drift.website(at)})

    def test_the_live_copy_is_told_by_the_name_of_the_symbol_and_silence_apart(self):
        copy, at = self.served()
        looked = at.forms
        with mock.patch.object(live, "PACE", 5000):
            self.assertEqual([], drift.website(at))
            (copy / "icons/Save/index.html").write_text("old")
            (copy / "svg/regular/Save.svg").unlink()
            self.assertEqual({("changed", f"{live.HOME}icons/Save/index.html: changed", "publish"), ("changed", f"{live.HOME}svg/regular/Save.svg: missing", "publish")}, {f[:3] for f in drift.website(at)})
            shutil.copytree(self.out, copy, dirs_exist_ok=True)         # "publish" puts the whole build there again
            self.assertEqual([], drift.website(at))
            self.assertEqual([], drift.website(at))
            with mock.patch.object(at, "coverage", side_effect=Unreached("no answer")):
                self.assertEqual(["which characters the font has: no answer"], [f.what for f in drift.website(at)])
            at.forms = None
            self.assertEqual([("unreachable", "")], [(f.state, f.how) for f in drift.website(at)])
            at.home, at.forms = "http://127.0.0.1:9/", looked
            self.assertEqual(["unreachable"], [f.state for f in drift.website(at)])


if __name__ == "__main__":
    unittest.main()
