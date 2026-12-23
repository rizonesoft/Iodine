"""tools/family.py asks the SDK's own tool, and tools/drift.py holds its answer against what is done here."""
import contextlib
import copy
import io
import json
import os
import re
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from sdk import git
from test_drift import MEMBERS, ROWS, Whole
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
LIVE = next(i for i, r in enumerate(ROWS) if r["kind"] == "live")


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
        self.assertEqual(([[r, "in step", ""] for r in ROWS], MEMBERS), self.ask())
        own = self.temp / "own.json"
        own.write_text(json.dumps({**self.data, "rows": ROWS[:2]}))
        self.assertEqual(2, len(self.ask(own=own)[0]))

    def test_no_secret_goes_with_it(self):
        with mock.patch.dict(os.environ, {"GH_TOKEN": "t0ken", "SOMETHING": "t0ken", "PYTHONPATH": "/t0ken"}):
            rows, _ = self.ask('return "behind", json.dumps(dict(os.environ))')
        self.assertNotIn("t0ken", rows[0][2])
        self.assertNotEqual(str(Path.home()), json.loads(rows[0][2])["HOME"])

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
        for said in (None, [], {"rows": []}, {"rows": [[]], "members": []}, {"rows": [[{**ROWS[0], "consumer": "Sudoku"}, "in step", ""]], "members": []}, {"rows": [[ROWS[0], ["in step"], ""]], "members": []}):
            with self.assertRaises(Unreached, msg=said):
                family.shaped(said)

    def test_what_hangs_is_ended_with_everything_it_started(self):
        mark, begun = self.temp / "child", time.monotonic()
        with self.assertRaisesRegex(Unreached, "within 2 seconds"):
            self.ask(f"open({str(mark)!r}, 'a').write(str(subprocess.Popen(['sleep', '60']).pid) + '\\n'); time.sleep(60)", patience=2)
        self.assertLess(time.monotonic() - begun, 30)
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
        for word, code in (("in step", 0), ("behind", 1)):
            with mock.patch.object(family, "ask", return_value=([[ROWS[0], word, "a\x1b[2Jb"]], [])), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(code, family.main([]))
            self.assertIn(word, out.getvalue())
            self.assertNotIn("\x1b", out.getvalue())
        with mock.patch.object(family, "ask", return_value=([], [])):
            self.assertEqual(1, family.main([]))


