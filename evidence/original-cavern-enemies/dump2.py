"""Dump named methods of desktop Terraria.exe and the runtime FNA.dll (sandboxed, hash-guarded physical private copies).
python3 -I dump2.py   — writes <run>/il-exe and <run>/il-fna; prints the run directory."""
import json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import ROOT, RESOURCES, STEAM, exclusive, private_run, regular, sha
DOTNET = STEAM / "steamapps/common/tModLoader/dotnet"
RUNTIME = DOTNET / "shared/Microsoft.NETCore.App/8.0.0"
TOOL = ROOT.parent / "original-forest-sky"
EXE = ["Terraria.ID.TileID/Sets::PostSetupContent", "Terraria.IO.WorldFile::LoadWorld_Version2", "Terraria.IO.WorldFile::LoadWorldTiles", "Terraria.IO.WorldFile::LoadHeader", "Terraria.IO.WorldFile::LoadFileFormatHeader", "Terraria.WorldGen::IsTileLoaded", "Terraria.WorldGen::InWorld", "Terraria.Entity::get_Center", "Terraria.Entity::set_Center",
       "Terraria.Utils::ToPoint", "Terraria.NPC::TargetClosest", "Terraria.Player::get_Center"]
FNA = ["Microsoft.Xna.Framework.Vector2", "Microsoft.Xna.Framework.MathHelper"]
with private_run("dump2") as (run, _):
    exclusive(run / "Terraria.exe", regular(RESOURCES / "Terraria.exe").read_bytes())
    exclusive(run / "FNA.dll", regular(TOOL / "runtime/FNA.dll").read_bytes())
    exclusive(run / "Mono.Cecil.dll", regular(TOOL / "compiler/Mono.Cecil.dll").read_bytes())
    exclusive(run / "Dump2.runtimeconfig.json", regular(ROOT.parent / "original-surface-night-spawn/capture-d_knli12/NightProbe.runtimeconfig.json").read_bytes())
    exclusive(run / "Dump2.cs", (ROOT / "Dump2.cs").read_bytes())
    prof = run / "p.sb"; exclusive(prof, f'(version 1)\n(allow default)\n(deny file-write*)\n(allow file-write* (subpath {json.dumps(str(run))}) (literal "/dev/null"))\n'.encode())
    env = {"PATH": "/usr/bin:/bin", "HOME": str(run), "TMPDIR": str(run), "DOTNET_CLI_TELEMETRY_OPTOUT": "1"}
    inv = lambda *a: subprocess.run(["/usr/bin/sandbox-exec", "-f", prof, DOTNET / "dotnet", *map(str, a)], cwd=run, env=env, check=True, timeout=600)
    inv(TOOL / "toolchain/tasks/netcore/bincore/csc.dll", "-nologo", "-noconfig", "-nostdlib", "-target:exe", f"-out:{run/'Dump2.dll'}", f"-r:{run/'Mono.Cecil.dll'}", *[f"-r:{p}" for p in sorted(RUNTIME.glob('*.dll'))], run / "Dump2.cs")
    inv(run / "Dump2.dll", run / "Terraria.exe", run / "il-exe", *EXE)
    inv(run / "Dump2.dll", run / "FNA.dll", run / "il-fna", *FNA)
    exclusive(run / "sha256.txt", f"Terraria.exe {sha(run / 'Terraria.exe')}\nFNA.dll {sha(run / 'FNA.dll')}\n".encode())
    print(run)
