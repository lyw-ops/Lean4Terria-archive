"""Negative controls for the audible sound points of OriginalBowUse and OriginalPlayerArrows.

    python3 -I controls.py NATIVE.json RUN_NAME

Each mutant is one replacement (must apply exactly once) in the named formal module. It is built privately with
`private_build.py --target <module> --module-source <mutant>` together with ReplayAudio.lean and replayed on NATIVE.json:
DETECTED (replay failed) / SURVIVED (replay passed) / BUILD-FAILED. Results: controls/RUN_NAME/results.json. Nothing is deleted.
"""
import hashlib, json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
native, run = sys.argv[1], sys.argv[2]
BOW, ARROWS = 'Lean4Terria.OriginalBowUse', 'Lean4Terria.OriginalPlayerArrows'

M = [
 (BOW, 'use-sound-not-played', '      if bow.useSound then random ← play (useSoundAt frame) random', '      if false then random ← play (useSoundAt frame) random'),
 (BOW, 'use-sound-pitch-range-10', '  let (pitch, random) := random.next (-6) 7', '  let (pitch, random) := random.next (-10) 11'),
 (BOW, 'use-sound-at-feet', 'frame.position.y + single (frame.height : Nat) / 2⟩ }', 'frame.position.y + single (frame.height : Nat)⟩ }'),
 (BOW, 'use-sound-pan-unclamped', '  let pan := clamp (-1) 1 (dx / (context.maxWorldViewWidth * 0.5))\n  let volume := min 1 (clamp 0 1 (1 - distance / context.attenuationDistance) * context.soundVolume)\n  if !(volume > 0) then return (none, random)\n  let (pitch, random) := random.next (-6) 7',
       '  let pan := dx / (context.maxWorldViewWidth * 0.5)\n  let volume := min 1 (clamp 0 1 (1 - distance / context.attenuationDistance) * context.soundVolume)\n  if !(volume > 0) then return (none, random)\n  let (pitch, random) := random.next (-6) 7'),
 (BOW, 'use-sound-volume-unscaled', '  let volume := min 1 (clamp 0 1 (1 - distance / context.attenuationDistance) * context.soundVolume)\n  if !(volume > 0) then return (none, random)\n  let (pitch, random) := random.next (-6) 7',
       '  let volume := min 1 (clamp 0 1 (1 - distance / context.attenuationDistance))\n  if !(volume > 0) then return (none, random)\n  let (pitch, random) := random.next (-6) 7'),
 (BOW, 'use-sound-after-shoot', '      if bow.useSound then random ← play (useSoundAt frame) random\n  if !frame.controlUseItem then state := { state with channel := false }\n  if state.itemAnimation > 0 then\n    state := { state with itemAnimation := state.itemAnimation - 1 }\n    if state.itemAnimation == 0 && state.reuseDelay == 0 && frame.controlUseItem && state.releaseUseItem then\n      state := { state with pendingItemReuse := true }\n  state := { state with releaseUseItem := !frame.controlUseItem }\n  if state.itemTime > 0 then state := { state with itemTime := state.itemTime - 1 }\n  -- ItemCheck_OwnerOnlyCode IL_0246: shoot\n  if state.itemAnimation > 0 && state.itemTime == 0 && bow.shoot > 0 then\n    let (next, rnd, spawn) := shoot bow frame state weaponDamage random\n    state := next\n    random := rnd\n    out := { out with spawn, dryShot := spawn.isNone }\n', '  if !frame.controlUseItem then state := { state with channel := false }\n  if state.itemAnimation > 0 then\n    state := { state with itemAnimation := state.itemAnimation - 1 }\n    if state.itemAnimation == 0 && state.reuseDelay == 0 && frame.controlUseItem && state.releaseUseItem then\n      state := { state with pendingItemReuse := true }\n  state := { state with releaseUseItem := !frame.controlUseItem }\n  if state.itemTime > 0 then state := { state with itemTime := state.itemTime - 1 }\n  -- ItemCheck_OwnerOnlyCode IL_0246: shoot\n  if state.itemAnimation > 0 && state.itemTime == 0 && bow.shoot > 0 then\n    let (next, rnd, spawn) := shoot bow frame state weaponDamage random\n    state := next\n    random := rnd\n    out := { out with spawn, dryShot := spawn.isNone }\n  if out.useSound then random ← play (useSoundAt frame) random\n'),
 (ARROWS, 'hit-sound-missing', '  let (hitSound, hitCalled, random) := ctx.onSound false slot strike.npc random', '  let (hitSound, hitCalled, random) := ((none : Option NpcSound), false, random)'),
 (ARROWS, 'death-sound-missing', '    if died then ctx.onSound true slot strike.npc random else (none, false, random)', '    (none, false, random)'),
 (ARROWS, 'death-sound-after-loot',
  '  let (deathSound, deathCalled, random) :=\n    if died then ctx.onSound true slot strike.npc random else (none, false, random)\n  let (drops, random) := if died then ctx.onKill slot npc random else (#[], random)',
  '  let (drops, random) := if died then ctx.onKill slot npc random else (#[], random)\n  let (deathSound, deathCalled, random) :=\n    if died then ctx.onSound true slot strike.npc random else (none, false, random)'),
 (ARROWS, 'kill-sound-missing', '  let (sound, random) := ctx.onKillSound step.arrow.position step.random', '  let (sound, random) := ((none : Option NpcSound), step.random)'),
 (ARROWS, 'kill-sound-after-dust',
  '  let (sound, random) := ctx.onKillSound step.arrow.position step.random\n  let step := { step with random, sounds := step.sounds ++ sound.toArray }\n  let step := emitDust step { position := step.arrow.position, width, height, typeId := 7 } 10\n',
  '  let step := emitDust step { position := step.arrow.position, width, height, typeId := 7 } 10\n  let (sound, random) := ctx.onKillSound step.arrow.position step.random\n  let step := { step with random, sounds := step.sounds ++ sound.toArray }\n'),
 (ARROWS, 'dig-variation-not-drawn', '  let (variation, random) := random.next 0 3', '  let (variation, random) := ((0 : Int), random)'),
 (ARROWS, 'dig-pitch-range-6', '  let (pitch, random) := random.next (-10) 11\n  return (some { typeId := 0', '  let (pitch, random) := random.next (-6) 7\n  return (some { typeId := 0'),
 (ARROWS, 'dig-position-not-truncated', '  let dx := single position.x.toInt32.toInt - context.cameraCenter.x', '  let dx := position.x - context.cameraCenter.x'),
]