class Compared(Whole):
    def look(self, change=lambda rows, members: None):
        rows, members = [[dict(r), "in step", ""] for r in ROWS], copy.deepcopy(MEMBERS)
        change(rows, members)
        self.at.kin = lambda: (rows, members)
        return drift.of_family(self.at)

    def test_equal_lists_say_nothing(self):
        self.assertEqual([], self.look())
        self.assertEqual(20, len(ROWS))

    def test_a_row_of_each_kind_that_is_gone_or_another_one_is_named(self):
        for kind in ("copy", "made", "live", "docs"):
            at = next(i for i, r in enumerate(ROWS) if r["kind"] == kind)
            to = ROWS[at]["to"]
            (gone,) = self.look(lambda rows, _: rows.pop(at))
            self.assertIn(f"has no row for {to}", gone.what)
            other, missing = sorted(self.look(lambda rows, _: rows[at][0].update({"from": "elsewhere"})), key=lambda f: "no row" in f.what)
            self.assertIn("elsewhere", other.what)
            self.assertIn(f"has no row for {to}", missing.what)
            (twice,) = self.look(lambda rows, _: rows.append(rows[at]))
            self.assertIn(f"has 2 rows for {to}", twice.what)
            self.assertEqual({"person"}, {f.how for f in (gone, other, missing, twice)})
        (more,) = self.look(lambda rows, _: rows.append([{"kind": "copy", "owner": "ImpossibleBrand", "consumer": "Iodine", "from": "a.png", "to": "b.png"}, "in step", ""]))
        self.assertIn("nothing here does: b.png", more.what)
        self.assertEqual(20, len(self.look(lambda rows, _: rows.clear())))

    def test_the_links_are_those_of_the_family(self):
        found = self.look(lambda _, members: members[0].update(site="https://other.example/"))
        self.assertEqual(2, len(found))
        self.assertIn("https://other.example/", found[0].what)
        (new,) = self.look(lambda _, members: members.append({"name": "Impossible New", "short": "New", "kind": "family", "site": None, "repository": None}))
        self.assertIn("Impossible New", new.what)

    def test_where_each_word_leads(self):
        for word, at, state, how in (("behind", 0, "behind", "wait"), ("behind", LIVE, "behind", "publish"), ("changed", 0, "changed", "again"), ("missing", LIVE, "changed", "again"), ("gone", 0, "changed", "again"), ("unreachable", 0, "unreachable", "")):
            (found,) = self.look(lambda rows, _: rows[at].__setitem__(slice(1, 3), [word, "why"]))
            self.assertEqual((state, how, ROWS[at]["to"]), (found.state, found.how, found.key))
            self.assertIn(f"is {word}, says Impossible SDK (why)", found.what)

    def test_an_older_website_is_published_until_the_newest_stands_there(self):
        out = self.temp / "output"
        for word, asked in (("behind", "yes"), ("in step", "")):
            rows = [[r, word if i == LIVE else "in step", ""] for i, r in enumerate(ROWS)]
            self.at.kin = lambda: (rows, MEMBERS)
            out.write_text("")
            with mock.patch.dict(os.environ, {"GITHUB_OUTPUT": str(out)}), contextlib.redirect_stdout(io.StringIO()):
                drift.main(["--repair"], self.at)
            self.assertIn(f"publish={asked}\n", out.read_text())

    def test_each_place_is_remembered_for_itself(self):
        """Runs on new machines: only the file of the memory comes with them."""
        opened, known = {}, {}

        def ask(method, path, data):
            if method == "GET":
                return [{"title": t, "number": 1, "body": b} for t, b in opened.items()]
            if data.get("state") == "closed":
                opened.clear()
            elif not path.endswith("comments"):
                opened["Drift: family"] = data["body"]

        def run(hour, **words):
            nonlocal known
            known = json.loads(json.dumps(known))
            rows = [[r, *words.get(re.sub(r"\W", "_", r["to"]), ("in step", ""))] for r in ROWS]
            self.at.kin = lambda: (rows, MEMBERS)
            found, once = drift.confirmed({"family": drift.of_family(self.at)}, known)
            known = drift.remember(known, found, hour * 3600)
            drift.issues(found, known, hour * 3600, ask, lambda _: None)
            known[drift.ONCE] = once

        a, b = "symbols_regular", "identity_icon_ico"
        run(0, **{a: ("changed", "one")})
        run(6, **{b: ("changed", "one")})             # another place: neither was seen twice in a row
        self.assertEqual({}, opened)
        run(12, **{b: ("missing", "two, in other words")})
        self.assertIn("identity/icon.ico is missing", opened["Drift: family"])
        run(18, **{b: ("changed", "three")})
        self.assertIn("(three)", opened["Drift: family"])
        run(24)
        self.assertEqual({}, opened)
        run(30, **{a: ("unreachable", "")})
        run(42, **{a: ("unreachable", ""), b: ("unreachable", "")})
        run(54, **{b: ("unreachable", "")})           # the first answered: a day has not passed for the second
        run(60, **{b: ("unreachable", "")})
        self.assertEqual({}, opened)
        run(66, **{b: ("unreachable", "")})
        self.assertIn("identity/icon.ico is unreachable", opened["Drift: family"])
        self.assertIn("Since 1970-01-02 18:00", opened["Drift: family"])

    def test_silence_of_the_whole_list_does_not_forget_a_place(self):
        one, all_of = drift.Found("unreachable", "a is unreachable", "", "a"), drift.Found("unreachable", "no answer")
        known = drift.remember({}, {"family": [one]}, 0)
        known = drift.remember(known, {"family": [all_of]}, 10)
        self.assertEqual(0, drift.remember(known, {"family": [one]}, 20)["family"]["since"])

    def test_the_first_line_of_a_guide(self):
        guide, name = self.home / "docs/use.md", "docs/use.md"
        good, words = guide.read_text(), f"{name} does not begin with the line"
        body, day = good.split("\n", 1)[1], re.search(r"reviewed=(\S+)", good)[1]
        now = lambda: [f.what for f in drift.guides(self.at) if words in f.what]
        self.assertEqual([], now())
        for bad in (body, "\n" + good, good.replace(day, "2020-01-01", 1), good.replace("site/export.js", "site/other.js", 1)):
            guide.write_text(bad)
            self.assertEqual(1, len(now()), bad[:90])
            drift.read(self.home, name)
            self.assertEqual([], now())
        guide.write_text(body)
        drift.read(self.home, name)
        self.assertEqual(body, guide.read_text().split("\n", 1)[1])
        drift.read(self.home, "CONTRIBUTING.md")
        self.assertNotIn("<!-- page:", (self.home / "CONTRIBUTING.md").read_text())

    def test_a_second_reading_on_one_day_changes_the_line_and_one_cut_off_is_seen(self):
        guide = self.home / "docs/use.md"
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
        self.assertEqual(first[1], second[1])


if __name__ == "__main__":
    unittest.main()
