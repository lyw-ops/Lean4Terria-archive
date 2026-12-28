"""Private physical desktop capture; game methods remain original."""
import json,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from safeio import ROOT,RESOURCES,STEAM,exclusive,private_run,regular,sha
GAMES=STEAM/'steamapps/common';DOTNET=GAMES/'tModLoader/dotnet';RUNTIME=DOTNET/'shared/Microsoft.NETCore.App/8.0.0';TC=ROOT.parent/'original-forest-sky'
def capture(run):
 (run/'source').mkdir()
 for source in ROOT.iterdir():
  if source.is_file() and source.suffix in ('.cs','.py'):
   exclusive(run/'source'/source.name,source.read_bytes())
 def copy(source,name):
  dest=run/name;exclusive(dest,regular(source).read_bytes());return dest
 for p in sorted((TC/'runtime').glob('*.dll')):
  if p.name not in ('FNA.dll','Probe.dll'):copy(p,p.name)
 fna=copy(ROOT.parent/'original-forest-guide-grid/1.4.5.8/probe/host/Probe.app/Contents/Resources/FNA.dll','FNA.dll')
 cecil=copy(TC/'compiler/Mono.Cecil.dll','Mono.Cecil.dll');desktop=copy(RESOURCES/'Terraria.exe','Terraria.exe')
 copy(ROOT/'fonts.json','fonts.json');copy(ROOT/'font-provenance.original.json','font-provenance.json')
 copy(GAMES/'tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll','System.Security.Permissions.dll')
 profile=run/'private.sb';blocked=[str(Path.home()/'Library/Application Support/Terraria'),str(Path.home()/'Documents/My Games/Terraria')]
 rules='\n'.join('(deny file-read* (subpath '+json.dumps(p)+'))' for p in blocked)
 exclusive(profile,('(version 1)\n(allow default)\n(deny network*)\n(deny file-write*)\n(allow file-write* (subpath '+json.dumps(str(run))+') (literal "/dev/null"))\n'+rules+'\n').encode())
 home=run/'home';home.mkdir();env={'PATH':'/usr/bin:/bin','HOME':str(home),'TMPDIR':str(home),'DOTNET_CLI_HOME':str(home),'DOTNET_CLI_TELEMETRY_OPTOUT':'1','DOTNET_EnableDiagnostics':'0','SDL_VIDEODRIVER':'dummy','SDL_AUDIODRIVER':'dummy'}
 def invoke(*a):subprocess.run(['/usr/bin/sandbox-exec','-f',str(profile),str(DOTNET/'dotnet'),*map(str,a)],cwd=run,env=env,timeout=240,stdin=subprocess.DEVNULL,check=True)
 refs=['-r:'+str(p) for p in RUNTIME.glob('*.dll')]
 mode=sys.argv[1] if len(sys.argv)>1 else 'all'
 for name,dep in [('HurtProbe',fna),('HurtPatch',cecil)]:
  copy(TC/'runtime/Probe.runtimeconfig.json',name+'.runtimeconfig.json');invoke(TC/'toolchain/tasks/netcore/bincore/csc.dll','-nologo','-noconfig','-nostdlib','-target:exe','-out:'+str(run/(name+'.dll')),'-r:'+str(dep),*refs,ROOT/(name+'.cs'))
 desktop.rename(run/'vanilla-Terraria.exe')
 invoke(run/'HurtPatch.dll',run/'vanilla-Terraria.exe',run/'HurtProbe.dll',fna,desktop,run/'audio-FNA.dll')
 (run/'audio-FNA.dll').replace(fna)
 invoke(run/'HurtProbe.dll',run/'native.json',sha(run/'vanilla-Terraria.exe'),mode)
 print(run)
if __name__=='__main__':
 with private_run('hurt') as (run,_):capture(run)
