"""Caller negatives of the local death integration (KillMe, gravestone, UpdateDead, respawn), against the frozen application build.
Same method as ../pickup-dust-client/text-snow-negatives.py: the frozen copy of one linked source is
edited, elaborated with its frozen setup JSON (frozen oleans only), compiled and linked into the frozen
replay response file in place of the frozen object; a case counts only if it built, linked and then
failed at run time with a MISMATCH.   usage (repository root): python3 .../death-runtime/negatives.py"""
from pathlib import Path
import hashlib, json, os, shlex, subprocess, sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path.cwd() / '.lake/forest-desktop-integration/pickup-dust-client'))
import frozen_verify

ROOT = Path.cwd()
HERE = ROOT / '.lake/forest-desktop-integration/death-runtime'
assert Path(__file__).resolve().parent == HERE, 'run from the repository root'
# usage: negatives.py [BOUND_NAME [REPLAY_DIR_NAME [OUT_NAME]]]
BOUND = ROOT / '.lake/forest-desktop-integration/pickup-dust-client' / (sys.argv[1] if len(sys.argv) > 1 else 'death-frozen-build')
REPLAY = HERE / (sys.argv[2] if len(sys.argv) > 2 else 'replay')
# the replay run whose declared traces and results the cases use (argv[4])
TRACES = HERE / (sys.argv[4] if len(sys.argv) > 4 else 'client-replay-20261119-173717-19948')
OUT = HERE / (sys.argv[3] if len(sys.argv) > 3 else 'caller-negatives')
OUT.mkdir(exist_ok=False)
FROZEN = BOUND / 'frozen'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt = json.loads((BOUND / 'receipt.json').read_text())
binding = json.loads((REPLAY / 'binding.json').read_text())
assert receipt['frozen'] and binding['frozenReceiptSha256'] == sha(BOUND / 'receipt.json')
args = shlex.split((REPLAY / 'Replay.rsp').read_text())
def source(module):
    file = 'Lean4Terria/' + module + '.lean'
    text = (BOUND / 'source' / file).read_text()
    assert hashlib.sha256(text.encode()).hexdigest() == receipt['bindings'][file], file
    return file, text

