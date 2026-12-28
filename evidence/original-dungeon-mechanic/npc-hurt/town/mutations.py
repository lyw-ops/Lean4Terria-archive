"""Successfully compile wrong town-combat rules, then require native replay failures."""
from pathlib import Path
import json,os,subprocess,sys
root=Path(__file__).resolve().parent;repo=root.parents[3]
names=['OriginalTownCombat','OriginalDungeonMechanic','OriginalForestGuide']
sources={name:(repo/'Lean4Terria'/f'{name}.lean').read_text()for name in names}
town=Path(sys.argv[1]).resolve();prefix=Path(sys.argv[2]).resolve()
mutants={
 'mechanic-regenerates-six':('OriginalTownCombat','let bonus : Int := if t.typeId == 22 then 5','let bonus : Int := if t.typeId == 124 then 5 else if t.typeId == 22 then 5','town'),
 'guide-regenerates-one':('OriginalTownCombat','if t.typeId == 22 then 5','if t.typeId == 22 then 0','town'),
 'ignore-hostile-immunity':('OriginalTownCombat','if t.immune255 != 0 then return','if false then return','town'),
 'omit-panic-random':('OriginalTownCombat','let (roll, rng) := rng.next 0 300','let roll : Int := 0','town'),
 'omit-wrench-prefix':('OriginalTownCombat','let (prefixId, random) := rollDroppedPrefix item random','let (prefixId, random) := ((0 : UInt8), random)','town'),
 'swap-prefix-pool-order':('OriginalTownCombat','#[36, 37, 38, 53, 54','#[37, 36, 38, 53, 54','prefix'),
 'omit-reduced-prefix-roll':('OriginalTownCombat','if (#[39, 40, 41, 56] : Array UInt8).contains chosen then','if false then','prefix'),
 'stop-collision-after-death':('OriginalForestGuide','def finishUpdate (world : World) (n : Resident) : Resident := findFrame (updateCollision world n)','def finishUpdate (world : World) (n : Resident) : Resident := if !n.active then n else findFrame (updateCollision world n)','town'),
 'omit-hardcore-tombstone':('OriginalTownCombat','if t.townNPC && effects.allHardcore then','if false then','town'),
}
results=[]
for name,(module,old,new,kind)in mutants.items():
    assert sources[module].count(old)==1,(name,sources[module].count(old))
    home=root/'mutants'/name;target=home/'Lean4Terria';target.mkdir(parents=True,exist_ok=True)
    for p in (repo/'.lake/build/lib/lean/Lean4Terria').rglob('*.olean'):
        rel=p.relative_to(repo/'.lake/build/lib/lean/Lean4Terria')
        if rel in [Path(n+'.olean')for n in names]:continue
        q=target/rel;q.parent.mkdir(parents=True,exist_ok=True)
        if not q.exists():q.symlink_to(p)
    env=dict(os.environ,LEAN_PATH=str(home))
    for n in names:
        path=target/f'{n}.lean';path.write_text(sources[n].replace(old,new)if n==module else sources[n])
        build=subprocess.run(['lean','-o',str(target/f'{n}.olean'),str(path)],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
        (home/f'{n}-compile.log').write_text(build.stdout+build.stderr)
        assert build.returncode==0,(name,n,build.stdout,build.stderr)
    argv=[str(root/'TownReplay.lean'),str(town),str(root.parent/'mechanic-names.json')]if kind=='town'else[str(root/'PrefixReplay.lean'),str(prefix)]
    run=subprocess.run(['lean','--run',*argv],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
    (home/'replay.log').write_text(run.stdout+run.stderr)
    failure=next((s for s in (run.stdout+run.stderr).splitlines()if s.startswith('uncaught exception:')),None)
    assert run.returncode!=0 and failure,(name,run.returncode,run.stdout[-1000:],run.stderr[-1000:])
    results.append(dict(name=name,compiled=True,detected=True,firstDifference=failure))
    (root/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
    print('DETECTED',name,failure[:200],flush=True)
print('PASS all',len(results),'compiled native semantic negative controls',flush=True)
