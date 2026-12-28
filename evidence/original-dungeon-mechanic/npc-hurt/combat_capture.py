"""Run the original desktop combat methods in a sandboxed private copy."""
import argparse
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
TOOLCHAIN = ROOT.parent.parent / "original-forest-sky"


def capture(run, mode):
    def copy(source, name):
        dest = run / name
        exclusive(dest, regular(source).read_bytes())
        return dest

    for src in sorted((TOOLCHAIN / "runtime").glob("*.dll")):
        if src.name not in ("FNA.dll", "Probe.dll"):
            copy(src, src.name)
    fna = copy(RESOURCES / "FNA.dll", "FNA.dll")
    copy(ROOT / "tex_sizes.json", "tex_sizes.json")
    cecil = copy(TOOLCHAIN / "compiler/Mono.Cecil.dll", "Mono.Cecil.dll")
    copy(STEAM_GAMES / "tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll",
         "System.Security.Permissions.dll")
    original = copy(RESOURCES / "Terraria.exe", "vanilla-Terraria.exe")
    patched = run / "Terraria.exe"
    native = run / "native.json"
    for name in ("CombatProbe", "CombatPatch"):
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
    for name, source, dependency in (("CombatProbe", "HurtProbe", fna), ("CombatPatch", "CombatPatch", cecil)):
        invoke(compiler, "-nologo", "-noconfig", "-nostdlib", "-target:exe",
               f"-out:{run / (name + '.dll')}", f"-r:{dependency}", *refs, ROOT / (source + ".cs"))
    invoke(run / "CombatPatch.dll", run, original, run / "CombatProbe.dll", patched)
    invoke(run / "CombatProbe.dll", native, sha(original), mode)
    print(native)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("hurt", "edges", "town", "prefix"))
    args = parser.parse_args()
    with private_run("combat-" + args.mode) as (run, _):
        capture(run, args.mode)
