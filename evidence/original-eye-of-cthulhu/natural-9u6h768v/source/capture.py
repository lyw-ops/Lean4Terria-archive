"""Run EyeProbe.cs against a private physical copy of desktop Terraria 1.4.5.8.

Fresh run directory per call (never reused), write-jail sandbox, isolated HOME, real save folders
read-denied, installed binaries hashed before and after (safeio.private_run).
Mode "natural" additionally builds Terraria.phase.exe: PhaseSlice.cs ADDS one static method that is an
exact copy of Main.UpdateTime IL0758..end; every original method body stays unchanged.
Usage: python3 -I capture.py MODE      (statics | summon | natural | fight | dawn | servants)
"""
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import ROOT, RESOURCES, STEAM, exclusive, private_run, regular, sha

DOTNET = STEAM / "steamapps/common/tModLoader/dotnet"
RUNTIME = DOTNET / "shared/Microsoft.NETCore.App/8.0.0"
TOOLS = ROOT.parent / "original-forest-sky"


def capture(run, mode):
    def copy(src, name):
        out = run / name
        exclusive(out, regular(src).read_bytes())
        return out
    for src in sorted((TOOLS / "runtime").glob("*.dll")):
        if src.name not in ("Probe.dll", "Terraria.exe", "FNA.dll"):
            copy(src, src.name)
    fna = copy(RESOURCES / "FNA.dll", "FNA.dll")
    original = copy(RESOURCES / "Terraria.exe", "Terraria.exe")
    copy(STEAM / "steamapps/common/tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll",
         "System.Security.Permissions.dll")
    copy(TOOLS / "runtime/Probe.runtimeconfig.json", "EyeProbe.runtimeconfig.json")
    meta = {}
    for name in ("assets.json", "npc-all-primary-assets.json"):
        meta.update(json.loads((ROOT.parent / "original-client-asset-bootstrap-audit" / name).read_text()))
    meta.update({"Images/" + k: v for k, v in json.loads((ROOT / "gore-assets.json").read_text()).items()})
    for key in ("Images/NPC_4", "Images/NPC_5", "Images/Gore_6", "Images/Gore_7", "Images/Gore_8"):
        if sha(Path(meta[key]["path"])) != meta[key]["sha256"]:
            raise RuntimeError("texture metadata drift " + key)
    metadata = run / "assets.json"
    exclusive(metadata, json.dumps(meta).encode())
    home = run / "home"
    home.mkdir()
    blocked = [Path.home() / "Library/Application Support/Terraria", Path.home() / "Documents/My Games/Terraria"]
    profile = run / "private.sb"
    exclusive(profile, ("(version 1)\n(allow default)\n(deny file-write*)\n" +
                        f"(allow file-write* (subpath {json.dumps(str(run))}) (literal \"/dev/null\"))\n" +
                        "\n".join(f"(deny file-read* (subpath {json.dumps(str(p))}))" for p in blocked)).encode())
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(home), "DOTNET_CLI_HOME": str(home),
           "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_EnableDiagnostics": "0", "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}
    invocations = []

    def invoke(*a):
        args = ["/usr/bin/sandbox-exec", "-f", str(profile), str(regular(DOTNET / "dotnet")), *map(str, a)]
        result = subprocess.run(args, cwd=run, env=env, capture_output=True, text=True, timeout=3000, stdin=subprocess.DEVNULL)
        invocations.append(dict(args=args, exitCode=result.returncode, stdout=result.stdout[-20000:], stderr=result.stderr[-20000:]))
        exclusive(run / f"command-{len(invocations)}.json", json.dumps(invocations[-1], indent=2).encode())
        if result.returncode:
            raise RuntimeError((result.stdout + result.stderr)[-4500:])
        print(result.stdout[-600:], flush=True)

    refs = [f"-r:{regular(f)}" for f in sorted(RUNTIME.glob("*.dll"))]
    csc = TOOLS / "toolchain/tasks/netcore/bincore/csc.dll"
    (run / "source").mkdir()
    for name in ("EyeProbe.cs", "PhaseSlice.cs", "capture.py", "safeio.py"):
        copy(ROOT / name, "source/" + name)
    if mode == "natural":
        cecil = copy(TOOLS / "compiler/Mono.Cecil.dll", "Mono.Cecil.dll")
        copy(TOOLS / "runtime/Probe.runtimeconfig.json", "PhaseSlice.runtimeconfig.json")
        invoke(csc, "-nologo", "-noconfig", "-nostdlib", "-target:exe", f"-out:{run / 'PhaseSlice.dll'}", f"-r:{cecil}", *refs, run / "source/PhaseSlice.cs")
        invoke(run / "PhaseSlice.dll", original, run / "Terraria.phase.exe")
        # the runtime binds the app-directory Terraria.exe first: put the added-method copy there
        original.rename(run / "Terraria.original.exe")
        original = run / "Terraria.original.exe"
        (run / "Terraria.phase.exe").rename(run / "Terraria.exe")
    invoke(csc, "-nologo", "-noconfig", "-nostdlib", "-optimize+", "-target:exe", f"-out:{run / 'EyeProbe.dll'}",
           f"-r:{fna}", *refs, run / "source/EyeProbe.cs")
    assert sha(original) == sha(RESOURCES / "Terraria.exe")
    invoke(run / "EyeProbe.dll", run / "native.json", metadata, sha(original), mode)
    exclusive(run / "host-receipt.json", json.dumps({
        "mode": mode, "originalExe": sha(original), "loadedExe": sha(run / "Terraria.exe"),
        "hostSource": sha(run / "source/EyeProbe.cs"), "hostDll": sha(run / "EyeProbe.dll"), "metadata": sha(metadata),
        "native": sha(run / "native.json"), "originalMethodsRewritten": False, "physicalGpu": False, "physicalAudio": False}, indent=2).encode())
    print(run / "native.json")


if __name__ == "__main__":
    mode = sys.argv[1]
    with private_run(mode) as (run, _):
        print(run, flush=True)
        capture(run, mode)
