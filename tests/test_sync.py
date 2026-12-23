import contextlib
import errno
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from sdk import ROOT, Sdk, git, picture, symbol, sync


class Case(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix="iodine-"))
        self.addCleanup(shutil.rmtree, self.temp, True)
        self.sdk = Sdk(self.temp / "sdk")
        self.home = self.temp / "home"
        (self.home / "build").mkdir(parents=True)
        (self.home / ".gitignore").write_text("build/\n")
        git(self.home, "init", "-q", "-b", "main")
        git(self.home, "add", "-A")
        git(self.home, "commit", "-qm", "start")
        self.log = []

    def sync(self, home=None):
        self.log.clear()
        return sync.sync(home or self.home, str(self.sdk.place), self.sdk.ask, self.log.append)

    def keep(self, home=None):
        git(home or self.home, "add", "-A")
        git(home or self.home, "commit", "-q", "--allow-empty", "-m", "kept")

    def files(self, home=None):
        top = (home or self.home) / "symbols"
        return {p.relative_to(top).as_posix(): p.read_bytes() for p in top.rglob("*") if p.is_file()}

    def state(self):
        return json.loads((self.home / "symbols/sync.json").read_text())

    def moved(self):
        return json.loads((self.home / "symbols/moved.json").read_text())

    def refused(self, text, home=None):
        top = (home or self.home) / "symbols"
        before = self.files(home) if top.exists() else None
        with self.assertRaises(sync.Refused) as caught:
            self.sync(home)
        self.assertIn(text, str(caught.exception))
        self.assertEqual(before, self.files(home) if top.exists() else None)


class Choice(Case):
    def test_newest_green_commit(self):
        good = self.sdk.commit()
        for build, icons in (("failure", "success"), ("cancelled", "success"), (None, "success"), ("missing", "success"),
                             ("success", "failure"), ("success", None)):
            self.sdk.seeds["Add"] += 1
            self.sdk.commit(build, icons)
            self.assertEqual(good, sync.choose(None, self.sdk.ask), (build, icons))
            self.assertIsNone(sync.choose(good, self.sdk.ask))

    def test_icons_verdict_is_of_the_same_drawings(self):
        self.sdk.commit()
        later = self.sdk.commit(icons="missing")  # a push that changed no drawing: Icons did not run
        self.assertEqual(later, sync.choose(None, self.sdk.ask))
        self.sdk.runs["icons.yml"].insert(0, {"head_sha": later, "conclusion": "failure"})  # the check itself changed since
        self.assertIsNone(sync.choose(None, self.sdk.ask))
        self.sdk.runs["icons.yml"].clear()
        self.assertIsNone(sync.choose(None, self.sdk.ask))

    def test_a_rerun_and_only_pushes_to_main_count(self):
        sha = self.sdk.commit(build="failure")
        self.sdk.runs["build.yml"].insert(0, {"head_sha": sha, "conclusion": "success"})
        self.assertEqual(sha, sync.choose(None, self.sdk.ask))
        for path in (p for p in self.sdk.asked if "/runs?" in p):
            self.assertIn("branch=main&event=push", path)

    def test_never_older_than_the_record(self):
        self.sdk.commit()
        newest = self.sdk.commit()
        self.sync()
        self.sdk.runs["build.yml"][0]["conclusion"] = "failure"
        self.assertIsNone(self.sync())
        self.assertEqual(newest, self.state()["commit"])

    def test_found_past_the_first_page(self):
        good = self.sdk.commit()
        for _ in range(101):
            git(self.sdk.place, "commit", "-q", "--allow-empty", "-m", "no run")
        self.assertEqual(good, sync.choose(None, self.sdk.ask))

    def test_found_past_the_first_page_of_runs(self):
        good = self.sdk.commit()
        head = self.sdk.commit(build="failure")
        self.sdk.runs["build.yml"][:0] = [{"head_sha": head, "conclusion": "failure"}] * 101
        self.sdk.runs["icons.yml"][:0] = [{"head_sha": head, "conclusion": "success"}] * 101
        self.sdk.seeds["Add"] = 7
        self.sdk.commit(build="failure")
        self.assertEqual(good, sync.choose(None, self.sdk.ask))

    def test_a_rewritten_history_is_refused(self):
        self.sdk.commit()
        git(self.sdk.place, "branch", "fork")
        self.sdk.commit()
        self.sync()
        git(self.sdk.place, "reset", "-q", "--hard", "fork")
        self.sdk.seeds["Add"] = 9
        self.sdk.commit()
        self.refused("no longer holds the recorded commit")

    def test_no_answer_is_refused(self):
        self.sdk.commit()
        self.sync()
        self.sdk.ask = lambda path: {"message": "rate limit"}
        self.refused("GitHub answered")
        with mock.patch.object(sync, "run", side_effect=sync.Refused("gh api: offline")):
            with self.assertRaises(sync.Refused):
                sync.choose(None)

    def test_nothing_green_is_refused(self):
        self.sdk.commit(build="failure")
        self.refused("no commit of the SDK")


