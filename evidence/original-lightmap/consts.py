"""Exact float constant bits of the transcribed methods, read with Cecil from physical private copies."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import RESOURCES, TOOL, csc, exclusive, jailed, physical_copy, private_run, sha
with private_run("consts") as run:
    cecil = physical_copy(TOOL / "compiler/Mono.Cecil.dll", run / "Mono.Cecil.dll")
    csc(run, "Consts", [cecil])
    exe = physical_copy(RESOURCES / "Terraria.exe", run / "Terraria.exe")
    fna = physical_copy(RESOURCES / "FNA.dll", run / "FNA.dll")
    jailed(run, run / "Consts.dll", exe, run / "terraria-consts.txt", "Terraria.Graphics.Light.LightMap", "Terraria.Utilities.FastRandom",
           "Terraria.Graphics.Light.LightingEngine::UpdateLightDecay", "Terraria.Lighting::GetColor")
    jailed(run, run / "Consts.dll", fna, run / "fna-consts.txt", "Microsoft.Xna.Framework.Color::.ctor", "Microsoft.Xna.Framework.Color::ToVector3")
    exclusive(run / "copied-sha256.txt", f"{sha(exe)}  Terraria.exe\n{sha(fna)}  FNA.dll\n")
    print(run)
