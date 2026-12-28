"""Run FieldScan on a physical copy of the installed Terraria.exe (jailed dotnet, read-only install).
    python3 -I scan.py Type::field..."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "harness"))
import safeio
safeio.ROOT = Path(__file__).resolve().parent
from safeio import RESOURCES, TOOL, csc, exclusive, jailed, physical_copy, private_run, sha
with private_run("scan") as run:
    cecil = physical_copy(TOOL / "compiler/Mono.Cecil.dll", run / "Mono.Cecil.dll")
    csc(run, "FieldScan", [cecil])
    exe = physical_copy(RESOURCES / "Terraria.exe", run / "Terraria.exe")
    jailed(run, run / "FieldScan.dll", exe, run / "il", *sys.argv[1:])
    exclusive(run / "copied-sha256.txt", f"{sha(exe)}  Terraria.exe\n")
    print(run)
