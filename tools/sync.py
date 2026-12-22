#!/usr/bin/env python3
"""Keep symbols/ equal to what Impossible SDK drew, and put back what is not.

    python3 tools/sync.py           sync this checkout
    python3 tools/sync.py --push    sync the newest main on GitHub: commit and push, in a worktree of its own

A file here that differs from the recorded SDK commit is drift and is put back.
A newer SDK commit whose checks are green is news and is taken. The new copy is
built whole in build/, checked, and exchanged with the old one in one step.
Exit code 0: symbols/ is right. 2: refused, with the reason, and nothing changed.
"""
import argparse
import contextlib
import ctypes
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SDK = "rizonesoft/ImpossibleSDK"
DATA = ("manifest.json", "index.json", "legacy-aliases.json")
STYLES = ("regular", "filled", "accent")
RECORD, MOVED = "sync.json", "moved.json"
NAME = re.compile(r"[A-Za-z][A-Za-z0-9]{0,79}")
CODEPOINT = re.compile(r"U\+[0-9A-F]{4,6}")
SHA = re.compile(r"[0-9a-f]{40}")
SVG = "{http://www.w3.org/2000/svg}"
NUMBER = r"-?\d+(?:\.\d+)?"
COLOUR = re.compile(r"none|currentColor|#fff|#000")
PAINT = {"fill": COLOUR, "stroke": COLOUR, "stroke-width": re.compile(NUMBER),
         "stroke-linecap": re.compile("round|butt|square"), "stroke-linejoin": re.compile("round|miter|bevel")}
IDENTITY = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
# Every element and attribute a drawing may have: the website puts drawings into its pages.
DRAWING = {
    "svg": {"viewBox": re.compile(r"0 0 \d+ \d+"), "width": re.compile(r"\d+"), "height": re.compile(r"\d+")},
    "defs": {},
    "mask": {"id": IDENTITY, "maskUnits": re.compile("userSpaceOnUse"), **{k: re.compile(NUMBER) for k in ("x", "y", "width", "height")}},
    "rect": {**PAINT, **{k: re.compile(NUMBER) for k in ("x", "y", "width", "height")}},
    "g": {"mask": re.compile(r"url\(#[A-Za-z][A-Za-z0-9_-]*\)")},
    "path": {**PAINT, "d": re.compile(rf"M{NUMBER}[ ,]{NUMBER}(?:Z|(?:[ML]|A{NUMBER}[ ,]{NUMBER}[ ,]{NUMBER}[ ,][01][ ,][01][ ,]|C(?:{NUMBER}[ ,]){{4}}){NUMBER}[ ,]{NUMBER}|[HV]{NUMBER})*"), "data-layer": re.compile("accent")},
}


class Refused(Exception):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode()


def parse(data, name):
    def once(pairs):
        found = dict(pairs)
        if len(found) != len(pairs):
            raise ValueError("a key stands twice")
        return found
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=once)
    except (ValueError, RecursionError) as error:
        raise Refused(f"{name}: not readable: {error}") from None


