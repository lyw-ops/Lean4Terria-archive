from pathlib import Path
import json,subprocess,sys,shutil
r=Path(__file__).resolve().parent;run=Path(sys.argv[1]).resolve();dotnet=Path.home()/'Library/Application Support/Steam/steamapps/common/tModLoader/dotnet';runtime=dotnet/'shared/Microsoft.NETCore.App/8.0.0';compiler=r.parent/'original-forest-sky/toolchain/tasks/netcore/bincore/csc.dll';profile=run/'private.sb'
shutil.copyfile(run/'WeatherProbe.runtimeconfig.json',run/'CilAudit.runtimeconfig.json');shutil.copyfile(r/'CilAudit.cs',run/'source/CilAudit.cs')
def call(args):subprocess.run(['/usr/bin/sandbox-exec','-f',str(profile),str(dotnet/'dotnet'),*map(str,args)],check=True,cwd=run,stdout=sys.stdout,stderr=sys.stdout)
call([compiler,'-nologo','-noconfig','-nostdlib','-target:exe','-out:'+str(run/'CilAudit.dll'),'-r:'+str(run/'Mono.Cecil.dll'),*['-r:'+str(p) for p in runtime.glob('*.dll')],run/'source/CilAudit.cs'])
call([run/'CilAudit.dll',run/'vanilla-Terraria.exe',run/'Terraria.exe',run/'cil-parity.json'])
