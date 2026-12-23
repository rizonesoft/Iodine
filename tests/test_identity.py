"""The icon: taken from Impossible Brand, and shown by every shortcut."""
import base64
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import identity
import shortcuts
from sync import Refused


class Files(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.root = Path(place.name)
        (self.root / "identity").mkdir()
        (self.root / "identity/README.md").write_text("words")
        self.brand = {there: (ROOT / "identity" / name).read_bytes() for name, there in identity.FILES.items()}

    def test_what_is_here_is_what_the_record_names(self):
        self.assertEqual([], identity.changed(ROOT))

    def test_taken_and_an_edit_a_loss_and_a_stray_file_are_seen(self):
        identity.put(self.root, identity.taken(self.brand.__getitem__), {"commit": "a" * 40})
        self.assertEqual([], identity.changed(self.root))
        self.assertEqual("words", (self.root / "identity/README.md").read_text())
        (self.root / "identity/icon.ico").write_bytes(b"other")
        (self.root / "identity/icon.svg").unlink()
        (self.root / "identity/stray.png").touch()
        self.assertEqual(["icon.ico", "icon.svg", "stray.png"], identity.changed(self.root))

    def test_a_wrong_file_is_refused_and_nothing_changes(self):
        for there, data in (("icon.ico", b"text"), ("banner-dark.png", b""), ("icon/icon.svg", b'<svg onload="x()"></svg>'), ("icon/icon.svg", b'<svg ><script>1</script></svg>')):
            with self.subTest(there, data=data), self.assertRaisesRegex(Refused, there):
                identity.taken({**self.brand, there: data}.__getitem__)


class Shortcuts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.want = shortcuts.wanted()
        with tempfile.TemporaryDirectory() as place:
            cls.icons = {}
            for name, (how, mark) in shortcuts.LINKS.items():
                out = Path(place) / "x.ico"
                subprocess.run([sys.executable, ROOT / "scripts/campaign-icon.py", "badge" if how == "frames" else how, ROOT / "identity/icon.ico", mark, out], check=True, capture_output=True)
                cls.icons[name] = base64.b64encode(out.read_bytes()).decode()

    @staticmethod
    def starting(name, folder=ROOT, distro="Ubuntu"):
        program, words = shortcuts.STARTS[name]
        return {"target": "C:\\Programs\\" + program, "words": f"& 'wsl.exe' '-d' '{distro}' '--cd' '{folder}' '--exec' {words} x"}

    def there(self):
        return {"desktop": "D", "links": [{"name": n, "folder": "D", "icon": "x.ico", "data": self.icons[n], **self.starting(n)} for n in self.want if n != shortcuts.RUNNER]}

    def test_each_kind_of_fault_is_named(self):
        self.assertEqual(6, len(self.want))
        there = self.there()
        self.assertEqual([f"{shortcuts.RUNNER}: not on the desktop"], shortcuts.wrong(there, self.want, "Ubuntu"))
        first, second = there["links"][:2]
        first["data"] = second["data"]
        there["links"].append({**second, "folder": "D/Impossible Runners"})
        there["links"].append({**second, "name": shortcuts.TITLE + " old"})
        said = "\n".join(shortcuts.wrong(there, self.want))
        for part in (f"{first['name']}: shows another icon", f"{second['name']}: there 2 times", "old: a shortcut this project does not write"):
            self.assertIn(part, said)

    def test_the_right_icon_on_something_else_is_found(self):
        name = shortcuts.TITLE + " - Watch run"
        for other in (self.starting(shortcuts.TITLE + " - Stop run"), self.starting(name, "/home/x/Other"), self.starting(name, f"{ROOT}2"), self.starting(name, distro="Debian"),
                      {**self.starting(name), "target": "C:\\cmd.exe"}, {**self.starting(name), "words": self.starting(name)["words"].replace("attach", "attach-other")}):
            there = self.there()
            next(l for l in there["links"] if l["name"] == name).update(other)
            with self.subTest(other):
                self.assertIn(f"{name}: starts something else", shortcuts.wrong(there, self.want, "Ubuntu"))

    def test_a_run_that_fails_half_way_leaves_what_was_there(self):
        with tempfile.TemporaryDirectory() as place:
            desk, old = Path(place) / "desk", shortcuts.TITLE + " (Claude).lnk"
            before = Path(place) / "build/before"
            (desk / "Impossible Runners").mkdir(parents=True)
            (desk / old).write_bytes(b"old")
            (desk / "Other.lnk").write_bytes(b"another project's")
            icon = desk / "icons/old.ico"
            icon.parent.mkdir()
            icon.write_bytes(b"icon")
            now = {"desktop": str(desk), "links": [{"icon": str(icon), "data": base64.b64encode(b"icon").decode()}]}

            def half(_):
                icon.unlink()
                (desk / old).write_bytes(b"new")
                (desk / f"{shortcuts.TITLE} - Stop run.lnk").write_bytes(b"new")
                raise Refused("locked")
            with mock.patch.multiple(shortcuts, BEFORE=before, read=lambda: now, powershell=lambda *_: f"{desk}\n", linux=Path, make=half), self.assertRaisesRegex(Refused, "locked"):
                shortcuts.write()
            self.assertEqual({old: b"old", "Other.lnk": b"another project's"}, {p.name: p.read_bytes() for p in desk.glob("*.lnk")})
            self.assertEqual(b"icon", icon.read_bytes())
            self.assertFalse(before.exists())
            # Cut off before it could put anything back: the next run does it first.
            shortcuts.keep([desk], {}, before)
            (desk / old).write_bytes(b"new")
            seen = []
            with mock.patch.multiple(shortcuts, BEFORE=before, read=lambda: now, powershell=lambda *_: f"{desk}\n", linux=Path, make=lambda _: seen.append((desk / old).read_bytes()), wrong=lambda *_: [], wanted=dict):
                shortcuts.write()
            self.assertEqual([b"old"], seen)
            # Cut off while the copy is thrown away: no half of it is left to be taken for the whole.
            shortcuts.keep([desk], {}, before)

            def cut(_, ignore_errors=False):
                if not ignore_errors:
                    raise OSError("cut off")
            with mock.patch.object(shortcuts.shutil, "rmtree", cut), self.assertRaises(OSError):
                shortcuts.forget(before)
            self.assertFalse(before.exists())
            # Windows holds the file while the old one is put back: nothing is half written, the copy stays, --check says so, and the next run ends it.
            shortcuts.keep([desk], {}, before)
            (desk / old).write_bytes(b"new")
            with mock.patch.multiple(shortcuts, BEFORE=before, read=self.fail, powershell=lambda *_: f"{desk}\n", linux=Path):
                with mock.patch.object(shortcuts.os, "replace", side_effect=PermissionError("held")), self.assertRaises(PermissionError):
                    shortcuts.write()
                self.assertEqual((b"new", b"old", []), ((desk / old).read_bytes(), (before / "0" / old).read_bytes(), list(desk.glob("*.new"))))
                with mock.patch.object(shortcuts.sys, "argv", ["shortcuts.py", "--check"]), contextlib.redirect_stdout(io.StringIO()) as said:
                    self.assertEqual(1, shortcuts.main())
                self.assertIn("cut off", said.getvalue())
            with mock.patch.multiple(shortcuts, BEFORE=before, read=lambda: now, powershell=lambda *_: f"{desk}\n", linux=Path, make=lambda _: None, wrong=lambda *_: [], wanted=dict):
                shortcuts.write()
            self.assertEqual((b"old", False), ((desk / old).read_bytes(), before.exists()))

    def test_no_icon_is_another_icon(self):
        there = self.there()
        there["links"][0]["data"] = ""
        self.assertIn("shows another icon", "\n".join(shortcuts.wrong(there, self.want)))


if __name__ == "__main__":
    unittest.main()
