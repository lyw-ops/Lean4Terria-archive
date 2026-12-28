"""Private physical desktop capture of the real Terraria 1.4.5.8 potion methods.
Usage: capture.py <scenarios.json>.  The patched Terraria.exe only adds recording hooks (PotionPatch.cs)."""
import json,subprocess,sys,shutil
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from safeio import ROOT,RESOURCES,STEAM,exclusive,private_run,regular,sha
GAMES=STEAM/'steamapps/common';DOTNET=GAMES/'tModLoader/dotnet';RUNTIME=DOTNET/'shared/Microsoft.NETCore.App/8.0.0';TC=ROOT.parent/'original-forest-sky'
def capture(run,scenarios):
 def copy(source,name):
  dest=run/name;exclusive(dest,regular(source).read_bytes());return dest
 for p in sorted((TC/'runtime').glob('*.dll')):
  if p.name not in ('FNA.dll','Probe.dll','Terraria.exe'):copy(p,p.name)
 fna=copy(ROOT.parent/'original-forest-guide-grid/1.4.5.8/probe/host/Probe.app/Contents/Resources/FNA.dll','FNA.dll')
 cecil=copy(TC/'compiler/Mono.Cecil.dll','Mono.Cecil.dll');original=copy(RESOURCES/'Terraria.exe','vanilla-Terraria.exe')
 copy(ROOT/'fonts.json','fonts.json');copy(ROOT/'font-provenance.original.json','font-provenance.json');copy(scenarios,'scenarios.json')
 copy(GAMES/'tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll','System.Security.Permissions.dll')
 profile=run/'private.sb';blocked=[str(Path.home()/'Library/Application Support/Terraria'),str(Path.home()/'Documents/My Games/Terraria')]
 rules='\n'.join('(deny file-read* (subpath '+json.dumps(p)+'))' for p in blocked)
 exclusive(profile,('(version 1)\n(allow default)\n(deny network*)\n(deny file-write*)\n(allow file-write* (subpath '+json.dumps(str(run))+') (literal "/dev/null"))\n'+rules+'\n').encode())
 home=run/'home';home.mkdir();env={'PATH':'/usr/bin:/bin','HOME':str(home),'TMPDIR':str(home),'DOTNET_CLI_HOME':str(home),'DOTNET_CLI_TELEMETRY_OPTOUT':'1','DOTNET_EnableDiagnostics':'0','SDL_VIDEODRIVER':'dummy','SDL_AUDIODRIVER':'dummy'}
 def invoke(*a):subprocess.run(['/usr/bin/sandbox-exec','-f',str(profile),str(DOTNET/'dotnet'),*map(str,a)],cwd=run,env=env,timeout=900,stdin=subprocess.DEVNULL,check=True)
 refs=['-r:'+str(p) for p in RUNTIME.glob('*.dll')]
 for name,dep in [('PotionProbe',fna),('PotionPatch',cecil)]:
  copy(TC/'runtime/Probe.runtimeconfig.json',name+'.runtimeconfig.json')
  invoke(TC/'toolchain/tasks/netcore/bincore/csc.dll','-nologo','-noconfig','-nostdlib','-target:exe','-out:'+str(run/(name+'.dll')),'-r:'+str(dep),*refs,ROOT/(name+'.cs'))
 invoke(run/'PotionPatch.dll',original,run/'Terraria.exe',run/'PotionProbe.dll')
 invoke(run/'PotionProbe.dll',run/'native.json',sha(original))
 print(run)
if __name__=='__main__':
 with private_run('potion') as (run,_):capture(run,Path(sys.argv[1]).resolve())