out = HERE / 'controls' / run
out.mkdir(parents=True, exist_ok=False)
results = []
for target, name, old, new in M:
    module = REPO / (target.replace('.', '/') + '.lean')
    base = module.read_text()
    count = base.count(old)
    if count != 1:
        results.append({'name': name, 'target': target, 'status': 'NOT-APPLIED', 'occurrences': count}); print(name, 'NOT-APPLIED', count, flush=True); continue
    d = out / name; d.mkdir()
    src = d / module.name
    src.write_text(base.replace(old, new))
    b = subprocess.run([sys.executable, '-I', str(HERE / 'private_build.py'), f'ctl-{run}-{name}', str(HERE / 'ReplayAudio.lean'),
                        '--target', target, '--module-source', str(src)], capture_output=True, text=True)
    (d / 'build.out').write_text(b.stdout + b.stderr)
    entry = {'name': name, 'target': target, 'moduleSha256': hashlib.sha256(base.encode()).hexdigest(),
             'mutantSha256': hashlib.sha256(src.read_bytes()).hexdigest(), 'build': f'builds/ctl-{run}-{name}'}
    if b.returncode:
        entry['status'] = 'BUILD-FAILED'
    else:
        exe = HERE / 'builds' / f'ctl-{run}-{name}' / 'replay'
        entry['executableSha256'] = hashlib.sha256(exe.read_bytes()).hexdigest()
        r = subprocess.run([str(exe), native], capture_output=True, text=True, timeout=1200)
        (d / 'replay.out').write_text(r.stdout + r.stderr)
        entry['status'] = 'SURVIVED' if r.returncode == 0 else 'DETECTED'
        entry['first'] = ((r.stderr.strip() or r.stdout.strip()).splitlines() or [''])[-1][:300]
    results.append(entry)
    print(name, entry['status'], entry.get('first', ''), flush=True)
(out / 'results.json').write_text(json.dumps({'native': native, 'results': results}, indent=2) + '\n')
print({s: sum(1 for r in results if r['status'] == s) for s in {r['status'] for r in results}})
