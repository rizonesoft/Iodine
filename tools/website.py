#!/usr/bin/env python3
"""iodine.impossibleos.co, built whole from symbols/ and site/.

    python3 tools/website.py --out <folder> [--font <file.json>]

--font takes a saved answer of tools/font.py; without it the latest release of
Impossible Fonts is read. The folder is written beside its place, checked, and
then takes it in one step: a build that fails leaves the old one as it is.
"""
import argparse
import io
import json
import math
import os
import re
import sys
import time
import zipfile
from collections import Counter, defaultdict
from html import escape
from pathlib import Path

import font
from readme import HERE, family, source
from sync import SDK, Refused, blob, digest, discard, exchange, file_of, parse, rows, run

ROOT = Path(__file__).resolve().parent.parent
HOME = "https://iodine.impossibleos.co"
STYLES = ("regular", "filled", "accent")
FIRST = 160       # symbols that are in the first page itself
RELATED = 12
SHOWS = {"same": "This drawing", "older": "An older drawing", "other": "Another drawing"}
COPIED = ("style.css", "app.js", "search.js", "export.js", "fonts/inter.woff2", "fonts/plus-jakarta-sans.woff2",
          "fonts/OFL-inter.txt", "fonts/OFL-plus-jakarta-sans.txt")


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


