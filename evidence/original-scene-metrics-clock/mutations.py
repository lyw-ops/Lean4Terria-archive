"""Compile the clock mutations independently; only runtime mismatches count."""
from pathlib import Path
import json,os,shutil,subprocess,sys
root=Path(__file__).resolve().parent
repo=root.parent.parent
source=repo/'Lean4Terria/OriginalSceneMetricsClock.lean'
native=Path(sys.argv[1]).resolve(strict=True)
mutations=[
 ('initial-phase-metrics','phase : Phase := .minimap','phase : Phase := .metrics'),
 ('skip-minimap-after-blur','| .blurPresent => .minimap','| .blurPresent => .metrics'),
 ('clear-resets-phase','def State.clear (s : State) : State := s','def State.clear (s : State) : State := { s with phase := .minimap }'),
 ('rebuild-preserves-phase','def State.rebuild (s : State) : State := { s with phase := .minimap }','def State.rebuild (s : State) : State := s'),
 ('negative-map-delay-decrements','if s.mapDelay > 0 then s.mapDelay - 1 else s.mapDelay','s.mapDelay - 1'),
 ('zero-map-delay-skips-export','exportToMinimap := s.mapDelay ≤ 0','exportToMinimap := s.mapDelay < 0'),
 ('wrong-metrics-render-count','{ advanced with renderCount := 0 }, updateSceneMetrics := true','{ advanced with renderCount := 1 }, updateSceneMetrics := true'),
 ('blur-also-scans-metrics','processBlurAndPresent := true }','processBlurAndPresent := true, updateSceneMetrics := true }'),
]
results=[]
for name,old,new in mutations:
 text=source.read_text();assert text.count(old)==1,(name,text.count(old))
 out=root/'mutations'/name;lib=out/'lib/Lean4Terria';lib.mkdir(parents=True,exist_ok=True)
 target=out/source.name;target.write_text(text.replace(old,new))
 for stem in ('OriginalCandleBuffs','UnifiedRandom'):
  for dependency in (repo/'.lake/build/lib/lean/Lean4Terria').glob(stem+'.*'):
   destination=lib/dependency.name
   if not destination.exists():destination.symlink_to(dependency)
 env=dict(os.environ,LEAN_PATH=str(out/'lib')+':'+str(repo/'.lake/build/lib/lean'))
 exe=shutil.which('lean')
 compile=subprocess.run([exe,'-o',str(lib/'OriginalSceneMetricsClock.olean'),str(target)],cwd=repo,env=env,text=True,capture_output=True,timeout=60)
 (out/'compile.log').write_text(compile.stdout+compile.stderr)
 if compile.returncode:raise RuntimeError(f'{name} did not compile: {compile.stdout}{compile.stderr}')
 replay=subprocess.run([exe,'--run',str(root/'Replay.lean'),str(native)],cwd=repo,env=env,text=True,capture_output=True,timeout=60)
 result=replay.stdout+replay.stderr;(out/'replay.log').write_text(result)
 if replay.returncode==0 or 'uncaught exception:' not in result or ': error:' in result:raise RuntimeError(f'{name} not a runtime rejection: {result}')
 results.append(dict(name=name,compiled=True,rejected=True,firstDifference=next(l for l in result.splitlines() if 'uncaught exception:' in l)))
 print(name,'COMPILED / REJECTED',flush=True)
(root/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
