#!/usr/bin/env python3
"""Is the live website the one that was built, and does the family link here?

    python3 tools/live.py <built folder> [--gone <files.json>] [--wait <seconds>]
                                                              every file, byte for byte; what an earlier list had
                                                              and this build has not is no longer there
    python3 tools/live.py --family                            the website and README of each member
"""
import argparse
import http.client
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlsplit

from readme import HERE, HOME, ROOT, family
from sync import Refused, parse

MOST, LONGEST = 5_000_000, 20
PACE, REST = 40, 60      # files a second, and how long to wait when GitHub says it was too many
TOO_MANY, LATE = "not read: too many requests", "not read: the time was over"
lines, opened = threading.local(), []


def fetch(host, path, most, secure=True):
    """One answer over a connection that is kept: (status, headers, body)."""
    for again in (False, True):
        try:
            if getattr(lines, "host", None) != host:
                lines.line, lines.host = (http.client.HTTPSConnection if secure else http.client.HTTPConnection)(host, timeout=LONGEST), host
                opened.append(lines.line)
            lines.line.request("GET", path, headers={"User-Agent": "iodine-live", "Accept-Encoding": "identity"})
            reply = lines.line.getresponse()
            body = reply.read(most + 1)
            if len(body) <= most and reply.length:
                raise http.client.IncompleteRead(body, reply.length)
            if not reply.isclosed():
                lines.line.close()
            return reply.status, reply.headers, body
        except (OSError, http.client.HTTPException):
            lines.line.close()
            lines.host = None
            if again:
                raise


def differing(folder, home=HOME, only=None, gone=(), end=float("inf")):
    """{file: what is wrong} for the files of the build and those that are gone, or for those in `only`. After `end` nothing more is asked."""
    host, secure = urlsplit(home).netloc, home.startswith("https:")
    turn, full = threading.Lock(), threading.Event()

    def look(path):
        name = path.relative_to(folder).as_posix()
        at, right = ("/no-such-page-here", 404) if name == "404.html" else ("/" + quote(name.removesuffix("index.html") if name.endswith("/index.html") or name == "index.html" else name), 200)
        with turn:                  # one after another through the gate, however many wait for an answer
            if full.is_set():
                return name, TOO_MANY
            if time.monotonic() >= end:
                return name, LATE
            time.sleep(1 / PACE)
        # An address nobody has is answered with 404.html.
        want = (path if path.is_file() else folder / "404.html").read_bytes()
        try:
            status, _, body = fetch(host, at, len(want), secure)
        except http.client.IncompleteRead:
            return name, "cut off"
        except (OSError, http.client.HTTPException) as e:
            return name, f"no answer ({type(e).__name__})"
        if status == 429:
            full.set()              # nobody asks on: that would only keep the door shut
            return name, TOO_MANY
        if not path.is_file():
            return name, None if status == 404 else "still there"
        if status != right:
            return name, "missing" if status == 404 else f"status {status}"
        if body != want:
            return name, "cut off" if want.startswith(body) else "changed"
        return name, None

    if only is not None:
        files = [folder / n for n in sorted(only)]
    else:
        files = sorted(p for p in folder.rglob("*") if p.is_file())
        if not files:
            raise Refused(f"{folder}: no built website")
        files += [folder / n for n in gone if not (folder / n).is_file()]
    try:
        with ThreadPoolExecutor(32) as pool:
            return {name: wrong for name, wrong in pool.map(look, files) if wrong}
    finally:
        while opened:
            opened.pop().close()


def settled(folder, home=HOME, gone=(), wait=0, again=lambda wrong: bool(wrong), say=print, most=float("inf")):
    """What is wrong when nothing more comes right, or the time is over: `wait` for another look, `most` for all of it. What was right is not asked for again."""
    end, last = time.monotonic() + wait, time.monotonic() + most
    wrong = differing(folder, home, gone=gone, end=last)
    while again(wrong) and time.monotonic() + (pause := REST if TOO_MANY in wrong.values() else 15) < end:
        say(f"{len(wrong)} files are not there yet")
        time.sleep(pause)
        wrong = differing(folder, home, set(wrong), gone, last)
    return wrong