class Site:
    def __init__(self, root, fonts, made_of):
        if not re.fullmatch(r"[0-9a-f]{40}", made_of):
            raise Refused(f"the website is made of a commit, not of {made_of!r}")
        self.root, self.fonts, self.made_of, self.files = root, fonts, made_of, {}
        top = root / "symbols"
        data = {name: (top / name).read_bytes() for name in ("index.json", "manifest.json", "legacy-aliases.json", "moved.json", "sync.json")}
        read = {name: parse(content, name) for name, content in data.items()}
        self.symbols = read["index.json"]
        self.known = rows(data)
        self.moved, self.commit = read["moved.json"], read["sync.json"]["commit"]
        self.names = defaultdict(list)     # what else a symbol was or is called
        self.codes = {s["name"]: [s["codepoint"][2:]] if s["codepoint"] else [] for s in self.symbols}
        for code, name in read["legacy-aliases.json"].items():
            self.codes[name].append(code.removeprefix("U+"))
        for old, name in self.moved.items():
            if name:
                self.names[name].append(old)
        for name, codes in self.codes.items():
            for other in (n for c in codes for n in fonts["codes"].get(c, []) if n != name and n not in self.names[name]):
                self.names[name].append(other)
        self.pictures, self.drawn, self.parts = {}, {}, {}     # what is in a drawing, the files, first or second part
        for s in self.symbols:
            first = (top / file_of(s["name"], "regular", 16, True)).exists()
            for style in s["styles"]:
                for size in (16, 20):
                    svg = (top / file_of(s["name"], style, size, first)).read_bytes()
                    self.pictures[s["name"], style, size] = self.inside(svg.decode())
                    self.drawn[file_of(s["name"], style, size, True)] = svg      # both parts in one folder
            self.parts[s["name"]] = 1 if first else 2
        self.shown = {s["name"]: font.state(s["name"], self.codes[s["name"]], fonts, blob(self.drawn[file_of(s["name"], "regular", 20, True)])) for s in self.symbols}
        self.asset = f"https://github.com/{font.FONTS}/releases/download/{fonts['release']}/{font.ASSET}"
        self.family = family(root)
        self.templates = {name: (root / "site" / name).read_text() for name in ("page.html", "browser.html")}
        parts = [compact(sorted(self.pictures.items())), *data.values(), compact(fonts), compact(self.family), Path(__file__).read_bytes(),
                 *(p.read_bytes() for folder in ("site", "identity") for p in sorted((root / folder).rglob("*")) if p.is_file())]
        style = (root / "site/style.css").read_text()     # the only place that holds a colour
        light, dark = (dict(re.findall(r"--([\w-]+):(#[0-9a-f]{6})\b", re.search(start + r"\{(.*?)\}", style, re.S)[1])) for start in (r":root", r":root\[data-theme=dark\]"))
        self.colours = {"light": light["bg"], "dark": dark["bg"], "ink": light["ink"], "second": light["acc"]}
        self.batch = digest(b"".join(digest(p).encode() for p in parts))[:12]
        self.count = 0

    @staticmethod
    def inside(svg):
        """What a drawing holds: with the same words around it, it is the file again."""
        found = re.fullmatch(r'<svg xmlns="http://www\.w3\.org/2000/svg" viewBox="0 0 (\d+) \1" width="\1" height="\1">(.*)</svg>\n', svg, re.S)
        if not found:
            raise Refused(f"a drawing opens in a way this build does not know: {svg[:120]}")
        return found[2]

    def svg(self, name, style, drawn, size=None):
        self.count += 1   # every drawing of a page has masks of its own
        inner = re.sub(r'(\bid="|url\(#)', rf"\g<1>s{self.count}-", self.pictures[name, style, drawn])
        size = size or drawn
        return f'<svg viewBox="0 0 {drawn} {drawn}" width="{size}" height="{size}" aria-hidden="true" focusable="false">{inner}</svg>'

    def fill(self, template, **values):
        def value(found):
            kind, _, name = found[1].partition(":")
            return self.svg(name, "regular", 20) if kind == "icon" else str((self.colours | values)[kind])
        return re.sub(r"\{\{([\w:]+)\}\}", value, template)

    def page(self, path, title, description, main, head=""):
        if path.endswith("/") or not path:
            head = f'<link rel="canonical" href="{HOME}/{path}">\n' + head if "canonical" not in head else head
            path += "index.html"
        shell = self.fill(self.templates["page.html"].replace("{{main}}", "\0"), batch=self.batch, home=HOME, family="".join(f'<a href="{m["address"]}" title="{m["name"]}">{m["short"]}</a>' for m in self.family), title=escape(title), description=escape(description), head=head)
        self.files[path] = shell.replace("\0", main).encode()

    def cell(self, name, drawn, size):
        flips = " flips" if self.known[name]["mirror"] else ""
        return f'<a class="cell{flips}" href="/icons/{name}/" aria-label="{name}" title="{name}">{self.svg(name, "regular", drawn, size)}</a>'

    def article(self, s, related):
        name, codes = s["name"], self.codes[s["name"]]
        same = re.sub(r"\W", "", s["meaning"]).lower() == name.lower()   # "Save" need not say "save" under it
        says = "" if same else f'<p class="says">{escape(s["meaning"][:1].upper() + s["meaning"][1:]).rstrip(".")}.</p>'
        large = "".join(f'<figure><div class="px" data-n="{n}" style="--n:{n}">{self.svg(name, "regular", n)}</div><figcaption>{n} pixels</figcaption></figure>' for n in (16, 20))
        styles = "".join(f'<label><input type="radio" name="shown" value="{style}"{" checked" if style == "regular" else ""} disabled>'
                         f'<span class="true">{self.svg(name, style, 16)}{self.svg(name, style, 20)}</span>{style.capitalize()}</label>' for style in s["styles"])
        facts = [("Role", s["role"].capitalize())]
        if codes:
            facts.append(("Code point", ", ".join(f"<code>{'U+' + c}</code>" for c in codes)))
        else:
            facts.append(("Code point", "None"))
        code, shows = self.shown[name]
        facts.append(("Iodine font", f"{SHOWS[shows]}, in {escape(self.fonts['release'].removeprefix('v'))}" if code else "Not in the font"))
        if s["fluent"]:
            facts.append(("Fluent name", escape(", ".join(s["fluent"]))))
        if self.names[name]:
            facts.append(("Also called", escape(", ".join(self.names[name]))))
        facts.append(("Right to left", "Flips" if s["mirror"] else "Stays as it is"))
        given = {"name": name, "mirror": "yes" if s["mirror"] else "", "font": self.asset, "code": code or "", "shows": shows, "c": s.get("c") or "", "more": "yes" if self.parts[name] == 2 else ""}
        own = "".join(f' data-{k}="{escape(v)}"' for k, v in given.items() if v)
        files = "".join(f'<span>{style.capitalize()} ' + " ".join(f'<a href="/svg/{file_of(name, style, n, True)}" download aria-label="{style.capitalize()}, {n} pixels">{n}</a>' for n in (16, 20)) + "</span>" for style in s["styles"])
        take = (f'<div class="take"{own}><h2>Copy or save</h2>'
                f'<p class="raw"><b>As drawn</b> {files}</p></div>')
        few = f'<h2>Related symbols</h2><div class="few">{"".join(self.cell(n, 20, 20) for n in related)}</div>' if related else ""
        return (f'<article class="symbol{" flips" if s["mirror"] else ""}"><h1>{name}</h1>{says}'
                f'<div class="pixels">{large}</div>'
                '<div class="seg view" role="radiogroup" aria-label="Large view" hidden><label><input type="radio" name="view" value="pixels" checked>Pixels</label><label><input type="radio" name="view" value="outline">Outline</label></div>'
                f'<h2 id="styles">Styles at true size</h2><div class="styles" role="radiogroup" aria-labelledby="styles">{styles}</div>{take}'
                f'<dl class="facts">{"".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts)}</dl>{few}</article>')

    def related(self):
        """For each symbol those that share the rarest words of its name and meaning."""
        words, having = {}, defaultdict(list)
        for s in self.symbols:
            own = re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+", s["name"])
            weight = Counter({w.lower(): 3 for w in own})
            for w in re.findall(r"[a-z]{4,}", s["meaning"].lower()):
                weight.setdefault(w, 1)
            words[s["name"]] = weight
            for w in weight:
                having[w].append(s["name"])
        total = len(self.symbols)
        for s in self.symbols:
            score = Counter()
            for w, mine in words[s["name"]].items():
                if len(having[w]) <= total / 8:
                    for other in having[w]:
                        score[other] += mine * words[other][w] * math.log(total / len(having[w]))
            score.pop(s["name"], None)
            yield s, [n for n, points in sorted(score.items(), key=lambda x: (-x[1], x[0]))[:RELATED] if points > 5]

    def build(self):
        counts, total = Counter(s["role"] for s in self.symbols), len(self.symbols)
        number = f"{total:,}"
        roles = "\n".join(f'<label><input type="radio" name="role" value="{v}"{"" if v else " checked"}>{t}<span>{n:,}</span></label>'
                          for v, t, n in [("", "All roles", total)] + [(r, r.capitalize(), counts[r]) for r in sorted(counts)])
        self.page("", "Impossible Iodine: the symbols of Impossible OS", f"Find any of {number} symbols by name, meaning or code point and see its pixels. Drawn for 16 and for 20 pixels, in Regular, Filled and Accent.",
                  self.fill(self.templates["browser.html"], roles=roles, count=number, first="".join(self.cell(s["name"], 20, 40) for s in self.symbols[:FIRST]),
                            commit=self.commit, short=self.commit[:8], font=self.asset, release=self.fonts["release"], version=self.fonts["release"].removeprefix("v")),
                  f'<meta name="commit" content="https://github.com/{HERE}/commit/{self.made_of}">\n')
        plain = '<main class="page" id="main" tabindex="-1">{}</main>'
        for s, related in self.related():
            says = s["meaning"][:1].upper() + s["meaning"][1:].rstrip(".")
            code = f" Code point {s['codepoint']}." if s["codepoint"] else ""
            self.page(f"icons/{s['name']}/", f"{s['name']} symbol, Iodine", f"{says}. The symbol {s['name']} of Impossible OS, drawn for 16 and for 20 pixels in {', '.join(s['styles'])}.{code}",
                      plain.format('<a class="back" href="/">All symbols</a>' + self.article(s, related)))
        for old, name in self.moved.items():
            if name:
                self.page(f"icons/{old}/", f"{old} is now {name}, Iodine", f"The symbol {old} is now called {name}.",
                          plain.format(f'<h1>{old} is now {name}</h1><p class="lead"><a href="/icons/{name}/">Go to {name}</a></p>'),
                          f'<link rel="canonical" href="{HOME}/icons/{name}/">\n<meta http-equiv="refresh" content="0;url=/icons/{name}/">\n')
            else:
                self.page(f"icons/{old}/", f"{old} is gone, Iodine", f"The symbol {old} is no longer part of Iodine.",
                          plain.format(f'<h1>{old} is gone</h1><p class="lead">This symbol is no longer part of Iodine. <a href="/?q={old}">Search for one like it</a> or see <a href="/icons/">all symbols</a>.</p>'),
                          '<meta name="robots" content="noindex">\n')
        listed = "".join(f'<h2 id="{r}">{r.capitalize()}</h2><ul class="all">{"".join(f"<li><a href=/icons/{n}/>{self.svg(n, "regular", 20)}{n}</a></li>" for n in sorted((s["name"] for s in self.symbols if s["role"] == r), key=str.lower))}</ul>' for r in sorted(counts))
        jump = "".join(f'<a href="#{r}">{r.capitalize()} ({counts[r]:,})</a>' for r in sorted(counts))
        self.page("icons/", f"All {number} symbols, Iodine", f"Every symbol of Impossible OS by name, in {len(counts)} roles.",
                  plain.format(f'<a class="back" href="/">Search the symbols</a><h1>All {number} symbols</h1><nav class="jump" aria-label="Roles">{jump}</nav>{listed}'))
        self.page("404.html", "Not found, Iodine", "This page is not here.",
                  plain.format('<h1>This page is not here</h1><p class="lead">The address may be mistyped, or the symbol may have another name. <a href="/">Search the symbols</a> or see <a href="/icons/">all of them</a>.</p>'),
                  '<meta name="robots" content="noindex">\n')
        self.data()
        for name in COPIED:
            self.files[name] = (self.root / "site" / name).read_bytes()
        self.files["style.css"] = (self.root / "site/fonts/faces.css").read_bytes() + self.files["style.css"]
        for name in ("icon.ico", "icon.svg", "icon-small.svg", "icon-256.png", "social-preview.png"):
            self.files[name] = (self.root / "identity" / name).read_bytes()
        licence = (self.root / "LICENSE").read_bytes()
        self.files["LICENSE.txt"] = licence
        self.files.update({f"svg/{path}": svg for path, svg in self.drawn.items()})
        self.files["download/iodine-symbols.zip"] = self.whole(licence)
        self.files["CNAME"] = HOME.removeprefix("https://").encode() + b"\n"
        self.files["robots.txt"] = f"User-agent: *\nAllow: /\nSitemap: {HOME}/sitemap.xml\n".encode()
        addresses = ["", "icons/"] + [f"icons/{s['name']}/" for s in self.symbols]
        self.files["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + "".join(f"<url><loc>{HOME}/{a}</loc></url>\n" for a in addresses) + "</urlset>\n").encode()
        self.links()
        self.files["data/files.json"] = compact(sorted([*self.files, "data/files.json", "site.json"]))     # tells the next publication what has to go
        # Impossible SDK reads this, and then every file named in it, sixteen at once. GitHub Pages refuses that for all of svg/,
        # whose drawings are in the ZIP and in data/ too.
        self.files["site.json"] = compact({"commit": self.made_of, "files": {name: digest(data) for name, data in sorted(self.files.items()) if not name.startswith("svg/")}})
        return self.files

    def whole(self, licence):
        """Every drawing of the copy, always in the same bytes."""
        listed = [{"name": s["name"], "meaning": s["meaning"], "role": s["role"], "codepoints": ["U+" + c for c in self.codes[s["name"]]],
                   "files": [file_of(s["name"], style, n, True) for style in s["styles"] for n in (16, 20)]} for s in self.symbols]
        about = json.dumps({"source": f"https://github.com/{SDK}", "commit": self.commit, "symbols": listed}, ensure_ascii=False, indent=1) + "\n"
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as made:
            for path, content in [("LICENSE.txt", licence), ("symbols.json", about.encode()), *sorted(self.drawn.items())]:
                entry = zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0))
                entry.compress_type, entry.external_attr, entry.create_system = zipfile.ZIP_DEFLATED, 0o644 << 16, 3
                made.writestr(entry, content)
        return out.getvalue()

    def data(self):
        roles = sorted({s["role"] for s in self.symbols})
        table = []
        for s in self.symbols:
            codes = self.codes[s["name"]]
            table.append([s["name"], s["meaning"], roles.index(s["role"]), sum(1 << STYLES.index(x) for x in s["styles"]), int(s["mirror"]),
                          codes, s["fluent"], ["", "other", "older", "same"].index(self.shown[s["name"]][1]), self.names[s["name"]]])
        self.files["data/build.json"] = compact({"from": source(self.root)})     # tells tools/readme.py what a picture shows
        self.files["data/symbols.json"] = compact({"batch": self.batch, "commit": self.commit, "roles": roles, "symbols": table})
        self.files["data/words.json"] = compact({"batch": self.batch, "words": parse((self.root / "site/words.json").read_bytes(), "words.json")})
        for style in STYLES:
            for size in (16, 20):
                self.files[f"data/{style}-{size}.json"] = compact({"batch": self.batch, "drawings": [self.pictures.get((s["name"], style, size)) for s in self.symbols]})

    def links(self):
        """Every address inside the site has to answer."""
        dead = set()
        for path, content in self.files.items():
            if path.endswith(".html"):
                for link in re.findall(r'(?:href|src|content)="?(?:' + re.escape(HOME) + r')?(/[^"?#> ]*)', content.decode()):
                    if link.lstrip("/") + ("index.html" if link.endswith("/") else "") not in self.files:
                        dead.add(f"{path}: {link}")
        if dead:
            raise Refused("dead links: " + "; ".join(sorted(dead)[:20]))


