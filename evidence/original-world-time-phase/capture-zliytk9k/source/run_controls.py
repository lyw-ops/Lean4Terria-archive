from pathlib import Path
import subprocess,os,json,hashlib,shutil,concurrent.futures
R=Path(__file__).resolve().parent;ROOT=R.parents[1];BASE=R/'build-final';prefix=Path(subprocess.check_output(['lean','--print-prefix'],text=True).strip());names=['OriginalWorldTimePhase/Types','OriginalWorldTimePhase/Events','OriginalWorldTimePhase/Transitions','OriginalWorldTimePhase/Town','OriginalWorldTimePhase']
variants=[
 ('duplicate-clock','OriginalWorldTimePhase','let state := {state with normalEventsBlocked:=normalEventsBlocked state context}','let state := {state with world.clock.time:=state.world.clock.time+1,normalEventsBlocked:=normalEventsBlocked state context}'),
 ('dusk-inclusive','OriginalWorldTimePhase','state.world.clock.time > 54000','state.world.clock.time ≥ 54000'),
 ('dawn-inclusive','OriginalWorldTimePhase','state.world.clock.time > 32400','state.world.clock.time ≥ 32400'),
 ('skip-post-dusk-census','OriginalWorldTimePhase','startNight state context entryTime .nightToTown) context entryTime .nightToTown','startNight state context entryTime .finish) context entryTime .finish'),
 ('deer-old-roll-direction','OriginalWorldTimePhase','if context.progress.deerclops then','if !context.progress.deerclops then'),
 ('twins-drop-second','OriginalWorldTimePhase','return suspend state (.spawnOnPlayer player 126) .afterMech entryTime .finish','deerclops {state with spawnHardBoss:=0} context entryTime'),
 ('eye-keeps-flag','OriginalWorldTimePhase','mech {state with spawnEye:=false} context entryTime','mech state context entryTime'),
 ('meteor-drops-prefix-clear','OriginalWorldTimePhase','let state := {state with spawnMeteor:=false}','let state := {state with spawnMeteor:=true}'),
 ('meteor-inverts-return','OriginalWorldTimePhase','if success then return finish state','if !success then return finish state'),
 ('invert-blocked','OriginalWorldTimePhase','normalEventsBlocked:=normalEventsBlocked state context','normalEventsBlocked:=!(normalEventsBlocked state context)'),
 ('census-offbyone','OriginalWorldTimePhase/Town','(7200 : Int).tdiv','(7199 : Int).tdiv'),
 ('census-counter-two','OriginalWorldTimePhase/Town','state.checkForSpawns+1','state.checkForSpawns+2'),
 ('nurse-gate-six','OriginalWorldTimePhase/Town','p.lifeMax.tdiv 20 > 5','p.lifeMax.tdiv 20 > 6'),
 ('drop-census-sample','OriginalWorldTimePhase/Town','let (roll,rng) := state.world.random.next 0 40','let (roll,rng) := (1,state.world.random)'),
 ('blood-gate-inclusive','OriginalWorldTimePhase/Transitions','p.lifeMax > 120','p.lifeMax ≥ 120'),
 ('eye-def-ten','OriginalWorldTimePhase/Transitions','p.defense > 10','p.defense > 12'),
 ('star-extra-sample','OriginalWorldTimePhase/Events','let (high,rng) := state.world.random.next','let (_,rng) := state.world.random.nextInt\n  let (high,rng) := rng.next'),
 ('meteor-shower-wrong-count','OriginalWorldTimePhase/Events','meteorShowerCount:=count*4','meteorShowerCount:=count'),
 ('angler-wrong-filter','OriginalWorldTimePhase/Events','2454,2462,2463,2465,2468,2471,2473,2480,2483,2484','2454,2462,2463,2465,2468,2471,2473,2480,2483,2484,2478'),
]
def run(v):
 label,module,old,new=v;d=R/'controls'/label;d.mkdir(parents=True,exist_ok=False);shutil.copytree(BASE/'lib',d/'lib');(d/'ir').mkdir();env=dict(os.environ,LEAN_PATH=str(d/'lib'),LEAN_CC='/usr/bin/clang');objects={str(p.relative_to(BASE/'ir')):p for p in (BASE/'ir').rglob('*.o') if p.name!='Replay.o'};commands=[]
 def call(c):
  commands.append(list(map(str,c)));p=subprocess.run(list(map(str,c)),cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
  if p.returncode:raise RuntimeError('compile/link failure does not count: '+label)
 with (d/'build.log').open('w') as log:
  affected=names[names.index(module):]
  for name in affected:
   src=d/'Lean4Terria'/(name+'.lean');src.parent.mkdir(parents=True,exist_ok=True);text=(ROOT/'Lean4Terria'/(name+'.lean')).read_text()
   if name==module:
    if old not in text:raise RuntimeError('missing mutation '+label)
    text=text.replace(old,new,1)
   src.write_text(text);c=d/'ir'/(name+'.c');o=c.with_suffix('.o');c.parent.mkdir(parents=True,exist_ok=True)
   call([prefix/'bin/lean','--root='+str(d),'-o',d/'lib/Lean4Terria'/(name+'.olean'),'-c',c,src]);call([prefix/'bin/leanc','-O3','-c',c,'-o',o,'-mmacosx-version-min=15.0']);objects[name+'.o']=o
  c=d/'ir/Replay.c';o=d/'ir/Replay.o';call([prefix/'bin/lean','-c',c,R/'Replay.lean']);call([prefix/'bin/leanc','-O3','-c',c,'-o',o,'-mmacosx-version-min=15.0'])
  binary=d/'Replay';call([prefix/'bin/leanc','-leanshared',*objects.values(),o,'-L',prefix/'lib','-Wl,-rpath,'+str(prefix/'lib/lean'),'-o',binary,'-mmacosx-version-min=15.0'])
 with (d/'runtime.log').open('w') as log:result=subprocess.run([str(binary),str(R/'all-paths.txt')],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
 text=(d/'runtime.log').read_text();first=next((l for l in text.splitlines() if 'uncaught exception' in l),'');receipt=dict(label=label,module=module,mutation=[old,new],compiled=True,linked=True,runtimeExit=result.returncode,runtimeRejected=result.returncode!=0,firstDifference=first,commands=commands,binarySha256=hashlib.sha256(binary.read_bytes()).hexdigest());(d/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(label,receipt['runtimeRejected'],first[:160],flush=True);return receipt
if __name__=='__main__':
 results=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
  for result in e.map(run,variants):results.append(result)
 (R/'negative-results.json').write_text(json.dumps(results,indent=2)+'\n')
 if not all(x['runtimeRejected'] for x in results):raise RuntimeError('surviving compiled negative; inspect results')
