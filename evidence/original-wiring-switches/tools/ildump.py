"""Disassemble named methods of the desktop Terraria.exe copy (read only) into il/."""
import subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
FS = HERE.parent / "original-forest-sky"
STEAM = Path.home() / "Library/Application Support/Steam/steamapps/common"
DOTNET = STEAM / "tModLoader/dotnet/dotnet"
RUNTIME = STEAM / "tModLoader/dotnet/shared/Microsoft.NETCore.App/8.0.0"
EXE = STEAM / "Terraria/Terraria.app/Contents/Resources/Terraria.exe"
B = HERE / "tools/bin"
def build():
    B.mkdir(exist_ok=True)
    if (B / "ILDump.dll").exists(): return
    (B / "Mono.Cecil.dll").write_bytes((FS / "compiler/Mono.Cecil.dll").read_bytes())
    (B / "ILDump.runtimeconfig.json").write_bytes((FS / "runtime/Probe.runtimeconfig.json").read_bytes())
    refs = ["-r:" + str(p) for p in sorted(RUNTIME.glob("*.dll"))]
    subprocess.run([DOTNET, FS / "toolchain/tasks/netcore/bincore/csc.dll", "-nologo", "-noconfig", "-nostdlib", "-target:exe",
                    "-out:" + str(B / "ILDump.dll"), "-r:" + str(B / "Mono.Cecil.dll"), *refs, HERE / "tools/ILDump.cs"], check=True)
build()
subprocess.run([DOTNET, B / "ILDump.dll", EXE, HERE / "il", *sys.argv[1:]], check=True,
               env={"PATH": "/usr/bin:/bin", "HOME": str(B), "DOTNET_CLI_TELEMETRY_OPTOUT": "1"})