class Input(Case):
    def test_copy_is_the_commit(self):
        sha = self.sdk.commit()
        self.assertIn("3 symbols (3 new", self.sync())
        files = self.files()
        wanted = {p.relative_to(self.sdk.place / "icons").as_posix(): p.read_bytes() for p in (self.sdk.place / "icons").rglob("*") if p.is_file()}
        wanted.pop("README.md")
        self.assertEqual(wanted, {p: d for p, d in files.items() if p not in ("sync.json", "moved.json")})
        self.assertEqual(sha, self.state()["commit"])
        self.assertEqual({p: sync.digest(d) for p, d in files.items() if p != "sync.json"}, self.state()["files"])
        self.assertIsNone(self.sync())
        self.assertEqual(files, self.files())
        shutil.rmtree(self.home / "symbols")
        self.sync()
        self.assertEqual(files, self.files())

    def bad(self, text, change):
        self.sdk.commit(change=change)
        self.refused(text)

    def test_files_that_are_refused_by_name(self):
        self.sdk.commit()
        self.sync()
        self.bad("regular/Add.svg: missing", lambda i: (i / "regular/Add.svg").unlink())
        self.bad("more/regular/AddCircle.20.svg: missing", lambda i: (i / "more/regular/AddCircle.20.svg").unlink())
        self.bad("regular/Stray.svg: extra", lambda i: (i / "regular/Stray.svg").write_text(picture(16, 1)))
        self.bad("more/accent/x/Y.svg: extra", lambda i: ((i / "more/accent/x").mkdir(parents=True), (i / "more/accent/x/Y.svg").write_text("")))
        self.bad("regular/Add.svg: a link", lambda i: ((i / "regular/Add.svg").unlink(), (i / "regular/Add.svg").symlink_to("Save.svg")))
        self.bad("regular/Add.svg: 70000 bytes", lambda i: (i / "regular/Add.svg").write_text("x" * 70000))
        self.bad("legacy-aliases.json: missing", lambda i: (i / "legacy-aliases.json").unlink())
        self.bad("index.json: not readable", lambda i: (i / "index.json").write_text("[{"))
        self.bad("manifest.json: not readable: a key stands twice", lambda i: (i / "manifest.json").write_text('[{"name":"Add","name":"Save"}]'))

    def test_a_large_file_beside_the_icons_stays_where_it_is(self):
        self.sdk.commit()
        git(self.sdk.place, "config", "uploadpack.allowFilter", "true")
        (self.sdk.place / "film.bin").write_bytes(os.urandom(5000))
        news = self.sdk.commit()
        with mock.patch.dict(sync.LIMIT, data=4000):
            sync.fetch(f"file://{self.sdk.place}", news, self.temp / "copy.git")
        kept = git(self.temp / "copy.git", "cat-file", "--batch-all-objects", "--batch-check=%(objectsize)").split()
        self.assertTrue(kept)
        self.assertLess(max(map(int, kept)), 5000)

    def test_drawings_that_are_refused(self):
        self.sdk.commit()
        self.sync()
        whole = picture(16, 1)
        for text, damaged in {
            "damaged": whole[:-20],
            "not a plain drawing": whole.replace("<path", "<!-- x --><path"),
            "holds <script>": picture(16, 1, "<script/>"),
            "holds <path> or text": whole.replace("/></svg>", ">x</path></svg>"),
            "onload": whole.replace("<path", '<path onload="x()"'),
            "style": whole.replace("<path", '<path style="fill:red"'),
            'fill="url': whole.replace('fill="none"', 'fill="url(http://x)"'),
            "draws nothing": picture(16, 1).replace("M1.5 1L8 1A0.5 0.5 0 0 1 9 9Z", "M1 1Z"),
            'd="M1 1Q': picture(16, 1).replace("M1.5 1L8 1", "M1 1Q2 2 3 3"),
            'd="M1 1L2': picture(16, 1).replace("M1.5 1L8 1A0.5 0.5 0 0 1 9 9Z", "M1 1L2"),
            "not drawn for 16": picture(20, 1),
            "<path> without d": picture(16, 1, "<path/>"),
            'd="M\uff10': whole.replace("M1.5 1L8 1", "M\uff10 \uff10L\u0661 \u0661"),
            'stroke-width="\u0661"': whole.replace('"1.0"', '"\u0661"'),
            'stroke-width="-1"': whole.replace('"1.0"', '"-1"'),
            "no path": whole[:whole.index("<path")] + "</svg>",
            "a mask that is not there": picture(16, 1, '<g mask="url(#gone)"><path d="M1 1L2 2"/></g>'),
        }.items():
            with self.subTest(text):
                self.bad(text, lambda i: (i / "regular/Add.svg").write_text(damaged))

    def test_masks_and_accents_are_taken(self):
        good = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16"><defs><mask id="A16f1" maskUnits="userSpaceOnUse" x="0" y="0" '
                'width="16" height="16"><rect width="16" height="16" fill="#fff"/><path d="M5 5H-4.5V3" stroke="#000"/></mask></defs><g mask="url(#A16f1)">'
                '<path data-layer="accent" d="M1 2C1 2 3 4 5 6Z" fill="currentColor"/></g></svg>')
        self.sdk.commit(change=lambda i: (i / "regular/Add.svg").write_text(good))
        self.sync()
        self.assertEqual(good, (self.home / "symbols/regular/Add.svg").read_text())

    def test_data_that_is_refused(self):
        self.sdk.commit()
        self.sync()

        def row(**change):
            return lambda i: (i / "index.json").write_text(json.dumps([{**self.sdk.rows[0], **change}, *self.sdk.rows[1:]]))
        for text, change in (("no plain name", row(name="../Add")), ("no plain name", row(name=7)), ("differ in case", row(name="save")),
                             ("Add: a field", row(styles=["filled"])), ("Add: a field", row(styles=["accent", "regular"])), ("Add: a field", row(styles=None)),
                             ("Add: a field", row(sizes=[16])), ("Add: a field", row(sizes=[16, "20"])), ("Add: a field", row(sizes=[16, 20, 20])),
                             ("Add: a field", row(codepoint="E710")), ("Add: a field", row(codepoint="U+110000")),
                             ("Add: a field", row(codepoint="U+0E710")), ("Add: a field", row(codepoint="U+D800")),
                             ("Add: a field", lambda i: (i / "index.json").write_text(json.dumps([{k: v for k, v in r.items() if k != "codepoint"} for r in self.sdk.rows]))),
                             ("another mirror", lambda i: (i / "manifest.json").write_text((i / "manifest.json").read_text().replace("false", "0"))), ("Add: a field", row(mirror=0)), ("Add: a field", row(meaning=" ")),
                             ("Add: a field", row(fluent="Add")), ("another meaning", row(meaning="something else")),
                             ("another codepoint", row(codepoint=None)), ("no name in C", row(c="IM_ICON_ADD); evil(")), ("no name in C", row(c=7)),
                             ("another shape", lambda i: (i / "index.json").write_text("{}")),
                             ("is not in index.json", lambda i: (i / "manifest.json").write_text('[{"name": "Nobody"}]')),
                             ("is not in index.json", lambda i: (i / "manifest.json").write_text('[{"name": ["Add"]}]')),
                             ("is not in manifest.json", lambda i: (i / "manifest.json").write_text("[]")),
                             ("is no symbol", lambda i: (i / "legacy-aliases.json").write_text('{"U+E001": "Nobody"}')),
                             ("is no symbol", lambda i: (i / "legacy-aliases.json").write_text('{"x": "Add"}'))):
            with self.subTest(text):
                self.bad(text, change)
        self.sdk.rows[0]["codepoint"] = "U+E74E"
        self.sdk.commit()
        self.refused("have one code point")


