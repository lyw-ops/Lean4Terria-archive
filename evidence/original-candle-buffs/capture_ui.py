"""Run native DoDraw CIL slices and full ItemSlot.RightClick in a private desktop copy."""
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


def capture(run):
    def copy(source, name):
        dest = run / name
        exclusive(dest, regular(source).read_bytes())
        return dest

    for src in sorted((TOOLCHAIN / "runtime").glob("*.dll")):
        if src.name not in ("FNA.dll", "Probe.dll"):
            copy(src, src.name)
    copy(ROOT / "assets.json", "assets.json")
    fna = copy(RESOURCES / "FNA.dll", "FNA.dll")
    cecil = copy(TOOLCHAIN / "compiler/Mono.Cecil.dll", "Mono.Cecil.dll")
    copy(STEAM_GAMES / "tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll",
         "System.Security.Permissions.dll")
    original = copy(RESOURCES / "Terraria.exe", "vanilla-Terraria.exe")
    patched = run / "Terraria.exe"
    native = run / "native.json"
    for name in ("BuffProbe", "BuffPatch"):
        copy(TOOLCHAIN / "runtime/Probe.runtimeconfig.json", name + ".runtimeconfig.json")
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
                       cwd=run, env=env, timeout=240, check=True, stdin=subprocess.DEVNULL)

    refs = [f"-r:{regular(path)}" for path in sorted(RUNTIME.glob("*.dll"))]
    for name, dependency in (("BuffProbe", fna), ("BuffPatch", cecil)):
        invoke(compiler, "-nologo", "-noconfig", "-nostdlib", "-target:exe",
               f"-out:{run / (name + '.dll')}", f"-r:{dependency}", f"-r:{run / 'ReLogic.dll'}", *refs, ROOT / (name + ".cs"))
    invoke(run / "BuffPatch.dll", original, patched, run / "BuffProbe.dll")
    invoke(run / "BuffProbe.dll", native, sha(original), *sys.argv[1:])
    print(native)


if __name__ == "__main__":
    with private_run("buffs") as (run, _):
        capture(run)