# (name, module, old, new, scenario) — one edit of one frozen source; only that module is recompiled.
cases = [
    ('dust-burst-one-short', 'OriginalPlayerDeath', '  for _ in [:100] do\n    let (next, particle, after) := pool.create request random', '  for _ in [:99] do\n    let (next, particle, after) := pool.create request random', 'death_contact-real-client-audio-on'),
    ('dust-burst-wrong-speed', 'OriginalPlayerDeath', 'typeId := 5, speed := ⟨single (2 * hitDirection), -2⟩ }', 'typeId := 5, speed := ⟨single (2 * hitDirection), -1⟩ }', 'death_contact-real-client-audio-on'),
    ('dust-burst-ignores-the-budget', 'OriginalSession', "            (state.combat.dustPool viewport) itemRandom\n          (burst.1, burst.2)", "            ({ state.combat.dustPool viewport with drawBudget := 6000 }) itemRandom\n          (burst.1, burst.2)", 'death_contact_crowded-real-client-audio-on'),
    ('dust-burst-legacy-skip-on-a-client', 'OriginalSession', "        | some _ =>\n          let burst := OriginalPlayerDeath.dustExplosion body.position body.width body.height direction\n            (state.combat.dustPool viewport) itemRandom\n          (burst.1, burst.2)", "        | some _ => ((#[] : Array OriginalForestGuideArrow.DustParticle), OriginalPlayerDeath.consumeBloodDustAllocations 100 itemRandom)", 'death_contact_crowded-real-client-audio-on'),
    ('death-sound-not-requested', 'OriginalSession', '          { state with deathSoundRequest := some request, deathSound := played }', '          { state with deathSoundRequest := none, deathSound := played.filter fun _ => false }', 'death_contact-real-client-audio-on'),
    ('death-sound-global', 'OriginalPlayerDeath', '{typeId := 5, x := position.x.toInt32.toInt, y := position.y.toInt32.toInt, style := 1}', '{typeId := 5, x := -1, y := -1, style := 1}', 'death_contact-real-client-audio-on'),
    ('death-sound-heard-without-audio', 'OriginalPlayerDeath', "  if context.dedicatedServer || !context.audioSupported || context.soundVolume == 0 then return (request, none)\n  if context.generating", "  if context.dedicatedServer || context.soundVolume == 0 then return (request, none)\n  if context.generating", 'death_contact-real-client-audio-off'),
    ('death-message-tick-missing', 'OriginalSession', 'deathMessageTick := client.isSome', 'deathMessageTick := false', 'death_contact-real-client-audio-on'),
    ('lava-text-roll-missing', 'OriginalPlayerDeath', '  | 2 => numbered "DeathText.Lava_" 5', '  | 2 => ("DeathText.Lava_1", random)', 'death_lava-real-client-audio-on'),
    ('fall-death-gets-the-lava-text', 'OriginalSession', 'state.registerDeath grid none viewport (some 0) client else state', 'state.registerDeath grid none viewport (some 2) client else state', 'death_fall-real-client-audio-on'),
    ('fall-text-wrong-stem', 'OriginalPlayerDeath', '  | 0 => numbered "DeathText.Fell_" 9', '  | 0 => numbered "DeathText.Drowned_" 9', 'death_fall-real-client-audio-on'),
    ('other-death-without-killme-on-a-client', 'OriginalSession', '    | none => if client.isSome then other.map fun index => (0, none, index) else none', '    | none => none', 'death_lava-real-client-audio-on'),
    ('death-registered-twice', 'OriginalSession', "  let diedInLiquid := if client.isSome then events.any (fun | .died _ => true | _ => false)", "  let diedInLiquid := if client.isSome then health.dead", 'death_fall-real-client-audio-on'),
    ('mana-regeneration-stops-at-death', 'OriginalSession', '    (evenWhenDead := client.isSome)', '    (evenWhenDead := false)', 'death_fall-real-client-audio-on'),
    ('item-check-skipped-in-the-death-update', 'OriginalSession', '  if health.dead && client.isNone then return state.finishCandleInteractions client', '  if health.dead then return state.finishCandleInteractions client', 'death_lava-real-client-audio-on'),
    ('hit-direction-reversed-for-killme', 'OriginalSession', '(some (contact.hitDirection, name)) viewport none client', '(some (-contact.hitDirection, name)) viewport none client', 'death_contact-real-client-audio-on'),
    ('gravestone-dry-at-creation', 'OriginalSession', '(.gravestone (grave.inWorld grid))', '(.gravestone grave)', 'death_lava-real-client-audio-on'),
    ('gravestone-full-speed-in-lava', 'OriginalPlayerDeath', '  let factor : Float32 := if honeyWet then 0.25 else 0.5', '  let factor : Float32 := if honeyWet then 0.25 else 1', 'death_lava-real-client-audio-on'),
    ('gravestone-placement-sound-missing', 'OriginalSession', '          let (played, random) := OriginalTileHitEffects.playDig request context state.combat.projectileRandom', '          let (played, random) := ((none : Option OriginalTileHitEffects.PlayedSound), state.combat.projectileRandom)', 'death_contact-real-client-audio-on'),
    ('gravestone-placement-sound-at-the-top-cell', 'OriginalSession', "{typeId := 0, x := (placement.x : Int) * 16, y := ((placement.y : Int) + 1) * 16}", "{typeId := 0, x := (placement.x : Int) * 16, y := (placement.y : Int) * 16}", 'death_contact-real-client-audio-on'),
    ('coins-third-kept', 'OriginalSession', '      | _ => stack.count / 2\n', '      | _ => stack.count / 3\n', 'death_contact_coins-real-client-audio-on'),
    ('respawn-timer-twice-as-fast', 'OriginalPlayerLiquidHealth', '  let t := min 3600 (max 0 (h.respawnTimer - 1))', '  let t := min 3600 (max 0 (h.respawnTimer - 2))', 'death_respawn-real-client-audio-on'),
    ('respawn-run-band-zero', 'OriginalSession', 'direction := state.player.direction, accRunSpeed := 3 }', 'direction := state.player.direction }', 'death_respawn-real-client-audio-on'),
    ('ambient-groan-draw-dropped', 'OriginalCombat', 'random enemy (audio.map npcAmbientHook) with', 'random enemy none with', 'death_respawn-real-client-audio-on'),
    ('weapon-use-sound-missing', 'OriginalSession', '    let state := state.emitToolSwing (probe.1.use.itemAnimation > state.combat.use.itemAnimation)', '    let state := state.emitToolSwing (probe.1.use.itemAnimation > state.combat.use.itemAnimation && false)', 'style_swing_air-real-client-audio-on'),
    ('use-sound-style-sample-missing', 'OriginalSession', 'pendingStyleSamples := state.pendingStyleSamples + 1, tileHitEffects', 'pendingStyleSamples := state.pendingStyleSamples, tileHitEffects', 'style_swing_air-real-client-audio-on'),
    ('stab-hit-sound-not-resolved', 'OriginalCombat', "      (state.npcText) (onStrikeSound state audio)\n    let state := state.acceptNpcText text", "      (state.npcText)\n    let state := state.acceptNpcText text", 'style_melee_bones-real-client-audio-on'),
    ('strike-style-sample-missing', 'OriginalSession', '  let state := state.takeStyleSamples state.combat.strikeStyleCalls\n', '  let state := state.takeStyleSamples 0\n', 'style_melee_bones-real-client-audio-on'),
    ('strike-sound-type-swapped', 'OriginalNpcSound', '  play (if death then 4 else 3) (if death then killed else hit) position context random', '  play (if death then 3 else 4) (if death then killed else hit) position context random', 'style_melee_bones-real-client-audio-on'),
    ('strike-sound-without-pitch-draw', 'OriginalNpcSound', '  let (pitch, random) := random.next (-10) 11\n', '  let (pitch, _) := random.next (-10) 11\n', 'style_melee_bones-real-client-audio-on'),
    ('dead-body-parts-frozen', 'OriginalSession', '      corpseParts := state.corpseParts.map (·.updateDead)\n', '      corpseParts := state.corpseParts\n', 'death_contact-real-client-audio-on'),
    ('dead-body-parts-double-gravity', 'OriginalPlayerDeath', '(⟨v.x * 0.99, v.y + 0.1⟩ : Vector)', '(⟨v.x * 0.99, v.y + 0.2⟩ : Vector)', 'death_contact-real-client-audio-on'),
    ('dead-fade-not-capped', 'OriginalPlayerDeath', '    immuneAlpha := min 255 (p.immuneAlpha + 2) }', '    immuneAlpha := p.immuneAlpha + 2 }', 'death_respawn-real-client-audio-on'),
    ('last-death-marker-not-set', 'OriginalSession', '    showLastDeath := true }\n', '    showLastDeath := false }\n', 'death_contact-real-client-audio-on'),
    ('last-death-position-not-center', 'OriginalSession', 'lastDeathPosition := ⟨body.position.x + single (body.width / 2), body.position.y + single (body.height / 2)⟩', 'lastDeathPosition := body.position', 'death_contact-real-client-audio-on'),
    ('kill-tile-style-sample-missing', 'OriginalSession', '  let state := (state.takeStyleSamples (state.pendingStyleSamples + state.combat.strikeStyleCalls + killTileStyle))', '  let state := (state.takeStyleSamples (state.pendingStyleSamples + state.combat.strikeStyleCalls))', 'client_pick_snow-real-client-audio-on'),
    ('luck-not-passed-to-the-spawner', 'OriginalSession', 'forest.spawn state.terrain world body state.health.dead heldItem state.combat state.luck', 'forest.spawn state.terrain world body state.health.dead heldItem state.combat 0', 'hurt_fall_landing_horseshoe-real-client-audio-on'),
    ('luck-without-equipment-bonus', 'OriginalSession', '    equipmentBasedLuckBonus := effects.equipmentBasedLuckBonus }', '    equipmentBasedLuckBonus := 0 }', 'hurt_fall_landing_horseshoe-real-client-audio-on'),
    ('torch-luck-ignored', 'OriginalSession', '    torchLuck := torch.torchLuck\n', '    torchLuck := 0\n', 'luck_bone_torch-real-client-audio-on'),
    ('held-torch-not-counted', 'OriginalTorchLuck', '    if style < torchCount then nearby := nearby.set! style true', '    if style < 0 then nearby := nearby.set! style true', 'luck_bone_torch-real-client-audio-on'),
    ('bad-torch-not-clamped', 'OriginalTorchLuck', '  if luck < 0 then luck := 0\n', '', 'luck_ice_torch-real-client-audio-on'),
    ('torch-scan-counter-stuck', 'OriginalTorchLuck', '  return ({ s with luckyTorchCounter := s.luckyTorchCounter + 1 }, none)', '  return ({ s with luckyTorchCounter := s.luckyTorchCounter }, none)', 'luck_cave_scan-real-client-audio-on'),
    ('floor-dust-not-allocated', 'OriginalSession', '  let floorPool := viewport.map fun _ => state.combat.dustPool viewport\n', '  let floorPool : Option OriginalForestGuideArrow.DustPool := none\n', 'luck_cave_scan-real-client-audio-on'),
    ('floor-dust-velocity-unscaled', 'OriginalPlayerRandom', '        else { p with velocity := ⟨p.velocity.x * 0.2, p.velocity.y * 0.2⟩ }', '        else p', 'luck_cave_scan-real-client-audio-on'),
    ('equipment-kept-from-the-old-life', 'OriginalSession', '    health := state.health.spawn false }', '    health := { state.health.spawn false with statLifeMax2 := state.health.statLifeMax + 20 } }', 'death_respawn_equipped-real-client-audio-on'),
]
env = {k: v for k, v in os.environ.items() if k not in ('LEAN_SRC_PATH', 'LAKE', 'LAKE_HOME')}
env.update(LEAN_PATH=str(FROZEN / 'build/lib/lean'), LEAN_CC='/usr/bin/clang')
live = str(ROOT / '.lake/build') + '/'
runs = json.loads((TRACES / 'results.json').read_text())
results = []
# optional: ONLY=name1,name2 runs a subset (a later run into its own OUT directory; earlier runs stay as they are)
only = [x for x in os.environ.get('ONLY', '').split(',') if x]
if only:
    assert all(any(c[0] == x for c in cases) for x in only), only
    cases = [c for c in cases if c[0] in only]
