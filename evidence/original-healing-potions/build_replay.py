"""Compile the formal Lean modules and link the replay entirely in this private directory (never the shared Lake).
Usage: build_replay.py [native.json]   (a native capture, optional: runs the replay after linking)"""
from pathlib import Path
import os,subprocess,json,hashlib,sys
BASE=Path(__file__).resolve().parents[2]; ROOT=Path(__file__).resolve().parent
LIB=ROOT/'build/lib'; IR=ROOT/'build/ir'; BIN=ROOT/'build/bin'
for p in [LIB,IR,BIN]:p.mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env['LEAN_PATH']=str(LIB);env.pop('LEAN_CC',None)
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
seen=set();active=[];order=[]
def visit(m):
 if m in seen:return
 if m in active:raise RuntimeError('cycle: '+' -> '.join(active+[m]))
 p=BASE/(m.replace('.','/')+'.lean');assert p.is_file(),p
 active.append(m)
 for line in p.read_text().splitlines():
  if line.startswith('import '):
   for dep in line.split()[1:]:
    if dep.startswith('Lean4Terria.'):visit(dep)
 active.pop();seen.add(m);order.append(m)
visit('Lean4Terria.OriginalHealingPotions')
receipt={'environment':{'LEAN_PATH':str(LIB),'LEAN_CC':'unset; toolchain bundled compiler'},'modules':[],'commands':[]}
def run(cmd,log):
 receipt['commands'].append([str(s) for s in cmd]);(ROOT/'build-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 with log.open('w') as f:subprocess.run(cmd,cwd=BASE,env=env,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=900)
only_target=len(sys.argv)>1 and sys.argv[1]=='--module-only'
for m in order:
 source=BASE/(m.replace('.','/')+'.lean');relative=m.replace('.','/')
 output=LIB/(relative+'.olean');c=IR/(relative+'.c');obj=IR/(relative+'.o')
 output.parent.mkdir(parents=True,exist_ok=True);c.parent.mkdir(parents=True,exist_ok=True)
 before=hashfile(source)
 if output.exists() and obj.exists() and m!='Lean4Terria.OriginalHealingPotions' and json.loads((ROOT/'build-receipt.json').read_text() if (ROOT/'build-receipt.json').exists() else '{"modules":[]}').get('hashes',{}).get(m)==before:
  receipt['modules'].append({'module':m,'source':str(source.relative_to(BASE)),'sha256':before,'olean':str(output.relative_to(ROOT)),'object':str(obj.relative_to(ROOT)),'reused':True});continue
 run(['lean','-o',str(output),'-c',str(c),str(source)],ROOT/(m+'.lean-build.log'))
 run(['leanc','-O2','-c',str(c),'-o',str(obj)],ROOT/(m+'.c-build.log'))
 assert hashfile(source)==before,'source drift while compiling '+m
 receipt['modules'].append({'module':m,'source':str(source.relative_to(BASE)),'sha256':before,'olean':str(output.relative_to(ROOT)),'object':str(obj.relative_to(ROOT))})
 print('COMPILED FORMAL',m,flush=True)
receipt['hashes']={m['module']:m['sha256'] for m in receipt['modules']}
(ROOT/'build-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
if only_target:sys.exit(0)
replay=ROOT/'Replay.lean';c=IR/'Replay.c'
run(['lean','-o',str(LIB/'Replay.olean'),'-c',str(c),str(replay)],ROOT/'replay-lean-build.log')
run(['leanc','-O2',str(c),*[str(IR/(m.replace('.','/')+'.o')) for m in order],'-o',str(BIN/'healing-potions-replay')],ROOT/'replay-link.log')
receipt['replay']={'source':str(replay.relative_to(ROOT)),'sha256':hashfile(replay),'binary':'build/bin/healing-potions-replay','binarySha256':hashfile(BIN/'healing-potions-replay')}
(ROOT/'build-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('LINKED',BIN/'healing-potions-replay',flush=True)
if len(sys.argv)>1:
 run([str(BIN/'healing-potions-replay'),str(Path(sys.argv[1]).resolve())],ROOT/'formal-replay.log')
 print((ROOT/'formal-replay.log').read_text(),end='')
