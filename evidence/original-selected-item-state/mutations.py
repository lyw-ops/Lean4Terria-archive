"""Only compiled mutants rejected by replay runtime assertions count."""
import json,os,pathlib,shutil,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parent
REPO=ROOT.parent.parent
SOURCE=REPO/'Lean4Terria/OriginalSelectedItemState.lean'
native=pathlib.Path(sys.argv[1]).resolve()
mutants=[
 ('no-animation-gate','context.itemAnimation > 0 || ','',1),
 ('no-reuse-gate','context.reuseDelay > 0 || ','',1),
 ('no-channel-gate','context.channel || ','',1),
 ('no-pending-reuse-gate',' || context.pendingItemReuse','',1),
 ('negative-time-can-change','context.itemTime == 0','context.itemTime ≤ 0',1),
 ('select-effective-immediately','({state with buffered := some slot},','({state with selected := slot,buffered := some slot},',1),
 ('hotbar-not-updated','if slot < 10 then {state with hotbar := slot} else state','state',1),
 ('no-restore-prior-slot','let selected := state.buffered.getD (state.overridden.getD state.selected)','let selected := state.buffered.getD state.selected',1),
 ('ignore-buffered-selection','state.buffered.getD (state.overridden.getD state.selected)','state.overridden.getD state.selected',1),
 ('keep-empty-selected58','if selected ≥ 10 && input.inventoryAir[selected]! then state.hotbar else selected','selected',1),
 ('mouse-uses-hotbar','else some 58','else some state.hotbar',1),
 ('no-AFK-reset','afkCounter := 0,afkCounterForKiting := 0','afkCounter := input.context.afkCounter,afkCounterForKiting := input.context.afkCounterForKiting',1),
 ('wrong-menu-sound','state.overridden != some slot && state.buffered != some slot','true',1),
 ('ignore-release-on-buffered-change','hadBuffered && !state.hasOverride','false',1),
 ('do-not-block-mouse','blockMouse := true,controlUseItem := false','blockMouse := false,controlUseItem := false',1),
 ('do-not-reset-item-time-max','itemTimeMax := 0,lastItemUseAttemptSuccess := true','itemTimeMax := input.context.itemTimeMax,lastItemUseAttemptSuccess := true',1),
 ('selection-change-not-success','lastItemUseAttemptSuccess := true','lastItemUseAttemptSuccess := false',1),
 ('remote-update-overrides','!input.localPlayer || !input.context.canChange','!input.context.canChange',1),
 ('remote-select-clears-AFK','context := input.context}\n  if slot ≥ 10','context := {input.context with afkCounter := 0,afkCounterForKiting := 0}}\n  if slot ≥ 10',1),
 ('always-fire-selection-change','if old == state.selected then return {state,context := input.context}','if false then return {state,context := input.context}',1),
 ('mouse-release-does-not-clear-block','if !rawMouseLeft then (false,false)','if !rawMouseLeft then (blockMouse,false)',1),
 ('ignore-mouse-interface','!blockMouse && !mouseInterface','!blockMouse',1),
]
results=[]
for name,old,new,count in mutants:
 out=ROOT/'mutations'/name;out.mkdir(parents=True,exist_ok=True)
 text=SOURCE.read_text();assert old in text,(name,old);text=text.replace(old,new,count)
 target=out/SOURCE.name;target.write_text(text)
 build=out/'lib/Lean4Terria';build.mkdir(parents=True,exist_ok=True)
 for dependency in (REPO/'.lake/build/lib/lean/Lean4Terria').iterdir():
  if dependency.name.startswith(SOURCE.stem+'.'):continue
  destination=build/dependency.name
  if not destination.exists():destination.symlink_to(dependency)
 env=dict(os.environ,LEAN_PATH=str(out/'lib')+':'+str(REPO/'.lake/build/lib/lean'))
 cmd=[shutil.which('lean'),'-o',str(build/(SOURCE.stem+'.olean')),str(target)]
 compiled=subprocess.run(cmd,cwd=REPO,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
 (out/'compile.log').write_text(compiled.stdout)
 if compiled.returncode:raise RuntimeError(f'{name} did not compile: {compiled.stdout}')
 replay=subprocess.run([shutil.which('lean'),'--run',str(ROOT/'Replay.lean'),str(native)],cwd=REPO,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
 (out/'replay.log').write_text(replay.stdout)
 if replay.returncode==0 or ': error:' in replay.stdout or 'uncaught exception:' not in replay.stdout:
  raise RuntimeError(f'{name} did not reach a failing runtime assertion: {replay.stdout}')
 results.append(dict(name=name,compiled=True,rejected=True,firstFailure=replay.stdout.splitlines()[0]));print(name,'COMPILED / REJECTED',flush=True)
(ROOT/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
