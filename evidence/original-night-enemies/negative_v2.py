"""Mutate the frozen candidate; only compiled, linked, meaningful runtime
state mismatches count as detections. All unsuccessful controls are preserved.
"""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from build import build,lake_env
OUT=ROOT/'phase2'
BASE=OUT/'src/OriginalNightEnemies.lean'
MUTATIONS=[
 ('groan-bound-audio','rng.next 1000','rng.next 999','Replay','night-bz3ju3xv'),
 ('eye-steering','4 * scaleAdjustment) 0.1 0.1','4 * scaleAdjustment) 0.11 0.1','Replay','night-l7d3qdcl'),
 ('door-wait','if n.ai2 < 60 then','if n.ai2 < 61 then','Replay','night-2gswm4a2'),
 ('blood-count','let count := if dead then 50 else','let count := if dead then 49 else','CombatReplay','night-0i6trumj'),
 ('zombie-fragment',' #[(3,n.position,1)',' #[(4,n.position,1)','CombatReplay','night-0i6trumj'),
 ('rare-loot','(5332,1500)','(5332,1)','CombatReplay','night-gn5v8081'),
 ('shackle-prefix','random.next 62 81','random.next 63 81','CombatReplay','night-gn5v8081'),
 ('strike-credit','lastInteraction := if credited then playerSlot else enemy.lastInteraction','lastInteraction := if credited then 255 else enemy.lastInteraction','CombatReplay','night-refspbyc'),
 ('npc-sprite-flip','if n.spriteDirection == 1 then 1 else 0','if n.spriteDirection == -1 then 1 else 0','DrawReplay','night-f145ayfl'),
 ('gore-gravity','y:=velocity.y+0.2','y:=velocity.y+0.21','GoreReplay','night-f54iho1h'),
 ('gore-pool-limit','if slot ≥ 600 then','if slot ≥ 601 then','GoreBoundaryReplay','night-85xjdi2i'),
 ('splash-busy','request.typeId == 19 && state.splashBusy','request.typeId == 19 && false','SoundReplay','night-dbzw8g56'),
 ('death-sound','⟨4,if enemy.npcType == 3 then 2 else 1','⟨4,if enemy.npcType == 3 then 1 else 1','CombatReplay','night-refspbyc'),
]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def one(m):
 name,old,new,replay,native=m;base=BASE.read_text();assert base.count(old)==1,(name,base.count(old))
 directory=OUT/'controls'/name;directory.mkdir(parents=True,exist_ok=False)
 source=directory/'OriginalNightEnemies.lean';source.write_text(base.replace(old,new))
 ok,stage=build(directory,source,replay=replay)
 result={'name':name,'baseSha256':sha(BASE),'mutation':{'old':old,'new':new},'sourceSha256':sha(source),'compiledLinked':ok,'stage':stage,'detected':False}
 if ok:
  input=ROOT/native/'native.json';command=[stage,str(input)]
  p=subprocess.run(command,capture_output=True,text=True,timeout=180)
  output=p.stdout+p.stderr;(directory/'runtime.log').write_text(output)
  detected=p.returncode!=0 and 'Lean ' in output and ('original' in output or 'native' in output) and 'backtrace:' not in output
  result.update(binarySha256=sha(stage),native=str(input),nativeSha256=sha(input),command=command,exitCode=p.returncode,detected=detected,output=output[:2500],runtimeLogSha256=sha(directory/'runtime.log'))
 (directory/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
 print(name,'DETECTED' if result['detected'] else 'UNDETECTED_OR_INVALID',flush=True)
 return result
if __name__=='__main__':
 lake_env()
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(one,MUTATIONS))
 (OUT/'negative-results.json').write_text(json.dumps(results,indent=2)+'\n')
 print('ALL NEGATIVES DETECTED' if all(r['compiledLinked'] and r['detected'] for r in results) else 'NEGATIVE FAILURE',flush=True)
 sys.exit(0 if all(r['compiledLinked'] and r['detected'] for r in results) else 1)
