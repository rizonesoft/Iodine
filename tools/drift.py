#!/usr/bin/env python3
"""Is everything made or taken here still what its source says? What is not is repaired.

    python3 tools/drift.py --check [--built <folder>]      name each difference and change nothing
    python3 tools/drift.py --repair --built <folder>       repair in a worktree of the newest main, commit and push
    python3 tools/drift.py --here                          the operator's computer: description, topics and shortcuts
    python3 tools/drift.py --read <guide>                  this guide was read against its sources just now

family.json has a row for each thing. A row is in step, behind (its owner has a newer one), changed (what is
here is not what it should be) or unreachable (nobody can say). docs/sources.json has the sources of the guides.
"""
import argparse
import calendar
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import zipfile
from collections import Counter, namedtuple
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import family
import font
import identity
import live
import readme
import sync
from readme import HERE, HOME, ROOT
from sync import Refused, Unreached, blob, digest, file_of, github, parse, run
from website import FIRST

KINDS = ("copy", "pin", "made", "live", "docs")
STATES = ("in step", "behind", "unreachable", "changed")      # the last is the worst
KEPT = re.compile(r"\.(svg|png|ico|woff2?|ttf|zip)$")     # a file like this is made or taken, never written
DAY, PATIENCE = 86400, 900      # PATIENCE: seconds for all files of the live website, with the rests GitHub asks for
ONCE = "seen once"
# Every form a symbol can be taken in, said here a second time: a form the website lost, or got without a check, is found.
FORMS = tuple(parse((ROOT / "tools/forms.json").read_bytes(), "tools/forms.json")[k] for k in ("all", "c", "code"))
TAKEN = {"symbols": (sync.SDK, ["symbols/"]), "icon": (identity.BRAND, ["identity/"]), "font": (font.FONTS, [])}     # what the tools really do
# how: "repair" makes it again, "publish" publishes, "person" becomes an issue, "again" becomes one when the next run
# finds it too, "wait" is somebody else's next step
# key: what a finding is known by from run to run, where the words may change and the row holds several things
Found = namedtuple("Found", "state what how key", defaults=("", ""))
# The guides whose first line says to the SDK's own check what they were read against, and when.
LINED = ("docs/use.md",)
# All of them at the head, spoilt ones too. Further down such a line is text, for instance an example.
LINES = re.compile(r"\A(?:\s*<!--\s*page:(?:.*?-->|.*)[ \t\r]*\n?)+")


def table(root):
    """The rows of family.json by name."""
    data = parse((root / "family.json").read_bytes(), "family.json")
    rows, about = data.get("rows"), data.get("about")
    if not isinstance(rows, list) or not isinstance(about, dict) or set(about) != {"description", "homepage", "topics"}:
        raise Refused("family.json: rows and about are needed")
    found = {}
    for row in rows:
        good = isinstance(row, dict) and set(row) == {"name", "owner", "there", "here", "kind"} and row["kind"] in KINDS and row["name"] in CHECKS and row["name"] not in found
        if not good or not all(isinstance(row[k], str) and row[k] for k in ("name", "owner", "there")) or not isinstance(row["here"], list):
            raise Refused(f"family.json: a row is not name, owner, there, here and kind, once: {row}")
        found[row["name"]] = row
    if lost := set(CHECKS) - set(found):
        raise Refused(f"family.json: no row for {', '.join(sorted(lost))}")
    for name, what in TAKEN.items():
        sync.agreed(root, name, *what)
    return found, about


def unlisted(root, rows):
    """Files that were made or taken, and that no row tells from where."""
    places = [p for r in rows.values() for p in r["here"]]
    files = run("git", "ls-files", "-z", cwd=root).decode().split("\0")[:-1]
    return [f for f in files if (KEPT.search(f) or f.startswith("symbols/")) and not f.startswith("design/") and not any(f == p or p.endswith("/") and f.startswith(p) for p in places)]


# One check for each row. Each gives what is wrong, and raises Unreached when nobody can say.

def symbols(at):
    """The copy against its record, and what Impossible SDK has now by the rules of the sync."""
    state, _ = sync.remembered(at.root)
    if not state:
        return [Found("changed", "symbols/ has no record", "repair")]
    folder = at.root / "symbols"
    record = (folder / sync.RECORD)
    found = [Found("changed", f"symbols/{line}", "repair") for line in sync.differences(folder, {**state["files"], sync.RECORD: digest(record.read_bytes()) if record.is_file() else ""})]
    if news := sync.choose(state["commit"], at.sdk):
        with tempfile.TemporaryDirectory(prefix="sdk-") as place:
            place = Path(place) / "sdk.git"
            sync.fetch(at.url, news, place)
            try:
                sync.drawn(place, news)
                found.append(Found("behind", f"Impossible SDK {news[:12]} is newer", "repair"))
            except Unreached:
                raise
            except Refused as error:
                found.append(Found("behind", f"Impossible SDK {news[:12]} is not taken: {error}", "person"))
    return found