class Links(HTMLParser):
    """The links the HTML of a page offers a reader. One counts only when every element around it is ORDINARY or of a kind of
    its own (its name has a hyphen) and nothing says that it is hidden: what is not known here holds no link, and neither does a
    style of its own that decides whether it is seen. A style sheet and a script are not read."""
    ORDINARY = set("html head body header nav main section article aside footer search div p a ul ol li dl dt dd table caption thead tbody tfoot tr td th span strong b em i u s small "
                   "sup sub mark code pre q cite abbr time address center figure figcaption blockquote bdi bdo dfn var samp kbd ins del data ruby rt rp menu output h1 h2 h3 h4 h5 h6 hgroup details summary form fieldset label".split())
    DRAWING = ("svg", "math")
    TABLE = ("table", "caption", "thead", "tbody", "tfoot", "tr", "td", "th")
    WALLS = ("object", "select", "marquee", "table", "caption", "td", "th")
    EMPTY = set("area base br col embed hr img input link meta source track wbr".split())

    def __init__(self):
        super().__init__()
        self.found, self.around = set(), []         # around: (element, does it let a link through)

    def handle_starttag(self, tag, attrs):
        if tag in self.EMPTY:
            return
        attrs = dict(attrs)
        hidden = {"hidden", "inert", "popover"} & set(attrs) or re.search(r"display|visibility|opacity|[\\]|/[*]", attrs.get("style") or "", re.I)
        self.around.append((tag, not hidden and (tag in self.ORDINARY or "-" in tag or tag == "dialog" and "open" in attrs)))
        if tag == "a" and attrs.get("href") and all(open for _, open in self.around):
            self.found.add(attrs["href"].strip())

    def handle_startendtag(self, tag, attrs):
        """HTML ignores the slash of <template/>, the element is open; a drawing knows it."""
        if tag not in self.DRAWING and not any(name in self.DRAWING for name, _ in self.around):
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        for at in range(len(self.around) - 1, -1, -1):
            name, _ = self.around[at]
            if name == tag:
                del self.around[at:]
                return
            if name == "template" or name in self.WALLS and tag not in self.TABLE:       # nothing in it ends what is around it
                return


def ours(address):
    """A link to the website or to the repository, not a word that looks like one."""
    try:
        to = urlsplit(address)
    except ValueError:
        return False
    return to.scheme == "https" and (to.netloc.lower() == urlsplit(HOME).netloc or to.netloc.lower() == "github.com" and to.path.rstrip("/").lower() == f"/{HERE}".lower())


def bounded(end, most, *command):
    """What a command answers, kept in memory: at most `most` bytes, and not after `end`. Returns (answer, what it says besides)."""
    left = end - time.monotonic()
    if left <= 0:
        raise OSError("timed out")
    with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as asked:
        late = threading.Timer(left, asked.kill)
        late.start()
        try:
            body = asked.stdout.read(most + 1)
            if len(body) > most:
                asked.kill()
                raise OSError(f"more than the maximum of {MOST} bytes in all")
            said = asked.stderr.read(MOST).decode("utf-8", "replace")
            asked.wait()
        finally:
            late.cancel()
    if asked.returncode:
        raise OSError("timed out" if time.monotonic() >= end else said.strip()[:200] or f"{command[0]} {asked.returncode}")
    return body, said


def read(address, proto="https"):
    """A foreign page. The time holds for all of it, and so does the size: headers, redirects and their bodies included."""
    end, left, home = time.monotonic() + LONGEST, MOST, urlsplit(address).netloc
    for _ in range(4):
        body, said = bounded(end, left, "curl", "--silent", "--show-error", "--proto", f"={proto}", "--user-agent", "iodine-live",
                             "--include", "--write-out", "%{stderr}%{http_code} %{size_header} %{redirect_url}", "--", address)
        status, head, new = said.split(" ", 2)
        left, body = left - len(body), body[int(head):]             # --include: the head is read and counted with the body
        if status == "200":
            return body.decode("utf-8", "replace")
        if status not in ("301", "302", "303", "307", "308"):
            raise OSError(f"status {status}")
        if urlsplit(new).netloc != home:
            raise OSError(f"leads to {new[:100]}")
        address = new
    raise OSError("leads on and on")


def rendered(repository):
    """The README as GitHub shows it: what is a link there is a link."""
    return bounded(time.monotonic() + LONGEST, MOST, "gh", "api", "-H", "Accept: application/vnd.github.html", f"repos/{repository}/readme")[0].decode("utf-8", "replace")


def links(text):
    found = Links()
    found.feed(text)
    return found.found


def backlinks(members, read=read, rendered=rendered):
    """[(member, 'website' or 'README', 'links here', 'no link' or why it could not be read)]"""
    def look(one):
        member, what, ask, where = one
        try:
            return member, what, "links here" if any(map(ours, links(ask(where)))) else "no link"
        except (Refused, OSError, subprocess.TimeoutExpired) as e:
            return member, what, f"not read: {e}"
    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(look, [one for m in members for one in ((m["name"], "website", read, m["address"]), (m["name"], "README", rendered, m["repository"]))]))


def main(words):
    try:
        if words == ["--family"]:
            found = backlinks(family(ROOT))
            print("\n".join(f"{name}, {what}: {said}" for name, what, said in found))
            return 0 if all(said == "links here" for _, _, said in found) else 1
        parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
        parser.add_argument("folder", type=Path)
        parser.add_argument("--gone", type=Path)
        parser.add_argument("--wait", type=int, default=0)
        given = parser.parse_args(words)
        folder = given.folder
        gone = parse(given.gone.read_bytes(), str(given.gone)) if given.gone else []
        if not isinstance(gone, list) or not all(isinstance(n, str) and re.fullmatch(r"[\w./-]+", n) and ".." not in n for n in gone):
            raise Refused(f"{given.gone} is no list of files")
        wrong = settled(folder, gone=gone, wait=given.wait, say=lambda text: print(text, flush=True))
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
