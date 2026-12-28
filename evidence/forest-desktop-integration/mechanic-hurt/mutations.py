from pathlib import Path
import json, os, subprocess
repo=Path.cwd()
root=repo/'.lake/forest-desktop-integration/mechanic-hurt'
source=(repo/'Lean4Terria/OriginalCombat.lean').read_text()
mutations=[('discard-npc-drops','npcDrops := state.npcDrops ++ hit.drops','npcDrops := state.npcDrops','session-3246-566-we0vqksp'),
 ('discard-regen-counter','.boundMechanic next.bound.bound next.bound.friendlyRegen','.boundMechanic next.bound.bound 0','session-3246-566-j2c9tr2s')]
rsp=(root/'SessionReplay.rsp').read_text()
obj=str(repo/'.lake/build/ir/Lean4Terria/OriginalCombat.c.o.export')
assert obj in rsp
results=[]
for name,old,new,trace in mutations:
 assert source.count(old)==1,(name,source.count(old))
 d=root/'mutations'/name;d.mkdir(parents=True,exist_ok=True)
 lean=d/'OriginalCombat.lean';lean.write_text(source.replace(old,new))
 env=dict(os.environ,LEAN_CC='/usr/bin/clang')
 with (d/'build.log').open('w') as log:
  subprocess.run(['lake','env','lean','--setup',str(repo/'.lake/build/ir/Lean4Terria/OriginalCombat.setup.json'),'-c',str(d/'OriginalCombat.c'),'-o',str(d/'OriginalCombat.olean'),str(lean)],env=env,check=True,stdout=log,stderr=subprocess.STDOUT)
  subprocess.run(['lake','env','leanc','-O3','-c',str(d/'OriginalCombat.c'),'-o',str(d/'OriginalCombat.o'),'-mmacosx-version-min=15.0'],env=env,check=True,stdout=log,stderr=subprocess.STDOUT)
  (d/'probe.rsp').write_text(rsp.replace(obj,str(d/'OriginalCombat.o'),1))
  subprocess.run(['lake','env','leanc','-o',str(d/'replay'),'@'+str(d/'probe.rsp'),'-mmacosx-version-min=15.0'],env=env,check=True,stdout=log,stderr=subprocess.STDOUT)
 with (d/'replay.log').open('w') as log:
  r=subprocess.run([str(d/'replay'),str(root/trace/'dungeon.wld'),str(root/trace/'native.json')],stdout=log,stderr=subprocess.STDOUT,timeout=120)
 text=(d/'replay.log').read_text()
 assert r.returncode!=0 and 'uncaught exception:' in text,(name,r.returncode,text)
 first=next(line for line in text.splitlines() if 'uncaught exception:' in line)
 results.append(dict(name=name,compiled=True,detected=True,firstDifference=first))
 print('DETECTED',name,first,flush=True)
(root/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
