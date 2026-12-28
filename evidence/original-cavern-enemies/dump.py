"""Dump current desktop CIL from a physical private copy (sandboxed, hash-guarded)."""
import json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import ROOT, RESOURCES, STEAM, exclusive, private_run, regular, sha
DOTNET = STEAM / "steamapps/common/tModLoader/dotnet"
RUNTIME = DOTNET / "shared/Microsoft.NETCore.App/8.0.0"
TOOL = ROOT.parent / "original-forest-sky"
with private_run("dump") as (run, _):
    exclusive(run / "Terraria.exe", regular(RESOURCES / "Terraria.exe").read_bytes())
    exclusive(run / "Mono.Cecil.dll", regular(TOOL / "compiler/Mono.Cecil.dll").read_bytes())
    exclusive(run / "Dump.runtimeconfig.json", regular(ROOT.parent / "original-surface-night-spawn/capture-d_knli12/NightProbe.runtimeconfig.json").read_bytes())
    exclusive(run / "Dump.cs", (ROOT / "Dump.cs").read_bytes())
    prof = run / "p.sb"; exclusive(prof, f'(version 1)\n(allow default)\n(deny file-write*)\n(allow file-write* (subpath {json.dumps(str(run))}) (literal "/dev/null"))\n'.encode())
    env = {"PATH": "/usr/bin:/bin", "HOME": str(run), "TMPDIR": str(run), "DOTNET_CLI_TELEMETRY_OPTOUT": "1"}
    inv = lambda *a: subprocess.run(["/usr/bin/sandbox-exec", "-f", prof, DOTNET / "dotnet", *map(str, a)], cwd=run, env=env, check=True, timeout=600)
    inv(TOOL / "toolchain/tasks/netcore/bincore/csc.dll", "-nologo", "-noconfig", "-nostdlib", "-target:exe", f"-out:{run/'Dump.dll'}", f"-r:{run/'Mono.Cecil.dll'}", *[f"-r:{p}" for p in sorted(RUNTIME.glob('*.dll'))], run / "Dump.cs")
    inv(run / "Dump.dll", run / "Terraria.exe", run / "il")
    exclusive(run / "exe-sha256.txt", (sha(run / "Terraria.exe") + "\n").encode())
    print(run)
