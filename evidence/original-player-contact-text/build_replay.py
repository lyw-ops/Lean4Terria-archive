"""Compile formal Lean sources and link replay entirely in this private directory."""
from pathlib import Path
import os,subprocess,json,hashlib,re,sys
BASE=Path.cwd(); ROOT=Path(__file__).resolve().parent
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
for m in ['Lean4Terria.OriginalPlayerHurtText']:visit(m)
receipt={'environment':{'LEAN_PATH':str(LIB),'LEAN_CC':'unset; toolchain bundled compiler'},'modules':[],'commands':[]}
def run(cmd,log):
 receipt['commands'].append([str(s) for s in cmd]);(ROOT/'build-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 with log.open('w') as f:subprocess.run(cmd,cwd=BASE,env=env,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=120)
for m in order:
 source=BASE/(m.replace('.','/')+'.lean');relative=m.replace('.','/')
 output=LIB/(relative+'.olean');c=IR/(relative+'.c');obj=IR/(relative+'.o')
 output.parent.mkdir(parents=True,exist_ok=True);c.parent.mkdir(parents=True,exist_ok=True)
 before=hashfile(source)
 run(['lean','-o',str(output),'-c',str(c),str(source)],ROOT/(m+'.lean-build.log'))
 run(['leanc','-O2','-c',str(c),'-o',str(obj)],ROOT/(m+'.c-build.log'))
 assert hashfile(source)==before,'source drift while compiling '+m
 receipt['modules'].append({'module':m,'source':str(source.relative_to(BASE)),'sha256':before,'olean':str(output.relative_to(ROOT)),'object':str(obj.relative_to(ROOT))})
 print('COMPILED FORMAL',m,flush=True)
if len(sys.argv)>1 and sys.argv[1]=='modules':
 print('MODULES READY',flush=True);sys.exit(0)
replay=ROOT/'Replay.lean';c=IR/'Replay.c'
run(['lean','-o',str(LIB/'Replay.olean'),'-c',str(c),str(replay)],ROOT/'replay-lean-build.log')
run(['leanc','-O2',str(c),*[str(IR/(m.replace('.','/')+'.o')) for m in order],'-o',str(BIN/'player-contact-text-replay')],ROOT/'replay-link.log')
receipt['replay']={'source':str(replay.relative_to(ROOT)),'sha256':hashfile(replay),'binary':'build/bin/ground-dust-replay','binarySha256':hashfile(BIN/'player-contact-text-replay')}
(ROOT/'build-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('LINKED',BIN/'player-contact-text-replay',flush=True)
if len(sys.argv)>1:
 run([str(BIN/'player-contact-text-replay'),str(Path(sys.argv[1]).resolve())],ROOT/'formal-replay.log')
 print((ROOT/'formal-replay.log').read_text(),end='')