for name, module, old, new, pattern in cases:
    file, base = source(module)
    digest = hashlib.sha256(base.encode()).hexdigest()
    assert base.count(old) == 1, (name, base.count(old))
    d = OUT / name
    (d / 'src/Lean4Terria').mkdir(parents=True)
    src = d / 'src' / file
    src.write_text(base.replace(old, new, 1))
    obj, c, exe = d / (module + '.o'), d / (module + '.c'), d / 'replay'
    original = str(FROZEN / ('build/ir/Lean4Terria/' + module + '.c.o.export'))
    assert args.count(original) == 1
    swapped = [str(obj) if x == original else x for x in args]
    assert not any(x.startswith(live) for x in swapped)
    (d / 'Replay.rsp').write_text('\n'.join(shlex.quote(x) for x in swapped) + '\n')
    setup = FROZEN / ('build/ir/Lean4Terria/' + module + '.setup.json')
    cmds = [['lean', '--setup', str(setup), '-c', str(c), '-o', str(d / (module + '.olean')), str(src)],
            ['leanc', '-O3', '-c', str(c), '-o', str(obj), '-mmacosx-version-min=15.0'],
            ['leanc', '-o', str(exe), '@' + str(d / 'Replay.rsp'), '-mmacosx-version-min=15.0']]
    checked_before = frozen_verify.verify(BOUND)
    assert not checked_before[1], ('frozen files changed', checked_before[1][:5])
    built = True
    for k, cmd in enumerate(cmds):
        with (d / f'build-{k}.log').open('w') as log:
            r = subprocess.run(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        if r.returncode:
            built = False
            break
    row = {'name': name, 'module': module, 'old': old, 'new': new, 'frozenSourceSha256': digest, 'mutantSourceSha256': sha(src), 'compiledAndLinked': built}
    if built:
        run = next(Path(t['run']) for t in runs if t['scenario'] == pattern)
        trace = TRACES / (run.name + '-declared.json')
        assert trace.is_file(), trace
        with (d / 'runtime.log').open('w') as log:
            r = subprocess.run([str(exe), str(run / 'world.wld'), str(trace)], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        output = (d / 'runtime.log').read_text()
        first = output.splitlines()[0][:300] if output else ''
        entry = next(t for t in runs if t['scenario'] == pattern)
        # a capture the unedited build already stops in (recorded as incomplete) counts only when the
        # mutant fails differently from that baseline
        baseline = '' if entry['exitCode'] == 0 else entry['tail'].splitlines()[0][:300]
        row.update(exitCode=r.returncode, firstDifference=first, baselineExitCode=entry['exitCode'], baselineFirstLine=baseline,
                   detected=r.returncode != 0 and first != baseline and ('MISMATCH' in output or 'boundary' in output), executableSha256=sha(exe), trace=str(trace))
    else:
        row['detected'] = False
    checked_after = frozen_verify.verify(BOUND)
    assert not checked_after[1], ('frozen files changed during the case', checked_after[1][:5])
    row['frozenFilesVerifiedBeforeAndAfter'] = checked_after[0]
    results.append(row)
    (OUT / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    print(name, 'BUILT' if built else 'BUILD-FAILED', 'DETECTED' if row['detected'] else 'not detected', '|', row.get('firstDifference', '')[:150], flush=True)
print(sum(r['detected'] for r in results), '/', len(results), 'detected;', sum(not r['compiledAndLinked'] for r in results), 'build failures')
