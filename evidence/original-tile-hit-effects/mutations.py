import json,subprocess,sys
from pathlib import Path
import build
HERE=Path(__file__).resolve().parent
source=(build.REPO/'Lean4Terria/OriginalTileHitEffects.lean').read_text()
native=Path(sys.argv[1]).resolve()
changes={
 'wrong_wood_dust':('then some 7 else none','then some 4 else none',2),
 'failed_hit_four':('if fail then 3 else 10','if fail then 4 else 10',1),
 'sound_ignores_audio_gate':('|| !context.audioSupported','|| false',1),
 'wrong_pan_width':('context.maxWorldViewWidth * 0.5','context.maxWorldViewWidth * 1',1),
 'wrong_pitch_bound':('random.next (-10) 11','random.next (-10) 10',1),
 'missing_volume_scale':('volume * context.soundVolume','volume * 1',1),
 'discard_sound_result':('soundRequest := some request,sound,random','soundRequest := some request,sound := none,random',1),
 'discard_pool_reservations':('return {result with pool := {result.pool with enabled}}','return {result with pool := pool}',1),
 'effect_only_sound':('if !context.effectOnly && !context.stopDrops','if true && !context.stopDrops',1),
}
results=[]
for name,(old,new,count) in changes.items():
 assert source.count(old)==count,(name,source.count(old))
 out=HERE/'mutations'/name;out.mkdir(parents=True,exist_ok=True)
 src=out/'OriginalTileHitEffects.lean';src.write_text(source.replace(old,new))
 ok,binary=build.build(out,src,replay='Replay')
 if not ok:raise RuntimeError(f'{name} compile/link failure, not detection: {binary}')
 p=subprocess.run([binary,str(native)],capture_output=True,text=True)
 reason=(p.stdout+p.stderr).strip();(out/'runtime.log').write_text(reason+'\n')
 if p.returncode==0 or 'uncaught exception:' not in reason:raise RuntimeError(f'{name}: not assertion detection: {p.returncode} {reason}')
 results.append(dict(name=name,compiled=True,linked=True,exit=p.returncode,reason=reason))
 (HERE/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
 print('REJECTED',name,reason,flush=True)
print('PASS',len(results),'compiled and linked runtime negative controls',flush=True)
