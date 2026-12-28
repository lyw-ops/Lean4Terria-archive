import json,subprocess,tempfile,sys
from pathlib import Path
from safeio import ROOT,RESOURCES,exclusive,regular,sha
steam=Path.home()/'Library/Application Support/Steam/steamapps/common'
run=Path(tempfile.mkdtemp(prefix='parity-',dir=ROOT));sky=ROOT.parent/'original-forest-sky'
originals=[RESOURCES/'Terraria.exe',RESOURCES/'TerrariaServer.exe',RESOURCES/'FNA.dll'];before={str(p):sha(p) for p in originals}
identity_run=Path(sys.argv[1]).absolute() if len(sys.argv)>1 else None
for p in originals:exclusive(run/p.name,p.read_bytes())
if identity_run:exclusive(run/'TerrariaServer.exe.identity',regular(identity_run/'identity-renamed-source.exe').read_bytes())
exclusive(run/'Mono.Cecil.dll',regular(sky/'compiler/Mono.Cecil.dll').read_bytes())
exclusive(run/'Parity.runtimeconfig.json',regular(sky/'runtime/Probe.runtimeconfig.json').read_bytes())
profile=run/'private.sb';exclusive(profile,('(version 1)\n(allow default)\n(deny file-write*)\n(allow file-write* (subpath '+json.dumps(str(run))+') (literal "/dev/null"))\n').encode())
dotnet=steam/'tModLoader/dotnet/dotnet';runtime=steam/'tModLoader/dotnet/shared/Microsoft.NETCore.App/8.0.0'
cmd=['/usr/bin/sandbox-exec','-f',str(profile),str(dotnet)]
subprocess.run([*cmd,str(sky/'toolchain/tasks/netcore/bincore/csc.dll'),'-nologo','-nostdlib','-noconfig','-target:exe','-out:'+str(run/'Parity.dll'),'-r:'+str(run/'Mono.Cecil.dll'),*['-r:'+str(p) for p in runtime.glob('*.dll')],str(ROOT/'Parity.cs')],cwd=run,check=True)
subprocess.run([*cmd,str(run/'Parity.dll'),str(run/'Terraria.exe'),str(run/('TerrariaServer.exe.identity' if identity_run else 'TerrariaServer.exe')),str(run/'parity.json')],cwd=run,check=True)
after={str(p):sha(p) for p in originals};exclusive(run/'input-integrity.json',json.dumps(dict(before=before,after=after),indent=2).encode());assert before==after
print(run,flush=True)
