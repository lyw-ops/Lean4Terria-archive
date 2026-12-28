from pathlib import Path
import json,sys,subprocess
sys.dont_write_bytecode=True
from safeio import *
sky=ROOT.parent/'original-forest-sky';games=STEAM/'steamapps/common';net=games/'tModLoader/dotnet';runtime=net/'shared/Microsoft.NETCore.App/8.0.0'
with private_run('fna-cil') as (run,_):
 for name,src in [('FNA.dll',RESOURCES/'FNA.dll'),('Mono.Cecil.dll',sky/'compiler/Mono.Cecil.dll'),('FnaWindowDump.runtimeconfig.json',sky/'runtime/Probe.runtimeconfig.json')]:exclusive(run/name,regular(src).read_bytes())
 location=json.dumps(str(run));exclusive(run/'compiler.sb',f'(version 1)\n(allow default)\n(deny file-write*)\n(allow file-write* (subpath {location}) (literal "/dev/null"))\n'.encode())
 home=run/'home';home.mkdir();env={'PATH':'/usr/bin:/bin','HOME':str(home),'TMPDIR':str(home),'DOTNET_CLI_HOME':str(home),'DOTNET_CLI_TELEMETRY_OPTOUT':'1','DOTNET_EnableDiagnostics':'0'}
 def call(*args):subprocess.run(['/usr/bin/sandbox-exec','-f',str(run/'compiler.sb'),str(net/'dotnet'),*map(str,args)],cwd=run,env=env,stdin=subprocess.DEVNULL,check=True,timeout=120)
 call(sky/'toolchain/tasks/netcore/bincore/csc.dll','-nologo','-noconfig','-nostdlib','-target:exe',f'-out:{run/"FnaWindowDump.dll"}',f'-r:{run/"Mono.Cecil.dll"}',*(f'-r:{p}' for p in runtime.glob('*.dll')),ROOT/'FnaWindowDump.cs')
 call(run/'FnaWindowDump.dll',run/'FNA.dll',run);print(run)
