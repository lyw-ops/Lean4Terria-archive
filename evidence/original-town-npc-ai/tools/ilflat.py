"""ilflat.py Type Method -> il/flat-Type.Method.txt using tools/IlFlat.cs on leafkit's private Terraria.exe clone."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "leafkit")); sys.dont_write_bytecode = True
from kit import host
work = host.KIT / "toolchain/il"
tool = work / "IlFlat.dll"   # the sandbox only writes inside the work dir
src = work / "IlFlat.cs"
if not tool.exists() or not src.exists() or src.read_bytes() != (HERE / "IlFlat.cs").read_bytes():
    src.write_bytes((HERE / "IlFlat.cs").read_bytes())
    host.csc(work, src, tool, [host.TC / "Mono.Cecil.dll"], net8=True, log=work / "ilflat-compile.log")
exe = work / "Terraria.exe"
assert host.sha(exe) == host.VANILLA_EXE_SHA
for pair in sys.argv[1:]:
    t, m = pair.rsplit(".", 1)
    if t.startswith("Terraria.@"): t = t[len("Terraria.@"):]   # short (nested) type name
    out = HERE.parent / "il" / f"flat-{t}.{m}.txt"
    tmp = work / "flat.txt"; tmp.unlink(missing_ok=True)
    host.dotnet(work, tool, exe, t, m, tmp, log=work / "ilflat-run.log")
    out.write_bytes(tmp.read_bytes()); tmp.unlink()
    print(out)
