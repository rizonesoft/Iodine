#!/usr/bin/env python3
"""The six desktop shortcuts of this project, on the operator's Windows machine, from WSL.

    python3 tools/shortcuts.py            write them again with the icon in identity/, then check
    python3 tools/shortcuts.py --check    is each there, once, and does it show the present icon?

The kit's own scripts write them. They are never started from here.
"""
import base64
import json
import os
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

from sync import Refused, digest, run

ROOT = Path(__file__).resolve().parent.parent
TITLE = json.loads((ROOT / ".conclave/launchers.json").read_text())["title"]
RUNNER = f"{TITLE} Codex runner"
# Each shortcut with the way its icon is made of the project's.
LINKS = {f"{TITLE} (Claude)": ("overlay", "claude"), f"{TITLE} Claude campaign": ("badge", "claude"), f"{TITLE} Gemini campaign": ("badge", "agy"),
         f"{TITLE} - Watch run": ("badge", "watch"), f"{TITLE} - Stop run": ("badge", "stop"), RUNNER: ("frames", "codex")}
READ = """$w = New-Object -ComObject WScript.Shell
$d = [Environment]::GetFolderPath('Desktop')
$all = foreach ($f in $d, (Join-Path $d 'Impossible Runners')) { if (Test-Path $f) { Get-ChildItem $f -Filter '*.lnk' | Where-Object { $_.Name.StartsWith($env:TITLE) } | ForEach-Object {
  $i = ($w.CreateShortcut($_.FullName).IconLocation -split ',')[0]
  @{ name = $_.BaseName; folder = $f; icon = $i; data = if ($i -and (Test-Path $i)) { [Convert]::ToBase64String([IO.File]::ReadAllBytes($i)) } else { '' } } } } }
ConvertTo-Json @{ desktop = $d; links = @($all) } -Depth 4"""


def powershell(command, **env):
    # Started from WSL it lacks what the operator's own PATH adds, Python among them.
    path = "$env:Path = ('Machine', 'User' | ForEach-Object { [Environment]::GetEnvironmentVariable('Path', $_) }) -join ';'; "
    done = subprocess.run(["pwsh.exe", "-NoProfile", "-Command", path + command], capture_output=True, text=True, timeout=300, cwd="/mnt/c",
                          env={**os.environ, **env, "WSLENV": ":".join(env)})
    if done.returncode:
        raise Refused(f"pwsh {command[:80]}: {(done.stderr + done.stdout).strip()[-600:]}")
    return done.stdout


def picture(icon):
    """The digest of what an icon shows: Windows and Linux pack the same pixels differently."""
    seen = b""
    try:
        for n in range(struct.unpack_from("<HHH", icon)[2]):
            size, at = struct.unpack_from("<II", icon, 6 + 16 * n + 8)
            frame, place, data = icon[at:at + size], 8, b""
            while place < len(frame):
                length, kind = struct.unpack_from(">I4s", frame, place)
                part = frame[place + 8:place + 8 + length]
                if kind == b"IHDR":
                    seen += part
                elif kind == b"IDAT":
                    data += part
                place += length + 12
            seen += zlib.decompress(data)
    except (struct.error, zlib.error):
        return "no icon"
    return digest(seen)


def wanted():
    """{shortcut: the picture it should show}."""
    made, draw = {}, lambda *a: run(sys.executable, str(ROOT / "scripts/campaign-icon.py"), *map(str, a))
    icon = ROOT / "identity"
    with tempfile.TemporaryDirectory() as place:
        out, base = Path(place) / "out.ico", Path(place) / "base.ico"
        draw("frames", icon / "icon-256.png", icon / "icon-64.png", base)
        for name, (how, mark) in LINKS.items():
            draw("badge" if how == "frames" else how, base if how == "frames" else icon / "icon.ico", mark, out)
            made[name] = picture(out.read_bytes())
    return made


def wrong(there, want):
    """What is not right, in words, one line each."""
    said = []
    for name, shown in want.items():
        mine = [l for l in there["links"] if l["name"] == name]
        if not any(l["folder"] == there["desktop"] for l in mine):
            said.append(f"{name}: not on the desktop")
        if len(mine) > 1:
            said.append(f"{name}: there {len(mine)} times")
        said += [f"{name}: shows another icon ({l['icon'] or 'none'})" for l in mine if picture(base64.b64decode(l["data"])) != shown]
    return said + [f"{l['name']}: a shortcut this project does not write" for l in there["links"] if l["name"] not in want]


def read():
    return json.loads(powershell(READ, TITLE=TITLE))


def write():
    desktop = read()["desktop"]
    scripts = f"\\\\wsl.localhost\\{os.environ['WSL_DISTRO_NAME']}" + str(ROOT / "scripts").replace("/", "\\")
    known = {"HERE": scripts, "DESK": desktop, "DISTRO": os.environ["WSL_DISTRO_NAME"],
             "ICON": scripts.removesuffix("scripts") + "identity\\icon.ico"}
    powershell("& \"$env:HERE\\unattended-shortcut.ps1\" -Distro $env:DISTRO -Icon $env:ICON -ShortcutDir $env:DESK; exit $LASTEXITCODE", **known)
    powershell("& \"$env:HERE\\project-shortcuts.ps1\" -ShortcutDir $env:DESK; exit $LASTEXITCODE", **known)
    run("bash", str(ROOT / "scripts/codex-runner.sh"), "install", cwd=ROOT)
    # It writes into the folder for runners where there is one; the operator wants this one on the desktop.
    powershell("$d = [Environment]::GetFolderPath('Desktop'); $f = Join-Path $d \"Impossible Runners\\$env:NAME.lnk\"; "
               "if (Test-Path $f) { Move-Item $f (Join-Path $d \"$env:NAME.lnk\") -Force }; ie4uinit.exe -show", NAME=RUNNER)


def main():
    if sys.argv[1:] not in ([], ["--check"]):
        print(__doc__)
        return 2
    if not sys.argv[1:]:
        write()
    said = wrong(read(), wanted())
    print("\n".join(said) or f"{len(LINKS)} shortcuts stand on the desktop, each with the present icon")
    return 1 if said else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Refused, OSError, KeyError, subprocess.TimeoutExpired) as error:
        print(f"refused: {error!r}", file=sys.stderr)
        sys.exit(2)