def run(*command, cwd=None, data=None, timeout=900):
    try:
        done = subprocess.run(command, cwd=cwd, input=data, capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Refused(f"{command[0]} {command[1]}: {error}") from None
    if done.returncode:
        raise Refused(f"{' '.join(command[:2])}: {done.stderr.decode(errors='replace').strip()[-600:]}")
    return done.stdout


# Which commit

def github(path):
    return parse(run("gh", "api", f"repos/{SDK}/{path}", timeout=120), f"GitHub, {path}")


def choose(recorded, ask=github):
    """The newest commit of main with green checks, or None when nothing newer than `recorded` has them."""
    def runs(workflow):
        return ask(f"actions/workflows/{workflow}/runs?branch=main&event=push&per_page=100")["workflow_runs"]  # newest first

    def drawings(commit):
        if commit not in trees:
            trees[commit] = next((e["sha"] for e in ask(f"git/trees/{commit}")["tree"] if e["path"] == "icons"), None)
        return trees[commit]

    def green(commit):
        if builds.get(commit) != "success":
            return False
        tree = drawings(commit)
        # Icons runs only when the drawings or their check change, so its verdict on this very tree counts.
        verdict = next((r["conclusion"] for r in icons if drawings(r["head_sha"]) == tree), None) if tree else None
        return verdict == "success"

    trees, builds = {}, {}
    try:
        for one in runs("build.yml"):
            builds.setdefault(one["head_sha"], one["conclusion"])
        icons = runs("icons.yml")
        for page in range(1, 11):
            commits = [c["sha"] for c in ask(f"commits?sha=main&per_page=100&page={page}")]
            for commit in commits:
                if commit == recorded:
                    return None
                if green(commit):
                    return commit
            if len(commits) < 100:
                return None
    except (KeyError, TypeError, AttributeError) as error:
        raise Refused(f"GitHub answered in a way this script does not know: {error!r}") from None
    return None


# What the SDK drew at a commit

def check_drawing(data, size, path):
    def wrong(what):
        return Refused(f"{path}: {what}")
    if len(data) > 65536 or b"<!" in data or b"<?" in data:
        raise wrong("not a plain drawing")
    try:
        tree = ET.fromstring(data.decode("utf-8"))
    except (ET.ParseError, UnicodeDecodeError) as error:
        raise wrong(f"damaged: {error}") from None
    ids, used, paths = [], [], 0
    for element in tree.iter():
        kind = element.tag.removeprefix(SVG)
        known = DRAWING.get(kind) if element.tag.startswith(SVG) else None
        if known is None or (element.text or "").strip() or (element.tail or "").strip():
            raise wrong(f"holds <{kind}> or text, which no drawing has")
        for key, value in element.attrib.items():
            if key not in known or not known[key].fullmatch(value):
                raise wrong(f'<{kind} {key}="{value[:40]}"> is not part of a drawing')
        ids += [element.attrib["id"]] if "id" in element.attrib else []
        used += [element.attrib["mask"][5:-1]] if "mask" in element.attrib else []
        paths += kind == "path"
    if tree.tag != SVG + "svg" or [tree.get(k) for k in ("viewBox", "width", "height")] != [f"0 0 {size} {size}", str(size), str(size)]:
        raise wrong(f"not drawn for {size} pixels")
    if not paths or len(set(ids)) != len(ids) or not set(used) <= set(ids):
        raise wrong("damaged: no path, or a mask that is not there")


def file_of(symbol, style, size, first):
    return f"{'' if first else 'more/'}{style}/{symbol}{'' if size == 16 else f'.{size}'}.svg"


def check_data(files):
    """{path: size} of every drawing the three data files promise."""
    index, manifest, aliases = (parse(files[name], name) for name in DATA[1::-1] + DATA[2:])
    if not isinstance(index, list) or not isinstance(manifest, list) or not isinstance(aliases, dict) or not index:
        raise Refused("index.json, manifest.json or legacy-aliases.json has another shape")
    symbols, lower = {}, {}
    for row in index:
        name = row.get("name") if isinstance(row, dict) else None
        if not isinstance(name, str) or not NAME.fullmatch(name):
            raise Refused(f"index.json: {str(name)[:80]!r} is no plain name")
        if name.lower() in lower:
            raise Refused(f"index.json: {name} and {lower[name.lower()]} differ in case alone or stand twice")
        lower[name.lower()] = name
        styles, sizes, code = row.get("styles"), row.get("sizes"), row.get("codepoint")
        whole_sizes = isinstance(sizes, list) and all(type(s) is int and 8 <= s <= 256 for s in sizes) and len(set(sizes)) == len(sizes)
        if (not isinstance(styles, list) or "regular" not in styles or [s for s in STYLES if s in styles] != styles
                or not whole_sizes or not {16, 20} <= set(sizes)
                or not (code is None or isinstance(code, str) and CODEPOINT.fullmatch(code)) or type(row.get("mirror")) is not bool
                or any(not isinstance(row.get(k), str) or not row[k].strip() for k in ("role", "meaning"))
                or not isinstance(row.get("fluent"), list) or any(not isinstance(f, str) for f in row["fluent"])):
            raise Refused(f"index.json: {name}: a field is missing or has another shape")
        symbols[name] = row
    first, codes = set(), {}
    for row in manifest:
        name = row.get("name") if isinstance(row, dict) else None
        if not isinstance(name, str) or name not in symbols or name in first:
            raise Refused(f"manifest.json: {str(name)[:80]} is not in index.json or stands twice")
        for key in ("codepoint", "meaning", "styles", "mirror"):
            if row.get(key) != symbols[name][key]:
                raise Refused(f"{name}: manifest.json and index.json give another {key}")
        first.add(name)
    for name, row in symbols.items():
        if row["codepoint"] and name not in first:
            raise Refused(f"{name}: has a code point and is not in manifest.json")
        if row["codepoint"] and codes.setdefault(row["codepoint"], name) != name:
            raise Refused(f"index.json: {name} and {codes[row['codepoint']]} have one code point")
    for code, name in aliases.items():
        if not CODEPOINT.fullmatch(code) or not isinstance(name, str) or name not in symbols:
            raise Refused(f"legacy-aliases.json: {code[:20]}: {str(name)[:80]} is no symbol")
    return {file_of(name, style, size, name in first): size for name, row in symbols.items() for style in row["styles"] for size in row["sizes"]}


def fetch(url, commit, place):
    if not (place / "HEAD").exists():
        run("git", "init", "--quiet", "--bare", str(place))
    run("git", "fetch", "--quiet", "--depth", "1", "--no-tags", url, commit, cwd=place)


def drawn(place, commit):
    """{path: bytes} of what the SDK published at a commit, checked against its own index."""
    entries = {}
    for line in run("git", "ls-tree", "-r", "-z", commit, "icons/", cwd=place).split(b"\0")[:-1]:
        meta, path = line.split(b"\t", 1)
        path = path.decode("utf-8", "backslashreplace").removeprefix("icons/")
        if path in DATA or path.removeprefix("more/").split("/")[0] in STYLES:
            entries[path] = meta.decode().split()
    for path, (mode, _, _) in entries.items():
        if mode != "100644":
            raise Refused(f"{path}: a link or a program, not a plain file")
    for name in DATA:
        if name not in entries:
            raise Refused(f"{name}: missing in the SDK")
    files, paths = {}, list(entries)
    data = run("git", "cat-file", "--batch", cwd=place, data="".join(entries[p][2] + "\n" for p in paths).encode())
    at = 0
    for path in paths:
        end = data.index(b"\n", at)
        size = int(data[at:end].split()[2])
        files[path] = data[end + 1:end + 1 + size]
        at = end + size + 2
    sizes = check_data(files)
    there = set(files) - set(DATA)
    missing, extra = sorted(set(sizes) - there), sorted(there - set(sizes))
    if missing or extra:
        raise Refused("the SDK's drawings are not those of its index.json: "
                      + "; ".join([f"{p}: missing" for p in missing[:20]] + [f"{p}: extra" for p in extra[:20]]))
    for path, size in sizes.items():
        check_drawing(files[path], size, path)
    return files


# Names for good

def successor(name, old, new, before, after):
    """Where a name that is gone leads: the same code point, else the same drawing, else a shared Fluent name."""
    def pictures(symbol, files):
        first = file_of(symbol, "regular", 16, True) in files
        return [strip(files.get(file_of(symbol, "regular", size, first), b""), symbol) for size in (16, 20)]
    row, mine = old[name], pictures(name, before)
    for same in (lambda n: row["codepoint"] and new[n]["codepoint"] == row["codepoint"],
                 lambda n: all(mine) and pictures(n, after) == mine,
                 lambda n: set(row["fluent"]) & set(new[n]["fluent"])):
        found = [n for n in new if same(n)]
        found = [n for n in found if n not in old] or found
        if found:
            return found[0] if len(found) == 1 else None
    return None


def strip(drawing, name):
    """A drawing without the symbol's own name, which its masks carry."""
    return re.sub(rb'(id="|url\(#)' + name.encode(), rb"\1", drawing)


def rows(files):
    return {row["name"]: row for row in json.loads(files["index.json"])}


def follow(moved, before, after):
    """moved.json after the step from one copy to the next."""
    old, new = rows(before), rows(after)
    gone = {name: successor(name, old, new, before, after) for name in old if name not in new}
    moved = {name: gone.get(to, to) for name, to in {**moved, **gone}.items() if name not in new}
    return dict(sorted(moved.items()))


# The copy here

def record(commit, files):
    body = {"source": f"https://github.com/{SDK}", "commit": commit, "files": {p: digest(d) for p, d in sorted(files.items())}}
    return canonical({**body, "seal": digest(canonical(body))})


def whole(sync, moved):
    """The record and the old names, or None when either was touched by hand."""
    try:
        state, names = parse(sync, RECORD), parse(moved, MOVED)
        body = {k: v for k, v in state.items() if k != "seal"}
        if state["seal"] == digest(canonical(body)) and state["files"][MOVED] == digest(moved) and SHA.fullmatch(state["commit"]):
            return state, names
    except (Refused, AttributeError, KeyError, TypeError):
        pass
    return None


def remembered(root):
    """The newest whole record: of the folder, else of the history of this repository."""
    folder = root / "symbols"
    with contextlib.suppress(OSError):
        if not folder.is_symlink() and not any((folder / n).is_symlink() for n in (RECORD, MOVED)):
            if found := whole((folder / RECORD).read_bytes(), (folder / MOVED).read_bytes()):
                return found
    commits = run("git", "log", "--format=%H", "HEAD", "--", f"symbols/{RECORD}", f"symbols/{MOVED}", cwd=root).decode().split()
    for commit in commits:
        with contextlib.suppress(Refused):
            if found := whole(*(run("git", "show", f"{commit}:symbols/{n}", cwd=root) for n in (RECORD, MOVED))):
                return found
    if commits:
        raise Refused("symbols/sync.json is damaged and the history here holds no whole one (a shallow clone?)")
    return None, {}


def differences(folder, digests):
    """What in the folder is not as recorded, by name."""
    if folder.is_symlink() or not folder.is_dir():
        return ["symbols: missing" if not os.path.lexists(folder) else "symbols: not a folder"]
    found, seen = [], set()
    homes = {parent.as_posix() for path in digests for parent in Path(path).parents}

    def walk(place):
        for entry in sorted(os.scandir(place), key=lambda e: e.name):
            path = os.path.relpath(entry.path, folder)
            seen.add(path)
            mode = entry.stat(follow_symlinks=False).st_mode
            if stat.S_ISDIR(mode) and path in homes:
                walk(entry.path)
            elif path not in digests:
                found.append(f"{path}: does not belong here")
            elif not stat.S_ISREG(mode):
                found.append(f"{path}: a link or a folder, not a plain file")
            elif mode & 0o111 or digest(Path(entry.path).read_bytes()) != digests[path]:
                found.append(f"{path}: changed")
    walk(folder)
    return sorted(found + [f"{path}: missing" for path in digests if path not in seen])


def kept(root, state):
    """What this checkout still holds of the recorded copy, for a commit the SDK no longer has."""
    files = {}
    for path, wanted in state["files"].items():
        with contextlib.suppress(OSError):
            data = (root / "symbols" / path).read_bytes()
            if digest(data) == wanted:
                files[path] = data
    if "index.json" not in files:
        files["index.json"] = run("git", "show", "HEAD:symbols/index.json", cwd=root)
        if digest(files["index.json"]) != state["files"]["index.json"]:
            raise Refused(f"neither the SDK nor this repository holds the index.json of {state['commit']}")
    return files


def discard(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def exchange(new, old):
    """Swap two paths in one step of the file system."""
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.renameat2(-100, os.fsencode(new), -100, os.fsencode(old), 2):  # AT_FDCWD, RENAME_EXCHANGE
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), str(old))


