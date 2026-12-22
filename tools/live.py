#!/usr/bin/env python3
"""Is the live website the one that was built, and does the family link here?

    python3 tools/live.py <built folder> [--wait <seconds>]   every file, byte for byte
    python3 tools/live.py --family                            the website and README of each member
"""
import http.client
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

from readme import HERE, HOME, ROOT, family
from sync import Refused

MOST, LONGEST = 5_000_000, 20
lines = threading.local()


def fetch(host, path, most, secure=True):
    """One answer over a connection that is kept: (status, headers, body)."""
    for again in (False, True):
        try:
            if getattr(lines, "host", None) != host:
                lines.line, lines.host = (http.client.HTTPSConnection if secure else http.client.HTTPConnection)(host, timeout=LONGEST), host
            lines.line.request("GET", path, headers={"User-Agent": "iodine-live", "Accept-Encoding": "identity"})
            reply = lines.line.getresponse()
            body = reply.read(most + 1)
            if len(body) > most or not reply.isclosed():
                lines.line.close()
            return reply.status, reply.headers, body
        except (OSError, http.client.HTTPException, socket.timeout):
            lines.line.close()
            lines.host = None
            if again:
                raise


def differing(folder, home=HOME):
    """{file: what is wrong} for all files of the build."""
    host, secure = urlsplit(home).netloc, home.startswith("https:")

    def look(path):
        name, want = path.relative_to(folder).as_posix(), path.read_bytes()
        # An address nobody has is answered with 404.html.
        at, right = ("/no-such-page-here", 404) if name == "404.html" else ("/" + quote(name.removesuffix("index.html") if name.endswith("/index.html") or name == "index.html" else name), 200)
        try:
            status, _, body = fetch(host, at, len(want), secure)
        except (OSError, http.client.HTTPException) as e:
            return name, f"no answer ({type(e).__name__})"
        if status != right:
            return name, "missing" if status == 404 else f"status {status}"
        if body != want:
            return name, "cut off" if want.startswith(body) else "changed"
        return name, None

    files = sorted(p for p in folder.rglob("*") if p.is_file())
    if not files:
        raise Refused(f"{folder}: no built website")
    with ThreadPoolExecutor(32) as pool:
        return {name: wrong for name, wrong in pool.map(look, files) if wrong}


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a" and dict(attrs).get("href"):
            self.found.add(dict(attrs)["href"].strip())


def ours(address):
    """A link to the website or to the repository, not a word that looks like one."""
    to = urlsplit(address)
    return to.scheme == "https" and (to.netloc.lower() == urlsplit(HOME).netloc or to.netloc.lower() == "github.com" and to.path.rstrip("/").lower() == f"/{HERE}".lower())


class SameHost(urllib.request.HTTPRedirectHandler):
    max_redirections = 3

    def redirect_request(self, req, fp, code, msg, headers, new):
        to = urlsplit(urljoin(req.full_url, new))
        if to.scheme != "https" or to.netloc != urlsplit(req.full_url).netloc:
            raise urllib.error.URLError(f"leads to {to.scheme}://{to.netloc}")
        return super().redirect_request(req, fp, code, msg, headers, new)


def read(address):
    """A foreign text, not longer and not later than it may be."""
    end = time.monotonic() + LONGEST
    with urllib.request.build_opener(SameHost).open(urllib.request.Request(address, headers={"User-Agent": "iodine-live"}), timeout=LONGEST) as reply:
        body = b""
        while part := reply.read1(65536):
            body += part
            if len(body) > MOST or time.monotonic() > end:
                raise OSError("too long an answer")
        if reply.length:
            raise OSError("the answer is cut off")
    return body.decode("utf-8", "replace")


def links(text, page):
    """The addresses a text links to; a README has links in Markdown too."""
    found = Links()
    found.feed(text)
    if not page:
        shown = re.sub(r"<!--.*?-->|^(```|~~~).*?^\1", "", text, flags=re.S | re.M)
        found.found |= set(re.findall(r"\]\(\s*<?([^\s)>]+)", shown))
    return found.found


def backlinks(members, read=read):
    """[(member, 'website' or 'README', 'links here', 'no link' or why it could not be read)]"""
    def look(one):
        member, what, address = one
        try:
            return member, what, "links here" if any(map(ours, links(read(address), what == "website"))) else "no link"
        except (OSError, http.client.HTTPException) as e:
            return member, what, f"not read: {e}"
    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(look, [(m["name"], what, address) for m in members for what, address in
                                    (("website", m["address"]), ("README", f"https://raw.githubusercontent.com/{m['repository']}/HEAD/README.md"))]))


def main(words):
    try:
        if words == ["--family"]:
            found = backlinks(family(ROOT))
            print("\n".join(f"{name}, {what}: {said}" for name, what, said in found))
            return 0 if all(said == "links here" for _, _, said in found) else 1
        if len(words) not in (1, 3) or words[0].startswith("-") or len(words) == 3 and (words[1] != "--wait" or not words[2].isdigit()):
            print(__doc__.strip(), file=sys.stderr)
            return 2
        folder, end = Path(words[0]), time.monotonic() + int(words[2] if len(words) == 3 else 0)
        while (wrong := differing(folder)) and time.monotonic() < end:
            print(f"{len(wrong)} files are not there yet", flush=True)
            time.sleep(15)
        status, headers, _ = fetch(urlsplit(HOME).netloc, "/", 0, secure=False)
        if status != 301 or headers["Location"] != HOME:
            wrong["http"] = f"does not lead to {HOME}"
        print("\n".join(f"{name}: {what}" for name, what in list(wrong.items())[:50]) or f"live: {sum(p.is_file() for p in folder.rglob('*'))} files, byte for byte")
        return 1 if wrong else 0
    except (Refused, OSError, http.client.HTTPException) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
