"""Private capture of the real Terraria 1.4.5.8 Main.GetBestiaryProgressReport on declared gnome sections.
Usage: capture.py <fixtures.json>. Terraria.exe is the unmodified installed image (physical private copy)."""
import json,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from safeio import ROOT,RESOURCES,STEAM,private_run,regular,sha
GAMES=STEAM/'steamapps/common';DOTNET=GAMES/'tModLoader/dotnet';RUNTIME=DOTNET/'shared/Microsoft.NETCore.App/8.0.0';TC=ROOT.parent/'original-forest-sky'
def capture(run):
 def copy(source,name):
  dest=run/name;regular(source);subprocess.run(['/bin/cp','-c',str(source),str(dest)],check=True);return dest
 for p in sorted((TC/'runtime').glob('*.dll')):
  if p.name not in ('FNA.dll','Probe.dll','Terraria.exe'):copy(p,p.name)
 fna=copy(ROOT.parent/'original-forest-guide-grid/1.4.5.8/probe/host/Probe.app/Contents/Resources/FNA.dll','FNA.dll')
 original=copy(RESOURCES/'Terraria.exe','vanilla-Terraria.exe')
 copy(GAMES/'tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll','System.Security.Permissions.dll')
 profile=run/'private.sb';blocked=[str(Path.home()/'Library/Application Support/Terraria'),str(Path.home()/'Documents/My Games/Terraria')]
 rules='\n'.join('(deny file-read* (subpath '+json.dumps(p)+'))' for p in blocked)
 profile.write_text('(version 1)\n(allow default)\n(deny network*)\n(deny file-write*)\n(allow file-write* (subpath '+json.dumps(str(run))+') (literal "/dev/null"))\n'+rules+'\n')
 home=run/'home';home.mkdir();env={'PATH':'/usr/bin:/bin','HOME':str(home),'TMPDIR':str(home),'DOTNET_CLI_HOME':str(home),'DOTNET_CLI_TELEMETRY_OPTOUT':'1','DOTNET_EnableDiagnostics':'0','SDL_VIDEODRIVER':'dummy','SDL_AUDIODRIVER':'dummy'}
 def invoke(*a):subprocess.run(['/usr/bin/sandbox-exec','-f',str(profile),str(DOTNET/'dotnet'),*map(str,a)],cwd=run,env=env,timeout=1800,stdin=subprocess.DEVNULL,check=True)
 refs=['-r:'+str(p) for p in RUNTIME.glob('*.dll')]
 copy(TC/'runtime/Probe.runtimeconfig.json','GnomeProbe.runtimeconfig.json')
 cecil=copy(TC/'compiler/Mono.Cecil.dll','Mono.Cecil.dll')
 invoke(TC/'toolchain/tasks/netcore/bincore/csc.dll','-nologo','-noconfig','-nostdlib','-target:exe','-out:'+str(run/'GnomeProbe.dll'),'-r:'+str(fna),*refs,ROOT/'GnomeProbe.cs')
 copy(TC/'runtime/Probe.runtimeconfig.json','GnomePatch.runtimeconfig.json')
 invoke(TC/'toolchain/tasks/netcore/bincore/csc.dll','-nologo','-noconfig','-nostdlib','-target:exe','-out:'+str(run/'GnomePatch.dll'),'-r:'+str(cecil),*refs,ROOT/'GnomePatch.cs')
 invoke(run/'GnomePatch.dll',original,run/'Terraria.exe',run/'GnomeProbe.dll')
 invoke(run/'GnomeProbe.dll',run/'native.json',sha(original))
 print(run)
if __name__=='__main__':
 with private_run('gnome') as (run,_):capture(run)