def put(root, files):
    try:
        replace(root, files)
    except OSError as error:
        raise Refused(f"symbols/ could not be written, the old copy stands: {error}") from None


def replace(root, files):
    folder, new = root / "symbols", root / "build/symbols.new"
    discard(new)
    for path, data in files.items():
        (new / path).parent.mkdir(parents=True, exist_ok=True)
        (new / path).write_bytes(data)
    if wrong := differences(new, {p: digest(d) for p, d in files.items()}):
        raise Refused(f"the new copy was not written as read: {wrong[:5]}")
    # Not flushed to the disk: what a power cut damages is drift, and the next run puts it back.
    if os.path.lexists(folder):
        exchange(new, folder)
        discard(new)
    else:
        os.rename(new, folder)


@contextlib.contextmanager
def locked(root, wait=1800):
    (root / "build").mkdir(exist_ok=True)
    with open(root / "build/sync.lock", "a") as lock:
        until = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() > until:
                    raise Refused("another sync is still running") from None
                time.sleep(0.2)
        yield


def sync(root, url=f"https://github.com/{SDK}.git", ask=github, say=print):
    """Make symbols/ right. Returns the subject of a commit for what changed, or None."""
    for left in (root / "build/symbols.new", *(root / "build").glob("sdk-*")):  # by a run that was killed
        discard(left)
    state, moved = remembered(root)
    recorded = state and state["commit"]
    news = choose(recorded, ask)
    if not (news or recorded):
        raise Refused("no commit of the SDK has green Build and Icons runs")
    with tempfile.TemporaryDirectory(prefix="sdk-", dir=root / "build") as place:
        place = Path(place) / "sdk.git"
        after = None
        if news:
            fetch(url, news, place)
            after = drawn(place, news)
        before, drift = None, []
        if recorded:
            try:
                fetch(url, recorded, place)
                before = drawn(place, recorded)
            except Refused as error:
                if not news:
                    raise
                say(f"the recorded commit {recorded} cannot be read any more ({error}); its digests stand in")
            if before is not None:
                before[MOVED] = canonical(moved)
                before[RECORD] = record(recorded, before)
            digests = {p: digest(d) for p, d in before.items()} if before else {**state["files"], RECORD: digest(canonical(state))}
            drift = differences(root / "symbols", digests)
            for line in drift:
                say(f"drift: {line}")
        if news:
            if before is None and recorded:
                before = kept(root, state)
            after[MOVED] = canonical(follow(moved, before, after) if before else {})
            after[RECORD] = record(news, after)
    if not (news or drift):
        say(f"nothing new: symbols/ is Impossible SDK {recorded}")
        return None
    put(root, after if news else before)
    if not news:
        say(f"repaired: symbols/ is Impossible SDK {recorded} again")
        return f"symbols: {len(drift)} drifted put back, as in Impossible SDK {recorded[:12]}"
    was, now = rows(before) if before else {}, rows(after)
    added, gone = [n for n in now if n not in was], [n for n in was if n not in now]
    changed = sum(1 for p, d in after.items() if p.endswith(".svg") and before and p in before and before[p] != d)
    say(f"news: Impossible SDK {news}: {len(now)} symbols, {len(added)} new, {len(gone)} gone, {changed} drawings changed")
    for name in gone:
        say(f"gone: {name} -> {json.loads(after[MOVED])[name]}")
    return f"symbols: Impossible SDK {news[:12]}, {len(now)} symbols ({len(added)} new, {len(gone)} gone, {changed} drawings changed)"


