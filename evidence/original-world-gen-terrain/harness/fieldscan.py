"""List methods touching given fields (Cecil scan of a private clone of Terraria.exe)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import RESOURCES, TOOL, csc, jailed, physical_copy, private_run
with private_run("fieldscan") as run:
    cecil = physical_copy(TOOL / "compiler/Mono.Cecil.dll", run / "Mono.Cecil.dll")
    csc(run, "FieldScan", [cecil])
    exe = physical_copy(RESOURCES / "Terraria.exe", run / "Terraria.exe")
    jailed(run, run / "FieldScan.dll", exe, run / "scan.txt", *sys.argv[1:])
    print(run)
