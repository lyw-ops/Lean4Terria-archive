from pathlib import Path
import subprocess,os,json,hashlib
r=Path(__file__).resolve().parent;out=r/'build-stream';p=Path(subprocess.check_output(['lean','--print-prefix'],text=True).strip());env=dict(os.environ,LEAN_PATH=str(out/'lib'),LEAN_CC='/usr/bin/clang')
commands=[[p/'bin/lean','--root='+str(Path.cwd()),'-c',out/'ir/Replay.c','-o',out/'lib/Replay.olean',r/'Replay.lean'],[p/'bin/leanc','-O3','-c',out/'ir/Replay.c','-o',out/'ir/Replay.o','-mmacosx-version-min=15.0'],[p/'bin/leanc','-leanshared','-o',out/'Replay',*sorted((out/'ir').rglob('*.o')),'-L',p/'lib','-Wl,-rpath,'+str(p/'lib/lean'),'-mmacosx-version-min=15.0']]
with (r/'replay-recompile.log').open('w') as log:
 for c in commands:subprocess.run(list(map(str,c)),env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
(r/'replay-receipt.json').write_text(json.dumps(dict(commands=[list(map(str,c)) for c in commands],source=h(r/'Replay.lean'),binary=h(out/'Replay'),objects={str(f.relative_to(r)):h(f) for f in sorted((out/'ir').rglob('*.o'))}),indent=2)+'\n')
