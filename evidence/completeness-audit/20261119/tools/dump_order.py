import hashlib,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;repo=ROOT.parent.parent.parent
steam=Path.home()/'Library/Application Support/Steam/steamapps/common';resource=steam/'Terraria/Terraria.app/Contents/Resources';sky=repo/'.lake/original-forest-sky'
run=Path(tempfile.mkdtemp(prefix='native-cil-',dir=ROOT));h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();original=resource/'Terraria.exe';before=h(original)
(run/'Terraria.exe').write_bytes(original.read_bytes());(run/'Mono.Cecil.dll').write_bytes((sky/'compiler/Mono.Cecil.dll').read_bytes());(run/'Dump.runtimeconfig.json').write_bytes((sky/'runtime/Probe.runtimeconfig.json').read_bytes())
(run/'private.sb').write_text('(version 1)\n(allow default)\n(deny file-write*)\n(deny network*)\n(allow file-write* (subpath '+json.dumps(str(run))+') (literal "/dev/null"))\n')
cmd=['/usr/bin/sandbox-exec','-f',str(run/'private.sb'),str(steam/'tModLoader/dotnet/dotnet')];runtime=steam/'tModLoader/dotnet/shared/Microsoft.NETCore.App/8.0.0'
subprocess.run([*cmd,str(sky/'toolchain/tasks/netcore/bincore/csc.dll'),'-nologo','-noconfig','-nostdlib','-target:exe','-out:'+str(run/'Dump.dll'),'-r:'+str(run/'Mono.Cecil.dll'),*['-r:'+str(p) for p in runtime.glob('*.dll')],str(ROOT/'tools/OrderDump.cs')],cwd=run,check=True)
subprocess.run([*cmd,str(run/'Dump.dll'),str(run/'Terraria.exe'),str(run/'il')],cwd=run,check=True)
after=h(original);assert before==after;(run/'source-guard.json').write_text(json.dumps(dict(path=str(original),before=before,after=after),indent=2)+'\n');print(run)
