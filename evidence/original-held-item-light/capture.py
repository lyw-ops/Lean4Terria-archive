"""Run original desktop 1.4.5.8 Player.ItemCheck_EmitHeldItemLight (with real Dust.NewDust / Dust.UpdateDust,
real ItemCheck_ApplyHoldStyle / ApplyUseStyle and real Item.SetDefaults) in a private sandboxed copy.

usage: capture.py [smoke|all]      -> a new private run directory held-*/ with native.json
"""
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import ROOT, RESOURCES, STEAM, exclusive, private_run, regular, sha
import scenarios
import xnb_size

STEAM_GAMES = STEAM / "steamapps/common"
DOTNET = STEAM_GAMES / "tModLoader/dotnet"
RUNTIME = DOTNET / "shared/Microsoft.NETCore.App/8.0.0"
TOOLCHAIN = ROOT.parent / "original-forest-sky"


def capture(run, which):
    def copy(source, name):
        dest = run / name
        exclusive(dest, regular(source).read_bytes())
        return dest

    for src in sorted((TOOLCHAIN / "runtime").glob("*.dll")):
        if src.name not in ("FNA.dll", "Probe.dll"):
            copy(src, src.name)
    fna = copy(ROOT.parent / "original-forest-guide-grid/1.4.5.8/probe/host/Probe.app/Contents/Resources/FNA.dll", "FNA.dll")
    cecil = copy(TOOLCHAIN / "compiler/Mono.Cecil.dll", "Mono.Cecil.dll")
    copy(STEAM_GAMES / "tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll",
         "System.Security.Permissions.dll")
    original = copy(RESOURCES / "Terraria.exe", "vanilla-Terraria.exe")
    patched = run / "Terraria.exe"
    native = run / "native.json"
    for name in ("HeldProbe", "HeldPatch"):
        copy(TOOLCHAIN / "runtime/Probe.runtimeconfig.json", name + ".runtimeconfig.json")
        copy(ROOT / (name + ".cs"), name + ".cs")
    textures = {}
    for item in scenarios.ITEMS:
        info = xnb_size.size(f"Item_{item}")
        textures[str(item)] = dict(width=info["width"], height=info["height"], sha256=info["sha256"])
    request = dict(textures=textures,
                   tables=dict(discoR=255, discoG=40, discoB=120, items=scenarios.ITEMS),
                   scenarios=dict(smoke=scenarios.smoke, fairy=scenarios.fairy, all=scenarios.all_scenarios)[which]())
    exclusive(run / "request.json", json.dumps(request, separators=(",", ":")).encode())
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
    for name, dependency in (("HeldProbe", fna), ("HeldPatch", cecil)):
        invoke(compiler, "-nologo", "-noconfig", "-nostdlib", "-target:exe",
               f"-out:{run / (name + '.dll')}", f"-r:{dependency}", *refs, run / (name + ".cs"))
    invoke(run / "HeldPatch.dll", original, patched, run / "HeldProbe.dll")
    invoke(run / "HeldProbe.dll", native, run / "request.json", sha(original))
    hashes = {p.name: sha(p) for p in sorted(run.iterdir()) if p.is_file() and p.suffix in (".exe", ".dll", ".json", ".cs")}
    exclusive(run / "private-files-sha256.json", (json.dumps(hashes, indent=1) + "\n").encode())
    data = json.loads(native.read_text())
    print(native)
    summary = {}
    for name in data["scenarios"]:
        path = run / "native" / (name + ".json")
        rows = json.loads(path.read_text())["rows"]
        made = sum(1 for a, b in zip([None] + rows, rows) for d in b["emit"]["dusts"]
                   if a is None or d["slot"] not in {x["slot"] for x in (a["update"] or a["emit"])["dusts"]})
        summary[name] = dict(ticks=len(rows), liveAfterEmit=sum(len(r["emit"]["dusts"]) for r in rows),
                             lights=sum(len([l for l in r["emit"]["lights"] if l["kind"] in ("v", "v3")]) for r in rows),
                             updateDust=sum(1 for r in rows if r["update"]), sha256=sha(path))
        print(f"  {name}: {summary[name]}")
    exclusive(run / "summary.json", (json.dumps(summary, indent=1) + "\n").encode())


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    with private_run("held") as (run, _):
        capture(run, which)
