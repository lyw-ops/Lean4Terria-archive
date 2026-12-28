"""Private helper and backend-policy mutants, compiled and linked before native-record rejection."""
from pathlib import Path
import hashlib,json,subprocess,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import build
source=build.REPO/'Lean4Terria/OriginalPickupSound.lean'
original=source.read_bytes()
assert hashlib.sha256(original).hexdigest()=='b999e6036caac903451d351733bc5951d04ac3e26e65434d0bc72af5bdfac554'
released=root/'released-source';released.mkdir(exist_ok=True);(released/source.name).write_bytes(original)
text=original.decode();native=root/'pickup-6atjnu7e/native.json'
controls=[
 ('ignore-audio-gate',[('|| !context.audioSupported','|| false',1)]),
 ('ignore-dedicated-gate',[('context.dedicatedServer ||','false ||',1)]),
 ('fixed-skip-one-while-silent',[('| none => (none,random)','| none => (none,random.nextInt.2)',2)]),
 ('grab-adds-dig-variation',[('let (pitch,random) := random.next (-10) 11','let (_,random) := random.next 0 3\n    let (pitch,random) := random.next (-10) 11',1)]),
 ('grab-wrong-upper-bound',[('random.next (-10) 11','random.next (-10) 10',1)]),
 ('grab-wrong-pitch-scale',[('single pitch * 0.01','single pitch * 0.02',1)]),
 ('global-net2-blocked',[('context.soundVolume == 0','context.soundVolume == 0 || context.netMode == 2',1)]),
 ('global-generating-blocked',[('context.soundVolume == 0','context.soundVolume == 0 || context.generating',1)]),
 ('global-menu-blocked',[('context.soundVolume == 0','context.soundVolume == 0 || context.gameMenu',1)]),
 ('global-paused-blocked',[('context.soundVolume == 0','context.soundVolume == 0 || context.paused',1)]),
 ('tile-effect-flags-block-pickup',[('context.soundVolume == 0','context.soundVolume == 0 || context.effectOnly || context.stopDrops',1)]),
 ('missing-volume-clamp',[('if volume > 1 then 1 else volume','volume',1)]),
 ('fixed-volume-one',[('1 * context.soundVolume','(1 : Float32)',1)]),
 ('positioned-pan',[('pan := 0','pan := 0.5',2)]),
 ('coin-only-three-assets',[('random.next 0 5','random.next 0 3',1)]),
 ('coin-no-variation-draw',[('let (variation,random) := random.next 0 5','let variation : Int := 0',1)]),
 ('coin-wrong-pitch-bound',[('random.next (-40) 41','random.next (-40) 40',1)]),
 ('coin-wrong-pitch-scale',[('single pitch * 0.002','single pitch * 0.01',1)]),
 ('coin-ignores-star-volume',[('if starGame then volume * 0.15 else volume','volume',1)]),
 ('coin-gates-after-star-underflow',[('    let (variation,random) := random.next 0 5','    if volume == 0 then (none,random) else\n    let (variation,random) := random.next 0 5',1)]),
 ('grab-wrong-request-type',[('typeId := 7','typeId := 0',1)]),
]
results=json.loads((root/"mutation-results.json").read_text()) if (root/"mutation-results.json").exists() else []
def test(name,changed,replay='Replay',scope='helper'):
 if any(x['name']==name for x in results):
  print(name,'ALREADY COMPILED / LINKED / DETECTED',flush=True);return
 out=root/'mutations'/name;out.mkdir(parents=True,exist_ok=True)
 if (out/'build.log').exists():(out/'build.previous-link-attempt.log').write_bytes((out/'build.log').read_bytes())
 mutation=out/source.name;mutation.write_text(changed)
 ok,binary=build.build(out,mutation,replay=replay)
 if not ok:raise RuntimeError(name+' failed before runtime (not detection): '+binary)
 p=subprocess.run([binary,str(native)],capture_output=True,text=True,timeout=90)
 log=p.stdout+p.stderr;(out/'runtime.log').write_text(log)
 if p.returncode==0 or 'uncaught exception:' not in log:raise RuntimeError(name+' no native-record assertion mismatch: '+log)
 results.append(dict(name=name,scope=scope,compiled=True,linked=True,detected=True,exitCode=p.returncode,productionSHA256=hashlib.sha256(original).hexdigest(),firstFailure=next(line for line in log.splitlines() if 'uncaught exception:' in line)))
 (root/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
 print(name,'COMPILED / LINKED / DETECTED',flush=True)
for name,edits in controls:
 changed=text
 for old,new,count in edits:
  assert changed.count(old)==count,(name,old,changed.count(old))
  changed=changed.replace(old,new)
 test(name,changed)
replay=(root/'Replay.lean').read_text()
old='      if v.grab != 0 then expectedOps := expectedOps.push ("stop",v.grab)'
assert replay.count(old)==1
(root/'GrabOverlapsReplay.lean').write_text(replay.replace(old,''))
test('backend-grab-wrongly-overlaps',text,replay='GrabOverlapsReplay',scope='backend-contract-model')
old='      after := {after with coins := after.coins.set! sound.variation fresh}'
new='      if v.coins[sound.variation]! != 0 then expectedOps := expectedOps.push ("stop",v.coins[sound.variation]!)\n'+old
assert replay.count(old)==1
(root/'CoinStopsReplay.lean').write_text(replay.replace(old,new))
test('backend-coin-wrongly-stops-prior-variant',text,replay='CoinStopsReplay',scope='backend-contract-model')
print('PASS',len(results),'compiled and linked runtime negative controls',flush=True)
