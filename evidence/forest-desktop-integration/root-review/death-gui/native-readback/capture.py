"""Compile EquipProbe.cs and run it against a physical private copy of the desktop Terraria.exe
inside a write-jailed sandbox with a private HOME. The installed files are only read; their hashes
are recorded before and after in input-integrity.json. No IL patch: the game assembly is the
unmodified copy.  usage: capture.py MODE [extra args passed to the probe]
"""
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import ROOT, RESOURCES, STEAM, exclusive, private_run, regular, sha

STEAM_GAMES = STEAM / "steamapps/common"
DOTNET = STEAM_GAMES / "tModLoader/dotnet"
RUNTIME = DOTNET / "shared/Microsoft.NETCore.App/8.0.0"
TOOLCHAIN = Path('~/Documents/ChatGPT/Lean4Terria/.lake/original-forest-sky')


def capture(run, mode, extra):
    def copy(source, name):
        dest = run / name
        exclusive(dest, regular(source).read_bytes())
        return dest

    for src in sorted((TOOLCHAIN / "runtime").glob("*.dll")):
        if src.name not in ("FNA.dll", "Probe.dll"):
            copy(src, src.name)
    fna = copy(Path('~/Documents/ChatGPT/Lean4Terria/.lake/original-forest-guide-grid/1.4.5.8/probe/host/Probe.app/Contents/Resources/FNA.dll'), "FNA.dll")
    copy(STEAM_GAMES / "tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll",
         "System.Security.Permissions.dll")
    original = copy(RESOURCES / "Terraria.exe", "Terraria.exe")
    assert sha(original) == "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0"
    copy(TOOLCHAIN / "runtime/Probe.runtimeconfig.json", "EquipProbe.runtimeconfig.json")
    compiler = regular(TOOLCHAIN / "toolchain/tasks/netcore/bincore/csc.dll")
    dotnet = regular(DOTNET / "dotnet")
    profile = run / "desktop.sb"
    jail = json.dumps(str(run))
    blocked = [str(Path.home() / "Library/Application Support/Terraria"), str(Path.home() / "Documents/My Games/Terraria")]
    blocked_rules = "\n".join(f"(deny file-read* (subpath {json.dumps(path)}))" for path in blocked)
    exclusive(profile, (f'(version 1)\n(allow default)\n(deny file-write*)\n'
                        f'(allow file-write* (subpath {jail}) (literal "/dev/null"))\n{blocked_rules}\n').encode())
    private_home = run / "home"
    private_home.mkdir()
    env = {"PATH": "/usr/bin:/bin", "HOME": str(private_home), "TMPDIR": str(private_home),
           "DOTNET_CLI_HOME": str(private_home), "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_EnableDiagnostics": "0",
           "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}

    def invoke(*args):
        subprocess.run(["/usr/bin/sandbox-exec", "-f", profile, dotnet, *map(str, args)],
                       cwd=run, env=env, timeout=900, check=True, stdin=subprocess.DEVNULL)

    refs = [f"-r:{regular(path)}" for path in sorted(RUNTIME.glob("*.dll"))]
    invoke(compiler, "-nologo", "-noconfig", "-nostdlib", "-target:exe", f"-out:{run / 'EquipProbe.dll'}",
           f"-r:{fna}", *refs, ROOT / "EquipProbe.cs")
    for name in extra:                       # declared input files (for example Lean-written plaintexts)
        copy(ROOT / name, Path(name).name)
    invoke(run / "EquipProbe.dll", run / "native.json", sha(original), mode, *[Path(n).name for n in extra])
    print(run / "native.json")


if __name__ == "__main__":
    mode = sys.argv[1]
    with private_run(mode) as (run, _):
        capture(run, mode, sys.argv[2:])