def icon(at):
    wrong, older, commit = identity.differing(at.root, at.brand)
    strange = [n for n in wrong if n not in identity.FILES]
    return ([Found("changed", f"identity/{n} is not from Impossible Brand and nobody lists it", "person") for n in strange]
            + [Found("changed", f"identity/{n}", "wait" if strange else "repair") for n in wrong if n not in strange]
            + [Found("behind", f"identity/{n}, drawn anew in Impossible Brand {commit[:12]}", "wait" if strange else "repair") for n in older])


def letters(at):
    """The fonts of the website's own text stay as they were taken."""
    known = parse((at.root / "site/fonts/taken.json").read_bytes(), "site/fonts/taken.json")
    there = {p.name: digest(p.read_bytes()) for p in (at.root / "site/fonts").glob("*.woff2")}
    return [Found("changed", f"site/fonts/{n}", "person") for n in sorted(set(known) | set(there)) if known.get(n) != there.get(n)]


def release(at):
    """The font: the website has to speak of its latest release."""
    tag, _ = font.latest(at.fonts)
    if not at.built:
        return at.unbuilt()
    said = at.answer("/")
    return [] if f"/{tag}/{font.ASSET}" in said else [Found("behind", f"the website does not speak of the Iodine font {tag}", "publish")]


def words(at):
    return [Found("changed", what, "repair") for what in readme.stale(at.root) if not what.startswith("docs/images")]


def pictures(at):
    return [Found("changed", what, "repair") for what in readme.stale(at.root) if what.startswith("docs/images")]


def website(at):
    """The built site symbol by symbol against the copy, and the live one against the built one."""
    if not at.built:
        return at.unbuilt()
    try:
        fonts, found = at.coverage(), []
    except Unreached as error:
        fonts, found = None, [Found("unreachable", f"which characters the font has: {error}")]
    found += [Found("changed", f"{name}: {what}", "person") for name, what in places(at.built, at.root, fonts)] + forms(at, fonts)
    wrong = live.settled(at.built, at.home, wait=PATIENCE, most=PATIENCE, again=lambda wrong: live.TOO_MANY in wrong.values())
    silent = [n for n, what in wrong.items() if what.startswith(("no answer", "not read", "status 5", "cut off"))]
    found += [Found("changed", f"{live.HOME}{name}: {what}", "publish") for name, what in wrong.items() if name not in silent]
    if silent:
        found.append(Found("unreachable", f"{len(silent)} files of the live website, such as {silent[0]}: {wrong[silent[0]]}"))
    return found


def forms(at, fonts):
    """What tools/browser/every.mjs found, whose last line tells how much it looked at: fewer is an answer nobody has."""
    if at.forms is None:
        return [Found("unreachable", "the exports were not looked at: no --forms <file> of tools/browser/every.mjs is given")]
    rows = parse((at.root / "symbols/index.json").read_bytes(), "index.json")
    want, named = (sum(len(r["styles"]) for r in some) for some in (rows, [r for r in rows if r.get("c")]))
    said, found = [], []
    try:
        for line in at.forms.read_text().splitlines():
            try:
                said.append(json.loads(line))
            except ValueError:
                break           # cut off here: what stood before it was seen
        last = said.pop() if said and "looked" in said[-1] else {"looked": 0, "forms": {}}
        found = [Found("changed", f"{f['symbol']}: {f['form']}: {f['what']}", "person") for f in said]
        done, forms, (all_of, c, letters) = last["looked"], dict(last["forms"]), FORMS
        codes = known_codes(at.root, rows)          # by the release itself, not by the website
        with_letter = sum(len(r["styles"]) for r in rows if set(codes[r["name"]]) & set(fonts["codes"])) if fonts else forms.get("character", 0)
        right = {**dict.fromkeys(all_of, want), **dict.fromkeys(c, named), **dict.fromkeys(letters, with_letter)}
        short = [f"{form}: {forms.get(form, 0)} of {right.get(form, 0)}" for form in sorted({*right, *forms}) if forms.get(form, 0) != right.get(form, 0)] if done == want else []
    except (OSError, ValueError, KeyError, TypeError) as error:
        done, short = 0, []
        print(f"{at.forms}: {error!r}", file=sys.stderr)
    return found + ([] if done == want else [Found("unreachable", f"{done} of {want} drawings were looked at in every form")]) + [Found("unreachable", f"not every drawing was looked at as {line}") for line in short]


def about(at):
    """The box beside the code on GitHub."""
    said = at.here("")
    try:
        now = {"description": said["description"], "homepage": said["homepage"], "topics": sorted(said["topics"])}
    except (KeyError, TypeError) as error:
        raise Unreached(f"GitHub's answer has no {error}") from None
    _, want = table(at.root)
    return [Found("changed", f"the {k} on GitHub is not that of family.json", "person") for k in now if now[k] != (sorted(want[k]) if k == "topics" else want[k])]


def links(at):
    """The family: each address answers. That it links here too is its own next step."""
    found = []
    for name, what, said in at.backlinks():
        if said.startswith("not read"):
            found.append(Found("unreachable", f"{name}, {what}: {said}"))
        elif said != "links here":
            found.append(Found("behind", f"{name}, {what}: does not link here yet", "wait"))
    return found