# To GitHub

def push(root, url=f"https://github.com/{SDK}.git", ask=github, say=print, tries=5):
    """Sync the newest main of origin in a worktree of its own, and push. Returns the commit pushed, or None."""
    tree = root / "build/sync-tree"

    def git(*command, at=root):
        return run("git", *command, cwd=at).decode().strip()

    def clear():
        if os.path.lexists(tree):
            discard(tree)
        git("worktree", "prune")

    who = []
    if subprocess.run(["git", "config", "user.email"], cwd=root, capture_output=True).returncode:
        who = ["-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com"]
    try:
        for _ in range(tries):
            clear()
            git("fetch", "--quiet", "origin", "+refs/heads/main:refs/remotes/origin/main")
            base = git("rev-parse", "refs/remotes/origin/main")
            git("worktree", "add", "--quiet", "--detach", str(tree), base)
            (tree / "build").mkdir(exist_ok=True)
            subject = sync(tree, url, ask, say)
            git("add", "--all", "--force", "symbols", at=tree)
            if not git("diff", "--cached", "--name-only", at=tree):
                return None
            git(*who, "commit", "--quiet", "-m", subject, at=tree)
            mine = git("rev-parse", "HEAD", at=tree)
            try:
                git("push", "--quiet", "origin", "HEAD:refs/heads/main", at=tree)
                return mine
            except Refused as error:
                git("fetch", "--quiet", "origin", "+refs/heads/main:refs/remotes/origin/main")
                if subprocess.run(["git", "merge-base", "--is-ancestor", mine, "refs/remotes/origin/main"], cwd=root).returncode == 0:
                    return mine  # it arrived, only the answer was lost
                if git("rev-parse", "refs/remotes/origin/main") == base:
                    raise  # not a lost race
                say(f"main moved on meanwhile, once more: {error}")
        raise Refused(f"main moved on {tries} times")
    finally:
        with contextlib.suppress(Refused, OSError):
            clear()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--push", action="store_true", help="commit and push from a worktree of the newest main")
    args = parser.parse_args()
    try:
        with locked(ROOT):
            if args.push:
                commit = push(ROOT)
                print(f"pushed {commit}" if commit else "nothing to push")
                if commit and "GITHUB_OUTPUT" in os.environ:
                    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
                        out.write(f"commit={commit}\n")
            else:
                sync(ROOT)
    except (Refused, OSError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
