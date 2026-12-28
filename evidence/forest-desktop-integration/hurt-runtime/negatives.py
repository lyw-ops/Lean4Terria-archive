"""Caller negatives of the hurt sound / blood / signed-life integration, against the frozen application build.
Same method as ../pickup-dust-client/text-snow-negatives.py: the frozen copy of one linked source is
edited, elaborated with its frozen setup JSON (frozen oleans only), compiled and linked into the frozen
replay response file in place of the frozen object; a case counts only if it built, linked and then
failed at run time with a MISMATCH.   usage (repository root): python3 .../hurt-runtime/negatives.py"""
from pathlib import Path
import hashlib, json, os, shlex, subprocess, sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path.cwd() / '.lake/forest-desktop-integration/pickup-dust-client'))
import frozen_verify

ROOT = Path.cwd()
HERE = ROOT / '.lake/forest-desktop-integration/hurt-runtime'
assert Path(__file__).resolve().parent == HERE, 'run from the repository root'
# usage: negatives.py [BOUND_NAME [REPLAY_DIR_NAME [OUT_NAME]]]
BOUND = ROOT / '.lake/forest-desktop-integration/pickup-dust-client' / (sys.argv[1] if len(sys.argv) > 1 else 'hurt-frozen-build-r4')
REPLAY = HERE / (sys.argv[2] if len(sys.argv) > 2 else 'replay')
# the replay run whose declared traces and results the cases use (argv[4])
TRACES = HERE / (sys.argv[4] if len(sys.argv) > 4 else 'client-replay-20261119-152444-30135')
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