def relations():
    """What the tools here take, make and publish, as rows of the SDK's list: (kind, owner, from, to, what else a row says, as JSON).
    `record`: the website is built again here and compared, by drift.yml. `turns`: how many of its files the SDK reads in one look."""
    sdk, brand, me = sync.SDK.split("/")[1], identity.BRAND.split("/")[1], family.ME
    copies = [(sdk, f"icons/{p}", f"symbols/{p}") for p in (*sync.STYLES, *(f"more/{s}" for s in sync.STYLES), *sync.DATA)]
    copies += [(brand, f"{identity.PLACE}/{there}", f"identity/{name}") for name, there in identity.FILES.items()]
    return {("copy", *c, "{}") for c in copies} | {("made", me, "tools/readme.py", "README.md", "{}"), ("live", me, None, HOME, '{"record": true, "turns": 500}')} | {("docs", me, None, guide, "{}") for guide in LINED}


def of_family(at):
    """The list Impossible SDK keeps of who takes what from whom: is it the same as what is done here, and how does it judge that?"""
    rows, members = at.kin()
    # What else a row may say changes what it asks for: "part" lets files be missing.
    also = lambda row: json.dumps({k: row[k] for k in sorted(set(row) - {"kind", "owner", "consumer", "from", "to"})})
    want, there = relations(), {(r["kind"], r["owner"], r.get("from"), r["to"], also(r)) for r, _, _ in rows}     # the SDK refuses a list with two rows for one place
    line = lambda kind, owner, source, to, more: f"{to}, {kind} from {owner}{f' {source}' if source else ''}{''.join(f', {k}: {json.dumps(v)}' for k, v in json.loads(more).items())}"
    # Ready to be sent: whoever asks for the row looks nothing up.
    whole = lambda kind, owner, source, to, more: json.dumps({"kind": kind, "owner": owner, "consumer": family.ME, **({"from": source} if source else {}), "to": to, **json.loads(more)})
    found = [Found("changed", f"the list of Impossible SDK has no row for {line(*r)}. The row in full: {whole(*r)}", "person", r[3]) for r in sorted(want - there, key=str)]
    found += [Found("changed", f"the list of Impossible SDK has a row that nothing here does: {line(*r)}", "person", r[3]) for r in sorted(there - want, key=str)]
    for row, word, more in rows:
        what = f"{row['to']} is {word}, says Impossible SDK{f' ({more})' if more else ''}"
        if word == "behind":        # the row of its own here repairs it, or tells for what it waits
            found.append(Found("behind", what, "wait", row["to"]))
        elif word not in ("in step", "not looked at"):     # this very run may put it right
            found.append(Found("unreachable" if word == "unreachable" else "changed", what, "" if word == "unreachable" else "again", row["to"]))
    links = [(m["name"], m["short"], m["address"], f"https://github.com/{m['repository']}") for m in readme.family(at.root)]
    ours = set(links)
    found += [Found("changed", f"family.json links {name} more than once", "person", f"link to {name}") for name, n in Counter(m[0] for m in links).items() if n > 1]
    theirs = {(m["name"], m["short"], m["site"], m["repository"]) for m in members if m["kind"] == "family" and m["repository"] != f"https://github.com/{readme.HERE}"}
    found += [Found("changed", f"the family of Impossible SDK has {' '.join(map(str, m))}, and family.json does not", "person", f"link to {m[0]}") for m in sorted(theirs - ours, key=str)]
    return found + [Found("changed", f"family.json links {' '.join(m)}, and the family of Impossible SDK does not have it so", "person", f"link to {m[0]}") for m in sorted(ours - theirs)]


