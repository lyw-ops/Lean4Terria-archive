"""Dump current desktop LightMap-family CIL from a physical private copy (sandboxed, hash-guarded)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import RESOURCES, TOOL, csc, exclusive, jailed, physical_copy, private_run, sha

with private_run("dump") as run:
    exe = physical_copy(RESOURCES / "Terraria.exe", run / "Terraria.exe")
    fna = physical_copy(RESOURCES / "FNA.dll", run / "FNA.dll")
    cecil = physical_copy(TOOL / "compiler/Mono.Cecil.dll", run / "Mono.Cecil.dll")
    csc(run, "Dump", [cecil])
    jailed(run, run / "Dump.dll", exe, fna, run / "il")
    exclusive(run / "copied-sha256.txt", f"{sha(exe)}  Terraria.exe\n{sha(fna)}  FNA.dll\n")
    print(run)