class Drift(Case):
    def setUp(self):
        super().setUp()
        self.sdk.commit()
        self.sync()
        self.keep()
        self.right = self.files()
        self.top = self.home / "symbols"
        self.outside = self.temp / "outside"
        self.outside.mkdir()
        (self.outside / "Add.svg").write_text("mine")

    def repaired(self, *names):
        subject = self.sync()
        self.assertIn(f"{len(names)} drifted put back", subject)
        self.assertEqual(sorted(f"drift: {n}" for n in names), self.log[:-1])
        self.assertEqual(self.right, self.files())
        self.assertFalse(self.top.is_symlink() or any(p.is_symlink() for p in self.top.rglob("*")))
        self.assertEqual("mine", (self.outside / "Add.svg").read_text())
        self.assertEqual(["Add.svg"], os.listdir(self.outside))
        self.assertIsNone(self.sync())

    def test_edit_deletion_and_strays(self):
        (self.top / "regular/Add.svg").write_text("edited")
        (self.top / "index.json").unlink()
        (self.top / "regular/Stray.svg").write_text("x")
        (self.top / "notes").mkdir()
        (self.top / "regular/Save.svg").chmod(0o755)
        self.repaired("regular/Add.svg: changed", "index.json: missing", "regular/Stray.svg: does not belong here", "notes: does not belong here",
                      "regular/Save.svg: changed")

    def test_links_are_never_followed(self):
        (self.top / "regular/Add.svg").unlink()
        (self.top / "regular/Add.svg").symlink_to(self.outside / "Add.svg")
        (self.top / "index.json").unlink()
        (self.top / "index.json").symlink_to("nowhere")
        self.repaired("regular/Add.svg: a link or a folder, not a plain file", "index.json: a link or a folder, not a plain file")
        shutil.rmtree(self.top / "filled")
        (self.top / "filled").symlink_to(self.outside)
        self.repaired("filled: does not belong here", "filled/Save.svg: missing", "filled/Save.20.svg: missing")
        shutil.rmtree(self.top)
        self.top.symlink_to(self.outside)
        self.repaired("symbols: not a folder")

    def test_nothing_is_looked_up_through_a_linked_folder(self):
        shutil.rmtree(self.top)
        self.top.symlink_to(self.outside)
        looked, lstat = [], Path.lstat
        with mock.patch.object(Path, "lstat", lambda path: looked.append(path) or lstat(path)):
            sync.remembered(self.top.parent)
        self.assertEqual([], [p for p in looked if self.top in p.parents])

    def test_the_record_itself(self):
        path = self.top / "sync.json"
        state = json.loads(path.read_text())
        for damaged in (json.dumps({**state, "commit": "0" * 40}), path.read_text()[:100], "[]", "{}"):
            with self.subTest(damaged[:20]):
                path.write_text(damaged)
                self.repaired("sync.json: changed")
        path.unlink()
        self.repaired("sync.json: missing")
        shutil.rmtree(self.top)
        self.repaired("symbols: missing")

    def test_committed_drift_and_news_at_once(self):
        (self.top / "sync.json").write_text("{}")
        (self.top / "moved.json").write_text('{"Old": "Add"}')
        self.keep()
        self.sdk.seeds["Add"] = 9
        newer = self.sdk.commit()
        self.assertIn("0 gone, 2 drawings changed", self.sync())
        self.assertIn("drift: moved.json: changed", self.log)
        self.assertEqual((newer, {}), (self.state()["commit"], self.moved()))

    def test_a_history_without_a_whole_record_is_refused(self):
        lost = self.temp / "lost"
        shutil.copytree(self.home, lost)
        shutil.rmtree(lost / ".git")
        (lost / "symbols/sync.json").write_text("{}")
        git(lost, "init", "-q", "-b", "main")
        self.keep(lost)
        self.refused("holds no whole one", lost)

    def test_a_pipe_in_place_of_the_record_does_not_hang(self):
        (self.top / "sync.json").unlink()
        os.mkfifo(self.top / "sync.json")
        self.repaired("sync.json: a link or a folder, not a plain file")