def guides(at):
    """Each guide was read against the present state of what it speaks of, and its links answer."""
    known, found, asked = sources(at.root), [], {}
    for name in LINED:
        text = (at.root / name).read_bytes().decode() if (at.root / name).is_file() else ""      # its line ends too are the SDK's
        said = re.match(r"<!-- page: .* reviewed=(\d{4}-\d\d-\d\d) ", text)
        if name not in known or not said or (LINES.match(text) or [""])[0] != first_line(known[name], said[1]):
            found.append(Found("changed", f"{name} does not begin with the line of `tools/drift.py --read {name}`", "person"))
    for name in table(at.root)[0]["guides"]["here"]:
        parts = [] if name in known else titles((at.root / name).read_text(encoding="utf-8"), 2) if (at.root / name).is_file() else [""]
        found += [Found("changed", f"{name}{part and '#' + part} is not in docs/sources.json: nobody says what it speaks of", "person") for part in parts if f"{name}#{part}" not in known]
    for guide, reads in known.items():
        text = passage(at.root, guide)
        if text is None:
            found.append(Found("changed", f"{guide} is not there", "person"))
            continue
        for name, was in reads.items():
            now = meaning(at.root, name)
            if now != was:
                found.append(Found("changed", f"{guide} speaks of {name}, which {'has changed since the guide was read' if now else 'is not there'}", "person"))
        for link in re.findall(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)", re.sub(r"```.*?```", "", text, flags=re.S)) + re.findall(r"<(https://[^>\s]+)>", text):
            if link.startswith("https://"):
                asked.setdefault(link.partition("#")[0], guide)
            elif not link.startswith("#") and not (at.root / Path(guide.partition("#")[0]).parent / link.partition("#")[0]).exists():
                found.append(Found("changed", f"{guide} leads to {link}, which is not there", "person"))
            elif "#" in link:
                file, _, part = link.partition("#")
                file = (at.root / Path(guide.partition("#")[0])).parent / file if file else at.root / guide.partition("#")[0]
                if file.suffix == ".md" and part not in {re.sub(r"[^\w\- ]", "", t.lower()).replace(" ", "-") for t in titles(file.read_text(encoding="utf-8"))}:
                    found.append(Found("changed", f"{guide} leads to {link}, and there is no such heading", "person"))
    with ThreadPoolExecutor(4) as pool:
        for (link, guide), status in zip(asked.items(), pool.map(at.status, asked)):
            if status in (404, 410):
                found.append(Found("changed", f"{guide} leads to {link}, which answers {status}", "again"))
            elif not status or status >= 400:
                found.append(Found("unreachable", f"{link}, in {guide}: {status or 'no answer'}"))
    return found


CHECKS = {"symbols": symbols, "icon": icon, "letters": letters, "font": release, "readme": words, "pictures": pictures, "website": website, "about": about, "links": links, "guides": guides, "family": of_family}


# Guides

def sources(root):
    """{guide or guide#heading: {what it speaks of: its digest when the text was last read}}"""
    data = parse((root / "docs/sources.json").read_bytes(), "docs/sources.json")
    if not isinstance(data, dict) or not data or not all(isinstance(v, dict) and all(isinstance(d, str) for d in v.values()) for v in data.values()):
        raise Refused("docs/sources.json: each guide needs its sources")
    return data


def titles(text, level=None):
    """The headings of a guide, of every level or of one."""
    return [t for marks, t in re.findall(r"^(#+) (.+?)\s*$", re.sub(r"```.*?```", "", text, flags=re.S), re.M) if level in (None, len(marks))]


def passage(root, guide):
    """A guide, or the part of it under a heading."""
    name, _, part = guide.partition("#")
    if not (root / name).is_file():
        return None
    text = (root / name).read_text(encoding="utf-8")
    if not part:
        return text
    found = re.search(rf"^(#+) {re.escape(part)}\n(.*?)(?=^#{{1,2}} |\Z)", text, re.M | re.S)
    return found and found[2]


def meaning(root, name):
    """The digest of a source: a file, the names in a folder (name/), or what a program says of its use (name?)."""
    path = root / name.rstrip("/?")
    if name.endswith("/"):
        return digest("\n".join(sorted(p.name for p in path.iterdir())).encode()) if path.is_dir() else None
    if not path.is_file():
        return None
    if name.endswith("?"):
        said = re.search(r'^"""(.*?)"""', path.read_text(encoding="utf-8"), re.M | re.S)
        return said and digest(said[1].encode())
    return digest(path.read_bytes())


def first_line(reads, day):
    """The line tools/family_sync.py of Impossible SDK reads. It looks for the commit that wrote the line, so what the guide was
    read against has to change it too: a second reading on one day would else not be seen."""
    of = digest(json.dumps([day, reads], sort_keys=True).encode())[:12]
    return f'<!-- page: sources="{",".join(name.rstrip("?") for name in reads)}" reviewed={day} of={of} -->\n'


def read(root, guide):
    """Somebody has read this guide against its sources: only its own digests change."""
    data = sources(root)
    if guide not in data:
        raise Refused(f"docs/sources.json has no {guide}; it has {', '.join(data)}")
    if passage(root, guide) is None:
        raise Refused(f"{guide} is not there")
    now = {name: meaning(root, name) for name in data[guide]}
    if lost := [n for n, d in now.items() if d is None]:
        raise Refused(f"{guide} speaks of what is not there: {', '.join(lost)}")
    data[guide], files = now, {}
    if guide in LINED:
        text = (root / guide).read_bytes().decode()
        files[root / guide] = (first_line(now, time.strftime("%Y-%m-%d", time.gmtime())) + LINES.sub("", text)).encode()
    readme.put({**files, root / "docs/sources.json": (json.dumps(data, indent=1) + "\n").encode()})


# The built website, symbol by symbol

def known_codes(root, rows):
    """{symbol: its code points}: its own first, then those it is an older name for."""
    codes = {r["name"]: [r["codepoint"][2:]] if r["codepoint"] else [] for r in rows}
    for code, name in parse((root / "symbols/legacy-aliases.json").read_bytes(), "legacy-aliases.json").items():
        codes[name].append(code.removeprefix("U+"))
    return codes


def places(built, root, fonts=None):
    """[(symbol, what is wrong)]: each symbol of the copy stands everywhere it should, and nothing else does.
    With what the font's release has, also whether the page and the browser tell the right character and drawing."""
    def text(path):
        return (built / path).read_text(encoding="utf-8") if (built / path).is_file() else ""
    top, found = root / "symbols", []
    rows, moved = parse((top / "index.json").read_bytes(), "index.json"), parse((top / "moved.json").read_bytes(), "moved.json")
    wrong = lambda name, what: found.append((name, what))
    try:
        told = parse((built / "data/symbols.json").read_bytes(), "data/symbols.json")["symbols"]
        listed = {s[0]: n for n, s in enumerate(told)}
        drawings = {(style, n): parse((built / f"data/{style}-{n}.json").read_bytes(), style)["drawings"] for style in sync.STYLES for n in (16, 20)}
        with zipfile.ZipFile(built / "download/iodine-symbols.zip") as pack:
            packed = {n: pack.read(n) for n in pack.namelist() if n.endswith(".svg")}
    except (OSError, KeyError, IndexError, TypeError, zipfile.BadZipFile) as error:
        raise Refused(f"the data of the website is not whole: {error!r}") from None
    index, sitemap, first = text("icons/index.html"), text("sitemap.xml"), re.sub(r'(\bid="|url\(#)s\d+-', r"\1@", text("index.html"))
    in_list = {name: rest for name, rest in re.findall(r"<li><a href=/icons/(\w+)/>(.*?)</a>", re.sub(r'(\bid="|url\(#)s\d+-', r"\1@", index))}
    codes = known_codes(root, rows)
    in_map = set(re.findall(rf"<loc>{re.escape(HOME)}icons/(\w+)/</loc>", sitemap))
    pages = {p.parent.name for p in (built / "icons").glob("*/index.html")}
    files = {p.relative_to(built / "svg").as_posix() for p in (built / "svg").rglob("*.svg")}
    names, wanted = {r["name"] for r in rows}, set()
    in_grid = re.findall(r'<a class="cell[^"]*" href="/icons/(\w+)/"[^>]*><svg[^>]*>(.*?)</svg>', first)
    for row, (near, inner) in zip(rows[:FIRST], in_grid + [("nothing", "")] * FIRST):
        drawing = next((p.read_text(encoding="utf-8") for part in (True, False) for size in (20, 16) if (p := top / file_of(row["name"], "regular", size, part)).is_file() and re.sub(r"^<svg[^>]*>|</svg>\n$", "", re.sub(r'(\bid="|url\(#)', r"\1@", p.read_text(encoding="utf-8"))) == inner), None)
        if near != row["name"]:
            wrong(row["name"], f"its cell in the first page shows {near}")
        elif drawing is None:
            wrong(row["name"], "its cell in the first page shows another drawing")
    for row in rows:
        name = row["name"]
        for there, what in ((listed, "the browser"), (in_list, "the list"), (in_map, "the sitemap"), (pages, "the pages")):
            if name not in there:
                wrong(name, f"is not in {what}")
        page = re.sub(r'(\bid="|url\(#)s\d+-', r"\1@", text(f"icons/{name}/index.html"))
        if name in pages and f"<h1>{name}</h1>" not in page:
            wrong(name, "its page speaks of something else")
        at_20 = next((p.read_bytes() for part in (True, False) if (p := top / file_of(name, "regular", 20, part)).is_file()), None)
        if name in in_list and at_20 is not None:
            shape, label = re.fullmatch(r"(?:<svg[^>]*>(.*?)</svg>)?(.*)", in_list[name], re.S).groups()
            if label != name or shape != re.sub(r'(\bid="|url\(#)', r"\1@", re.sub(r"^<svg[^>]*>|</svg>\n$", "", at_20.decode())):
                wrong(name, "its line in the list shows another name or drawing")
        if fonts and at_20 is not None:
            code, shows = font.state(name, codes[name], fonts, blob(at_20))
            offered = [m and m[1] for m in (re.search(rf'<div class="take"[^>]* data-{k}="([^"]*)"', page) for k in ("code", "shows"))]
            if name in pages and [v or "" for v in offered] != [code or "", shows]:
                wrong(name, f"its page offers {offered[0] or 'no character'} ({offered[1] or 'none'}), and the font has {code or 'none'} ({shows or 'none'})")
            if name in listed and told[listed[name]][7:8] != [["", "other", "older", "same"].index(shows)]:
                wrong(name, f"the filter of the browser does not say that the font has {shows or 'none'}")
        for style in row["styles"]:
            for size in (16, 20):
                path, own = file_of(name, style, size, True), None
                wanted.add(path)
                for first_part in (True, False):
                    if (top / file_of(name, style, size, first_part)).is_file():
                        own = (top / file_of(name, style, size, first_part)).read_bytes()
                        break
                if own is None:
                    wrong(name, f"has no drawing {style}, {size}, in the copy")
                    continue
                inner = re.sub(r"^<svg[^>]*>|</svg>\n$", "", own.decode())
                drawn = drawings[style, size]
                if not (built / "svg" / path).is_file() or (built / "svg" / path).read_bytes() != own:
                    wrong(name, f"svg/{path} is not the file of the SDK")
                if packed.get(path) != own:
                    wrong(name, f"{path} in the ZIP is not the file of the SDK")
                if name in listed and (listed[name] >= len(drawn) or drawn[listed[name]] != inner):
                    wrong(name, f"its cell shows another drawing in {style}, {size}")
                shown = re.sub(r'(\bid="|url\(#)', r"\1@", inner)
                if name in pages and page.count(shown) < (2 if style == "regular" else 1):     # large, and at its true size
                    wrong(name, f"its page shows another drawing in {style}, {size}")
    for there, what, allowed in ((listed, "the browser", names), (in_list, "the list", names), (in_map, "the sitemap", names), (pages, "the pages", names | set(moved)),
                                 (files, "svg/", wanted), (packed, "the ZIP", wanted)):
        for name in sorted(set(there) - allowed):
            wrong(name, f"stands in {what} and is no symbol")
    for old, new in moved.items():
        if old in names:
            continue
        page = text(f"icons/{old}/index.html")
        if (f'url=/icons/{new}/"' if new else "is gone") not in page:
            wrong(old, f"its old page does not {f'lead to {new}' if new else 'say that it is gone'}")
    return found


# Together

class At:
    """Where to look. A test puts something else in its place."""
    def __init__(self, root, built=None, forms=None):
        self.root, self.built, self.forms, self.meant = root, built if built and (built / "data/build.json").is_file() else None, forms, bool(built)
        self.url, self.home = f"https://github.com/{sync.SDK}.git", HOME

    def unbuilt(self):
        """Nobody asked for the website to be looked at, or its build failed."""
        return [Found("unreachable", f"not looked at: {'the website could not be built' if self.meant else 'no --built <folder> is given'}", "" if self.meant else "wait")]

    sdk = staticmethod(github)

    def brand(self, path):
        return github(path, identity.BRAND)

    def fonts(self, path):
        return github(path, font.FONTS)

    def coverage(self):
        """What the font's latest release has."""
        return font.coverage()

    def here(self, path):
        return parse(run("gh", "api", f"repos/{HERE}{path}", timeout=60), "GitHub")

    def answer(self, path):
        try:
            return live.read(self.home.rstrip("/") + path)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise Unreached(f"{self.home}: {error}") from None

    def backlinks(self):
        return live.backlinks(readme.family(self.root))

    def kin(self):
        """The rows of Impossible SDK's list for this repository, each with its word, and the members of the family."""
        return family.ask()

    def status(self, address):
        for _ in range(2):
            try:
                done = subprocess.run(["curl", "--silent", "--location", "--proto", "=https", "--max-time", "20", "--max-filesize", str(live.MOST), "--user-agent", "iodine-live",
                                       "--output", os.devnull, "--write-out", "%{http_code}", "--", address], capture_output=True, text=True, timeout=30)
            except (OSError, subprocess.TimeoutExpired):
                continue
            # 63: the answer is longer than anybody reads, and it did answer.
            if done.returncode in (0, 63) and done.stdout.isdigit() and int(done.stdout):
                return int(done.stdout)
        return 0


def look(at):
    """{row: [Found]}: a row without anything is in step. No row keeps another from being looked at."""
    rows, _ = table(at.root)
    found = {}
    for name in rows:
        try:
            found[name] = CHECKS[name](at)
        except Unreached as error:
            found[name] = [Found("unreachable", str(error))]
        except (Refused, OSError, ValueError) as error:
            found[name] = [Found("changed", str(error), "person")]
    for file in unlisted(at.root, rows):
        found["guides" if file.startswith("docs/") and not file.startswith("docs/images/") else "website"].append(Found("changed", f"{file} was made or taken, and no row of family.json says from where", "person"))
    return found


def state(findings):
    """The word for a row: what is worst for a reader."""
    return max((f.state for f in findings), key=STATES.index, default="in step")


def told(found):
    out = []
    for name, findings in found.items():
        out.append(f"{name}: {state(findings)}")
        out += [f"  {f.what}" for f in findings]
    return "\n".join(out)


def held(root, places):
    """{path: bytes} of the files a row holds."""
    return {p: p.read_bytes() for place in places for p in ([root / place] if not place.endswith("/") else (root / place).rglob("*")) if p.is_file()}


def repair(tree, at, failed, say=print):
    """Makes and takes again what can be, in a worktree. Returns the subject and the paths for the commit.
    Each row writes only what family.json says it holds: what a repair that failed had begun is put back."""
    done, paths, allowed = [], [], table(tree)[0]

    def attempt(name, work):
        row = allowed[name]
        if row["kind"] not in ("copy", "pin", "made"):
            return say(f"not repaired: {name}: family.json calls it {row['kind']}, and only what is taken or made is repaired")
        before = held(tree, row["here"]) if name != "symbols" else None        # the sync takes the whole folder in one step
        try:
            if work():
                done.append(name)
                paths.extend(row["here"])
        except (Refused, OSError, subprocess.SubprocessError) as error:
            if isinstance(error, Unreached):        # nobody failed: the next run asks again, and after a day it is an issue
                at.found[name].append(Found("unreachable", str(error)))
            else:
                failed[name] = str(error)
            say(f"not repaired: {name}: {error}")
            if before is not None:
                for path in set(held(tree, row["here"])) - set(before):
                    path.unlink()
                readme.put(before)

    def of_symbols():
        return bool(sync.sync(tree, at.url, at.sdk, say))

    def of_icon():
        wrong, older, commit = identity.differing(tree, at.brand)
        if wrong or older:
            identity.take(tree, commit, at.brand)
        return wrong or older

    def of_readme():
        text = readme.written(tree).encode()
        if text != (tree / "README.md").read_bytes():
            readme.put({tree / "README.md": text})
            return True

    def of_pictures():
        if any(w.startswith("docs/images") for w in readme.stale(tree)) and at.built:
            if parse((at.built / "data/build.json").read_bytes(), "data/build.json").get("from") != readme.source(tree):
                return say("pictures: the website changes with this repair, so its pictures are taken by the next run")
            readme.put(readme.photographs(tree, at.built))
            return True

    # A batch the sync refuses is a fault of its source: an issue, not a repair that failed.
    if not any(f.how == "person" for f in at.found.get("symbols", ())):
        attempt("symbols", of_symbols)
    if not any(f.how == "person" for f in at.found.get("icon", ())):
        attempt("icon", of_icon)
    attempt("readme", of_readme)
    attempt("pictures", of_pictures)
    return f"repair: {', '.join(done)} as the source has it" if done else None, paths


# Issues

def confirmed(found, known):
    """What one run alone has seen may pass: it is a person's matter when the run before had seen it too."""
    which = lambda f: f.key or re.sub(r", which answers \d+$", "", f.what)        # 404 today and 410 tomorrow: the same dead link
    before, seen = known.get(ONCE, []), [which(f) for findings in found.values() for f in findings if f.how == "again"]
    return {name: [f._replace(how="person") if f.how == "again" and which(f) in before else f for f in findings] for name, findings in found.items()}, seen


def apart(found, known):
    """A row that holds several things becomes one for each, "row: thing", with a memory and an issue of its own.
    When nobody answered for the whole row, nobody did for a thing that is remembered."""
    out = {}
    for name, findings in found.items():
        whole = out[name] = [f for f in findings if not f.key]
        silent = [f for f in whole if f.state == "unreachable"]
        for key in dict.fromkeys([f.key for f in findings if f.key] + [k.partition(": ")[2] for k in known if k.startswith(f"{name}: ")]):
            out[f"{name}: {key}"] = [f for f in findings if f.key == key] or silent
    return out


def remember(before, found, now):
    """{row: {"state", "since"}} of what is not in step: a row that could not be looked at keeps what was known."""
    after = {}
    for name, findings in found.items():
        word, old = state([f for f in findings if f.how != "wait"]), before.get(name)
        if any(f.how == "person" for f in findings):
            after[name] = {"state": word, "since": old["since"] if old and old["state"] != "unreachable" else now, "seen": True}
        elif any(f.state == "unreachable" for f in findings):
            after[name] = {**(old or {"state": "unreachable", "since": now}), "seen": False}
    return after


def issues(found, known, now, ask, say=print):
    """One open issue for each row a machine cannot repair, and none for a row that is in step again."""
    opened = {}
    for issue in ask("GET", "issues?state=open&labels=drift&per_page=100", None):
        opened.setdefault(issue["title"], issue)
    for title in opened:                # a thing nobody remembers any more, of a row that was looked at
        row, _, thing = title.removeprefix("Drift: ").partition(": ")
        if thing and row in found and not any(f.state == "unreachable" for f in found[row]):
            found = {f"{row}: {thing}": [], **found}
    for name, findings in found.items():
        title, issue = f"Drift: {name}", opened.get(f"Drift: {name}")
        row = known.get(name)
        if row is None:
            if issue and all(f.how == "wait" for f in findings):      # a repair is believed when the next run finds nothing
                ask("POST", f"issues/{issue['number']}/comments", {"body": "In step again."})
                ask("PATCH", f"issues/{issue['number']}", {"state": "closed"})
                say(f"closed: {title}")
            continue
        if not row["seen"] and (issue or now - row["since"] < DAY):
            continue                    # not looked at: an issue stays as it is, and a new one waits a day
        what = [f.what for f in findings if f.how == "person" or f.state == "unreachable"]
        lines = "\n".join(re.sub(r"[`\x00-\x1f\x7f]", " ", w)[:300] for w in what[:50])
        more = f"\n\nAnd {len(what) - 50} more." if len(what) > 50 else ""
        body = f"Since {time.strftime('%Y-%m-%d %H:%M', time.gmtime(row['since']))} UTC. `tools/drift.py` found what it cannot or may not repair:\n\n```text\n{lines}\n```{more}\n\n{WHOSE.get(name.partition(': ')[0], '')}".rstrip() + "\n"
        if not issue:
            ask("POST", "issues", {"title": title, "body": body, "labels": ["drift"]})
            say(f"opened: {title}")
        elif issue.get("body") != body:
            ask("PATCH", f"issues/{issue['number']}", {"body": body})


WHOSE = {"symbols": "The drawings are Impossible SDK's: this is asked there and never corrected here.", "icon": "The icon is Impossible Brand's; a file nobody lists has to leave `identity/` or get a row.",
         "family": "`python3 tools/family.py` shows each row. A row of `site/family.json` that is missing or wrong is asked of Impossible SDK with `helio ask impossible/apps`, the row as it should be in the message; a link is corrected in `family.json` here.",
         "guides": "Read the guide against what it names, correct it, and run `python3 tools/drift.py --read <guide>`.", "about": "`python3 tools/drift.py --here` writes it, with the right of the operator."}


def to_github(method, path, data):
    return parse(run("gh", "api", "--method", method, f"repos/{HERE}/{path}".rstrip("/"), *(["--input", "-"] if data else []), data=json.dumps(data).encode() if data else None, timeout=60) or b"null", "GitHub")


# The operator's own computer

HOURS = {"sync.yml": 2, "drift.yml": 8}


def written(name, value):
    if name in HOURS:
        to_github("POST", f"actions/workflows/{name}/dispatches", {"ref": "main"})
    elif name == "topics":
        to_github("PUT", "topics", {"names": value})
    else:
        to_github("PATCH", "", {name: value})


def asleep(at, now=None):
    """The workflows GitHub should have started by the clock and did not: it may leave out runs, and says nothing."""
    late = []
    for file, hours in HOURS.items():
        try:
            last = at.here(f"/actions/workflows/{file}/runs?branch=main&per_page=1")["workflow_runs"]
            begun = calendar.timegm(time.strptime(last[0]["created_at"], "%Y-%m-%dT%H:%M:%SZ")) if last else 0
        except (KeyError, TypeError, ValueError) as error:
            raise Unreached(f"GitHub's runs of {file}: {error!r}") from None
        if (now or time.time()) - begun > hours * 3600:
            late.append(file)
    return late


def here(at, write=None, shortcuts=None):
    """Description, topics and shortcuts: written, then read again. A workflow that sleeps is started."""
    _, want = table(at.root)
    good, write = True, write or written
    try:
        for file in asleep(at):
            write(file, None)
            print(f"{file} had not run for {HOURS[file]} hours and is started")
    except Refused as error:
        good = False
        print(f"not started: {error}", file=sys.stderr)
    try:
        if about(at):
            for name, value in want.items():
                write(name, value)
            if left := about(at):
                raise Refused("; ".join(f.what for f in left))
            print("description, address and topics written")
    except Refused as error:
        good = False
        print(f"not written: description and topics: {error}", file=sys.stderr)
    shortcuts = shortcuts or (lambda *words: subprocess.run([sys.executable, at.root / "tools/shortcuts.py", *words], timeout=300).returncode)
    now = shortcuts("--check")             # 0 right, 1 wrong; anything else is no answer, and then nothing is written
    if now not in (0, 1) or now and (shortcuts() or shortcuts("--check")):
        good = False
        print("not repaired: the shortcuts on the desktop" if now == 1 else "not looked at: the shortcuts on the desktop", file=sys.stderr)
    return 0 if good else 1


def main(words=None, at=None, ask=to_github):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("--check", "--repair", "--here"):
        mode.add_argument(name, action="store_true")
    mode.add_argument("--read", metavar="GUIDE")
    parser.add_argument("--built", type=Path, help="the website built from what is here")
    parser.add_argument("--forms", type=Path, help="what tools/browser/every.mjs found")
    parser.add_argument("--memory", type=Path, help="since when each finding stands; with it issues are opened and closed")
    given = parser.parse_args(words)
    try:
        if given.read:
            read(ROOT, given.read)
            return 0
        at = at or At(ROOT, given.built and given.built.absolute(), given.forms)
        if given.here:
            return here(at)
        at.found = found = look(at)
        print(told(found))
        if given.check:
            return 1 if any(f.how != "wait" for findings in found.values() for f in findings) else 0
        failed, commit = {}, None
        with sync.locked(at.root):
            commit = sync.push(at.root, make=lambda tree: repair(tree, at, failed))
        print(f"pushed {commit}" if commit else "nothing to repair here")
        publish = any(f.how == "publish" for findings in found.values() for f in findings)
        if "GITHUB_OUTPUT" in os.environ:
            head = commit or run("git", "rev-parse", "refs/remotes/origin/main", cwd=at.root).decode().strip()
            changed = run("git", "diff", "--name-only", f"{head}^", head, cwd=at.root).decode() if commit else ""
            with open(os.environ["GITHUB_OUTPUT"], "a") as out:
                out.write(f"commit={head}\npushed={'yes' if commit else ''}\npublish={'yes' if publish or re.search('^(symbols|identity)/', changed, re.M) else ''}\n")
        if given.memory:
            known, now = {}, int(time.time())
            if given.memory.is_file():
                known = parse(given.memory.read_bytes(), str(given.memory))
            for name, why in failed.items():
                found[name].append(Found("changed", f"could not be repaired: {why}", "person"))
            found, once = confirmed(found, known)
            found = apart(found, known)
            known = remember(known, found, now)
            issues(found, known, now, ask)
            known[ONCE] = once
            readme.put({given.memory: json.dumps(known, indent=1).encode()})
        return 1 if failed else 0
    except (Refused, OSError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
