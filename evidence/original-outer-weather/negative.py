from pathlib import Path
import hashlib,json,os,subprocess,sys
sys.dont_write_bytecode=True
from build import HERE,ROOT
base=HERE/'build-positive';parent=json.loads((base/'receipt.json').read_text())
plans=[
 ('rain-wind-amplification','0.5555556 * context.rainStrength','0 * context.rainStrength'),
 ('rain-cloud-draw-skipped','(rainExtra,random) := random.next 0 1000','(rainExtra,random) := (1000,random)'),
 ('rain-cloud-growth-range','random.next 0 30\n      random := next\n      clouds','random.next 0 31\n      random := next\n      clouds'),
 ('cloud-clamp-ignores-rain',' && context.cloudAlpha == 0 then pending := 100',' then pending := 100'),
 ('weather-counter-expiry-strict','if counter ≤ 0 then','if counter < 0 then'),
 ('wind-lifecrystal-ignored','if !hasLifeCrystal && target.abs > 0.35','if target.abs > 0.35'),
 ('extreme-wind-expiry-strict','let resetExtreme := weather.extremeWindCounter ≤ 0','let resetExtreme := weather.extremeWindCounter < 0'),
 ('guid-sign-lost','resetWindCounters guidHash resetExtreme state.weather.extremeWindCounter','resetWindCounters (Int32.ofInt guidHash.toInt.natAbs) resetExtreme state.weather.extremeWindCounter'),
 ('background-thunder-updates','context.background != 0 then return beginWind','context.background < 0 then return beginWind'),
 ('unfocused-play-ignored','(context.selectedApplication || context.playWhenUnfocused)','context.selectedApplication'),
 ('thunder-distance-wrong','i32 (thunder.distance * 15)','i32 (thunder.distance * 16)'),
 ('thunder-ceiling-wrong','toInt32.toInt - 500','toInt32.toInt - 501'),
 ('forced-flash-speed','speed := if force then 0.2 else','speed := if force then 0.3 else'),
 ('flashy-world-gate-removed','!context.flashyEffectsWorld || context.shimmerAlpha > 0','context.shimmerAlpha > 0'),
 ('second-lighting-call-skipped','| .afterFirstLightTiles => {state := stateAfterCallee,random := randomAfterCallee,pending := some {request := .lightTiles (areaToLight context.camera),continuation := .afterSecondLightTiles}}','| .afterFirstLightTiles => beginWind stateAfterCallee context randomAfterCallee'),
 ('rain-cloudlayer-acceleration','single (i32 (2 * context.dayRate)) * multiplier','single context.dayRate * multiplier'),
 ('cloudlayer-rate-division','timer := timer - single context.dayRate / multiplier','timer := timer - single context.dayRate'),
 ('cloudlayer-storm-force-removed','if !early && context.stormMusic then','if false then'),
 ('freeze-lantern-order','  if context.freezeWind then return advanceClouds state context random\n  if context.lanternsUp then return {state,random}','  if context.lanternsUp then return {state,random}\n  if context.freezeWind then return advanceClouds state context random'),
 ('wind-upper-clamp','if target > 0.8 then target := 0.8','if target > 0.7 then target := 0.7'),
]
root=HERE/'negative-controls-fixed';root.mkdir(exist_ok=False)
prefix=Path(subprocess.check_output(['lean','--print-prefix'],cwd=ROOT,text=True).strip());lean=prefix/'bin/lean';leanc=prefix/'bin/leanc'
deps=['UnifiedRandom','OriginalSlimeRain','OriginalWorldWeather','OriginalWorld','OriginalForestClock','OriginalSceneMetricsClock']
original=(ROOT/'Lean4Terria/OriginalOuterWeather.lean').read_text();results=[]
for name,old,new in plans:
 out=root/name;lib=out/'lib';ir=out/'ir';src=out/'Lean4Terria/OriginalOuterWeather.lean';src.parent.mkdir(parents=True);(lib/'Lean4Terria').mkdir(parents=True);ir.mkdir()
 assert original.count(old)==1,(name,original.count(old));src.write_text(original.replace(old,new))
 for dependency in deps:
  (lib/'Lean4Terria'/(dependency+'.olean')).write_bytes((base/'lib/Lean4Terria'/(dependency+'.olean')).read_bytes())
 driver=out/'Replay.lean';driver.write_bytes((HERE/'Replay.lean').read_bytes())
 env=dict(os.environ,LEAN_PATH=str(lib),LEAN_CC='/usr/bin/clang');commands=[]
 with (out/'build.log').open('w') as log:
  def call(xs):
   xs=list(map(str,xs));commands.append(xs);log.write('$ '+' '.join(xs)+'\n');log.flush();subprocess.run(xs,cwd=ROOT,env=env,check=True,stdout=log,stderr=subprocess.STDOUT)
  try:
   for mod,source,sourceroot in [('OriginalOuterWeather',src,out),('Replay',driver,out)]:
    olean=lib/('Lean4Terria/'+mod+'.olean' if mod!='Replay' else 'Replay.olean');call([lean,'--root='+str(sourceroot),'-c',ir/(mod+'.c'),'-o',olean,source]);call([leanc,'-O3','-c',ir/(mod+'.c'),'-o',ir/(mod+'.o'),'-mmacosx-version-min=15.0'])
   call([leanc,'-o',out/'Replay',*[base/'ir'/(m+'.o') for m in deps],ir/'OriginalOuterWeather.o',ir/'Replay.o','-L',prefix/'lib','-mmacosx-version-min=15.0'])
   compiled=True
  except subprocess.CalledProcessError:compiled=False
 (out/'receipt.json').write_text(json.dumps(dict(sourceHash=hashlib.sha256(src.read_bytes()).hexdigest(),driverHash=hashlib.sha256(driver.read_bytes()).hexdigest(),privateDependencyReceipt=str(base/'receipt.json'),privateDependencyReceiptHash=hashlib.sha256((base/'receipt.json').read_bytes()).hexdigest(),commands=commands),indent=2)+'\n')
 tests=[]
 if compiled:
  for cap in ['capture-l6_zh2w1','capture-r1488anj']:
   p=subprocess.run([str(out/'Replay'),str(HERE/cap/'native.json')],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60);(out/(cap+'.log')).write_text(p.stdout);tests.append(dict(capture=cap,returncode=p.returncode,firstFailure=p.stdout.splitlines()[:2]))
 result=dict(name=name,compiledLinked=compiled,status='COMPILE_OR_LINK_FAILURE_NOT_A_DETECTION' if not compiled else 'RUNTIME_DETECTED' if any(t['returncode']!=0 for t in tests) else 'SURVIVED',tests=tests);results.append(result)
 (root/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(name,result['status'],flush=True)
assert len(results)==len(plans) and all(r['status']=='RUNTIME_DETECTED' for r in results),results
print('PASS',len(results),'private compiled-linked runtime negatives',flush=True)
