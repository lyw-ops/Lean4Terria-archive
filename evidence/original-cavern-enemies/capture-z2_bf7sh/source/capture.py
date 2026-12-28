"""Run a probe (PROBE.cs, compiled as UndergroundProbe.dll) against an UNMODIFIED physical private copy of desktop Terraria 1.4.5.8.

Fresh run directory per call (never reused), write-jail sandbox, isolated HOME, real save
folders read-denied, installed binaries hashed before and after (safeio.private_run).
No method of Terraria.exe is patched: the copy is byte-identical to the install.
Usage: python3 -I capture.py PROBE.cs [ARGS...]
"""
import json, os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import ROOT, RESOURCES, STEAM, exclusive, private_run, regular, sha

STEAM_GAMES = STEAM / "steamapps/common"
DOTNET = STEAM_GAMES / "tModLoader/dotnet"
RUNTIME = DOTNET / "shared/Microsoft.NETCore.App/8.0.0"
TOOLCHAIN = ROOT.parent / "original-forest-sky"


def capture(run):
    def copy(source, name):
        dest = run / name
        exclusive(dest, regular(source).read_bytes())
        return dest

    for src in sorted((TOOLCHAIN / "runtime").glob("*.dll")):
        if src.name not in ("Probe.dll",):
            copy(src, src.name)
    copy(STEAM_GAMES / "tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll",
         "System.Security.Permissions.dll")
    exe = copy(RESOURCES / "Terraria.exe", "Terraria.exe")
    copy(ROOT.parent / "original-surface-night-spawn/capture-d_knli12/NightProbe.runtimeconfig.json", "UndergroundProbe.runtimeconfig.json")
    (run / "source").mkdir()
    for name in (PROBE, "capture.py", "safeio.py"):
        copy(ROOT / name, "source/" + name)
    profile = run / "desktop.sb"
    blocked = [str(Path.home() / "Library/Application Support/Terraria"), str(Path.home() / "Documents/My Games/Terraria")]
    rules = "\n".join(f"(deny file-read* (subpath {json.dumps(p)}))" for p in blocked)
    exclusive(profile, (f'(version 1)\n(allow default)\n(deny file-write*)\n'
                        f'(allow file-write* (subpath {json.dumps(str(run))}) (literal "/dev/null"))\n{rules}\n').encode())
    home = run / "home"
    home.mkdir()
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(home), "DOTNET_CLI_HOME": str(home),
           "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_EnableDiagnostics": "0",
           "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}

    def invoke(*args, timeout=1800):
        subprocess.run(["/usr/bin/sandbox-exec", "-f", profile, DOTNET / "dotnet", *map(str, args)],
                       cwd=run, env=env, timeout=timeout, check=True, stdin=subprocess.DEVNULL)

    refs = [f"-r:{regular(p)}" for p in sorted(RUNTIME.glob("*.dll"))]
    invoke(regular(TOOLCHAIN / "toolchain/tasks/netcore/bincore/csc.dll"), "-nologo", "-noconfig", "-nostdlib",
           "-optimize+", "-target:exe", f"-out:{run / 'UndergroundProbe.dll'}", f"-r:{run / 'FNA.dll'}", *refs, ROOT / PROBE)
    assert sha(exe) == sha(RESOURCES / "Terraria.exe")
    invoke(run / "UndergroundProbe.dll", run / "native.json", sha(exe), *sys.argv[2:])
    print(run / "native.json")


PROBE = sys.argv[1] if __name__ == "__main__" else None

if __name__ == "__main__":
    with private_run("capture") as (run, _):
        capture(run)
