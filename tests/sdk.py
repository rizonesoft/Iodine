"""A small Impossible SDK to sync from, and a GitHub that says which of its commits are green."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.dont_write_bytecode = True
import sync  # noqa: E402

# Repositories of a test live for seconds: nothing is flushed to the disk.
os.environ.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="core.fsync", GIT_CONFIG_VALUE_0="none")


def git(place, *command):
    done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *command],
                          cwd=place, capture_output=True, text=True)
    if done.returncode:
        raise AssertionError(f"git {command}: {done.stderr}")
    return done.stdout.strip()


def picture(size, seed, extra=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">'
            f'<path d="M1.5 {seed}L8 {seed}A0.5 0.5 0 0 1 9 9Z" fill="none" stroke="currentColor" stroke-width="1.0"/>{extra}</svg>\n')


def symbol(name, code=None, styles=("regular",), fluent=(), meaning="a thing"):
    return {"name": name, "role": "things", "meaning": meaning, "styles": list(styles), "sizes": [16, 20], "mirror": False,
            "codepoint": code, "fluent": list(fluent)}


class Sdk:
    """rows: the symbols; seeds: what each looks like, so that two can look alike."""

    def __init__(self, place):
        self.place = Path(place)
        self.place.mkdir()
        git(self.place, "init", "-q", "-b", "main")
        git(self.place, "config", "uploadpack.allowAnySHA1InWant", "true")
        self.rows = [symbol("Add", "U+E710", fluent=["Add"]), symbol("Save", "U+E74E", ("regular", "filled", "accent"), ["Save"]),
                     symbol("AddCircle", fluent=["Add Circle"])]
        self.seeds = {"Add": 1, "Save": 2, "AddCircle": 3}
        self.aliases = {"U+E001": "Save"}
        self.runs = {"build.yml": [], "icons.yml": []}
        self.asked = []

    def write(self):
        icons = self.place / "icons"
        git(self.place, "rm", "-rq", "--ignore-unmatch", ".")
        first = [r for r in self.rows if r["codepoint"]]
        for row in self.rows:
            for style in row["styles"]:
                for size in row["sizes"]:
                    path = icons / sync.file_of(row["name"], style, size, row["codepoint"] is not None)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(picture(size, self.seeds[row["name"]]))
        keys = ("name", "codepoint", "meaning", "styles", "mirror")
        (icons / "index.json").write_text(json.dumps(self.rows))
        (icons / "manifest.json").write_text(json.dumps([{k: r[k] for k in keys} for r in first]))
        (icons / "legacy-aliases.json").write_text(json.dumps(self.aliases))
        (icons / "README.md").write_text("not copied")

    def commit(self, build="success", icons="success", change=None):
        self.write()
        if change:
            change(self.place / "icons")
        return self.save(build, icons)

    def save(self, build="success", icons="success"):
        git(self.place, "add", "-A")
        git(self.place, "commit", "-q", "--allow-empty", "-m", "batch")
        sha = git(self.place, "rev-parse", "HEAD")
        for name, verdict in (("build.yml", build), ("icons.yml", icons)):
            if verdict != "missing":
                self.runs[name].insert(0, {"head_sha": sha, "conclusion": verdict})
        return sha

    def ask(self, path):
        self.asked.append(path)
        if "/runs?" in path:
            page = int(path.rsplit("=", 1)[1])
            return {"workflow_runs": self.runs[path.split("/")[2]][100 * (page - 1):100 * page]}
        if path.startswith("git/trees/"):
            line = git(self.place, "ls-tree", path.split("/")[-1], "icons")
            return {"tree": [{"path": "icons", "sha": line.split()[2]}] if line else []}
        if path.startswith("compare/"):
            old, new = path.removeprefix("compare/").split("...")
            base = git(self.place, "merge-base", old, new)
            return {"status": "identical" if old == new else "ahead" if base == old else "behind" if base == new else "diverged"}
        page = int(path.rsplit("=", 1)[1])
        return [{"sha": s} for s in git(self.place, "log", "--format=%H").split()[100 * (page - 1):100 * page]]
