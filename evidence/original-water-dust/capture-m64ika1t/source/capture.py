"""Run WaterDustProbe against a physical private copy of desktop Terraria 1.4.5.8.

Every run gets a fresh directory below this fixture (never reused), a write-jail
sandbox (writes only inside the run directory), an isolated HOME, read-denied
real save folders, and before/after SHA256 of the installed binaries.
Usage: python3 -I capture.py MODE   (MODE: meta | all | <scenario-filter>)"""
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
TOOLCHAIN = ROOT.parent / "original-forest-sky"


def capture(run, mode):
    def copy(source, name):
        dest = run / name
        exclusive(dest, regular(source).read_bytes())
        return dest

    for src in sorted((TOOLCHAIN / "runtime").glob("*.dll")):
        if src.name not in ("FNA.dll", "Probe.dll"):
            copy(src, src.name)
    # Recording-only FNA build already used by guide-grid / snow-ice: keeps the native
    # SpriteInfo records while suppressing GPU flush/scissor calls.
    fna = copy(ROOT.parent / "original-forest-guide-grid/1.4.5.8/probe/host/Probe.app/Contents/Resources/FNA.dll", "FNA.dll")
    cecil = copy(TOOLCHAIN / "compiler/Mono.Cecil.dll", "Mono.Cecil.dll")
    copy(STEAM_GAMES / "tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll",
         "System.Security.Permissions.dll")
    original = copy(RESOURCES / "Terraria.exe", "vanilla-Terraria.exe")
    patched = run / "Terraria.exe"
    native = run / "native.json"
    for name in ("WaterDustProbe", "WaterDustPatch"):
        copy(TOOLCHAIN / "runtime/Probe.runtimeconfig.json", name + ".runtimeconfig.json")
    source = run / "source"
    source.mkdir()
    for name in ("WaterDustProbe.cs", "WaterDustPatch.cs", "capture.py", "safeio.py"):
        copy(ROOT / name, "source/" + name)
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

    def invoke(*args, timeout=900):
        subprocess.run(["/usr/bin/sandbox-exec", "-f", profile, dotnet, *map(str, args)],
                       cwd=run, env=env, timeout=timeout, check=True, stdin=subprocess.DEVNULL)

    refs = [f"-r:{regular(path)}" for path in sorted(RUNTIME.glob("*.dll"))]
    for name, dependency in (("WaterDustProbe", fna), ("WaterDustPatch", cecil)):
        invoke(compiler, "-nologo", "-noconfig", "-nostdlib", "-optimize+", "-target:exe",
               f"-out:{run / (name + '.dll')}", f"-r:{dependency}", *refs, ROOT / (name + ".cs"))
    invoke(run / "WaterDustPatch.dll", original, patched, fna, run / "gpu-state-FNA.dll", run / "WaterDustProbe.dll", run / "il")
    (run / "gpu-state-FNA.dll").replace(fna)
    invoke(run / "WaterDustProbe.dll", native, sha(original), mode, timeout=3600)
    print(native)


if __name__ == "__main__":
    with private_run("capture") as (run, _):
        capture(run, sys.argv[1] if len(sys.argv) > 1 else "all")
