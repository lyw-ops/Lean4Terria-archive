"""Compile private audit/reference mutants, then require actual replay mismatches."""
import json,os,pathlib,shutil,subprocess
ROOT=pathlib.Path(__file__).resolve().parent;REPO=ROOT.parent.parent
DATA=ROOT/'removal-8a30wera/native.json'
mutations=[
 ('failed-hit-two-dust','Reference.lean','if fail then 3 else 10','if fail then 2 else 10'),
 ('break-nine-dust','Reference.lean','if fail then 3 else 10','if fail then 3 else 9'),
 ('peace-uses-29','Reference.lean','if candle == 372 then 242 else 29','if candle == 372 then 29 else 29'),
 ('alpha-75','Reference.lean','height := 16,typeId}','height := 16,typeId,alpha := 75}'),
 ('do-not-reserve-created-slot','Reference.lean','pool,random,attempts :=','random,attempts :='),
 ('sentinel-consumes-dummy-sample','Reference.lean','result := {result with\n      pool,random,attempts :=','let random := if particle.isNone then random.nextInt.2 else random\n    result := {result with\n      pool,random,attempts :='),
 ('ignore-headless-mode','Replay.lean','enabled := s (f trace "mode") == "client"','enabled := true'),
 ('omit-flame-tail','OriginalHeldItemLight.reference.lean','if redrawsSpeed request.typeId then','if false then'),
 ('wrong-atlas-bank','OriginalHeldItemLight.reference.lean','let bank : Int := request.typeId / 100','let bank : Int := 0'),
 ('ordinary-gravity-instead-of-flame','OriginalHeldItemLight.reference.lean','velocity.y + 0.05','velocity.y + 0.1'),
 ('alpha29-like-242','Replay.lean','if p.request.typeId == 29 then 4294967295 else 436207615','if p.request.typeId == 29 then 436207615 else 436207615'),
]
results=[]
for name,file,old,new in mutations:
 run=ROOT/'mutations'/name;run.mkdir(parents=True,exist_ok=True)
 build=run/'lib';build.mkdir(exist_ok=True);ns=build/'Lean4Terria';ns.mkdir(exist_ok=True)
 for dep in (REPO/'.lake/build/lib/lean/Lean4Terria').iterdir():
  if dep.name.startswith('OriginalHeldItemLight.'):continue
  dest=ns/dep.name
  if not dest.exists():dest.symlink_to(dep)
 texts={n:(ROOT/n).read_text() for n in ['Reference.lean','Replay.lean','OriginalHeldItemLight.reference.lean']}
 assert old in texts[file],(name,old);texts[file]=texts[file].replace(old,new,1)
 for n,t in texts.items():(run/n).write_text(t)
 env=dict(os.environ,LEAN_PATH=str(build)+':'+str(REPO/'.lake/build/lib/lean'))
 def call(args):return subprocess.run([shutil.which('lean'),*map(str,args)],cwd=REPO,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
 output=''
 for source,target in [('OriginalHeldItemLight.reference.lean',ns/'OriginalHeldItemLight.olean'),('Reference.lean',build/'Reference.olean'),('Replay.lean',build/'Replay.olean')]:
  result=call(['-o',target,run/source]);output+=result.stdout
  if result.returncode:raise RuntimeError(f'{name} compile failed: {output}')
 (run/'compile.log').write_text(output)
 result=call(['--run',run/'Replay.lean',DATA]);(run/'replay.log').write_text(result.stdout)
 if result.returncode==0 or ': error:' in result.stdout or 'uncaught exception:' not in result.stdout:raise RuntimeError(f'{name} did not reach a mismatching runtime assertion: {result.stdout}')
 results.append(dict(name=name,compiled=True,rejected=True,firstFailure=result.stdout.splitlines()[0]));print(name,'COMPILED / REJECTED',flush=True)
(ROOT/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
