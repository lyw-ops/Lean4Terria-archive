from pathlib import Path
import json,hashlib,os,subprocess
base=Path.cwd();r=Path(__file__).resolve().parent;receipt=json.loads((r/'build-receipt.json').read_text());env=os.environ.copy();env['LEAN_PATH']=str(r/'build/lib');env.pop('LEAN_CC',None)
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
owned={"Lean4Terria/OriginalNpcCombatText.lean","Lean4Terria/OriginalStarterMelee.lean","Lean4Terria/OriginalTownCombat.lean","Lean4Terria/OriginalForestGuideArrow.lean","Lean4Terria/OriginalForestBird.lean"}
for m in receipt['modules']:
 path=base/m['source']
 if m['source'] not in owned:assert h(path)==m['sha256'],str(path)
 elif h(path)!=m['sha256']:
  c=r/'build/ir'/Path(m['source']).with_suffix('.c');obj=r/m['object'];out=r/m['olean']
  for cmd in [['lean','-o',str(out),'-c',str(c),str(path)],['leanc','-O2','-c',str(c),'-o',str(obj)]]:
   log=r/(Path(m['source']).stem+'.incremental.log')
   with log.open('w') as f:subprocess.run(cmd,cwd=base,env=env,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=120)
  m['sha256']=h(path)
(r/'build-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
c=r/'build/ir/Replay.c';binary=r/'build/bin/npc-combat-text-replay'
commands=[['lean','-o',str(r/'build/lib/Replay.olean'),'-c',str(c),str(r/'Replay.lean')],['leanc','-O2',str(c),*[str(r/m['object']) for m in receipt['modules']],'-o',str(binary)],[str(binary),str(r/'npc-text-cpz4of3h/native.json'),str(r/'npc-text-iarpm4lq/native.json'),str(r/'npc-text-l1t5ksfe/native.json')]]
for cmd,name in zip(commands,['replay-lean-build.log','replay-link.log','formal-replay.log']):
 with (r/name).open('w') as f:subprocess.run(cmd,cwd=base,env=env,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=120)
(r/'replay-build-receipt.json').write_text(json.dumps({'commands':commands,'modules':receipt['modules'],'replaySha256':h(r/'Replay.lean'),'binarySha256':h(binary)},indent=2)+'\n')
print((r/'formal-replay.log').read_text(),end='')
