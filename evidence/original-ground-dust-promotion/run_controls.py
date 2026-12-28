"""Mutate exact formal module snapshots; compile, link, and execute each privately."""
from pathlib import Path
import os,subprocess,json,hashlib,time,sys,shutil
BASE=Path.cwd();ROOT=Path(__file__).resolve().parent; OLD=BASE/'.lake/original-ground-dust-lifecycle'
POSLIB=ROOT/'build/lib';POSIR=ROOT/'build/ir'
mutations=json.loads((OLD/'controls/mutations.json').read_text()); results=[]
formal=['Lean4Terria/OriginalCombat/Dust.lean','Lean4Terria/OriginalBasicDustDraw.lean']
source={name:(BASE/name).read_text() for name in formal}
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sysroot=Path(subprocess.check_output(['lean','--print-prefix'],text=True).strip())
fixedObjects=[POSIR/(m.replace('.','/')+'.o') for m in ['Lean4Terria.OriginalWorld','Lean4Terria.OriginalCollision','Lean4Terria.UnifiedRandom','Lean4Terria.OriginalForestChatLayout']]
for mutation in mutations:
 if len(sys.argv)>1 and mutation['name'] not in sys.argv[1:]:continue
 started=time.monotonic();label=mutation['name'];r=ROOT/'controls'/label
 src=r/'src';lib=r/'lib';ir=r/'ir';ir.mkdir(parents=True,exist_ok=True)
 for dep in POSLIB.rglob('*'):
  if dep.is_file():
   target=lib/dep.relative_to(POSLIB);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(dep,target)
 env=os.environ.copy();env['LEAN_PATH']=str(lib);env.pop('LEAN_CC',None)
 commands=[]
 def run(cmd,log,cwd,check=True):
  commands.append([str(a) for a in cmd])
  with log.open('w') as f:
   p=subprocess.run([str(a) for a in cmd],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=120)
  if check and p.returncode:raise RuntimeError(label+' failed compile/link: '+str(log))
  return p
 targets=[p for p,s in source.items() if mutation['from'] in s];assert len(targets)==1,targets
 for name,text in source.items():
  if name==targets[0]:
   assert text.count(mutation['from'])==1
   text=text.replace(mutation['from'],mutation['to'])
  p=src/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
 # Canonical module names are preserved by compiling from this variant's source root.
 objects=[]
 for name in formal:
  p=src/name;relative=Path(name).with_suffix('');olean=lib/relative.with_suffix('.olean');c=ir/relative.with_suffix('.c');obj=ir/relative.with_suffix('.o')
  olean.parent.mkdir(parents=True,exist_ok=True);c.parent.mkdir(parents=True,exist_ok=True)
  run(['lean','-o',olean,'-c',c,p],r/(p.stem+'-lean.log'),src)
  run(['leanc','-O2','-c',c,'-o',obj],r/(p.stem+'-c.log'),src)
  objects.append(obj)
 replay=ROOT/'ReplayFormal.lean';c=ir/'ReplayFormal.c';replayOlean=lib/'ReplayFormal.olean'
 run(['lean','-o',replayOlean,'-c',c,replay],r/'replay-lean.log',BASE)
 binary=r/'replay'
 run(['leanc','-O2','-leanshared',c,*fixedObjects,*objects,'-Wl,-rpath,'+str(sysroot/'lib/lean'),'-o',binary],r/'replay-link.log',BASE)
 execution=run([binary,OLD/'ground-nqem0atc/native.json'],r/'replay.log',BASE,check=False)
 text=(r/'replay.log').read_text();rejects=[line for line in text.splitlines() if line.startswith('FIRST DIFFERENCE ') or 'alpha-matrix' in line]
 assert execution.returncode!=0 and rejects and ': error:' not in text,(label,text[-1000:])
 record={**mutation,'mutatedFormalFile':targets[0],'compiled':True,'linked':True,'returncode':execution.returncode,'firstDifference':rejects[0],'binarySha256':hashfile(binary),'sourceSha256':{n:hashfile(src/n) for n in formal},'commands':commands,'seconds':round(time.monotonic()-started,3)}
 (r/'receipt.json').write_text(json.dumps(record,indent=2)+'\n');results.append(record)
 (ROOT/'controls/results.json').write_text(json.dumps(results,indent=2)+'\n')
 print('KILLED',label,mutation['label'],flush=True)
print('PASS',len(results),'formal-source mutants compiled, linked and rejected at runtime',flush=True)
