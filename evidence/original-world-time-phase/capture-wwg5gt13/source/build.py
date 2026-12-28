"""Compile actual formal source into an entirely private Lean/C/link closure."""
from pathlib import Path
import hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
def build(out, replay=None, replacements=None):
 out=Path(out);lib=out/'lib';ir=out/'ir';lib.mkdir(parents=True,exist_ok=True);ir.mkdir(parents=True,exist_ok=True)
 env=dict(os.environ,LEAN_PATH=str(lib),LEAN_CC='/usr/bin/clang')
 prefix=Path(subprocess.check_output(['lean','--print-prefix'],cwd=ROOT,text=True).strip());lean=prefix/'bin/lean';leanc=prefix/'bin/leanc'
 names=['UnifiedRandom','OriginalSlimeRain','OriginalWorldWeather','OriginalWorld','OriginalForestClock','OriginalWorldTimePhase/Types','OriginalWorldTimePhase/Events','OriginalWorldTimePhase/Transitions','OriginalWorldTimePhase/Town','OriginalWorldTimePhase']
 objects=[];hashes={};commands=[]
 with (out/'build.log').open('w') as log:
  def call(cmd):
   commands.append(list(map(str,cmd)));log.write('$ '+' '.join(map(str,cmd))+'\n');log.flush()
   p=subprocess.run(list(map(str,cmd)),cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
   if p.returncode:raise RuntimeError('private compilation/link failed; see '+str(out/'build.log'))
  for name in names:
   src=(replacements or {}).get(name,ROOT/'Lean4Terria'/(name+'.lean'));src=Path(src)
   hashes[str(src.relative_to(ROOT))]=hashlib.sha256(src.read_bytes()).hexdigest()
   target=lib/'Lean4Terria'/(name+'.olean');target.parent.mkdir(parents=True,exist_ok=True)
   c=ir/(name+'.c');obj=ir/(name+'.o');c.parent.mkdir(parents=True,exist_ok=True)
   # --root fixes the logical module name while output paths stay private.
   if src.is_relative_to(ROOT/'Lean4Terria'):source_root=ROOT
   else:source_root=src.parents[1]
   call([lean,'--root='+str(source_root),'-o',target,'-c',c,src]);call([leanc,'-O3','-c',c,'-o',obj,'-mmacosx-version-min=15.0']);objects.append(obj)
  if replay:
   src=HERE/(replay+'.lean');c=ir/(replay+'.c');obj=ir/(replay+'.o');exe=out/replay
   hashes[str(src.relative_to(ROOT))]=hashlib.sha256(src.read_bytes()).hexdigest()
   call([lean,'--root='+str(ROOT),'-c',c,'-o',lib/(replay+'.olean'),src]);call([leanc,'-O3','-c',c,'-o',obj,'-mmacosx-version-min=15.0']);objects.append(obj)
   call([leanc,'-leanshared','-o',exe,*objects,'-L',prefix/'lib','-Wl,-rpath,'+str(prefix/'lib/lean'),'-mmacosx-version-min=15.0'])
   hashes[str(exe.relative_to(ROOT))]=hashlib.sha256(exe.read_bytes()).hexdigest()
 (out/'receipt.json').write_text(json.dumps(dict(sourceHashes=hashes,commands=commands),indent=2)+'\n')
 return out/replay if replay else None
if __name__=='__main__':
 out=HERE/(sys.argv[1] if len(sys.argv)>1 else 'build');replay=sys.argv[2] if len(sys.argv)>2 else None
 print(build(out,replay))
