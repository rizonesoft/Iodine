#!/usr/bin/env python3
"""What the Iodine font holds, read from the latest release of Impossible Fonts.

    python3 tools/font.py <file.json>

The answer names the release and, for each code point of the font, the names
Segoe Fluent Icons and Segoe MDL2 Assets have for it.
"""
import io
import json
import re
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

from sync import Refused, Unreached, digest, github, parse

FONTS = "rizonesoft/ImpossibleFonts"
ASSET, MAP, FONT = "iodine.zip", "iodine/docs/iodine-map.json", "iodine/fonts/ttf/Iodine-Regular.ttf"
SOURCES = "families/iodine/source/sdk/icons/regular"     # there, the SDK's files each release was made from
MOST = 1 << 24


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
    """The archive, and never more of it than is allowed."""
    try:
        done = subprocess.run(["curl", "--silent", "--show-error", "--fail", "--location", "--proto", "=https", "--max-time", "120", "--max-filesize", str(MOST), "--",
                               f"https://github.com/{FONTS}/releases/download/{tag}/{ASSET}"], capture_output=True, timeout=150)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Unreached(f"{ASSET} of {tag}: {error}") from None
    if done.returncode:
        raise Unreached(f"{ASSET} of {tag}: {done.stderr.decode(errors='replace').strip()[:200]}")
    return done.stdout


def drawings(tag, ask=lambda path: github(path, FONTS)):
    """{name: git's digest} of the drawings of Impossible SDK the release was made from."""
    listed = ask(f"git/trees/{tag}:{SOURCES}")
    try:
        found = {e["path"].removesuffix(".20.svg"): e["sha"] for e in listed["tree"] if e["path"].endswith(".20.svg") and re.fullmatch("[0-9a-f]{40}", e["sha"])}
        if listed["truncated"] is False and found:
            return found
    except (KeyError, TypeError, AttributeError):
        pass
    raise Refused(f"the drawings {tag} was made from are not listed whole")


def state(name, codes, fonts, own):
    """(code point, what the font shows there): "same", "older", "other", or (None, "") when it has none.

    own is git's digest of the present drawing. The best code point of a symbol counts."""
    best = (None, "")
    for code in codes:
        if code in fonts["codes"]:
            there = fonts["from"].get(code)
            what = "other" if there != name else "same" if fonts["drawings"][name] == own else "older"
            if ["", "other", "older", "same"].index(what) > ["", "other", "older", "same"].index(best[1]):
                best = (code, what)
    return best


def characters(data):
    """The characters a TrueType font has a drawing for; every table is held against its own sum first."""
    kind, count = struct.unpack_from(">4sH", data)
    if kind not in (b"\0\1\0\0", b"OTTO"):
        raise ValueError("no font")
    tables = {}
    for n in range(count):
        name, wanted, at, size = struct.unpack_from(">4s3I", data, 12 + 16 * n)
        table = data[at:at + size]
        whole = table[:8] + bytes(4) + table[12:] if name == b"head" else table      # head holds the sum of the file
        whole += bytes(-len(whole) % 4)
        if len(table) != size or sum(struct.unpack(f">{len(whole) // 4}I", whole)) & 0xFFFFFFFF != wanted:
            raise ValueError(f"table {name.decode('latin-1')}")
        tables[name] = table
    if lost := {b"head", b"maxp", b"hhea", b"hmtx", b"cmap"} - set(tables) or not {b"glyf", b"CFF "} & set(tables):
        raise ValueError(f"tables are missing: {lost}")
    glyphs, table, found = struct.unpack_from(">4xH", tables[b"maxp"])[0], tables[b"cmap"], set()
    for n in range(struct.unpack_from(">2xH", table)[0]):
        at = struct.unpack_from(">4xI", table, 4 + 8 * n)[0]
        kind = struct.unpack_from(">H", table, at)[0]
        if kind == 12:
            for g in range(struct.unpack_from(">I", table, at + 12)[0]):
                first, last, glyph = struct.unpack_from(">3I", table, at + 16 + 12 * g)
                found.update(c for c in range(first, min(last, 0x10FFFF) + 1) if 0 < glyph + c - first < glyphs)
        elif kind == 4:
            half = struct.unpack_from(">H", table, at + 6)[0]
            lasts, firsts, moves, places = (struct.unpack_from(f">{half // 2}H", table, at + 14 + half * k + (2 if k else 0)) for k in range(4))
            for k, (first, last) in enumerate(zip(firsts, lasts)):
                for c in range(first, last + 1):
                    glyph = c
                    if places[k]:
                        glyph = struct.unpack_from(">H", table, at + 16 + 3 * half + 2 * k + places[k] + 2 * (c - first))[0]
                    if (not places[k] or glyph) and 0 < (glyph + moves[k]) % 65536 < glyphs:
                        found.add(c)
    return found


def read(tag, sha, archive):
    if digest(archive) != sha:
        raise Refused(f"{ASSET} of {tag} is not what its release says: another digest")
    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as files:
            if not 0 < files.getinfo(FONT).file_size <= MOST >> 1 or files.getinfo(MAP).file_size > MOST:
                raise Refused(f"{ASSET} of {tag} is damaged")
            listed, has = parse(files.read(MAP), MAP), characters(files.read(FONT))
    except (struct.error, IndexError, ValueError) as error:
        raise Refused(f"{FONT} of {tag} is damaged: {error}") from None
    except (KeyError, zipfile.BadZipFile) as error:
        raise Refused(f"{ASSET} of {tag} is not the Iodine font: {error}") from None
    codes, sources = {}, {}
    for code, entry in listed.items() if isinstance(listed, dict) else ():
        if not re.fullmatch(r"[0-9A-F]{4,6}", code) or not isinstance(entry, dict):
            raise Refused(f"{MAP} of {tag}: a wrong entry {code!r}")
        names = [entry.get("segoe"), entry.get("mdl2")]
        codes[code] = sorted({n for n in names if isinstance(n, str) and re.fullmatch(r"\w+", n)})
        if entry.get("how") == "SDK" and isinstance(entry.get("source"), str):
            sources[code] = entry["source"]
    if missing := sorted(c for c in codes if int(c, 16) not in has):
        raise Refused(f"{MAP} of {tag} lists what the font does not have: {', '.join(missing[:5])}")
    if not codes:
        raise Refused(f"{MAP} of {tag} lists no code point")
    return {"release": tag, "codes": dict(sorted(codes.items())), "from": dict(sorted(sources.items()))}


def coverage():
    tag, sha = latest()
    found = read(tag, sha, download(tag))
    known = drawings(tag)
    if lost := sorted(set(found["from"].values()) - set(known)):
        raise Refused(f"{tag} names drawings it does not have: {', '.join(lost[:5])}")
    return {**found, "drawings": {name: known[name] for name in sorted(set(found["from"].values()))}}


if __name__ == "__main__":
    try:
        Path(sys.argv[1]).write_text(json.dumps(coverage(), indent=1) + "\n")
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        sys.exit(2)
