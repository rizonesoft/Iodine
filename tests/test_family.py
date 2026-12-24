"""tools/family.py asks the SDK's own tool, and tools/drift.py holds its answer against what is done here."""
import contextlib
import copy
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from sdk import ROOT, git
from test_drift import MEMBERS, ROWS, Whole, well
import drift
import family
from sync import Unreached

TOOL = '''
import json, os, subprocess, sys, time
from pathlib import Path
def load(path):
    data = json.loads(Path(path).read_text())
    if data.get("bad"): raise SystemExit("error: family.json: rows[3].kind: is wrong")
    return data
class Family:
    def __init__(self, data, beside, cache): self.data = data
    def open(self, names): self.names = names
    def judge(self, row):
        %s
        return "in step", ""
'''
LIVE = ROWS[-1]
A_DAY = "2099-12-24"        # of the made-up clock: a real day comes, and then nothing changes that should. It came on 2026-12-24.


class Asked(unittest.TestCase):
    """A made-up SDK, asked as the real one is."""
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.temp = Path(place.name)
        self.sdk = self.temp / "sdk"
        for folder in ("tools", "site"):
            (self.sdk / folder).mkdir(parents=True)
        git(self.sdk, "init", "-q", "-b", "main")
        self.data = {"rows": [*ROWS, {"kind": "copy", "owner": "ImpossibleSDK", "consumer": "Sudoku", "from": "a", "to": "b"}], "members": MEMBERS}

    def ask(self, judge="pass", own=None, patience=60, **data):
        (self.sdk / "tools/family_sync.py").write_text(TOOL % judge)
        (self.sdk / "site/family.json").write_text(json.dumps({**self.data, **data}))
        git(self.sdk, "add", "-A")
        git(self.sdk, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "x")
        return family.ask(str(self.sdk), own, patience)

    def test_the_rows_of_iodine_and_no_others(self):
        self.assertEqual(([[r, well(r), ""] for r in ROWS], MEMBERS), self.ask())
        own = self.temp / "own.json"
        own.write_text(json.dumps({**self.data, "rows": ROWS[:2]}))
        self.assertEqual(2, len(self.ask(own=own)[0]))

    def test_the_website_is_never_read_from_here(self):
        """The SDK's look reads thousands of files. On 2026-12-23 GitHub then answered nobody at this address."""
        rows, _ = self.ask(f"open({str(self.temp / 'judged')!r}, 'a').write(row['kind'] + '\\n')", rows=[ROWS[0], LIVE])
        self.assertEqual([[ROWS[0], "in step", ""], [LIVE, "not looked at", ""]], rows)
        self.assertEqual("copy\n", (self.temp / "judged").read_text())

    def test_no_secret_goes_with_it(self):
        with mock.patch.dict(os.environ, {"GH_TOKEN": "t0ken", "SOMETHING": "t0ken", "PYTHONPATH": "/t0ken"}):
            rows, _ = self.ask('return "behind", json.dumps(dict(os.environ))')
        self.assertNotIn("t0ken", rows[0][2])
        self.assertNotEqual(str(Path.home()), json.loads(rows[0][2])["HOME"])

    def test_what_it_leaves_behind_goes_with_its_folder(self):
        rows, _ = self.ask("import tempfile; return 'behind', json.dumps([tempfile.mkdtemp(), os.getcwd()])")
        for place in json.loads(rows[0][2]):
            self.assertIn("/family-", place)
            self.assertFalse(Path(place).exists())

    def test_what_is_no_answer_is_never_one(self):
        for judge, words in (("sys.stderr.write('broken'); sys.stderr.flush(); os._exit(1)", "broken"), ("return 'fine', ''", "another shape"), ("return 'in step', 3", "another shape"),
                             ("return 'in step', 'x' * (1 << 20)", "too long"), ("os.write(1, b'{\"rows\"'); os._exit(0)", "the list of the family")):
            with self.assertRaisesRegex(Unreached, words):
                self.ask(judge)
        with self.assertRaisesRegex(Unreached, r"rows\[3\]"):
            self.ask(bad=True)
        with self.assertRaisesRegex(Unreached, "another shape"):
            self.ask(members=[{"name": "x"}])
        with self.assertRaises(Unreached):
            family.ask(str(self.temp / "nothing"))
        with mock.patch.object(family.tempfile, "TemporaryDirectory", side_effect=OSError(28, "No space left on device")), self.assertRaisesRegex(Unreached, "No space"):
            self.ask()
        for said in (None, [], {"rows": []}, {"rows": [[]], "members": MEMBERS}, {"rows": [[{**ROWS[0], "consumer": "Sudoku"}, "in step", ""]], "members": MEMBERS}, {"rows": [[ROWS[0], ["in step"], ""]], "members": MEMBERS},
                     {"rows": [[ROWS[0], "not looked at", ""]], "members": MEMBERS}, {"rows": [[LIVE, "in step", ""]], "members": MEMBERS}, {"rows": [[LIVE | {"from": []}, "not looked at", ""]], "members": MEMBERS}, {"rows": [[LIVE | {"from": None}, "not looked at", ""]], "members": MEMBERS},
                     {"rows": [[ROWS[0], "in step", ""]], "members": []}, {"rows": [[{k: v for k, v in ROWS[0].items() if k != "from"}, "in step", ""]], "members": MEMBERS}):
            with self.assertRaises(Unreached, msg=said):
                family.shaped(said)

    def test_what_hangs_is_ended_with_everything_it_started(self):
        mark, begun = self.temp / "child", time.monotonic()
        with self.assertRaisesRegex(Unreached, "within 2 seconds"):
            self.ask(f"open({str(mark)!r}, 'a').write(str(subprocess.Popen(['sleep', '60']).pid) + '\\n'); time.sleep(60)", patience=2)
        self.assertLess(time.monotonic() - begun, 30)
        self.gone(mark)

    def test_who_ends_this_program_ends_all_of_it(self):
        self.ask()          # the SDK stands, and its tool is written anew below
        mark, temp = self.temp / "child", self.temp / "temp"
        temp.mkdir()
        (self.sdk / "tools/family_sync.py").write_text(TOOL % f"open({str(mark)!r}, 'a').write(str(subprocess.Popen(['sleep', '60']).pid) + '\\n'); time.sleep(60)")
        git(self.sdk, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-a", "-m", "x")
        going = subprocess.Popen([sys.executable, "-c", f"import family; family.ask({str(self.sdk)!r})"], env={**os.environ, "PYTHONPATH": str(ROOT / "tools"), "TMPDIR": str(temp)}, stderr=subprocess.DEVNULL)
        self.addCleanup(going.kill)
        for _ in range(300):
            if mark.exists() and mark.read_text().endswith("\n"):
                break
            time.sleep(0.1)
        going.terminate()
        self.assertEqual(143, going.wait(30))
        self.gone(mark)
        self.assertEqual([], list(temp.iterdir()))

    def gone(self, mark):
        children = mark.read_text().split()
        self.assertTrue(children)
        for pid in children:
            for _ in range(50):
                try:
                    state = Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[0]
                except (FileNotFoundError, ProcessLookupError):
                    break
                if state == "Z":
                    break
                time.sleep(0.1)
            else:
                self.fail(f"{pid} still runs")

    def test_the_table_is_told_and_only_a_whole_one_is_good(self):
        for word, code in (("in step", 0), ("not looked at", 0), ("behind", 1)):
            with mock.patch.object(family, "ask", return_value=([[ROWS[0] if word != "not looked at" else LIVE, word, "a\x1b[2Jb"]], [])), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(code, family.main([]))
            self.assertIn(f"{word} ", out.getvalue())          # the next column stands apart
            self.assertNotIn("\x1b", out.getvalue())
        with mock.patch.object(family, "ask", return_value=([], [])):
            self.assertEqual(1, family.main([]))


class Compared(Whole):
    def look(self, change=lambda rows, members: None):
        rows, members = [[dict(r), well(r), ""] for r in ROWS], copy.deepcopy(MEMBERS)
        change(rows, members)
        self.at.kin = lambda: (rows, members)
        return drift.of_family(self.at)

    def test_equal_lists_say_nothing(self):
        self.assertEqual([], self.look())
        self.assertEqual(20, len(ROWS))

    def test_a_row_of_each_kind_that_is_gone_or_another_one_is_named(self):
        for kind in ("copy", "made", "docs"):
            at = next(i for i, r in enumerate(ROWS) if r["kind"] == kind)
            to = ROWS[at]["to"]
            (gone,) = self.look(lambda rows, _: rows.pop(at))
            self.assertIn(f"has no row for {to}", gone.what)
            self.assertEqual(ROWS[at], json.loads(gone.what[gone.what.index("{"):]))
            other, missing = sorted(self.look(lambda rows, _: rows[at][0].update({"from": "elsewhere"})), key=lambda f: "no row" in f.what)
            self.assertIn("elsewhere", other.what)
            self.assertIn(f"has no row for {to}", missing.what)
            (more,) = self.look(lambda rows, _: rows.append([{**ROWS[at], "to": "b.md"}, "in step", ""]))
            self.assertIn(f"nothing here does: b.md, {kind}", more.what)
            self.assertEqual({"person"}, {f.how for f in (gone, other, missing, more)})
        weaker, missing = sorted(self.look(lambda rows, _: rows[0][0].update(part=True)), key=lambda f: "no row" in f.what)
        self.assertIn("part: true", weaker.what)
        self.assertEqual(20, len(self.look(lambda rows, _: rows.clear())))

    def test_the_row_of_the_website_is_held_with_all_it_says(self):
        to = "https://iodine.impossibleos.co/"
        (gone,) = self.look(lambda rows, _: rows.pop())
        self.assertEqual((to, "person"), (gone.key, gone.how))
        self.assertIn(f"has no row for {to}, live from Iodine, record: true, turns: 500", gone.what)
        for other, words in ((LIVE | {"turns": 50}, "turns: 50"), ({k: v for k, v in LIVE.items() if k != "record"} | {"names": ["tools/website.py"]}, "names: ")):
            both = self.look(lambda rows, _: rows.__setitem__(-1, [other, "not looked at", ""]))
            self.assertEqual([(to, "person")] * 2, [(f.key, f.how) for f in both])
            self.assertTrue(any("nothing here does" in f.what and words in f.what for f in both), both)

    def test_the_issue_of_a_missing_row_names_the_row_and_whom_to_ask(self):
        opened, run = self.runs()
        run(0, lost=LIVE["to"])
        self.assertEqual([f"Drift: family: {LIVE['to']}"], list(opened))
        said = opened[f"Drift: family: {LIVE['to']}"]
        self.assertIn("helio ask impossible/apps", said)
        self.assertEqual(LIVE, json.loads(said[said.index('{"'):said.index("}") + 1]))      # as it is asked for, every field
        run(6)
        self.assertEqual({}, opened)

    def test_the_links_are_those_of_the_family(self):
        found = self.look(lambda _, members: members[0].update(site="https://other.example/"))
        self.assertEqual(2, len(found))
        self.assertIn("https://other.example/", found[0].what)
        (new,) = self.look(lambda _, members: members.append({"name": "Impossible New", "short": "New", "kind": "family", "site": None, "repository": None}))
        self.assertIn("Impossible New", new.what)

        (namesake,) = self.look(lambda _, members: members.append({"name": "Impossible Other", "short": "Iodine", "kind": "family", "site": "https://other.example/", "repository": "https://github.com/rizonesoft/Other"}))
        self.assertIn("Impossible Other", namesake.what)
        links = drift.readme.family(self.home)
        with mock.patch.object(drift.readme, "family", return_value=links + links[:1]):
            (twice,) = self.look()
        self.assertEqual((f"link to {links[0]['name']}", "person"), (twice.key, twice.how))

    def test_each_link_has_an_issue_of_its_own(self):
        opened, run = self.runs()
        one, two = (m["name"] for m in [m for m in MEMBERS if m["kind"] == "family" and m["short"] != "Iodine"][:2])
        other = lambda *names: [{**m, "site": "https://other.example/"} if m["name"] in names else m for m in MEMBERS]
        titles = [f"Drift: family: link to {name}" for name in (one, two)]
        run(0, members=other(one, two))
        self.assertEqual(sorted(titles), sorted(opened))
        run(6, members=other(two))
        self.assertEqual(titles[1:], list(opened))
        run(12)
        self.assertEqual({}, opened)

    def test_where_each_word_leads(self):
        for word, at, state, how in (("behind", 0, "behind", "wait"), ("changed", 0, "changed", "again"), ("missing", 1, "changed", "again"), ("gone", 0, "changed", "again"), ("unreachable", 0, "unreachable", "")):
            (found,) = self.look(lambda rows, _: rows[at].__setitem__(slice(1, 3), [word, "why"]))
            self.assertEqual((state, how, ROWS[at]["to"]), (found.state, found.how, found.key))
            self.assertIn(f"is {word}, says Impossible SDK (why)", found.what)

    def runs(self):
        """(issues by title, run): each run is on a new machine, and only the file of the memory comes with it."""
        opened, known = {}, {}

        def ask(method, path, data):
            if method == "GET":
                return [{"title": t, "number": n, "body": b} for n, (t, b) in enumerate(opened.items())]
            if path == "issues":
                self.assertNotIn(data["title"], opened)
                opened[data["title"]] = data["body"]
            elif data.get("state") == "closed":
                del opened[list(opened)[int(path.split("/")[1])]]
            elif not path.endswith("comments"):
                opened[list(opened)[int(path.split("/")[1])]] = data["body"]

        def run(hour, forget=False, silent=False, members=MEMBERS, lost=None, **words):
            nonlocal known
            known = {} if forget else json.loads(json.dumps(known))
            rows = [[r, *words.get(re.sub(r"\W", "_", r["to"]), (well(r), ""))] for r in ROWS if r["to"] != lost]
            self.at.kin = lambda: (rows, members)
            found = {"family": [drift.Found("unreachable", "no answer")] if silent else drift.of_family(self.at)}
            found, once = drift.confirmed(found, known)
            found = drift.apart(found, known)
            known = drift.remember(known, found, hour * 3600)
            drift.issues(found, known, hour * 3600, ask, lambda _: None)
            known[drift.ONCE] = once
        return opened, run

    def test_a_difference_has_to_be_there_twice_and_is_told_of_its_own_place(self):
        opened, run = self.runs()
        a, b = "symbols_regular", "identity_icon_ico"
        run(0, **{a: ("changed", "one")})
        run(6, **{b: ("changed", "one")})             # another place: neither was seen twice in a row
        self.assertEqual({}, opened)
        run(12, **{b: ("missing", "in other words")})
        self.assertEqual(["Drift: family: identity/icon.ico"], list(opened))
        run(18, **{b: ("changed", "`three`")})
        self.assertIn("( three )", opened["Drift: family: identity/icon.ico"])
        self.assertIn("tools/family.py", opened["Drift: family: identity/icon.ico"])
        run(24, silent=True)                         # nobody looked: the fault still stands
        run(30, **{b: ("unreachable", "")})
        self.assertIn("( three )", opened["Drift: family: identity/icon.ico"])
        run(36)
        self.assertEqual({}, opened)

    def test_silence_counts_its_day_for_each_place_and_ends_for_each(self):
        opened, run = self.runs()
        a, b, silent = "symbols_regular", "identity_icon_ico", ("unreachable", "")
        run(0, **{a: silent})
        run(18, **{a: silent, b: silent})
        run(24, **{a: silent, b: silent})
        self.assertEqual(["Drift: family: symbols/regular"], list(opened))
        run(30, **{b: silent})
        self.assertEqual({}, opened)
        run(36, silent=True)                         # the whole list is silent, and so is each place in it
        run(42, **{b: silent})
        self.assertEqual(["Drift: family: identity/icon.ico"], list(opened))
        self.assertIn("Since 1970-01-01 18:00", opened["Drift: family: identity/icon.ico"])
        run(48, forget=True, silent=True)
        self.assertEqual(1, len(opened))
        run(54, forget=True)                         # a lost memory does not keep an issue open
        self.assertEqual({}, opened)

    def test_the_first_line_of_a_guide(self):
        guide, name = self.home / "docs/use.md", "docs/use.md"
        good, words = guide.read_text(), f"{name} does not begin with the line"
        body, day = good.split("\n", 1)[1], re.search(r"reviewed=(\S+)", good)[1]
        now = lambda: [f.what for f in drift.guides(self.at) if words in f.what]
        self.assertEqual([], now())
        for bad in (body, "\n" + good, good.replace(day, "2020-01-01", 1), good.replace("site/export.js", "site/other.js", 1), good.split("\n")[0] + "\n\n" + good, good.replace(" -->\n", " -->\r\n", 1), good.replace(" -->", "-->", 1), good.replace(" -->", "", 1)):
            guide.write_text(bad)
            self.assertEqual(1, len(now()), bad[:90])
            drift.read(self.home, name)
            self.assertEqual([], now())
            self.assertEqual((1, body), (guide.read_text().count("<!-- page:"), guide.read_text().split("\n", 1)[1]))
        guide.write_text(body)
        drift.read(self.home, name)
        self.assertEqual(body, guide.read_text().split("\n", 1)[1])
        example = "\r\n" + body + '\n```html\n<!-- page: sources="a" reviewed=2020-01-01 -->\n```\n'
        guide.write_bytes((good.split("\n")[0] + "\n" + example).encode())
        self.assertEqual([], now())
        drift.read(self.home, name)
        self.assertEqual(example.encode(), guide.read_bytes().split(b"\n", 1)[1])
        drift.read(self.home, "CONTRIBUTING.md")
        self.assertNotIn("<!-- page:", (self.home / "CONTRIBUTING.md").read_text())

    def test_a_second_reading_on_one_day_changes_the_line_and_one_cut_off_is_seen(self):
        clock = mock.patch.object(drift.time, "strftime", lambda *_: A_DAY)
        clock.start()
        self.addCleanup(clock.stop)
        guide = self.home / "docs/use.md"
        drift.read(self.home, "docs/use.md")
        before = guide.read_text()
        (self.home / "site/export.js").write_text("// other\n")
        real, moved = Path.replace, []

        def replace(path, to):
            if moved:
                raise OSError("cut off")
            moved.append(to)
            return real(path, to)
        with mock.patch.object(Path, "replace", replace), self.assertRaises(OSError):
            drift.read(self.home, "docs/use.md")
        self.assertTrue([f for f in drift.guides(self.at) if "does not begin" in f.what])
        drift.read(self.home, "docs/use.md")
        self.assertFalse([f for f in drift.guides(self.at) if f.what.startswith("docs/use.md")])
        first, second = (t.split("\n", 1) for t in (before, guide.read_text()))
        self.assertNotEqual(first[0], second[0])
        self.assertTrue(f"reviewed={A_DAY} " in first[0] and f"reviewed={A_DAY} " in second[0])
        self.assertEqual(first[1], second[1])

    def test_the_sdk_takes_the_second_reading_of_a_day_for_the_newest(self):
        """changed_since in tools/site/pages.py of Impossible SDK, 8a4589b7, asks git these two questions."""
        source, days = "site/export.js", iter(range(8, 20))
        clock = mock.patch.object(drift.time, "strftime", lambda *_: A_DAY)
        clock.start()
        self.addCleanup(clock.stop)
        ask = lambda *words: git(self.home, *words).strip()

        def commit():
            when = f"{A_DAY}T{next(days):02}:00:00Z"
            with mock.patch.dict(os.environ, {"GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}):
                git(self.home, "add", "-A")
                git(self.home, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "x")

        def changed():
            read = [ask("log", "-1", "--format=%H", *how, "--", "docs/use.md") for how in (["--pickaxe-regex", "-S", f'reviewed="?{A_DAY}'], [f"--before={A_DAY}T23:59:59"])]
            return ask("diff", "--name-only", ask("log", "-1", "--topo-order", "--format=%H", *filter(None, read), "--", "docs/use.md"), "--", source)
        if not (self.home / ".git").exists():
            git(self.home, "init", "-q", "-b", "main")
        drift.read(self.home, "docs/use.md")
        commit()
        self.assertEqual("", changed())
        (self.home / source).write_text("// other\n")
        commit()
        self.assertEqual(source, changed())
        drift.read(self.home, "docs/use.md")
        commit()
        self.assertEqual("", changed())


if __name__ == "__main__":
    unittest.main()
