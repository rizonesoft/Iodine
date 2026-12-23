#!/usr/bin/env python3
"""The parts of README.md that a program can know: badges, counts, pictures and the links of the family.

    python3 tools/readme.py             write them
    python3 tools/readme.py --check     are they, and the pictures, up to date?
    python3 tools/readme.py --pictures <built website>    take the pictures anew, then write them

Each part stands between <!-- made:name --> and <!-- /made:name -->. All other text is the writer's and is left as it is.
docs/images/made.json says from what the pictures were taken.
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from sync import Refused, digest, parse, run

ROOT = Path(__file__).resolve().parent.parent
HOME, HERE = "https://iodine.impossibleos.co/", "rizonesoft/Iodine"
PICTURES = ("site-light.png", "site-dark.png")


def family(root):
    """The other members, as the website and the README link them."""
    links = parse((root / "family.json").read_bytes(), "family.json").get("links")
    good = {"name": r"[A-Za-z ]{1,40}", "short": r"[A-Za-z ]{1,20}", "address": r"https://[a-z0-9.-]+/", "repository": r"rizonesoft/[A-Za-z0-9-]+"}
    if not isinstance(links, list) or not links:
        raise Refused("family.json: no links")
    for one in links:
        if not isinstance(one, dict) or set(one) != set(good) or not all(isinstance(one[k], str) and re.fullmatch(p, one[k]) for k, p in good.items()):
            raise Refused(f"family.json: a link is not name, short name, address and repository: {one}")
    return links


def source(root):
    """What the pictures show: the website's own files, the symbols and the icon."""
    files = [*sorted((root / "site").glob("*.*")), root / "symbols/index.json", root / "symbols/sync.json", root / "identity/brand.json", Path(__file__).parent / "browser/pictures.mjs"]
    return digest(b"".join(digest(p.read_bytes()).encode() for p in files) + json.dumps(family(root)).encode())


def parts(root):
    symbols = parse((root / "symbols/index.json").read_bytes(), "symbols/index.json")
    styles = [s for s in ("regular", "filled", "accent") if any(s in one["styles"] for one in symbols)]
    drawings = sum(len(s["styles"]) * len(s["sizes"]) for s in symbols)
    sizes = " and ".join(str(n) for n in sorted({n for s in symbols for n in s["sizes"]}))
    count = {style: sum(style in s["styles"] for s in symbols) for style in styles}
    badge = lambda label, text, colour, to: f"[![{label}: {text}](https://img.shields.io/badge/{shield(label)}-{shield(text)}-{colour})]({to})"
    runs = lambda name, file: f"[![{name}](https://github.com/{HERE}/actions/workflows/{file}/badge.svg?branch=main)](https://github.com/{HERE}/actions/workflows/{file})"
    return {
        "badges": "\n".join([runs("Tests", "tests.yml"), runs("Site", "pages.yml"), runs("Sync", "sync.yml"),
                             badge("Symbols", f"{len(symbols):,}", "0078D4", HOME), badge("Sizes", f"{sizes} px", "262D3A", "#what-makes-them-different"),
                             badge("License", "MIT", "blue", "LICENSE")]),
        "counts": f"**{len(symbols):,} symbols, {drawings:,} drawings:** " + ", ".join(f"{count[s]:,} in {s.capitalize()}" for s in styles) + f", each drawn for {sizes} pixels.",
        "pictures": f"""<a href="{HOME}"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/{PICTURES[1]}">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/{PICTURES[0]}">
  <img alt="The website: a search over a grid of the symbols, and beside it one symbol with each of its pixels, its styles and the form to copy or save it in." src="docs/images/{PICTURES[0]}" width="100%">
</picture></a>""",
        "family": " · ".join(f"[{one['name']}]({one['address']})" for one in family(root)),
    }


def shield(text):
    return text.replace("-", "--").replace("_", "__").replace(" ", "%20").replace(",", "%2C")


def written(root):
    """README.md as it should be. Anything but one pair of marks for each part stops it."""
    text = (root / "README.md").read_bytes().decode()      # line endings are the writer's too
    made = parts(root)
    marks = re.findall(r"<!-- (/?)made:([a-z]+) -->", text)
    if sorted(marks) != sorted((end, name) for name in made for end in ("", "/")):
        raise Refused(f"README.md: each of {', '.join(made)} needs one <!-- made:name --> and one <!-- /made:name -->")
    for name, part in made.items():
        start, end = f"<!-- made:{name} -->", f"<!-- /made:{name} -->"
        if text.index(start) > text.index(end) or "made:" in text[text.index(start) + len(start):text.index(end)]:
            raise Refused(f"README.md: the marks of {name} are out of order")
        text = text[:text.index(start) + len(start)] + "\n" + part + "\n" + text[text.index(end):]
    return text


def stale(root):
    """The parts and pictures that are not what they should be, by name."""
    now, should = (root / "README.md").read_bytes().decode(), written(root)
    cut = lambda text, name: text.split(f"<!-- made:{name} -->")[1].split(f"<!-- /made:{name} -->")[0]
    found = [f"README.md, {name}" for name in parts(root) if cut(now, name) != cut(should, name)]
    record = root / "docs/images/made.json"
    about = parse(record.read_bytes(), "docs/images/made.json") if record.exists() else {}
    for name in PICTURES:
        there = root / "docs/images" / name
        if not there.exists() or digest(there.read_bytes()) != about.get("files", {}).get(name):
            found.append(f"docs/images/{name}")
    if about.get("from") != source(root):
        found.append("docs/images, made from an older website")
    return found


def put(files):
    """{path: bytes}: all are on the disk before the first takes its place, in the order given."""
    ready = {}
    try:
        for path, data in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".new-", delete=False) as new:
                ready[path] = Path(new.name)
                new.write(data)
                new.flush()
                os.fsync(new.fileno())
            ready[path].chmod(0o644)
        for path, new in ready.items():
            new.replace(path)
    finally:
        for new in ready.values():
            new.unlink(missing_ok=True)


def photographs(root, built):
    """{path: bytes} of the pictures, taken of a website built from what is here, and of their record."""
    if parse((built / "data/build.json").read_bytes(), "data/build.json").get("from") != source(root):
        raise Refused(f"{built} is not built from what is here: build it again")
    with tempfile.TemporaryDirectory() as place:
        run("node", str(ROOT / "tools/browser/pictures.mjs"), str(built), place)
        new = {name: (Path(place) / name).read_bytes() for name in PICTURES}
    made = {"from": source(root), "files": {name: digest(data) for name, data in new.items()}}
    return {**{root / "docs/images" / name: data for name, data in new.items()}, root / "docs/images/made.json": (json.dumps(made, indent=1) + "\n").encode()}


def main(words, root=ROOT):
    try:
        if words == ["--check"]:
            found = stale(root)
            print("\n".join(f"stale: {f}" for f in found) or "README.md and its pictures are up to date")
            return 1 if found else 0
        if len(words) == 2 and words[0] == "--pictures":
            text = written(root)        # it refuses before anything is replaced
            put({**photographs(root, Path(words[1])), root / "README.md": text.encode()})
            print("pictures and README.md written")
            return 0
        elif words:
            print(__doc__.strip(), file=sys.stderr)
            return 2
        text = written(root)
        if text.encode() != (root / "README.md").read_bytes():
            put({root / "README.md": text.encode()})
            print("README.md written")
        else:
            print("README.md: nothing new")
        return 0
    except (Refused, OSError, UnicodeError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
