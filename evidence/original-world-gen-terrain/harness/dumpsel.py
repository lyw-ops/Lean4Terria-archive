"""Dump WorldMap / MapTile / MapHelper CIL for the MapExploration leaf from physical private copies."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import RESOURCES, TOOL, csc, exclusive, jailed, physical_copy, private_run, sha
SEL = sys.argv[1:]
with private_run("dumpsel") as run:
    cecil = physical_copy(TOOL / "compiler/Mono.Cecil.dll", run / "Mono.Cecil.dll")
    csc(run, "DumpSel", [cecil])
    exe = physical_copy(RESOURCES / "Terraria.exe", run / "Terraria.exe")
    fna = physical_copy(RESOURCES / "FNA.dll", run / "FNA.dll")
    t = [s for s in SEL if not s.startswith("Microsoft.")]
    f = [s for s in SEL if s.startswith("Microsoft.")]
    if t: jailed(run, run / "DumpSel.dll", exe, run / "il", *t)
    if f: jailed(run, run / "DumpSel.dll", fna, run / "il", *f)
    exclusive(run / "copied-sha256.txt", "".join(f"{sha(p)}  {p.name}\n" for p in (exe, fna)))
    exclusive(run / "selection.txt", "\n".join(SEL) + "\n")
    print(run)
