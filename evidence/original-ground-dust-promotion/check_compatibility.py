"""Read-only source compatibility build of existing specialized dust consumers."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess
base=Path.cwd();root=Path(__file__).resolve().parent;lib=root/'compat/lib';lib.mkdir(parents=True,exist_ok=True)
for p in (root/'build/lib').rglob('*'):
 if p.is_file():
  target=lib/p.relative_to(root/'build/lib');target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
env=os.environ.copy();env['LEAN_PATH']=str(lib);env.pop('LEAN_CC',None)
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
seen=set();active=[];order=[]
def visit(m):
 if m in seen:return
 assert m not in active,'import cycle '+str(active+[m])
 active.append(m);p=base/(m.replace('.','/')+'.lean')
 for line in p.read_text().splitlines():
  if line.startswith('import '):
   for d in line.split()[1:]:
    if d.startswith('Lean4Terria.'):visit(d)
 active.pop();seen.add(m);order.append(m)
roots=['Lean4Terria.OriginalHeldItemLight','Lean4Terria.OriginalDarkCaster','Lean4Terria.OriginalManaRefillEffects','Lean4Terria.OriginalForestGuideArrow']
for m in roots:visit(m)
receipt={'roots':roots,'LEAN_PATH':str(lib),'compiled':[],'reusedPositive':[]}
positive={r['module']:r['sha256'] for r in json.loads((root/'build-receipt.json').read_text())['modules']}
for m in order:
 p=base/(m.replace('.','/')+'.lean');before=hashfile(p)
 if m in positive:
  assert before==positive[m];receipt['reusedPositive'].append(m);continue
 out=lib/(m.replace('.','/')+'.olean');out.parent.mkdir(parents=True,exist_ok=True)
 log=root/'compat'/(m+'.log')
 with log.open('w') as f:subprocess.run(['lean','-o',str(out),str(p)],env=env,cwd=base,stdout=f,stderr=subprocess.STDOUT,timeout=120,check=True)
 assert before==hashfile(p),'source changed '+m
 receipt['compiled'].append({'module':m,'sha256':before});(root/'compatibility-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print('COMPILED COMPAT',m,flush=True)
(root/'compatibility-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS',len(order),'modules; old specialized consumers compile unchanged',flush=True)