class Names(Case):
    def step(self, rows, **seeds):
        self.sdk.rows = rows
        self.sdk.seeds.update(seeds)
        self.sdk.aliases = {}
        self.sdk.commit()
        self.sync()
        self.keep()
        return self.moved()

    def test_each_kind_of_rename_and_a_removal(self):
        a, b, c, d = symbol("Code", "U+E001"), symbol("Look"), symbol("Word", fluent=["The Word"]), symbol("Gone")
        self.assertEqual({}, self.step([a, b, c, d], Code=1, Look=2, Word=3, Gone=4))
        a, b, c = symbol("Code2", "U+E001"), symbol("Look2"), symbol("Word2", fluent=["The Word"])
        self.assertEqual({"Code": "Code2", "Look": "Look2", "Word": "Word2", "Gone": None}, self.step([a, b, c], Code2=5, Look2=2, Word2=6))
        self.assertIn("gone: Look -> Look2", self.log)
        # renamed again, one gone after its rename, and a name that comes back
        names = self.step([symbol("Code3", "U+E001"), symbol("Look"), symbol("Gone")], Code3=5, Look=2, Gone=4)
        self.assertEqual({"Code": "Code3", "Code2": "Code3", "Look2": "Look", "Word": None, "Word2": None}, names)

    def test_a_sign_that_fits_several(self):
        self.step([symbol("One"), symbol("Twin"), symbol("Pair"), symbol("Word", fluent=["W"])], One=1, Twin=1, Pair=2, Word=3)
        names = self.step([symbol("Uno"), symbol("Twin"), symbol("PairA"), symbol("PairB"), symbol("V", fluent=["W"]), symbol("X", fluent=["W"])],
                          Uno=1, PairA=2, PairB=2, V=4, X=5)
        self.assertEqual({"One": "Uno", "Pair": None, "Word": None}, names)

    def test_many_renames_at_once_are_quick(self):
        self.step([symbol(f"Old{n}") for n in range(300)], **{f"Old{n}": n + 1 for n in range(300)})
        start = time.process_time()
        names = self.step([symbol(f"New{n}") for n in range(300)], **{f"New{n}": n + 1 for n in range(300)})
        self.assertEqual({f"Old{n}": f"New{n}" for n in range(300)}, names)
        self.assertLess(time.process_time() - start, 5)

    def test_a_code_point_goes_before_a_drawing(self):
        self.step([symbol("Old", "U+E001"), symbol("Other", "U+E002")], Old=1, Other=2)
        self.assertEqual({"Old": "ByCode"}, self.step([symbol("ByCode", "U+E001"), symbol("ByLook", "U+E003"), symbol("Other", "U+E002")], ByCode=8, ByLook=1))

    def test_masks_named_after_the_symbol_do_not_hide_a_rename(self):
        one, two = (f'<mask id="{n}16f1"/><g mask="url(#{n}16f1)"/>'.encode() for n in ("AddLine2", "Plus"))
        self.assertEqual(sync.strip(one, "AddLine2"), sync.strip(two, "Plus"))

    def test_old_names_come_back_from_history(self):
        self.step([symbol("Old"), symbol("Stay")], Old=1, Stay=2)
        self.step([symbol("New"), symbol("Stay")], New=1)
        for text in ('{"Invented": "Stay"}', "broken", None):
            path = self.home / "symbols/moved.json"
            path.write_text(text) if text else path.unlink()
            self.keep()  # someone committed it, twice
            self.keep()
            self.sync()
            self.assertEqual({"Old": "New"}, self.moved())


