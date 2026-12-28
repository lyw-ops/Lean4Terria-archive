import json,sys,subprocess
from pathlib import Path
import build_held_regression as build
HERE=Path(__file__).resolve().parent
source=(build.REPO/'Lean4Terria/OriginalHeldItemLight.lean').read_text()
native=Path(sys.argv[1]).resolve()
mutations={
 "dispatcher_missing_29":("torchDust.contains typeId || typeId == 172 || typeId == 29","torchDust.contains typeId || typeId == 172"),
 "orange_fallback":("let light := if typeId == 29 then","let light := if false then"),
 "blue_cap06":("let amount := cap 1 amount","let amount := cap 0.6 amount"),
 "blue_green03":("g := amount * 0.4, b := amount","g := amount * 0.3, b := amount"),
 "gravity01":("velocity.y + 0.05","velocity.y + 0.1"),
 "alpha25_shortcut":("typeId != 29 && redrawsSpeed typeId","redrawsSpeed typeId"),
 "unsoftened_opacity":("if typeId == 29 then (opacity + 3) / 4 else opacity","if typeId == 29 then opacity else opacity"),
 "alpha_ignore_subtraction":("((light &&& 255).toNat : Int) - dust.request.alpha","((light &&& 255).toNat : Int) - (if typeId == 29 then 0 else dust.request.alpha)"),
 "rgb_wrap_no_clamp":("if typeId == 29 then max 0 (min 255 value) else value","if typeId == 29 then value else value"),
}
results=[]
for name,(old,new) in mutations.items():
 assert source.count(old)==1,(name,source.count(old))
 out=HERE/'mutations29'/name;out.mkdir(parents=True,exist_ok=True)
 target=out/'OriginalHeldItemLight.lean';target.write_text(source.replace(old,new))
 ok,stage=build.build(out,target,replay='LifecycleReplay')
 if not ok: raise RuntimeError(f'{name}: compile or link failed, not a detection: {stage}')
 result=subprocess.run([stage,str(native)],capture_output=True,text=True)
 (out/'runtime.log').write_text(result.stdout+result.stderr)
 if result.returncode==0:raise RuntimeError(f'{name}: SURVIVED')
 if 'uncaught exception:' not in result.stderr+result.stdout:raise RuntimeError(f'{name}: non-assertion failure')
 results.append(dict(name=name,compiled=True,linked=True,runtimeExit=result.returncode,reason=(result.stdout+result.stderr).strip()))
 (HERE/'mutation29-results.json').write_text(json.dumps(results,indent=2))
 print('REJECTED',name,(result.stdout+result.stderr).strip(),flush=True)
print(f'PASS {len(results)} new29 compiled and linked runtime negative controls',flush=True)
