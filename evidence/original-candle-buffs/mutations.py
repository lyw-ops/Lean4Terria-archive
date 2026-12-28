"""Compile each production mutant, then require its native replay to reject it."""
import json, os, pathlib, shutil, subprocess, sys
ROOT=pathlib.Path(__file__).resolve().parent
REPO=ROOT.parent.parent
SOURCE=REPO/'Lean4Terria/OriginalCandleBuffs.lean'
UI=REPO/'Lean4Terria/OriginalPlayerBuffBar.lean'
native=pathlib.Path(sys.argv[1]).resolve()
uinative=pathlib.Path(sys.argv[2]).resolve()
exe=shutil.which('lean')
mutants=[
 ('duration-one',SOURCE,'private def add','private def add', [('(max slots.times[index]! 2)','(max slots.times[index]! 1)'),('times := result.times.set! free 2','times := result.times.set! free 1')]),
 ('reverse-order',SOURCE,'#[(86,input.zones.water),(157,input.zones.peace),(350,input.zones.shadow)]','#[(350,input.zones.shadow),(157,input.zones.peace),(86,input.zones.water)]',[]),
 ('remote-refresh',SOURCE,'if !input.localPlayer then return slots','if false then return slots',[]),
 ('ignore-immunity',SOURCE,'active && !input.immune[id]?.getD false','active',[]),
 ('full-slots-no-eviction',SOURCE,'result := result.remove first','return result',[]),
 ('compact-last-slot',SOURCE,'for index in [:43] do','for index in [:44] do',[]),
 ('shorten-existing',SOURCE,'(max slots.times[index]! 2)','2',[]),
 ('wrong-held-water',SOURCE,'selectedItemType == 148','selectedItemType == 149',[]),
 ('leave-zero-timer',SOURCE,'result.times[index]! ≤ 0','result.times[index]! < 0',[]),
 ('off-frame-counted',SOURCE,'frameX ≥ 18','frameX > 18',[]),
 ('inactive-tile-counted',SOURCE,'!active || frameX ≥ 18','frameX ≥ 18',[]),
 ('wrong-water-tile',SOURCE,'tileType == 49','tileType == 50',[]),
 ('water-needs-two',SOURCE,'water := counts.water > 0','water := counts.water > 1',[]),
 ('wrong-water-rate',SOURCE,'numbers.rate.toFloat * 0.75','numbers.rate.toFloat * 0.8',[]),
 ('maximum-uses-double',SOURCE,'((Int32.ofInt numbers.maximum).toFloat32 * 1.5).toInt32.toInt','(numbers.maximum.toFloat * 1.5).toInt32.toInt',[]),
 ('water-wins-over-peace',SOURCE,'if zones.water && !zones.peace then','if zones.water then',[]),
 ('sky-rounded-threshold',SOURCE,'0.3499999940395355','0.35',[]),
 ('sky-canceled-by-peace',SOURCE,'if zones.water && (playerY / 16)','if zones.water && !zones.peace && (playerY / 16)',[]),
 ('shadow-keeps-ground-restriction',SOURCE,'noGroundWorms := false}','noGroundWorms := flags.noGroundWorms}',[]),
 ('shadow-keeps-house-restriction',SOURCE,'noWorms := false, noGroundWorms','noWorms := flags.noWorms, noGroundWorms',[]),
 ('ground-flag-affects-sky',SOURCE,'if !skyMob && flags.noGroundWorms then','if flags.noGroundWorms then',[]),
 ('water-cancelable',UI,'BuffDescription.WaterCandle", debuff := true','BuffDescription.WaterCandle", debuff := false',[]),
 ('water-no-time',UI,'BuffDescription.WaterCandle", debuff := true','BuffDescription.WaterCandle", debuff := true, noTime := true',[]),
 ('water-wrong-key',UI,'BuffName.WaterCandle','BuffName.PeaceCandle',[]),
 ('show-one-tick-timer',UI,'output.times[slot]! > 2','output.times[slot]! > 0',[]),
]
results=[]
for name,source,old,new,extra in mutants:
 out=ROOT/'mutations'/name
 out.mkdir(parents=True,exist_ok=True)
 text=source.read_text()
 assert old in text,(name,old)
 text=text.replace(old,new,1)
 for old,new in extra:
  assert old in text,(name,old)
  text=text.replace(old,new,1)
 target=out/source.name
 target.write_text(text)
 build=out/'lib/Lean4Terria'
 build.mkdir(parents=True,exist_ok=True)
 for dependency in (REPO/'.lake/build/lib/lean/Lean4Terria').iterdir():
  if dependency.name.startswith(source.stem+'.'):continue
  destination=build/dependency.name
  if not destination.exists():destination.symlink_to(dependency)
 env=dict(os.environ,LEAN_PATH=str(out/'lib')+':'+str(REPO/'.lake/build/lib/lean'))
 compile=subprocess.run([exe,'-o',str(build/(source.stem+'.olean')),str(target)],cwd=REPO,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
 (out/'compile.log').write_text(compile.stdout)
 if compile.returncode:raise RuntimeError(f'{name} did not compile: {compile.stdout}')
 args=[exe,'--run',str(ROOT/('UIReplay.lean' if source==UI else 'Replay.lean')),str(uinative if source==UI else native)]
 if source==UI:args += [str(ROOT.parent/'original-player-buff-bar/fonts'),'~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/Terraria.exe']
 replay=subprocess.run(args,cwd=REPO,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
 (out/'replay.log').write_text(replay.stdout)
 if replay.returncode==0:raise RuntimeError(f'{name} was not rejected')
 if ': error:' in replay.stdout or 'uncaught exception:' not in replay.stdout:
  raise RuntimeError(f'{name} failed before reaching the replay assertions: {replay.stdout}')
 results.append(dict(name=name,compiled=True,rejected=True,firstFailure=replay.stdout.splitlines()[0]))
 print(name,'COMPILED / REJECTED',flush=True)
(ROOT/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
