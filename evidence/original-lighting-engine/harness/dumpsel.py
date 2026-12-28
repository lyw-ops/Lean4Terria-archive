"""Dump selected callee CIL for the LightingEngine leaf from physical private copies (read-only install)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import RESOURCES, TOOL, csc, exclusive, jailed, physical_copy, private_run, sha
with private_run("dumpsel") as run:
    cecil = physical_copy(TOOL / "compiler/Mono.Cecil.dll", run / "Mono.Cecil.dll")
    csc(run, "DumpSel", [cecil])
    fna = physical_copy(RESOURCES / "FNA.dll", run / "FNA.dll")
    corlib = physical_copy(RESOURCES / "mscorlib.dll", run / "mscorlib.dll")
    exe = physical_copy(RESOURCES / "Terraria.exe", run / "Terraria.exe")
    relogic = physical_copy(TOOL / "runtime/ReLogic.dll", run / "ReLogic.dll")
    jailed(run, run / "DumpSel.dll", exe, run / "il",
           "Terraria.TimeLogger::Start", "Terraria.TimeLogger::.cctor", "Terraria.TimeLogger::Initialize",
           "Terraria.TimeLogger/TimeLogData::AddTime", "Terraria.TimeLogger/TimeLogData::.ctor",
           "Terraria.WorldGen::InWorld", "Terraria.Map.WorldMap::UpdateLighting", "Terraria.Map.WorldMap::.ctor",
           "Terraria.Main::ShouldShowInvisibleBlocksAndWalls", "Terraria.Main::GetAreaToLight",
           "Terraria.Lighting::set_Mode", "Terraria.Lighting::.cctor", "Terraria.Lighting::Clear", "Terraria.Lighting::AddLight",
           "Terraria.Graphics.Light.LightingEngine::UpdateLightDecay", "Terraria.Graphics.Light.LightingEngine::ApplyPerFrameLights",
           "Terraria.Map.MapHelper::.cctor", "Terraria.Map.MapHelper::CreateMapTile")
    jailed(run, run / "DumpSel.dll", fna, run / "il",
           "Microsoft.Xna.Framework.Rectangle::Intersect", "Microsoft.Xna.Framework.Rectangle::Intersects",
           "Microsoft.Xna.Framework.Rectangle::get_Left", "Microsoft.Xna.Framework.Rectangle::get_Top",
           "Microsoft.Xna.Framework.Rectangle::get_Right", "Microsoft.Xna.Framework.Rectangle::get_Bottom",
           "Microsoft.Xna.Framework.Rectangle::Inflate", "Microsoft.Xna.Framework.Rectangle::.ctor")
    jailed(run, run / "DumpSel.dll", corlib, run / "il", "System.Math::Max", "System.Math::Min")
    jailed(run, run / "DumpSel.dll", relogic, run / "il", "ReLogic.Threading.FastParallel::For")
    exclusive(run / "copied-sha256.txt", "".join(f"{sha(p)}  {p.name}\n" for p in (fna, corlib, exe, relogic)))
    print(run)
