"""A negative counts only after module+replay elaboration, C compilation and linking."""
import concurrent.futures
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('nightbuild',ROOT/'build.py')
build=importlib.util.module_from_spec(spec);spec.loader.exec_module(build)
base=(ROOT/'phase1/OriginalNightEnemies.lean').read_text()
mutations=[
 ('fighter-acceleration','vx + 0.07','vx + 0.08'),
 ('eye-acceleration','4 * scaleAdjustment) 0.1 0.1','4 * scaleAdjustment) 0.11 0.1'),
 ('eye-random-bound','rng.next 40','rng.next 39'),
 ('zombie-random-bound','rng.next 1000','rng.next 999'),
 ('eye-animation','if counter ≥ 8 then','if counter ≥ 9 then'),
 ('water-gravity','then (0.2, 7)','then (0.21, 7)'),
 ('water-displacement','else displacement.x * 0.5','else displacement.x * 0.6'),
 ('zombie-damage','⟨3, 18, 40, 45, 14, 6','⟨3, 18, 40, 45, 15, 6'),
]
def one(m):
 name,old,new=m;assert base.count(old)==1,(name,base.count(old))
 out=ROOT/'phase1/controls'/name;out.mkdir(parents=True,exist_ok=False)
 source=out/'OriginalNightEnemies.lean';source.write_text(base.replace(old,new))
 ok,stage=build.build(out,source)
 result=dict(name=name,compiledLinked=ok,stage=stage)
 if ok:
  p=subprocess.run([stage,str(ROOT/'night-vbicsz97/native.json')],capture_output=True,text=True,timeout=90)
  (out/'runtime.log').write_text(p.stdout+p.stderr)
  result.update(exitCode=p.returncode,detected=p.returncode!=0,output=(p.stderr+p.stdout)[:1500])
 (out/'receipt.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
 build.lake_env()
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
  results=list(pool.map(one,mutations))
 (ROOT/'phase1/negative-results.json').write_text(json.dumps(results,indent=2))
 print(json.dumps(results,indent=2))
 assert all(r.get('compiledLinked') and r.get('detected') for r in results)