# (name, module, old, new, scenario) — one edit of one frozen source; only that module is recompiled,
# so a case that is not detected may also mean the edit was inlined elsewhere: it then simply does not count.
cases = [
    ('life-clamped-before-sound', 'OriginalAngryBones', 'damage, rawLife := head.rawLifeAfter, lifeMax2', 'damage, rawLife := head.lifeAfter, lifeMax2', 'hurt_contact_lethal-real-client-audio-on'),
    ('prefix-raw-life-clamped', 'OriginalPlayerHurtText', '    rawLifeAfter := life\n', '    rawLifeAfter := max 0 life\n', 'hurt_contact_lethal-real-client-audio-on'),
    ('sound-draw-dropped', 'OriginalPlayerHurt', '    random := played.random\n', '    random := random\n', 'hurt_contact_male-real-client-audio-on'),
    ('sound-not-called', 'OriginalSession', 'sound := (client.bind (·.tileHitContext)).map fun context =>', 'sound := (none : Option OriginalTileHitEffects.Context).map fun context =>', 'hurt_contact_male-real-client-audio-on'),
    ('sound-called-twice', 'OriginalPlayerHurt', "    sound := some {client with state:=played.state}\n    random := played.random\n", "    sound := some {client with state:=played.state}\n    random := (OriginalPlayerHurtEffects.play {client.voice with position:=input.position} client.context played.state played.random).random\n", 'hurt_contact_male-real-client-audio-on'),
    ('knockback-ignores-shield', 'OriginalAngryBones', 'let body := if client.noKnockback then body else', 'let body := if false then body else', 'hurt_contact_shield-real-client-audio-on'),
    ('no-knockback-not-passed', 'OriginalSession', 'noKnockback := state.equipmentEffects.any (·.noKnockback)', 'noKnockback := false', 'hurt_contact_shield-real-client-audio-on'),
    ('knockback-skipped-without-shield', 'OriginalSession', 'noKnockback := state.equipmentEffects.any (·.noKnockback)', 'noKnockback := true', 'hurt_contact_male-real-client-audio-on'),
    ('voice-variant-ignored', 'OriginalSession', 'voiceVariant := state.voice.loadedVariant', 'voiceVariant := 1', 'hurt_contact_female-real-client-audio-on'),
    ('voice-pitch-ignored', 'OriginalSession', 'voicePitchOffset := state.voice.pitchOffset', 'voicePitchOffset := 0', 'hurt_contact_female-real-client-audio-on'),
    ('silent-voice-falls-back-to-male', 'OriginalSession', 'voiceVariant := state.voice.loadedVariant', 'voiceVariant := if state.voice.loadedVariant == 4 then 1 else state.voice.loadedVariant', 'hurt_contact_silent-real-client-audio-on'),
    ('sound-state-not-committed', 'OriginalSession', 'hurtSound := (contact.sound.map fun (side : OriginalPlayerHurt.SoundClient) => side.state).getD state.hurtSound', 'hurtSound := state.hurtSound', 'hurt_contact_default_twice-real-client-audio-on'),
    ('default-voice-silent-skips-pitch-sample', 'OriginalSession', 'hurtSound := (contact.sound.map fun (side : OriginalPlayerHurt.SoundClient) => side.state).getD state.hurtSound', 'hurtSound := if contact.hurt.any (·.played.isNone) then state.hurtSound else (contact.sound.map fun (side : OriginalPlayerHurt.SoundClient) => side.state).getD state.hurtSound', 'hurt_contact_default_twice-real-client-audio-off'),
    ('blood-after-lethal', 'OriginalPlayerHurt', '  if input.rawLife ≤ 0 then\n', '  if input.rawLife ≤ -1000 then\n', 'hurt_contact_lethal-real-client-audio-on'),
    ('lava-sound-not-called', 'OriginalPlayerLiquidHealth', 'hitDirection := 0 } client.hurt.sound client.pool rng.stream', 'hitDirection := 0 } none client.pool rng.stream', 'hurt_lava-real-client-audio-on'),
    ('lava-blood-not-allocated', 'OriginalSession', '(client.bind (·.tileHitContext)).map fun _ =>', '(none : Option OriginalTileHitEffects.Context).map fun _ =>', 'hurt_lava-real-client-audio-on'),
    ('lava-blood-knocked-sideways', 'OriginalPlayerLiquidHealth', 'hitDirection := 0 } client.hurt.sound client.pool rng.stream', 'hitDirection := 1 } client.hurt.sound client.pool rng.stream', 'hurt_lava-real-client-audio-on'),
    ('lava-damage-not-truncated', 'OriginalPlayerLiquidHealth', 'let dmg : Int := (dmgF.floor.toUInt64.toNat : Int)', 'let dmg : Int := (dmgF.ceil.toUInt64.toNat : Int)', 'hurt_lava_helmet-real-client-audio-on'),
    ('lava-life-clamped-before-sound', 'OriginalPlayerLiquidHealth', 'damage := dmg, rawLife := h.statLife, lifeMax2 := h.statLifeMax2', 'damage := dmg, rawLife := max 0 h.statLife, lifeMax2 := h.statLifeMax2', 'hurt_lava_lethal-real-client-audio-on'),
    ('fall-block-not-run', 'OriginalSession', '  let state := state.fallBlock grid healthBeforeReset client viewport\n', '  let state := if healthBeforeReset.dead then state.fallBlock grid healthBeforeReset client viewport else state\n', 'hurt_fall_landing-real-client-audio-on'),
    ('fall-ignores-lucky-horseshoe', 'OriginalSession', 'noFallDmg := effects.any (·.noFallDmg)', 'noFallDmg := false', 'hurt_fall_landing_horseshoe-real-client-audio-on'),
    ('horseshoe-protects-before-first-update', 'OriginalSession', '  { state with equipment, voice, equipmentEffects := none }', '  { state with equipment, voice\n               equipmentEffects := some (OriginalPlayerEquipment.update equipment (state.equipmentContext state.health)) }', 'hurt_fall_horseshoe-real-client-audio-on'),
    ('fall-limit-one-tile-short', 'OriginalPlayerFall', 'let limit := 25 + input.extraFall', 'let limit := 24 + input.extraFall', 'hurt_fall_landing_limit-real-client-audio-on'),
    ('fall-limit-one-tile-long', 'OriginalPlayerFall', 'let limit := 25 + input.extraFall', 'let limit := 26 + input.extraFall', 'hurt_fall_landing_over-real-client-audio-on'),
    ('fall-hurt-immunity-not-aged', 'OriginalSession', '({ before with immune := head.immune, immuneTime := head.immuneTime } : Health).resetEffects', '({ before with immune := head.immune, immuneTime := head.immuneTime } : Health)', 'hurt_fall_landing-real-client-audio-on'),
    ('fall-hurt-knocks-back', 'OriginalSession', "    hitDirection := 0 } (state.hurtClient client).sound (state.combat.dustPool viewport) state.itemRandom", "    hitDirection := 1 } (state.hurtClient client).sound (state.combat.dustPool viewport) state.itemRandom", 'hurt_fall_landing-real-client-audio-on'),
    ('landing-keeps-old-fallstart', 'OriginalPlayerFall', "    out := {fallStart := row, damage := if damage > 0 then some damage else none, distance}", "    out := {fallStart := input.fallStart, damage := if damage > 0 then some damage else none, distance}", 'hurt_fall_landing_limit-real-client-audio-on'),
    ('jump-does-not-move-fallstart', 'OriginalPlayerFall', 'if input.jump > 0 || input.wet ||', 'if input.wet ||', 'equip_jump_bare-real-client-audio-off'),
    ('npc-hit-sound-draw-dropped', 'OriginalCombat', 'let playSound := audio.map npcSoundHook', 'let playSound : Option OriginalTownCombat.SoundHook := none', 'hurt2_contact_male-real-client-audio-on'),
    ('npc-hit-sound-wrong-type', 'OriginalTownCombat', '    | some play => play 3 1 t.position rng\n', '    | some play => play 4 1 t.position rng\n', 'hurt2_contact_male-real-client-audio-on'),
    ('npc-phase-audio-not-passed', 'OriginalSession', 'supported := context.audioSupported', 'supported := false', 'hurt2_contact_male-real-client-audio-on'),
    ('style-stream-reset-every-update', 'OriginalSession', "    collected := false, healthEvents := #[], hurts := #[], throwStarted := false\n", "    collected := false, healthEvents := #[], hurts := #[], throwStarted := false\n    hurtSound := { state.hurtSound with pitchRandom := state.hurtSound.pitchRandom.map fun _ => UnifiedRandom.seed 20261119 }\n", 'hurt_contact_default_twice-real-client-audio-on'),
    ('style-stream-reset-every-update-audio-off', 'OriginalSession', "    collected := false, healthEvents := #[], hurts := #[], throwStarted := false\n", "    collected := false, healthEvents := #[], hurts := #[], throwStarted := false\n    hurtSound := { state.hurtSound with pitchRandom := state.hurtSound.pitchRandom.map fun _ => UnifiedRandom.seed 20261119 }\n", 'hurt_contact_default_twice-real-client-audio-off'),
    ('sound-slots-reset-every-update', 'OriginalSession', "    collected := false, healthEvents := #[], hurts := #[], throwStarted := false\n", "    collected := false, healthEvents := #[], hurts := #[], throwStarted := false\n    hurtSound := { state.hurtSound with slots := #[] }\n", 'hurt_contact_slots-real-client-audio-on'),
    ('instance-references-restart-every-update', 'OriginalSession', "    collected := false, healthEvents := #[], hurts := #[], throwStarted := false\n", "    collected := false, healthEvents := #[], hurts := #[], throwStarted := false\n    hurtSound := { state.hurtSound with nextRef := 0 }\n", 'hurt_contact_default_twice-real-client-audio-on'),
    ('npc-style-sample-not-counted', 'OriginalSession', '(List.range combat.npcStyleCalls).foldl', '(List.range 0).foldl', 'hurt2_contact_default-real-client-audio-on'),
    ('default-voice-on-main-rand-state', 'OriginalSession', 'hurtSound := (contact.sound.map fun (side : OriginalPlayerHurt.SoundClient) => side.state).getD state.hurtSound', 'hurtSound := (contact.sound.map fun (side : OriginalPlayerHurt.SoundClient) => { side.state with pitchRandom := state.hurtSound.pitchRandom }).getD state.hurtSound', 'hurt_contact_default_twice-real-client-audio-off'),
    ('blood-dust-generic-lifecycle', 'OriginalSession', '        (dust.slot,(OriginalBloodDust.advanceParticles #[dust]\n          state.combat.dustDrawBudget view)[0]?,none)', '        (dust.slot,none,none)', 'hurt_contact_male-real-client-audio-on'),
]
env = {k: v for k, v in os.environ.items() if k not in ('LEAN_SRC_PATH', 'LAKE', 'LAKE_HOME')}
env.update(LEAN_PATH=str(FROZEN / 'build/lib/lean'), LEAN_CC='/usr/bin/clang')
live = str(ROOT / '.lake/build') + '/'
runs = json.loads((TRACES / 'results.json').read_text())
results = []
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
                   detected=r.returncode != 0 and 'MISMATCH' in output and first != baseline, executableSha256=sha(exe), trace=str(trace))
    else:
        row['detected'] = False
    checked_after = frozen_verify.verify(BOUND)
    assert not checked_after[1], ('frozen files changed during the case', checked_after[1][:5])
    row['frozenFilesVerifiedBeforeAndAfter'] = checked_after[0]
    results.append(row)
    (OUT / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    print(name, 'BUILT' if built else 'BUILD-FAILED', 'DETECTED' if row['detected'] else 'not detected', '|', row.get('firstDifference', '')[:150], flush=True)
print(sum(r['detected'] for r in results), '/', len(results), 'detected;', sum(not r['compiledAndLinked'] for r in results), 'build failures')
