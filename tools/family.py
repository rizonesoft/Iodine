#!/usr/bin/env python3
"""What the list of the family in Impossible SDK says of this repository, in the words of the SDK's own tool.

    python3 tools/family.py [<list>]     every row of Iodine; <list> is a site/family.json that is not published yet

The SDK keeps site/family.json, what each repository takes from another, and tools/family_sync.py, which compares it.
Both are taken from its newest commit and run in a process of their own, without any token.
The website is not looked at from here: thousands of questions, and GitHub Pages answers nobody at this address.
It is held on GitHub alone, by the SDK some hundreds of files at a time and by tools/live.py every file against the build.
"""
import contextlib
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from sync import SDK, Refused, Unreached, parse

ME = "Iodine"
WORDS = ("in step", "behind", "changed", "missing", "gone", "unreachable", "not looked at")      # all but the last are of family_sync.py
MOST, PATIENCE = 1 << 20, 600       # bytes of the answer, seconds for all of it
MEMBER = ("name", "short", "kind", "site", "repository")
ASK = """
import json, pathlib, sys
from concurrent.futures import ThreadPoolExecutor
sdk, cache, me, own = sys.argv[1:]
sys.path.insert(0, sdk + "/tools")
import family_sync
kin = family_sync.Family(family_sync.load(own or pathlib.Path(sdk) / "site/family.json"), beside=None, cache=cache)
rows = [row for row in kin.data["rows"] if row["consumer"] == me]
kin.open({name for row in rows for name in (row["owner"], me)})
with ThreadPoolExecutor(4) as pool:
    said = [[row, *answer] for row, answer in zip(rows, pool.map(lambda row: ("not looked at", "") if row["kind"] == "live" else kin.judge(row), rows))]
print(json.dumps({"rows": said, "members": kin.data["members"]}))
"""


def bare(environment):
    """What a foreign program may know of this one: where the programs are, and nothing that opens a door."""
    return {k: v for k, v in environment.items() if k in ("PATH", "LANG", "LC_ALL", "SSL_CERT_FILE", "SSL_CERT_DIR")}


@contextlib.contextmanager
def told_to_end():
    """Somebody who ends this program ends it by the way that cleans up: the default leaves at once, and leaves all behind."""
    def leave(number, _):
        raise SystemExit(128 + number)
    before = {number: signal.signal(number, leave) for number in (signal.SIGTERM, signal.SIGHUP)}
    try:
        yield
    finally:
        for number, old in before.items():
            signal.signal(number, old)


def finished(command, home, patience):
    """What a command prints. Whatever ends it ends everything it started, and all it writes stands in home."""
    with open(home / "said", "w+b") as out, open(home / "wrong", "w+b") as errors:
        try:
            going = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=out, stderr=errors, env={**bare(os.environ), "HOME": str(home), "TMPDIR": str(home), "GIT_TERMINAL_PROMPT": "0"}, cwd=home, start_new_session=True)
        except OSError as error:
            raise Unreached(f"{command[0]}: {error}") from None
        try:
            code = going.wait(patience)
        except subprocess.TimeoutExpired:
            raise Unreached(f"the list of the family: no answer within {patience} seconds") from None
        finally:
            try:
                os.killpg(going.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            going.wait()
        if code:
            errors.seek(max(0, errors.seek(0, 2) - 600))
            raise Unreached(f"the list of the family: {' '.join(errors.read().decode(errors='replace').split()) or f'ended with {code}'}")
        if out.seek(0, 2) > MOST:
            raise Unreached("the list of the family: its answer is too long")
        out.seek(0)
        return out.read()


def shaped(said):
    """The answer, when it is one: anything else is no word about a row."""
    text = lambda *values: all(isinstance(v, str) for v in values)
    try:
        rows, members = said["rows"], said["members"]
        good = isinstance(rows, list) and isinstance(members, list) and members and all(
            len(one) == 3 and text(*one[1:]) and one[1] in WORDS and (one[1] == WORDS[-1]) == (one[0]["kind"] == "live") and one[0]["consumer"] == ME and text(*(one[0][k] for k in ("kind", "owner", "to")), one[0]["from"] if "from" in one[0] or one[0]["kind"] in ("copy", "made", "pin") else "") for one in rows) and all(
            text(m["name"], m["short"], m["kind"]) and all(m[k] is None or text(m[k]) for k in ("site", "repository")) for m in members)
    except (KeyError, TypeError):
        good = False
    if not good:
        raise Unreached("the list of the family: an answer of another shape")
    return rows, members


def ask(url=f"https://github.com/{SDK}.git", own=None, patience=PATIENCE):
    """([[row, word, more]], members) of the newest list, or of one in a file."""
    try:
        with told_to_end(), tempfile.TemporaryDirectory(prefix="family-", ignore_cleanup_errors=True) as place:
            place = Path(place)
            sdk = place / "sdk"
            finished(["git", "clone", "--quiet", "--depth", "1", "--filter=blob:none", "--sparse", "--branch", "main", url, str(sdk)], place, patience)
            finished(["git", "-C", str(sdk), "sparse-checkout", "set", "tools", "site"], place, patience)
            answer = finished([sys.executable, "-I", "-B", "-c", ASK, str(sdk), str(place / "cache"), ME, str(own.absolute()) if own else ""], place, patience)
        return shaped(parse(answer, "the list of the family"))
    except Unreached:
        raise
    except (Refused, OSError) as error:         # no room for the folder, or no JSON
        raise Unreached(f"the list of the family: {error}") from None


def main(words):
    if len(words) > 1 or words and words[0].startswith("-"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        rows, _ = ask(own=Path(words[0]) if words else None)
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    for row, word, more in rows:
        print(re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", f"{word:14}{row['kind']:5} {row['to']}  from {row['owner']}{f'  ({more})' if more else ''}"))
    return 0 if rows and all(word in ("in step", "not looked at") for _, word, _ in rows) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
