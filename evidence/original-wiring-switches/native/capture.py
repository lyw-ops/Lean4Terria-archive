"""Patch a private physical copy of desktop Terraria.exe with recording hooks (WiringPatch.cs), compile
WiringProbe.cs and run every scenario of scenarios.json inside a write-jailed sandbox with a private HOME.
The installed Terraria.exe / TerrariaServer.exe / FNA.dll are only read; their sha256 are recorded before
and after in <run>/input-integrity.json. usage: capture.py [scenarios.json]  -> prints the run directory"""
import json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from safeio import RESOURCES, STEAM, exclusive, private_run, regular, sha
import safeio
safeio.ROOT = HERE  # runs and outputs stay under native/
STEAM_GAMES = STEAM / "steamapps/common"
DOTNET = STEAM_GAMES / "tModLoader/dotnet"
RUNTIME = DOTNET / "shared/Microsoft.NETCore.App/8.0.0"
LAKE = HERE.parent.parent
TOOLCHAIN = LAKE / "original-forest-sky"
DESKTOP_SHA = "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0"


def capture(run, scenarios):
    def copy(source, name):
        dest = run / name
        exclusive(dest, regular(source).read_bytes())
        return dest
    for src in sorted((TOOLCHAIN / "runtime").glob("*.dll")):
        if src.name not in ("FNA.dll", "Probe.dll", "Terraria.exe"):
            copy(src, src.name)
    fna = copy(LAKE / "original-forest-guide-grid/1.4.5.8/probe/host/Probe.app/Contents/Resources/FNA.dll", "vanilla-FNA.dll")
    copy(fna, "FNA.dll")  # resolvable by Cecil while patching; replaced by the recording seam below
    cecil = copy(TOOLCHAIN / "compiler/Mono.Cecil.dll", "Mono.Cecil.dll")
    copy(STEAM_GAMES / "tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll", "System.Security.Permissions.dll")
    original = copy(RESOURCES / "Terraria.exe", "vanilla-Terraria.exe")
    assert sha(original) == DESKTOP_SHA, "unexpected desktop binary"
    copy(scenarios, "scenarios.json")
    for name in ("WiringProbe", "WiringPatch"):
        copy(HERE.parent / "tools/Probe.runtimeconfig.json", name + ".runtimeconfig.json")
    compiler = regular(TOOLCHAIN / "toolchain/tasks/netcore/bincore/csc.dll")
    dotnet = regular(DOTNET / "dotnet")
    profile = run / "desktop.sb"
    jail = json.dumps(str(run))
    blocked = [str(Path.home() / "Library/Application Support/Terraria"), str(Path.home() / "Documents/My Games/Terraria")]
    rules = "\n".join(f"(deny file-read* (subpath {json.dumps(p)}))" for p in blocked)
    exclusive(profile, (f'(version 1)\n(allow default)\n(deny file-write*)\n(allow file-write* (subpath {jail}) (literal "/dev/null"))\n{rules}\n').encode())
    home = run / "home"; home.mkdir()
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(home), "DOTNET_CLI_HOME": str(home),
           "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_EnableDiagnostics": "0", "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy",
           # English UI culture: csc never opens its localized satellite resources (one is an evicted iCloud placeholder here)
           "LANG": "en_US.UTF-8", "LC_ALL": "en_US.UTF-8", "DOTNET_CLI_UI_LANGUAGE": "en"}
    log = open(run / "run.log", "w")
    def invoke(*args):
        try:
            r = subprocess.run(["/usr/bin/sandbox-exec", "-f", profile, dotnet, *map(str, args)], cwd=run, env=env, timeout=900,
                               stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        except subprocess.TimeoutExpired:
            log.flush(); sys.exit(f"step timed out after 900 s: {Path(str(args[0])).name}; see {run / 'run.log'}")
        if r.returncode:
            log.flush(); sys.exit(f"step failed ({r.returncode}); see {run / 'run.log'}")
    refs = [f"-r:{regular(p)}" for p in sorted(RUNTIME.glob("*.dll"))]
    for name, dep in (("WiringProbe", fna), ("WiringPatch", cecil)):
        invoke(compiler, "-nologo", "-noconfig", "-nostdlib", "-target:exe", f"-out:{run / (name + '.dll')}", f"-r:{dep}", *refs, HERE / (name + ".cs"))
    invoke(run / "WiringPatch.dll", original, run / "Terraria.exe", run / "WiringProbe.dll", fna, run / "recording-FNA.dll")
    (run / "recording-FNA.dll").replace(run / "FNA.dll")
    invoke(run / "WiringProbe.dll", run / "native.json", sha(original), run / "scenarios.json")
    print(run)


if __name__ == "__main__":
    scen = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "scenarios.json"
    with private_run("capture") as (run, _):
        capture(run, scen)