def write(files, out):
    """Beside its place first; the old site leaves only when the new one is whole."""
    if out.exists() and any(out.iterdir()) and not (out / "data/symbols.json").exists():
        raise Refused(f"{out} holds something else than a built site")
    place = out.with_name(out.name + ".new")
    mark, new = place / ".a-build-of-iodine", place / "site"
    if os.path.lexists(place) and (place.is_symlink() or not place.is_dir() or any(place.iterdir()) and not mark.is_file()):
        raise Refused(f"{place} holds something else than a build that was stopped")
    discard(new)
    try:
        place.mkdir(parents=True, exist_ok=True)
        mark.touch()
        for path, content in files.items():
            (new / path).parent.mkdir(parents=True, exist_ok=True)
            (new / path).write_bytes(content)
        for path, content in files.items():
            if (new / path).read_bytes() != content:
                raise Refused(f"{path}: not what was written")
        if out.exists():
            exchange(new, out)
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            new.rename(out)
    except OSError as error:
        raise Refused(f"the site could not be written: {error}") from None
    finally:
        if mark.is_file():     # the mark goes last, so that a build stopped here is known as one
            discard(new)
            discard(place)


def measured(files, batch, begun):
    """What a build used, for tools/browser/limits.mjs: the most memory is Linux's own count, in KB."""
    import resource     # Windows has none, and needs none to build
    return {"batch": batch, "files": len(files), "bytes": sum(map(len, files.values())), "ms": round((time.monotonic() - begun) * 1000), "memory": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024}


def main():
    begun = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--font", type=Path)
    parser.add_argument("--measure", type=Path, metavar="REPORT", help="write what the build used")
    given = parser.parse_args()
    try:
        fonts = parse(given.font.read_bytes(), str(given.font)) if given.font else font.coverage()
        if given.measure:
            given.measure.unlink(missing_ok=True)       # a build that stops leaves no report of an older one
        site = Site(ROOT, fonts, run("git", "rev-parse", "HEAD", cwd=ROOT).decode().strip())
        files = site.build()
        write(files, given.out.absolute())
        if given.measure:
            beside = given.measure.with_name(given.measure.name + ".new")
            beside.write_bytes(compact(measured(files, site.batch, begun)))
            beside.replace(given.measure)
        print(f"{len(site.symbols)} symbols, {len(files)} files, {sum(map(len, files.values())) >> 20} MB, batch {site.batch}")
    except (Refused, OSError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
