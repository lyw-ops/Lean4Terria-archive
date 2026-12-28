import json,subprocess,tempfile
from pathlib import Path
from safeio import ROOT,RESOURCES,exclusive,regular,sha
run=Path(tempfile.mkdtemp(prefix='cil-',dir=ROOT));sky=ROOT.parent/'original-forest-sky';steam=Path.home()/'Library/Application Support/Steam/steamapps/common'
originals=[RESOURCES/n for n in ('Terraria.exe','TerrariaServer.exe','FNA.dll')];before={str(p):sha(p) for p in originals}
for p in originals:exclusive(run/p.name,p.read_bytes())
exclusive(run/'Mono.Cecil.dll',regular(sky/'compiler/Mono.Cecil.dll').read_bytes());exclusive(run/'Dump.runtimeconfig.json',regular(sky/'runtime/Probe.runtimeconfig.json').read_bytes())
exclusive(run/'private.sb',('(version 1)\n(allow default)\n(deny file-write*)\n(allow file-write* (subpath '+json.dumps(str(run))+') (literal "/dev/null"))\n').encode())
cmd=['/usr/bin/sandbox-exec','-f',str(run/'private.sb'),str(steam/'tModLoader/dotnet/dotnet')];runtime=steam/'tModLoader/dotnet/shared/Microsoft.NETCore.App/8.0.0'
subprocess.run([*cmd,str(sky/'toolchain/tasks/netcore/bincore/csc.dll'),'-nologo','-nostdlib','-noconfig','-target:exe','-out:'+str(run/'Dump.dll'),'-r:'+str(run/'Mono.Cecil.dll'),*['-r:'+str(p) for p in runtime.glob('*.dll')],str(ROOT/'DumpPickup.cs')],cwd=run,check=True)
subprocess.run([*cmd,str(run/'Dump.dll'),str(run/'Terraria.exe'),str(run/'il')],cwd=run,check=True)
after={str(p):sha(p) for p in originals};exclusive(run/'input-integrity.json',json.dumps(dict(before=before,after=after),indent=2).encode());assert before==after
print(run)
