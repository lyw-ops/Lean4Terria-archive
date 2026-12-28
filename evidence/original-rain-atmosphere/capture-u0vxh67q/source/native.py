"""Private .NET captures; installed source files and actual saves stay read-only."""
from pathlib import Path
import json,sys,subprocess
sys.dont_write_bytecode=True
from safeio import ROOT,STEAM,RESOURCES,regular,exclusive,private_run,sha
GAMES=STEAM/'steamapps/common';DOTNET=GAMES/'tModLoader/dotnet';RUNTIME=DOTNET/'shared/Microsoft.NETCore.App/8.0.0'
SKY=ROOT.parent/'original-forest-sky'
def prepare(run):
 def copy(src,name):exclusive(run/name,regular(src).read_bytes());return run/name
 for src in sorted((SKY/'runtime').glob('*.dll')):
  if src.name not in ('FNA.dll','Probe.dll','ReLogic.dll'):copy(src,src.name)
 copy(RESOURCES/'Terraria.exe','Terraria.exe');copy(RESOURCES/'FNA.dll','FNA.dll')
 cecil=copy(SKY/'compiler/Mono.Cecil.dll','Mono.Cecil.dll')
 copy(GAMES/'tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll','System.Security.Permissions.dll')
 import xnb_size
 metadata={}
 for name in ['Rain','Misc/noise',*[f'Misc/Sky_Slime_{i}' for i in range(1,5)]]:
  src=RESOURCES/'Content/Images'/(name+'.xnb');metadata['Images/'+name]={**xnb_size.size(name),'path':str(src),'sha256':sha(src)}
 exclusive(run/'assets.json',json.dumps(metadata,indent=2).encode())
 sys.path.insert(0,str(ROOT.parent/'original-forest-chat-layout/1.4.5.8/probe/tools'))
 import xnb
 font=RESOURCES/'Content/Fonts/Mouse_Text.xnb'
 exclusive(run/'font.json',json.dumps(xnb.read_font(str(font))).encode())
 exclusive(run/'font-provenance.json',json.dumps(dict(path=str(font),sha256=sha(font))).encode())
 compiler=regular(SKY/'toolchain/tasks/netcore/bincore/csc.dll');dotnet=regular(DOTNET/'dotnet')
 home=run/'home';home.mkdir();profile=run/'private.sb'
 blocked=[STEAM,Path.home()/'Library/Application Support/Terraria',Path.home()/'Documents/My Games/Terraria']
 # Runtime/toolchain loads are explicitly allowed; deny the Terraria install and saves.
 denied=[RESOURCES.parent.parent,Path.home()/'Library/Application Support/Terraria',Path.home()/'Documents/My Games/Terraria']
 exclusive(profile,('(version 1)\n(allow default)\n(deny file-write*)\n(allow file-write* (subpath '+json.dumps(str(run))+') (literal "/dev/null"))\n'+''.join('(deny file-read* (subpath '+json.dumps(str(p))+'))\n' for p in denied)).encode())
 env={'PATH':'/usr/bin:/bin','HOME':str(home),'TMPDIR':str(home),'DOTNET_CLI_HOME':str(home),'DOTNET_CLI_TELEMETRY_OPTOUT':'1','DOTNET_EnableDiagnostics':'0','SDL_VIDEODRIVER':'dummy','SDL_AUDIODRIVER':'dummy'}
 def invoke(*args):subprocess.run(['/usr/bin/sandbox-exec','-f',str(profile),str(dotnet),*map(str,args)],cwd=run,env=env,check=True,timeout=240,stdin=subprocess.DEVNULL)
 def build(name,dependencies=()):
  copy(SKY/'runtime/Probe.runtimeconfig.json',name+'.runtimeconfig.json')
  invoke(compiler,'-nologo','-noconfig','-nostdlib','-target:exe',f'-out:{run/(name+".dll")}',*(f'-r:{p}' for p in dependencies),*(f'-r:{regular(p)}' for p in sorted(RUNTIME.glob('*.dll'))),ROOT/(name+'.cs'))
 return invoke,build,cecil
if __name__=='__main__':
 with private_run('dump' if '--dump' in sys.argv else 'capture') as (run,_):
  print(run,flush=True);(run/'source').mkdir()
  for source in ROOT.iterdir():
   if source.is_file() and source.suffix in ('.py','.cs'):exclusive(run/'source'/source.name,source.read_bytes())
  invoke,build,cecil=prepare(run)
  build('Dump',[cecil]);invoke(run/'Dump.dll',run/'Terraria.exe',run/'il')
  if '--dump' not in sys.argv:
   if (run/'il/ReLogic.dll').exists():exclusive(run/'ReLogic.dll',(run/'il/ReLogic.dll').read_bytes())
   build('WeatherProbe',[run/'FNA.dll',run/'Newtonsoft.Json.dll'])
   if '--observe' in sys.argv:
    build('Observe',[cecil]);invoke(run/'Observe.dll',run/'Terraria.exe',run/'WeatherProbe.dll',run/'Terraria.observed.exe',run/'observation-cil-diff.json')
    (run/'Terraria.exe').rename(run/'Terraria.original.exe');(run/'Terraria.observed.exe').rename(run/'Terraria.exe')
   if '--alpha-slices' in sys.argv:
    build('AlphaSlices',[cecil]);invoke(run/'AlphaSlices.dll',run/'Terraria.exe',run/'Terraria.alpha.exe',run/'alpha-slices-cil.json')
    if not (run/'Terraria.original.exe').exists():exclusive(run/'Terraria.original.exe',(run/'Terraria.exe').read_bytes())
    (run/'Terraria.exe').rename(run/'Terraria.before-alpha.exe');(run/'Terraria.alpha.exe').rename(run/'Terraria.exe')
    if (run/'observation-cil-diff.json').exists():
     manifest=json.loads((run/'observation-cil-diff.json').read_text());manifest['executedBeforeAlphaSha256']=manifest['executedSha256'];manifest['executedSha256']=sha(run/'Terraria.exe');manifest['alphaHelperManifest']='alpha-slices-cil.json';(run/'observation-cil-diff.json').write_text(json.dumps(manifest,indent=2)+'\n')
   if '--observe-fna' in sys.argv:
    build('ObserveFna',[cecil]);invoke(run/'ObserveFna.dll',run/'FNA.dll',run/'WeatherProbe.dll',run/'FNA.observed.dll',run/'fna-observation-cil-diff.json')
    (run/'FNA.dll').rename(run/'FNA.original.dll');(run/'FNA.observed.dll').rename(run/'FNA.dll')
   extra=[]
   if '--find' in sys.argv:extra=['--find']
   if '--config' in sys.argv:
    source=Path(sys.argv[sys.argv.index('--config')+1]);exclusive(run/'case-inputs.json',source.read_bytes());extra=[run/'case-inputs.json']
   invoke(run/'WeatherProbe.dll',run/'native.json',sha(run/('Terraria.original.exe' if '--observe' in sys.argv else 'Terraria.exe')),*extra)
