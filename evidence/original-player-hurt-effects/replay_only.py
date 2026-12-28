from pathlib import Path
import json,hashlib,os,subprocess
base=Path.cwd();r=Path(__file__).resolve().parent;receipt=json.loads((r/'build-receipt.json').read_text());env=os.environ.copy();env['LEAN_PATH']=str(r/'build/lib');env.pop('LEAN_CC',None)
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for m in receipt['modules']:assert h(base/m['source'])==m['sha256']
c=r/'build/ir/Replay.c';binary=r/'build/bin/hurt-effects-replay'
commands=[['lean','-o',str(r/'build/lib/Replay.olean'),'-c',str(c),str(r/'Replay.lean')],['leanc','-O2',str(c),*[str(r/m['object']) for m in receipt['modules']],'-o',str(binary)],[str(binary),str(r/'blood-sg1o_2sq/native.json'),str(r/'hurt-q2x50h6l/native.json')]]
for cmd,name in zip(commands,['replay-lean-build.log','replay-link.log','formal-replay.log']):
 with (r/name).open('w') as f:subprocess.run(cmd,cwd=base,env=env,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=120)
(r/'replay-build-receipt.json').write_text(json.dumps({'commands':commands,'modules':receipt['modules'],'replaySha256':h(r/'Replay.lean'),'binarySha256':h(binary)},indent=2)+'\n')
print((r/'formal-replay.log').read_text(),end='')
