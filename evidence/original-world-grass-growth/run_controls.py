"""Compiled negative controls: mutate the formal module, compile+link a replay in a private dir, expect a runtime rejection."""
from pathlib import Path
import os,json,hashlib,subprocess,shutil,time,sys
base=Path(__file__).resolve().parents[2];root=Path(__file__).resolve().parent
name_='Lean4Terria/OriginalWorldGrassGrowth.lean';source=(base/name_).read_text()
native=Path((root/'FINAL-NATIVE.txt').read_text().strip()).resolve()
C=[
 ('enclosed-initially-false','let mut enclosed := true','let mut enclosed := false'),
 ('lava-exception-ignores-lava','if n.lava && n.liquid > 0 then','if n.liquid > 0 then'),
 ('exposure-ignores-solidity','if !(n.active && t.solid n.type) then enclosed := false','if !n.active then enclosed := false'),
 ('clearable-gate-dropped','if !t.clearable c.type then return s','if false then return s'),
 ('underground-gate-dropped','Float.ofInt j < w.worldSurface || dirt != 0 || w.growGrassUnderground','Float.ofInt j < w.worldSurface || dirt != 0'),
 ('neighbourhood-x-too-small','let x1 := min (i + 2) (w.width : Int)','let x1 := min (i + 1) (w.width : Int)'),
 ('frame-without-reset','  s := s.frame i j true\n  -- flag2','  s := s.frame i j false\n  -- flag2'),
 ('color-cache-fullbright-lost','invisible := color.invisible } }\n  -- recursion','invisible := false } }\n  -- recursion'),
 ('recursion-depth-limit-1','repeatSpread && s.grassSpread < 1000','repeatSpread && s.grassSpread < 1'),
 ('grassSpread-not-restored','s := { s with grassSpread := s.grassSpread - 1 }','s := s'),
 ('plant-roll-range-11','s.rng.next 0 12','s.rng.next 0 11'),
 ('plant-roll-hit-1','if roll == 0 then','if roll == 1 then'),
 ('single-spread-call','for _ in [0:2] do','for _ in [0:1] do'),
 ('scan-any-active-neighbour','if n.active && n.type == 0 then','if n.active then'),
 ('scan-second-frame-dropped','if (s.world.cell x y).type == 2 then s := s.frame x y true','if false then s := s.frame x y true'),
 ('scan-includes-centre','!(x == i && y == j)','true'),
 ('growth-margin-5','if !w.inWorld i j 10 then return s\n  let ty','if !w.inWorld i j 5 then return s\n  let ty'),
 ('spread-margin-9','if !w.inWorld i j 10 then return s\n  let c := w.cell i j','if !w.inWorld i j 9 then return s\n  let c := w.cell i j'),
 ('scan-colour-from-default','let color := s.world.blockColor i j','let color : ColorCache := {}'),
 ('scan-y-inclusive','while y < maxJ do','while y ≤ maxJ do'),
 ('underground-runs-surface','  if underground then\n    if ty == 23','  if false then\n    if ty == 23'),
 ('walls-draw-range','let (dx, rng) := s.rng.next (-2) 3','let (dx, rng) := s.rng.next (-2) 2'),
 ('walls-y-offset-uses-dx','let ny := y + dy','let ny := y + dx'),
 ('walls-hallow-wall-66-dropped','|| wl == 65 || wl == 66 || wl == 68','|| wl == 65 || wl == 68'),
 ('walls-found-range-exclusive','while xi ≤ x + range do','while xi < x + range do'),
 ('place-wrong-type','.placeTile i minJ 3 true false','.placeTile i minJ 4 true false'),
 ('tree-forest-on-grass-not-exempt','!(above.type == 5 && grass == 2)','true'),
]
receipt=json.loads((root/'build-receipt.json').read_text());deps=[m for m in receipt['modules'] if m['module']!='Lean4Terria.OriginalWorldGrassGrowth']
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
  run(['lean','-o',lib/'Lean4Terria/OriginalWorldGrassGrowth.olean','-c',c,name_],r/'lean.log',cwd=src);run(['leanc','-O2','-c',c,'-o',obj],r/'c.log')
  binary=r/'replay';run(['leanc','-O2',root/'build/ir/Replay.c',*[root/m['object'] for m in deps],obj,'-o',binary],r/'link.log')
 except RuntimeError as e:
  results.append({'name':name,'label':label,'status':'BUILD-FAILED','detail':str(e)});print('BUILD-FAILED',name,label,flush=True);(root/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n');continue
 result=run([binary,native],r/'replay.log',check=False);text=(r/'replay.log').read_text();fails=[l for l in text.splitlines() if 'uncaught exception:' in l]
 status='DETECTED' if result.returncode!=0 and fails else 'SURVIVED'
 results.append({'name':name,'label':label,'status':status,'from':old,'to':new,'returncode':result.returncode,'firstDifference':fails[0][:300] if fails else None,'mutantSourceSha256':hashfile(src/name_),'binarySha256':hashfile(binary)})
 print(status,name,label,flush=True);(root/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n')
print('DONE',sum(r['status']=='DETECTED' for r in results),'detected of',len(results),flush=True)