class Stops(Case):
    """A run that is killed or fails, at each step of writing, on a first copy and over an old one."""

    def steps(self):
        real = sync.exchange
        yield "write", mock.patch.object(Path, "write_bytes", Stops.half)
        yield "exchange", mock.patch.object(sync, "exchange", self.stop)
        yield "rename", mock.patch.object(os, "rename", self.stop)
        yield "after", mock.patch.object(sync, "exchange", lambda *a: (real(*a), self.stop()))

    @staticmethod
    def half(path, data):
        with open(path, "wb") as file:
            file.write(data[:len(data) // 2] if path.name == "Save.svg" else data)
        if path.name == "Save.svg":
            raise Stops.kind(errno.ENOSPC, "No space left on device") if Stops.kind is OSError else Stops.kind()

    def stop(self, *_):
        raise OSError(errno.ENOSPC, "No space left on device") if Stops.kind is OSError else Stops.kind()

    def test_an_old_or_a_new_copy_and_never_a_mixture(self):
        self.sdk.commit()
        first = self.temp / "first"
        shutil.copytree(self.home, first)
        self.sync()
        self.keep()
        old = self.files()
        self.sdk.seeds["Add"] = 9
        self.sdk.commit()
        shutil.copytree(self.home, self.temp / "done")
        self.sync(self.temp / "done")
        new = self.files(self.temp / "done")
        self.assertNotEqual(old, new)
        for kind in (OSError, KeyboardInterrupt):
            Stops.kind = kind
            for start, before in ((self.home, old), (first, {})):
                for name, patch in self.steps():
                    with self.subTest(kind=kind.__name__, step=name, first=not before):
                        home = Path(tempfile.mkdtemp(dir=self.temp)) / "home"
                        shutil.copytree(start, home)
                        try:
                            with patch:
                                self.sync(home)
                            hit = False
                        except (sync.Refused, KeyboardInterrupt) as stopped:
                            hit = True
                            if kind is OSError:
                                self.assertIn("No space left", str(stopped))
                        self.assertEqual(hit, name not in (("rename",) if before else ("exchange", "after")))
                        self.assertIn(self.files(home), (before, new))
                        self.sync(home)
                        self.assertEqual(new, self.files(home))
                        self.assertEqual([], [p.name for p in (home / "build").iterdir()])

    def test_a_second_run_waits(self):
        with sync.locked(self.home):
            with self.assertRaises(sync.Refused):
                with sync.locked(self.home, wait=0.3):
                    pass
            entered = []

            def second():
                with sync.locked(self.home, wait=20):
                    entered.append(time.monotonic())
            other = threading.Thread(target=second)
            other.start()
            time.sleep(0.5)
            self.assertEqual([], entered)
        other.join(20)
        self.assertEqual(1, len(entered))

    def test_a_refusal_is_exit_2(self):
        code = "import sys; sys.path.insert(0, 'tools'); import sync; sync.sync = lambda *a: (_ for _ in ()).throw(sync.Refused('why')); sys.argv = ['x']; sys.exit(sync.main())"
        done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual((2, "refused: why\n"), (done.returncode, done.stderr))


    def test_the_map_of_the_family_and_the_sync_say_the_same(self):
        agreed, file = sync.agreed, self.temp / "family.json"
        row = {"name": "symbols", "owner": sync.SDK, "here": ["symbols/"]}
        for rows, good in (([row], True), ([], False), ([row, row], False), ([{**row, "owner": "x/y"}], False), ([{**row, "here": ["drawings/"]}], False), ("no", False)):
            file.write_text(json.dumps({"rows": rows}))
            with contextlib.nullcontext() if good else self.assertRaisesRegex(sync.Refused, "says something else"):
                agreed(self.temp, "symbols", sync.SDK, ["symbols/"])


class Push(Case):
    def setUp(self):
        super().setUp()
        shutil.copy(ROOT / "family.json", self.home)
        self.sdk.commit()
        self.sync()
        self.keep()
        self.origin = self.temp / "origin.git"
        git(self.temp, "clone", "-q", "--bare", str(self.home), str(self.origin))
        self.a, self.b = self.clone("a"), self.clone("b")
        self.sdk.seeds["Add"] = 9
        self.newer = self.sdk.commit()

    def clone(self, name):
        git(self.temp, "clone", "-q", str(self.origin), name)
        git(self.temp / name, "config", "user.email", "t@example.com")
        git(self.temp / name, "config", "user.name", name)  # or two clones would make the very same commit
        (self.temp / name / "build").mkdir(exist_ok=True)
        return self.temp / name

    def push(self, home, ask=None):
        return sync.push(home, str(self.sdk.place), ask or self.sdk.ask, self.log.append)

    def count(self):
        return int(git(self.origin, "rev-list", "--count", "main"))

    def test_the_counts_of_the_readme_come_with_the_symbols(self):
        names = ("badges", "family", "pictures", "counts")
        (self.a / "README.md").write_text("mine\n" + "".join(f"<!-- made:{n} -->\n<!-- /made:{n} -->\n" for n in names))
        (self.a / "family.json").write_text((ROOT / "family.json").read_text())
        git(self.a, "add", "README.md", "family.json")
        git(self.a, "commit", "-qm", "a readme")
        git(self.a, "push", "-q", "origin", "HEAD:main")
        self.assertTrue(self.push(self.a))
        text = git(self.origin, "show", "main:README.md")
        many = len(json.loads(git(self.origin, "show", "main:symbols/index.json")))
        self.assertTrue(text.startswith("mine\n"))
        self.assertIn(f"**{many} symbols, ", text)
        self.assertIsNone(self.push(self.a))

    def test_a_row_that_changed_on_main_stops_the_sync_there(self):
        """This checkout still has the old row: what counts is the one beside the files that would be written."""
        data = json.loads((self.b / "family.json").read_text())
        next(r for r in data["rows"] if r["name"] == "symbols")["owner"] = "rizonesoft/Other"
        (self.b / "family.json").write_text(json.dumps(data))
        git(self.b, "commit", "-qam", "another owner")
        git(self.b, "push", "-q", "origin", "HEAD:main")
        before = self.count()
        with self.assertRaisesRegex(sync.Refused, "says something else"):
            self.push(self.a)
        self.assertEqual(before, self.count())

    def recorded(self):
        return json.loads(git(self.origin, "show", "main:symbols/sync.json"))["commit"]

    def between(self, act, ask=None):
        """push(), with `act` done by someone else just before the first commit leaves."""
        real, done = sync.run, []

        def run(*command, **more):
            if command[:2] == ("git", "push") and not done:
                done.append(1)
                act()
            return real(*command, **more)
        with mock.patch.object(sync, "run", run):
            return self.push(self.a, ask)

    def test_one_commit_with_symbols_alone(self):
        start = self.count()
        pushed = self.push(self.a)
        self.assertEqual(pushed, git(self.origin, "rev-parse", "main"))
        self.assertEqual({"symbols"}, {p.split("/")[0] for p in git(self.origin, "show", "--format=", "--name-only", "main").splitlines()})
        self.assertIsNone(self.push(self.b))
        self.assertIsNone(self.push(self.a))
        self.assertEqual((start + 1, self.newer), (self.count(), self.recorded()))
        self.assertEqual([], [p.name for p in (self.a / "build").iterdir()])
        self.assertEqual(1, len(git(self.a, "worktree", "list").splitlines()))

    def test_a_race_over_the_same_batch(self):
        start = self.count()
        self.assertIsNone(self.between(lambda: self.push(self.b)))
        self.assertEqual((start + 1, self.newer), (self.count(), self.recorded()))

    def test_an_older_batch_never_takes_a_newer_one_back(self):
        older, last = {name: list(runs) for name, runs in self.sdk.runs.items()}, self.newer
        self.sdk.seeds["Add"] = 10
        newest = self.sdk.commit()

        def stale(path):  # GitHub answers this runner with what it knew before the newest batch
            if "/runs?" in path:
                return {"workflow_runs": older[path.split("/")[2]]}
            found = self.sdk.ask(path)
            return found[[c["sha"] for c in found].index(last):] if path.startswith("commits?") else found
        self.assertIsNone(self.between(lambda: self.push(self.b), stale))
        self.assertEqual(newest, self.recorded())

    def test_a_commit_of_someone_else_stays(self):
        def other():
            (self.b / "note").write_text("x")
            self.keep(self.b)
            git(self.b, "push", "-q", "origin", "main")
        self.assertTrue(self.between(other))
        self.assertEqual("x", git(self.origin, "show", "main:note"))
        self.assertEqual(self.newer, self.recorded())

    def test_a_lost_answer_makes_no_second_commit(self):
        real, start = sync.run, self.count()

        def run(*command, **more):
            out = real(*command, **more)
            if command[:2] == ("git", "push"):
                raise sync.Refused("the connection was lost")
            return out
        with mock.patch.object(sync, "run", run):
            self.assertEqual(self.push(self.a), git(self.origin, "rev-parse", "main"))
        self.assertEqual(start + 1, self.count())

    def test_a_refused_push_is_refused(self):
        hook = self.origin / "hooks/pre-receive"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        with self.assertRaises(sync.Refused):
            self.push(self.a)
        self.assertEqual([], [p.name for p in (self.a / "build").iterdir()])

    def test_the_work_of_the_operator_is_untouched(self):
        (self.a / "mine").write_text("unpushed")
        self.keep(self.a)
        (self.a / "staged").write_text("staged")
        git(self.a, "add", "staged")
        (self.a / "symbols/regular/Add.svg").write_text("local edit")
        (self.a / "build/sync-tree").mkdir()  # left by a run that was killed
        before = git(self.a, "rev-parse", "HEAD"), git(self.a, "status", "--porcelain"), git(self.a, "diff", "--cached")
        self.assertTrue(self.push(self.a))
        self.assertEqual(before, (git(self.a, "rev-parse", "HEAD"), git(self.a, "status", "--porcelain"), git(self.a, "diff", "--cached")))
        self.assertNotIn("mine", git(self.origin, "ls-tree", "--name-only", "main").split())

    def test_drift_on_main_is_put_back(self):
        self.sdk.runs["build.yml"][0]["conclusion"] = "failure"
        (self.b / "symbols/regular/Add.svg").write_text("edit")
        self.keep(self.b)
        git(self.b, "push", "-q", "origin", "main")
        self.assertTrue(self.push(self.a))
        self.assertEqual((self.home / "symbols/regular/Add.svg").read_text().strip(), git(self.origin, "show", "main:symbols/regular/Add.svg"))


class Here(unittest.TestCase):
    def test_the_copy_in_this_repository_is_whole(self):
        state, names = sync.whole((ROOT / "symbols/sync.json").read_bytes(), (ROOT / "symbols/moved.json").read_bytes())
        digests = {**state["files"], "sync.json": sync.digest(sync.canonical(state))}
        self.assertEqual([], sync.differences(ROOT / "symbols", digests))
        index = sync.rows({"index.json": (ROOT / "symbols/index.json").read_bytes()})
        self.assertFalse(set(names) & set(index))
        self.assertLessEqual({to for to in names.values() if to}, set(index))


if __name__ == "__main__":
    unittest.main()
