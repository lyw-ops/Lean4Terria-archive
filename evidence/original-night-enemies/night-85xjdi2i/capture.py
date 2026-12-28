"""Complete desktop NPC methods in a private immutable-input sandbox."""
import json
from pathlib import Path
import subprocess
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import ROOT, RESOURCES, STEAM, exclusive, private_run, regular, sha

DOTNET = STEAM / 'steamapps/common/tModLoader/dotnet'
RUNTIME = DOTNET / 'shared/Microsoft.NETCore.App/8.0.0'
TOOLS = ROOT.parent / 'original-forest-sky'

def capture(run):
    def copy(src, name):
        out = run / name
        exclusive(out, regular(src).read_bytes())
        return out
    for src in sorted((TOOLS / 'runtime').glob('*.dll')):
        if src.name not in ('FNA.dll', 'Probe.dll'):
            copy(src, src.name)
    draw_mode = len(sys.argv)>1 and sys.argv[1] in ('draw','gore-draw')
    fna = copy(ROOT.parent/'original-forest-guide-grid/1.4.5.8/probe/host/Probe.app/Contents/Resources/FNA.dll' if draw_mode else RESOURCES/'FNA.dll','FNA.dll')
    original = copy(RESOURCES / 'Terraria.exe', 'Terraria.exe')
    copy(STEAM / 'steamapps/common/tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll', 'System.Security.Permissions.dll')
    copy(TOOLS / 'runtime/Probe.runtimeconfig.json', 'NightProbe.runtimeconfig.json')
    meta = {}
    for name in ('assets.json', 'npc-all-primary-assets.json'):
        meta.update(json.loads((ROOT.parent / 'original-client-asset-bootstrap-audit' / name).read_text()))
    meta.update({'Images/'+k:v for k,v in json.loads((ROOT/'gore-assets.json').read_text()).items()})
    for id in (2,3):
        item = meta[f'Images/NPC_{id}']
        if sha(Path(item['path'])) != item['sha256']:
            raise RuntimeError('NPC texture metadata drift')
    metadata = run / 'assets.json'
    exclusive(metadata, json.dumps(meta).encode())
    home = run / 'home'; home.mkdir()
    blocked = [Path.home() / 'Library/Application Support/Terraria', Path.home() / 'Documents/My Games/Terraria']
    profile = run / 'private.sb'
    exclusive(profile, ('(version 1)\n(allow default)\n(deny file-write*)\n' +
        f'(allow file-write* (subpath {json.dumps(str(run))}) (literal "/dev/null"))\n' +
        '\n'.join(f'(deny file-read* (subpath {json.dumps(str(p))}))' for p in blocked)).encode())
    env = {'PATH':'/usr/bin:/bin','HOME':str(home),'TMPDIR':str(home),'DOTNET_CLI_HOME':str(home),'DOTNET_CLI_TELEMETRY_OPTOUT':'1','DOTNET_EnableDiagnostics':'0','SDL_VIDEODRIVER':'dummy','SDL_AUDIODRIVER':'dummy'}
    invocations = []
    def invoke(*a):
        args = ['/usr/bin/sandbox-exec','-f',str(profile),str(regular(DOTNET/'dotnet')),*map(str,a)]
        result = subprocess.run(args,cwd=run,env=env,capture_output=True,text=True,timeout=240,stdin=subprocess.DEVNULL)
        invocations.append(dict(args=args,exitCode=result.returncode,stdout=result.stdout,stderr=result.stderr))
        exclusive(run / f'command-{len(invocations)}.json',json.dumps(invocations[-1],indent=2).encode())
        if result.returncode:
            raise RuntimeError((result.stdout+result.stderr)[-4500:])
        print(result.stdout[-1200:],flush=True)
    refs = [f'-r:{regular(f)}' for f in sorted(RUNTIME.glob('*.dll'))]
    source = copy(ROOT/'NightProbe.cs','NightProbe.cs')
    copy(ROOT/'capture.py','capture.py')
    copy(ROOT/'safeio.py','safeio.py')
    invoke(TOOLS/'toolchain/tasks/netcore/bincore/csc.dll','-nologo','-noconfig','-nostdlib','-target:exe',f'-out:{run/"NightProbe.dll"}',f'-r:{fna}',*refs,source)
    if len(sys.argv)>1 and 'audio' in sys.argv[1]:
        cecil=copy(TOOLS/'compiler/Mono.Cecil.dll','Mono.Cecil.dll')
        patch=copy(ROOT/'AudioPatch.cs','AudioPatch.cs')
        copy(TOOLS/'runtime/Probe.runtimeconfig.json','AudioPatch.runtimeconfig.json')
        invoke(TOOLS/'toolchain/tasks/netcore/bincore/csc.dll','-nologo','-noconfig','-nostdlib','-target:exe',f'-out:{run/"AudioPatch.dll"}',f'-r:{cecil}',*refs,patch)
        invoke(run/'AudioPatch.dll',run/'NightProbe.dll',fna,run/'audio-FNA.dll')
        (run/'audio-FNA.dll').replace(fna)
    invoke(run/'NightProbe.dll',run/'native.json',metadata,sha(original),sys.argv[1] if len(sys.argv)>1 else 'update')
    exclusive(run/'host-receipt.json',json.dumps({
        'originalExe':sha(original),'hostSource':sha(source),'hostDll':sha(run/'NightProbe.dll'),
        'runtimeFna':sha(fna),'metadata':sha(metadata),'native':sha(run/'native.json'),
        'gameMethodsRewritten':False,'physicalGpu':False,'physicalAudio':False,
        'audioDeviceRecording':len(sys.argv)>1 and 'audio' in sys.argv[1],
        'captureCameraProjection':draw_mode},indent=2).encode())
    print(run/'native.json')

if __name__ == '__main__':
    with private_run('night') as (run,_):
        print(run, flush=True)
        capture(run)
