from pathlib import Path
import json,subprocess,sys
sys.dont_write_bytecode=True
from build import build,HERE,ROOT
plans=[
 ('life120-exclusive','OriginalWorldWeather','player.lifeMax ≥ 120','player.lifeMax > 120'),
 ('slime-negative-busy-ignored','OriginalWorldWeather','slime.time == 0 && !context.busyInvasion','slime.time ≤ 0 && !context.busyInvasion'),
 ('king-defense-inclusive','OriginalWorldWeather','player.defense > 8','player.defense ≥ 8'),
 ('king-life-inclusive','OriginalWorldWeather','player.lifeMax > 140','player.lifeMax ≥ 140'),
 ('slime-cooldown-bound','OriginalSlimeRain','random.next 3024 6048','random.next 3025 6048'),
 ('slime-expiry-strict','OriginalSlimeRain','if state.time ≤ 0 then stop state','if state.time < 0 then stop state'),
 ('warning-double-step','OriginalSlimeRain','warningTime := state.warningTime - 1','warningTime := state.warningTime - 2'),
 ('coin-force-skips-luck','OriginalWorldWeather','(roll,next) := rollLuck (highestLuck context.players) bound random','(roll,next) := if forceCoin then (0,random) else rollLuck (highestLuck context.players) bound random'),
 ('forever-skips-duration','OriginalWorldWeather','(duration,next) := random.next 28800 86400','(duration,next) := if rainingForever state then (28800,random) else random.next 28800 86400'),
 ('sand-duration-exclusive','OriginalWorldWeather','random.next 28800 86401','random.next 28800 86400'),
 ('wind-boundary-exclusive','OriginalWorldWeather','!(wind.abs < 0.6)','wind.abs > 0.6'),
 ('sand-rate-loop-once','OriginalWorldWeather','[:context.dayRate.toNat]','[:min 1 context.dayRate.toNat]'),
 ('sand-intent-draw-skipped','OriginalWorldWeather','(change,next) := random.next 0 18000','(change,next) := (1,random)'),
 ('severity-wrong-single','OriginalWorldWeather','0.003 * single before','0.0031 * single before'),
 ('slime-remix-guard-removed','OriginalSlimeRain','if context.remixWorld || !context.hasWorldSurface || state.active then','if !context.hasWorldSurface || state.active then'),
]
root=HERE/'negative-controls';root.mkdir(exist_ok=False)
results=[]
for name,module,old,new in plans:
 out=root/name;src=out/'Lean4Terria'/(module+'.lean');src.parent.mkdir(parents=True)
 original=(ROOT/'Lean4Terria'/(module+'.lean')).read_text();assert original.count(old)==1,(name,original.count(old));src.write_text(original.replace(old,new))
 try:
  exe=build(out,'Replay',{module:src})
 except Exception as e:
  results.append(dict(name=name,status='COMPILE_OR_LINK_FAILURE_NOT_A_DETECTION',error=str(e)));continue
 tests=[]
 for capture in ['capture-vr3xidrq','capture-o6s51wa7']:
  p=subprocess.run([str(exe),str(HERE/capture/'native.json')],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  (out/(capture+'.log')).write_text(p.stdout);tests.append(dict(capture=capture,returncode=p.returncode,firstFailure=p.stdout.splitlines()[:2]))
 results.append(dict(name=name,status='RUNTIME_DETECTED' if any(t['returncode']!=0 for t in tests) else 'SURVIVED',tests=tests))
 (root/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(name,results[-1]['status'],flush=True)
assert len(results)==len(plans) and all(r['status']=='RUNTIME_DETECTED' for r in results),results
print('PASS',len(results),'compiled-and-linked runtime negative controls',flush=True)
