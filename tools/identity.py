#!/usr/bin/env python3
"""The icon and banners of Iodine, taken from Impossible Brand, which draws them.

    python3 tools/identity.py --commit <Brand commit>     from the published repository
    python3 tools/identity.py --draft <folder> <note>     from a folder Brand has not committed yet
    python3 tools/identity.py --check                     are the files those the record names?

identity/brand.json records where each file came from and its digest.
"""
import json
import re
import sys
import tempfile
from pathlib import Path

from sync import Refused, digest, exchange, discard, parse, run

ROOT = Path(__file__).resolve().parent.parent
BRAND, PLACE = "rizonesoft/ImpossibleBrand", "identity/programs/iodine"
FILES = {"icon.ico": "icon.ico", "icon.svg": "icon/icon.svg", "icon-small.svg": "icon/icon-small.svg", "icon-64.png": "png/icon-64.png",
         "icon-256.png": "png/icon-256.png", "banner-light.png": "banner-light.png", "banner-dark.png": "banner-dark.png",
         "social-preview.png": "social-preview.png"}
STARTS = {".png": b"\x89PNG\r\n\x1a\n", ".ico": b"\0\0\1\0", ".svg": b"<svg "}


def taken(read):
    """The files, each looked at before anything here is replaced."""
    files = {}
    for name, there in FILES.items():
        data = read(there)
        if not data.startswith(STARTS[Path(name).suffix]) or len(data) > 1 << 23:
            raise Refused(f"{there}: not a {Path(name).suffix} file")
        if name.endswith(".svg") and re.search(rb"<!|<script|<foreignObject|\son\w+=|href=[\"'](?!#)", data):
            raise Refused(f"{there}: holds more than a drawing")
        files[name] = data
    return files


def put(root, files, source):
    folder, new = root / "identity", root / "build/identity.new"
    record = {"repository": BRAND, "path": PLACE, **source, "files": {n: digest(d) for n, d in sorted(files.items())}}
    kept = {"README.md": (folder / "README.md").read_bytes()}
    discard(new)
    new.mkdir(parents=True)
    for name, data in {**kept, **files, "brand.json": (json.dumps(record, indent=1) + "\n").encode()}.items():
        (new / name).write_bytes(data)
    exchange(new, folder)
    discard(new)


def changed(root):
    """Names in identity/ that are not what the record says."""
    record = parse((root / "identity/brand.json").read_bytes(), "brand.json")["files"]
    there = {p.name: digest(p.read_bytes()) for p in (root / "identity").iterdir() if p.name not in ("README.md", "brand.json")}
    return sorted(n for n in set(record) | set(there) | set(FILES) if record.get(n) != there.get(n) or n not in FILES)


def main(given):
    if given == ["--check"]:
        if wrong := changed(ROOT):
            raise Refused(f"not as Brand drew them: {', '.join(wrong)}")
        print("identity/ is what brand.json names")
    elif len(given) == 3 and given[0] == "--draft":
        put(ROOT, taken(lambda p: (Path(given[1]) / p).read_bytes()), {"commit": None, "note": given[2]})
    elif len(given) == 2 and given[0] == "--commit" and re.fullmatch("[0-9a-f]{40}", given[1]):
        with tempfile.TemporaryDirectory() as place:
            run("git", "init", "-q", place)
            run("git", "fetch", "-q", "--depth", "1", f"https://github.com/{BRAND}", given[1], cwd=place)
            put(ROOT, taken(lambda p: run("git", "show", f"{given[1]}:{PLACE}/{p}", cwd=place)), {"commit": given[1]})
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (Refused, OSError) as error:
        print(f"refused: {error}", file=sys.stderr)
        sys.exit(2)
