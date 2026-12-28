"""Private source-bound builds and complete-method positive runtime receipts.

This creates a candidate evidence directory, never a RELEASE marker. It does
not touch the root index, shared build, installed game or real player/world.
"""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from build import build,lake_env

SOURCE = ROOT.parent.parent/'Lean4Terria/OriginalNightEnemies.lean'
OUT = ROOT/'phase2'
TESTS = {
 'Replay': ['night-zu_tokwx','night-w90a3z6o','night-nesfg8oc','night-bz3ju3xv','night-2gswm4a2','night-l7d3qdcl'],
 'CombatReplay': ['night-0i6trumj','night-gn5v8081','night-xtv_4ace','night-uorpsk_l','night-refspbyc'],
 'DrawReplay': ['night-f145ayfl'],
 'GoreReplay': ['night-f54iho1h'],
 'GoreDrawReplay': ['night-6t13z381'],
 'SoundReplay': ['night-dbzw8g56','night-fjpxulqu'],
 'GoreBoundaryReplay': ['night-85xjdi2i'],
}
def sha(p):
 with Path(p).open('rb') as f:
  h=hashlib.sha256()
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
  return h.hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def run_one(replay):
 directory=OUT/'builds'/replay
 ok,stage=build(directory,OUT/'src/OriginalNightEnemies.lean',replay=replay)
 receipt={'replay':replay,'compiledLinked':ok,'stage':stage,'runs':[]}
 if ok:
  receipt['binarySha256']=sha(stage)
  for name in TESTS[replay]:
   native=ROOT/name/'native.json'
   command=[stage,str(native)]
   p=subprocess.run(command,capture_output=True,text=True,timeout=180)
   log=directory/(name+'.log');log.write_text(p.stdout+p.stderr)
   passed=p.returncode==0 and 'PASS' in p.stdout and not any(x in (p.stdout+p.stderr) for x in ('Error:','panic','backtrace:'))
   row={'native':str(native),'nativeSha256':sha(native),'command':command,'exitCode':p.returncode,'passed':passed,'log':str(log),'logSha256':sha(log),'lastLine':p.stdout.strip().splitlines()[-1:]}
   receipt['runs'].append(row)
   print(replay,name,'PASS' if passed else 'FAIL',row['lastLine'],flush=True)
 receipt['passed']=ok and len(receipt['runs'])==len(TESTS[replay]) and all(x['passed'] for x in receipt['runs'])
 save(directory/'receipt.json',receipt)
 return receipt

if __name__=='__main__':
 OUT.mkdir(exist_ok=False);(OUT/'src').mkdir()
 paths=[SOURCE,ROOT/'build.py',ROOT/'release_validate.py',*(ROOT/(r+'.lean') for r in TESTS)]
 snapshot={str(p):sha(p) for p in paths}
 for p in paths:(OUT/'src'/p.name).write_bytes(p.read_bytes())
 for manifest in ('import-artifacts.json','link-inputs.json'):
  m=json.loads((ROOT/manifest).read_text())
  for row in m.values():assert sha(row['copy'])==row['sha256'],row['copy']
  (OUT/manifest).write_bytes((ROOT/manifest).read_bytes())
 native_inputs={}
 for names in TESTS.values():
  for name in names:
   d=ROOT/name;integrity=json.loads((d/'input-integrity.json').read_text())
   assert integrity['before']==integrity['after'],name
   assert integrity['before'][str(Path.home()/'Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/Terraria.exe')]=='d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0'
   files=[p for p in (d/'native.json',d/'NightProbe.cs',d/'NightProbe.dll',d/'FNA.dll',d/'assets.json',d/'input-integrity.json',d/'capture.py',d/'safeio.py',d/'host-receipt.json',d/'AudioPatch.cs') if p.is_file()]
   native_inputs[name]={str(p):sha(p) for p in files}
 save(OUT/'snapshot.json',{'sources':snapshot,'nativeInputs':native_inputs,'tests':TESTS})
 lake_env()
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
  results=list(pool.map(run_one,TESTS))
 assert all(sha(p)==s for p,s in snapshot.items()),'live source drifted during validation'
 save(OUT/'positive-results.json',results)
 print('ALL POSITIVES PASS' if all(r['passed'] for r in results) else 'POSITIVE FAILURE',flush=True)
 sys.exit(0 if all(r['passed'] for r in results) else 1)
