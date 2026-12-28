"""Require successfully compiled wrong door implementations to fail native replay."""
from pathlib import Path
import json,os,subprocess,sys

root=Path(__file__).resolve().parent
repo=root.parents[2]
sources={name:(repo/'Lean4Terria'/f'{name}.lean').read_text() for name in ['OriginalDoor','OriginalAngryBones']}
trace=Path(sys.argv[1]).resolve();knocks=Path(sys.argv[2]).resolve()
mutants={
 'knock-one-tick-early':('OriginalAngryBones','if n.ai2 < 60 then','if n.ai2 < 59 then'),
 'wrong-knock-strength':('OriginalAngryBones','n.ai1 + 5 + 6','n.ai1 + 5'),
 'no-turn-after-blocked-opening':('OriginalAngryBones','ai3 := 60, netUpdate := true','ai3 := 0, netUpdate := true'),
 'keep-old-door-timer':('OriginalAngryBones','return { n with ai1 := 0, ai2 := 0 }','return n'),
 'check-wrong-swing-side':('OriginalDoor','let swing := if direction == -1 then x - 1 else x + 1','let swing := if direction == -1 then x + 1 else x - 1'),
 'wrong-style-column':('OriginalDoor','let baseX := 72 * (fx / 54)','let baseX := 54 * (fx / 54)'),
 'omit-door-publication':('OriginalDoor','opened := true, tileEdits := edits','opened := true, tileEdits := edits.extract 0 0'),
 'make-locked-door-knock':('OriginalDoor','if locked tile then #[] else #[','if false then #[] else #['),
}
results=[]
if '--resume' in sys.argv[3:]:
    for line in (root/'mutations-initial.log').read_text().splitlines():
        if line.startswith('DETECTED '):
            _,name,difference=line.split(' ',2)
            results.append(dict(name=name,compiled=True,detected=True,firstDifference=difference))
    print('RESUMING',len(results),'successfully compiled and detected controls',flush=True)
for name,(module,old,new) in mutants.items():
    if any(r['name']==name for r in results):continue
    assert sources[module].count(old)==1,(name,sources[module].count(old))
    home=root/'mutants'/name;modules=home/'Lean4Terria';modules.mkdir(parents=True,exist_ok=True)
    for artifact in (root/'lean-build/Lean4Terria').rglob('*.olean'):
        rel=artifact.relative_to(root/'lean-build/Lean4Terria')
        if rel in [Path('OriginalDoor.olean'),Path('OriginalAngryBones.olean')]:continue
        target=modules/rel;target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():target.symlink_to(artifact.resolve())
    env=dict(os.environ,LEAN_PATH=str(home))
    for target in ['OriginalDoor','OriginalAngryBones']:
        source=sources[target].replace(old,new)if target==module else sources[target]
        path=modules/f'{target}.lean';path.write_text(source)
        compile=subprocess.run(['lean','-o',str(modules/f'{target}.olean'),str(path)],env=env,cwd=repo,capture_output=True,text=True,timeout=120)
        (home/f'{target}-compile.log').write_text(compile.stdout+compile.stderr)
        assert compile.returncode==0,(name,compile.stdout,compile.stderr)
    run=subprocess.run(['lean','--run',str(root/'Replay.lean'),str(trace),str(knocks)],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
    (home/'replay.log').write_text(run.stdout+run.stderr)
    lines=(run.stdout+run.stderr).splitlines()
    failure=next((line for line in lines if line.startswith('uncaught exception:')),None)
    assert run.returncode!=0 and failure,(name,run.returncode,lines[-5:])
    results.append(dict(name=name,compiled=True,detected=True,firstDifference=failure))
    print('DETECTED',name,failure[:190],flush=True)
(root/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
print('PASS all',len(results),'compiled semantic negative controls rejected',flush=True)
