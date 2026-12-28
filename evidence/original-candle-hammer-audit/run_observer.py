"""Replay the unchanged 441-tick binary input in a physical private host copy.

Only adds a read-only random-call observer. Writes are confined to this audit.
The existing fixture and capture files remain read-only.
"""
from pathlib import Path
import json
import subprocess
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from safeio import ROOT,private_run,copy_tree,exclusive,regular,sha,native_process

old=ROOT.parent/'original-candle-placement/run-z_hammer_platform-pq0903hv'
sky=ROOT.parent/'original-forest-sky'
installed=Path.home()/'Library/Application Support/Steam/steamapps/common'
dotnet=regular(installed/'tModLoader/dotnet/dotnet')
runtime=installed/'tModLoader/dotnet/shared/Microsoft.NETCore.App/8.0.0'
compiler=regular(sky/'toolchain/tasks/netcore/bincore/csc.dll')
guarded=[old/'world.wld',old/'commands.bin',old/'native.json',old/'scenario.json',
         ROOT.parent/'forest-desktop-integration/mechanic-hurt/post-skeletron.wld']
with private_run('observer') as (run,_):
 before={str(p):sha(p) for p in guarded}
 try:
  print(run,flush=True)
  host=run/'host';copy_tree(old/'host',host)
  cecil=run/'Mono.Cecil.dll';exclusive(cecil,regular(sky/'compiler/Mono.Cecil.dll').read_bytes())
  exclusive(run/'AuditPatch.runtimeconfig.json',regular(sky/'runtime/Probe.runtimeconfig.json').read_bytes())
  home=run/'compiler-home';home.mkdir()
  profile=run/'compiler.sb';location=json.dumps(str(run))
  exclusive(profile,(f'(version 1)\n(allow default)\n(deny file-write*)\n(allow file-write* (subpath {location}) (literal "/dev/null"))\n').encode())
  env=dict(PATH='/usr/bin:/bin',HOME=str(home),TMPDIR=str(home),DOTNET_CLI_HOME=str(home),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_EnableDiagnostics='0')
  def call(*args):
   subprocess.run(['/usr/bin/sandbox-exec','-f',str(profile),str(dotnet),*map(str,args)],cwd=run,env=env,check=True,timeout=180,stdin=subprocess.DEVNULL)
  patch=run/'AuditPatch.dll'
  call(compiler,'-nologo','-noconfig','-nostdlib','-target:exe',f'-out:{patch}',f'-r:{cecil}',
       *(f'-r:{p}' for p in sorted(runtime.glob('*.dll'))),ROOT/'AuditPatch.cs')
  target=host/'Probe.app/Contents/Resources/TerrariaServer.exe';incoming=run/'observed-server.exe'
  call(patch,regular(target),incoming);regular(incoming).replace(target)
  commands=regular(old/'commands.bin').read_bytes()
  binary,log=native_process(host,run,commands)
  print('PASS native 441-tick input replay; result.bin bytes',len(binary),flush=True)
  print('RESULT_IDENTICAL',binary==regular(old/'result.bin').read_bytes(),flush=True)
  lines=log.splitlines();selected=[]
  for i,line in enumerate(lines):
   if line.startswith('HAMMER_AUDIT_SAMPLE'):
    selected.extend(lines[i:i+22])
  exclusive(run/'sample-stacks.txt',('\n'.join(selected)+'\n').encode())
 finally:
  after={str(p):sha(p) for p in guarded}
  exclusive(run/'fixture-integrity.json',(json.dumps(dict(before=before,after=after),indent=2)+'\n').encode())
  assert before==after,'read-only fixture changed'
