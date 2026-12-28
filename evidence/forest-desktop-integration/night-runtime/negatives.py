"""Caller negatives of the night-enemy, night-spawn and luck-consumer integration, against the frozen application build.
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
HERE = ROOT / '.lake/forest-desktop-integration/night-runtime'
assert Path(__file__).resolve().parent == HERE, 'run from the repository root'
# usage: negatives.py [BOUND_NAME [REPLAY_DIR_NAME [OUT_NAME]]]
BOUND = ROOT / '.lake/forest-desktop-integration/pickup-dust-client' / (sys.argv[1] if len(sys.argv) > 1 else 'night-luck-frozen-build')
REPLAY = HERE / (sys.argv[2] if len(sys.argv) > 2 else 'replay')
# the replay run whose declared traces and results the cases use (argv[4])
TRACES = HERE / (sys.argv[4] if len(sys.argv) > 4 else 'client-replay-20261119-185310-58595')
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
    ('night-gore-not-absorbed', 'OriginalCombat', '  state.absorbGore (hits.flatMap (·.gore)) ((hits[0]?.map (·.index)).getD 0)', '  state', 'night_zombie_melee-real-client-audio-on'),
    ('night-hit-effect-skipped', 'OriginalCombat', '      { dust := effects.dust, gore := effects.gore.map nightGoreParticle, random := effects.random }', '      { random := strike.random }', 'night_zombie_melee-real-client-audio-on'),
    ('night-gore-without-dust', 'OriginalCombat', '      { dust := effects.dust, gore := effects.gore.map nightGoreParticle, random := effects.random }', '      { gore := effects.gore.map nightGoreParticle, random := effects.random }', 'night_eye_melee-real-client-audio-on'),
    ('night-gore-update-shared-path-only', 'OriginalCombat', '  if p.active && (OriginalNightEnemies.goreTextureSize p.typeId).isSome then', '  if false && (OriginalNightEnemies.goreTextureSize p.typeId).isSome then', 'night_zombie_melee-real-client-audio-on'),
    ('night-loot-skipped', 'OriginalCombat', '        (env.eyeDefeatedNoAltars.getD false)\n      (loot.drops, loot.random)', '        (env.eyeDefeatedNoAltars.getD false)\n      (#[], random)', 'night_zombie_melee-real-client-audio-on'),
    ('night-kill-leaves-the-npc-active', 'OriginalCombat', '    | .nightEnemy enemy => .nightEnemy (enemy.applyHit { npc with active } (credited := playerInteraction))', '    | .nightEnemy enemy => .nightEnemy (enemy.applyHit { npc with active := true } (credited := playerInteraction))', 'night_zombie_melee-real-client-audio-on'),
    ('night-contact-missing', 'OriginalCombat', '  | .nightEnemy enemy => enemy.contactSource', '  | .nightEnemy _ => none', 'night_zombie_contact_left-real-client-audio-on'),
    ('slime-hit-effect-missing', 'OriginalCombat', '        return { dust, random }', '        return { random := strike.random }', 'luck_melee_slime-real-client-audio-on'),
    ('strike-damagevar-at-luck-0', 'OriginalStarterMelee', 'damageVar baseDamage rng0 luck', 'damageVar baseDamage rng0', 'luck_melee_slime-real-client-audio-on'),
    ('stab-owner-luck-not-passed', 'OriginalCombat', 'stab.updateFrameWithText { owner body with luck := loot.luck }', 'stab.updateFrameWithText (owner body)', 'luck_melee_slime-real-client-audio-on'),
    ('contact-luck-sign-flipped', 'OriginalAngryBones', 'OriginalStarterMelee.damageVar base rng (-luck)', 'OriginalStarterMelee.damageVar base rng luck', 'luck_contact_bones-real-client-audio-on'),
    ('contact-luck-not-passed', 'OriginalSession', '    (luck := state.luck)', '    (luck := 0)', 'luck_contact_bones-real-client-audio-on'),
    ('rollluck-positive-branch-dropped', 'OriginalCombat/Loot', '  if luck > 0 then', '  if luck > 2 then', 'luck_melee_slime-real-client-audio-on'),
    ('money-rolled-once-with-luck', 'OriginalCombat/Loot', 'let rolls : Nat := if f < Float32.abs env.luck then 2 else 1', 'let rolls : Nat := 1', 'luck_melee_slime-real-client-audio-on'),
    ('heals-first-roll-plain', 'OriginalCombat/Loot', 'let (first, next) := rollLuck env.luck 6 result', 'let (first, next) := result.next 0 6', 'luck_melee_slime-real-client-audio-on'),
    ('zombie-family-shifted', 'OriginalForestSpawn', 'OriginalSurfaceNightSpawn.zombieSettings family', 'OriginalSurfaceNightSpawn.zombieSettings ((family + 1) % 7)', 'night_surface_spawn-real-client-audio-on'),
    ('new-moon-always', 'OriginalForest', 'return { moonPhase := state.clock.moonPhase, fireFlyChance := state.critters.fireFlyChance', 'return { moonPhase := 4, fireFlyChance := state.critters.fireFlyChance', 'night_surface_spawn-real-client-audio-on'),
    # run 2 (added after run 1): the two run-1 survivors against captures where the luck branches have chances
    ('contact-luck-sign-flipped-long', 'OriginalAngryBones', 'OriginalStarterMelee.damageVar base rng (-luck)', 'OriginalStarterMelee.damageVar base rng luck', 'luck_contact_bones_long-real-client-audio-on'),
    ('money-rolled-once-many-slimes', 'OriginalCombat/Loot', 'let rolls : Nat := if f < Float32.abs env.luck then 2 else 1', 'let rolls : Nat := 1', 'luck_melee_slimes-real-client-audio-on'),
    ('christmas-always', 'OriginalForest', '   xMasDate || header.forceXMasForToday || header.forceXMasForever)', '   true)', 'night_surface_spawn-real-client-audio-on'),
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
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_text(base.replace(old, new, 1))
    obj, c, exe = d / (module + '.o'), d / (module + '.c'), d / 'replay'
    obj.parent.mkdir(parents=True, exist_ok=True)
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
