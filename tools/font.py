#!/usr/bin/env python3
"""What the Iodine font holds, read from the latest release of Impossible Fonts.

    python3 tools/font.py <file.json>

The answer names the release and, for each code point of the font, the names
Segoe Fluent Icons and Segoe MDL2 Assets have for it.
"""
import io
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

from sync import Refused, digest, github, parse, run

FONTS = "rizonesoft/ImpossibleFonts"
ASSET, MAP, FONT = "iodine.zip", "iodine/docs/iodine-map.json", "iodine/fonts/ttf/Iodine-Regular.ttf"


def latest(ask=lambda path: github(path, FONTS)):
    """(tag, SHA-256 of the archive) of the latest release that is no draft."""
    release = ask("releases/latest")
    try:
        found = [a["digest"] for a in release["assets"] if a["name"] == ASSET]
        if len(found) == 1 and re.fullmatch(r"sha256:[0-9a-f]{64}", found[0] or "") and re.fullmatch(r"v[\w.]+", release["tag_name"]):
            return release["tag_name"], found[0].removeprefix("sha256:")
    except (KeyError, TypeError):
        pass
    raise Refused(f"the latest release of Impossible Fonts has no {ASSET} with a digest")


def download(tag):
    with tempfile.TemporaryDirectory() as place:
        run("gh", "release", "download", tag, "-R", FONTS, "-p", ASSET, "-D", place)
        return (Path(place) / ASSET).read_bytes()


def read(tag, sha, archive):
    if digest(archive) != sha:
        raise Refused(f"{ASSET} of {tag} is not what its release says: another digest")
    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as files:
            if files.getinfo(FONT).file_size == 0 or files.getinfo(MAP).file_size > 1 << 24:
                raise Refused(f"{ASSET} of {tag} is damaged")
            listed = parse(files.read(MAP), MAP)
    except (KeyError, zipfile.BadZipFile) as error:
        raise Refused(f"{ASSET} of {tag} is not the Iodine font: {error}") from None
    codes = {}
    for code, entry in listed.items() if isinstance(listed, dict) else ():
        if not re.fullmatch(r"[0-9A-F]{4,6}", code) or not isinstance(entry, dict):
            raise Refused(f"{MAP} of {tag}: a wrong entry {code!r}")
        names = [entry.get("segoe"), entry.get("mdl2")]
        codes[code] = sorted({n for n in names if isinstance(n, str) and re.fullmatch(r"\w+", n)})
    if not codes:
        raise Refused(f"{MAP} of {tag} lists no code point")
    return {"release": tag, "codes": dict(sorted(codes.items()))}


def coverage():
    tag, sha = latest()
    return read(tag, sha, download(tag))


if __name__ == "__main__":
    try:
        Path(sys.argv[1]).write_text(json.dumps(coverage(), indent=1) + "\n")
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        sys.exit(2)
