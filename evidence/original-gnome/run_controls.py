"""Compiled negative controls: mutate the formal module, compile+link a replay in a private dir, expect a runtime rejection."""
from pathlib import Path
import os,json,hashlib,subprocess,shutil,time,sys
base=Path(__file__).resolve().parents[2];root=Path(__file__).resolve().parent
name_='Lean4Terria/OriginalGnome.lean';source=(base/name_).read_text()
native=Path((root/'FINAL-NATIVE.txt').read_text().strip()).resolve()
C=[
 ('living-tree-day-wall-rule-dropped','if c.remixWorld || c.waterTile then return none\n  if c.dayTime && c.wallAtTile == 0 then return none','if c.remixWorld || c.waterTile then return none'),
 ('living-tree-luck-x2','(c.gnomeChance * 3)','(c.gnomeChance * 2)'),
 ('living-tree-count-compare-ge','if count > roll then return none','if count ≥ roll then return none'),
 ('living-tree-needs-no-tree','if !c.livingTree || c.eclipse || c.bloodMoon then return none','if c.eclipse || c.bloodMoon then return none'),
 ('check-day-wall-rule-dropped','if c.dayTime && c.wallAtTile == 0 then return false\n  let w := c.wallAtTile','let w := c.wallAtTile'),
 ('check-upper-height-dropped','if Float.ofInt c.y < low || Float.ofInt c.y > high then return false','if Float.ofInt c.y < low then return false'),
 ('check-lower-height-factor','c.worldSurface * 0.800000011920929','c.worldSurface * 0.75'),
 ('check-wall-196-199-short','(196 ≤ w && w ≤ 199)','(196 ≤ w && w ≤ 198)'),
 ('check-count-compare-ge','if count > roll then return false','if count ≥ roll then return false'),
 ('check-luck-range-x3','rollLuck "Spawner::CheckToSpawnUndergroundGnomes IL_0018" c.gnomeChance','rollLuck "Spawner::CheckToSpawnUndergroundGnomes IL_0018" (c.gnomeChance * 3)'),
 ('check-allowed-ignores-zones','(!c.zoneCorrupt && !c.zoneCrimson && !c.waterTile)','(!c.waterTile)'),
 ('selection-order-swapped','if let some b ← livingTreeGnome ops c then return some b\n  undergroundGnome ops c','if let some b ← undergroundGnome ops c then return some b\n  livingTreeGnome ops c'),
 ('birth-x-offset-7','x := c.x * 16 + 8, y := c.y * 16 }\n\n/-- IL_74f1','x := c.x * 16 + 7, y := c.y * 16 }\n\n/-- IL_74f1'),
 ('check-eclipse-gate-dropped','if c.eclipse || c.bloodMoon then return false\n  if (← ops.rollLuck "Spawner::Check','if (← ops.rollLuck "Spawner::Check'),
 ('expert-damage-21','damage := 20, knockBackResist := 0.9','damage := 21, knockBackResist := 0.9'),
 ('expert-knockback-0.8','knockBackResist := 0.9 }','knockBackResist := 0.8 }'),
 ('classic-life-26','{ life := 25, lifeMax := 25,','{ life := 26, lifeMax := 25,'),
 ('time-left-936','timeLeft : Int := 937','timeLeft : Int := 936'),
 ('sprite-direction-1','spriteDirection : Int := -1','spriteDirection : Int := 1'),
]
receipt=json.loads((root/'build-receipt.json').read_text());deps=[m for m in receipt['modules'] if m['module']!='Lean4Terria.OriginalGnome']
sysroot=Path(subprocess.check_output(['lean','--print-prefix'],text=True).strip());results=[];hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for index,(label,old,new) in enumerate(C):
 count=source.count(old);name=f'Mutant{index:02}';r=root/'controls'/name
 if count!=1:
  results.append({'name':name,'label':label,'status':'PATTERN-NOT-UNIQUE','count':count});print('SKIP',name,label,count,flush=True);continue
 src=r/'src';lib=r/'lib';ir=r/'ir';ir.mkdir(parents=True,exist_ok=True);(src/'Lean4Terria').mkdir(parents=True,exist_ok=True)
 for p in (root/'build/lib').rglob('*'):
  if p.is_file():
   out=lib/p.relative_to(root/'build/lib');out.parent.mkdir(parents=True,exist_ok=True);subprocess.run(['/bin/cp','-c',str(p),str(out)],check=True)
 (src/name_).write_text(source.replace(old,new))
 env=os.environ.copy();env['LEAN_PATH']=str(lib);env.pop('LEAN_CC',None)
 def run(cmd,log,check=True,cwd=base):
  with log.open('w') as f:p=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=900)
  if check and p.returncode:raise RuntimeError('compile failure is not a negative: '+name+' '+str(log))
  return p
 try:
  c=ir/'M.c';obj=ir/'M.o'
  run(['lean','-o',lib/'Lean4Terria/OriginalGnome.olean','-c',c,name_],r/'lean.log',cwd=src);run(['leanc','-O2','-c',c,'-o',obj],r/'c.log')
  rc=ir/'Replay.c';run(['lean','-o',lib/'Replay.olean','-c',rc,root/'Replay.lean'],r/'replay-lean.log')
  binary=r/'replay';run(['leanc','-O2',rc,*[root/m['object'] for m in deps],obj,'-o',binary],r/'link.log')
 except RuntimeError as e:
  results.append({'name':name,'label':label,'status':'BUILD-FAILED','detail':str(e)});print('BUILD-FAILED',name,label,flush=True);(root/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n');continue
 result=run([binary,native],r/'replay.log',check=False);text=(r/'replay.log').read_text();fails=[l for l in text.splitlines() if 'uncaught exception:' in l or l.startswith('MISMATCH')]
 status='DETECTED' if result.returncode!=0 and fails else 'SURVIVED'
 results.append({'name':name,'label':label,'status':status,'from':old,'to':new,'returncode':result.returncode,'firstDifference':fails[0][:300] if fails else None,'mutantSourceSha256':hashfile(src/name_),'binarySha256':hashfile(binary)})
 print(status,name,label,flush=True);(root/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n')
print('DONE',sum(r['status']=='DETECTED' for r in results),'detected of',len(results),flush=True)
