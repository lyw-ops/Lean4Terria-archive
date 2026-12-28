"""Compiled negative controls: mutate the formal module, compile+link a replay in a private dir, expect a runtime rejection."""
from pathlib import Path
import os,json,hashlib,subprocess,shutil,time,sys
base=Path(__file__).resolve().parents[2];root=Path(__file__).resolve().parent
name_='Lean4Terria/OriginalBestiaryProgress.lean';source=(base/name_).read_text()
native=Path((root/'FINAL-NATIVE.txt').read_text().strip()).resolve()
C=[
 ('quick-unlock-on-zero-kills','if quick && kills > 0 then 4','if quick && kills ≥ 0 then 4'),
 ('half-threshold-exclusive','else if kills ≥ half then 3','else if kills > half then 3'),
 ('fifth-threshold-exclusive','else if kills ≥ fifth then 2','else if kills > fifth then 2'),
 ('one-kill-needs-two','else if kills ≥ 1 then 1','else if kills ≥ 2 then 1'),
 ('full-unlock-exclusive','if kills ≥ needed then 4','if kills > needed then 4'),
 ('critter-uses-chats','if t.sights.contains id then 4 else 0\n\n/-- `Provider','if t.chats.contains id then 4 else 0\n\n/-- `Provider'),
 ('town-uses-sights','| .town id => if t.chats.contains id then 4 else 0','| .town id => if t.sights.contains id then 4 else 0'),
 ('gold-without-collection-check','else if Database.goldCreditIds.any (fun id => critterState t id > 0) then best else 0','else best'),
 ('gold-own-state-ignored','(if g > 0 then g else 0)','0'),
 ('highest-takes-minimum','if acc < st then st else acc','if acc > st then st else acc'),
 ('salamander-always-included','  if included then state','  if true then state'),
 ('salamander-lowest-init-3','let mut lowest := 4','let mut lowest := 3'),
 ('salamander-lowest-takes-max','if lowest > st then lowest := st','if lowest < st then lowest := st'),
 ('salamander-credit-negated','row.any fun n => creditOf n == id','row.any fun n => creditOf n != id'),
 ('cavern-equal-kinds-allowed','while first == second do','while false do'),
 ('cavern-range-494-497','(494, 496)','(494, 497)'),
 ('cavern-range-496-499','(496, 498)','(496, 499)'),
 ('cavern-second-row-uses-first','let kind := if i == 1 then second else first','let kind := first'),
 ('empty-report-zero','if r.total == 0 then 1 else','if r.total == 0 then 0 else'),
 ('percent-off-by-one','Float32.ofNat r.amount / Float32.ofNat r.total','Float32.ofNat r.amount / (Float32.ofNat r.total + 1)'),
 ('drop-first-entry','Database.entries.foldl (fun acc p','(Database.entries.extract 1 Database.entries.size).foldl (fun acc p'),
 ('duplicate-kill-keeps-first','| some i => t := { t with kills := t.kills.set! i (name, kills) }','| some _ => t := t'),
 ('kills-read-unsigned','pure (if v ≥ 2 ^ 31 then (v : Int) - 2 ^ 32 else (v : Int))','pure (v : Int)'),
 ('string-length-7bit-wrong','len := len + (b.toNat % 128) * 2 ^ shift','len := len + (b.toNat % 127) * 2 ^ shift'),
 ('count-uses-total-minus-one','let amount := Database.entries.foldl (fun acc p => if unlockState t cavern p > 0 then acc + 1 else acc) 0','let amount := Database.entries.foldl (fun acc p => if unlockState t cavern p > 1 then acc + 1 else acc) 0'),
]
receipt=json.loads((root/'build-receipt.json').read_text());deps=[m for m in receipt['modules'] if m['module']!='Lean4Terria.OriginalBestiaryProgress']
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
  run(['lean','-o',lib/'Lean4Terria/OriginalBestiaryProgress.olean','-c',c,name_],r/'lean.log',cwd=src);run(['leanc','-O2','-c',c,'-o',obj],r/'c.log')
  binary=r/'replay';run(['leanc','-O2',root/'build/ir/Replay.c',*[root/m['object'] for m in deps],obj,'-o',binary],r/'link.log')
 except RuntimeError as e:
  results.append({'name':name,'label':label,'status':'BUILD-FAILED','detail':str(e)});print('BUILD-FAILED',name,label,flush=True);(root/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n');continue
 result=run([binary,native,root/'fixtures.json'],r/'replay.log',check=False);text=(r/'replay.log').read_text();fails=[l for l in text.splitlines() if 'uncaught exception:' in l]
 status='DETECTED' if result.returncode!=0 and fails else 'SURVIVED'
 results.append({'name':name,'label':label,'status':status,'from':old,'to':new,'returncode':result.returncode,'firstDifference':fails[0][:300] if fails else None,'mutantSourceSha256':hashfile(src/name_),'binarySha256':hashfile(binary)})
 print(status,name,label,flush=True);(root/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n')
print('DONE',sum(r['status']=='DETECTED' for r in results),'detected of',len(results),flush=True)
