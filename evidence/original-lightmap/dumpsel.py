"""Dump selected methods (FNA MathHelper, bundled Mono mscorlib Math, ReLogic FastParallel) from physical private copies."""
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
    relogic = physical_copy(TOOL / "runtime/ReLogic.dll", run / "ReLogic.dll")
    jailed(run, run / "DumpSel.dll", fna, run / "il", "Microsoft.Xna.Framework.MathHelper::Max", "Microsoft.Xna.Framework.Utilities.MathHelper::Max")
    jailed(run, run / "DumpSel.dll", corlib, run / "il", "System.Math::Max", "System.Guid::GetHashCode")
    jailed(run, run / "DumpSel.dll", relogic, run / "il", "ReLogic.Threading.FastParallel::For", "ReLogic.Threading.FastParallel::get_ForceTasksOnCallingThread", "ReLogic.Threading.FastParallel::set_ForceTasksOnCallingThread", "ReLogic.Threading.FastParallel::InvokeTask")
    exe = physical_copy(RESOURCES / "Terraria.exe", run / "Terraria.exe")
    jailed(run, run / "DumpSel.dll", exe, run / "il", "Terraria.Lighting::GetColor", "Terraria.Lighting::get_Mode", "Terraria.Lighting::Initialize", "Terraria.Lighting::get_UsingNewLighting", "Terraria.Lighting::get_NotRetro", "Terraria.Lighting::get_GlobalBrightness", "Terraria.SceneMetrics::get_PerspectivePlayer", "Terraria.Main::get_SceneMetrics", "Terraria.Main::get_GameUpdateCount", "Terraria.Graphics.Capture.CaptureManager::get_IsCapturing", "Terraria.Utils::Swap", "Terraria.Graphics.Capture.CaptureCamera::get_IsCapturing", "Terraria.Graphics.Capture.CaptureManager::.ctor", "Terraria.Graphics.Capture.CaptureManager::.cctor", "Terraria.Graphics.Capture.CaptureCamera::.ctor", "Terraria.Graphics.Light.LightingEngine::GetColor")
    jailed(run, run / "DumpSel.dll", fna, run / "il", "Microsoft.Xna.Framework.Color::.ctor", "Microsoft.Xna.Framework.Rectangle::get_Bottom", "Microsoft.Xna.Framework.Rectangle::get_Right", "Microsoft.Xna.Framework.Rectangle::Inflate", "Microsoft.Xna.Framework.Rectangle::get_Empty", "Microsoft.Xna.Framework.MathHelper::Clamp", "Microsoft.Xna.Framework.Color::ToVector3", "Microsoft.Xna.Framework.Color::get_R", "Microsoft.Xna.Framework.Color::set_R", "Microsoft.Xna.Framework.Color::set_A")
    exclusive(run / "copied-sha256.txt", "".join(f"{sha(p)}  {p.name}\n" for p in (fna, corlib, relogic, exe)))
    print(run)
