from pathlib import Path
import hashlib,json,os,subprocess
ROOT=Path.cwd();HERE=ROOT/'.lake/forest-desktop-integration/pickup-dust-client';OUT=HERE/'caller-negatives2';OUT.mkdir(exist_ok=False)
source=(ROOT/'Lean4Terria/OriginalSession.lean').read_text()
rsp=(HERE/'build/Replay.rsp').read_text()
original=str(ROOT/'.lake/build/ir/Lean4Terria/OriginalSession.c.o.export');assert rsp.count(original)==1
cases=json.loads((HERE/'client-replay-20261119-105714-17371/results.json').read_text())
case=next(r for r in cases if r['scenario']=='client_pick_water-real-client-audio-on');assert case['exitCode']==0
trace=HERE/'client-replay-20261119-105714-17371'/(Path(case['run']).name+'-declared.json')
mutations=[('omit-pickup-context','(state.refreshInventory.beginMove input).grabItems selected (client.bind (·.tileHitContext))','(state.refreshInventory.beginMove input).grabItems selected none'),('lose-pickup-request','pickupSoundRequests := pickupSoundRequests.push request','pickupSoundRequests := pickupSoundRequests')]
results=[]
for name,old,new in mutations:
 assert source.count(old)==1,(name,source.count(old))
 d=OUT/name;(d/'src/Lean4Terria').mkdir(parents=True)
 src=d/'src/Lean4Terria/OriginalSession.lean';src.write_text(source.replace(old,new,1))
 c=d/'OriginalSession.c';obj=d/'OriginalSession.o';exe=d/'replay';response=d/'Replay.rsp';response.write_text(rsp.replace(original,str(obj),1))
 setup=d/'Session.setup.json';setup.write_bytes((ROOT/'.lake/build/ir/Lean4Terria/OriginalSession.setup.json').read_bytes())
 cmds=[['lake','env','lean','--setup',str(setup),'-c',str(c),'-o',str(d/'OriginalSession.olean'),str(src)],['lake','env','leanc','-O3','-c',str(c),'-o',str(obj),'-mmacosx-version-min=15.0'],['lake','env','leanc','-o',str(exe),'@'+str(response),'-mmacosx-version-min=15.0']]
 env=dict(os.environ,LEAN_CC='/usr/bin/clang')
 built=True
 for i,cmd in enumerate(cmds):
  with (d/f'build-{i}.log').open('w') as log:r=subprocess.run(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
  if r.returncode:built=False;break
 row={'name':name,'compiledAndLinked':built,'sourceSha256':hashlib.sha256(src.read_bytes()).hexdigest(),'commands':cmds}
 if built:
  with (d/'runtime.log').open('w') as log:r=subprocess.run([str(exe),str(Path(case['run'])/'world.wld'),str(trace)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
  text=(d/'runtime.log').read_text();row.update(exitCode=r.returncode,firstDifference=text.splitlines()[0] if text else '',executableSha256=hashlib.sha256(exe.read_bytes()).hexdigest(),detected=r.returncode!=0 and 'MISMATCH tick 51' in text)
 else:row['detected']=False
 results.append(row);(OUT/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(name,row['compiledAndLinked'],row['detected'],flush=True)
assert all(r['compiledAndLinked'] and r['detected'] for r in results),results
