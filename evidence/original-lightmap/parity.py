"""Desktop vs dedicated-server CIL identity of the transcribed types (physical private copies)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import RESOURCES, TOOL, csc, exclusive, jailed, physical_copy, private_run, sha
with private_run("parity") as run:
    cecil = physical_copy(TOOL / "compiler/Mono.Cecil.dll", run / "Mono.Cecil.dll")
    csc(run, "Parity", [cecil])
    d = physical_copy(RESOURCES / "Terraria.exe", run / "Terraria.exe")
    s = physical_copy(RESOURCES / "TerrariaServer.exe", run / "TerrariaServer.exe")
    jailed(run, run / "Parity.dll", d, s, run / "parity.txt")
    exclusive(run / "copied-sha256.txt", f"{sha(d)}  Terraria.exe\n{sha(s)}  TerrariaServer.exe\n")
    print(run)
