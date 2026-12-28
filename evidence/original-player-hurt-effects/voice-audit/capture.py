from pathlib import Path
import hashlib,subprocess,json,shutil,os
r=Path(__file__).resolve().parent;repo=Path.cwd();resources=Path.home()/'Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources';tc=repo/'.lake/original-forest-sky';dn=Path.home()/'Library/Application Support/Steam/steamapps/common/tModLoader/dotnet';h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();originals=[resources/n for n in ['Terraria.exe','TerrariaServer.exe','FNA.dll']];before={str(p):h(p)for p in originals}
try:
 for src,name in [(resources/'Terraria.exe','Terraria.exe'),(tc/'compiler/Mono.Cecil.dll','Mono.Cecil.dll'),(tc/'runtime/Probe.runtimeconfig.json','Dump.runtimeconfig.json')]:shutil.copyfile(src,r/name)
 home=r/'home';home.mkdir(exist_ok=True);env=dict(os.environ,HOME=str(home),TMPDIR=str(home),DOTNET_CLI_HOME=str(home),DOTNET_EnableDiagnostics='0',DOTNET_CLI_TELEMETRY_OPTOUT='1');refs=['-r:'+str(p)for p in (dn/'shared/Microsoft.NETCore.App/8.0.0').glob('*.dll')]
 cmd=[str(dn/'dotnet'),str(tc/'toolchain/tasks/netcore/bincore/csc.dll'),'-nologo','-noconfig','-nostdlib','-target:exe','-out:'+str(r/'Dump.dll'),'-r:'+str(r/'Mono.Cecil.dll'),*refs,str(r/'Dump.cs')];subprocess.run(cmd,cwd=r,env=env,check=True,timeout=60)
 subprocess.run([str(dn/'dotnet'),str(r/'Dump.dll'),str(r/'Terraria.exe'),str(r)],cwd=r,env=env,check=True,timeout=60)
finally:
 after={str(p):h(p)for p in originals};(r/'input-integrity.json').write_text(json.dumps({'before':before,'after':after},indent=2)+'\n');assert before==after
