"""Dump selected original methods (with float bits) from unmodified physical private copies.
   python3 -I dump.py ASSEMBLY(Terraria.exe|FNA.dll|mscorlib.dll) Type::Method ..."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import RESOURCES, TOOL, clone_copy, csc, exclusive, jailed, physical_copy, private_run, sha
asm, sels = sys.argv[1], sys.argv[2:]
with private_run("dump") as run:
    cecil = physical_copy(TOOL / "compiler/Mono.Cecil.dll", run / "Mono.Cecil.dll")
    csc(run, "DumpBits", [cecil])
    target = clone_copy(RESOURCES / asm, run / asm)
    with (run / "dump.log").open("wb") as log:
        jailed(run, run / "DumpBits.dll", target, run / "il", *sels, stdout=log)
    exclusive(run / "copied-sha256.txt", f"{sha(target)}  {asm}\n{sha(run / 'DumpBits.cs')}  DumpBits.cs\n")
    print(run); print((run / "dump.log").read_text())
